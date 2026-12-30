"""After selection. Certify grouping of nonparallel signed increments.
All dimensions include an extra last coordinate for credit inside this file.
This extension is independent of the frozen 26-method comparison."""
from fractions import Fraction as F
from math import isqrt
from itertools import product
import sys,time,json,runpy,hashlib,resource
from pathlib import Path
search=runpy.run_path('graph.py')['search']

def inner(u,w):
    return sum(a*b for a,b in zip(u,w,strict=True))-2*u[-1]*w[-1]
def add(u,w,k=1):
    return [a+k*b for a,b in zip(u,w,strict=True)]
def pool(v,D,groups):
    # group entries are (positive unnormalized weight, oriented increment)
    if not groups or any(not group for group in groups):raise ValueError('empty')
    P=[];weights=[];guard=0;n=0
    for g in groups:
        p=[0]*(len(v)+1);W=0
        for weight,x in g:
            if type(weight)!=int or weight<=0 or not all(type(a)==int for a in x):raise ValueError('integer inputs')
            W+=weight;p=add(p,x);guard+=abs(x[-1]);n+=1
        P.append(p);weights.append(W)
    if D<guard:raise ValueError('guard at original resolution')
    center=v+[D]
    K=[];B=[];E=[];alpha=[];rho=F()
    for g,p,W in zip(groups,P,weights):
        b=F();e=F()
        for w,x in g:
            # R = W times error relative to w/W times the group sum.
            R=[W*y-w*z for y,z in zip(x,p)]
            b=max(b,F(abs(inner(center,R))+sum(abs(inner(h,R)) for h in P),w))
            e+=F(sum(t*t for t in R[:-1]),W*w)
        k=inner(p,p)
        h=k-2*b
        L=h if h>0 else max(1,k)
        K.append(k);B.append(b);alpha.append(L);E.append(e)
        rho+=e/L if isinstance(L,F) else F(e,L)
    debt=sum(max(0,2*b+rho*h-k) for b,h,k in zip(B,alpha,K))
    return dict(v=v,U=[p[:-1] for p in P],c=[p[-1] for p in P],n=len(P)),F(debt),dict(
        rho=str(rho),energy=list(map(str,E)),cross=list(map(str,B)),curvature=K,weights=weights,
        guard=D-guard,inner_products=n*(len(P)+2)+len(P))
def exact(v,D,rows):
    return max(inner(a,a) for a in endpoints(v+[D],rows))
def endpoints(start,rows):
    def visit(i,a):
        if i==len(rows):yield a
        else:
            yield from visit(i+1,add(a,rows[i],-1))
            yield from visit(i+1,add(a,rows[i],1))
    yield from visit(0,start)
def unpack(p):return [u+[c] for u,c in zip(p['U'],p['c'])]
def controls():
    out=[]
    for v,D,g in [([0,0],2,[[1,2,0],[1,-2,0]]),([0,2],3,[[1,1,0],[1,-1,0]]),
                  ([4,2,0],5,[[2,1,2,2],[2,1,-2,2]])]:
        p,delta,t=pool(v,D,[[(1,x) for x in g]])
        reduced=exact(v,D,unpack(p));full=exact(v,D,g)
        assert reduced<=0<full<=reduced+delta
        out.append(dict(v=v,D=D,rows=g,reduced=reduced,full=full,debt=str(delta),**t))
    try:pool([0],1,[[(1,[0,1]),(1,[0,-1])]])
    except ValueError as e:assert 'guard' in str(e)
    else:raise AssertionError('lost original guard')
    state=362529
    def draw(a):
        nonlocal state
        state=state*48271%2147483647
        return state%a
    counts=dict(checks=0,raw_vertices=0,zero_debt=0,positive_debt=0,strict_loss=0)
    for it in range(256):
        n=1+it%8;d=1+draw(5);m=1+draw(min(4,n));groups=[[] for i in range(m)]
        v=[draw(5)-2 for _ in range(d)]
        for i in range(n):groups[i%m].append((1+draw(4),[draw(7)-3 for _ in range(d+1)]))
        rows=[x for group in groups for w,x in group]
        D=sum(abs(x[-1]) for x in rows)+draw(5)
        p,delta,t=pool(v,D,groups)
        reduced=exact(v,D,unpack(p));full=exact(v,D,rows)
        assert reduced<=full<=reduced+delta
        counts['checks']+=1;counts['raw_vertices']+=2**n
        counts['zero_debt' if not delta else 'positive_debt']+=1
        counts['strict_loss']+=int(full>reduced)
    return dict(random=counts,unsafe_shortcuts=out,negative_guard='rejected')

