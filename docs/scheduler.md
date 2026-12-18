# KITO refresh

Existing cron-job.org dispatch: POST to `https://api.github.com/repos/Freebielife/KITO/actions/workflows/update.yml/dispatches` with `{"ref":"main"}` at :07 and :37 UTC. Keep the existing credential in the scheduler, never publish it. Actions workflow path remains `update.yml`. Scheduled dispatches observed in the previous KITO workflow on 28 Nov 2026. Confirm a post-migration dispatch separately.

18 December 2026: KITO v2.0 keeps the path and separate external dispatch. Current repository evidence confirms 30-minute GitHub workflow_dispatch runs; no Cloudflare token inspection or change. Daily pools and burns are enforced inside the collector, independent of these dispatches. Optional Swap.coffee key is scoped to this repo and is not embedded. Test branch is read-only and never publishes the snapshot.
