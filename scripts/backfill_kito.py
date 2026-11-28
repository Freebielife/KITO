"""One-time/resumable full KITO native swap backfill."""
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
