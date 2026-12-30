"""Exact two-line reconstruction and new matched confirmation."""
from pathlib import Path
from collections import Counter
import sys,os,lzma,time,json
HERE=Path(__file__).resolve().parent
HOME=HERE.parent
sys.path.insert(0,str(HERE))
import twin
import combine as mix
from combine import g,s,r,c,x,w,reader,need
from trial_grid import digest,clock
TAGS=[*('lift/'+n for n in ('lines.py','twin.py','evaluate.py','audit_twin.py','PLAN.md','comparator.py')),
    'stamps/lock.json','stamps/draw.json','stamps/audit_repeat.py','intake_challenge/generator.py','rays_review/audit.py']
def pins():return {n:digest((HOME/n).read_bytes())for n in sorted(TAGS)}
def locked():
    twin.supp.seed()
    need(json.loads((HERE/'lock.json').read_bytes())['files']==pins(),'line freeze')
def seed():
    locked();z=json.loads((HERE/'draw.json').read_bytes())
    need(z['lock']==digest((HERE/'lock.json').read_bytes()),'draw')
    return bytes.fromhex(z['hex'])
def matrix(tag):
    if tag in ('grid','repeat'):return twin.supp.matrix(tag)
    need(tag=='confirm','panel')
    key=seed()
    gen=s.get('intake_challenge/generator.py','ordered_pairs')
    class Grid:
        @staticmethod
        def generate(k):
            for name,fam,p in gen.generate(k):yield name,fam,p,c.bank.ALL
    return Grid,key
def sizes(panel):return 8,544
def methods(panel):return ('Twin',)if panel!='confirm'else ('Twin','Stencil','RayBank')
def roms(panel):
    main=c.make()
    c.certify(main);r.audit_precision(main)
    return {t:(g.b.make()if t=='RayBank'else main)for t in methods(panel)}
def build(raw,buf,t):
    if t=='Twin':tree,z=twin.build(raw)
    else:
        tree,m=mix.build(raw,t,buf)
        z=dict(route=m['route'],roots='',active=m['active'],keys=m['keys'],groups=m['groups'],terms=m['terms'],
               depth=m['depth'],quote=m['quote'],length=m['bytes']+m['extra'])
    return tree,z
def read(t,tree,buf,q):return twin.read(tree,buf,q) if t=='Twin'else mix.read(t,tree,buf,q)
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
            print(ix+1,len(calls),flush=True)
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
        twin.supp.seed()
        need(pins()['intake_challenge/generator.py']==sys.argv[2],'generator')
        s.jwrite(HERE/'lock.json',dict(files=pins(),utc=s.stamp()))
        print(digest((HERE/'lock.json').read_bytes()))
    elif cmd=='draw':
        locked();need(not(HERE/'draw.json').exists(),'no redraw')
        s.jwrite(HERE/'draw.json',dict(hex=os.urandom(32).hex(),lock=digest((HERE/'lock.json').read_bytes()),utc=s.stamp()))
        print(digest((HERE/'draw.json').read_bytes()))
    elif cmd=='check':print(seed().hex())
    else:run(cmd,Path(sys.argv[2]))
