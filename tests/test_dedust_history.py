import unittest
from unittest.mock import patch
import dedust_history
import trades

class DeDustHistoryTest(unittest.TestCase):
    def test_verified_swap_log_with_exact_amounts(self):
        tx={"hash":"92f8f6841b3ef76ec0219094534b5e81e764a5204f42915ff2a072bf9f29a3eb","lt":119686926000034,"utime":1795888773,"success":True,"aborted":False,"out_msgs":[{"msg_type":"ext_out_msg","op_code":"0x9c610de3","decoded_body":{"asset_in":{"sum_type":"Native"},"asset_out":{"sum_type":"Jetton","jetton":{"workchain_id":0,"address":dedust_history.MASTER[2:]}},"amount_in":"4132382248","amount_out":"73516391842579","field4":{"sender_addr":"0:f59582f8571bc8f9629dbcef46d7a5d8e787a777831cf1a028431ceb0bee0b38"}}}]}
        row=dedust_history._trade(tx)
        self.assertEqual(row['tokenAmount'],'73516.391842579')
        self.assertEqual(row['ton'],'4.132382248')
        self.assertEqual(row['pool'],dedust_history.POOL)
        self.assertEqual(row['source'],'pool_swap_log')
        self.assertEqual(row['lt'],str(tx['lt']))
        self.assertIsNone(dedust_history._trade({**tx,'aborted':True}))

    def test_dedust_records_are_not_duplicated_from_event_index(self):
        old={'tx':'a'*64,'time':100,'lt':'1','pool':dedust_history.POOL}
        verified={**old,'tx':'b'*64,'source':'pool_swap_log'}
        with patch.object(dedust_history,'collect',return_value=([verified],1)), patch.object(trades,'collect_pool',return_value=({},1)) as event_source:
            result=trades.collect({'rows':[old],'asOf':100,'since':1},1,200)
        self.assertEqual(result['rows'],[verified])
        self.assertTrue(all(call.args[0]!=dedust_history.POOL for call in event_source.call_args_list))
