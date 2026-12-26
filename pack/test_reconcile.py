import copy, json, unittest
from decimal import Decimal
from pathlib import Path
from reconcile import reconcile, row, parse_records
FIXTURE=json.loads(Path(__file__).with_name('fixture.json').read_text())
class FeeChecks(unittest.TestCase):
    def base(self): return copy.deepcopy(FIXTURE[0])
    def test_exact(self):
        got=row(self.base()); self.assertEqual(got['execution_wei'],'42000000000000'); self.assertEqual(got['total_wei'],'48000000000000'); self.assertEqual(Decimal(got['usd']),Decimal('0.12'))
    def test_failure_cost(self): self.assertEqual(row(FIXTURE[1])['total_wei'],'42000000000000')
    def test_unknown(self): self.assertNotIn('total_wei',row(FIXTURE[2]))
    def test_future(self):
        r=self.base(); r['quote']['asof']='2026-01-03T00:00:00+00:00'; self.assertNotIn('usd',row(r))
    def test_mismatch(self):
        r=self.base(); r['reported_total_wei']='0'; self.assertFalse(reconcile([r])[0]['complete'])
    def test_included(self):
        r=self.base(); r['additional_mode']='included'; self.assertFalse(reconcile([r])[0]['complete'])
    def test_duplicates(self): self.assertTrue(all(not r['complete'] for r in reconcile([self.base(),self.base()])))
    def test_missing_status(self):
        r=self.base(); del r['status']; self.assertFalse(reconcile([r])[0]['complete'])
    def test_missing_additional(self):
        r=self.base(); del r['additional_wei']; self.assertFalse(reconcile([r])[0]['complete'])
    def test_bad_units(self):
        r=self.base(); r['price_unit']='ETH/gas'; self.assertFalse(reconcile([r])[0]['complete'])
    def test_invalid_integer(self):
        for x in ('1e5','-1','1.2','NaN',1,True,'001'):
            r=self.base(); r['gas_used']=x; self.assertFalse(reconcile([r])[0]['complete'])
    def test_bad_rows(self):
        for bad in (None, [], 'x'): self.assertFalse(reconcile([bad])[0]['complete'])
    def test_quote_types(self):
        for bad in (None, [], {'unit':'USD/ETH','price':10}):
            r=self.base();r['quote']=bad;g=reconcile([r])[0];self.assertTrue(g['complete']);self.assertNotIn('usd',g)
    def test_stale(self):
        r=self.base();r['quote']['asof']='2000-01-01T00:00:00+00:00';g=row(r);self.assertTrue(g['complete']);self.assertNotIn('usd',g)
    def test_zero_quote(self):
        r=self.base();r['quote']['price']='0';self.assertNotIn('usd',row(r))
    def test_high_precision(self):
        from fractions import Fraction
        r=self.base();r.update(gas_used='9'*78,effective_gas_price='9'*78,additional_wei='9'*78);del r['reported_total_wei'];r['quote']['price']='9'*30+'.'+'9'*18
        got=row(r)
        self.assertEqual(Fraction(got['usd']),Fraction(int('9'*78)**2+int('9'*78),10**18)*Fraction(r['quote']['price']))
    def test_strict_json_top_and_nested_keys(self):
        for raw in ('[{"gas_used":"1","gas_used":"2"}]','[{"quote":{"price":"1","price":"2"}}]'):
            with self.assertRaisesRegex(ValueError,'duplicate JSON object key'): parse_records(raw)
    def test_strict_json_nonstandard_constant_and_object(self):
        for raw in ('[NaN]','[Infinity]','[-Infinity]','{"id":"one"}'):
            with self.assertRaises(ValueError): parse_records(raw)
    def test_cli_duplicate_keys_fails_without_amounts(self):
        import subprocess,tempfile,sys
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'duplicate.json';p.write_text('[{"gas_used":"2","gas_used":"3"}]')
            proc=subprocess.run([sys.executable,str(Path(__file__).with_name('reconcile.py')),str(p)],capture_output=True,text=True)
            self.assertNotEqual(proc.returncode,0)
            self.assertEqual(proc.stdout,'')
            self.assertIn('duplicate JSON object key',proc.stderr)
if __name__=='__main__': unittest.main()
