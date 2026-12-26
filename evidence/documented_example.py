"""Public documentation example, only factual fields; not an independent on-chain verification."""
import json,importlib.util
from fractions import Fraction
from pathlib import Path
src=Path(__file__).parent.parent/'pack/reconcile.py'
spec=importlib.util.spec_from_file_location('candidate',src);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
receipt={'gasUsed':'0xb4c8','effectiveGasPrice':'0x5a9c688d4','status':'0x1','type':'0x2'}
g,p=int(receipt['gasUsed'],16),int(receipt['effectiveGasPrice'],16)
r={'id':'ethereum-documentation-example','gas_used':str(g),'effective_gas_price':str(p),'status':'success','gas_unit':'gas','price_unit':'wei/gas','fee_unit':'wei','additional_mode':'unknown'}
x=m.row(r);assert int(x['execution_wei'])==g*p and not x['complete'] and 'usd' not in x
result={'source':'https://ethereum.org/en/developers/docs/apis/json-rpc/#eth_gettransactionreceipt','source_kind':'official documentation example; not chain-verified; factual fields only', 'source_fields':receipt,'normalized':r,'result':x,'independent_fraction_eth':str(Fraction(g*p,10**18))}
Path('DOCUMENTED_EXAMPLE.json').write_text(json.dumps(result,indent=2));print(result)
