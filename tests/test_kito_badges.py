import unittest
from unittest.mock import patch
import badges

class KitoBadges(unittest.TestCase):
    def test_only_explicit_collections_refreshed(self):
        now=2_000_000_000
        prior={'sources':{'author':{'wallets':{'old':True},'asOf':now-1}}}
        with patch.object(badges,'nft_owners',return_value={'blue':True}) as read, patch.object(badges,'subdomains',return_value={'cat':{'cat.socool.ton'}}):
            result=badges.refresh(prior,now)
        self.assertEqual(read.call_count,1)
        self.assertEqual(result['sources']['socool']['wallets'],{'cat':['cat.socool.ton']})
        self.assertEqual(result['sources']['bluenft']['wallets'],{'blue':True})
        for name in ('author','jvault','vnuk','joystick','phoenix','arni','napiwas','staking'):
            self.assertEqual(result['sources'][name]['wallets'],{})
            self.assertTrue(result['sources'][name]['retired'])
