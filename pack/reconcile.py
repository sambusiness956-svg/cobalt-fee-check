"""Small, dependency-free EVM-style receipt arithmetic demonstrator. No network."""
from decimal import Decimal, localcontext
import re, json, sys
from pathlib import Path
from datetime import datetime
import hashlib

def uint(value):
    if not isinstance(value, str) or not re.fullmatch(r'0|[1-9][0-9]{0,77}', value):
        raise ValueError("noncanonical unsigned integer")
    return int(value)

def ts(v):
    x = datetime.fromisoformat(v)
    if x.tzinfo is None: raise ValueError("timestamp needs timezone")
    return x

def row(r):
    if not isinstance(r,dict): raise ValueError('record must be an object')
    if not isinstance(r.get('id'),str) or not r['id']: raise ValueError("missing id")
    if type(r.get('status')) is not str or r['status'] not in ('success','failed'): raise ValueError("unknown status")
    if r.get('gas_unit') != 'gas' or r.get('price_unit') != 'wei/gas' or r.get('fee_unit') != 'wei': raise ValueError("incompatible units")
    execution = uint(r['gas_used'])*uint(r['effective_gas_price'])
    out = {'id':r['id'],'status':r['status'],'execution_wei':str(execution),'complete':False}
    mode = r.get('additional_mode')
    if mode == 'unknown': return out|{'reason':'missing additional fee classification'}
    if mode == 'included':
        if 'additional_wei' in r: raise ValueError("included fee must not be added")
        total = execution
    elif mode == 'separate':
        total = execution+uint(r['additional_wei'])
    else: raise ValueError("invalid or absent additional mode")
    if 'reported_total_wei' in r and uint(r['reported_total_wei']) != total: raise ValueError("reported total mismatch")
    with localcontext() as c:
        c.prec = 260
        native = Decimal(total)/Decimal(10**18)
        out |= {'complete':True,'total_wei':str(total),'native_ETH':str(native)}
        if 'quote' in r:
            q = r['quote']
            if not isinstance(q,dict): return out|{'fiat_reason':'quote must be an object'}
            if q.get('unit')!='USD/ETH' or not isinstance(q.get('price'),str) or not re.fullmatch(r'[0-9]{1,30}(?:\.[0-9]{1,18})?', q.get('price','')): return out|{'fiat_reason':'invalid quote'}
            try: age=(ts(r['executed_at'])-ts(q['asof'])).total_seconds()
            except (ValueError,TypeError,KeyError): return out|{'fiat_reason':'invalid or missing timestamp'}
            if Decimal(q['price'])<=0: out['fiat_reason']='nonpositive quote'
            elif age < 0: out['fiat_reason']='future quote'
            elif age > 3600: out['fiat_reason']='stale quote (>3600 seconds)'
            else: out['usd']=str(native*Decimal(q['price']))
    return out

def reconcile(records):
    counts = {}
    for r in records:
        if isinstance(r,dict) and isinstance(r.get('id'),str): counts[r['id']]=counts.get(r['id'],0)+1
    out=[]
    for r in records:
        try:
            if not isinstance(r,dict): raise ValueError('record must be an object')
            if isinstance(r.get('id'),str) and counts[r['id']]>1: raise ValueError("duplicate transaction id")
            out.append(row(r))
        except (ValueError, KeyError, TypeError) as e:
            out.append({'id': r.get('id') if isinstance(r,dict) else None, 'complete':False, 'reason':str(e)})
    return out

def no_duplicate_keys(pairs):
    result={}
    for key,value in pairs:
        if key in result:
            raise ValueError('duplicate JSON object key: '+key)
        result[key]=value
    return result

def reject_constant(value):
    raise ValueError('nonstandard JSON numeric constant: '+value)

def parse_records(raw):
    records=json.loads(raw,object_pairs_hook=no_duplicate_keys,parse_constant=reject_constant)
    if not isinstance(records,list):
        raise ValueError('snapshot must be a JSON array')
    return records

if __name__ == '__main__':
    raw=Path(sys.argv[1]).read_bytes()
    try:
        records=parse_records(raw)
    except (ValueError,TypeError) as err:
        raise SystemExit('Rejected snapshot: '+str(err)) from None
    print(json.dumps({'input_sha256':hashlib.sha256(raw).hexdigest(),'results':reconcile(records)},indent=2))
