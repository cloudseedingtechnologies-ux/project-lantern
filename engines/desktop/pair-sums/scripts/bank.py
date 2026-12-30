"""Key histogram and fixed joint moment bank. No dense reference is used here."""
from intake import need
from latent import *
from dataclasses import dataclass

def pack(v,w=128):
    x=0
    for a in reversed(v):x=(x<<w)+a
    return x
def unpack(x,k,w=128):
    half=1<<(w-1);mask=2*half-1
    out=[]
    for _ in range(k):
        t=((x+half)&mask)-half
        out.append(t);x=(x-t)>>w
    need(x==0,'packed overflow')
    return out
def gram(vs,weights):
    # Signed lanes with a precomputed magnitude bound for every inner product.
    bound=max(map(abs,itertools.chain.from_iterable(vs)))**2*sum(weights)
    w=bound.bit_length()+2
    parts=[pack(v,w)*m for v,m in zip(vs,weights,strict=True)]
    return [unpack(sum(x*t for x,t in zip(co,parts)),64,w) for co in zip(*vs)]
def square(G):
    bound=max(map(abs,itertools.chain.from_iterable(G)))**2*len(G)
    w=bound.bit_length()+2
    table=[pack(row,w) for row in G]
    return [unpack(sum(x*t for x,t in zip(row,table)),len(G),w) for row in G]
def cap(G):
    tr=sum(row[i] for i,row in enumerate(G))
    for _ in range(3):G=square(G)
    q=max(sum(map(abs,row)) for row in G)
    return min(tr,ceilroot(ceilroot(ceilroot(q))))
def quad(x,G):
    return sum(t*(t*G[i][i]+2*sum(a*b for a,b in zip(x[:i],G[i]))) for i,t in enumerate(x))
def canonical_pairs(rs):
    """Stable global matching. Only equal input masses may share a pair."""
    vs=[r[2] for r in rs]; ms=[r[3] for r in rs]
    # Use canonical value, key, mass order supplied by caller.
    groups={}
    for i,m in enumerate(ms):groups.setdefault(m,[]).append(i)
    if any(len(v)%2 for v in groups.values()):return []
    out=[]
    for group in groups.values():
        # Exact early search for all antipodal edges of squared length 0 or 1.
        # Distinct vectors force every similarity edge to cost >=1.
        near=[]
        if len({vs[i] for i in group})==len(group):
            maps=[{},{}]
            for j in group:
                v=vs[j];neg=tuple(-x for x in v)
                choices=set()
                for t in range(2):
                    choices.update(maps[t].get(neg[t::2],[]))
                    maps[t].setdefault(v[t::2],[]).append(j)
                for i in choices:
                    d=sum((a+b)**2 for a,b in zip(v,vs[i]))
                    if d<2:near.append((d,i,j))
        used=set();local=[]
        for d,i,j in sorted(near):
            if i in used or j in used:continue
            used.update((i,j));local.append((i,j))
        if len(local)*2==len(group):out.extend(local);continue
        # Fall back to a deterministic pairing without search. Correctness
        # needs a partition, not an optimal pairing. Log the chosen partition.
        out.extend(zip(group[::2],group[1::2]))
    return out
def dualglobal(rs):
    """Exact egress for Cobalt's reference matching. Optional NumPy for proposal generation."""
    import numpy as np
    need(len(set(r[3] for r in rs))==1 and len(rs)%2==0,'global equal mass')
    v=np.asarray([r[2] for r in rs],dtype=np.int64)
    # |v| <= 16 and d=64, so int64 has ample room for distances.
    i,j=np.triu_indices(len(rs),1);G=v@v.T
    h=np.diag(G);d=h[i]+h[j];cross=2*G[i,j]
    def attempt(dist):
        pairs=[];used=set();cost=0
        for x in np.argsort(dist,kind='stable'):
            u,t=int(i[x]),int(j[x])
            if u in used or t in used:continue
            cost+=int(dist[x]);pairs.append((u,t));used.add(u);used.add(t)
            if len(used)==len(rs):break
        return cost,pairs
    a,b=attempt(d+cross),attempt(d-cross)
    return a[1] if a[0]<=b[0] else b[1]
@dataclass
class Geometry:
    G:list
    D:list
    T:list
    L:int
    LD:int
    LT:int
def geometry(vs,weights,pairs,upper=cap):
    n=sum(weights);U=[dot(list(x),weights) for x in zip(*vs)]
    G=[[n*a-U[i]*U[j] for j,a in enumerate(r)] for i,r in enumerate(gram(vs,weights))]
    if not pairs:return Geometry(G,[],[],upper(G),0,0)
    need(sorted(itertools.chain.from_iterable(pairs))==list(range(len(vs))) and
         all(weights[i]==weights[j] for i,j in pairs),'equal-mass partition')
    dif=[[x-y for x,y in zip(vs[i],vs[j])] for i,j in pairs]
    D=[[n*v for v in row] for row in gram(dif,[weights[i] for i,j in pairs])]
    T=[[2*x-y for x,y in zip(r,s)] for r,s in zip(G,D)]
    return Geometry(G,D,T,upper(G),upper(D),upper(T))
@dataclass
class Query:
    key:tuple
    qmass:int
    Vq:list
    Z:tuple
    D:int
    R:list
    P:list
