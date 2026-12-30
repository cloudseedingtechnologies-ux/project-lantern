"""Prospective grouped-frame transfer. Frozen rankings and unmodified reader."""
from pathlib import Path
from collections import Counter
import sys,os,lzma,time,json
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import sealer as w
from sealer import HOME,s,need,reader,c,r,trial
from trial import clock,digest
PROGS=(*w.LEVELS,'Early')
BASE=('Early','Sieve16','Moment','Factor','Ladder')
TAGS=[*('weave/'+f for f in ('basis.py','sealer.py','run_all.py','PLAN.md','all544.py')),
    'stride/lock.json','stride/draw.json','transfer_challenge/generator.py','stride/verify_run.py']
def pins():return {name:digest((HOME/name).read_bytes())for name in sorted(TAGS)}
def locked():
    trial.seed()
    need(json.loads((HERE/'lock.json').read_bytes())['files']==pins(),'transfer freeze')
def seed():
    locked()
    meta=json.loads((HERE/'draw.json').read_bytes())
    need(meta['lock']==digest((HERE/'lock.json').read_bytes()),'draw')
    return bytes.fromhex(meta['hex'])
def matrix(which):
    if which!='transfer':return trial.matrix(which)
    return s.get('transfer_challenge/generator.py','test_transfer'),seed()
def slots(which):
    return 64 if which=='transfer'else trial.slots(which)
def methods(which):
    return w.LEVELS+BASE if which=='transfer'else w.LEVELS
def buffers(which):
    common=c.make()
    c.certify(common);r.audit_precision(common)
    return {t:(reader.make(16)if t=='Sieve16'else common) for t in methods(which)}
def build(raw,t):
    if t in w.LEVELS:return w.build(t,raw)
    tree,info=trial.build(raw,t)
    return tree,dict(**info,trials='')
def read(q,t,tree,buf,stats=True):
    if t in w.LEVELS:return r.read('Early',tree,buf,q,stats=stats)
    return trial.read(q,t,tree,buf,stats=stats)
def run(which,dst):
    s.pin_originals();seed()
    gen,key=matrix(which)
    tags=methods(which)
    dst.mkdir()
    start=clock()
    tables=buffers(which)
    init=clock()-start
    names=set();Z=set();I=set();U=set()
    events=[];builds=[];timing=[]
    def timed(name,t,j,fn,*args):
        begin=clock();t0=time.process_time_ns()
        res=fn(*args)
        cpu=time.process_time_ns()-t0
        timing.append(dict(name=name,method=t,index=j,elapsed=clock()-begin,cpu=cpu))
        return res
    def rot(k):
        a=k%len(tags)
        return tags[a:]+tags[:a]
    with lzma.open(dst/'events.jsonl.xz','xb',preset=2)as log:
        for ix,(name,fam,physical,qs)in enumerate(gen.generate(key)):
            need(name not in names and len(set(qs))==len(qs)==4,'identity')
            names.add(name)
            raw=reader.pack(physical);rid=digest(raw)
            ids={};trees={}
            for t in rot(ix):
                tr,info=timed(name,t,0,build,raw,t)
                trees[t]=tr;ids[t]=digest(tr)
                builds.append(dict(name=name,family=fam,raw=rid,method=t,tree=ids[t],**info))
            zero=s.old.judge.zero_flags(physical)
            for t in tags:
                if t!='Sieve16':need(int.from_bytes(trees[t][4:24],'little')==sum(1<<reader.RAYS.index(k)for k in zero),'directions')
            for j,q in enumerate(qs,1):
                ref=s.oracle.reference(physical,q)
                if c.bank.ray(*q)in zero:Z.add((name,q))
                if ref.feasibility=='IMPOSSIBLE':I.add((name,q))
                if ref.feasibility=='UNDECIDED':U.add((name,q))
                for t in rot(j+4*ix):
                    z=timed(name,t,j,read,q,t,trees[t],tables[t])
                    tag=s.case_tag(name,fam,rid,j,q,t,ids[t])
                    payload=s.dump(dict(**tag,event=z)).encode()
                    try:x=s.judge(z,ref)
                    except Exception:
                        s.jwrite(dst/'disagreement.json',dict(**tag,event=z));raise
                    events.append(dict(**tag,**x,proof=digest(payload)))
                    log.write(payload+b'\n')
            if ix%16==15:print(ix+1,len(events),flush=True)
    n=slots(which)
    need(len(names)==n and len(events)==4*n*len(tags) and len(builds)==n*len(tags),'coverage')
    need(set(gen.ZERO_REQUESTS)<=Z and set(gen.BELOW_FLOOR)<=I and not U,'checks')
    s.save(dst/'ledger.csv',events);s.save(dst/'builds.csv',builds);s.save(dst/'host.csv',timing)
    s.jwrite(dst/'host.json',dict(init=init,elapsed=clock()-start,py=sys.version))
    s.jwrite(dst/'summary.json',dict(panel=which,seed=key.hex(),records=len(events),requests=4*n,
       zeros=sorted(Z),impossible=sorted(I),unknown=sorted(U),tables={t:digest(v)for t,v in tables.items()},methods=tags))
    for t in tags:
        u=[p for p in events if p['method']==t]
        print(t,dict(Counter(p['verdict']for p in u)),sum(p['credits']for p in u),max(p['credits']for p in u),
              dict(Counter(p['reason']for p in u)))
if __name__=='__main__':
    os.umask(0o077)
    cmd=sys.argv[1]
    if cmd=='lock':
        s.seed()
        need(pins()['transfer_challenge/generator.py']=='1109de6e398f34923992c1baf1a3b6b2d1d35a29183f899439ae1f296c1cef6d','independent source')
        s.jwrite(HERE/'lock.json',dict(files=pins(),utc=s.stamp()))
        print(digest((HERE/'lock.json').read_bytes()))
    elif cmd=='draw':
        locked();need(not (HERE/'draw.json').exists(),'no redraw')
        s.jwrite(HERE/'draw.json',dict(hex=os.urandom(32).hex(),lock=digest((HERE/'lock.json').read_bytes()),utc=s.stamp()))
        print(digest((HERE/'draw.json').read_bytes()))
    elif cmd=='check':print(seed().hex())
    else:run(cmd,Path(sys.argv[2]))
