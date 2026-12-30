"""Strict live-record ledger. All credit bands evaluated serially.
Scores retained at denominator lcm(nonzero |c|), and a common-component square scale."""
import runpy
from pathlib import Path
from collections import Counter
from fractions import Fraction as F
base=Path(__file__).parent
S=runpy.run_path(str(base/'support.py'));O=runpy.run_path(str(base/'orders.py'))
G=O['g'];E=O['E'];dot=G['dot']
class Overflow(Exception):pass

def gauge(data,p):
    # Transform by b/k. Return a generator for a single final q.
    c=p['c'];U=p['U'];v=p['v'];k=sum(x*x for x in c)
    if not k:return lambda q:data,1
    b=[dot(col,c) for col in zip(*U)]
    t=[dot(row,b) for row in U];l=dot(b,b);h=dot(v,b);d,a,m=data
    gg=[k*k*m[E(i,j)]-k*(x*t[j]+y*t[i])+x*y*l for i,x in enumerate(c) for j,y in enumerate(c[:i])]
    diag=k*k*d-2*k*dot(c,t)+k*l
    def apply(q):
        return (diag+2*k*q*h+q*q*l,
                [k*k*a[i]-k*x*h+q*k*t[i]-q*x*l for i,x in enumerate(c)],gg)
    return apply,k*k

def low(p,data,r):
    # Keep up to r columns with the greatest total pairwise coordinate magnitude.
    U=p['U'];d,a,m=data;n=len(U)
    def charge(k):
        x=[abs(u[k]) for u in U]
        return sum(x)**2-dot(x,x)
    idx=sorted(range(len(U[0])),key=lambda j:-charge(j))[:r]
    latent=[[u[k] for k in idx] for u in U]
    debt=2*sum(abs(m[E(i,j)]-dot(latent[i],latent[j])) for i in range(n) for j in range(i))
    return (d+debt,a,m),latent,debt

def stats():
    return Counter(peak=0,steps=0,generated=0,bands=0,charges=0,gram=0,loss=0,
                   failed_cap=0,proj_ops=0,support_calls=0,support_dp=0,support_terms=0)
