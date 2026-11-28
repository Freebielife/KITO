# Kito Observatory

## О проекте / токене

Kito , the most cool cat on $TON

Самоописание из метаданных токена; заявления проекта не проверены независимо.

Источники (проверены 2026-11-28):

- <https://tonapi.io/v2/jettons/EQCSLLVQ8qdhEqZUKaiKU7F6sVfnNPmQ4FsCpCo8olo795LP>

Generated from https://github.com/Freebielife/TON-Observatory-Template.

Run python3 -m scripts.refresh_observatory; python3 build.py; python3 verify.py.
Publish index.html in TON Sites only after independent on-chain verification.
The live JSON preserves the verified full history; the bundled HTML retains a compact recent offline fallback. Live data, including the full verified history, loads from this repository.

DeDust history is read from the exact pool contract's successful transaction swap logs (opcode `0x9c610de3`) with predecessor-hash continuity checks. The generic TonAPI swap-action index misses some valid operations for this pool. STON.fi is indexed through successful direct TON/KITO swap actions. These representations are never combined for the same pool. Example direct swap proof: https://tonapi.io/v2/blockchain/transactions/92f8f6841b3ef76ec0219094534b5e81e764a5204f42915ff2a072bf9f29a3eb
Only native TON swap pairs supported. Locks, staking and custom project NFT badges are configured through project.json and verified against TonAPI.
Configure your GitHub workflow scheduler before launch.

Foundation version: 1.3.0. Holders show 10, expandable to top 20.
`project.json` is the per-project specification. Contract/pool/precision changes require regenerating from the factory; do not reuse another token's snapshot.
Run `python3 build.py` for an atomic bundle and `build/report.json` size report.
No external fonts, scripts or images are needed to render the saved page. Fresh data checks and manual wallet lookups require network access.
Cloudflare dispatch registration and GitHub repository access remain separate deployment steps. No credentials go into HTML.

KITO-only features: original cat banner and ornamental background, verified .socool.ton ownership, legacy cross-token/JVault badges. See [scheduler](docs/scheduler.md).
