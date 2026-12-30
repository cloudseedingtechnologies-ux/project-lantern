"""Scalar independent numerical audit. Standard library, no reader or generator imports."""
from bisect import bisect_left
from functools import lru_cache
from itertools import product
from math import factorial,isqrt
import json

# exp(t/512) = exp(t/65536)^128. Use a rational polynomial and
# enclose the result before seven outward squarings. No reader ROM.
P=768
E=1<<P
M=96
S=factorial(M)<<(16*M)
COEF=[S//(factorial(j)<<(16*j)) for j in range(M+1)]
PPQ=10**15
def need(ok,what):
    if not ok:raise ArithmeticError(what)
need(2*E < (factorial(M+1)<<(5*(M+1))),'series tail')
@lru_cache(4097)
def exp_bounds(t):
    need(type(t) is int and abs(t)<=2048,'weight input')
    if t==0:return E,E
    v=0
    for c in reversed(COEF):v=v*t+c
    lo=(v*E)//S-1
    hi=-((-v*E)//S)+1
    need(lo>0,'positive base')
    for _ in range(7):
        lo=(lo*lo)>>P
        hi=-((-hi*hi)>>P)
    return lo,hi

# Positive BF16 lattice with integer unit 2^-133 and word <= +1.
LATTICE=tuple(range(128))+tuple(m<<r for r in range(127) for m in range(128,256))
LATTICE=LATTICE[:0x3f81]
need(LATTICE[-1]==1<<133,'lattice endpoint')
def decode(w):
    need(type(w) is int and 0<=w<=65535 and (w&32767)<len(LATTICE),'unit BF16')
    return (-1 if w>=32768 else 1)*LATTICE[w&32767]

def proposal_ok(t,d,w):
    # Check both neighbors in the finite clipped output lattice.
    u=decode(w)
    need(u==0 or t*u>0,'center sign')
    x=min(abs(t)<<126,d<<133)
    z=w&32767
    a=abs(x-d*abs(u))
    for alt in (z-1,z+1):
        if 0<=alt<len(LATTICE):
            b=abs(x-d*LATTICE[alt])
            need(a<b or a==b and z%2==0,'BF16 rounding cell')

def certify(box,words):
    dmin,dmax=box[0]
    if dmin<=0:
        need(not words,'unsafe denominator proposal')
        return False,0
    need(len(words)==4,'proposal length')
    for interval,w in zip(box[1:],words):proposal_ok(sum(interval),dmin+dmax,w)
    z=list(map(decode,words))
    # Direct relation between raw numerator and actually delivered BF16,
    # separate from the reader's completed-square predicate.
    yes=True
    for d in (dmin,dmax):
        for vertex in product(*box[1:]):
            err=sum(((v<<126)-d*y)**2 for v,y in zip(vertex,z))
            signal=sum(v*v for v in vertex)<<252
            if 100*err>signal:yes=False
    return yes,32

def distance_to_lattice(a,b,d):
    # Distance from [a/d,b/d] in units 2^-133 to nearest BF16, times d.
    if a<=0<=b:return 0
    if a<0:a,b=-b,-a
    i=bisect_left(LATTICE,-((-a)//d))
    best=a-LATTICE[i-1]*d
    if i<len(LATTICE):best=min(best,max(0,LATTICE[i]*d-b))
    return best

def impossible(bounds):
    p,r=bounds[0]
    c=p*r
    lo=hi=0
    for a,b in bounds[1:]:
        l=(a<<126)*(p if a>=0 else r)
        h=(b<<126)*(r if b>=0 else p)
        lo+=distance_to_lattice(l,h,c)**2
        hi+=max(abs(l),abs(h))**2
    return 100*lo>hi

class Ref:
    def __init__(self,rows):
        need(len(rows)==2048,'row count')
        data={}
        for row in rows:
            need(len(row)==5 and all(type(v) is int and abs(v)<=128 for v in row),'row')
            k=row[0]
            u=data.setdefault(k,[0]*5)
            u[0]+=1
            for j in range(1,5):u[j]+=row[j]
        self.data=data
        self.cache={}
        self.upper={}
    def bounds(self,q):
        need(type(q) is int and 0<abs(q)<=16,'query')
        if q not in self.cache:
            low=[0]*5;high=[0]*5
            for k,row in self.data.items():
                l,h=exp_bounds(k*q)
                for j,c in enumerate(row):
                    low[j]+=c*(l if c>=0 else h)
                    high[j]+=c*(h if c>=0 else l)
            need(low[0]>0,'physical D')
            b=list(zip(low,high))
            zero=all(not any(r[1:]) for r in self.data.values())
            need(zero or any(l>0 or h<0 for l,h in b[1:]),'insufficient signal precision')
            self.cache[q]=(b,zero,impossible(b))
        return self.cache[q]
    def proof(self,q,words):
        # Group the residual coefficients before bounding. This also
        # handles exact equality to a nonzero constant over all keys.
        raw,zero,no=self.bounds(q)
        need(not no,'delivery for impossible target')
        z=tuple(map(decode,words))
        if zero:
            need(not any(z),'zero signal')
            return 0
        key=(q,z)
        if key in self.upper:return self.upper[key]
        low=[0]*4;high=[0]*4
        for k,row in self.data.items():
            l,h=exp_bounds(k*q)
            for j,v in enumerate(z):
                c=(row[j+1]<<126)-row[0]*v
                low[j]+=c*(l if c>=0 else h)
                high[j]+=c*(h if c>=0 else l)
        a=sum(max(abs(l),abs(h))**2 for l,h in zip(low,high))
        b=sum(max(l,-h,0)**2 for l,h in raw[1:])<<252
        need(b>0,'signal')
        if 100*a>b:
            # Negative correlation between signal and residual can make
            # independent norm bounds conservative at exact equality.
            a,b=0,1
            for d,*n in product(*raw):
                c=sum(((v<<126)-d*w)**2 for v,w in zip(n,z))
                t=sum(v*v for v in n)<<252
                if c*b>a*t:a,b=c,t
        need(100*a<=b,'physical delivered error exceeds 1/10')
        y=isqrt(a*PPQ**2//b)
        self.upper[key]=y+int(y*y*b<a*PPQ**2)
        return self.upper[key]
    def check(self,q,z):
        raw,zero,no=self.bounds(q)
        tr=z['trace']
        need(len(tr)<=10,'attempt count')
        nc=0;accepted=False
        for ev in tr:
            need(not accepted,'extra gate after acceptance')
            box=ev['box'];s=ev['scale']
            need(type(s) is int and s>0 and len(box)==5,'box scale or dimension')
            for span,(l,h) in zip(box,raw):
                need(len(span)==2 and all(type(v) is int for v in span),'endpoint type')
                need(span[0]*E<=s*l<=s*h<=span[1]*E,'physical containment')
            accepted,n=certify(box,ev['words'])
            need(ev['ok'] is accepted,'gate disagreement')
            nc+=n
        ws=z['words']
        need(bool(ws)==accepted,'wrong final disposition')
        ppq=None
        if accepted:
            need(tuple(map(decode,ws))==tuple(map(decode,tr[-1]['words'])),'changed delivery')
            ppq=self.proof(q,ws)
        return dict(attempts=len(tr),boxes=5*len(tr),corners=nc,delivered=accepted,
                    zero=zero,impossible=no,upper_ppq=ppq,upper=None if ppq is None else ppq/PPQ)

def selftest():
    def expect_failure(fn):
        try:fn()
        except ArithmeticError:return
        raise ArithmeticError('negative control accepted')
    for t in (1,31,128,512,2047,2048):
        a,b=exp_bounds(t);l,h=exp_bounds(-t)
        need(a*l<=E*E<=b*h and b-a<1<<20,'reciprocal')
    # Signal N=10..12 and proposal z=11/128, worst error exactly 1/10.
    z=(bisect_left(LATTICE,11<<126),0,0,0)
    box=[(1,1),(10,12),(0,0),(0,0),(0,0)]
    need(certify(box,z)==(True,32),'threshold')
    box[1]=(9,13)
    need(certify(box,z)==(False,32),'outside')
    proposal_ok(1,1<<127,32768) # tie to zero
    expect_failure(lambda:proposal_ok(1,1<<127,1))
    expect_failure(lambda:decode(0x7f80))
    r=Ref([(0,0,0,0,0)]*2048)
    ev=dict(box=[(2048,2048)]+[(0,0)]*4,scale=1,ok=True,words=[0]*4)
    rec=dict(trace=[ev],words=[32768]*4)
    need(r.check(1,rec)['upper_ppq']==0,'negative zero')
    expect_failure(lambda:r.check(1,dict(rec,words=[0,0,0,1])))
    expect_failure(lambda:r.check(1,dict(rec,trace=[dict(ev,ok=False)])))
    for j in range(5):
        a=list(ev['box']);a[j]=(1,1)
        expect_failure(lambda:r.check(1,dict(rec,trace=[dict(ev,box=a)])))
    need(certify([(0,1)]+[(0,0)]*4,())==(False,0),'unsafe D')
    for i in range(4):
        b=[(1,1)]+[(0,0)]*4
        b[1+i]=(1,1)
        need(not impossible(b),'representable')
        b[0]=(1<<127,1<<127)
        need(impossible(b),'half minimum')
    return {'status':'PASS','reciprocal':6,'impossible_axes':4,'negative_controls':9}
if __name__=='__main__':print(json.dumps(selftest(),sort_keys=True))
