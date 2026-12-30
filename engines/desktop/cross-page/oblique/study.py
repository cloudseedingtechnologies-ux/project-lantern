"""Prospectively compare the signed-factor controls and two prior planar baselines."""
from pathlib import Path
import sys,os,json,lzma
sys.path.insert(0,str(Path(__file__).resolve().parent))
import candidate as c
from candidate import need,digest,ROOT,HERE,reader,METHODS,clock,DEGS
from sources import rows,words,save,dump,jwrite,pin_originals,ind
from importlib.util import spec_from_file_location,module_from_spec
from collections import Counter
from datetime import datetime,timezone
def get(path,name):
    spec=spec_from_file_location(name,ROOT/path);obj=module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj
old=get('plane/run.py','phase2')
oracle=old.oracle
NAMES=('Sieve14','Sieve16',*METHODS)
TAGS=[*('oblique/'+n+'.py' for n in ('weights','factors','seal','candidate','kernel','study')),
    'plane/draw.json','plane/lock.json','oblique_challenge/generator.py','oblique/PLAN.md']
def stamp():return datetime.now(timezone.utc).isoformat()
def pins():return {name:digest((ROOT/name).read_bytes())for name in sorted(TAGS)}
def locked():
    old.seed()
    need(json.loads((HERE/'lock.json').read_bytes())['files']==pins(),'oblique freeze')
def seed():
    locked()
    meta=json.loads((HERE/'draw.json').read_bytes())
    need(meta['lock']==digest((HERE/'lock.json').read_bytes()),'blind draw')
    return bytes.fromhex(meta['hex'])
def matrix(which):
    need(which in ('dev','blind'),'study')
    if which=='dev':return old.generator,old.seed()
    s=seed()
    return get('oblique_challenge/generator.py','test_set'),s
def prepare(raw,t):
    if t in METHODS:return c.build(raw,t)
    d=int(t[-2:])
    b,_=reader.table(raw)
    m=reader.calc(b,d)
    flags,n=reader.sieve(b,m,d)
    info=dict(keys=len(b),active=len(c.nz(b)),degree=None,scans=n,zeros=int.from_bytes(flags,'little').bit_count(),
              quotient=None,divisions=0,dropped=0,mode=4,length=reader.size('Sieve',d))
    return reader.records('Sieve',d,reader.local(b),flags,reader.moments(m,d)),info
def eval_one(q,t,tree,buf,stats=True):
    if t in METHODS:return c.read(t,tree,buf,q,stats=stats)
    ev=reader.read('Sieve',int(t[-2:]),buf,*q,tree,stats=stats)
    return dict(**ev,outcome=ev['status'])
def judge(z,ref):
    need(1<=z['attempts']==len(z['trace'])<=3 and z['denied']is None and not z['opens'],'limits')
    need(z['credits']==sum(c.meter.PRICE[k]*v for k,v in z['units'].items())<=24576,'credits')
    need(1<=len(z['visits'])<=15 and z['visits']==list(range(1,len(z['visits'])+1)),'slots')
    need(z['mult']<=511 and z['peak']<=1023,'width')
    missed=0;delivered=0;prev=0
    upper=''
    for g in z['trace']:
        need(delivered==0 and prev<g['cost']<=z['credits'],'order')
        prev=g['cost'];box=g['box']
        lo,hi=zip(*box,strict=True)
        need(ref.contains(lo[0],hi[0],lo[1:],hi[1:],g['scale']),'containment')
        ind.gate_check(box,g['words'],g['ok'])
        v,u=ref.check(g['words'])
        need(v in ('PASS','FAIL'),'oracle')
        if g['ok']:
            need(v=='PASS' and g['words']==z['words'],'incorrect delivery')
            delivered+=1
            upper=u
        elif v=='PASS':missed+=1
    need(bool(delivered)==bool(z['words'])==(z['outcome']=='YES')==(z['status']=='YES'),'result')
    if z['outcome']=='IMPOSSIBLE':need(ref.feasibility=='IMPOSSIBLE' and z['negative']['impossible'],'wrong negative')
    return dict(verdict=z['outcome'],reason=z['reason'],actual=words(z['words']),proposal=words(z['trace'][-1]['words']),
        feasible=ref.feasibility,nearest=words(ref.closest),accurate_skipped=missed,upper=upper,visits=len(z['visits']),
        rom=z['units']['rom'],rom_bytes=z['rom_bytes'],credits=z['credits'],gates=len(z['trace']),mult=z['mult'],peak=z['peak'])
