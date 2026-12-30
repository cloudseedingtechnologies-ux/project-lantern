"""Astra's independent extension of Eight Stars. Synthetic tests, all arithmetic exact.
Run python3 -IBS check.py from this directory. No network or extra packages.
"""
from collections import Counter, defaultdict
from fractions import Fraction as F
from hashlib import sha256
from itertools import combinations, combinations_with_replacement, permutations, product
from pathlib import Path
import json

here = Path(__file__).resolve().parent
pin = "a37252e88ef2a7d77d080893559e150a0822e71698a0e2229a88572f03e62a0e"
def require(test, label):
    if not test:
        raise ArithmeticError(label)

def summary(a,b,w,v):
    """Visible-only decision. b is the retained weighted sum. t=1/10."""
    u=sum(w)
    t=a+u
    lo=sum(x*y for x,y in zip(sorted(w),sorted(v,reverse=True)))
    hi=sum(x*y for x,y in zip(sorted(w),sorted(v)))
    # Denominator 100*a for delta, R, C. All comparisons are integers.
    c=max(abs(99*a*x-100*b) for x in set(v))
    r,delta=10*abs(b),abs(b)
    gate=delta<=r and u*max(0,c-r)<=a*(r-delta)
    radius=10*t*abs(b)
    sharp=(99*a*(b+lo)-100*t*b >= -radius and
           99*a*(b+hi)-100*t*b <= radius)
    return gate,sharp

def scalars(binary):
    weights=[(27,9,9,27,9,9,1,9)] if binary else [(1,1,2,4,7),(9,3,9,1,3)]
    lines=[]
    results={}
    for m in (2,3,4):
        c=Counter()
        groups=defaultdict(set)
        for w in weights:
            n=len(w)
            for vals in product((0,1) if binary else (-1,0,1),repeat=n):
                if binary and sum(vals)!=5:
                    continue
                for h in combinations(range(n),m):
                    kept=[j for j in range(n) if j not in h]
                    a=sum(w[j] for j in kept)
                    b=sum(w[j]*vals[j] for j in kept)
                    page_w=tuple(w[j] for j in h)
                    page_v=tuple(sorted(vals[j] for j in h))
                    gate,sharp=summary(a,b,page_w,page_v)
                    # Independent reference. Compare normalized rationals directly.
                    z=F(b,a)
                    def safe(full):
                        y=F(full,sum(w))
                        return 10*abs(y-z)<=abs(y)
                    actual=safe(sum(x*y for x,y in zip(w,vals)))
                    robust=all(safe(b+sum(x*y for x,y in zip(page_w,perm)))
                               for perm in set(permutations(page_v)))
                    require(robust==sharp and (not gate or robust),(w,vals,h))
                    c.update(rows=1,actual=actual,gate=gate,sharp=sharp,robust=robust)
                    if binary and m==2:
                        mass=a>=90
                        key=(h,tuple(vals[j] for j in kept),sum(page_v))
                        groups[key].add(actual)
                        bits=''.join(map(str,vals))
                        lines.append(','.join([bits,*map(str,[h[0]+1,h[1]+1]),
                                              *map(str,map(int,(mass,actual,gate,robust)))]))
                        c.update(mass=mass,mass_unsafe=mass and not actual,mass_nonrobust=mass and not robust)
        if groups:
            c.update(mixed=sum(len(s)==2 for s in groups.values()),classes=len(groups))
        results[str(m)]=dict(c)
    if binary:
        raw=('\n'.join(lines)+'\n').encode('ascii')
        require(sha256(raw).hexdigest()==pin and raw==(here/'reference.csv').read_bytes(),'CSV')
    return results

def geometry():
    # Shared directions in the eight open sectors. Compare actual vector norms,
    # never just the projected values. Offsets need not point along a sector center.
    directions=[(s*x,t*y) for x,y in [(1,2),(2,1)] for s,t in product((-1,1),repeat=2)]
    alphabet=[(0,0),(0,4),(4,0),(4,4)]
    def page(w,values):
        def score(p):
            return tuple(sum(a*v[j] for a,v in zip(sorted(w),p)) for j in (0,1))
        all_sums={score(p) for p in permutations(values)}
        extreme=[score(sorted(values,key=lambda p: dx*p[0]+dy*p[1])) for dx,dy in directions]
        return all_sums,extreme
    def add(a,b):
        return (a[0]+b[0],a[1]+b[1])
    def far(points,r):
        return max((x+r[0])**2+(y+r[1])**2 for x,y in points)
    def test(ps,es):
        for off in [(0,0),(-21,-7),(5,-23),(-1,6),(-88,-91)]:
            require(far(ps,off)==far(es,off),'support directions')
    pages=[]
    for weights in [(1,9),(2,2),(1,4,12),(4,4,7),(1,1,3,7)]:
        for multiset in combinations_with_replacement(alphabet,len(weights)):
            p=page(weights,multiset)
            test(*p)
            pages.append(p)
    for (p,e),(q,f) in product(pages,repeat=2):
        test({add(x,y) for x in p for y in q},[add(x,y) for x,y in zip(e,f)])
    # Reconstruct CLI's witness assuming A=83, U=17, T=100.
    all_sums,extreme=page((1,4,12),[(4,0),(0,4),(4,4)])
    def resid(pair):
        return tuple(99*(83*4+h)-100*100*4 for h in pair)
    scores=sorted(far([resid(s)],(0,0)) for s in all_sums)
    limit=10**2 * 100**2 * (4**2+4**2)
    require(len(scores)==6 and max(scores)==far(map(resid,extreme),(0,0))==30479360<limit,
            'outside-grid witness')
    return dict(pages=len(pages),ordered_page_pairs=len(pages)**2,
                comparisons=5*(len(pages)+len(pages)**2),witness_scores=scores,limit=limit)

def rounded_mean():
    # Four unit-weight readings. In [1,2), the BF16 step is exactly 1/128.
    # Python round on Fraction implements nearest-even exactly.
    v=[F(156,128),F(157,128)]
    mu=sum(v)/2
    stored=F(round(mu*128),128)
    z=F(1)
    y=(z+mu)/2
    estimate=(z+stored)/2
    err=lambda x: abs(z-x)/abs(x)
    require(err(estimate)==F(7,71)<F(1,10)<err(y)==F(57,569),'rounded mean')
    # Recenter at the returned z. Add a rigorously known uncertainty on y.
    gap=abs(mu-stored)/2
    require(abs(F(99,100)*estimate-z)+F(99,100)*gap > abs(z)/10,'guard must decline')
    return dict(mean=str(mu),nearest_even_bf16=str(stored),actual_y=str(y),
                proxy_y=str(estimate),proxy_relative_error=str(err(estimate)),
                actual_relative_error=str(err(y)),unguarded='false acceptance',guarded='decline')

if __name__=='__main__':
    print(json.dumps(dict(canonical_sha256=pin,binary=scalars(True),
          alternate_signed_profiles=scalars(False),square=geometry(),
          rounded_centroid=rounded_mean()),indent=2,sort_keys=True))
