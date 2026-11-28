"""Rebuild direct DeDust swap logs and retain separately verified STON.fi rows."""
import json
import time
from pathlib import Path
import dedust_history
import trade_history
import trades
from scripts.refresh_observatory import SNAPSHOT, save

def reindex():
    snapshot=json.loads(SNAPSHOT.read_text())
    previous=snapshot['trades']
    cutoff=max(1,int(time.time())-trade_history.YEAR)
    state=dict(previous.get('dedustState', {}))
    rows=[r for r in previous['rows'] if r.get('pool')==dedust_history.POOL and r.get('source')=='pool_swap_log']
    # Save a separate resumable checkpoint; do not replace a good published snapshot
    # with a partial alternative representation if the archive is unavailable.
    checkpoint=Path('build/dedust-checkpoint.json')
    checkpoint.parent.mkdir(exist_ok=True)
    if checkpoint.is_file() and not rows:
        prior=json.loads(checkpoint.read_text())
        rows,state=prior['rows'],prior['state']
    for _ in range(60):
        if state.get('reachedCutoff'):
            break
        rows,covered=dedust_history.collect(rows,cutoff,state,backfill_pages=20)
        checkpoint.write_text(json.dumps({'rows':rows,'state':state},separators=(',',':')))
        print('Verified DeDust logs:',len(rows),'coverage since',covered,'complete',state['reachedCutoff'],flush=True)
    assert state.get('reachedCutoff'), 'Direct pool archive is not yet complete'
    ston=[r for r in previous['rows'] if r['pool']!=dedust_history.POOL]
    prior={**previous,'rows':rows+ston,'dedustState':state,'dedustSince':cutoff}
    now=int(time.time())
    snapshot['trades']=trades.collect(prior,cutoff,now,max_pages=35)
    assert not trade_history.refresh(snapshot,now), 'Failed to verify combined history'
    assert snapshot['tradeHistory']['complete'], 'Combined history is incomplete'
    snapshot['updated']=int(time.time())
    snapshot['errors']=[key for key in snapshot['errors'] if key not in ('trades','tradeHistory')]
    save(snapshot)
    print('Verified combined swaps:',len(snapshot['trades']['rows']),'DeDust direct logs:',sum(r['pool']==dedust_history.POOL for r in snapshot['trades']['rows']),flush=True)

if __name__=='__main__':
    reindex()
