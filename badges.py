"""TON/DNS/Fragment and project-configured badge proofs. No foreign NFTs."""
import base64
import binascii
import re
import time
from assets import fetch, raw_address
from domains import pages, owned, check_queue

ZERO = "0:" + "0" * 64
FRAGMENT_NUMBERS = "0:0e41dc1dc3c9067ed24248580e12b3359818d83dee0304fabcf80845eafafdb2"

BADGE_RULES = {'author': {'criteria': [{'type': 'nft_collection', 'collection': 'EQAhaFPX9zIBVYe_vfy3dudCkxJDjSoMjj59KndtHKcqo3iy'}], 'match': 'any'}, 'bluenft': {'criteria': [{'type': 'nft_collection', 'collection': 'EQBmoucipH0QT_qpd361W-9zUlyFsSl1FD1GIY0AfXdpPQW8'}], 'match': 'any'}, 'vnuk': {'criteria': [{'type': 'jetton_min', 'master': 'EQCp6hbevSAM9G2WxeZDp0Mte6MPTUJouZrCNIeWHnhlOZZA', 'min_balance': 200000, 'inclusive': False}, {'type': 'nft_collection', 'collection': 'EQBHe9CCEGOW6xpnLEqUx3bJ3lYgaCXmlokE5xPckXtY3f4X'}], 'match': 'any'}, 'joystick': {'criteria': [{'type': 'jetton_min', 'master': 'EQBJpyjYjsZ5xhqClAgaSqVHlgFtsJvclU-93Ah-LequH5uC', 'min_balance': 200000}, {'type': 'nft_collection', 'collection': 'EQCZIvCtiPmacSrvOUvsJE7P5si6letm0Bo0EYMl5c5F-cbQ'}], 'match': 'any'}, 'phoenix': {'criteria': [{'type': 'jetton_min', 'master': 'EQABtSLSzrAOISWPfIjBl2VmeStkM1eHaPrUxRTj8mY-9h43', 'min_balance': 200000}], 'match': 'any'}, 'arni': {'criteria': [{'type': 'jetton_min', 'master': 'EQAZzZzhBdrPwxFVQHWlMHbDY_eOk3LeUPr07VWdX4B0193M', 'min_balance': 50000, 'inclusive': False}], 'match': 'any'}, 'napiwas': {'criteria': [{'type': 'jetton_min', 'master': 'EQDOCUp_pDBvOmGRyEDE2bnCl2cjGmAWjPsTWRt_veSsfGSn', 'min_balance': 1000000}], 'match': 'any'}}

def raw_friendly(address):
    data = base64.urlsafe_b64decode(address)
    if len(data) != 36 or binascii.crc_hqx(data[:34], 0) != int.from_bytes(data[34:], "big"):
        raise ValueError("Invalid friendly address")
    return f"{int.from_bytes(data[1:2], 'big', signed=True)}:{data[2:34].hex()}"


def decode_address(item):
    # TonAPI serializes a plain MsgAddressInt as one 267-bit cell without refs.
    match = re.fullmatch(r"b5ee9c72010101010024000043([0-9a-f]{68})", item.get("cell", ""))
    if not match:
        raise ValueError("Unexpected address cell")
    value = int(match[1], 16)
    if value >> 269 != 4 or value & 31 != 16:
        raise ValueError("Unexpected MsgAddressInt tag")
    workchain = ((value >> 261) & 255).to_bytes(1, "big")
    return f"{int.from_bytes(workchain, 'big', signed=True)}:{(value >> 5) & ((1 << 256) - 1):064x}"


def fragment_number_owner(wallet):
    if wallet == ZERO:
        return False
    items = pages(f"/accounts/{wallet}/nfts", {"collection": FRAGMENT_NUMBERS})
    return any(owned(item, FRAGMENT_NUMBERS) == wallet for item in items)


