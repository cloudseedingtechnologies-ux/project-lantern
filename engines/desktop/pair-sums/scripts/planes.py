"""Quantize only a residual contraction. Retain a certified Gram of the omitted part."""
from guards import *
from spectral import spectral_cap

@functools.lru_cache(None)
def expand_lookup(bits):
    step=32>>bits
    return tuple(pack([(-16+step//2+step*((b>>j)&((1<<bits)-1))) for j in range(0,8,bits)])
                 for b in range(256))
def encode(doubled,bits):
    # doubled contains 2*V for ordinary rows or V_i - V_j for opposite pairs
    step=32>>bits; k=1<<bits
    code=[min(k-1,(x+32)//(2*step)) for x in doubled]
    return sum(t<<(bits*i) for i,t in enumerate(code)).to_bytes(bits*8,'little')
def decode(bits,stream):
    code=int.from_bytes(stream,'little')
    step=32>>bits;mask=(1<<bits)-1
    return [((code>>(bits*i))&mask)*step-16+step//2 for i in range(64)]
def expand(bits,stream):
    if bits not in (1,2,4):return pack(decode(bits,stream))
    w=expand_lookup(bits);b=0;shift=128*(8//bits)
    for x in reversed(stream):b=(b<<shift)+w[x]
    return b
def refine(g):
    def r(m):return spectral_cap(m) if m else 0
    return Geometry(g.G,g.D,g.T,r(g.G),r(g.D),r(g.T))

class Residual:
    """Exactly 8*b bytes per value row or opposite pair, and residual covariance."""
    def __init__(self,vs,st,bits,refined=True):
        need(bits in (1,2,3,4),'quantizer')
        self.bits=bits;self.paired=st.sw
        reps=st.pairs if self.paired else [(i,None) for i in range(len(vs))]
        error=[None]*len(vs);codes=[]
        for i,j in reps:
            x=[u-t for u,t in zip(vs[i],vs[j])] if j is not None else [u*2 for u in vs[i]]
            stream=encode(x,bits)
            codes.append(stream)
            h=decode(bits,stream)
            need(expand(bits,stream)==pack(h),'code packing')
            error[i]=tuple(x-y for x,y in zip(vs[i],h))
            if j is not None:error[j]=tuple(x+y for x,y in zip(vs[j],h))
        self.codes=tuple(codes)
        self.geo=geometry(error,st.m,st.pairs if self.paired else [])
        if refined:self.geo=refine(self.geo)
    def correction(self,st,res,a):
        # Decoder only sees packed bits and scalar residuals. Constant shifts
        # cancel after centering. Repeated keys still have physical indices.
        if self.paired:coeff=[st.n*st.m[i]*(res[i]-res[j]) for i,j in st.pairs]
        else:coeff=[m*(st.n*x-a) for m,x in zip(st.m,res)]
        need(16*sum(map(abs,coeff))<1<<127,'residual lanes')
        return unpack(sum(t*expand(self.bits,b) for t,b in zip(coeff,self.codes,strict=True)),64)
def choose(st,x,f,method='resolvent'):
    old=sharpen(st,x,f,x.Z,method)
    if old=='PASS':return old,'old',x.Z
    at,z=try_replacement(st,x,f,method)
    return old,('mean' if at==100 else 'tilted' if at else 'HOLD'),z