def build(n,kind):
    # All 64-dimensional, generation deterministic. The last element is credit.
    groups=[];rays=[];m=n//8
    state=17537
    def bit():
        nonlocal state
        state=state*48271%2147483647
        return state%2
    if kind=='rays':v=[2*bit()-1 for _ in range(63)]+[0]
    else:v=[0]*64
    for k in range(8):
        group=[]
        if kind=='rays':
            u=[2*bit()-1 for _ in range(63)]+[0]+[k%5-2]
            for s in (-1,1):
                x=u.copy();x[-2]=s
                for j in range(1,m//2+1):group.append((j,[a*j for a in x]))
                rays.append([a*(m//2)*(m//2+1)//2 for a in x])
        else:
            u=[2+bit() for _ in range(48)]
            for j in range(m//2):
                # Balanced perturbations, distinct up to sign within the group.
                e=[1]+[2*((j>>i)&1)-1 for i in range(5)]+[2*bit()-1 for _ in range(10)]
                for s in (-1,1):group.append((1,u+[s*t for t in e]+[k%3+1]))
        groups.append(group)
    return v,groups,rays

def threshold(z,q):return isqrt(z)+int(isqrt(z)**2!=z)-q
def run():
    gray=runpy.run_path('gray.py')['gray']
    extra=controls();results=[];timing=[]
    for kind in ('rays','distinct'):
        for n in [32,64,128,256,512]:
            v,groups,rays=build(n,kind)
            raw=[x for g in groups for w,x in g]
            assert len(set(map(tuple,raw)))==len(raw)==n
            start=time.process_time_ns()
            if rays:
                # A separate 16-direction collapse by exact collinearity only.
                assert all(inner(x,x)>0 for x in rays)
                ref=dict(v=v,U=[x[:-1] for x in rays],c=[x[-1] for x in rays],n=16)
                table=gray(ref,time.process_time()+10)[0]
                visits=65536
            else:
                assert all(min(x[:48])>=2 and max(map(abs,x[48:64]))<=1 and x[-1]>0 for x in raw)
                # Direct all-minus simultaneously maximizes norm and minimizes credit.
                t=[-sum(col) for col in zip(*raw)]
                table={t[-1]:(sum(x*x for x in t[:-1]),0)}
                visits=1
            T=max(threshold(z,q) for q,(z,_) in table.items())
            refcpu=time.process_time_ns()-start
            assert T-1>=sum(abs(x[-1]) for x in raw)
            profile_hash=hashlib.sha256(json.dumps([v,groups],separators=(',',':')).encode()).hexdigest()
            tests=[]
            for D in (T-1,T,T+max(1,T//8)):
                true=max(z-(D+q)**2 for q,(z,_) in table.items())
                st=time.process_time_ns();p,debt,info=pool(v,D,groups);mp=time.process_time_ns()
                z,s=search(p,D,256);et=time.process_time_ns()
                assert debt==0
                reduced=exact(v,D,unpack(p))
                assert true==reduced<=z+debt
                tests.append(dict(D=D,exact=true,upper=str(z+debt),pass_safe=z+debt<=0,
                   peak=s['peak'],visits=s['generated'],gram=s['gram'],guard=info['guard']))
                timing.append(dict(kind=kind,n=n,D=D,group_ns=mp-st,graph_ns=et-mp,
                    oracle_ns_per_profile=refcpu,peak_kib=resource.getrusage(0).ru_maxrss))
            info.pop('guard')
            results.append(dict(kind=kind,n=n,dimension=64,distinct=n,profile_sha256=profile_hash,
                    pooled=p,debt=str(debt),summary=info,ref_vertices=visits,tests=tests))
    return json.dumps(dict(controls=extra,profiles=results),sort_keys=True,indent=2)+'\n',timing
if __name__=='__main__':
    out,cost=run()
    if sys.argv[1:]==['--write']:
        with open('pool.json','x') as f:f.write(out)
        with open('pool-time.json','x') as f:json.dump(cost,f,indent=2)
    elif Path('pool.json').read_text()!=out:raise AssertionError('pool.json')
    print('PASS group proof, 10 profiles through 512 pages, 256 small comparisons')

