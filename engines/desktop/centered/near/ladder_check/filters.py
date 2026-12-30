"""Standalone post-score refinements. Certificate only, one stream, no external imports.
Return value is (records, stopping order). See README for accounting and conventions.
"""
EDGE=1<<2250

def require(x,why):
    if not x:raise ArithmeticError(why)
def sign(x,t):return (x>t)-(x< -t)
def valid(s,near):return s==1 or (s==-1 and near)
def bound(a,k,m):
    b=(6*a).bit_length()
    require(0<a<1<<39 and a&1 and b<=41 and 64<=k<=149 and a<=1<<(k-64) and m==min(168,2*(820//b)),'route')
    return b
def extra(b,s):
    # s=6a. Subtract this many bits only at m=54.
    return (((1<<b)-s)<<6)>>b
def ordinary(f,a,k,m,near,horizons,sharpen=False):
    b=bound(a,k,m)
    phi=sum(map(abs,f))
    require(len(f)==13 and phi<1<<601,'coefficients')
    stride=[a*i for i in range(1,7)]
    squares=[q*q for q in stride]
    ep=[f[6+j]+f[6-j]for j in range(1,7)]
    od=[(f[6+j]-f[6-j])*u for j,u in enumerate(stride,1)]
    x=f[6]+sum(ep)
    start=0
    rec=[]
    for n in (*horizons,m):
        if n>m:continue
        for i in range(start+1,n+1):
            part=od if i&1 else ep
            if i>1:
                for j in range(6):
                    part[j]*=squares[j]
            x=max(-EDGE,min(EDGE,((i*x)<<k)+sum(part)))
        p=(n+1)*b-(n.bit_length()-1)
        if n==54 and sharpen and n<m:p-=extra(b,stride[-1])
        tau=phi<<p
        vote=sign(x<<k,tau)
        rec.append((n,x,tau,vote))
        if n==m or valid(vote,near):return rec,n
        start=n
    raise ArithmeticError('terminal order')

# Every base uses the same public a. This factorization is exact at every stage.
def shared(f,a,k,m,near):
    b=bound(a,k,m)
    phi=sum(map(abs,f))
    require(len(f)==13 and phi<1<<601,'coefficients')
    e,o=startmoment(f)
    x=f[6]+sum(e)
    last=0;am=1;rec=[]
    for n in (40,54,56,m):
        if n>m:continue
        for i in range(last+1,n+1):
            if i&1:o,u=moment(o,i)
            else:e,u=moment(e,i)
            am*=a
            x=max(-EDGE,min(EDGE,((x*i)<<k)+u*am))
        p=(n+1)*b-(n.bit_length()-1)
        if n==54 and n<m:p-=extra(b,6*a)
        tau=phi<<p
        vote=sign(x<<k,tau)
        rec.append((n,x,tau,vote))
        if n==m or valid(vote,near):return rec,n
        last=n
    raise ArithmeticError('terminal')

# Powers for the composed moments. Use repeated shifts and additions for 3^2 and 5^2.
def times3(x):return (x<<1)+x
def times5(x):return (x<<2)+x
def times9(x):return (x<<3)+x
def times25(x):return (x<<4)+(x<<3)+x
def startmoment(f):
    e=tuple(f[6+j]+f[6-j]for j in range(1,7))
    o=tuple(f[6+j]-f[6-j]for j in range(1,7))
    return (e,(o[0],o[1],times3(o[2]),o[3],times5(o[4]),times3(o[5])))
def moment(v,i):
    w,x,y,z,p,q=v
    if i>1:y,p,q=times9(y),times25(p),times9(q)
    return (w,x,y,z,p,q),w+(x<<i)+y+(z<<(i+i))+p+(q<<i)
def quotient(f,a,k,m,near,pair):
    """Try exact rescaling. Any failure must revert to ordinary. Never round quotient."""
    b=bound(a,k,m)
    phi=sum(map(abs,f))
    require(len(f)==13 and phi<1<<601,'coefficients')
    e,o=startmoment(f)
    z=f[6]+sum(e)
    rec=[];lim=1<<820;last=0
    a2=a*a if pair else None
    # Bounds fixed explicitly. ceil(log2(6^40))=104, ceil(log2(6^54))=140.
    for n,power in ((40,104),(54,140)):
        if n>=m:break
        for j in range(last+2,n+1,2):
            o,u=moment(o,j-1)
            e,v=moment(e,j)
            if pair:
                # z_j = Q*j*((j-1)*Q*z_(j-2)+a*M_(j-1))/a² + M_j
                y=j*((((j-1)*z)<<k)+a*u)
                q,r=divmod(y,a2)
                if r:return rec,j,'inexact'
            else:
                q,r=divmod((j-1)*z,a)
                if r:return rec,j-1,'inexact'
                y=(q<<k)+u
                q,r=divmod(j*y,a)
                if r:return rec,j,'inexact'
            z=(q<<k)+v
            if abs(z)>=lim:return rec,j,'state'
        tau=phi<<(b+power-5)
        vote=sign(z<<k,tau)
        rec.append((n,z,tau,vote))
        # A decision with its own proof must be strictly before the terminal order.
        if n<m and valid(vote,near):return rec,n,'pass'
        last=n
    return rec,last,'undecided'
