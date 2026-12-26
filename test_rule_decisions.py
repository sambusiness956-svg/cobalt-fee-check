import copy,json,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'pack'))
from reconcile import reconcile
from rule_decisions import annotate,category
FIX=json.loads((ROOT/'pack/fixture.json').read_text())
EV=ROOT/'evidence'
class RuleTests(unittest.TestCase):
    def assertRules(self,rec,c,rules):
        got=annotate(reconcile([rec])[0],EV)
        self.assertEqual(got['category'],c)
        self.assertEqual([r['rule_id'] for r in got['applicable_rules']],rules)
        for r in got['applicable_rules']:
            expected=json.loads((EV/(r['topic']+'.expected.json')).read_text())
            self.assertEqual(r['expected_object'],expected['top_object'])
            self.assertEqual(r['pack'],expected['pack'])
            self.assertTrue(r['bundle_sha256'].startswith('sha256-'))
    def test_full(self): self.assertRules(FIX[0],'full',['EXECUTION','FEE_COMPONENTS','QUOTE_VALID'])
    def test_failure_native_total(self):self.assertRules(FIX[1],'native_total',['EXECUTION','FAILED','FEE_COMPONENTS','QUOTE_ABSENT'])
    def test_unknown_fee(self):self.assertRules(FIX[2],'native_subtotal',['EXECUTION','FEE_UNKNOWN'])
    def test_status(self):self.assertRules(dict(FIX[0],status='pending'),'hold',['STATUS'])
    def test_units(self):self.assertRules(dict(FIX[0],price_unit='ETH/gas'),'hold',['UNITS_QUANTITY'])
    def test_fee_mismatch(self):self.assertRules(dict(FIX[0],reported_total_wei='1'),'hold',['FEE_INCONSISTENT'])
    def test_duplicate(self):
        for r in reconcile([FIX[0],copy.deepcopy(FIX[0])]):
            self.assertEqual([x['rule_id'] for x in annotate(r,EV)['applicable_rules']],['DUPLICATE_ID'])
    def test_future_and_stale(self):
        for ts in ('2026-01-03T00:00:00+00:00','2000-01-01T00:00:00+00:00'):
            r=copy.deepcopy(FIX[0]);r['quote']['asof']=ts
            self.assertRules(r,'native_total',['EXECUTION','FEE_COMPONENTS','QUOTE_WITHHELD'])
    def test_no_invented_citation(self):
        got=annotate(reconcile([None])[0],EV)
        self.assertTrue(got['unmapped_guard']);self.assertEqual(got['applicable_rules'],[])
if __name__=='__main__':unittest.main()
