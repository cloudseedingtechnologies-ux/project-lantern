"""Online scheduling of already certified Lantern frames. New arrival schedules only."""
from pathlib import Path
import sys,os,json,hashlib,struct,time
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
from frames import *
from server import run
from archive33 import dump
def lock():
    return {str(x.relative_to(root.parent)):H(x.read_bytes()).hex() for x in [
        *sorted(root.glob('*.py')),root/'PLAN.md',P/'calls.csv',P/'costs.csv',P/'frames.bin',
        P/'lanecode.py',P/'word60.py',P/'cache32.py',P/'uniform.py',P/'freeze.json',R.parent/'firefly/service.py']}
def create(name,b):
    with (root/name).open('xb') as f:f.write(b)
def traces(s):
    p=sorted(range(3072),key=lambda x:H(s+x.to_bytes(2,'big')))
    clocks=[H(s+b't'+x.to_bytes(2,'big'))for x in range(3072)]
    for tr in ('regular','fast','flood','hot'):
        t=0;out=[]
        for i,(x,k)in enumerate(zip(p,clocks)):
            if tr=='hot' and k[0]<192:x=32*(i//1536*8+k[1]%8)+k[2]%32
            if i:t+=18+k[3]%21 if tr=='regular' else (2 if tr=='flood' else 2+k[3]%5)
            out.append((t,x))
        yield tr,out
if __name__=='__main__':
    if '--lock' in sys.argv:
        b=dump(lock());create('freeze.json',b)
        create('draw.json',dump(dict(freeze=H(b).hex(),seed=os.urandom(32).hex())))
        raise SystemExit()
    z=json.loads((root/'draw.json').read_text())
    b=(root/'freeze.json').read_bytes()
    need(z['freeze']==H(b).hex() and json.loads(b)==lock(),'lock')
    seed=bytes.fromhex(z['seed'])
    results=[];keys=set();ticks=[];canon=None
    for style in ('flat','uniform','dyad','any'):
        a=prepare(style)
        if canon is None:canon=a[2]
        need(a[2]==canon,'cohort')
        for name,ev in traces(seed):
            for method in ('work','latest','adapt'):
                for policy in ('always','reuse'):
                    for flow in ('push','pace'):
                        start=time.process_time_ns()
                        c,d=run(a,ev,policy,64,method,flow)
                        t=time.process_time_ns()-start
                        meta=dict(style=style,trace=name,method=method,policy=policy,flow=flow)
                        ticks.append(dict(**meta,cpu_ns=t))
                        if c['declined']==0 and name!='hot':need((c['YES'],c['IMPOSSIBLE'])==(3036,36),'truth')
                        results.append((dict(**meta,archive=len(a[0])+len(a[1]),ledger=d,
                            input=H(b''.join(struct.pack('>IH',*e) for e in ev)).hex()),c))
                        keys.update(c)
        print(style,len(results),flush=True)
    b=S.table([dict(**k,**{f:c[f] for f in sorted(keys)}) for k,c in results])
    if '--create' in sys.argv:
        create('costs.csv',b)
        create('clock.csv',S.table(ticks))
    need((root/'costs.csv').read_bytes()==b,'result')
    print('Bridge PASS',H(b).hex())
