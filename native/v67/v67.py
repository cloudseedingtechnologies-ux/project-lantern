"""Lantern V67, integer cross-page bounds. Offline CPU research implementation."""
from gate import (Store, seal, check, scaled, val, weights, S, PAGE, states, root,
                  n2, ceildiv, dot, charge)
from itertools import combinations, product
from fractions import Fraction
from math import isqrt
import numpy as np
import struct, zlib

PAIRS=list(combinations(range(4),2))
MASK=255
def maxabs(a): return int(np.max(np.abs(a)))
def down(a):
    # Inputs within +/-2^53. Shift right toward -infinity. Roundoff < one step.
    check(a.dtype==np.int64 and int(a.min())>=-(1<<53) and int(a.max())<=1<<53)
    s=max(0,maxabs(a).bit_length()-22)
    b=a>>s
    check(maxabs(b)<=1<<22)
    return b,1<<s,((1<<s)-1)

def spec(A):
    """Upper bound ||A||_2. Float proposes a factor. Integers prove the bound."""
    B,h,e=down(A);n,m=B.shape
    check(0<n<=128 and 0<m<=128)
    G=B.T@B  # 128*2^44 <=2^51
    fallback=max(sum(abs(int(x)) for x in row) for row in G)
    if not fallback:return 0
    ub=fallback
    try:
        d=int(np.linalg.eigvalsh(G)[-1]*(1+2.0**-32))+2
        if 0<d<=1<<58:
            H=np.eye(m,dtype=np.int64)*d-G
            prop=np.rint(np.linalg.cholesky(H))
            if np.isfinite(prop).all() and np.max(np.abs(prop)) < 1<<29:
                L=prop.astype('i8')
                # Limit product accumulation to 2^60 even for a bad proposal.
                if int(np.max((L*L).sum(axis=1,dtype=object))) <= (1<<60):
                    R=H-L@L.T
                    # Absolute row sums are taken as Python integers.
                    rho=max(sum(abs(int(x)) for x in row) for row in R)
                    ub=min(ub,d+rho)
    except (ArithmeticError,ValueError,np.linalg.LinAlgError):
        pass
    return h*root(ub)+root(n*m*e*e)

def summary(err):
    # Exact zero-sum projection. V66's Q45 mean is divisible on this grid.
    check(err.shape==(128,64) and maxabs(err)<=1<<52)
    leak=err.sum(0)
    check(not np.any(leak%128))
    F=err-leak//128
    B,h,e=down(F)
    row=max(root(n2(v)) for v in F.tolist())
    sp=spec(F)
    return (sp,row,root(n2(leak.tolist()))),(B,h,e)

def coeff(f,g,old,new):
    """[2-2, 2-1, 1-2, 1-1], row first. Each ratio rounded toward +infinity."""
    B,b,eps=f; C,c,eta=g
    A=B@C.T                 # <= 64 * 2^44
    U,h,e=down(A)
    est=[spec(A), h*root(int(np.max((U*U).sum(axis=0))))+root(128*e*e),
          h*root(int(np.max((U*U).sum(axis=1))))+root(128*e*e), maxabs(A)]
    out=[]
    for v,(i,j) in zip(est,product(range(2),repeat=2)):
        s,r=int(old[i]),int(new[j])
        # Errors for quantized rows, or all rows in the spectral case.
        ds=root(64*(1 if i else 128)*eps*eps)
        dr=root(64*(1 if j else 128)*eta*eta)
        cap=b*c*v + ds*r + s*dr + ds*dr
        out.append(min(MASK,ceildiv(MASK*cap,s*r)) if s*r else 0)
    return out

