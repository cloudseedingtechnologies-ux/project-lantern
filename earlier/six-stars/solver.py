#!/usr/bin/env python3
"""Exact robust sign-box checker. Python 3.12+, integers only.
No saved frontier. Optional proof tokens are written to a sink, never read back in search.
"""
import hashlib, json, sys, argparse
from pathlib import Path

def need(cond,message='bad record'):
    if not cond: raise ValueError(message)
def unique(pairs):
    d=dict(pairs)
    need(len(d)==len(pairs),'duplicate field')
    return d
def load(line):
    x=json.loads(line,object_pairs_hook=unique)
    validate(x)
    return x
def validate(x):
    need(type(x) is dict and {'id','a','c','u','v0'}<=set(x)<=
         {'id','a','c','u','v0','family'},'require normalized sign-box schema')
    need(type(x['id']) is str and x['id'].strip() and type(x['a']) is int)
    if 'family' in x:need(type(x['family']) is str)
    def vec(row,k):
        return type(row) is list and len(row)==k and all(type(z) is int for z in row)
    need(all(type(x[k]) is list for k in ('v0','c','u')))
    d,n=len(x['v0']),len(x['c'])
    need(1<=d<=64 and 1<=n<=16 and len(x['u'])==n,'domain requires 1..16 signs, 1..64 dimensions')
    need(vec(x['c'],n) and vec(x['v0'],d) and all(vec(r,d) for r in x['u']),'need exact integers')