def refresh_fragment_numbers(snapshot, now):
    groups = [
        [row["wallet"] for row in snapshot.get(key, {}).get(rows, [])]
        for key, rows in (("holders", "holders"), ("trades", "rows"), ("burns", "rows"), ("zeroBurns", "rows"))
    ]
    visible = set(wallet for group in groups for wallet in group[:50])
    addresses = list(dict.fromkeys(wallet for group in groups for wallet in group))
    previous = snapshot.get("fragmentNumbers", {}).get("byWallet", {})
    records = {wallet: dict(previous.get(wallet, {})) for wallet in addresses}
    deadline = time.monotonic() + 65
    for wallet in check_queue(addresses, visible, records, now, checked_at="checkedAt", limit=30):
        if time.monotonic() >= deadline:
            break
        record = records[wallet]
        record["lastAttempt"] = now
        try:
            record.update(owns=fragment_number_owner(wallet), checkedAt=now)
        except (OSError, ValueError, KeyError, RuntimeError) as error:
            print(f"Fragment number ownership pending: {type(error).__name__}", flush=True)
        time.sleep(1)
    return {"asOf": now, "byWallet": {wallet: record for wallet, record in records.items() if record}}


def holders(master, inclusive, threshold=200_000):
    jetton = fetch(f"/jettons/{master}")["metadata"]
    if jetton["address"] != raw_friendly(master):
        raise ValueError("Wrong jetton metadata")
    limit = threshold * 10 ** int(jetton["decimals"])
    owners = {}
    for offset in range(0, 9000, 100):
        data = fetch(f"/jettons/{master}/holders?limit=100&sort_by=balance&offset={offset}")
        rows = data["addresses"]
        for row in rows:
            balance = int(row["balance"])
            if balance < limit or (balance == limit and not inclusive):
                return owners
            owner = raw_address(row["owner"]["address"])
            if owner != ZERO:
                owners[owner] = True
        if len(rows) < 100:
            if offset + len(rows) < data["total"]:
                raise ValueError("Truncated jetton holder list")
            return owners
        time.sleep(0.6)
    raise RuntimeError("Jetton holder pagination limit")


def nft_owners(collection, keep_item):
    collection_raw = raw_friendly(collection)
    owners = {}
    for offset in range(0, 10000, 100):
        rows = fetch(f"/nfts/collections/{collection}/items?limit=100&offset={offset}")["nft_items"]
        for row in rows:
            owner = (row.get("owner") or {}).get("address")
            if not owner or owner == ZERO or row.get("verified") is not True:
                continue
            if (row.get("collection") or {}).get("address") != collection_raw:
                raise ValueError("Unexpected NFT collection")
            owner = raw_address(owner)
            candidate = (int(row["index"]), raw_address(row["address"]))
            if owner not in owners or candidate < owners[owner]:
                owners[owner] = candidate
        if len(rows) < 100:
            return {owner: item if keep_item else True for owner, (_, item) in owners.items()}
        time.sleep(0.6)
    raise RuntimeError("NFT pagination limit")

from collections import defaultdict
from urllib.parse import urlencode
POOL = 'EQANDE3kcYMMSkumPIuj0BWLi2kTTRXng6FSYrvRbEpUv877'
POOL_RAW = raw_friendly(POOL)
def position(address):
    result = fetch(f"/blockchain/accounts/{address}/methods/get_storage_data")
    stack = result["stack"]
    if not result["success"] or len(stack) != 15 or decode_address(stack[0]) != POOL_RAW:
        raise ValueError("Unexpected JVault position contract")
    return decode_address(stack[1]), int(stack[3]["num"], 16) + int(stack[7]["num"], 16)

