"""Bind a VERIFIED receipt and citation to an expected question and object.
Official verification is required separately; this is not a cryptographic verifier.
"""
import json, hashlib, sys
from pathlib import Path
def require(condition,reason):
    if not condition: raise ValueError(reason)
def check(bundle,citation,expected):
    b=json.loads(bundle.read_bytes()); c=json.loads(citation.read_bytes()); r=b['receipt']
    require(b['pack']==expected['pack']==c['pack'], 'wrong pack')
    require(r['query']==expected['query'], 'wrong question')
    require(r['queryResult']['hits'][0]['objectId']==expected['top_object'], 'wrong top evidence')
    require(r['queryResult']['stateRoot']==expected['pack']['stateRoot'], 'wrong evidence root')
    require(c['bundleSha256']=='sha256-'+hashlib.sha256(bundle.read_bytes()).hexdigest(), 'wrong receipt bytes')
    require(r['authorization']['decision']=='allow', 'not allowed')
    return True
if __name__=='__main__':
    expected=json.loads(Path(sys.argv[3]).read_text())
    print(check(Path(sys.argv[1]),Path(sys.argv[2]),expected))
