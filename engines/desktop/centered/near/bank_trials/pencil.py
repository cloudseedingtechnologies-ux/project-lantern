"""Exploratory shapes for an open-interval positive sign. No reader calls."""
from fractions import Fraction as Q
from math import prod,lcm,gcd,comb,factorial
def pole4(n=13):
    rows=[]
    for j in range(n):
        r=[Q(1,j-v)for v in range(n)if v!=j]
        s=-4*sum(r);t=4*sum(x*x for x in r);w=-8*sum(x**3 for x in r)
        rows.append([prod(r)**4*u for u in (s*s*s+3*s*t+w,3*(s*s+t),3*s,1)])
    return canon(rows)
def canon(rows):
    g=lcm(*(x.denominator for row in rows for x in row))
    raw=[[int(x*g)for x in row]for row in rows]
    h=gcd(*(x for row in raw for x in row))
    return [[x//h for x in row] for row in raw]
def op(q,u=0):
    return canon([[(j-6+u)*x+(k+1)*(row+[0])[k+1] for k,x in enumerate(row)]for j,row in enumerate(q)])
def moment(q,t):
    return sum(v*comb(t,h)*factorial(h)*j**(t-h) for j,row in enumerate(q)for h,v in enumerate(row)if h<=t)
def order(q):
    return next(j for j in range(52)if moment(q,j))
def specialize(q,a,k):
    w=[sum((x*a**i)<<((len(row)-1-i)*k) for i,x in enumerate(row))for row in q]
    h=gcd(*w)
    return [x//h for x in w]
def ss(f):
    return [sum(x*y for j,x in enumerate(f)for v,y in enumerate(f)if v+j==jv)for jv in range(2*len(f)-1)]
def shape(f):
    a=sum(f)
    b=sum(j*x for j,x in enumerate(f))
    p=f.copy();p[0]-=a;p[2]+=b;p[3]-=b
    q=[]
    for i in range(11):q.append(sum((i+1-j)*x for j,x in enumerate(p[:i+1])))
    assert [a-2*b+c for a,b,c in zip([0,0]+q,[0]+q+[0],q+[0,0])]==p
    return a,b,q
def scores(r,k=113,a=1):
    f=specialize(r,a,k)
    x,y,q=shape(f)
    M=max(map(abs,q))
    return order(r),1 if moment(r,order(r))>0 else -1,M.bit_length(),x.bit_length(),y.bit_length(),[round(v/M,7)for v in q]
if __name__=='__main__':
    q=pole4()
    for h in range(1,12):
        q=op(q)
        if h%2:print(scores(q))
    for v in range(1,7):
        q=op(pole4())
        for h in range(1,7):
            if h!=v:q=op(op(q,h),-h)
        print(v,scores(q,k=131))
