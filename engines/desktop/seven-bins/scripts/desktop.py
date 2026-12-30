"""Desktop seven-bin study. Fixed resources per build, a single output proposal.
Input bank is validated once upstream. Provision and verify the image offline.
No oracle, challenge, file I/O or producer implementation in this module.
"""
P, S, A = 2254, 1<<2254, 1<<149
# (Taylor degree, range-reduction squares, log2 of exponential error in ticks)
DIRECT = (325,0,10)
COMPACT = (65,30,39)

def check(g):
    if not g:
        raise ArithmeticError("fixed arithmetic contract")

def lane(v):
    check(v.bit_length()<=2559)
    return v

def header(spec):
    m,r,e=spec
    check(spec in (DIRECT,COMPACT))
    return b"LD01"+P.to_bytes(2,"little")+m.to_bytes(2,"little")+bytes([r,e,187,6,12,149,64,7])

def provision(spec=DIRECT):
    # Offline-only ROM generation by individual factorials and Euclidean residues.
    from math import factorial
    m,r,e=spec
    payload=bytearray(header(spec))
    check((factorial(m+1)<<((m+1)*r))>2*S)
    check((2*m+1 if not r else (3*(2*m+2))<<r)<(1<<e))
    last=0
    for i in range(m,0,-1):
        target=S//(factorial(i)<<(i*r))
        q,rem=divmod(target,(i+1)<<r)
        check(q==last)
        last=target
        payload+=rem.to_bytes((i.bit_length()+r+7)>>3,"little")
    check(len(payload)==(411 if spec==DIRECT else 338))
    return bytes(payload)

def down(a,b,k):
    """Signed floor(a*b/2^(2k)). Avoid forming the full-width product."""
    mask=(1<<k)-1
    x,y=a>>k,a&mask
    z,w=b>>k,b&mask
    c=lane(lane(x*w)+lane(y*z))
    c=lane(c+(lane(y*w)>>k))
    return lane(lane(x*z)+(c>>k))

def powers(T,image,spec=DIRECT):
    check(type(T) is int and abs(T)<=A)
    m,r,e=spec
    check(image[:16]==header(spec))
    pos=16
    for i in range(m,0,-1):
        nxt=pos+((i.bit_length()+r+7)>>3)
        rem=int.from_bytes(image[pos:nxt],"little")
        pos=nxt
        if i==m:
            h=c=rem
        else:
            c=lane((lane(c*(i+1))<<r)+rem)
            h=lane(c+(lane(h*abs(T))>>149))
    check(pos==len(image))
    x=lane(S+(lane(h*abs(T))>>149))
    for _ in range(r):
        x=down(x,x,P>>1)
    L=[S,x]
    for _ in range(5):
        L.append(down(x,L[-1],P>>1))
    check(S<=x<=L[6]<433*S)
    return tuple(L)

def encode(a,d):
    """Signed nearest index. The precondition is d>0 and |a|<=d*2^133."""
    u=abs(a)
    sh=max(0,u.bit_length()-d.bit_length()-7)
    if sh and u<d<<(sh+7):
        sh-=1
    v=d<<sh
    w,z=divmod(u,v)
    w+=int(((z<<1)|(w&1))>v)
    i=(sh<<7)+w
    check(i<=0x3f80)
    return -i if a<0 else i

def units(i):
    h=abs(i)
    a=h>>7
    y=h if not a else (128|(h&127))<<(a-1)
    return -y if i<0 else y

def dot(row,L):
    s=lane(row[0]*L[0])
    for k in range(1,7):
        s=lane(s+lane(row[k]*L[k]))
    return s

def contract(bank,T,L,e):
    b=bank if T>=0 else bank[::-1]
    d=[a[0] for a in b]
    m=sum(d)
    r=(m-1).bit_length()
    den=dot(d,L)
    check(1<=m<=1<<160 and den>=S)
    z2=0
    nz=[0]*7
    gram=[[0]*(j+1) for j in range(7)]
    raw=[]
    nearest=True
    nonzero=0
    for col in range(1,65):
        v=[a[col] for a in b]
        n=dot(v,L)
        nonzero|=abs(n)
        i=encode(n,den)
        z=units(i)
        raw.append(i if i>=0 else 32768-i)
        low=z+units(i-1)
        high=z+units(i+1)
        left=lane((n<<1)-lane(low*den))
        right=lane(lane(high*den)-(n<<1))
        check(min(left,right)>=0 and max(left,right)>=den)
        jmid=low if left<=right else high
        diff=0
        for j in range(7):
            # The zeroth weight is exact. Include it only for the identity test.
            q=(v[j]<<1)-jmid*d[j]
            if j==0:
                constant=q
            else:
                diff|=abs(q)
            if T:
                nonzero|=abs(v[j])
            nz[j]+=v[j]*z
            for k in range(j+1):
                gram[j][k]+=v[j]*v[k]
        # 6 varying terms, or bound by total mass. Identity includes j=0.
        guard=min(diff<<3,1<<(136+r))<<(e+11)
        nearest &= (T==0 or min(left,right)>guard or (not diff and not constant))
        z2+=z*z
    aux=[100*y-50*x*z2 for x,y in zip(d,nz)]
    bands=[0]*13
    for j in range(7):
        for k in range(j+1):
            c=aux[k]*d[j]+aux[j]*d[k]-99*gram[j][k]
            bands[k+j]+=c<<(k!=j)
    check(sum(map(abs,bands))<(1<<(281+2*r)))
    return tuple(raw),tuple(bands),nearest,z2,not nonzero,r,den

def translate(bands,x,T,b,e):
    # Coefficients of 2^(12b) P((a+u)/2^b) by in-place Taylor translation.
    a=x>>(P-b)
    g=[z<<(b*(12-i)) for i,z in enumerate(bands)]
    for i in range(11,-1,-1):
        for j in range(i,12):
            g[j]=lane(g[j]+lane(g[j+1]*a))
    l=x&((1<<(P-b))-1)
    h=l+(1<<e if T else 0)
    extra=(P-b)&1
    l<<=extra
    h<<=extra
    k=(P-b+extra)>>1
    lo=hi=g[12]
    for j in range(11,-1,-1):
        lo=lane(g[j]+down(lo,l if lo>=0 else h,k))
        hi=lane(g[j]-down(-hi,h if hi>=0 else l,k))
    check(lo<=hi)
    return lo,hi

def test(bank,T,image,spec=DIRECT,fixed=False):
    # fixed=True is a separate comparison arm using a 160-bit shift.
    _,_,e=spec
    L=powers(T,image,spec)
    words,f,near,zz,zero,r,den=contract(bank,T,L,e)
    b=160 if fixed else 187-(((r+5)*171)>>10)
    check(160<=b<=187 and 2*r+12*b<=2244)
    lo,hi=translate(f,L[1],T,b,e)
    sign=("ZERO" if lo==hi==0 else "POS" if lo>0 else "NEG" if hi<0 else "OPEN")
    penalty=0
    if zz:
        zlog=((zz-1).bit_length()+1)>>1
        dlog=(den-1).bit_length()-P
        penalty=1<<max(0,12*b+146+zlog+2*dlog+e-P)
    if lo>=0:
        verdict,rule="YES","margin"
    elif not zz:
        verdict,rule=("YES","target-zero") if zero else ("NO","tiny")
    elif hi<0 and near:
        verdict,rule="NO","nearest"
    elif hi< -penalty:
        verdict,rule="NO","distance"
    else:
        verdict,rule="HOLD","open"
    return words,verdict,sign,near,lo,hi,f,b,rule,penalty
