"""Frozen trial. All original cases for retrospective regressions and all 544 requests on fresh inputs."""
from pathlib import Path
from collections import Counter
import sys,os,lzma,time,json
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
sys.path.insert(0,str(HERE.parent))
from rays import bank as b
from rays.bank import x,w,s,r,c,reader,need
from extension import digest,clock,HOME
METHODS=(*x.POLICIES,'RayBank')
TAGS=[*('rays/'+p for p in ('trial_grid.py','kernel.py','bank.py','extension.py','PLAN.md','atlas_grid.py')),
    'rays_challenge/generator.py','weave/lock.json','weave/draw.json']
def pins():return {n:digest((HOME/n).read_bytes())for n in sorted(TAGS)}
def locked():
    w.seed()
    need(json.loads((HERE/'lock.json').read_bytes())['files']==pins(),'freeze')
def seed():
    locked()
    rec=json.loads((HERE/'draw.json').read_bytes())
    need(rec['lock']==digest((HERE/'lock.json').read_bytes()),'pins')
    return bytes.fromhex(rec['hex'])
def matrix(tag):
    key=seed()
    if tag!='grid':return w.matrix(tag)
    g=s.get('rays_challenge/generator.py','all_directions')
    class AllPairs:
        @staticmethod
        def generate(k):
            for name,fam,rows in g.generate(k):
                yield name,fam,rows,c.bank.ALL
    return AllPairs,key
def sizes(tag):return (8,544)if tag=='grid'else(w.slots(tag),4)
def methods(tag):return ('Ladder','Subspace',*METHODS)if tag=='grid'else METHODS
def roms(tag):
    existing=c.make()
    c.certify(existing);r.audit_precision(existing)
    return {t:(b.make()if t=='RayBank'else existing)for t in methods(tag)}
def build(raw,buf,t):
    if t=='RayBank':return b.build(raw,buf)
    if t in x.POLICIES:
        tree,k=x.build(raw,t)
        return tree,dict(**k,entries=0,bank_estimate=0)
    tree,k=w.build(raw,t)
    return tree,dict(**k,candidates='',stored='',rays='',extra_bytes='',terms_alt='',factors_alt='',entries='',bank_estimate='')
def read(t,tree,buf,q,stats=True):
    if t=='RayBank':return b.read(tree,buf,q,stats=stats)
    if t in x.POLICIES:return x.read(tree,buf,q,stats=stats)
    return w.read(q,t,tree,buf,stats)
def run(panel,dst):
    s.pin_originals()
    gen,key=matrix(panel);M=methods(panel)
    n,m=sizes(panel);dst.mkdir()
    ready=clock()
    buf=roms(panel)
    prep=clock()-ready
    calls=[];builds=[];timings=[]
    Z=[];I=[];U=[];names=set()
    def timeit(t,j,fn,*args):
        wall=clock();cpu=time.process_time_ns()
        y=fn(*args)
        ns=time.process_time_ns()-cpu
        timings.append(dict(name=name,method=t,index=j,cpu=ns,elapsed=clock()-wall))
        return y
    def order(i):
        i%=len(M)
        return M[i:]+M[:i]
    with lzma.open(dst/'events.jsonl.xz','xb',preset=2)as out,lzma.open(dst/'packets.bin.xz','xb',preset=3)as f:
        for ix,(name,fam,p,qs)in enumerate(gen.generate(key)):
            need(name not in names and len(qs)==len(set(qs))==m,'coverage');names.add(name)
            raw=reader.pack(p);rid=digest(raw)
            packets={};ids={}
            for t in order(ix):
                tr,data=timeit(t,0,build,raw,buf[t],t)
                need(len(tr)==15872,'length')
                ids[t]=digest(tr)
                packets[t]=tr;f.write(tr)
                builds.append(dict(name=name,family=fam,raw=rid,method=t,tree=ids[t],**data))
            zero=s.old.judge.zero_flags(p)
            for j,q in enumerate(qs,1):
                truth=s.oracle.reference(p,q)
                if c.bank.ray(*q)in zero:Z.append((name,q))
                if truth.feasibility=='IMPOSSIBLE':I.append((name,q))
                if truth.feasibility=='UNDECIDED':U.append((name,q))
                for t in order(ix*m+j):
                    tag=s.case_tag(name,fam,rid,j,q,t,ids[t])
                    z=timeit(t,j,read,t,packets[t],buf[t],q)
                    event=s.dump(dict(**tag,event=z)).encode()
                    try:rep=x.judge(z,truth)
                    except Exception:
                        s.jwrite(dst/'disagreement.json',dict(**tag,event=z));raise
                    calls.append(dict(**tag,**rep,redirect=z.get('redirect'),proof=digest(event)))
                    out.write(event+b'\n')
            if panel=='grid'or ix%16==15:print(ix+1,len(calls),flush=True)
    need(len(names)==n and len(calls)==n*m*len(M)and not U and len(builds)==n*len(M),'totals')
    s.save(dst/'ledger.csv',calls);s.save(dst/'builds.csv',builds);s.save(dst/'host.csv',timings)
    s.jwrite(dst/'host.json',dict(init=prep,elapsed=clock()-ready,py=sys.version))
    s.jwrite(dst/'summary.json',dict(panel=panel,seed=key.hex(),records=len(calls),requests=n*m,
       zeros=sorted(Z),impossible=sorted(I),unknown=sorted(U),tables={t:digest(v)for t,v in buf.items()},methods=M))
    for t in M:
        k=[z for z in calls if z['method']==t]
        print(t,dict(Counter(z['verdict']for z in k)),sum(z['credits']for z in k),max(z['credits']for z in k),
                   sum(z['redirect']is not None for z in k),max(z['visits']for z in k))
if __name__=='__main__':
    os.umask(0o077)
    cmd=sys.argv[1]
    if cmd=='lock':
        w.seed()
        need(pins()['rays_challenge/generator.py']=='181bb5850963e4e0168fe580ed8ac4162a1749bf14d5e55fcab41ddba7a114cf','unopened challenge')
        s.jwrite(HERE/'lock.json',dict(files=pins(),utc=s.stamp()))
        print(digest((HERE/'lock.json').read_bytes()))
    elif cmd=='draw':
        locked();need(not(HERE/'draw.json').exists(),'no redraw')
        s.jwrite(HERE/'draw.json',dict(hex=os.urandom(32).hex(),lock=digest((HERE/'lock.json').read_bytes()),utc=s.stamp()))
        print(digest((HERE/'draw.json').read_bytes()))
    elif cmd=='check':print(seed().hex())
    else:run(cmd,Path(sys.argv[2]))
