"""Preprocessing only. Recover two rank-one line components from three exact projections."""
import sys,math
from pathlib import Path
from itertools import combinations
from collections import defaultdict
HERE=Path(__file__).resolve().parent
HOME=HERE.parent
sys.path[:0]=[str(HERE),str(HOME/'stamps')]
import supplement as supp
from supplement import mix,s,reader,need,w,r,c,g
from combine import a,x
ZERO=(0,0,0,0)
def det(u,v):return u[0]*v[1]-u[1]*v[0]
def dot(u,v):return u[0]*v[0]+u[1]*v[1]
def tangent(u):
    i,j=u
    return (j,-i)if j>0 else(-j,i)
def minus(v):return tuple(-k for k in v)
def primitive(v):
    y=math.gcd(*v)
    if not y:return ()
    if next(j for j in v if j)<0:y=-y
    return tuple(k//y for k in v)
def project(P,u):
    T={}
    for k,v in P.items():a.add(T,dot(k,u),v)
    return T
def strip(T,step):
    if not T or not step:return {}
    if step<0:
        # (1-X^{-d})F= -X^{-d}(1-X^d)F.
        T={i-step:minus(v)for i,v in T.items()}
        step=-step
    Q={}
    vol=[0]*4
    end=max(T)-step
    for i in range(min(T),end+step+1):
        p=T.get(i,ZERO);q=Q.get(i-step,ZERO)
        v=tuple(x+y for x,y in zip(p,q))
        if not any(v):continue
        for l in range(4):vol[l]+=abs(v[l])
        if max(vol)>262144 or i>end or len(Q)>=257:return {}
        Q[i]=v
    return Q
def minor(U,V):
    for i,j in combinations(range(4),2):
        if U[i]*V[j]!=U[j]*V[i]:return i,j
def solve(u,t,v,h):
    d=det(u,v)
    if not d:return
    i,s0=divmod(v[1]*t-u[1]*h,d)
    j,s1=divmod(u[0]*h-v[0]*t,d)
    if not s0 and not s1 and max(abs(i),abs(j))<=128:return i,j
def lift(u,v,w,V,S,T,ij):
    i,j=ij
    Z={k:n[i]*V[j]-n[j]*V[i]for k,n in T.items()if n[i]*V[j]!=n[j]*V[i]}
    if not Z or len(Z)!=len(S):return
    # The minimum projected exponent picks a known endpoint also for negative slopes.
    t=(min if det(w,v)*det(u,v)>0 else max)(S)
    anchor=solve(u,t,w,min(Z))
    if not anchor:return
    level=dot(v,anchor)
    line={}
    for e,n in S.items():
        p=solve(u,e,v,level)
        if p is None or Z.get(dot(p,w))!=n[i]*V[j]-n[j]*V[i]:return
        line[p]=n
    return line
def profile(P,ls):
    U=[]
    for u in ls:
        z=project(P,u)
        if not z:yield u,()
        else:
            it=iter(z.values());ref=primitive(next(it))
            if all(primitive(n)==ref for n in it):yield u,ref
def recover(P,ls):
    # Exact residual checks make a failed structural model harmless.
    signatures=list(profile(P,ls))
    singles=[z for z in signatures if z[1]]
    roots=[tangent(u)for u,T in signatures if not T]
    def projected(u,e):
        z=project(P,u)
        return strip(z,dot(u,e))if e else z
    for (u,U),(v,V) in combinations(singles[:4],2):
        ij=minor(U,V)
        if not ij:continue
        for e in [*roots[:2],None]:
            A=projected(u,e);B=projected(v,e)
            if not A or not B or max(len(A),len(B))>257:continue
            for h in ls:
                if h in (u,v)or(e and dot(e,h)==0):continue
                T=projected(h,e)
                if not T:continue
                J=lift(u,v,h,V,A,T,ij)
                if not J:continue
                K=lift(v,u,h,U,B,T,ij)
                if not K:continue
                residual=P.copy()
                for H in [J,K]:
                    for k,z in H.items():
                        a.add(residual,k,minus(z))
                        if e:a.add(residual,(k[0]+e[0],k[1]+e[1]),z)
                if len(residual)>2048 or max(c.l1(residual))>262144:continue
                if any(project(residual,d)for d in (u,v,h)):continue
                # Need the two lines and translated copies inside the supported square.
                if e and any(max(abs(k[0]+e[0]),abs(k[1]+e[1]))>128 for H in (J,K)for k in H):continue
                return [(J,e),(K,e)],residual,dict(u=u,v=v,mixed=h,common=e)
    return [],{},{}
def reduce_lines(L):
    parts=[]
    for J,e in L:
        K,Q,_=a.reduce(J)
        factors=tuple(sorted(K+(e,)))if e else K
        parts.append((factors,Q))
    return parts
def cases(P):
    ls=sorted([x.TABLE[j]for j in x.roots(P)if sum(map(abs,x.TABLE[j]))<=4],key=lambda h:(sum(map(abs,h)),h))
    if not 5<=len(ls)<=12:return [],{},{},[]
    L,R,info=recover(P,ls)
    return reduce_lines(L),R,info,ls
def diagnostic(m):
    gen,key=supp.matrix(m)
    for i,(n,_,p,_) in enumerate(gen.generate(key)):
        if m=='repeat'and i%2:continue
        P=a.coalesce(p)
        lines,R,z,ls=cases(P)
        if not ls:continue
        print(n,'|P|',len(P),'residual',len(R),'carriers',[(len(k),len(q))for k,q in lines],z)
        if not R:continue
        need(a.expand(lines+[((),R)])==P,'line identity')
        K,Q,fail=a.reduce(R)
        print('   quotient',len(K),len(Q),max(c.l1(Q)),fail,'quote',r.cost_bound(lines+[(K,Q)]),'allowed',r.allowed(lines+[(K,Q)]))
        J,route,_,_=w.w.select(R,3)
        print('   select',route,[(len(k),len(q))for k,q in J],r.cost_bound(J+lines),'color',len(a.colors((*k,*v)for k,v in R.items())))
        print('   extents',(min(u for u,v in R),max(u for u,v in R),min(v for u,v in R),max(v for u,v in R)),flush=True)
if __name__=='__main__':
    for m in sys.argv[1:]:diagnostic(m)
