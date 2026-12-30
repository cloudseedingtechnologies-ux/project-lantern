"""Independent arithmetic from raw BF16 rows. No proposal or state imports."""
from functools import lru_cache
from math import isqrt
from bisect import bisect_left
S=1<<1024
A=1<<149
def check(ok,reason):
    if not ok:raise ValueError(reason)
def val(w):
    e,m=divmod(w%32768,128)
    return (-1 if w>=32768 else 1)*((128+m)*2**(e-1) if e else m)

words=tuple(val(j) for j in range(0x3f81))
@lru_cache(None)
def expt(a):
    # scaled exp(a/2^149) for signed a with absolute value <= 6*2^149
    check(abs(a)<=6*A,'exp domain')
    if a<0:
        l,h=expt(-a)
        return S*S//h,-(-S*S//l)
    if a==0:return S,S
    low=high=t=u=S
    for k in range(1,261):
        t=t*a//(k*A);u=-((-u*a)//(k*A))
        low+=t;high+=u
    # first omitted term times 2 suffices
    high+=2*(-((-u*a)//(261*A)))
    check(high-low < (1<<20),'exp accuracy')
    return low,high

def absolute32(t):
    # Tight containment even at tiny residuals, giving the absolute baseline a good bracket
    l,h=expt(abs(t))
    lo=l>>992;hi=-((-h)>>992)
    mid=((l+h+(1<<992))>>993)
    return lo,mid,hi,1<<32

def truth(records,t):
    L=[0]*64;H=[0]*64;dl=dh=0
    for j,b,vec,count in records:
        a,c=expt(t*b)
        a*=count<<(144+j);c*=count<<(144+j)
        dl+=a;dh+=c
        for i,x in enumerate(map(val,vec)):
            L[i]+=min(a*x,c*x);H[i]+=max(a*x,c*x)
    check(dl>0,'denominator')
    if all(x<=0<=y for x,y in zip(L,H)):
        # Exact cancellation of every exponential's coefficient suffices for a true zero.
        if all(sum(val(v[i])*(n<<(j+144)) for j,b,v,n in records if b*t==s)==0
               for s in set(b*t for j,b,v,n in records) for i in range(64)):
            L=[0]*64;H=[0]*64
    return L,H,dl,dh

def absmin(l,h):
    return max(0,l,-h)

def reference(tar,w):
    l,h,dl,dh=tar
    nLo=sum(absmin(a,b)**2 for a,b in zip(l,h))
    nHi=sum(max(a*a,b*b) for a,b in zip(l,h))
    if nHi==0:return 0 if all(val(x)==0 for x in w) else -1
    check(nLo>0,'near-zero truth inconclusive')
    eLo=eHi=0
    for a,b,z in zip(l,h,map(val,w)):
        lo=a-max(dl*z,dh*z);hi=b-min(dl*z,dh*z)
        eLo+=absmin(lo,hi)**2;eHi+=max(lo*lo,hi*hi)
    if 100*eHi<=nLo:
        return isqrt((eHi*10**30+nLo-1)//nLo-1)+1 if eHi else 0
    if 100*eLo>nHi:return -1
    raise ValueError('inconclusive fraction test')

def nearest(tar):
    # A test-only oracle, returns a candidate and a lower bound on every BF16 error
    l,h,dl,dh=tar
    out=[];eLo=0
    for a,b in zip(l,h):
        x=abs(a+b);D=dl+dh
        i=bisect_left(words,(x+D-1)//D)
        ids=range(max(0,i-1),min(i+1,len(words)))
        z=min(ids,key=lambda k:(abs(x-words[k]*D),k%2))
        out.append(z+32768*(a+b<0 and z!=0))
        # x/D belongs to the target's absolute interval, and the closest
        # representable values bracketing x/D lower-bound every distance.
        mn=absmin(a,b);mx=max(abs(a),abs(b))
        eLo+=min(max(0,mn-words[k]*dh,words[k]*dl-mx) for k in ids)**2
    nHi=sum(max(a*a,b*b) for a,b in zip(l,h))
    return tuple(out),100*eLo>nHi
