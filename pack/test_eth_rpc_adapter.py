import copy
import json
from pathlib import Path
import unittest
from eth_rpc_adapter import adapt,normalize,quantity,no_duplicate_keys
FIX=json.loads(Path(__file__).with_name('rpc_fixture.json').read_text())
class AdapterTests(unittest.TestCase):
    def rec(self):return copy.deepcopy(FIX['result'])
    def test_documented_fields(self):
        got=adapt(FIX,1)['receipts'][0]
        self.assertEqual(got['normalized']['gas_used'],'46280')
        self.assertEqual(got['normalized']['effective_gas_price'],'24323197140')
        self.assertEqual(got['result']['execution_wei'],'1125677563639200')
        self.assertFalse(got['result']['complete'])
        self.assertNotIn('total_wei',got['result']);self.assertNotIn('usd',got['result'])
    def test_failed(self):
        r=self.rec();r['status']='0x0'
        self.assertEqual(adapt(r,1)['receipts'][0]['result']['status'],'failed')
        self.assertEqual(adapt(r,1)['receipts'][0]['result']['execution_wei'],'1125677563639200')
    def test_missing_fields(self):
        for k in ('type','status','gasUsed','transactionHash','effectiveGasPrice'):
            r=self.rec();del r[k];self.assertIsNone(adapt(r,1)['receipts'][0]['normalized'],k)
    def test_quantity_valid(self):
        self.assertEqual(quantity('0x0','q'),0)
        self.assertEqual(quantity('0x'+'f'*64,'q'),2**256-1)
    def test_quantity_bad(self):
        for v in ('0x00','0x01','0x','-0x1','1','0X1','0xA','0x'+'f'*65,1,True,None):
            with self.assertRaises(ValueError):quantity(v,'q')
    def test_status_unsupported(self):
        r=self.rec();r['status']='0x2';self.assertIsNone(adapt(r,1)['receipts'][0]['normalized'])
    def test_type_unsupported(self):
        for typ in ('0x3','0x4','0x7f'):
            r=self.rec();r['type']=typ;self.assertIsNone(adapt(r,1)['receipts'][0]['normalized'])
    def test_duplicate(self):
        malformed=self.rec();del malformed['gasUsed']
        result=adapt([self.rec(),malformed],1)['receipts']
        self.assertTrue(all(x['normalized'] is None and 'duplicate' in x['result']['reason'] for x in result))
    def test_chain_context(self):
        for v in (None,10,True,'1'):
            with self.assertRaises(ValueError):adapt(FIX,v)
        r=self.rec();r['chainId']='0xa';self.assertIsNone(adapt(r,1)['receipts'][0]['normalized'])
        r['chainId']='0x1';self.assertIsNotNone(adapt(r,1)['receipts'][0]['normalized'])
    def test_pending_or_error(self):
        for v in (None,{'jsonrpc':'2.0','result':None},{'jsonrpc':'2.0','error':{'code':-1}},[]):
            x=adapt(v,1)['receipts']
            if v!=[]:self.assertIsNone(x[0]['normalized'])
    def test_json_duplicate_keys(self):
        with self.assertRaises(ValueError): json.loads('{"gasUsed":"0x1","gasUsed":"0x2"}',object_pairs_hook=no_duplicate_keys)
    def test_malformed_hash(self):
        for h in ('0x1','0x'+'g'*64,'0x'+'A'*64,1):
            r=self.rec();r['transactionHash']=h;self.assertIsNone(adapt(r,1)['receipts'][0]['normalized'])
if __name__=='__main__':unittest.main()
