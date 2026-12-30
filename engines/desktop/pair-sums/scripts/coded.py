"""A separate residual table with a certified cost. All quantization errors are charged."""
from planes import *
from spectral import spectral_cap
def balanced(x,bits):
    # Codewords -16+h/2+jh. Resolve an interior midpoint toward an even j.
    h=32>>bits; q,t=divmod(x+16,h)
    return min(q-(not t and (q&1)),(1<<bits)-1)
def near_code(v,bits):
    return sum(balanced(x,bits)<<(bits*j) for j,x in enumerate(v)).to_bytes(8*bits,'little')
def delta_byte(a,b):
    z=[(i,x+y) for i,(x,y) in enumerate(zip(a,b)) if x+y]
    if not z:return 0
    if len(z)!=1 or abs(z[0][1])!=1:return None
    i,v=z[0]
    return 1+i+64*(v<0)
class Coded:
    """Each ordinary row or antipodal pair costs 8b bytes. Pair sums cost one byte."""
    def __init__(self,vs,st,bits):
        need(bits in (1,2,3,4),'precision')
        self.bits=bits
        ds=[delta_byte(vs[i],vs[j]) for i,j in st.pairs] if st.sw else []
        self.paired=bool(ds) and None not in ds
        self.deltas=bytes(ds) if self.paired else b''
        reps=st.pairs if self.paired else [(i,None) for i in range(len(vs))]
        errors=[];streams=[];groups={}
        for t,(i,j) in enumerate(reps):
            stream=near_code(vs[i],bits);streams.append(stream)
            h=decode(bits,stream);need(pack(h)==expand(bits,stream),'packing')
            errors.append([v-w for v,w in zip(vs[i],h)])
            if self.paired:groups.setdefault(st.m[i],[]).append(t)
        self.codes=tuple(streams)
        self.groups=[]
        if self.paired:
            for m,idx in sorted(groups.items()):
                G=gram([errors[t] for t in idx],[1]*len(idx))
                self.groups.append((m,tuple(idx),G,spectral_cap(G)))
            self.geo=None
        else:
            g=geometry(errors,st.m,[])
            self.geo=refine(g)
        self.bytecount=sum(map(len,self.codes))+len(self.deltas)
    def correction(self,st,r,a):
        if not self.paired:
            return Residual.correction(self,st,r,a)
        # If V_i+V_j=delta, H_i=h and H_j=delta-h, then the two
        # quantization errors are exactly opposite. Delta is handled exactly.
        x=[0]*64
        terms=[];magnitude=0
        for (i,j),d,stream in zip(st.pairs,self.deltas,self.codes,strict=True):
            need(st.m[i]==st.m[j] and d<=128,'pair map')
            coef=st.n*st.m[i]*(r[i]-r[j])
            terms.append(coef*expand(self.bits,stream));magnitude+=16*abs(coef)
            if d:
                x[(d-1)%64]+=st.m[j]*(st.n*r[j]-a)*(1 if d<=64 else -1)
        need(magnitude<1<<127,'side lanes')
        return [i+j for i,j in zip(x,unpack(sum(terms),64))]
    def stats(self,st,x):
        f=fit(st,x,x.R,x.Vq,self)
        if not self.paired:return f,[]
        data=[]
        for m,idx,G,L in self.groups:
            energy=sum((x.R[i]-x.R[j])**2 for i,j in (st.pairs[t] for t in idx))
            data.append((energy*(m*st.n)**2,G,L))
        return f,data
def coded_guard(st,x,stats,z,skip_negative=False):
    f,groups=stats
    if not groups:return sharpen(st,x,f,z,'resolvent',skip_negative)
    B,b,low,hi=ingredients(st,x,f,z)
    tail=K*ceilroot((st.n*E)**2*st.geo.L)
    low-=tail; hi+=tail
    ell=K*sum(ceilroot(r*L) for r,G,L in groups)
    if ceilroot(b)+ell<=low:return 'PASS'
    if not skip_negative and isqrt(b)>hi+ell:return 'MISS'
    h=K*sum(ceilroot(r*quad(B,G)) for r,G,L in groups)
    if low>=0 and b+2*h+ell**2<=low**2:return 'PASS'
    if not skip_negative and b-h>0 and (b-h)**2>b*hi*hi:return 'MISS'
    if len(groups)==1:
        r,G,L=groups[0];c=K*ceilroot(r)
        m1=quad(B,G);m2=sq([dot(row,B) for row in G])
        if low>=0 and upper_sq(b,c,L,m1,m2)<=low**2:return 'PASS'
        if not skip_negative and strict_miss(b,c,L,m1,m2,hi):return 'MISS'
    return 'HOLD'
def pick(st,x,side):
    stats=side.stats(st,x)
    orig=coded_guard(st,x,stats,x.Z)
    if orig=='PASS':return orig,'old',x.Z
    for slope in [100,99]:
        z=replace(st,x,stats[0],slope)
        if coded_guard(st,x,stats,z,True)=='PASS':return orig,'mean' if slope==100 else 'tilted',z
    return orig,'HOLD',None
