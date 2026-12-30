"""Independent full-input reference. No imported code from the fast path."""
from decimal import Context, Decimal, ROUND_HALF_EVEN
from math import isqrt
from struct import pack,unpack

BITS=1200
A=1<<BITS


def exact_bf16(x):
    # Embed a BF16 datum in IEEE binary32, then convert to exact lattice units.
    f=unpack('>f',pack('>H',x)+b'\0\0')[0]
    n,d=f.as_integer_ratio()
    return (n<<133)//d


def scalar_table():
    return [exact_bf16(i) if i&0x7f80!=0x7f80 else None for i in range(65536)]


def bracket(gap,exact,real):
    if gap==0:return A,A
    if gap>=BITS<<266:return 0,1
    # The division is exact for all accepted dyadics. Exp is correctly rounded
    # to nearest. Its adjacent representable numbers are conservative endpoints.
    x=exact.divide(Decimal(-gap),Decimal(1<<266))
    w=real.exp(x)
    l,d=real.next_minus(w).as_integer_ratio()
    r,h=real.next_plus(w).as_integer_ratio()
    return (l<<BITS)//d,((r<<BITS)+h-1)//h


def reference(q,k,v,table):
    exact=Context(prec=512)
    real=Context(prec=126,rounding=ROUND_HALF_EVEN)
    qq=[table[t] for t in q.tolist()]
    combined={}
    scores=[]
    for key,val in zip(k,v,strict=True):
        s=sum(x*table[w] for x,w in zip(qq,key.tolist(),strict=True))
        scores.append(s)
        if s not in combined:combined[s]=[0,[0]*64]
        group=combined[s]
        group[0]+=1
        for j,w in enumerate(val.tolist()):group[1][j]+=table[w]
    top=max(scores)
    down=[0]*64
    up=[0]*64
    d0=d1=0
    weights={}
    for s,(count,row) in combined.items():
        lo,hi=bracket(top-s,exact,real)
        d0+=count*lo;d1+=count*hi
        weights[s]=(lo,hi)
        for j,x in enumerate(row):
            down[j]+=x*(lo if x>=0 else hi)
            up[j]+=x*(hi if x>=0 else lo)
    return dict(Nlo=down,Nhi=up,Dlo=d0,Dhi=d1,weights=weights,scores=scores)


def minabs(a,b):return 0 if a<=0<=b else min(abs(a),abs(b))


def verdict(ref,zhex):
    if len(zhex)!=256:raise ValueError('expected 64 BF16 words')
    z=[exact_bf16(int(zhex[k:k+4],16)) for k in range(0,256,4)]
    l=ref['Dlo'];h=ref['Dhi']
    e0=e1=y0=y1=0
    for w,a,b in zip(z,ref['Nlo'],ref['Nhi'],strict=True):
        x=a-max(l*w,h*w)
        y=b-min(l*w,h*w)
        e0+=minabs(x,y)**2
        e1+=max(x*x,y*y)
        y0+=minabs(a,b)**2
        y1+=max(a*a,b*b)
    status='PASS' if 100*e1<=y0 else 'MISS' if 100*e0>y1 else 'UNRESOLVED'
    hi=isqrt((10**30*e1)//y0) if y0 else None
    if y0 and hi*hi*y0<10**30*e1:hi+=1
    return dict(status=status,error_upper_ppq=hi,exact_zero=(y1==0),at_boundary=(100*e1==y0 and y0>0))


def contained(ref,proof):
    scale=1<<proof['denominator_bits']
    dl,du=proof['denom']
    return (0<dl<=du and dl*A<=ref['Dlo']*scale<=ref['Dhi']*scale<=du*A and
            all((n-r)*A<=a*scale<=b*scale<=(n+r)*A
                for n,r,a,b in zip(proof['N'],proof['R'],ref['Nlo'],ref['Nhi'],strict=True)))