def build(k,v,method):
    """0 V66, 1 centered cap, 2 scalar pair code, 3 full where possible, 4/5 only the six (1,1) pairs."""
    blob=seal(k,v)
    if not method:return blob
    st=Store(lambda i,n:blob[i*PAGE:(i+n)*PAGE])
    head=bytearray(blob[:11*PAGE-4])
    end=1752+struct.unpack_from('<I',head,4)[0]
    free=len(head)-end
    width=4 if method>=3 and free>=216 else int(method>=2 and free>=54)
    if method in (4,5):
        width=3 if method==5 and free>=24 else (2 if free>=6 else 0)
    head[:4]=b'V67'+bytes([width])
    approx={}; caps={}
    for j in range(4):
        vals=scaled(v[j*128:(j+1)*128])<<15
        for d in range(3):
            caps[j,d],approx[j,d]=summary(vals-st.get(j,d))
        A=np.array([caps[j,d] for d in range(3)],dtype='i8')
        check(int(np.min(A))>=0)
        shift=max(0,int(A.max()).bit_length()-32)
        if int(A.max())>((1<<32)-1)<<shift:shift+=1
        check(shift<=30)
        T=(A+(1<<shift)-1)>>shift
        check(int(T.max())<1<<32)
        off=8+436*j
        head[off+385]=shift
        head[off+400:off+436]=T.astype('<u4').tobytes()
        for d in range(3):caps[j,d]=(T[d]<<shift).tolist()
    stream=[]
    if width:
        for j,k in PAIRS:
            for l,r in ([(1,1)] if width in (2,3) else product(range(3),repeat=2)):
                x,y=(j,l),(k,r)
                p=coeff(approx[x],approx[y],caps[x],caps[y])
                stream.extend(p if width in (3,4) else [max(p)])
    check(len(stream)==(0,54,6,24,216)[width] and len(stream)<=free)
    head[end:end+len(stream)]=bytes(stream)
    check(len(head)==11*PAGE-4)
    return bytes(head)+struct.pack('<I',zlib.crc32(head))+blob[11*PAGE:]

class CrossStore(Store):
    def __init__(self,reader):
        self.links=None
        def get(i,n):
            data=reader(i,n)
            if i:return data
            check(n==11 and len(data)==11*PAGE and data[:3]==b'V67')
            check(struct.unpack_from('<I',data,len(data)-4)[0]==zlib.crc32(data[:-4]))
            f=self.width=data[3];check(f in (0,1,2,3,4))
            off=1752+struct.unpack_from('<I',data,4)[0]
            length=(0,54,6,24,216)[f]
            check(off+length<=len(data)-4)
            self.links=np.full((6,4,4,2,2),255,dtype='i8')
            view=bytearray(data[:-4]);view[:4]=b'L66\x01'
            if f in (2,3):
                small=np.frombuffer(data,'u1',length,off)
                self.links[:,1,1]=small.reshape(6,2,2) if f==3 else small.reshape(6,1,1)
                view[off:off+length]=bytes(length)
            elif f:
                raw=np.frombuffer(data,'u1',54*f,off).reshape(6,3,3,f)
                self.links[:,:3,:3]=raw.reshape(6,3,3,2,2) if f==4 else raw[...,None]
                view[off:off+54*f]=bytes(54*f)
            return bytes(view)+struct.pack('<I',zlib.crc32(view))
        super().__init__(get)

