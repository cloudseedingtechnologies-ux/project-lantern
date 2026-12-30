"""Independent integer tests for the pinned 8-bucket and boundary experiments."""
from fractions import Fraction as F
from math import isqrt
import itertools,struct
def require(v,msg):
    if not v:raise ValueError(msg)
def num(t):return F(struct.unpack('>d',bytes.fromhex(t))[0])
def vec(t):return tuple(F(v) for v, in struct.iter_unpack('>d',bytes.fromhex(t)))
def case(r):
    return [(num(b['mu_hex']),num(b['h_hex']),vec(b['v_hex'])) for b in r['buckets']],num(r['e_d_hex']),num(r['e_n_hex'])
def batch(row):
    t=row.split()
    d,G,q=map(int,t[1:4])
    B=int(t[6])
    require(len(t)==7+B*(4+d),'batch length')
    r=num(t[5]);ed=num(t[4]);b=[]
    for i in range(7,len(t),4+d):
        b.append((num(t[i+1]),num(t[i+2]),tuple(map(num,t[i+4:i+4+d]))))
        r+=num(t[i+3])
    return b,ed,r
def mul(a,v):return tuple(a*x for x in v)
def dot(a,b):return sum(x*y for x,y in zip(a,b,strict=True))
def sq(a):return sum(x*x for x in a)
def centroid(inputs):
    b,ed,r=inputs
    return tuple(sum(w*v[j] for w,h,v in b)/sum(w for w,h,v in b) for j in range(len(b[0][-1])))
def prepare(inputs,z):
    b,ed,r=inputs
    require(min([ed,r]+[h for w,h,v in b])>=0,'radii')
    q=max([ed.denominator,r.denominator]+[max(w.denominator,h.denominator) for w,h,v in b])
    Q=max(x.denominator for x in itertools.chain(z,*(v for w,h,v in b)))
    def integer(t,scale):
        require(scale%t.denominator==0,'dyadic')
        return t.numerator*(scale//t.denominator)
    z=tuple(integer(x,Q) for x in z)
    a=[(integer(w,q),integer(h,q),tuple(integer(x,Q) for x in v)) for w,h,v in b]
    D=sum(w for w,h,v in a)
    rad=99*integer(r,q*Q)
    v0=tuple(99*sum(w*v[j] for w,h,v in a)-100*D*x for j,x in enumerate(z))
    s=[(h,tuple(h*(99*y-100*x) for x,y in zip(z,v,strict=True))) for w,h,v in a]
    if ed:s.append((integer(ed,q),mul(-100*integer(ed,q),z)))
    return D,v0,s,rad,sq(z)
def exact(data):
    """Paired affine residual test. Use Cartesian signs and integer cross-products."""
    D,v,s,r,z2=data
    if D<=sum(h for h,u in s):return False,0
    visited=0
    def rec(n,m,k):
        nonlocal visited
        if k==len(s):
            visited+=1
            x=sq(m);y=r*r
            t=100*n*n*z2-x-y
            return t>=0 and t*t>=4*x*y
        h,a=s[k]
        for sg in (-1,1):
            if not rec(n+sg*h,tuple(x+sg*y for x,y in zip(m,a)),k+1):return False
        return True
    ok=rec(D,v,0)
    return ok,visited
def gram(data,bits=32):
    """Upper quadratic on corners, preserving denominator correlation. Constant sign x_0=1."""
    D,v,s,r,z2=data
    n=D-sum(h for h,u in s)
    if n<=0 or 100*n*n*z2<r*r:return None
    # Signed Gram coefficients of ||v+sum A_j x_j||² - (10 D(x)||z||-r)².
    # Replace the sole root in +20 r ||z|| D(x) by an upper enclosure.
    t=isqrt(z2<<(2*bits))
    t+=int(t*t<z2<<(2*bits))
    allv=[(D,v)]+s
    def g(i,j):
        h,a=allv[i];k,b=allv[j]
        return ((dot(a,b)-100*z2*h*k)<<bits)
    c=sum(g(i,i) for i in range(len(allv))) - (r*r<<bits) + 20*r*t*D
    edge={(i,j):2*g(i,j)+(20*r*t*allv[j][0] if i==0 else 0) for i,j in itertools.combinations(range(len(allv)),2)}
    return c,edge
def triangle(c,e,order):
    """Pack edge-disjoint (by capacity) inconsistent signed triangles."""
    e=e.copy(); bound=c+sum(map(abs,e.values()))
    count=0
    for i,j,k in itertools.combinations(order,3):
        keys=[tuple(sorted(p)) for p in [(i,j),(j,k),(k,i)]]
        a,b,d=[e[q] for q in keys]
        if a and b and d and ((a<0)^(b<0)^(d<0)):
            w=min(abs(a),abs(b),abs(d))
            count+=1
            for q in keys:e[q]+=w if e[q]<0 else -w
            bound-=2*w
            if bound<=0:break
    return bound,count
def cert(data):
    gam=gram(data)
    if gam is None:return 'sign',None,0
    c,e=gam
    value=c+sum(map(abs,e.values()))
    if value<=0:return 'absolute',value,0
    n=len(data[2])+1
    v,cnt=triangle(c,e,range(n))
    if v<=0:return 'triangle',v,cnt
    w,ncnt=triangle(c,e,reversed(range(n)))
    cnt+=ncnt
    if w<=0:return 'reverse',w,cnt
    for j in range(1,n):
        worst=None
        for s in (-1,1):
            ee={k:v for k,v in e.items() if j not in k}
            for i in range(1,n):
                if i!=j:ee[(0,i)]+=s*e[tuple(sorted((i,j)))]
            t,ns=triangle(c+s*e[(0,j)],ee,[i for i in range(n) if i!=j])
            cnt+=ns
            worst=t if worst is None else max(t,worst)
            if worst>0:break
        if worst<=0:return 'split'+str(j),worst,cnt
    return 'decline',min(v,w),cnt
def cert2(data):
    out=cert(data)
    if out[0]!='decline':return out
    c,e=gram(data);n=len(data[2])+1;cnt=out[2]
    for J in [(i,n-1) for i in range(1,n-1)]:
        worst=None
        for a,b in itertools.product((-1,1),repeat=2):
            const=c+a*e[(0,J[0])]+b*e[(0,J[1])]+a*b*e[J]
            order=[i for i in range(n) if i not in J]
            ee={k:e[k] for k in itertools.combinations(order,2)}
            for i in order[1:]:
                for j,s in zip(J,(a,b)):
                    ee[(0,i)]+=s*e[tuple(sorted((i,j)))]
            t,ns=triangle(const,ee,order);cnt+=ns
            worst=t if worst is None else max(t,worst)
            if worst>0:break
        if worst<=0:return 'split'+','.join(map(str,J)),worst,cnt
    return 'decline',out[1],cnt
