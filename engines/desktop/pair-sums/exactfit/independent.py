"""Second proof audit. No import of proposal code, Desktop guards or their fitter.

Shares the cohort, moment bank and proven spectral cap. Decodes each selected
moment individually and evaluates the inequalities directly using rational
numbers. Checks the final 240-column release only, including the zero prefix.
"""
import math,sys,os,json,gzip,time
from pathlib import Path
from fractions import Fraction
from collections import Counter
root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root/'scripts'),str(root/'proof')]
from bank import Bank
from latent import blocks,coeffs,payload
from spectral import spectral_cap
from intake import need,sha,dump

def dot(a,b):
    return sum(x*y for x,y in zip(a,b,strict=True))

def norm2(x):
    return dot(x,x)

def up(x):
    return math.isqrt(x-1)+1 if x else 0

def ceilsqrt(x):
    return up(math.ceil(x))

def mv(H,x):
    return [dot(h,x)for h in H]

def separate(d,B,c,G,hi):
    z=dot(d,B)
    m=dot(d,mv(G,d))*c*c
    h=norm2(d)*hi*hi
    return z>0 and z*z>m+h and (z*z-m-h)**2>4*m*h

def decode(x):
    # Shift each of 65 signed 128-bit lanes to the center of an unsigned word.
    bias=1<<127
    offset=bias*((1<<(128*65))-1)//((1<<128)-1)
    v=(x+offset).to_bytes(65*16,'little')
    return [int.from_bytes(v[i:i+16],'little')-bias for i in range(0,len(v),16)]

def decide(st,Q,ids,co):
    n=st.n
    K=99<<133
    e=3206557*n
    m=st.m
    need(Q.D>e,'positive denominator')
    err=list(Q.R)
    center=[K*(n*x+(Q.D-Q.qmass)*u)-1600*n*Q.D*z for x,u,z in zip(Q.Vq,st.U,Q.Z,strict=True)]
    need(len(ids)==len(set(ids))<=240 and all(type(t)==int and abs(t)<1<<62 for t in co),'support')
    for j,d in zip(ids,co,strict=True):
        need(type(j)==int and 0<=j<len(st.blobs),'id')
        s,*p=decode(st.blobs[j])
        need(s==sum(m[i]*x for i,x in st.columns[j]),'mass')
        k=d<<35
        for i,x in st.columns[j]:err[i]-=x*k
        for i in range(64):center[i]+=k*K*(n*p[i]-s*st.U[i])
    G=st.geo.G
    into=mv(G,center)
    m1=dot(center,into)
    m2=norm2(into)
    b2=norm2(center)
    a=sum(x*w for x,w in zip(err,m,strict=True))
    A=n*sum(x*x*w for x,w in zip(err,m,strict=True))-a*a
    rminus=n*sum(m[i]*(err[i]-err[j])**2 for i,j in st.pairs)
    rplus=2*A-rminus
    gp=st.geo.T
    gm=st.geo.D
    Ld,Lp,L=st.geo.LD,st.geo.LT,st.geo.L
    need(rplus>=0 and rminus>=0,'residual')
    T=min(2*L,Ld+Lp)
    x=max(0,T-Ld,min(Lp,T,Fraction(T*rplus,2*A or 1)))
    y=T-x
    twoL=ceilsqrt(rplus*x)+ceilsqrt(rminus*y)+up(2*e*e*T)
    twoH=up(rplus*dot(center,mv(gp,center)))+up(rminus*dot(center,mv(gm,center)))+up(4*e*e*m1)
    M=up(e*e*norm2([K*u-1600*n*z for u,z in zip(st.U,Q.Z,strict=True)]))
    base=(160*n)**2*norm2(Q.Z)
    lo=math.isqrt((Q.D-e)**2*base)-M
    hi=up((Q.D+e)**2*base)+M
    if lo>=0 and 4*(b2+K*twoH)+(K*twoL)**2<=4*lo*lo:return 'PASS','direction'
    if lo>=0 and 2*up(b2)+K*twoL<=2*lo:return 'PASS','triangle'
    z=2*b2-K*twoH
    if z>0 and z*z>4*b2*hi*hi:return 'MISS','direction'
    if 2*math.isqrt(b2)>2*hi+K*twoL:return 'MISS','triangle'
    c=K*(up(A)+e)
    if lo>=0 and b2+2*c*up(m1)+c*c*L<=lo*lo:return 'PASS','ellipsoid'
    if lo>=0 and m1:
        d=up(m1)
        for _ in range(3):
            t=L+Fraction(d,c)
            upper=b2+c*c*t+m1/t+m2/(t*(t-L))
            if upper<=lo*lo:return 'PASS','rational'
            d=ceilsqrt((m2+(L*m1-m2)*((t-L)/t)**2)/L)
    if separate(center,center,c,G,hi):return 'MISS','support'
    for shift in (0,up(m1)):
        direction=[(L*c+shift)*b-c*g for b,g in zip(center,into,strict=True)]
        if separate(direction,center,c,G,hi):return 'MISS','dual'
    return 'HOLD','unknown'

def audit(src,proofs):
    t=time.process_time()
    poly=coeffs(src)
    raw=gzip.decompress((proofs/'proofs.jsonl.gz').read_bytes())
    need(sha(raw)=='5093d5e792e6994235f64620be04bb32073e99e00dc6a7259e0cc09b75b754e0','proof pin')
    docs=iter(json.loads(r)for r in raw.splitlines())
    outcomes=[]
    categories=Counter()
    started=Counter()
    for prefix,rs,asks in blocks('main'):
        st=Bank(rs,poly,upper=spectral_cap)
        for Q in st.queries(asks):
            key,ids,trials=next(docs)
            need(tuple(key)==Q.key and len(trials)==int(bool(ids)),'identity or proof count')
            early,how=decide(st,Q,[],[])
            started[early]+=1
            outcome=early
            if ids:
                length,co=trials[0]
                need(len(ids)==length==len(co),'bound prefix')
                outcome,how=decide(st,Q,ids,co)
                need(early in ('HOLD',outcome),'contradiction')
            outcomes.append([key,payload(Q.Z),outcome,len(ids)])
            categories[outcome+'_'+how]+=1
    need(len(outcomes)==1728 and next(docs,None) is None,'fixed cohort')
    trusted=(proofs/'decisions.jsonl').read_bytes()
    need(sha(trusted)=='26b64fbcf216c9f3b54cf2cc550cf66c3b8d28c54f5922421f766f6760b63339','decision pin')
    reference=[json.loads(r)for r in trusted.splitlines()]
    disagreement=[key for (key,w,s,k),r in zip(outcomes,reference,strict=True) if [key,w,s,k]!=[r['key'],r['hex'],r['status'],r['k']]]
    receipt=dict(keys=len(outcomes),zero_terms=dict(started),final=dict(categories),disagreement=disagreement,
                 cpu_s=time.process_time()-t,python=sys.version.split()[0],decisions_sha256=sha(trusted),proof_sha256=sha(raw))
    print(json.dumps(receipt),flush=True)
    need(not disagreement,'arithmetic disagreement')
    return receipt

if __name__=='__main__':
    os.umask(0o077)
    receipt=audit(Path(sys.argv[1]),Path(sys.argv[2]))
    if len(sys.argv)==4:dump(Path(sys.argv[3]),receipt)