def split(p,c):
    """KKT proposes an integer split. The primal cost is always re-evaluated."""
    sp,R,leak=map(int,c)
    n=len(p);w=sum(p)
    rem=ceildiv(w*leak,n)
    if not sp or not R:return (0,0,rem)
    best=None
    for offset in (w,n*sorted(p)[n//2]):
        d=sorted((abs(n*v-offset) for v in p),reverse=True)
        tail=n2(d);tot=sum(d);prefix=0
        def tryit(x,y):
            nonlocal best
            if best is None or sum(best)>x+y:best=(x,y)
        tryit(ceildiv(root(tail*sp*sp),n),0)
        tryit(0,ceildiv(tot*R,n))
        for k,u in enumerate(d,1):
            tail-=u*u;prefix+=u
            gap=sp*sp-k*R*R
            if gap<=0:break
            v=d[k] if k<n else 0
            if gap*v*v<=R*R*tail<=gap*u*u:
                cut=isqrt((R*R*tail)//gap)
                check(v<=cut<=u)
                tryit(ceildiv(root((tail+k*cut*cut)*sp*sp),n),
                      ceildiv((prefix-k*cut)*R,n))
                break
    return (*best,rem)

def bounds(store,wt,h,mode):
    # Every term has the numerator scale mass_integer * Q45.
    W=np.array([w[h:] for w,_,_ in wt],object).reshape(len(wt),4,128)
    costs=np.zeros((4,4,len(wt),3),dtype=object)
    for j,p in enumerate(store.meta):
        for i in range(len(wt)):
            for l,c in enumerate(p[-1]):
                v=W[i,j].tolist()
                if mode=='v66':costs[j,l,i,0]=charge(v,c)
                elif mode=='clip':
                    # V66 has a row bound before projection. The mean can add leak/n.
                    sp,r,leak=map(int,c)
                    costs[j,l,i]=split(v,(sp,r+ceildiv(leak,128),leak))
                else:costs[j,l,i]=split(v,c)
    picked=costs[np.arange(4),states]
    gap=np.array([(hi-lo)*256*S for _,lo,hi in wt],object)
    tri=picked.sum((1,3))+gap
    if mode in ('v66','clip','spectral'):return tri
    main=picked[...,:2]; sq=(main.sum(3)**2).sum(1)*255
    for a,(j,k) in enumerate(PAIRS):
        B=store.links[a,states[:,j],states[:,k]].astype(object)
        for b,c in product(range(2),repeat=2):
            sq+=2*B[:,None,b,c]*main[:,j,:,b]*main[:,k,:,c]
    cap=np.array([[root(ceildiv(i,255)) for i in row] for row in sq],object)
    cap+=picked[...,2].sum(1)+gap
    check(np.all(cap<=tri))
    return cap

def q45(M,E,L,U,t):
    # Both proposals Q45. All acceptance math is integer.
    n,d=t.numerator,t.denominator
    a=d*d-n*n; b=d*d
    for adj,(mul,den) in enumerate(((2,L+U),(2*a,d*((d+n)*L+(d-n)*U)))):
        Z=[(x*mul+den//2)//den for x in M]
        z2=n2(Z)
        if not z2:continue
        for D in (L,U):
            X=n2([a*x-b*D*z for x,z in zip(M,Z)])
            Y=(a*E)**2
            H=n*n*b*D*D*z2-X-Y
            if H<0 or H*H<4*X*Y:break
        else:
            check(max(map(abs,Z))<1<<53)
            return np.array(Z,float)/S,adj
    return None

def route67(st,hot,wt,table,t,margin=.96,history=None):
    q=len(wt);h=len(hot)
    W=np.array([x[0] for x in wt],object)
    H=dot(W[:,:h],scaled(hot)<<15)
    W=W[:,h:].reshape(q,4,128)
    Y=H+W.sum(2)@np.array([p[0] for p in st.meta],object)
    current=np.zeros(4,int)
    for step in range(3):
        # Frozen V66 planning margins. All four levels shared by all heads.
        budget=float(t)*(margin if step==0 else .95)*np.linalg.norm(Y.astype(float),axis=1)
        valid=(states>=current).all(1)&(table.astype(float)<=budget).all(1)
        idx=int(valid.argmax()) if step<2 and valid.any() else len(states)-1
        if step and np.array_equal(states[idx],current):idx=len(states)-1
        current=states[idx];Y=H.copy()
        if history is not None:history.append(tuple(map(int,current)))
        for j,l in enumerate(current):
            A=st.get(j,int(l))
            if l==3:A=scaled(val(A))<<15
            Y+=dot(W[:,j],A)
        out=[]
        for i,(_,L,U) in enumerate(wt):
            opt=q45(Y[i].tolist(),table[idx,i],L,U,t)
            if opt is None:break
            out.append(opt)
        if len(out)==q:return np.stack([o[0] for o in out]),current,step,sum(o[1] for o in out)
    raise ValueError('No relative certificate. Fall back.')
