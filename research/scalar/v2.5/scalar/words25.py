"""Post-score physical check. No producer kernel imports. Reuses input generators only.
Use e.g. python3 -IBS words25.py parent inputs/swarm scalar/observed."""
import json,csv,sys,struct
from collections import Counter
from decimal import Context,Decimal
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
P,G,O=map(lambda s:Path(s).resolve(),sys.argv[1:])
sys.path[:0]=[str(Path(__file__).resolve().parent),str(P),str(G/'v25_selective_translation')]
import radii, compare as inputs, run_v25_frozen_comparison as co
def test(v):
    if not v:raise ValueError('audit')
def datasets():
    yield 'hist',inputs.inputs(json.loads((P/'draw24.json').read_bytes())['seed'])
    def stress():
        for q in (-16,16):
            a,b=(65,-63)if q>0 else(-63,65)
            for k in range(-128,128):
                yield ('v24_translation',str(k),'translation_pair',7,[(k,a,0,0,0),(k+1,b,0,0,0)]+[(0,)*5]*2046,(q,))
    yield 'sweep',stress()
    yield 'cobalt',(('v25_unseen',*x)for x in co.v25_streams(co.UNSEEN_SEED))
    yield 'fresh',radii.challenge(json.loads(Path(__file__).with_name('draw.json').read_bytes())['seed'])
D=Context(prec=120)
@lru_cache(None)
def exp(n):
    return int(D.to_integral_value(D.scaleb(D.exp(D.divide(Decimal(n),Decimal(512))),112)))
def lift(w):
    test(0<=w<65536 and w&32767<=16256)
    v=w&32767;e,f=divmod(v,128)
    a=f if e==0 else (128+f)<<(e-1)
    return -a if w&32768 else a
def main():
    with (O/'paired.csv').open()as f:ledger=list(csv.DictReader(f))
    ledger.reverse()
    total=Counter()
    for s,it in datasets():
        for panel,n,_,m,rows,qs in it:
            raw=sha256(b''.join(struct.pack('<hhhhh',*a) for a in rows)).hexdigest()
            a={}
            for k,*vs in rows:
                u=a.setdefault(k,[0]*5)
                for j,v in enumerate((1,*vs)):u[j]+=v
            for q in qs:
                center=[0]*5;rad=[0]*5
                for k,v in a.items():
                    w=exp(k*q)
                    for j,t in enumerate(v):
                        center[j]+=w*t
                        rad[j]+=abs(t)*int(k!=0)
                d,*N=center;b,*R=rad
                test(d>b)
                lower=sum(max(0,abs(v)-r)**2 for v,r in zip(N,R))
                zero=all(v==r==0 for v,r in zip(N,R))
                test(lower>0 or zero)
                impossible=lower>0 and 121*sum((abs(v)+r)**2 for v,r in zip(N,R))<<252 < 100*(d-b)**2
                total['impossible']+=int(impossible)
                total['requests']+=1
                total['zero_targets']+=int(zero)
                for tag in ('selective-shift','coarse','support','weighted','centered'):
                    x=ledger.pop()
                    test((s,panel,n,m,q,raw,tag)==(x['suite'],x['panel'],x['name'],int(x['m']),int(x['q']),x['raw'],x['method']))
                    if not int(x['yes']):
                        test(impossible and x['words']=='')
                        total['holds_proven']+=1
                        continue
                    test(not impossible)
                    z=[lift(int(w,16))for w in x['words'].split()]
                    test(len(z)==4)
                    # In raw numerator ticks the true residual is N - 128 D z.
                    upper=sum((abs((v<<126)-d*t)+(r<<126)+abs(t)*b)**2 for v,r,t in zip(N,R,z))
                    test(100*upper<=lower<<252)
                    if x['upper']:
                        if float(x['upper'])==0:
                            test(all(all((v<<126)==t*coeff[0] for t,v in zip(z,coeff[1:]))for coeff in a.values()))
                            upper=0
                        a1,b1=float(x['upper']).as_integer_ratio()
                        test(upper*b1*b1<=(lower*a1*a1)<<252)
                    total['yes']+=1
    test(not ledger)
    print(json.dumps(dict(total,status='PASS'),sort_keys=True))
if __name__=='__main__':main()
