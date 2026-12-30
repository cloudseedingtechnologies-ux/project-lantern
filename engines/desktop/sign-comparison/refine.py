"""Fresh sufficient ranges from the pinned Hermite tables. No challenges, candidates or seeds.
Rows fail closed. The search bounds are limited and give no maximality result.
"""
import json,hashlib,sys,math
from math import factorial as fac
from pathlib import Path
import runpy
from functools import lru_cache
B=Path(sys.argv[1]).resolve()
def need(x):
    if not x:raise ArithmeticError("separation")
need(hashlib.sha256((B/'SHA256SUMS').read_bytes()).hexdigest()=='31835e96eb9ed44f665c82953f0bfaf1b3e7837d137623029978fdcd5166ed8d')
for s in (B/'SHA256SUMS').read_text().splitlines():
    h,k=s.split('  ',1)
    if k in ('post/region.py','post/region.json'):
        need(hashlib.sha256((B/k).read_bytes()).hexdigest()==h)
tab=runpy.run_path(str(B/'post/region.py'))['table']
Cnum=1<<64
Cden=Cnum-12

@lru_cache(maxsize=1024)
def rows(d,p,a):
    N=(d+1)*p-1
    M,unscaled=tab(d,p)
    c=296 if d==6 else 601
    x=Cnum*(1<<c)*a**(N+1)
    y=Cnum*fac(N)*M
    z=Cden*fac(p-1)*M
    out=[]
    for area,items in unscaled:
        g=math.gcd(*(u*a**v for v,u in items))
        if area*x>=(z*g)<<(p*149):return ()
        out.append((area*x,y,z*g))
    return out

def criterion(d,p,a,policy):
    data=rows(d,p,a)
    if not data:return None
    if d==6:
        h=1
        w=1<<4450
        l=0
    else:
        centered=policy in ('centered','center80')
        stride=(6 if centered else 12)*a
        ell=stride.bit_length()
        m=min(168,2*(820//ell)) if policy=='centered' else 80
        if m*ell>1640:return None
        l=m+1
        if d*p>l:return None
        u=stride if policy=='moment' else 1<<ell
        h=(1<<602)*u**l
        w=fac(m)<<(m.bit_length()-1)
        if centered:
            h*=Cnum
            w*=Cnum-6
    left=[(A*w,B0*h,Z*w) for A,B0,Z in data]
    def vac(k):
        # A / 2^(kp) + B*h / (w * 2^((l-dp)k)) < Z.
        return all((r<<((l-d*p)*k))+(s<<(k*p)) < z<<((l-d*p+p)*k)
                   for r,s,z in left) if l else all(r+(s<<((d+1)*p*k))<z<<(p*k) for r,s,z in left)
    return vac

def solve():
    records={z:{} for z in ('expanded','moment','center80','centered')}
    for a in range(1,1024,2):
        mid=criterion(6,4,a,'')
        if not mid or not mid(149):continue
        for mode in records:
            opts={}
            for p in range(14 if mode=='centered' else 6,0,-1):
                test=criterion(12,p,a,mode)
                if not test or not test(149):continue
                k=149
                while k>64+(a-1).bit_length() and test(k-1) and mid(k-1):
                    k-=1
                # The left-hand side as a function of k is convex in the margin
                # and in the midpoint tests. Recheck every included integer as well.
                need(all(test(j) and mid(j) for j in range(k,150)))
                opts[p]=k
            if opts:
                p=min(opts,key=opts.get)
                records[mode][a]=[opts[p],p]
    prev=json.loads((B/'post/region.json').read_bytes())
    before={int(a)<<(149-k) for a,(j,p,m) in prev['ranges'].items() for k in range(j,150)}
    out={}
    for scheme,items in records.items():
        ticks={a<<(149-k) for a,(j,p) in items.items() for k in range(j,150)}
        need(len(ticks)==sum(150-j for j,p in items.values()))
        if scheme=='centered':need(before<=ticks)
        if scheme=='expanded':need(all(a<<(149-k) in ticks for a,j in {1:115,3:129,5:139,7:146,9:149}.items() for k in range(j,150)))
        out[scheme]=dict(signed_including_zero=2*len(ticks)+1,positive=len(ticks),
              first_missing=next(x for x in range(1,10000) if x not in ticks),
              added_positive_relative_to_published_centered=sorted(ticks-before),
              table=items)
    print(json.dumps(dict(methods=out,scope='Sufficient intervals only. Odd parts to 1023. Selected multiplicities at most 14. No maximality claim.'),indent=2,sort_keys=True))
if __name__=='__main__':solve()
