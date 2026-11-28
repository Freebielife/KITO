"""Successful direct TON/KITO swaps from tracked pool events."""
import re
import time
from urllib.parse import urlencode
import dedust_history

from assets import MASTER_RAW, fetch, raw_address, token_amount, native_amount

PRIMARY = 'EQDBJK9IVV2MLjHxpsSj4DOuybmwnO0QjUTIoQVpdfgXb4qQ'
POOLS = {'EQDBJK9IVV2MLjHxpsSj4DOuybmwnO0QjUTIoQVpdfgXb4qQ': ('dedust', 'DeDust'), 'EQCb_13gVeuFyfQNNUr9lgYU3mFrFJr7cup0JowdVOYm0u86': ('stonfi', 'STON.fi')}
TX_HASH = re.compile(r"[a-f0-9]{64}")


def swap_rows(event, pool):
    if event["in_progress"]:
        return
    dex, label = POOLS[pool]
    for action in event["actions"]:
        if action["type"] != "JettonSwap" or action["status"] != "ok":
            continue
        swap = action["JettonSwap"]
        if swap["dex"] != dex:
            continue
        source = (swap.get("jetton_master_in") or {}).get("address")
        target = (swap.get("jetton_master_out") or {}).get("address")
        if target == MASTER_RAW and source is None and swap.get("ton_in"):
            kind, jetton, gram = "buy", swap["amount_out"], swap["ton_in"]
        elif source == MASTER_RAW and target is None and swap.get("ton_out"):
            kind, jetton, gram = "sell", swap["amount_in"], swap["ton_out"]
        else:
            continue
        # The action's first underlying transaction also distinguishes actions in one trace.
        tx = action["base_transactions"][0]
        if not TX_HASH.fullmatch(tx):
            raise ValueError("Invalid swap transaction hash")
        jetton, gram = token_amount(jetton), native_amount(gram)
        if jetton != "0" and gram != "0":
            yield {"kind": kind, "time": int(event["timestamp"]), "tx": tx,
                   "lt": str(event["lt"]), "wallet": raw_address(swap["user_wallet"]["address"]),
                   "tokenAmount": jetton, "ton": gram, "dex": label, "pool": pool}


def collect_pool(pool, start, end, max_pages):
    rows = {}
    before = None
    for _ in range(max_pages):
        params = {"limit": 100}
        if before is not None:
            params["before_lt"] = before
        path = f"/accounts/{pool}/events?" + urlencode(params)
        page = fetch(path)
        events = page["events"]
        for event in events:
            if start <= event["timestamp"] <= end:
                for row in swap_rows(event, pool):
                    rows[row["tx"]] = row
        if not events or min(e["timestamp"] for e in events) < start:
            return rows, start
        cursor = int(page["next_from"])
        if not cursor:
            return rows, start
        if before is not None and cursor >= before:
            raise ValueError("Pool event cursor did not advance")
        before = cursor
        time.sleep(1)
    raise RuntimeError(f"Pool history page limit reached: {pool}")


def collect(previous, cutoff, now, max_pages=180):
    # Bootstrap a bounded recent window; the separate backfill extends it.
    start = max(cutoff, previous["asOf"] - 6 * 3600) if previous.get("asOf") else max(cutoff, now - 86400)
    # KITO's DeDust pool exposes an exact, contract-emitted swap log. Its
    # transaction index includes successful swaps omitted by the event index.
    # Never combine the two representations of the same DeDust operation.
    raw = [row for row in previous.get("rows", []) if row.get("pool") == dedust_history.POOL and row.get("source") == "pool_swap_log"]
    state = dict(previous.get("dedustState", {}))
    dedust_rows, dedust_since = dedust_history.collect(raw, cutoff, state, backfill_pages=20)
    now = max(now, max((row["time"] for row in dedust_rows), default=now))
    rows = {row["tx"]: row for row in previous.get("rows", []) if row.get("pool") != dedust_history.POOL and cutoff <= row["time"] < start}
    rows.update((row["tx"], row) for row in dedust_rows)
    for pool in POOLS:
        if pool == dedust_history.POOL:
            continue
        fresh, _ = collect_pool(pool, start, now, max_pages)
        for tx, row in fresh.items():
            if tx not in rows or pool == PRIMARY:
                rows[tx] = row
    since = max(cutoff, dedust_since, min(start, previous.get("since", start)))
    return {"rows": sorted(rows.values(), key=lambda r: (r["time"], int(r["lt"]), r["tx"]), reverse=True),
            "since": since, "asOf": now, "dedustState": state, "dedustSince": dedust_since}


def rates():
    data = fetch("/coins/the-open-network/market_chart?vs_currency=usd&days=365",
                 api="https://api.coingecko.com/api/v3")
    # CoinGecko returns daily closes at UTC boundaries and a final intraday quote.
    prices = [[int(ms) // 1000, float(usd)] for ms, usd in data["prices"]]
    if len(prices) < 2 or any(not 0 < price < 1000 for _, price in prices):
        raise ValueError("Invalid TON/USD history")
    return sorted(prices)
