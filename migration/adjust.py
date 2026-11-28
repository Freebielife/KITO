"""KITO-only migration adjustments after canonical scaffold generation."""
import ast
import json
import re
import shutil
import sys
from pathlib import Path

legacy, out = map(Path, sys.argv[1:])

def change(path, old, new):
    p = out / path
    s = p.read_text()
    if old not in s:
        raise ValueError(f'Missing migration marker: {path}: {old[:80]}')
    p.write_text(s.replace(old, new, 1))

project_path = out / 'project.json'
project = json.loads(project_path.read_text())
urls = {'vnuk':'https://t.me/mRvnukICHlife', 'joystick':'https://t.me/joystickpro',
        'phoenix':'https://t.me/PHXPW', 'arni':'https://t.me/TonArnold',
        'napiwas':'https://t.me/NAPIWASofficial'}
for badge in project['badges']:
    key = badge['id']
    if key in urls:
        badge['url'] = urls[key]
    if key in ('vnuk', 'arni'):
        badge['criteria'][0].update(min_balance=200000 if key=='vnuk' else 50000, inclusive=False)
    if key == 'phoenix':
        badge['label'] = 'Phoenix'
project['methodology']['history'] = 'Verified successful native TON swaps in the two configured pools; up to 366 days, explicit partial coverage. Full snapshot is loaded online; embedded snapshot retains recent operations only.'
project['methodology']['burns'] = 'Accepted burn notifications and confirmed zero-address transfers, independently rebuilt from indexed chain history.'
project_path.write_text(json.dumps(project, ensure_ascii=False, indent=2))

# Retain exactly the original thresholds (one base unit over, not one whole token).
# Preserve the original author NFT item link and the socool collection resolver.
p = out / 'badges.py'
s = p.read_text()
rules = {b['id']:{'criteria':b['criteria'],'match':b.get('match','any')} for b in project['badges'] if b['id'] not in ('jvault','socool')}
s = re.sub(r'^BADGE_RULES = .*$', 'BADGE_RULES = '+repr(rules), s, count=1, flags=re.M)
start = s.index('def refresh(previous, now):')
end = s.index('def raw_friendly(', start)
s = s[:start] + s[end:]
s = s[:s.index('BADGE_RULES.pop("jvault")')]
old_domains = (legacy/'domains.py').read_text()
subdomains = next(ast.get_source_segment(old_domains, n) for n in ast.parse(old_domains).body if isinstance(n,ast.FunctionDef) and n.name=='subdomains')
s += '\nSOCOOL = "0:c66b350a646c1b7f6d2dc6c188e4562e224766c619ac667f1eaa18c12e6e5a7a"\nSUB = re.compile(r"[a-z0-9_-]+\\.socool\\.ton")\n' + subdomains
s += '''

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
'''
p.write_text(s)

app = out/'web/app.js'
s=app.read_text()
defs=[{k:b[k] for k in ('id','label','description_ru','description_en','url','color') if k in b} for b in project['badges']]
s=re.sub(r'const customBadgeDefs=.*?;\n',lambda _: 'const customBadgeDefs='+json.dumps(defs,ensure_ascii=False,separators=(',',':'))+';\n',s,count=1)
s=s.replace('const badge=definition.url?link(definition.url,""):el("span");', '''const value=proof.wallets[wallet];
    let target=definition.url;
    if(definition.id==="author"&&typeof value==="string")target="https://getgems.io/collection/EQAhaFPX9zIBVYe_vfy3dudCkxJDjSoMjj59KndtHKcqo3iy/"+explorerAddress(value,true);
    const badge=target?link(target,""):el("span");
    const label=definition.id==="socool"&&Array.isArray(value)&&value.length?value[0].replace(/\\.socool\\.ton$/,"")+(value.length>1?" +"+(value.length-1):""):definition.label;
    badge.dataset.badgeId=definition.id;''')
s=s.replace('badge.append(el("span",definition.label,"badgeLabel"));','badge.append(el("span",label,"badgeLabel"));')
s=s.replace('badge.title=(lang==="ru"?definition.description_ru:definition.description_en);','badge.title=(lang==="ru"?definition.description_ru:definition.description_en)+(definition.id==="socool"&&Array.isArray(value)?" · "+value.join(", "):"");')
app.write_text(s)
with (out/'web/telegram-taste.css').open('a') as f:
    f.write('''\n.customBadge[data-badge-id="author"]{border-color:transparent;background:linear-gradient(#202939,#202939) padding-box,linear-gradient(105deg,#508eff,#dce5ee,#508eff) border-box;background-size:100% 100%,200% 100%;animation:projectBadgeGlow 5s ease-in-out infinite alternate}\n@media(prefers-reduced-motion:reduce){.customBadge[data-badge-id="author"]{animation:none!important}}\n''')

change('scripts/refresh_observatory.py', 'now - 7 * 86400', '1')
change('observatory.py', 'now - 7 * 86400', '1')
change('scripts/refresh_observatory.py', 'interval=6*3600)\n    stage("domains"', 'interval=1800)\n    stage("domains"')
change('scripts/refresh_observatory.py', 'trade_history.refresh(snap, now, save=save)', 'trade_history.refresh(snap, now, page_budget=20, save=save)')