class Bank:
    """No original V array or per-row packed V retained in the bank."""
    def __init__(self,rs,poly,rule='adjacent',dictionary='first',side=None,upper=cap):
        need(0<len(rs)<=512 and 0<sum(r[3] for r in rs)<=1024,'bounded input')
        for a,b,v,m in rs:
            need(type(m)==int and m>=1 and len(a)==3 and len(b)==61 and len(v)==64 and
                 all(type(x)==int for x in a+b+v) and max(map(abs,a))<=8 and sum(map(abs,b))<=4 and max(map(abs,v))<=16,'input')
        need(rule in ('adjacent','canonical','cobalt','none') and dictionary in ('first','top','base'),'configuration')
        rs=list(rs)
        if rule in ('canonical','cobalt'):rs.sort(key=lambda r:(r[2],r[0],r[1],r[3]))
        self.poly=poly
        self.keys=[key_el((a,b)) for a,b,_,_ in rs]  # one entry per row, never coalesce away a pair index
        self.m=[r[3] for r in rs];self.n=sum(self.m)
        self.pairs=(list(zip(range(0,len(rs),2),range(1,len(rs),2))) if rule=='adjacent' else
                    canonical_pairs(rs) if rule=='canonical' else dualglobal(rs) if rule=='cobalt' else [])
        vs=[r[2] for r in rs];self.U=[dot(list(x),self.m) for x in zip(*vs)]
        self.geo=geometry(vs,self.m,self.pairs,upper)
        self.sw=bool(self.pairs) and self.geo.LD>0 and 100*self.geo.LT<=self.geo.LD
        self.side=side(vs,self) if side else None
        self.slots={} if dictionary=='base' else pair_slots(self.keys,dictionary,self.m)
        # The first 84 + 35*183 slots form the mandatory D64 moment bank.
        self.blobs=[0]*(6489+len(self.slots));self.columns=[[] for _ in self.blobs] if dictionary!='base' else None
        def put(row,j,x,t):
            if x:
                self.blobs[j]+=t*x
                if self.columns is not None:self.columns[j].append((row,x))
        self.ax=[]
        for i,(a,sparse) in enumerate(self.keys):
            t=pack([1,*vs[i]])*self.m[i]
            for j,x in enumerate(mono(a,6)):put(i,j,x,t)
            axes=lift(sparse);self.ax.append(axes)
            for j,x in enumerate(mono(a,4)):
                if x:
                    for k,y in axes:put(i,84+183*j+k,x*y,t)
            if self.slots:
                for (j,x),(k,y) in itertools.combinations(sparse,2):
                    if (j,k) in self.slots:put(i,6489+self.slots[(j,k)],x*y,t)
    def project(self,t,u,d):
        need(type(t) is int and t in (1,2) and len(u)==3 and all(type(v) is int for v in (*u,*d)) and sum(map(abs,u))<=4*t and len(d)==61 and max(map(abs,d))<=4,'query domain')
        c6,c4=self.poly[t,6],self.poly[t,4]
        core=dot(kernel(c6,u),self.blobs[:84])
        co=kernel(c4,u)
        axes=[dot(co,self.blobs[84+k:6489:183])<<10 for k in range(183)]
        major=[dot(a,u) for a,s in self.keys]
        minor=[sum(d[j]*x for j,x in s) for a,s in self.keys]
        M=[scalar_poly(c6,x)<<23 for x in major]
        L=[scalar_poly(c4,x)<<10 for x in major]
        return core,axes,major,minor,M,L
    def query(self,key,d,projected):
        g=key[-1];need(type(g) is int and g in (0,1,2,4,8,16),'gain')
        core,axes,major,minor,M,L=projected
        beta=axis(g,d)
        q=[x+y*sum(beta[i]*t for i,t in lifted) for x,y,lifted in zip(M,L,self.ax)]
        bound=16*sum(abs(x)*m for x,m in zip(q,self.m))
        need(bound<1<<127,'base lanes')
        qm,*Vq=unpack((core<<23)+dot(axes,beta),65)
        need(qm==dot(q,self.m) and qm>0,'base mass')
        P=[expgrid(8*a+g*b) for a,b in zip(major,minor)]
        D=dot(self.m,P);need(D>self.n*E,'positivity')
        return Query(key,qm,Vq,tuple(cast(x,16*qm) for x in Vq),D,[x-y for x,y in zip(P,q)],P)
    def queries(self,asks):
        prev=None
        for key,u,d in asks:
            signature=(key[4],tuple(u),tuple(d))
            if signature!=prev:
                proj=self.project(key[4],u,d);prev=signature
            yield self.query(key,d,proj)
    def residual(self,query,ids,co):
        need(self.columns is not None and len(ids)==len(co)==len(set(ids)) and
             all(type(i)==int and 0<=i<len(self.blobs) for i in ids) and
             all(type(c)==int and abs(c)<1<<62 for c in co),'proposal')
        if not ids:return query.R,query.Vq
        pred=[0]*len(query.R);blob=0
        for j,v in zip(ids,co):
            blob+=v*self.blobs[j]
            for i,x in self.columns[j]:pred[i]+=x*v
        need(sum(m*abs(x) for m,x in zip(self.m,pred))*16<1<<127,'fit lanes')
        mass,*v=unpack(blob,65)
        need(mass==dot(self.m,pred),'residual fit mass')
        return [x-(y<<35) for x,y in zip(query.R,pred)],[x+(y<<35) for x,y in zip(query.Vq,v)]