def case_tag(name,fam,raw,j,q,t,h):
    return dict(name=name,family=fam,raw=raw,a=q[0],b=q[1],index=j,method=t,tree=h)
def compare(which,dst):
    pin_originals()
    gen,s=matrix(which)
    dst.mkdir()
    start=clock()
    buf=c.make()
    tables={t:buf for t in METHODS}
    for t in NAMES[:2]:tables[t]=reader.make(int(t[-2:]))
    codes={t:digest(p)for t,p in tables.items()}
    init=clock()-start
    calls=[];builds=[];host=[]
    names=set();zeros=set();Z=set();I=set();U=set()
    with lzma.open(dst/'events.jsonl.xz','xb',preset=2) as f:
        for ix,(name,fam,physical,qs) in enumerate(gen.generate(s)):
            need(len(qs)==len(set(qs))==4 and name not in names,'request')
            names.add(name)
            raw=reader.pack(physical)
            rid=digest(raw)
            shift=ix%len(NAMES)
            stats={};ids={};trees={}
            for t in NAMES[shift:]+NAMES[:shift]:
                begin=clock()
                tree,info=prepare(raw,t)
                host.append(dict(name=name,method=t,index=0,elapsed=clock()-begin))
                ids[t]=digest(tree)
                trees[t]=tree
                builds.append(dict(name=name,family=fam,raw=rid,method=t,tree=ids[t],**info))
            zero=old.judge.zero_flags(physical)
            for t in METHODS:
                mode,n,flag,mag,dirs=c.header(trees[t])
                need(flag==sum(1<<reader.RAYS.index(k)for k in zero),'zero rays')
            for j,q in enumerate(qs,1):
                ref=oracle.reference(physical,q)
                if c.bank.ray(*q)in zero:Z.add((name,q))
                if ref.feasibility=='IMPOSSIBLE':I.add((name,q))
                if ref.feasibility=='UNDECIDED':U.add((name,q))
                k=(j+4*ix)%len(NAMES)
                for t in NAMES[k:]+NAMES[:k]:
                    begin=clock()
                    z=eval_one(q,t,trees[t],tables[t])
                    host.append(dict(name=name,method=t,index=j,elapsed=clock()-begin))
                    tag=case_tag(name,fam,rid,j,q,t,ids[t])
                    payload=dump(dict(**tag,event=z)).encode()
                    try:summary=judge(z,ref)
                    except Exception:
                        jwrite(dst/'disagreement.json',dict(**tag,event=z));raise
                    calls.append(dict(**tag,**summary,proof=digest(payload)))
                    f.write(payload+b'\n')
            if ix%16==15:print(ix+1,len(calls),flush=True)
    need(len(names)==128 and len(calls)==512*len(NAMES) and len(builds)==128*len(NAMES),'coverage')
    need(set(gen.ZERO_REQUESTS)<=Z and set(gen.BELOW_FLOOR)<=I and not U,'analytic controls')
    need(not (set(getattr(gen,'TINY_FEASIBLE',())) & (I|U|Z)),'positive tiny')
    save(dst/'ledger.csv',calls);save(dst/'builds.csv',builds);save(dst/'host.csv',host)
    jwrite(dst/'host.json',dict(init=init,elapsed=clock()-start,py=sys.version))
    jwrite(dst/'summary.json',dict(panel=which,seed=s.hex(),records=len(calls),requests=512,zeros=sorted(Z),
          impossible=sorted(I),unknown=sorted(U),tables=codes,methods=NAMES))
    for t in NAMES:
        u=[r for r in calls if r['method']==t]
        print(t,Counter(r['verdict']for r in u),sum(r['credits']for r in u),max(r['credits']for r in u),Counter(r['reason']for r in u))
if __name__=='__main__':
    os.umask(0o077)
    cmd=sys.argv[1]
    if cmd=='lock':
        old.seed()
        jwrite(HERE/'lock.json',dict(files=pins(),utc=stamp()))
        print(digest((HERE/'lock.json').read_bytes()))
    elif cmd=='draw':
        locked();need(not (HERE/'draw.json').exists(),'redraw')
        jwrite(HERE/'draw.json',dict(hex=os.urandom(32).hex(),lock=digest((HERE/'lock.json').read_bytes()),utc=stamp()))
        print(digest((HERE/'draw.json').read_bytes()))
    elif cmd=='check':print(seed().hex())
    elif cmd in ('dev','blind'):compare(cmd,Path(sys.argv[2]))
    else:raise ValueError(cmd)
