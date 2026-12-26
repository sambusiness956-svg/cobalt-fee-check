"""Bind a reconciliation result to the applicable frozen knowledge passage.
Receipt integrity is a source/answer check, never proof of input authenticity or arithmetic.
Run official Knolo receipt verification separately as shown in README.
"""
import json
from pathlib import Path
from binding import check

# Curated rules come from explicit passages, not a result-derived search.
RULES={
 'EXECUTION':('failure','Actual execution uses gas used × effective gas price, not the price cap.'),
 'FAILED':('failure','A completed failed transaction can still incur an execution fee.'),
 'STATUS':('failure','Missing receipt status must not be interpreted as failure, success or zero.'),
 'FEE_UNKNOWN':('fee','An unknown additional fee forbids an all-in total, even if execution arithmetic is exact.'),
 'FEE_COMPONENTS':('fee','Declared separate same-denomination components can be summed; do not add a reported total again.'),
 'QUOTE_VALID':('fee','Use a timely positive quote at or before execution when fiat valuation is supported.'),
 'QUOTE_ABSENT':('procedure','Price observations are optional; without one, report native-unit arithmetic separately and withhold fiat.'),
 'QUOTE_WITHHELD':('fee','A future, stale, nonpositive or malformed quote must not produce a contemporaneous USD total.'),
 'UNITS_QUANTITY':('procedure','Require matching units and canonical integer strings; reject ambiguous notation.'),
 'DUPLICATE_ID':('procedure','Reject duplicates by transaction identifier in the same source scope.'),
 'FEE_INCONSISTENT':('procedure','Distinguish missing, explicit zero, reported included and declared separate components; reject inconsistent totals.'),
 'SOURCE_SCOPE':('procedure','Pin the original file hash and source snapshot identifier; do not extend narrow schema without independent documentation.'),
}
def category(result):
    if result.get('complete'):
        return 'full' if 'usd' in result else 'native_total'
    return 'native_subtotal' if 'execution_wei' in result else 'hold'

def decision_rule_ids(result):
    decision=category(result); status=result.get('status'); reason=str(result.get('reason',''))
    if decision=='full':
        return ['EXECUTION']+(['FAILED'] if status=='failed' else [])+['FEE_COMPONENTS','QUOTE_VALID']
    if decision=='native_total':
        return ['EXECUTION']+(['FAILED'] if status=='failed' else [])+['FEE_COMPONENTS','QUOTE_WITHHELD' if 'fiat_reason' in result else 'QUOTE_ABSENT']
    if decision=='native_subtotal':
        return ['EXECUTION']+(['FAILED'] if status=='failed' else [])+['FEE_UNKNOWN']
    if reason=='unknown status': return ['STATUS']
    if reason in ('incompatible units','noncanonical unsigned integer',"'gas_used'","'effective_gas_price'"): return ['UNITS_QUANTITY']
    if reason=='duplicate transaction id': return ['DUPLICATE_ID']
    if reason in ('included fee must not be added','reported total mismatch','invalid or absent additional mode',"'additional_wei'"): return ['FEE_INCONSISTENT']
    # Unhandled malformed inputs use code-level guards only, not invented rule citations.
    return []

def annotate(result,evidence):
    decision=category(result); bindings=[]
    for rule_id in decision_rule_ids(result):
        topic,statement=RULES[rule_id]
        receipt=evidence/(topic+'.receipt.json')
        cite=evidence/(topic+'.cite.json')
        expected=json.loads((evidence/(topic+'.expected.json')).read_text())
        if not check(receipt,cite,expected): raise ValueError('invalid rule citation')
        citation=json.loads(cite.read_text())
        bindings.append({'rule_id':rule_id,'topic':topic,'statement':statement,
                         'expected_object':expected['top_object'],'pack':citation['pack'],
                         'bundle_sha256':citation['bundleSha256']})
    return {'id':result.get('id'),'category':decision,'result':result,'applicable_rules':bindings,
            'scope':'Mapped knowledge provenance only; official receipt replay and independent input/arithmetic checks remain separate.',
            'unmapped_guard':decision=='hold' and not bindings}

if __name__=='__main__':
    import sys
    p=Path(sys.argv[1]); ev=Path(__file__).with_name('evidence')
    results=json.loads(p.read_text())['results']
    print(json.dumps([annotate(r,ev) for r in results],indent=2))
