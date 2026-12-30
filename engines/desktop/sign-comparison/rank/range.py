"""Find sufficient ticks by replacing every failed standard Hermite row at once.
Run from a verified supplement with python3 -IBS rank/range.py BASE.
Proof search only. No grading inputs or reader executions.
"""
from pathlib import Path
from math import gcd,lcm,factorial
from functools import lru_cache
from collections import Counter
from hashlib import sha256
import runpy,sys,json
BASE=Path(sys.argv[1]).resolve()
HERE=Path(__file__).resolve().parent
def need(x):
    if not x:raise ValueError("rank search check")
def digest(v):return sha256(v).hexdigest()
pinned=(BASE/'SHA256SUMS').read_bytes()
need(digest(pinned)=='31835e96eb9ed44f665c82953f0bfaf1b3e7837d137623029978fdcd5166ed8d')
file=BASE/'post/region.py'
need((digest(file.read_bytes())+'  post/region.py') in pinned.decode().splitlines())
source=runpy.run_path(str(file))
C=1<<64
d=12
M=102<<592

@lru_cache(None)
def tables(p):
    # Recover standard rows by synthetic division. Add W times ascending
    # powers of x-6. Integrate on every constant-sign unit interval.
    L=(d+1)*p
    z,lines=source['table'](d,p)
    old=[(L-1,p-1,area,z,items) for area,items in lines]
    N=L+d
    den=lcm(*range(1,N+2));weights=[den//(j+1) for j in range(N+1)]
    coeff=[source['poly'](d,p,j) for j in range(d+1)]
    # Both old and new use the half range of the primitive on integer nodes.
    # Rebuild the old weights via exact synthetic division on each segment.
    updates=[]
    for i,(n,m,z0,y0,items) in enumerate(old):
        v=lo=hi=0
        check_area=0
        for j,b in enumerate(coeff[:-1]):
            c=[0]*L
            c[-1]=1
            for r in range(L-1,0,-1):
                c[r-1]=b[r]-(j-i)*c[r]
            need(b[0]==(j-i)*c[0])
            step=sum(x*y for x,y in zip(c,weights))
            v+=step;lo=min(lo,v);hi=max(hi,v)
            check_area+=abs(step)
        need(check_area*y0==den*z0 and 0<hi-lo<=check_area)
        updates.append((n,m,hi-lo,den*2,items))
    old=updates
    new=[]
    for ell in range(d+1):
        v=lo=hi=0
        for j,poly in enumerate(coeff):
            need(len(poly)==L+ell+1 and not any(poly[:p]) and poly[-1]==1)
            if j<d:
                v+=sum(x*y for x,y in zip(poly,weights))
                lo=min(v,lo);hi=max(v,hi)
        area=hi-lo
        facts=[]
        for i,v in enumerate(zip(*coeff,strict=True)):
            q=gcd(*v)
            if q:facts.append((L+ell-i,((q*factorial(i))//factorial(p))<<(64*(i-p))))
        need(area>0 and facts[0][0]==L+ell-p)
        new.append((L+ell,p,area,2*den,facts))
        for j,b in enumerate(coeff):
            c=j-d//2
            coeff[j]=[c*b[0]]+[c*b[i]+b[i-1] for i in range(1,len(b))]+[1]
    return old,new

def compile_rows(a,p,m):
    ell=(6*a).bit_length()
    # tolerance numerator carries 2^(ell(m+1)), denominator later includes 2^(k(m+1)).
    num=(2*C*M<<((m+1)*ell));den=(C-6)*factorial(m)*(1<<(m.bit_length()-1))
    aa=[1]
    for i in range((p+1)*(d+1)):aa.append(aa[-1]*a)
    def row(params):
        n,r,area,z,items=params
        g=gcd(*(x*aa[b] for b,x in items))
        return (n,r,C*M*aa[n+1]*area*den,C*factorial(n)*num*z,(C-12)*factorial(r)*g*z*den)
    return tuple(list(map(row,group)) for group in tables(p))

def test(par,k,m):
    # Multiply the two nonnegative terms by 2^((m+1)*k).
    n,r,x,y,z=par
    return (x<<((m-r)*k))+(y<<((n-r)*k)) < z<<((m+1)*k)

def positive(reg):
    return {int(a)<<(149-k) for a,(j,*_) in reg['table'].items() for k in range(j,150)}

def midpoint(a):
    # Stronger uncentered absolute-area condition suffices for the midpoint rows here.
    z,items=source['table'](6,4)
    def midvals(raw):
        area,terms=raw
        g=gcd(*(x*a**v for v,x in terms))
        return (C*(1<<296)*area*a**28,C*factorial(27)*z,(C-12)*factorial(3)*g*z)
    pars=list(map(midvals,items))
    return lambda k:all((x<<(4450-4*k))+(y<<(24*k)) < z0<<4450 for x,y,z0 in pars)

def main():
    prev=json.loads((HERE.parent/'refined.json').read_bytes())['methods']['centered']
    old=positive(prev)
    methods={}
    settings=(12,11,13,10)
    for a in range(1,256,2):
        ell=(6*a).bit_length()
        m=min(168,2*(820//ell))
        mids=midpoint(a)
        # Only the range in this explicit list is being investigated.
        for p in settings:
            base,extra=compile_rows(a,p,m)
            for k in range(149,63+(a-1).bit_length(),-1):
                if (a,k) in methods:continue
                if not mids(k):continue
                removed=[i for i,par in enumerate(base) if not test(par,k,m)]
                if all(test(t,k,m) for t in extra[:len(removed)]):
                    methods[a,k]=[p,removed]
    vals=[[a,k,p,omit] for (a,k),(p,omit) in sorted(methods.items())]
    new={a<<(149-k) for a,k,_,_ in vals}
    basic=set(json.loads((HERE/'swap.json').read_bytes())['extra_positive'])
    need(len(new)==len(vals) and old|basic<=new)
    gap=next(x for x in range(1,10000) if x not in new)
    extra=[r for r in vals if r[0]<<(149-r[1]) not in old]
    result=dict(positive=len(vals),signed=2*len(vals)+1,added=2*len(extra),
        first_missing=gap,swap_sizes=Counter(len(r[3]) for r in extra),
        added_multiplicities=Counter(r[2] for r in extra),
        previous_positive=len(old),extra_positive=sorted(new-old),
        ticks_sha256=digest(b''.join(t.to_bytes(19,'big') for t in sorted(new))),
        search=dict(odd_parts_to=255,tested_multiplicities=settings,midpoint=4,central_shift=6),
        schema=['odd','denominator_exponent','base_multiplicity','replaced_indices'],proofs=vals)
    print(json.dumps(result,sort_keys=True,separators=(',',':')))
if __name__=='__main__':main()
