"""One-time KITO migration; run with the pinned factory on PYTHONPATH."""
import ast, base64, binascii, io, json, re, shutil, sys
from pathlib import Path
from scripts.discover_project import discover
from scripts.project_branding import prepare
from scripts.scaffold_observatory import scaffold

legacy, out, config = map(Path, sys.argv[1:])
config.mkdir(parents=True, exist_ok=True)
cfg = discover("EQCSLLVQ8qdhEqZUKaiKU7F6sVfnNPmQ4FsCpCo8olo795LP", "Freebielife", "KITO")
# The original observatory logo is preserved exactly, including if the token
# metadata image host is unavailable. This is the site's existing mark.
from PIL import Image
import cairosvg
svg=re.search(r'<a class="brand"[^>]*>(<svg.*?</svg>)', (legacy/"web/page.html").read_text(),re.S)[1]
svg=svg.replace('<svg ', '<svg xmlns="http://www.w3.org/2000/svg" ',1)
Image.open(io.BytesIO(cairosvg.svg2png(bytestring=svg.encode(),output_width=256,output_height=256))).save(config/"hero-logo.webp","WEBP",quality=95)
cfg.pop("_metadata_image",None)
cfg.update(logo_file="hero-logo.webp",logo_origin="project_website",logo_source="https://github.com/Freebielife/KITO/blob/backup-legacy-kito/web/page.html",flag_catalog_key="kito")
cfg["links"]["telegram"]="https://t.me/KitoCommunity"
cfg["links"]["website"] = "https://linktr.ee/kito_ton"
old = ast.parse((legacy/"badges.py").read_text())
values = {}
for n in old.body:
    if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id in ("AUTHOR","TOKENS","COLLECTIONS"):
        for node in ast.walk(n.value):
            if isinstance(node,ast.Name) and node.id=="AUTHOR":
                node.__class__=ast.Constant
                node.value=values["AUTHOR"]
        values[n.targets[0].id]=ast.literal_eval(n.value)
tokens, collections = values["TOKENS"], values["COLLECTIONS"]
def nft(key): return {"type":"nft_collection","collection":collections[key]}
def jet(key):
    master,inclusive,*threshold=tokens[key]
    return {"type":"jetton_min","master":master,"min_balance":(threshold or [200000])[0]+(not inclusive)}
def badge(key,label,ru,en,rules,icon=None,url=None,color="#76bfff"):
    b=dict(id=key,label=label,description_ru=ru,description_en=en,criteria=rules,color=color)
    if icon:
        file="badge-"+icon+".webp"
        shutil.copy2(legacy/"web"/file,config/file)
        b["icon_file"]=file
    if url and key in ("jvault","socool"): b["url"]=url
    return b
