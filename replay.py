"""Build and query the proposed pack locally. Linux seccomp denies socket creation/connection."""
import ctypes, errno, hashlib, json, os, pathlib, select, shutil, subprocess, sys, tempfile
from binding import check
ROOT=pathlib.Path(__file__).resolve().parent
TOPICS=('fee','failure','procedure','source')
FROZEN={topic:json.loads((ROOT/'evidence'/(topic+'.expected.json')).read_text()) for topic in TOPICS}
def require(condition,message):
    if not condition: raise RuntimeError(message)
require(len({(v['pack']['byteSha256'],v['pack']['stateRoot']) for v in FROZEN.values()})==1,'inconsistent frozen reference pins')
TOOLS=pathlib.Path(sys.argv[1] if len(sys.argv)>1 else ROOT/'node_modules').resolve()
OUT=ROOT/'replay-output'
OUT.mkdir(exist_ok=False)
HOME=OUT/'home'; HOME.mkdir()
ENV={'PATH':os.environ['PATH'],'HOME':str(HOME),'LANG':'C.UTF-8','TMPDIR':str(OUT)}
lib=ctypes.CDLL('libseccomp.so.2')
lib.seccomp_init.argtypes=[ctypes.c_uint32]; lib.seccomp_init.restype=ctypes.c_void_p
lib.seccomp_rule_add.argtypes=[ctypes.c_void_p,ctypes.c_uint32,ctypes.c_int,ctypes.c_uint]
lib.seccomp_syscall_resolve_name.argtypes=[ctypes.c_char_p]
lib.seccomp_load.argtypes=[ctypes.c_void_p]
def deny_network():
    ctx=lib.seccomp_init(0x7fff0000)
    if not ctx: raise RuntimeError('seccomp init failed')
    for s in (b'socket',b'connect',b'sendto',b'sendmsg'):
        nr=lib.seccomp_syscall_resolve_name(s)
        if nr<0 or lib.seccomp_rule_add(ctx,0x00050000|errno.EPERM,nr,0)!=0: raise RuntimeError('seccomp rule failed')
    if lib.seccomp_load(ctx)!=0: raise RuntimeError('seccomp load failed')
def run(name, executable, *args, fail=False):
    cmd=['node',str(TOOLS/executable),*map(str,args)]
    p=subprocess.run(cmd,cwd=OUT,env=ENV,preexec_fn=deny_network,capture_output=True,text=True,timeout=60)
    (OUT/(name+'.log')).write_text(p.stdout+'\nSTDERR:\n'+p.stderr+'\nEXIT='+str(p.returncode)+'\n')
    print(name,p.returncode,flush=True)
    if fail: assert p.returncode!=0
    else: p.check_returncode()
    return p.stdout
BOX='@knolo/box/bin/knolo-box.mjs'; CLI='@knolo/cli/bin/knolo.mjs'; MCP='@knolo/mcp/bin/knolo-mcp.mjs'
subprocess.run(['node','-e',"try { require('node:net').connect(9,'127.0.0.1').on('error',e=>{ console.log(e.code); if(e.code !== 'EPERM') process.exitCode=1; }); } catch(e) { if(e.code !== 'EPERM') throw e; console.log(e.code) }"],cwd=OUT,env=ENV,preexec_fn=deny_network,check=True)
cfg=HOME/'box.config.json'
run('init',BOX,'init','--config',cfg,'--skills',ROOT/'pack/skills','--managed-skills',ROOT/'pack/managed','--agent','publisher')
run('build',BOX,'build','--config',cfg)
run('export',BOX,'export','--config',cfg,'--out',OUT/'share','--license','Apache-2.0')
image=OUT/'share/skills.v5'; policy=OUT/'share/policy.json'; shutil.copy2(HOME/'.knolo/box/policy.json', policy); pin=hashlib.sha256(image.read_bytes()).hexdigest()
require(pin==FROZEN['fee']['pack']['byteSha256'],'fresh image differs from frozen bytes')
run('image-verify',CLI,'verify',image)
receiver=OUT/'receiver'; receiver.mkdir(); audit=receiver/'audit'; audit.mkdir(); mount=receiver/'knolo-mcp.json'
run('mount',CLI,'mount','add','sha256:'+pin,'--path',image,'--policy',policy,'--config',mount,'--id','skills','--agent','receiver','--audit-dir',audit)
p=subprocess.Popen(['node',str(TOOLS/MCP),'--config',str(mount)],cwd=OUT,env=ENV,preexec_fn=deny_network,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,bufsize=0)
traffic=[]
def rpc(msg):
    traffic.append({'request':msg}); p.stdin.write(json.dumps(msg).encode()+b'\n'); p.stdin.flush()
    if 'id' not in msg:return
    while True:
        ready,_,_=select.select([p.stdout],[],[],25)
        if not ready: raise TimeoutError('MCP')
        line=p.stdout.readline()
        if not line: raise RuntimeError(p.stderr.read().decode())
        response=json.loads(line); traffic.append({'response':response})
        if response.get('id')==msg['id']: return response['result']