# Keep legacy snapshot consumption working while not making the standalone page heavy.
p=out/'scripts/project_runtime.py'
with p.open('a') as f:
    f.write('''

_decorate = decorate_snapshot
def decorate_snapshot(snapshot, project):
    _decorate(snapshot, project)
    for section, key in (("holders", "holders"), ("trades", "rows"), ("burns", "rows"), ("zeroBurns", "rows")):
        for row in snapshot.get(section, {}).get(key, []):
            if "tokenAmount" in row:
                row["kito"] = row["tokenAmount"]
    source = snapshot.get("badges", {}).get("sources", {}).get("socool", {})
    if source.get("asOf"):
        for wallet, row in snapshot.get("domains", {}).get("byWallet", {}).items():
            row.update(sub=source["wallets"].get(wallet, []), subAt=source["asOf"])


def embedded_snapshot(snapshot):
    """Offline fallback: recent verified rows, with honest coverage; full JSON stays online."""
    import copy
    result = copy.deepcopy(snapshot)
    trades = result.get("trades")
    if trades and trades.get("rows"):
        rows = trades["rows"]
        floor = max(trades["since"], trades["asOf"] - 30*86400)
        clipped = [r for r in rows if r["time"] >= floor]
        if len(clipped) > 2000:
            floor = clipped[1999]["time"] + 1
            clipped = [r for r in clipped if r["time"] >= floor]
        if len(clipped) < len(rows):
            trades.update(rows=clipped, since=floor)
            if "tradeHistory" in result:
                result["tradeHistory"]["complete"] = False
            result["embeddedPartialHistory"] = True
    visible = {r["wallet"] for section, key in (("holders", "holders"), ("trades", "rows"), ("burns", "rows"), ("zeroBurns", "rows")) for r in result.get(section, {}).get(key, [])}
    for section in ("domains", "identity", "fragmentNumbers"):
        part = result.get(section, {})
        if "byWallet" in part:
            part["byWallet"] = {w:r for w,r in part["byWallet"].items() if w in visible}
    for source in result.get("badges", {}).get("sources", {}).values():
        if "wallets" in source:
            source["wallets"] = {w:r for w,r in source["wallets"].items() if w in visible}
        source.pop("positions", None)
        source.pop("nftWallets", None)
    for section, key in (("holders", "holders"), ("trades", "rows"), ("burns", "rows"), ("zeroBurns", "rows")):
        for row in result.get(section, {}).get(key, []):
            row.pop("kito", None)
    return result
''')
change('build.py','from scripts.project_runtime import publish_html','from scripts.project_runtime import publish_html, embedded_snapshot')
change('build.py','payload = json.dumps(snapshot,','payload = json.dumps(embedded_snapshot(snapshot),')
change('verify.py','assert payload and json.loads(payload[1]) == snapshot','from scripts.project_runtime import embedded_snapshot\nassert payload and json.loads(payload[1]) == embedded_snapshot(snapshot)')

# Save the exact old JVault tests, independent of the template test suite.
tests=(legacy/'tests/test_badges.py').read_text()
tests=tests[tests.index('    def test_position_includes_pending_withdrawals'):]
(out/'tests/test_kito_badges.py').write_text('import unittest\nfrom unittest.mock import patch\nimport badges\n\nclass KitoBadges(unittest.TestCase):\n'+tests)

# Backfill can be resumed from the per-pool checkpoint without resetting live data.
(out/'scripts/backfill_kito.py').write_text('''"""One-time/resumable full KITO native swap backfill."""
import json
import time
import trade_history
from scripts.refresh_observatory import SNAPSHOT, save
snapshot=json.loads(SNAPSHOT.read_text())
assert snapshot.get("trades", {}).get("rows"), "Recent verified trades required"
failures=0
for _ in range(40):
    if snapshot.get("tradeHistory", {}).get("complete"):
        break
    failed=trade_history.refresh(snapshot,int(time.time()),page_budget=20,save=save)
    failures=failures+1 if failed else 0
    if failures>=3:
        raise RuntimeError("Historical API failed repeatedly; checkpoint retained")
    if failed:
        time.sleep(5)
assert snapshot.get("tradeHistory", {}).get("complete"), "History remains partial; resume backfill"
print("Verified historical trades:",len(snapshot["trades"]["rows"]),"since",snapshot["trades"]["since"],flush=True)
''')
qa=legacy/'migration/qa.cjs'
shutil.copy2(qa,out/'tests/browser-smoke.cjs')

docs=out/'docs';docs.mkdir(exist_ok=True)
(docs/'scheduler.md').write_text('''# KITO refresh\n\nExisting cron-job.org dispatch: POST to `https://api.github.com/repos/Freebielife/KITO/actions/workflows/update.yml/dispatches` with `{"ref":"main"}` at :07 and :37 UTC. Keep the existing credential in the scheduler, never publish it. Actions workflow path remains `update.yml`. Scheduled dispatches observed in the previous KITO workflow on 28 Nov 2026. Confirm a post-migration dispatch separately.\n''')
p=out/'README.md'
s=p.read_text().replace('The initial snapshot is EMPTY: no market data is claimed.','The live JSON preserves the verified full history; the bundled HTML retains a compact recent offline fallback. Live data, including the full verified history, loads from this repository.')
p.write_text(s+'\nKITO-only features: original cat banner and ornamental background, verified .socool.ton ownership, legacy cross-token/JVault badges. See [scheduler](docs/scheduler.md).\n')
