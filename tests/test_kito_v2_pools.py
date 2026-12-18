import unittest
import json
from pathlib import Path
from unittest.mock import patch
import pools

class KitoPools(unittest.TestCase):
    def test_seed_matches_contract_and_does_not_zero_out_liquidity(self):
        seed=json.loads(Path('data/pool-crosscheck.json').read_text())
        pool=seed['groups'][0]['pools'][0]
        other=next(t for t in pool['tokens'] if t['metadata']['symbol']!='KITO')
        prior={'asOf':seed['checkedAt']-86400,'rows':[{'address':pool['address'],'token':other['address']['address'],'dex':'DeDust','symbol':other['metadata']['symbol'],'liquidityUsd':100,'asOf':seed['checkedAt']-86400}]}
        result=pools.merge_swap(prior,seed)
        self.assertEqual(len(result['rows']),21)
        self.assertEqual(result['rows'][0]['liquidityUsd'],100)
        self.assertTrue(result['rows'][0]['indexDisagreement'])
        self.assertEqual(result['rows'][0]['asOf'],prior['asOf'])
        self.assertEqual(result['crosscheck']['catalogueCount'],21)
        self.assertIn('BidAsk',{r['dex'] for r in result['rows']})
        self.assertEqual(pools.merge_swap(result,seed),result)

    def test_missed_pair_keeps_prior_data_if_unavailable(self):
        seed=json.loads(Path('data/pool-crosscheck.json').read_text())
        prior=pools.merge_swap({'asOf':seed['checkedAt']-86400,'rows':[]},seed)
        now=seed['checkedAt']+86400
        with patch.object(pools,'indexed',return_value=[]),patch.object(pools,'moon',return_value=[]),patch.object(pools,'tonco',side_effect=OSError()),patch.object(pools,'by_address',return_value=([],[prior['rows'][0]['address']])) as direct,patch.object(pools,'swap_catalog',side_effect=OSError()):
            result=pools.collect(now,prior)
        self.assertEqual(len(direct.call_args.args[1]),21)
        self.assertEqual(result['rows'],prior['rows'])
        self.assertIn('Swap.coffee',result['failed'])
        self.assertEqual(result['unresolved'],[prior['rows'][0]['address']])

    def test_identity_without_valuation_preserves_old_value(self):
        seed=json.loads(Path('data/pool-crosscheck.json').read_text())
        prior=pools.merge_swap({'asOf':seed['checkedAt']-86400,'rows':[]},seed)
        now=seed['checkedAt']+86400
        old=prior['rows'][0];old['liquidityUsd']=123
        found={**old,'liquidityUsd':None}
        with patch.object(pools,'indexed',return_value=[]),patch.object(pools,'moon',return_value=[]),patch.object(pools,'tonco',return_value=[]),patch.object(pools,'by_address',return_value=([found],[])),patch.object(pools,'swap_catalog',side_effect=OSError()):
            result=pools.collect(now,prior)
        row=result['rows'][0]
        self.assertEqual(row['liquidityUsd'],123)
        self.assertEqual(row['asOf'],old['asOf'])
        self.assertIn(row['address'],result['unresolved'])
