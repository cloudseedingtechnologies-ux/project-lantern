"""Integer threshold proof on the signed quadratic. A positive upper is HOLD.
All decisions require the unsquared credit guard. No labels or oracle inputs."""
from math import comb

def dot(a,b):return sum(x*y for x,y in zip(a,b,strict=True))
def bits(mask):
    while mask:
        b=mask&-mask
        yield b.bit_length()-1
        mask-=b
def data(p):
    v=p['v'];U=p['U'];c=p['c'];n=len(c);d=len(v)
    if n==0 or n!=len(U) or not d or any(len(u)!=d for u in U):raise ValueError('shape')
    if any(type(x)!=int for x in v+c) or any(type(x)!=int for u in U for x in u):raise ValueError('integer contract')
    # Input-independent of D. One packed triangular Gram product per pair.
    diag=dot(v,v)+sum(dot(u,u) for u in U)
    a=[dot(v,u) for u in U]
    m=[dot(U[i],U[j]) for i in range(n) for j in range(i)]
    return diag,a,m
def edge(i,j):
    if i<j:i,j=j,i
    return i*(i-1)//2+j

def search(p,D,B=256,*,packing=True,force=True,branch=True,cache=None,trace=None,max_visits=None):
    # Coefficients can be built in place, overwriting raw products when uncached.
    n=len(p['c']);c=p['c']
    if type(D)!=int or type(B)!=int or B<4:raise ValueError('guard')
    stats=dict(peak=0,generated=0,steps=0,forced=0,charges=0,edge_visits=0,pruned=0,splits=0,
               exhaustive=0,cutoff=0,bands=0,gram=0 if cache else (n+1)*(n+2)//2)
    if D<sum(map(abs,c)):return None,stats
    if cache is None:diag,f,g=data(p)
    else:diag,f,g=cache[0],list(cache[1]),list(cache[2])
    C=diag-D*D-sum(x*x for x in c)
    for i in range(n):
        f[i]-=D*c[i]
        for j in range(i):g[edge(i,j)]-=c[i]*c[j]
    # Shared scratch. DFS frames store masks/scalars only. Reserve two scratch records.
    h=[0]*n;radius=[0]*n
    visits=B if max_visits is None else max_visits
    def visit(live,plus,base,depth):
        stats['generated']+=1
        stats['peak']=max(stats['peak'],depth+2)
        initial=(live,plus,base) if trace is not None else None
        fixed=((1<<n)-1)^live
        for i in bits(live):
            h[i]=f[i];radius[i]=0
            for j in bits(fixed):
                a=g[edge(i,j)];h[i]+=a if plus>>j&1 else -a
            for j in bits(live):
                if j<i:
                    a=abs(g[edge(i,j)]);radius[i]+=a;radius[j]+=a
        stats['edge_visits']+=live.bit_count()*fixed.bit_count()+comb(live.bit_count(),2)
        forced=[] if trace is not None else None
        while force and live:
            for i in bits(live):
                if abs(h[i])>=radius[i]:break
            else:break
            sign=1 if h[i]>=0 else -1
            if forced is not None:forced.append([i,sign])
            base+=2*sign*h[i]
            live^=1<<i
            if sign>0:plus|=1<<i
            stats['forced']+=1
            stats['edge_visits']+=live.bit_count()
            for j in bits(live):
                a=g[edge(i,j)];h[j]+=sign*a;radius[j]-=abs(a)
        # Absolute upper bound. A violated preferred-edge cycle loses 4 times
        # its allocated magnitude. Greedy fractional packing uses each capacity once.
        H=base;witness=base
        choice=-1;priority=-1
        for i in bits(live):
            H+=2*abs(h[i])+radius[i];witness+=2*abs(h[i])
            if radius[i]>priority:choice=i;priority=radius[i]
            radius[i]=abs(h[i])
        for i in bits(live):
            for j in bits(live&((1<<i)-1)):
                a=g[edge(i,j)]
                pref=a if (h[i]>=0)==(h[j]>=0) else -a
                witness+=2*pref
                if packing and pref<0:
                    t=min(radius[i],radius[j],-pref)
                    radius[i]-=t;radius[j]-=t;H-=4*t
                    stats['charges']+=1
        stats['edge_visits']+=comb(live.bit_count(),2)
        leaf=H<=0 or witness>0 or not live
        explore=(not leaf and branch and depth+3<=B and stats['generated']+2<=visits)
        if trace is not None:
            trace(dict(start=initial,forced=forced,H=H,witness=witness,branch=choice if explore else -1))
        if not explore:
            stats['pruned']+=int(leaf);stats['cutoff']+=int(not leaf)
            return H
        stats['splits']+=1
        k=choice;Hk=h[k];pref=1 if Hk>=0 else -1
        nxt=live^(1<<k)
        bounds=None
        for z in (pref,-pref):
            if stats['generated']>=visits:
                stats['cutoff']+=1
                return H
            stats['steps']+=1
            b=visit(nxt,plus|((1<<k) if z>0 else 0),base+2*z*Hk,depth+1)
            bounds=b if bounds is None else max(bounds,b)
            if z==pref and b>0:return H
        return min(H,bounds)
    result=visit((1<<n)-1,0,C,1)
    if stats['peak']>B or stats['generated']>visits:raise AssertionError(stats)
    return result,stats