cfg["badges"]=[
 badge("author","Author NFT","NFT автора","Author NFT ownership",[nft("author")]),
 badge("blueNft".lower(),"🔵 NFT","NFT синей коллекции","Blue collection NFT",[nft("blueNft")],"blue"),
 badge("jvault","JVault","От 500 000 LUDOMAN в JVault, включая заявки на вывод","500,000+ LUDOMAN in JVault, including pending withdrawals",[nft("author")],"staking","https://jvault.xyz/staking/v2/stake/LUDOMAN"),
 badge("vnuk","VNUK","VNUK или NFT","VNUK balance or NFT",[jet("vnuk"),nft("vnukNft")],"vnuk","https://t.me/mRvnukICHlife"),
 badge("joystick","Joystick","JSI или NFT","JSI balance or NFT",[jet("joystick"),nft("joystickNft")],"joystick","https://t.me/joystickpro"),
 badge("phoenix","Phoenix","От 200 000 PHX","200,000+ PHX",[jet("phoenix")],"phoenix","https://t.me/PHXPW"),
 badge("arni","ARNI","Более 50 000 ARNI","Over 50,000 ARNI",[jet("arni")],"arni","https://t.me/TonArnold"),
 badge("napiwas","🍺 NAPIWAS","От 1 000 000 NAPIWAS","1,000,000+ NAPIWAS",[jet("napiwas")],url="https://t.me/NAPIWASofficial"),
]
raw="c66b350a646c1b7f6d2dc6c188e4562e224766c619ac667f1eaa18c12e6e5a7a"
body=bytes([17,0])+bytes.fromhex(raw)
friendly=base64.urlsafe_b64encode(body+binascii.crc_hqx(body,0).to_bytes(2,"big")).decode()
cfg["badges"].append(badge("socool",".socool.ton","Владение NFT субдомена socool.ton","Ownership of a socool.ton subdomain NFT",[{"type":"nft_collection","collection":friendly}],url="https://t.me/kitosocoolbot?startapp=ref_1147836539",color="#a887c2"))
(config/"project.json").write_text(json.dumps(cfg,ensure_ascii=False))
scaffold(config/"project.json",out)
# A staking position is not an NFT badge. Replace the scaffold placeholder
# before any collection is allowed to execute.
p=out/"badges.py"
code=p.read_text()
parts={n.name:ast.get_source_segment((legacy/"badges.py").read_text(),n) for n in old.body if isinstance(n,ast.FunctionDef)}
code += "\nfrom collections import defaultdict\nfrom urllib.parse import urlencode\nPOOL = 'EQANDE3kcYMMSkumPIuj0BWLi2kTTRXng6FSYrvRbEpUv877'\nPOOL_RAW = raw_friendly(POOL)\n"
code += "\n\n".join(parts[k] for k in ("position","discover","stake"))
code += """
BADGE_RULES.pop("jvault")
_base_refresh = refresh
def refresh(previous, now):
    result = _base_refresh(previous, now)
    last = previous.get("sources", {}).get("jvault", {})
    if last:
        result["sources"]["jvault"] = last
    if now - last.get("asOf", 0) >= 6*3600:
        try:
            result["sources"]["jvault"] = {"asOf": now, **stake(last)}
        except Exception as error:
            result["failed"].append("jvault")
            print("JVault verification unavailable:", type(error).__name__, flush=True)
    return result
"""
p.write_text(code)
p=out/"project.json"
project=json.loads(p.read_text())
for b in project["badges"]:
    if b["id"]=="jvault":
        b["criteria"]=[{"type":"jvault_position","pool":"EQANDE3kcYMMSkumPIuj0BWLi2kTTRXng6FSYrvRbEpUv877","min_balance":500000,"token":"LUDOMAN"}]
project["legacy_artwork"]=["web/cat-orbit.svg","web/ornaments.svg"]
p.write_text(json.dumps(project,ensure_ascii=False,indent=2))
# Preserve the original banner and repeating ornament as embedded artwork.
for name in ("cat-orbit.svg","ornaments.svg"):
    shutil.copy2(legacy/"web"/name,out/"web"/name)
p=out/"web/telegram-taste.css"
orn=base64.b64encode((out/"web/ornaments.svg").read_bytes()).decode()
cat=base64.b64encode((out/"web/cat-orbit.svg").read_bytes()).decode()
p.write_text(p.read_text()+f"""
body::before{{background-image:url("data:image/svg+xml;base64,{orn}")!important;background-repeat:repeat!important;background-size:342px auto!important;opacity:.55!important}}
.hero{{background-image:linear-gradient(90deg,#090e18dd,#090e1866),url("data:image/svg+xml;base64,{cat}")!important;background-position:center,right center!important;background-size:cover,auto 100%!important;background-repeat:no-repeat!important}}
.brandGlyph{{animation:kitoFlagWave 3.5s ease-in-out infinite;transform-origin:50% 50%}}
@keyframes kitoFlagWave{{0%,100%{{transform:rotate(-3deg)}}50%{{transform:rotate(3deg) translateY(-1px)}}}}
@media(prefers-reduced-motion:reduce){{.brandGlyph{{animation:none!important}}}}
""")
p=out/".github/workflows/update.yml"
p.write_text(p.read_text().replace("  workflow_dispatch:","  schedule:\n    - cron: '17,47 * * * *'\n  workflow_dispatch:"))
shutil.copy2(legacy/"docs/scheduler.md",out/"docs"/"scheduler.md") if (out/"docs").exists() else None
print("KITO scaffold generated",flush=True)
