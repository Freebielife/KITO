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

Foundation version: 2.0.0 (KITO-specific migration). Holders show 10, expandable to top 20.
`project.json` is the per-project specification. Contract/pool/precision changes require regenerating from the factory; do not reuse another token's snapshot.
Run `python3 build.py` for an atomic bundle and `build/report.json` size report.
No external fonts, scripts or images are needed to render the saved page. Fresh data checks and manual wallet lookups require network access.
Cloudflare dispatch registration and GitHub repository access remain separate deployment steps. No credentials go into HTML.

KITO-only features: original cat banner and ornamental background, verified .socool.ton ownership and Blue NFT badge; retired cross-token badge collectors. See [scheduler](docs/scheduler.md).

### Observatory 2.0 — KITO exceptions (18 Dec 2026)

- Keep KITO original banner, artwork, site backdrop and its dedicated `update.yml` dispatch schedule. No migration to the shared runner or change of credentials.
- The banner has the project channel and token-specific Kito Trade; the same purchase link is present by the contract. Community links include the subdomain mint bot and unflagged Linktree.
- Daily pool scans also recheck missing known contracts by address. Swap.coffee REST is supplementary; if an optional repository `SWAP_COFFEE_API_KEY` is configured it is passed only to the collector. Preserve earlier proof when an index omits a pair, reports zero without reserve proof, or fails.
- `data/pool-crosscheck.json`: read-only MCP crosscheck, address search (trusted=false), one page of 21 pools; token stats had 21 pools and top 10 volume rows. Swap.coffee returned TVL=0 while several independently indexed rows had nonzero values. Treat as disputed, not empty; show source/time and do not use disputed TVL for valuations. BidAsk and TONCO identities added separately; no new pools enter the price/trade history without swap verification.
- Daily master burn and zero-address transfer scans; zero address coverage starts from genesis on migration if prior coverage metadata is absent. User-facing lower-bound notation until completeness is confirmed.
- Remove specified foreign badges from the guide, filter, ranking, and collectors; retain Blue NFT (not requested for removal), OG, +888, four-digit domains, burn, and verified socool subdomains. Empty retired-source tombstones allow legacy HTML to continue receiving snapshots without retaining previous foreign owners.
