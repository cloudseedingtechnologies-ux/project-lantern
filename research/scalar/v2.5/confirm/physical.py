"""Independent proof over physical words, including nonzero coordinates off axis zero.
Usage python3 -IBS confirm/physical.py RUN_DIR"""
from math import factorial
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from collections import Counter
import json,csv,struct,sys
B=Path(__file__).resolve().parent
sys.path.insert(0,str(B))
from panel import panel
def require(v):
    if not v:raise ArithmeticError("binding or inequality")
N=140
Q=factorial(N)*512**N
powers=[Q//(factorial(j)*512**j)for j in range(N+1)]
T=(Q*4**(N+1)*6+5*factorial(N+1)-1)//(factorial(N+1)*5)
@lru_cache(None)
def w(a):
    require(abs(a)<=2048)
    z=0
    for k in powers[::-1]:z=z*a+k
    return z,T if a else 0
def lift(s):
    b=int(s,16);m=b&32767
    require(0<=m<=16256)
    x=m if m<128 else (128+(m&127))<<((m>>7)-1)
    return -x if b>=32768 else x
def run():
    pairs=list(csv.DictReader((Path(sys.argv[1])/'paired.csv').open()))
    pairs.reverse();stats=Counter();axes=Counter()
    for fam,i,m,rows,qs in panel(json.loads((B/'draw.json').read_text())['seed']):
        raw=sha256(b''.join(struct.pack('<5h',*row)for row in rows)).hexdigest()
        groups={}
        for k,*v in rows:
            words=groups.setdefault(k,[0]*5)
            for j,b in enumerate([1]+v):words[j]+=b
        for tag in ('weighted','centered'):
            for q in qs:
                x=pairs.pop()
                require((x['family'],int(x['index']),x['mode'],int(x['q']),x['raw'])==(fam,i,tag,q,raw))
                W=[(*w(q*k),v) for k,v in groups.items()]
                def bounds(j,u,shift):
                    terms=[(a,b,(v[j]<<shift)-v[0]*u)for a,b,v in W]
                    c=sum(a*h for a,b,h in terms)
                    r=sum(b*abs(h)for a,b,h in terms)
                    return max(0,abs(c)-r),abs(c)+r
                d=bounds(0,0,0)[0]
                V=[bounds(j,0,0) for j in range(1,5)]
                lower=sum(a*a for a,b in V)
                upper=sum(b*b for a,b in V)
                require(d>0 and lower>0)
                tiny=(121*upper<<252)<100*d*d
                if tag=='centered':
                    stats['requests']+=1
                    if tiny:
                        stats['proven_impossible']+=1
                        axes[next(j for j,(a,b)in enumerate(V)if a)] +=1
                if x['impossible']=='1':require(tiny)
                for key in ['orig_words','words']:
                    if not x[key]:
                        require(tiny)
                        stats['refusals']+=1
                    else:
                        require(not tiny)
                        y=list(map(lift,x[key].split()))
                        require(len(y)==4)
                        high=sum(bounds(j+1,y[j],126)[1]**2 for j in range(4))
                        require(100*high<=lower<<252)
                        stats['verified_deliveries']+=1
    require(not pairs)
    return dict(counts=stats,impossible_axis_counts=axes,status='PASS')
print(json.dumps(run(),sort_keys=True))
