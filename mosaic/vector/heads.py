"""Exact, synthetic attention-head controls for the Lantern vector proof.

Run python3 -IBS heads.py for a direct dense summary. Call cases() for the
projected cone inputs. No candidate verifier is imported. Each positive integer
token mass h is exp(log h). This specifies a softmax exactly, without floating
logits or a claim about model KV caches, GPU kernels or activation statistics.

All coordinate units are 1/512. All true values, approximate token values and
returned answers are BF16-representable. The ideal unrounded center need not be.
The rectangular mass bounds are supplied summaries checked against each true
page. They are not fitted statistical intervals. Public, deterministic fixtures.
"""
import random
from collections import Counter
from math import isqrt

SEED = 2026122907
S = 512

def check(b):
    if not b:
        raise ValueError("synthetic attention fixture failed validation")

def sq(v):
    return sum(a*a for a in v)

def shifted(v,i,e):
    y=list(v)
    y[i]+=e
    return tuple(y)

def difference(u,v):
    return tuple(a-b for a,b in zip(u,v,strict=True))

def total(rows):
    """Rows are pairs (positive mass, vector of integer ticks)."""
    check(rows and all(h>0 and isinstance(h,int) for h,_ in rows))
    d=len(rows[0][1])
    n=[0]*d
    for h,v in rows:
        check(len(v)==d)
        for i,a in enumerate(v):
            n[i]+=h*a
    return sum(h for h,_ in rows), tuple(n)

def bf16(v):
    # Within these fixtures a nonzero value lies in [2^-9,2^6] in magnitude.
    # A dyadic in this normal range is representable iff it fits 8 significand bits.
    return all(a==0 or (abs(a)<=64*S and (abs(a)//(abs(a)&-abs(a))).bit_length()<=8)
               for a in v)

def candidate(rng,d):
    # Squared norm in physical units is 64 or 256, so kappa is exact.
    a=[1]*64 if d==64 else [1]*87+[2]*40+[3]
    rng.shuffle(a)
    return tuple(rng.choice((-1,1))*v*S for v in a)

def contact(z,index):
    # Jz, Kz and Lz are orthogonal to z and to each other, each of norm ||z||.
    # Use quaternionic signed permutations in blocks of four. Then h is not
    # collinear with z and ||h||^2 = 99||z||^2. The two page values are z +/- h.
    h=[]
    for j in range(0,len(z),4):
        a,b,c,d=z[j:j+4]
        J=(-b,a,-d,c)
        K=(-c,d,a,-b)
        L=(-d,-c,b,a)
        h.extend(9*u+3*v+3*w for u,v,w in zip(J,K,L))
    check(sq(h)==99*sq(z) and sum(a*b for a,b in zip(h,z))==0)
    plus=tuple(a+b for a,b in zip(z,h))
    minus=difference(z,h)
    k=1 << (30 if (index//3)%2==0 else 90)
    A=98*196*k
    r1=296*k+(index%3-1)
    r2=98*k
    # At actual masses (r1,r2), y=z+(r1-r2)h/(A+r1+r2). Accuracy is
    # exactly 99 |r1-r2| <= A+r1+r2. Adjacent masses differ by a single tick.
    # The opposite corner uses one tick less than its own exact boundary.
    active=[(A,z)]
    pages=[(0,r1,plus,0,[(r1,plus)]),(r2,196*k-1,minus,0,[(r2,minus)])]
    return active,active,0,pages

def mixed(z,rng,family,index):
    # Active true and approximate tokens differ in one coordinate. The exact
    # aggregate moves one tick, and the unrounded m differs from z by one tick.
    d=len(z)
    i,j=rng.sample([a for a,v in enumerate(z) if abs(v)==S],2)
    m1=shifted(z,i,4 if z[i]>0 else -4)
    v1=shifted(m1,j,4 if z[j]>0 else -4)
    A=4096
    active=[(3*A//4,z),(A//4,v1)]
    approx=[(3*A//4,z),(A//4,m1)]
    n=2+index%5
    pages=[]
    prev=None
    for b in range(n):
        if family=="opposed" and b%2:
            delta=tuple(-a for a in prev)
        elif family=="aligned" and b:
            delta=prev
        else:
            delta=tuple(S*rng.choice((-2,-1,-1,0,1,1,2)) for _ in range(d))
        prev=delta
        c=tuple(a+e for a,e in zip(z,delta))
        R=S//8
        p=rng.randrange(d)
        lo=rng.randint(1,5)
        size=(5,8,12,17,25,38)[(index//5)%6]
        hi=lo+rng.randint(3,6)*size*4//n
        mass=rng.randint(max(2,lo),hi)
        if family=="aligned" and index%2:
            mass=hi
        q=rng.randint(1,mass-1)
        rows=[(q,shifted(c,p,R)),(mass-q,shifted(c,p,-R))]
        pages.append((lo,hi,c,R,rows))
    return active,approx,1,pages

def reduce_head(z,active,approx,E,bounds):
    # The direct dense computation uses original token values, independently of
    # any residual, box extreme, or cone verdict. Clear the softmax denominator.
    check(all(bf16(v) for _,v in active+approx) and bf16(z))
    rows=active+[r for _,_,_,_,block in bounds for r in block]
    D,N=total(rows)
    margin=sq(N)-100*sq(difference(N,tuple(D*a for a in z)))
    A,T=total(active)
    B,M=total(approx)
    check(B==A and all(a%A==0 for a in M))
    m=tuple(a//A for a in M)
    check(sq(difference(T,M))<=(A*E)**2)
    # At |z_j| in {1,2,3}, distance to the nearer adjacent BF16 word is
    # 2,4,8 ticks respectively. The only nonzero delta points away from zero
    # at |z_j|=1, where the outward spacing is 4 ticks. Ties are excluded.
    for a,b in zip(z,m,strict=True):
        check(abs(a) in (S,2*S,3*S))
        check(b==a or (abs(a)==S and abs(b)==S+1 and a*b>0))
    k=isqrt(sq(z))
    check(k*k==sq(z))
    # Multiply both the vector and scalar lanes of the card by A*S.
    # The width (hi-lo) below is in whole mass units, not normalized units.
    x=[A*(99*a-100*b) for a,b in zip(m,z)]
    time=A*(10*k-99*E)
    pages=[]
    for lo,hi,c,R,block in bounds:
        check(0<=lo<=sum(h for h,_ in block)<=hi)
        check(all(bf16(v) and sq(difference(v,c))<=R*R for _,v in block))
        g=tuple(99*a-100*b for a,b in zip(c,z))
        t=10*k-99*R
        for i,a in enumerate(g):
            x[i]+=lo*a
        time+=lo*t
        pages.append(((g,t),hi-lo))
    check(time>0 and time*time>sq(x))
    return (tuple(x),time),pages,margin

def details():
    """Yield labels, C, page vectors and the signed dense integer margin."""
    rng=random.Random(SEED)
    for d in (64,128):
        for family,count in (("contact",24),("opposed",90),("mixed",90),("aligned",90)):
            for index in range(count):
                if family!="contact" or index%3==0:
                    z=candidate(rng,d)
                data=contact(z,index) if family=="contact" else mixed(z,rng,family,index)
                C,pages,margin=reduce_head(z,*data)
                if family=="contact":
                    check((margin>0)-(margin<0)==1-index%3)
                yield f"{family}/{d:03}/{index:03}",C,pages,margin

def cases():
    for label,C,pages,margin in details():
        yield label,C,pages,margin>=0

if __name__=="__main__":
    print(Counter("below" if m>0 else "equal" if m==0 else "above" for _,_,_,m in details()))