def evaluate(p,D,B,kind='base',order='natural',raw=None):
    c=p['c'];n=len(c)
    st=stats()
    if D<sum(map(abs,c)):return None,st
    if raw is None:
        raw=G['data'](p);st['gram']=(n+1)*(n+2)//2
    if order!='natural':raw,c=O['perm'](raw,c,O['order'](raw[2],c,order))
    lam=kind in ('global','two','four','eight','exact','adaptive','discrete','hull','combo')
    num={'two':2,'four':4,'eight':8,'discrete':4,'hull':4,'combo':4}.get(kind,1)
    mode_exact=kind in ('exact','gauge','filtered')
    if kind=='gauge':
        if order!='natural':raise ValueError('unpermuted gauge')
        apply,den=gauge(raw,p);st['gram']+=n+2
    else:apply=lambda q:raw;den=1
    latent=None
    if kind.startswith('rank'):
        if order!='natural':raise ValueError('unpermuted latent')
        raw,latent,debt=low(p,raw,int(kind[4:]));st['debit']=debt
    L=S['scale'](c) if lam else 1
    width,mask=S['spectrum'](c)
    st['bitwidth']=width+1
    reserve=9+(3 if kind=='adaptive' else 0)
    k=(B-reserve)//3
    if k<1:raise ValueError(B)
    st['capacity']=k
    # One record per distinct partial state, plus a reserve for in-flight
    # changes, masks, current band, root incumbent and one worst location.
    def one(lo,hi):
        st['bands']+=1
        diag,a,m=apply(lo)
        layer={(0,(0,)*(len(latent[0]) if latent else n)):0};st['generated']+=1
        st['peak']=max(st['peak'],reserve+1)
        for i in range(n):
            suffix=c[i+1:];w,bits=S['spectrum'](suffix)
            out={};sz=len(layer)
            def emit(s,x,t):
                key=s,x
                if key not in out or out[key]<t:out[key]=t
            for (s,x),val in layer.items():
                if latent:
                    change=2*(a[i]+dot(x,latent[i]))*L;tail=x;delta=latent[i]
                else:
                    change=2*(a[i]+x[0])*L;tail=x[1:];delta=[m[E(j,i)] for j in range(i+1,n)]
                for z in (-1,1):
                    st['steps']+=1
                    r=s+z*c[i]
                    if S['feasible'](w,bits,lo-r,hi-r) is None:continue
                    emit(r,tuple(t+z*h for t,h in zip(tail,delta)),val+z*change)
                    st['generated']+=1;st['proj_ops']+=len(delta)
            st['peak']=max(st['peak'],sz+len(out)+reserve)
            del layer
            if len(out)<=k:layer=out;continue
            # Sorted buckets store references to existing state keys, no duplicated projections.
            buckets={}
            for key in out:buckets.setdefault(key[0],[]).append(key)
            if len(buckets)>k:
                st['failed_cap']+=1
                raise Overflow
            layer={};left=k
            for t,r in enumerate(sorted(buckets,key=lambda s:(len(buckets[s]),s))):
                group=buckets[r];size=len(group);take=min(size,left//(len(buckets)-t));left-=take
                if take==size:
                    for key in group:layer[key]=out[key]
                    continue
                group.sort()
                ends=S['feasible'](w,bits,lo-r,hi-r)
                if ends is None:raise AssertionError('empty group')
                if kind=='hull':ends=(lo-r,hi-r)
                for j in range(take):
                    part=group[j*size//take:(j+1)*size//take]
                    if len(part)==1:
                        key=part[0];layer[key]=out[key];continue
                    mid=tuple((min(col)+max(col))//2 for col in zip(*(q[1] for q in part)))
                    upr=None;orig=max(out[key] for key in part)
                    for key in part:
                        diff=tuple(x-y for x,y in zip(key[1],mid))
                        if latent:
                            diff=tuple(dot(diff,h) for h in latent[i+1:])
                            st['proj_ops']+=len(diff)*len(mid)
                        st['charges']+=1;st['support_terms']+=len(diff)
                        if not lam:tax=sum(map(abs,diff))*L
                        else:
                            st['support_calls']+=1
                            tax=S['support'](diff,suffix,*ends,L)
                            if kind=='discrete':
                                avail=B-reserve-len(out)-len(layer)
                                u,dp,work=S['binary_support'](diff,suffix,*ends,avail)
                                st['support_dp']+=work
                                st['peak']=max(st['peak'],len(out)+len(layer)+reserve+dp)
                                if u is not None:tax=min(tax,L*u)
                                else:st['dp_fallback']+=1
                        candidate=out[key]+2*tax
                        if upr is None or upr<candidate:upr=candidate
                    if upr-orig>st['loss']:
                        st['loss']=upr-orig;st['where']=i;st['worst_credit']=r;st['worst_band_lo']=lo;st['worst_band_hi']=hi
                    key=(r,mid)
                    if key not in layer or layer[key]<upr:layer[key]=upr
            st['peak']=max(st['peak'],reserve+len(out)+len(layer))
            # Release all references to candidate records before another expansion.
            del buckets,group,part,out
        if not layer:raise AssertionError('missing credit')
        return max(score+L*(diag-den*(D+s)**2) for (s,x),score in layer.items())
    def calc(lo,hi):
        try:return one(lo,hi)
        except Overflow:
            # Valid band fallback independent of prefix labels. Use original raw
            # Gram products (rank relaxation has only increased its diagonal).
            d,a,m=raw
            return (d+2*(sum(map(abs,a))+sum(map(abs,m)))-(D+lo)**2)*L*den
    def adapt(lo,hi,depth,prior=None):
        bound=calc(lo,hi)
        if prior is not None:bound=min(bound,prior)
        if not depth or lo==hi or bound<=0:return bound
        mid=(lo+hi)//2
        a=S['feasible'](width,mask,lo,mid);b=S['feasible'](width,mask,mid+1,hi)
        if a is None or b is None:raise AssertionError('partition')
        return max(adapt(*a,depth-1,bound),adapt(*b,depth-1,bound))
    if kind=='adaptive':
        ans=adapt(-width,width,3)
    elif mode_exact:
        ans=max(calc(q,q) for q in S['reachable'](width,mask))
    else:
        val=None
        for j in range(num):
            x=-width+j*(2*width+1)//num;y=-width+(j+1)*(2*width+1)//num-1
            iv=S['feasible'](width,mask,x,y)
            if iv is None:continue
            score=calc(*iv)
            val=score if val is None else max(val,score)
        ans=val
    if st['peak']>B:raise AssertionError(st)
    return F(ans,L*den),st