try:
    rpc({'jsonrpc':'2.0','id':1,'method':'initialize','params':{'protocolVersion':'2025-11-25','capabilities':{},'clientInfo':{'name':'fee-ledger-replay','version':'1.0'}}})
    rpc({'jsonrpc':'2.0','method':'notifications/initialized'})
    queries=[
      ('fee','cobalt-fee-check effectiveGasPrice additional fee unknown','cobalt-fee-check'),
      ('failure','maximum permitted cost gasLimit maxFeePerGas','maximum permitted cost'),
      ('procedure','pin original file hash canonical integer strings','Pin the original file hash'),
      ('source','Ethereum Improvement Proposals EIP-1559 JSON-RPC','Source lineage'),
    ]
    tested=[]
    for i,(name,query,mark) in enumerate(queries,2):
        found=rpc({'jsonrpc':'2.0','id':i,'method':'tools/call','params':{'name':'knolo_search','arguments':{'query':query,'imageIds':['skills']}}})
        assert not found.get('isError')
        structured=found['structuredContent']; print(name,'search hits',len(structured['hits']))
        reference=FROZEN[name]
        require(query==reference['query'],'question differs from frozen reference')
        require(bool(structured['hits']),'expected hit missing')
        require(structured['hits'][0]['objectId']==reference['top_object'],'top object differs from frozen reference: '+name)
        require(structured['hits'][0]['stateRoot']==reference['pack']['stateRoot'],'top hit has wrong frozen stateRoot')
        require(mark in structured['hits'][0]['excerpt'],'expected passage marker missing: '+name)
        print(name,'matched frozen v3 top object',reference['top_object'])
        tested.append((name,query,structured['hits'][0],structured['receipts'][0]['receiptId']))
    control=rpc({'jsonrpc':'2.0','id':9,'method':'tools/call','params':{'name':'knolo_search','arguments':{'query':'zxqnonexistent9876w','imageIds':['skills']}}})
    assert not control.get('isError') and not control['structuredContent']['hits']
    print('negative retrieval control: zero hits')
finally:
    p.terminate(); p.wait(timeout=10)
    (OUT/'mcp-traffic.json').write_text(json.dumps(traffic,indent=2))
for name,query,hit,receipt in tested:
    bundle=OUT/(name+'.receipt.json')
    run(name+'-receipt-export',CLI,'receipt','export',receipt,'--config',mount,'--out',bundle,'--redact')
    verify=json.loads(run(name+'-receipt-verify',CLI,'receipt','verify',bundle,'--pack',image))
    assert verify['ok'] and verify['integrity']=='record-and-replay'
    cite=OUT/(name+'.cite.json')
    run(name+'-receipt-cite',CLI,'receipt','cite',bundle,'--pack',image,'--out',cite)
    expected=FROZEN[name]
    require(verify['stateRoot']==expected['pack']['stateRoot'],'replayed state root differs from frozen reference')
    require(check(bundle,cite,expected),'fresh receipt does not bind to frozen reference')
    (OUT/(name+'.expected.json')).write_text(json.dumps(expected,indent=2))

bundle=OUT/'fee.receipt.json'
tampered=OUT/'tampered.v5'; data=bytearray(image.read_bytes()); data[-1]^=1; tampered.write_bytes(data)
run('tamper-rejected',CLI,'receipt','verify',bundle,'--pack',tampered,fail=True)
expected=FROZEN['fee']
try:
    check(OUT/'failure.receipt.json',OUT/'failure.cite.json',expected)
except ValueError as exc:
    print('valid receipt from same image rejected for wrong question:',exc)
else: raise RuntimeError('swapped receipt was accepted')
wrong=dict(expected,top_object=FROZEN['failure']['top_object'])
try:
    check(bundle,OUT/'fee.cite.json',wrong)
except ValueError as exc:
    print('valid receipt rejected against wrong frozen object:',exc)
else: raise RuntimeError('wrong object reference was accepted')
print('SUCCESS',pin,verify['stateRoot'])
