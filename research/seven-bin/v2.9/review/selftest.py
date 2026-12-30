"""Independent deterministic checks on v2.9. Run with python -B review/selftest.py.
No external packages, challenge records, or alternate verifier.
"""
import sys
sys.dont_write_bytecode=True
from pathlib import Path
from runpy import run_path
from hashlib import sha256
from math import comb, factorial
from bisect import bisect_left

def require(c):
    if not c: raise AssertionError()
root=Path(__file__).resolve().parents[1]
for name in ('policy.py','STUDY.md','evidence/signed.bin'):
    records=(root/'LOCK29').read_text().splitlines()
    require(sha256((root/name).read_bytes()).hexdigest()==next(r.split()[0] for r in records if r.split()[1]==name))
p=run_path(str(root/'policy.py'))
rom=(root/'evidence/signed.bin').read_bytes()
require(p['compile_rom']()==rom)
S=1<<1936
A=1<<149
B=1<<160
U=1<<133
E=1<<34
require(2*S<factorial(66)*2**(25*66))
require(3*((132<<25)-1)<E)
require(6*3**5*E+5*3**4<2**45)
require((401<<592)*3**12*B**12 < 2**2541)
require(1093*2**(278+1657)<2**(7*278)-1)
require(2**280+14*2**(278+45)<2**328)
print('OK   lock, ROM, analytic integer bounds and counting inequalities')

count=0
for k in (402,482,888,968):
    for a in (0,1,-1,2**k-1,-2**k-1,2**2542-1,1-2**2542):
        for b in (0,1,2**k-1,2**k,2**(2*k)-1,2**(2*k),2**(2*k)+2**34,3*2**(2*k)-1):
            require(p['scaled'](a,b,k)==a*b//2**(2*k))
            count+=1
print('OK  ',count,'signed split products against unrestricted integer floors')

# Build the full ordered BF16 grid directly by exponent and significand.
W=list(range(128))+[m<<h for h in range(126) for m in range(128,256)]+[U]
def nearest(a,d):
    q=abs(a)
    i=bisect_left(W,(q+d-1)//d)
    if i and (abs(W[i-1]*d-q),(i-1)%2)<(abs(W[i]*d-q),i%2):
        i-=1
    return -i if a<0 else i
count=0
for i,w in enumerate(W):
    require(p['unit'](i)==w and p['unit'](-i)==-w)
    if i:
        for shift in (-1,0,1):
            for sign in (-1,1):
                a=sign*(3*(w+W[i-1])+shift)
                require(p['round_index'](a,6)==nearest(a,6))
                count+=1
print('OK  ',count,'both signs and both sides of every BF16 midpoint, ties included')

def x_interval(T):
    # Direct e^t series at 2304 bits. No argument reduction or squaring.
    C=1<<2304
    u=abs(T)
    s=C
    v=C
    for j in range(1,401):
        v=v*u//(A*j)
        s+=v
    # v loses fewer than 3 ticks at each term by the 1/j contraction.
    require(2*C<factorial(401))
    return s, s+(1201 if u else 0), C
def local(f,y,T):
    # Closed-form binomial expansion, then full-product interval arithmetic.
    a=y*B//S
    v=[sum(f[j]*comb(j,r)*a**(j-r)*B**(12-j) for j in range(r,13)) for r in range(13)]
    left=y*B-a*S
    right=left+(E*B if T else 0)
    low=high=v[-1]
    for z in reversed(v[:-1]):
        vals=[q*u for q in (low,high) for u in (left,right)]
        low=z+min(vals)//S
        high=z-(-max(vals)//S)
    return low,high

# Each pair (mass, row) below is one bin aggregated from legal rows.
# The first three active-coordinate cases use only zero and minimum subnormal.
def bins(table):
    return tuple((d,)+tuple(n)+(0,)*(64-len(n)) for d,n in table+[(0,[])]*(7-len(table)))
fixtures=[
 (bins([(1,[])]),'YES'),
 (bins([(11,[10])]),'YES'),
 (bins([(11,[-10])]),'YES'),
 (bins([(2,[1])]),'NO'),
 (bins([(2,[1,2*U])]),'YES'),
 (bins([(2**160,[(-1)**i*2**293 for i in range(64)])]),'YES'),
 (bins([(1,[0]),(10,[10])]),None),
 (bins([(2,[1]),(0,[]),(0,[]),(0,[]),(0,[]),(0,[]),(1,[-1])]),None),
 (bins([(1,[(-1)**(i+j)*(1<<(i*2+j)) for i in range(64)]) for j in range(7)]),None)
]
count=0
for T in (0,1,-1,A//3,-A//3,A-1,1-A,A,-A):
    lo,hi,C=x_interval(T)
    L=p['weights'](T,rom)
    for j,w in enumerate(L):
        require(w*C**j<=S*lo**j and S*hi**j<=(w+(2**45 if T else 0))*C**j)
    require(S*hi<=(L[1]+(E if T else 0))*C)
    for bank,expect in fixtures:
        words,verdict,sign,cert,l,h,f=p['decide'](bank,T,rom)
        require((l,h)==local(f,L[1],T))
        if expect: require(verdict==expect)
        rows=bank if T>=0 else bank[::-1]
        v=[sum(a*w for a,w in zip(col,L)) for col in zip(*rows)]
        idx=[nearest(a,v[0]) for a in v[1:]]
        require(words==tuple(i if i>=0 else 32768-i for i in idx))
        z=[(-1 if i<0 else 1)*W[abs(i)] for i in idx]
        # Equality at 13 distinct integers identifies this degree <= 12 polynomial.
        for x in range(-6,7):
            d,*n=[sum(a*x**j for j,a in enumerate(col)) for col in zip(*rows)]
            require(sum(t*x**j for j,t in enumerate(f))==sum(a*a-100*(a-d*b)**2 for a,b in zip(n,z)))
        # Direct monomial enclosures at the independent 2304-bit endpoints.
        # Use exact integer numerators over C^degree. Avoid dependency loss for
        # midpoint identities by combining the linear coefficients first.
        def endpoints(coefs):
            deg=len(coefs)-1
            terms=[(c*lo**j*C**(deg-j),c*hi**j*C**(deg-j)) for j,c in enumerate(coefs)]
            return sum(map(min,terms)),sum(map(max,terms))
        low,high=endpoints(f)
        if verdict=='YES': require(low>=0)
        if verdict=='NO': require(cert and high<0)
        if cert:
            def point(i):
                if abs(i)==len(W): return (1 if i>0 else -1)*(U+U//128)
                return (-1 if i<0 else 1)*W[abs(i)]
            for r,i in enumerate(idx,1):
                for j in (i-1,i+1):
                    bound=point(i)+point(j)
                    a,b=endpoints([2*row[r]-bound*row[0] for row in rows])
                    require(a>=0 if j<i else b<=0)
        count+=1
print('OK  ',count,'fixture/query pairs, independent series, rounded words, expanded margins and translated enclosures')
