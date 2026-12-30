"""Compare independently recomputed grades with the supplied reporting-fix ledgers."""
import csv,hashlib,itertools,importlib.util,json,struct,sys
from pathlib import Path
from collections import Counter
from fractions import Fraction
pkg,checker,fresh,controls=map(Path,sys.argv[1:])
def require(b,desc):
    if not b: raise RuntimeError(desc)
def digest(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def load(p):
    s=importlib.util.spec_from_file_location(p.stem,p)
    a=importlib.util.module_from_spec(s)
    s.loader.exec_module(a)
    return a
manifest=pkg/'SHA256SUMS'
require(digest(manifest)=='6820cd4e69a00fc455b03b37a1527da23006af5c6027e9535119559d605e8ade','manifest')
for line in manifest.read_text().splitlines():
    require(digest(pkg/line[66:])==line[:64],line)
require(digest(checker)=='26c26e363cbdf3e35051f21810231250e643af8e16f90c76477dc6b9bdab9457','prior checker')
m=load(checker)
o=load(pkg/'independent/oracle.py')
for name in ('oracle.jsonl','summary.json'):
    require(digest(fresh/name)==digest(pkg/'independent/expected'/name),name)
def csvfile(name):return list(csv.DictReader((pkg/'expected'/name).open()))
def readlines(p):return list(map(json.loads,p.read_text().splitlines()))
h=json.loads((pkg/'expected/history.json').read_text())['rows']
p=csvfile('per-call.csv')
ledger=readlines(fresh/'oracle.jsonl')
require(len(h)==len(p)==len(ledger)==3708,'history length')
_,raw=m.sources(pkg/'pinned/Lantern-Desktop-Exact-Referee.1.zip')
lines=raw.splitlines(keepends=True)
votes=Counter();why=Counter();bounds=Counter();bad=[];missed=[]
for i in range(618):
    f=lines[19*i:19*i+19]
    q,src=[bytes.fromhex(s.decode()) for s in f[0].split()[-2:]]
    box,y=m.derive(src)
    packets=b''
    for line in f[1:9]:
        a=line.split()[-1]
        x=bytes.fromhex(a.decode()) if a!=b'-' else b''
        packets+=struct.pack('<I',len(x))+x
    for j,line in enumerate(f[9:15]):
        k=i*6+j
        r,b,c=h[k],p[k],ledger[k]
        mode=m.MODES[j//2];fb=1-j%2
        w=line.split()
        ok=bool(int(w[4]))
        require((int(w[1]),int(w[2]),int(w[3]))==(i,j//2,fb),'order')
        zhex=nom=final=cause=None
        status=old='REFUSAL'
        if ok:
            zhex=w[20].decode()
            data=bytes.fromhex(zhex)
            nom=m.sha(bytes.fromhex(w[19].decode()))
            final=m.sha(data)
            z=m.vector(data,mode)
            status=m.grade(box,z)
            old=m.serial(y,z)['host']
            if status=='FAIL' and old=='PASS':
                require(not any(z) and m.norm(y)==0,'unexpected miss')
                cause='squares_zero' if any(y) else 'reference_zero'
                why[cause]+=1
                missed.append(b)
            if r['upper'] is None:
                require(r['zero_target'] and not any(a or v for a,v,_ in box),'zero')
                bounds['exact_zero_target']+=1
            else:
                u=Fraction(r['upper'])
                d=max(t for a,v,t in box)
                low=sum((max(0,a,-v)*(d//t))**2 for a,v,t in box)
                high=sum((max(abs(a-x*t),abs(v-x*t))*(d//t))**2 for (a,v,t),x in zip(box,z))
                proven=(u>=0 and low>0 and (high*u.denominator**2<=low*u.numerator**2 or (not any(z) and u>=1)))
                bounds['proved' if proven else 'unresolved']+=1
                if not proven: bad.append(k)
        votes[old+' to '+status]+=1
        identity=dict(index=i,mode=mode,fallback=fb,raw_sha256=m.sha(line),stored_sha256=m.sha(src),z_sha256=final)
        side=dict(query_sha256=m.sha(q),wire_sha256=m.sha(packets))
        require(c==dict(identity,**side,legacy=old,exact=status,miss_cause=cause),('oracle',k))
        for key,value in dict(identity,z64le=zhex,status=status,delivered=ok).items():
            require(r[key]==value,(k,key))
        require(b==dict(index=str(i),format=mode,fallback=str(fb),original_path=w[5].decode(),old=old,independent=status,
            corrected=status,cause=cause or '',method=r['method'],upper=r['upper'] or '',stored_sha256=m.sha(src),
            raw_sha256=m.sha(line),**side,nominal_sha256=nom or '',final_sha256=final or ''),('row',k,b))
require(missed==csvfile('recovered-864.csv'),'missed rows')
pin=m.sha(b''.join(bytes.fromhex(r['raw_sha256']) for r in missed))
require(pin==m.MISSES,'recovered digest')
tests=Counter()
for axis,sign,perm in itertools.product((0,63),(-1,1),itertools.permutations([2**64,2**10,-2**64])):
    data=bytearray(33920)
    for t,w in enumerate(perm):
        off=128*(133+4+t)+2*axis
        data[off:off+2]=struct.pack('<f',sign*w)[2:]
    box,y=m.derive(data)
    iv,pt,norm=o.reference(bytes(data))
    for val in (0.,7.75):
        v=[0.]*64;v[axis]=sign*val
        for mode in m.MODES:
            z=m.vector(struct.pack('<64d',*v),mode)
            expect='PASS' if val else 'FAIL'
            require(m.grade(box,z)==o.exact_vote(v,iv)==expect,'order test')
            legacy=m.serial(y,z)['host']
            require(legacy==o.legacy_vote(v,pt,norm),'order serial')
            tests[legacy+' to '+expect]+=1
ctl=readlines(controls/'controls.jsonl')
require(digest(controls/'controls.jsonl')=='f1a5631cadcfd206ded2c261873013a8bf90df51995d4cf759f9a7af621bbc95','controls')
synth=csvfile('synthetic.csv')
for a,b in zip(ctl,synth,strict=True):
    require(a['name']==b['name'] and a['expected']==b['expected']==b['actual'],'control')
print(json.dumps(dict(tolerance='1/10',manifest=digest(manifest),oracle=digest(fresh/'oracle.jsonl'),
    exact_checks=len(h),votes=votes,causes=why,missed_pin=pin,upper=bounds,inconclusive=bad,
    independent_144=tests,archived_control_matches=len(ctl),native_replay=False),indent=2,sort_keys=True))
