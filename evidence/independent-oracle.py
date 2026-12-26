"""Independent QA; does not modify candidate. Only synthetic cases."""
from fractions import Fraction
from decimal import Decimal
import random,json,sys,importlib.util,time,copy,hashlib
from pathlib import Path
src=Path(__file__).parent.parent/'pack/reconcile.py'
spec=importlib.util.spec_from_file_location('candidate',src);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
r=random.Random(93811);t=time.monotonic();n=20000;errs=[]
for i in range(n):
 gas=r.randint(0,30_000_000);price=r.randint(1,10**13);add=r.randint(0,10**17);quote=f'{r.randint(1,10000)}.{r.randint(0,999999):06d}';mode=['included','separate','unknown'][i%3]
 d={'id':f'S{i}','status':'failed' if i%2 else 'success','gas_unit':'gas','price_unit':'wei/gas','fee_unit':'wei','gas_used':str(gas),'effective_gas_price':str(price),'additional_mode':mode,'executed_at':'2026-01-02T00:00:00+00:00','quote':{'unit':'USD/ETH','price':quote,'asof':'2026-01-01T23:59:00+00:00'}}
 if mode=='separate':d['additional_wei']=str(add)
 try:
  x=m.row(d);e=gas*price;t0=e+(add if mode=='separate' else 0)
  assert int(x['execution_wei'])==e
  if mode=='unknown':assert not x['complete'] and 'total_wei' not in x
  else:
   assert x['complete'] and int(x['total_wei'])==t0
   assert Fraction(x['native_ETH'])==Fraction(t0,10**18)
   assert Fraction(x['usd'])==Fraction(t0,10**18)*Fraction(quote)
 except Exception as e:errs.append({'i':i,'error':str(e)})
base=json.loads((src.parent/'fixture.json').read_text())[0]
invalid=[]
for label,rec in [('non-object',None),('array',[]),('string','not object'),('quote_not_object',dict(base,quote=[])),('gas_bool',dict(base,gas_used=True)),('unknown_status',dict(base,status='pending')),('unknown_fee',dict(base,additional_mode='unknown')),('quote_zero',dict(base,quote=dict(base['quote'],price='0'))),('quote_stale',dict(base,quote=dict(base['quote'],asof='2000-01-01T00:00:00+00:00')))]:
 try:
  y=m.reconcile([rec]);invalid.append({'case':label,'outcome':y})
 except Exception as e:invalid.append({'case':label,'crash':type(e).__name__+': '+str(e)})
result={'candidate_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'independent_valid_cases':n,'matched':n-len(errs),'errors':errs,'adversarial':invalid,'seconds':time.monotonic()-t}
Path(__file__).with_name('QA_ORACLE.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
