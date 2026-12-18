"""TON/DNS/Fragment and project-configured badge proofs. No foreign NFTs."""
import base64
import binascii
import re
import time
from assets import fetch, raw_address
from domains import pages, owned, check_queue

ZERO = "0:" + "0" * 64
FRAGMENT_NUMBERS = "0:0e41dc1dc3c9067ed24248580e12b3359818d83dee0304fabcf80845eafafdb2"

BADGE_RULES = {'bluenft': {'criteria': [{'type': 'nft_collection', 'collection': 'EQBmoucipH0QT_qpd361W-9zUlyFsSl1FD1GIY0AfXdpPQW8'}], 'match': 'any'}}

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
    sources = {key: old[key] for key in ("bluenft", "socool") if key in old}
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

    stage("bluenft", lambda _: {"wallets": nft_owners(BADGE_RULES["bluenft"]["criteria"][0]["collection"], False)})
    stage("socool", lambda _: {"wallets": {w: sorted(names) for w, names in subdomains().items()}})
    # Preserve only the Blue NFT alias for older published clients.
    if "bluenft" in sources:
        sources["blueNft"] = sources["bluenft"]
    # Tombstones let previously deployed HTML continue accepting the live JSON;
    # no old badge owners are stored or queried.
    for key in ("author", "jvault", "staking", "vnuk", "vnukNft", "joystick", "joystickNft", "phoenix", "arni", "napiwas"):
        sources[key] = {"asOf": now, "wallets": {}, "retired": True}
    return {"sources": sources, "failed": failed}
