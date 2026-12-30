"""Second numerical pass over physical bytes. Does not import any proposed reader."""
from pathlib import Path
import sys,hashlib,lzma,csv,json,struct
from collections import Counter,defaultdict
from math import isqrt
D=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(D/'orbit_prior/deliver'))
import taylor as t
need=t.require
U=10**210
def sha(b):return hashlib.sha256(b).hexdigest()
def load(p):return json.loads(p.read_bytes())
def parse(s):return tuple(int(k,16)for k in s.split())
def sq(a,b):return (0 if a<=0<=b else min(a*a,b*b),max(a*a,b*b))
def ratio(box,w):
    nl=nu=dl=du=0
    for (x,y),word in zip(box,w,strict=True):
        z=t.decode(word)<<t.DIGITS
        a,b=sq(x,y);dl+=a;du+=b
        a,b=sq(x-z,y-z);nl+=a;nu+=b
    if not du:
        need(not nu,'exact zero')
        return None
    need(dl>0,'unproved denominator')
    return isqrt(U*U*nl//du),1+isqrt(U*U*nu//dl)
def pack(x):
    need(len(x)==20480 and not any(x[14336:]),'padding')
    v=[]
    for k in range(2048):
        n=int.from_bytes(x[k*7:k*7+7],'little')
        r=[]
        for _ in range(6):
            n,w=divmod(n,512)
            need(w<=256,'field')
            r.append(w-128)
        need(not n,'spare bits')
        v.append(tuple(r))
    return v
def main(sources):
    print('group,id,raw,a,b,j,nearest,truth,zeros,ties,negative_zero,gate_equality,lo_minus_tenth,hi_minus_tenth,actual_upper,dense_upper,box_sha,checks')
    hashes=set();keys=set()
    for src in sources:
        for name,h in load(src/'receipt.json')['files'].items():need(sha((src/name).read_bytes())==h,'ledger change')
        with lzma.open(src/'wires.xz','rb')as buf,lzma.open(src/'ledger.jsonl.xz','rt')as f:
            for line in (src/'streams.jsonl').read_text().splitlines():
                # No key or group gets to influence a partial sum.
                raw=buf.read(20480)
                ref=t.Original(pack(raw))
                h=sha(raw)
                need(h not in hashes,'source alias')
                hashes.add(h)
                z=json.loads(line)
                need(z['raw']==h,'source')
                for j in range(1,z['planner']['horizon']+1):
                    v=json.loads(next(f))
                    a,b=v['q'];k=h,a,b
                    need(k not in keys and (v['id'],v['index'])==(z['id'],j),'address')
                    keys.add(k)
                    c=ref.check(a,b,None)
                    target=tuple(c['nearest']);box=c['box']
                    need((target,c['feasible'],c['zeros'],c['ties'])==
                         (parse(v['nearest']),v['truth'],v['zeros'],v['ties']),'nearest or verdict')
                    good={}
                    for method,u in v['results'].items():
                        y=u['y'];w=parse(u['w'])
                        need(y in ('HOLD','IMPOSSIBLE','YES') and len(w)==(4 if y=='YES'else 0),'word')
                        need(y=='HOLD'or (y=='YES')==(c['feasible']=='POSSIBLE'),'verdict')
                        if y=='YES':
                            if w not in good:
                                upper=t.probed(w,box,t.DIGITS)[1]
                                need(upper<=0 or (c['threshold_identity']and tuple(map(t.decode,target))==tuple(map(t.decode,w))),'true output')
                                good[w]=upper
                            bad=sum(1<<i for i,z0 in enumerate(target)if w[i]!=z0)
                            need(bad==u['mismatch']and(u['risk'] is None or bad & ~u['risk']==0),'missing nearest warning')
                    g=ratio(box,target)
                    if g is not None and not c['threshold_identity']:
                        need(g[1]<=U//10 if c['feasible']=='POSSIBLE'else g[0]>U//10,'separation')
                    def upper(key):
                        w=parse(v['results'][key]['w'])
                        if not w or g is None:return ''
                        return (g if w==target else ratio(box,w))[1]
                    fields=[z['group'],v['id'],h,a,b,j,v['nearest'],c['feasible'],c['zeros'],c['ties'],c['negative_zero'],
                          int(c['threshold_identity']),g[0]-U//10 if g else '',g[1]-U//10 if g else '',
                          upper(z['planner']['route']),upper('Split'),sha(str(box).encode()),len(good)]
                    print(','.join(map(str,fields)))
            need(not f.read()and not buf.read(),'tail')
        print('verified',src.name,len(hashes),len(keys),file=sys.stderr,flush=True)
if __name__=='__main__':main(list(map(Path,sys.argv[1:])))
