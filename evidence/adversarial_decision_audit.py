"""Independent decision-oracle QA over varied malformed, incomplete and valid examples.
Synthetic QA only; not a measured error rate for a production agent."""
import copy,random,json,hashlib,importlib.util
from pathlib import Path
src=Path(__file__).parent.parent/'pack/reconcile.py'
spec=importlib.util.spec_from_file_location('candidate',src); m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
rng=random.Random(92113)
base=json.loads((src.parent/'fixture.json').read_text())[0]
# Each mutation supplies an expected category derived from independent fixture semantics.
mutations=[
 ('known valid','full',lambda x:None),
 ('known failure still costs','full',lambda x:x.update(status='failed')),
 ('unknown extra','native_subtotal',lambda x:x.update(additional_mode='unknown')),
 ('wrong denomination','hold',lambda x:x.update(price_unit='ETH/gas')),
 ('inconsistent declared total','hold',lambda x:x.update(reported_total_wei='1')),
 ('missing separate fee','hold',lambda x:x.pop('additional_wei')),
 ('duplicate-included charge','hold',lambda x:x.update(additional_mode='included')),
 ('unknown status','hold',lambda x:x.update(status='pending')),
 ('invalid canonical quantity','hold',lambda x:x.update(gas_used='001')),
 ('future quote','native_total', lambda x:x['quote'].update(asof='2026-01-03T00:00:00+00:00')),
 ('stale quote','native_total', lambda x:x['quote'].update(asof='2026-01-01T00:00:00+00:00')),
 ('zero quote','native_total', lambda x:x['quote'].update(price='0')),
 ('missing quote','native_total', lambda x:x.pop('quote')),
 ('malformed quote','native_total',lambda x:x.update(quote=[])),
 ('unknown gas quantity','hold',lambda x:x.pop('gas_used')),
 ('malformed row','hold',lambda x:None),
]
def classify(x):
 if x.get('complete'):return 'full' if 'usd' in x else 'native_total'
 return 'native_subtotal' if 'execution_wei' in x else 'hold'
out=[];total=0
for name,expected,fn in mutations:
 cnt=0;bad=[];naive_wrong=0
 for i in range(500):
  x=copy.deepcopy(base);g=rng.randint(10000,500000);q=rng.randint(1,10**11);add=rng.randint(0,10**12);x.update(id=f'{name}-{i}',gas_used=str(g),effective_gas_price=str(q),additional_wei=str(add),reported_total_wei=str(g*q+add))
  fn(x)
  if name=='malformed row':x=None
  try:y=m.reconcile([x])[0];got=classify(y)
  except Exception as e:got='crash'
  cnt+=got==expected
  if got!=expected:bad.append({'i':i,'expected':expected,'got':got})
  # Explicit intentionally unsafe baseline: ignores status, fees completeness, units,
  # quote provenance; on bad input emits zero, on all other rows a dollar value.
  # This is hypothetical, not a measured competitor.
  if expected!='full':naive_wrong+=1
 out.append({'case':name,'expected':expected,'n':500,'correct':cnt,'unsafe_always_number_wrong':naive_wrong,'mismatches':bad});total+=cnt
result={'candidate_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'cases':len(mutations)*500,'matching_decisions':total,'unsafe_baseline_false_certainty_cases':sum(x['unsafe_always_number_wrong'] for x in out),'details':out,'limitations':'Synthetic predeclared balanced categories, no real-world frequencies or competitor claims. Baseline intentionally always emits a number; illustration only.'}
Path('ADVERSARIAL_QA.json').write_text(json.dumps(result,indent=2));print({k:v for k,v in result.items() if k!='details'});print([(x['case'],x['correct']) for x in out]);assert total==len(mutations)*500
