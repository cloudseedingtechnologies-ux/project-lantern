"""A conditional lossy residual contraction. Read every code on the triggered path.
Only geometry scalars remain for this guard. The large D64 moment bank is still charged.
"""
from coded import *
import struct
from types import SimpleNamespace

@functools.lru_cache(3)
def lut(b):
    """Generate lookup entries for packed groups of four signed digits."""
    need(1<=b<=3,'lookup width')
    step=32>>b
    return tuple(pack([((i>>(b*j))% (1<<b))*step+step//2-16 for j in range(4)])
                 for i in range(1<<(4*b)))

def unpack_code(blob,b,tab):
    # Consume sixteen groups of four quantized signed digits.
    x=int.from_bytes(blob,'little')
    sh=4*b;mask=(1<<sh)-1
    v=0
    for u in range(15,-1,-1):
        v=(v<<512)+tab[(x>>(sh*u))&mask]
    return v

def cross_cap(G,H,lg,lh):
    # For G=E' E and H=F' F, ||E F'||_2^2 <= trace(G H).
    v=sum(dot(g,h) for g,h in zip(G,H,strict=True))
    need(v>=0,'PSD product')
    return min(lg*lh,v)

def combo(energies,caps,cross):
    need(len(energies)==len(caps)>0,'groups')
    return ceilroot(dot(energies,caps)+2*sum(ceilroot(energies[i]*energies[j]*h)
                       for i,j,h in cross))

def size_bytes(xs):
    return sum(max(1,(v.bit_length()+7)//8) for v in xs)

class Small:
    """Store a scalar norm proof per mass group. No stored error-Gram matrix."""
    units=1
    widths=(1,2,3,4)
    @staticmethod
    def encode(v,b):
        data=near_code(v,b)
        return data,decode(b,data)
    def __init__(self,vs,st,ordinary=2,paired=3,hi=None,directional=False):
        ds=[delta_byte(vs[i],vs[j]) for i,j in st.pairs] if st.sw else []
        self.paired=bool(ds) and None not in ds
        self.deltas=bytes(ds) if self.paired else b''
        self.bits=paired if self.paired else ordinary
        self.hi=hi
        need(self.bits in self.widths and hi in (None,4),'precision')
        indices=[i for i,j in st.pairs] if self.paired else range(len(vs))
        codes=[];errors=[];gr={}
        for t,i in enumerate(indices):
            b=self.hi if self.hi and st.m[i]>1 else self.bits
            data,midpoint=self.encode(vs[i],b)
            need(len(data)==8*b and self.expand(data)==pack(midpoint),'packed code')
            errors.append(tuple(self.units*x-y for x,y in zip(vs[i],midpoint)))
            codes.append(data)
            if self.paired:gr.setdefault(st.m[i],[]).append(t)
        self.codes=tuple(codes)
        self.groups=[(m,tuple(idx)) for m,idx in sorted(gr.items())]
        if self.paired:
            cov=[gram([errors[t] for t in idx],[1]*len(idx)) for m,idx in self.groups]
        else:
            means=[dot(list(x),st.m) for x in zip(*errors)]
            cov=[[[st.n*x-a*b for b,x in zip(means,R)] for a,R in zip(means,gram(errors,st.m))]]
        self.L=[spectral_cap(g) for g in cov]
        self.cov=cov if directional else None
        self.cross=[(i,j,cross_cap(cov[i],cov[j],self.L[i],self.L[j])) for i,j in itertools.combinations(range(len(cov)),2)]
        self.nbytes=sum(map(len,self.codes))+len(self.deltas)
    @staticmethod
    def expand(code):
        b=len(code)//8
        if b==4:return expand(4,code)
        return unpack_code(code,b,lut(b))
    def adjust(self,st,r,a,a2,hat,tight=True,expanded=None,record=None):
        n=st.n
        hat=[v*self.units for v in hat]
        if not self.paired:
            co=[m*(n*s-a) for m,s in zip(st.m,r,strict=True)]
            rem=ceilroot(a2*self.L[0])
            energy=[a2]
        else:
            co=[n*st.m[i]*(r[i]-r[j]) for i,j in st.pairs]
            for (i,j),d in zip(st.pairs,self.deltas,strict=True):
                if d:
                    hat[(d-1)%64]+=self.units*st.m[j]*(n*r[j]-a)*(1 if d<=64 else -1)
            energy=[sum(co[t]**2 for t in idx) for _,idx in self.groups]
            rem=(combo(energy,self.L,self.cross) if tight else sum(ceilroot(q*l) for q,l in zip(energy,self.L)))
        need(16*self.units*sum(map(abs,co))<1<<127,'centered lanes')
        if record is not None:record.extend(energy)
        if expanded is None:expanded=map(self.expand,self.codes)
        val=sum(x*v for x,v in zip(co,expanded,strict=True))
        return [x+y for x,y in zip(hat,unpack(val,64),strict=True)],rem

@dataclass
class Bundle:
    hat:list
    rem:int
    units:int=1

def base_stats(st,x):
    a=dot(x.R,st.m); a2=st.n*sum(m*r*r for m,r in zip(st.m,x.R))-a*a
    need(a2>=0,'negative energy')
    hat=[st.n*v+a*u for v,u in zip(x.Vq,st.U)]
    ell=ceilroot(a2*st.geo.L)
    if st.pairs:
        d=st.n*sum(st.m[i]*(x.R[i]-x.R[j])**2 for i,j in st.pairs)
        p=2*a2-d
        ell2=split_twice(p,d,st.geo.LT,st.geo.LD,st.geo.L,0,0,0)[1]
        ell=min(ell,(ell2+1)//2)
    return a,a2,Bundle(hat,ell)

def ball(st,x,f,z):
    _,norm2,lo,hi=ingredients(st,x,f,z)
    rad=K*(f.rem+f.units*ceilroot((st.n*E)**2*st.geo.L))
    return ('PASS' if lo>=rad and norm2<=(lo-rad)**2 else
            'MISS' if norm2>(hi+rad)**2 else 'HOLD')

def assess(st,x,f,slopes=(100,99)):
    old=ball(st,x,f,x.Z)
    if old=='PASS':return old,'old',x.Z
    for t in slopes:
        z=replace(st,x,f,t)
        if ball(st,x,f,z)=='PASS':return old,'mean' if t==100 else 'tilted',z
    return old,'HOLD',None

def reduce_geo(st):
    g=st.geo
    st.geo=Geometry([],[],[],g.L,g.LD,g.LT)

def route(st,x,force=False,tight=True):
    a,a2,f=base_stats(st,x)
    old0=ball(st,x,f,x.Z)
    if old0=='PASS' and not force:return dict(base=old0,old=old0,method='old',charge=0,hex=payload(x.Z))
    g=Bundle(*st.side.adjust(st,x.R,a,a2,f.hat[:],tight),st.side.units)
    old,t,z=assess(st,x,g)
    need({old0,old}!={'MISS','PASS'},'disjoint decisions')
    if old=='HOLD':old=old0
    if old=='PASS':t='old';z=x.Z
    if z is None and old!='PASS':
        _,mode,z=assess(st,x,f)
        if z is not None:t='base_'+mode
    return dict(base=old0,old=old,method=t,charge=st.side.nbytes,hex=payload(z) if z else None)