def digest(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def physical(x,bits):
    v=x['v0']; u=x['u']; c=x['c']; a=x['a']
    def w(i):return 1 if (bits>>i)&1 else -1
    b=a+sum(w(i)*z for i,z in enumerate(c))
    return sum((v[k]+sum(w(i)*p[k] for i,p in enumerate(u)))**2 for k in range(len(v)))-b*b
def turn(x):return 1 if x>=0 else -1
def put(bits,i,s):return bits | 1<<i if s>0 else bits & ~(1<<i)
def ix(i,j):return i*(i-1)//2+j if j<i else j*(j-1)//2+i
def dot(a,b):return sum(i*j for i,j in zip(a,b,strict=True))
def seed(x,h,J):
    # One deterministic ascent sweep. Its only purpose is a feasible lower bound.
    b=0
    for i,q in enumerate(h): b=put(b,i,turn(q))
    for i,q in enumerate(h):
        for j in range(len(h)):
            if i!=j:q+=J[ix(i,j)]*(1 if b>>j&1 else -1)
        b=put(b,i,turn(q))
    return physical(x,b),b

def flat(mask,h,J,n):
    # Test for epsilon_i * epsilon_j * J_ij = k for every live pair.
    # epsilon_r=1 for the first live vertex r. For nonzero couplings
    # either choice of k determines every other epsilon via edge (r,j).
    R=range(n); r=(mask&-mask).bit_length()-1
    rest=mask^(1<<r); j=(rest&-rest).bit_length()-1
    mag=abs(J[ix(r,j)])
    for k in (-mag,mag) if mag else (0,):
        flip=0
        for j in R:
            if j!=r and mask>>j&1 and k*J[ix(r,j)]<0:flip |= 1<<j
        ok=True
        for i in R:
            if not mask>>i&1:continue
            for j in range(i):
                if mask>>j&1 and J[ix(i,j)]!=(-k if (flip>>i^flip>>j)&1 else k):
                    ok=False
                    break
            if not ok:break
        if not ok:continue
        def H(i):return -h[i] if flip>>i&1 else h[i]
        order=sorted((i for i in R if mask>>i&1),key=H,reverse=True)
        m=len(order);total=-sum(H(i) for i in order)
        best=total+k*m*(m-1)//2
        winner=flip; t=flip
        for cnt,i in enumerate(order,1):
            total+=2*H(i);t^=1<<i
            value=total+k*((2*cnt-m)**2-m)//2
            if value>best:best,winner=value,t
        return best,winner
    return None

def components(mask,h,J,n):
    # Exact only. All interactions between components must be zero.
    remaining=mask; gain=0; chosen=0
    while remaining:
        todo=remaining&-remaining; group=0
        while todo:
            b=todo&-todo; todo^=b
            i=b.bit_length()-1
            group|=b; remaining^=b
            for j in range(n):
                if remaining>>j&1 and J[ix(i,j)]:todo|=1<<j
        if group.bit_count()==1:
            gain+=abs(h[i])
            if h[i]>=0:chosen|=group
        else:
            ans=flat(group,h,J,n)
            if ans is None:return None
            gain+=ans[0];chosen|=ans[1]
    return gain,chosen

def exception_hub(mask,J,n,fallback):
    # Majority magnitude by cancellation, then fully recount. Heuristic
    # affects ordering alone, never a charge, merge, or decision.
    if mask.bit_count()<5:return fallback
    vote=0; pairs=0; majority=0
    for i in range(n):
        if not (mask>>i&1):continue
        for j in range(i):
            if not (mask>>j&1):continue
            x=abs(J[ix(i,j)]);pairs+=1
            if vote==0: majority=x
            vote+=1 if x==majority else -1
    if not vote:return fallback
    odd=0;mx=0;ans=fallback
    for i in range(n):
        if not mask>>i&1:continue
        z=sum(abs(J[ix(i,j)])!=majority for j in range(n) if i!=j and mask>>j&1)
        odd+=z
        if z>mx:mx=z;ans=i
    return ans if odd<pairs else fallback

def solve(x,limit=None,write=None,mode='full'):
    validate(x)
    need(limit is None or (type(limit) is int and limit>=0),'invalid node cap')
    need(mode in ('full','plain'),'unknown mode')
    v,u,a,c=x['v0'],x['u'],x['a'],x['c']
    n=len(c)
    guard=a-sum(map(abs,c))
    # D is the diagonal plus fixed terms. h and D are mutated, then undone.
    D=dot(v,v)-a*a+sum(dot(u[i],u[i])-c[i]*c[i] for i in range(n))
    h=[2*(dot(v,u[i])-a*c[i]) for i in range(n)]
    J=[2*(dot(u[i],u[j])-c[i]*c[j]) for i in range(n) for j in range(i)]
    flat_count=peak=nodes=absolute=charged=forced=split=tail=pair_checks=symmetry=0
    best,winner=seed(x,h,J)
    mask=(1<<n)-1; bits=0; stack=[]
    def emit(t):
        if write is not None:write(bytes((t,)))
    def move(i,s,pending):
        nonlocal D,bits,mask
        mask^=1<<i
        D+=s*h[i];bits=put(bits,i,s)
        for j in range(n):
            if mask>>j&1:h[j]+=s*J[ix(i,j)]
        stack.append((i,s,pending))
    while True:
        if limit is not None and nodes>=limit:complete=False;break
        nodes+=1
        peak=max(peak,len(stack)+1)
        if mask.bit_count()<=2:
            tail+=1;emit(64)
            i=(mask&-mask).bit_length()-1
            if mask.bit_count()==1:
                z=D+abs(h[i]); w=put(bits,i,turn(h[i]))
            else:
                j=mask.bit_length()-1; edge=J[ix(i,j)]
                same=edge+abs(h[i]+h[j]); opp=-edge+abs(h[i]-h[j])
                t=1 if same>=opp else -1
                s=turn(h[i]+t*h[j])
                w=put(put(bits,i,s),j,t*s); z=D+max(same,opp)
            if z>best:best,winner=z,w
        else:
            raw=D
            # Each incident field has its own charge capacity. Visit each edge once.
            cap=[0]*n; payment=0
            choice=-1; order=None; must=False; first=1
            for i in range(n):
                if not (mask>>i&1):continue
                cap[i]=abs(h[i])
                raw+=cap[i]
                row=0; plus=max(0,-h[i]);minus=max(0,h[i])
                for j in range(n):
                    if i==j or not (mask>>j&1):continue
                    e=J[ix(i,j)]; weight=abs(e); row+=weight
                    if j<i:
                        pair_checks+=1;raw+=weight
                        if mode=='full' and e*h[i]*h[j]<0:
                            take=min(cap[i],cap[j],weight)
                            cap[i]-=take;cap[j]-=take;payment+=take
                    if e*h[j]<0:plus+=min(abs(h[j]),weight)
                    if e*h[j]>0:minus+=min(abs(h[j]),weight)
                # Star score is only used to choose an order. Reused fields are
                # never charged to a certificate a second time.
                fix=abs(h[i])>=row and mode=='full'
                rank=(fix,min(plus,minus),row,abs(h[i])) if mode=='full' else (-i,)
                if order is None or rank>order:
                    choice=i;order=rank;must=fix
                    first=turn(h[i]) if fix or plus==minus else turn(minus-plus)
            del cap
            if raw<=best:absolute+=1;emit(65)
            elif raw-2*payment<=best:charged+=1;emit(66)
            elif mode=='full' and (fv:=components(mask,h,J,n)) is not None:
                flat_count+=1;emit(67)
                z=D+fv[0]
                if z>best:best,winner=z,bits|fv[1]
            else:
                if not must and mode=='full':
                    alt=exception_hub(mask,J,n,choice)
                    if alt!=choice:
                        choice=alt; first=turn(h[choice])
                symmetric=(mode=='full' and not must and all(h[k]==0 for k in range(n) if mask>>k&1))
                if symmetric:
                    must=True; symmetry+=1; emit(80+choice)
                else:
                    forced+=int(must);split+=int(not must)
                    emit(choice+(16 if first==1 else 0)+(0 if must else 32))
                move(choice,1 if symmetric else first,not must)
                continue
        while stack:
            i,s,pending=stack.pop()
            for j in range(n):
                if mask>>j&1:h[j]-=s*J[ix(i,j)]
            D-=s*h[i];mask|=1<<i;bits&=~(1<<i)
            if pending:
                move(i,-s,False)
                break
        else:
            complete=True;break
    need(physical(x,winner)==best,'inconsistent winner')
    verdict='FAIL' if guard<0 or best>0 else ('PASS' if complete else 'HOLD')
    need(peak<=max(1,n-1) and nodes<=max(1,(1<<(n-1))-1),'work bound')
    return dict(id=x['id'],input_sha256=digest(x),guard=guard,verdict=verdict,
                maximum=best if complete else None,witness_score=best,bits=winner,
                nodes=nodes,peak_prefixes=peak,symmetry=symmetry,flat=flat_count,forced=forced,split=split,absolute=absolute,
                charged=charged,tail=tail,edge_visits=pair_checks,complete=complete)
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('cases',type=Path)
    ap.add_argument('--limit',type=int,default=None,help='total processed prefixes per case')
    ap.add_argument('--certificates',type=Path,help='new directory for completed tree streams')
    args=ap.parse_args()
    if args.certificates:
        need(args.limit is None,'generate complete proofs without a work cap')
        args.certificates.mkdir(mode=0o700,exist_ok=False)
    seen=set()
    with args.cases.open() as f:
        for index,row in enumerate(f,1):
            x=load(row)
            need(x['id'] not in seen,'duplicate case ID');seen.add(x['id'])
            if args.certificates:
                with (args.certificates/('%06d.tree'%index)).open('xb') as f2:
                    result=solve(x,write=f2.write)
            else:result=solve(x,args.limit)
            print(json.dumps(result,sort_keys=True))
    need(seen,'empty input')
if __name__=='__main__':main()
