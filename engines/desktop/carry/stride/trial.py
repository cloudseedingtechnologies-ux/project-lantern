"""Third independent planar draw. Emit every proposal, signed word, seal and measured cost."""
from pathlib import Path
from collections import Counter
import sys,os,lzma,time,json
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import receiver as r
from receiver import s,need,c,reader,HOME,PROGS,clock
digest=s.digest
BASE=('Sieve16','Moment','Factor','Ladder')
TAGS=[*('stride/'+w for w in ('divide.py','receiver.py','numeric.py','trial.py','PLAN.md')),
      'last_challenge/generator.py','oblique/lock.json','oblique/draw.json','oblique/atlas_run.py',
      *('atlas/'+w+'.py'for w in ('bench','kernel','controls'))]
def pins():
    return {w:digest((HOME/w).read_bytes())for w in sorted(TAGS)}
def locked():
    s.seed()
    need(json.loads((HERE/'lock.json').read_bytes())['files']==pins(),'stride freeze')
def seed():
    locked()
    meta=json.loads((HERE/'draw.json').read_bytes())
    need(meta['lock']==digest((HERE/'lock.json').read_bytes()),'draw')
    return bytes.fromhex(meta['hex'])
def matrix(which):
    if which in ('dev','hard'):return s.matrix('dev'if which=='dev'else'blind')
    need(which=='new','panel')
    return s.get('last_challenge/generator.py','fresh_panel'),seed()
def methods(which):
    return PROGS+BASE if which=='new'else PROGS
def slots(which):
    return 96 if which=='new'else 128
def build(raw,t):
    if t in PROGS:return r.build(t,raw)
    tree,z=s.prepare(raw,t)
    return tree,dict(route=t,keys=z['keys'],active=z['active'],groups='',terms=z['quotient'],depth=z['divisions'],
                     quote='',bytes=z['length'],failed_divisions=z['dropped'])
def read(q,t,tree,buf,stats=True):
    if t in PROGS:return r.read(t,tree,buf,q,stats=stats)
    return s.eval_one(q,t,tree,buf,stats=stats)
def buffers(which):
    common=c.make()
    c.certify(common)
    r.audit_precision(common)
    return {t:(reader.make(16)if t=='Sieve16'else common) for t in methods(which)}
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
        need(pins()['last_challenge/generator.py']=='7694c13dd7f16abb28b2d8b3917a8281cbda2f8941f702559fa4dea42660f64b','independent source')
        s.jwrite(HERE/'lock.json',dict(files=pins(),utc=s.stamp()))
        print(digest((HERE/'lock.json').read_bytes()))
    elif cmd=='draw':
        locked();need(not (HERE/'draw.json').exists(),'no redraw')
        s.jwrite(HERE/'draw.json',dict(hex=os.urandom(32).hex(),lock=digest((HERE/'lock.json').read_bytes()),utc=s.stamp()))
        print(digest((HERE/'draw.json').read_bytes()))
    elif cmd=='check':print(seed().hex())
    elif cmd=='atlas':
        a=s.get('oblique/atlas_run.py','all_grid')
        a.matrix=matrix
        a.run('new',Path(sys.argv[2]))
    else:run(cmd,Path(sys.argv[2]))
