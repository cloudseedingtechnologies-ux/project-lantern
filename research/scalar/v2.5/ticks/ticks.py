"""Independent check of Carbon 127 and an exact discrete-anchor certificate.
Standard library only. All votes use integers or Fraction. No parent imports."""
from fractions import Fraction as F
from math import factorial as fac, gcd, lcm, comb
from functools import lru_cache
from pathlib import Path
from hashlib import sha256
import json,sys
from itertools import accumulate

def req(b,msg):
    if not b:raise ArithmeticError(msg)
def sha(x):return sha256(x).hexdigest()
def th(s):return sha(b''.join(t.to_bytes(19,'big')for t in sorted(s)))
def encoded(r):return json.dumps(r,separators=(',',':'),sort_keys=True).encode()
def ppm(x,digits=12):return -((-x.numerator*10**digits)//x.denominator)
C=1<<64
mod=1000000007

def basis(h,p):
    # h low rows followed by 13-h helpers. h=5,p=12 is Carbon's degree chain.
    plain=list(range(13))*(p-1)
    s=[1,3,5,6,7,9,10,11]
    L=[plain+s]+[plain+s+[2]+[6]*j for j in range(4)]
    for j in [10,6,1,11,3][:h-5]:
        v=L[0][:];v.remove(j);L=[v]+L
    L.extend([plain+list(range(13))+[6]*j for j in range(13-h)])
    req([len(r) for r in L]==list(range(13*p-h,13*p-h+13)),'degrees')
    req(all(all(r.count(i)>=L[0].count(i)for i in range(13)) for r in L),'common nodes')
    return tuple(tuple(sorted(r))for r in L)

mid=tuple(tuple(i for i in range(7)for _ in range(4-int(i==j)))for j in range(7))
def coeff(r,x):
    c=[1]
    for u in r:
        c=[(x-u)*i+j for i,j in zip(c+[0],[0]+c)]
    return c
def val(c,x):
    y=0
    for v in reversed(c):y=y*x+v
    return y

@lru_cache(None)
def profile(r):
    n=len(r);d=max(r);m=min(r.count(i)for i in range(d+1))
    # Independent integer primitives for each cell.
    L=lcm(*range(1,n+2))
    cut=[coeff(r,x)for x in range(d+1)]
    req(all(not any(c[:m]) for c in cut),'multiplicity')
    cells=[F(sum(v*(L//i)for i,v in enumerate(c,1)),L)for c in cut[:-1]]
    w=[fac(i)//fac(m)for i in range(m,n+1)]
    mat=[[t*a for t,a in zip(w,c[m:])] for c in cut]
    g=[gcd(*v)for v in zip(*mat)]
    return n,m,d,cells,mat,g

@lru_cache(None)
def divisor(r,a):
    n,m,d,_,_,g=profile(r)
    return gcd(*(v*pow(a,n-m-j)<<(64*j)for j,v in enumerate(g)))

def row(r,a,k):
    n,m,d,cells,_,_=profile(r)
    dd=divisor(r,a)
    req(dd>0,'divisor')
    K=F(C,(C-12)*fac(m)*dd)
    q=1<<k;b=(6*a).bit_length()
    req(0<a<=255 and a%2 and 86<=k<=149 and a*C<=q,'route')
    B=102<<592 if d==12 else 1<<296
    M=min(168,2*(820//b))
    req(M==(168 if b<=9 else 164 if b==10 else 148),'order')
    lam=(F(2*B*C,(C-6)*fac(M)<<(M.bit_length()-1))*F(1<<b,q)**(M+1)
            if d==12 else F(1,1<<4450))
    A=K*B*F(a**(n+1),q**(m+1))
    U=K*lam*fac(n)*q**(n-m)
    return U,A,[A*x for x in cells]

@lru_cache(None)
def pivots(h,p):
    """Rational echelon basis of unscaled cell integrals. Omit a zero pivot."""
    rows=[profile(r)[3]for r in basis(h,p)]
    order=list(range(h,min(h+7,13)))+list(range(h))+list(range(h+7,13))
    echelon=[];history=[]
    for i in order:
        w=[F(int(i==j))for j in range(13)];current=rows[i][:]
        for j,v,pivot,_ in echelon:
            f=current[j]/v[j]
            current=[a-f*b for a,b in zip(current,v)]
            w=[a-f*b for a,b in zip(w,pivot)]
        history.append((i,w,tuple(echelon)))
        j=max(range(12),key=lambda k:abs(current[k]))
        if current[j]:echelon.append((j,current,w,i))
    return order,history

def shear(rows,h,p):
    order,his=pivots(h,p)
    Z=[None]*13
    for i,w,prev in his:
        scaled=[v*rows[i][1]for v in w]
        for j,_,piv,col in reversed(prev):
            a=rows[col][1]
            rem=scaled[col]-round(scaled[col]/a)*a
            scaled=[u-rem*v for u,v in zip(scaled,piv)]
        terms=[v/u[1]for v,u in zip(scaled,rows)]
        req(all(v.denominator==1 for v in terms),'construction')
        Z[i]=[int(v) for v in terms]
    return Z,order

def triangular(Z,order):
    req(len(Z)==13 and len(order)==13 and set(order)==set(range(13)),'order')
    for idx,i in enumerate(order):
        req(len(Z[i])==13 and all(type(x)is int for x in Z[i]),'shape')
        req(Z[i][i]==1 and all(not Z[i][j]for j in order[idx+1:]),'determinant')

def span(v):
    a=list(accumulate(v,initial=F(0)))
    return (max(a)-min(a))/2

def score(rows,z,a,k):
    u=sum(abs(v)*r[0] for v,r in zip(z,rows))
    d=[sum(v*r[2][i]for v,r in zip(z,rows))for i in range(12)]
    # Weighted endpoint adjustment, since no base row changes sign in a cell.
    err=F(12*a,1<<k)*sum(abs(v)*sum(map(abs,r[2]))for v,r in zip(z,rows))
    return u+span(d)+err

def rank(rows,P):
    M=[[v%P for v in r] for r in rows]
    for j in range(len(M)):
        h=next((k for k in range(j,len(M)) if M[k][j]),None)
        req(h is not None,'rank')
        M[h],M[j]=M[j],M[h]
        for i in range(j+1,len(M)):
            M[i]=[(M[j][j]*u-M[i][j]*v)%P for u,v in zip(M[i],M[j])]

def normalized(bas,a,k,Z=None,exact=False):
    M=[]
    for r in bas:
        n,m,_,_,mat,_=profile(r)
        dd=divisor(r,a)
        q=1<<k
        if exact:
            col=[]
            for c in mat:
                # Sum c_j a^(n-m-j) q^j and divide by the common divisor.
                v,b=c[0],q
                for x in c[1:]:
                    v=v*a+b*x;b<<=k
                t,rem=divmod(v,dd);req(not rem,'integrality')
                col.append(t)
        else:
            denom=pow(dd,-1,mod)
            w=[pow(a,n-m-j,mod)*pow(q,j,mod)*denom%mod for j in range(n-m+1)]
            col=[sum(x*y for x,y in zip(c,w))%mod for c in mat]
        M.append(col)
    if Z is not None:M=[[sum(x*y for x,y in zip(z,c))for c in zip(*M)]for z in Z]
    rank(M,mod)
    if exact:rank(M,998244353)
    return max(abs(x).bit_length()for v in M for x in v)

def verify(a,k,h,p,Z,order,exact=False):
    triangular(Z,order)
    bas=basis(h,p)
    rows=[row(r,a,k)for r in bas]
    left=max(u+span(c)for u,_,c in (row(r,a,k)for r in mid))
    right=max(score(rows,z,a,k) for z in Z)
    req(0<left<1 and 0<right<1,'slack')
    normalized(mid,a,k,exact=exact)
    bits=normalized(bas,a,k,Z,exact)
    return left,right,bits if exact else None

def inputs():
    b=Path(__file__).with_name('prior.json').read_bytes()
    req(sha(b)=='067f7cc8945479173ca567536fc184418b0723ddb9a2bf34b85203b37f9a16dc','pin')
    i=json.loads(b);old=set(i['positive_24'])
    req(len(old)==1520 and th(old)=='e8ec53475a47c085e42477ba2cb43e2dbf2f0875b2b13d27e1977ad419324182','previous')
    return old,i['Z']

def discover():
    old,_=inputs()
    for a in range(1,256,2):
        h,p=(6,12)if a<171 else (10,11)
        for k in range(149,85,-1):
            t=a<<(149-k)
            if t in old:continue
            rows=[row(r,a,k) for r in basis(h,p)]
            Z,order=shear(rows,h,p)
            limits=[score(rows,z,a,k)for z in Z]
            ok=max(limits)<1 and max(u+span(c)for u,_,c in (row(r,a,k)for r in mid))<1
            yield ok,[t,a,k,h,p,order,Z],max(limits)
            if not ok:break

if __name__=='__main__' and sys.argv[1:]==['--find']:
    out=[];fail=[]
    for ok,c,z in discover():
        if ok:out.append(c)
        else:fail.append([c[0],c[1],c[2],ppm(z,6)])
    out.sort();fail.sort()
    print(json.dumps(dict(certificates=out,first_stops=fail),separators=(',',':')))

def bernstein(bas,rows,z):
    """Independent reconstruction using 24 half-cell polynomial transforms directly."""
    terms=[(r,x*row[1])for x,r,row in zip(z,bas,rows)if x]
    p=max(len(r)+1 for r,v in terms)
    den=lcm(*(v.denominator for r,v in terms))*lcm(*range(1,p+1))
    # Polynomial primitive at v=2u. Differentiate in v, then integrate.
    co=[0]*(p+1)
    for r,t in terms:
        w=int(t*den)
        for j,zj in enumerate(coeff(tuple(2*i for i in r),0),1):
            co[j]+=zj*(w//j)<<(p-1-len(r))
    choose=[comb(p,j)for j in range(p+1)]
    D=lcm(*choose)
    lo=hi=0
    for k in range(24):
        # forward differences of the Bernstein controls are shifted power
        # coefficients divided by the underlying degree binomial.
        shifted=co[:]
        for i in range(p,0,-1):
            for j in range(i-1,p):shifted[j]+=k*shifted[j+1]
        delta=[x*(D//b)for x,b in zip(shifted,choose)]
        for i in range(p+1):
            lo=min(lo,delta[0]);hi=max(hi,delta[0])
            delta=[a+b for a,b in zip(delta,delta[1:])]
    return F(hi-lo,(den*D)<<(p+1))

def carbon(Z):
    bas=basis(5,12);order=list(range(5,13))+list(range(5))
    a,k=127,149
    left,right,bits=verify(a,k,5,12,Z,order,True)
    rows=[row(r,a,k)for r in bas]
    full=[]
    for j,z in enumerate(Z):
        radius=bernstein(bas,rows,z) if j<5 else span(rows[j][2])
        full.append(radius+sum(abs(v)*s[0] for v,s in zip(z,rows)))
    req(ppm(max(full),6)==191110 and bits==23313,'Carbon match')
    return dict(peak_bernstein_trillionths=ppm(max(full)),per_row_bernstein_trillionths=[ppm(v)for v in full],
                midpoint_ceiling_1e35=ppm(left,35),new_discrete_trillionths=ppm(right),max_entry_bits=bits)
def rejection(fn,reason):
    try:fn()
    except ArithmeticError as e:
        req(str(e)==reason,'wrong rejection');return 1
    raise ArithmeticError('control accepted')
def main():
    previous,Z=inputs();carbon_stats=carbon(Z)
    req(th(previous|{127})=='2957083ce087d5a5283b84eadb9134da47af01fc24f0bbe92a876a750e050b58','Carbon list')
    data=Path(__file__).with_name('panel.json').read_bytes()
    req(sha(data)=='ea6da30dea4ff7e6d245d6b5dd5be929500020dcfc7e45a6b5441de57dbf7534','panel')
    survey=json.loads(data)
    panel=survey['certificates']
    final=previous.copy(); new=[];neg=0;trace={}
    for t,a,k,h,p,order,Z in panel:
        req(t==a<<(149-k) and t not in final and (h,p)==((6,12)if a<171 else (10,11)),'binding')
        l,r,w=verify(a,k,h,p,Z,order,t<=171)
        new.append((l,r,t));final.add(t)
        if t<=171:trace[t]=dict(mid_ceil_1e35=ppm(l,35),margin_ceil_1e35=ppm(r,35),peak_bits=w)
        if t==131:
            bad=[v[:] for v in Z];bad[0]=bad[1][:]
            neg+=rejection(lambda:verify(a,k,h,p,bad,order),'determinant')
            neg+=rejection(lambda:verify(a,k,h,p,[[int(i==j)for i in range(13)]for j in range(13)],order),'slack')
    b=basis(10,11);rows=[row(r,173,149)for r in b];Z,Q=shear(rows,10,11)
    neg+=rejection(lambda:verify(173,149,10,11,Z,Q),'slack')
    v=max(score(rows,z,173,149)for z in Z)
    req([173,173,149,ppm(v,6)]==survey['first_stops'][0],'frontier')
    count=len(new)
    out=dict(prior_signed=1+2*len(previous),carbon_signed=1+2*len(previous|{127}),
             carbon=carbon_stats,added_positive=count,added_signed_over_carbon=2*(count-1),
             positive_digest=th(final),signed=2*len(final)+1,
             first_omitted=next(i for i in range(1,256)if i not in final),rank_tests_mod_1000000007=2*count,
             exact_entries_and_second_prime_ranks=[len(trace)*(7**2+13**2),2*len(trace)],
             exact_bounds=20*count,max_mid_ceil_1e24=ppm(max(l for l,r,t in new),24),
             max_margin_ceil_1e12=ppm(max(r for l,r,t in new)),
             largest_margin_bound_at=max((r,t)for l,r,t in new)[1], selected=trace,
             failed_173_margin_ceil_1e6=ppm(v,6),negative_controls=neg,
             scope='conditional on inherited tick list and centered reader transfer lemmas')
    print(json.dumps(out,indent=2,sort_keys=True))
if __name__=='__main__' and len(sys.argv)==1:main()
