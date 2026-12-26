"""Offline, deliberately narrow Ethereum-mainnet JSON-RPC receipt adapter.
Never connects to a node or infers all-in fee completeness.
"""
import argparse
import hashlib
import json
import re
from collections import Counter
from pathlib import Path
from reconcile import row

HASH = re.compile(r'0x[0-9a-f]{64}')
QUANTITY = re.compile(r'0x(?:0|[1-9a-f][0-9a-f]{0,63})')

def quantity(value, name):
    if not isinstance(value, str) or not QUANTITY.fullmatch(value):
        raise ValueError(f'{name}: expected canonical lowercase hex QUANTITY (256-bit maximum)')
    return int(value,16)

def unwrap(record):
    if not isinstance(record,dict):
        raise ValueError('receipt must be an object')
    if 'jsonrpc' in record or 'result' in record or 'error' in record:
        if record.get('jsonrpc')!='2.0' or 'error' in record or 'result' not in record:
            raise ValueError('invalid JSON-RPC response envelope')
        record=record['result']
    if not isinstance(record,dict):
        raise ValueError('missing or pending receipt')
    return record

def identity(record):
    try:
        h=unwrap(record).get('transactionHash')
        return h if isinstance(h,str) and HASH.fullmatch(h) else None
    except ValueError:
        return None

def normalize(record,chain_id):
    if type(chain_id) is not int or chain_id!=1:
        raise ValueError('only explicitly declared Ethereum mainnet chain ID 1 supported')
    r=unwrap(record)
    tx=identity(r)
    if not tx:
        raise ValueError('missing or malformed transactionHash')
    # A caller's chain context is necessary, but not proof of chain membership.
    if 'chainId' in r and quantity(r['chainId'],'chainId')!=chain_id:
        raise ValueError('receipt chainId conflicts with supplied context')
    status=quantity(r.get('status'),'status')
    if status not in (0,1):
        raise ValueError('unsupported receipt status')
    typ=quantity(r.get('type'),'type')
    if typ not in (0,1,2):
        raise ValueError('unsupported transaction type; separate cost schema required')
    gas=quantity(r.get('gasUsed'),'gasUsed')
    price=quantity(r.get('effectiveGasPrice'),'effectiveGasPrice')
    return {
        'id':tx,'status':'success' if status else 'failed',
        'gas_unit':'gas','price_unit':'wei/gas','fee_unit':'wei',
        'gas_used':str(gas),'effective_gas_price':str(price),
        'additional_mode':'unknown',
    }

def adapt(payload,chain_id):
    if type(chain_id) is not int or chain_id!=1:
        raise ValueError('only explicitly declared Ethereum mainnet chain ID 1 supported')
    records=payload if isinstance(payload,list) else [payload]
    counts=Counter(x for rec in records if (x:=identity(rec)) is not None)
    output=[]
    for rec in records:
        identifier=identity(rec)
        try:
            if identifier and counts[identifier]>1:
                raise ValueError('duplicate transaction hash in snapshot')
            normalized=normalize(rec,chain_id)
            output.append({'id':identifier,'normalized':normalized,
                           'result':row(normalized)})
        except (ValueError,TypeError) as err:
            output.append({'id':identifier,'normalized':None,
                           'result':{'id':identifier,'complete':False,'reason':str(err)}})
    return {'declared_chain_id':chain_id,'chain_membership_verified':False,
            'network_access':False,'receipts':output}

def no_duplicate_keys(pairs):
    result={}
    for key,value in pairs:
        if key in result:
            raise ValueError('duplicate JSON object key: '+key)
        result[key]=value
    return result

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input',type=Path)
    parser.add_argument('--chain-id',type=int,required=True,choices=[1])
    args=parser.parse_args()
    raw=args.input.read_bytes()
    try:
        payload=json.loads(raw,object_pairs_hook=no_duplicate_keys)
        result=adapt(payload,args.chain_id)
    except ValueError as err:
        parser.error(str(err))
    result['input_sha256']=hashlib.sha256(raw).hexdigest()
    print(json.dumps(result,indent=2))
if __name__=='__main__': main()
