"""Independent rational verification for the additional ticks, plus arithmetic controls."""
from pathlib import Path
import sys,json,math,runpy
from fractions import Fraction as Q
from functools import lru_cache
from collections import Counter
HERE=Path(__file__).resolve().parent
BASE=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(HERE))
import check as c
from check import need,digest,trial,expanded,centered
import moment
short=runpy.run_path(str(BASE/'review/short_proof/check.py'))
const=lru_cache(None)(short['thresholds'])
A=1<<64
need(short['C']==Q(A,A-12),'exp majorant')

def positive(r,tag):
    ticks=[]
    hi=[Q(0),Q(0)]
    for a,(start,p) in r['table'].items():
        a=int(a)
        need(0<a<=1023 and a%2 and 1<=p<=14 and 64<=start<=149,'table')
        for k in range(start,150):
            t=a<<(149-k)
            ticks.append(t)
            need(0<t<=1<<85,'small tick')
            center=tag in ('center80','centered')
            length=6 if center else 12
            ell=(length*a).bit_length()
            m=min(168,2*(820//ell)) if tag=='centered' else 80
            if tag=='centered':
                need(centered.route(t)==(a,k) and centered.ORDERS[ell]==m,'centered route')
            else:
                need(moment.route(t)==expanded.route(t)==(a,k) and (12*a).bit_length()<=20,'80 route')
            stride=(length*a if tag=='moment' else 1<<ell)
            # If |F|>2*R*exp(6t) then |exp(-6t) F|>2R. Direct has factor one.
            factor=Q(A,A-6) if center else Q(1)
            tol=Q(stride,1<<k)**(m+1)
            tol*=Q(1<<602,math.factorial(m)*(1<<(m.bit_length()-1)))*factor
            for j,(d,u,h) in enumerate(((6,4,Q(1,1<<4450)),(12,p,tol))):
                val=max(x/(1<<(k*u)) + y*(1<<(d*k*u))*h for x,y in const(d,u,a))
                need(val<1,'strict integral separation')
                hi[j]=max(hi[j],val)
    need(len(ticks)==len(set(ticks))==r['positive'] and 1+2*len(ticks)==r['signed_including_zero'],'unique')
    need(next(v for v in range(1,65536) if v not in ticks)==r['first_missing'],'first')
    return set(ticks),dict(positive=len(ticks),signed=1+2*len(ticks),
        ceil_millionths=[math.ceil(h*10**6) for h in hi],
        ticks_sha256=digest(b''.join(v.to_bytes(19,'big') for v in sorted(ticks))))

def corners():
    # Algebraic height-envelope probes only, not physical requests.
    ceiling=(1<<601)-1
    total=0
    tally=Counter()
    by_degree=Counter()
    maxbits=0
    guards=0
    for ell in range(4,42):
        start=(((1<<(ell-1))+11)//12)|1
        finish=((1<<ell)-1)//12
        finish-=1-finish%2
        for a in sorted({start,finish}):
            if (12*a).bit_length()!=ell:continue
            m=max(r for r in (40,48,64,80) if r*ell<=1640)
            for k in sorted({64+(a-1).bit_length(),149}):
                t=a<<(149-k)
                need(moment.route(t)==(a,k) and moment.route(-t)==(a,k),'dispatch')
                need((a<<64)<=1<<k and 12*a<1<<k,'tail ratio')
                vecs=[[0]*13,[ceiling]+[0]*12,[0]*12+[ceiling],[0]*12+[-ceiling],
                      [1<<600,-((1<<600)-1)]+[0]*11,[0]*11+[-(1<<580),1<<580]]
                charges=[(a*j)**(m+1) for j in range(13)]
                common=math.factorial(m)
                scalars=[(common//math.factorial(h))<<(k*(m-h)) for h in range(m+1)]
                weights=[sum(v*(a*j)**h for h,v in enumerate(scalars)) for j in range(13)]
                for v in vecs:
                    x=sum(n*u for n,u in zip(v,weights))
                    bound=sum(abs(n)*w for n,w in zip(v,charges))
                    r=bound//(1<<(m.bit_length()-1))
                    limit=sum(map(abs,v))<<((m+1)*ell-(m.bit_length()-1))
                    need(r<=limit<1<<(k+2250),'clip gap')
                    maxbits=max(maxbits,bound.bit_length())
                    raw=x<<k
                    vote=c.sign(raw,r)
                    clipped=max(-(1<<2250),min(x,1<<2250))
                    need(moment.certificate(v,a,k)==(a,k,clipped,r,vote),'state or vote')
                    old=expanded.certificate(v,a,k)
                    need(old==(a,k,clipped,limit,c.sign(raw,limit)) and old[-1] in (0,vote),'monotonicity')
                    tally[vote]+=1
                    total+=1
                    by_degree[m]+=1
    for t in [0,1<<149,-(1<<149),1<<86,-(1<<86),(((1<<41)-1)//12+2)|1]:
        need(moment.route(t)==expanded.route(t)==None,'unintended eligibility')
        guards+=1
    # A signed sum of the next terms can be zero with nonzero remainder.
    for m in [40,48,64,80]:
        need((1<<(m+1))*1**(m+1)-2**(m+1)==0,'signed first')
        need((1<<(m+1))*1**(m+2)-2**(m+2)<0,'signed second')
    need(maxbits<=2282 and 4474<=5158 and 4509<=4522,'bounds')
    return dict(cases=total,votes=tally,degrees=by_degree,outside=guards,
        largest_observed_moment_magnitude_bits=maxbits,unsafe_signed_replacements=4)

def controls(ticks):
    checks=runpy.run_path(str(BASE/'post/all_ticks.py'))
    image=moment.provision()
    out={}
    for name,method in [('additional_centered',centered),('moment',moment)]:
        ts=ticks[name]
        stat=Counter()
        for sign,rows,w in checks['controls']():
            bank=trial.stream.build(rows)
            for t in sorted(ts):
                ref=checks['ref'].solve(bank,t)
                r=method.decide(bank,t,image)
                yes=not t or sign>=0
                eq=not t or sign==0
                need(r[3] and list(r[0])==w==ref['words'] and r[1]==('YES' if yes else 'NO'),'outcome')
                need(yes==ref['feasible'] and eq==ref['equality'] and not ref['zero'],'truth')
                stat[r[1]]+=1
                stat['equal']+=int(eq)
                stat['ties']+=len(ref['proof']['ties'])
        out[name]=dict(outcomes=stat,ticks=len(ts),calls=len(ts)*3)
    return out

def main():
    data=json.loads((HERE/'refined.json').read_bytes())['methods']
    original=json.loads((BASE/'post/region.json').read_bytes())
    old={int(a)<<(149-k) for a,(j,p,m) in original['ranges'].items() for k in range(j,150)}
    coverage={}
    sets={}
    for mode,rec in data.items():
        ts,coverage[mode]=positive(rec,mode)
        need(sorted(ts-old)==rec['added_positive_relative_to_published_centered'],'difference')
        sets[mode]=ts
    new=sets['centered']-old
    need(old<=sets['centered'] and len(old)==1254 and len(new)==7,'old ticks')
    small=sets['moment']
    need(small==sets['expanded']==sets['center80'] and len(small)==72,'scope by order')
    runs=controls({'additional_centered':new|{-x for x in new},'moment':small|{-x for x in small}|{0}})
    add=12+11+80*12
    mult=12+80*13+12
    need((3286+mult,3471+add)==(4350,4454),'moment ledger')
    print(json.dumps(dict(status='PASS',listed=coverage,additional_positive=sorted(new),
         executions=runs,arithmetic=corners(),moment_counts=[3286+mult,3471+add]),
         indent=2,sort_keys=True))
if __name__=='__main__':main()