def discover(previous):
    """Enumerate positions notified by the pool, including transfers and withdrawals."""
    known = set(previous.get("positions", []))
    checkpoint = int(previous.get("cursor", 0))
    before = None
    tip = checkpoint
    for _ in range(100):
        query = {"limit": 100}
        if before is not None:
            query["before_lt"] = before
        rows = fetch(f"/blockchain/accounts/{POOL}/transactions?" + urlencode(query))["transactions"]
        if not rows:
            if checkpoint:
                raise ValueError("JVault cursor was not reached")
            return known, tip
        if before is None:
            tip = int(rows[0]["lt"])
        for tx in rows:
            lt = int(tx["lt"])
            if lt == checkpoint:
                return known, tip
            if lt < checkpoint:
                raise ValueError("JVault history skipped the previous cursor")
            if tx["account"]["address"] != POOL_RAW:
                raise ValueError("Unexpected JVault transaction account")
            if tx["success"] and not tx["aborted"]:
                for message in tx["out_msgs"]:
                    if message.get("op_code") == "0xae9307ce":
                        known.add(raw_address(message["destination"]["address"]))
        before = int(rows[-1]["lt"])
        if len(rows) < 100:
            if checkpoint:
                raise ValueError("JVault cursor was not reached")
            return known, tip
        time.sleep(0.6)
    raise RuntimeError("JVault history pagination limit")

def stake(previous):
    addresses, cursor = discover(previous)
    totals = defaultdict(int)
    for address in sorted(addresses):
        time.sleep(1.1)
        owner, total = position(address)
        totals[owner] += total
    qualifying = {owner: True for owner, amount in totals.items() if amount >= 500_000 * 10**9}
    return {"wallets": qualifying, "positions": sorted(addresses), "cursor": str(cursor)}

SOCOOL = "0:c66b350a646c1b7f6d2dc6c188e4562e224766c619ac667f1eaa18c12e6e5a7a"
SUB = re.compile(r"[a-z0-9_-]+\.socool\.ton")
def subdomains():
    if fetch("/dns/socool.ton/resolve")["next_resolver"] != SOCOOL:
        raise ValueError("socool.ton collection changed")
    result = defaultdict(set)
    for item in pages("/nfts/collections/" + SOCOOL + "/items", {}):
        owner = owned(item, SOCOOL)
        name = (item.get("metadata", {}).get("name") or "").lower()
        if owner and SUB.fullmatch(name):
            result[owner].add(name)
    return result

def refresh(previous, now):
    old = previous.get("sources", {})
    sources = dict(old)
    failed = []
    def stage(key, read):
        last = sources.get(key, {})
        if now - last.get("asOf", 0) < 6 * 3600 and key not in previous.get("failed", []):
            return
        try:
            sources[key] = {"asOf": now, **read(last)}
        except (OSError, ValueError, KeyError, TypeError, RuntimeError) as error:
            failed.append(key)
            print("Badge source unavailable:", key, type(error).__name__, flush=True)

    for key, spec in BADGE_RULES.items():
        def collect(_last, key=key, spec=spec):
            maps = []
            for criterion in spec["criteria"]:
                if criterion["type"] == "jetton_min":
                    maps.append(holders(criterion["master"], criterion.get("inclusive", True), criterion["min_balance"]))
                elif criterion["type"] == "nft_collection":
                    maps.append(nft_owners(criterion["collection"], key == "author"))
                else:
                    raise ValueError("Unsupported KITO badge rule")
            if key == "author":
                return {"wallets": maps[0]}
            combined = {w: True for m in maps for w in m}
            return {"wallets": combined, **({"nftWallets": maps[1]} if len(maps) > 1 else {})}
        stage(key, collect)
    stage("jvault", stake)
    stage("socool", lambda _: {"wallets": {w: sorted(names) for w, names in subdomains().items()}})
    # Compatibility with the old published KITO HTML until its replacement is uploaded.
    for current, legacy in (("jvault", "staking"), ("bluenft", "blueNft")):
        if current in sources:
            sources[legacy] = sources[current]
    for key in ("vnuk", "joystick"):
        if key in sources and "nftWallets" in sources[key]:
            sources[key+"Nft"] = {"asOf": sources[key]["asOf"], "wallets": sources[key]["nftWallets"]}
    return {"sources": sources, "failed": failed}
