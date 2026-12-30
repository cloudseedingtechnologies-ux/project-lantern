"""Small exact checks on the streaming arguments. Python standard library only."""
from itertools import combinations,product
from math import isqrt
from fractions import Fraction as F
from random import Random
from bisect import bisect_left
import json

U = 1<<133
SEED = 120132
# Nonnegative finite BF16 values up to 1 in minimum subnormal units.
GRID = list(range(128)) + [m<<e for e in range(127) for m in range(128,256) if m<<e <= U]


def require(b,s):
    if not b:raise ValueError(s)


def norm2(v):
    return sum(x*x for x in v)


def nearest(n,N):
    # Return a signed integer in units of 2^-133. Decimal display never decides.
    t=abs(n)*U
    j=bisect_left(GRID,(t+N-1)//N)
    c=min(range(max(0,j-1),min(len(GRID),j+1)),key=lambda i:(abs(GRID[i]*N-t),i%2))
    return GRID[c] if n>=0 else -GRID[c]


def feasible(v,N):
    return 100*sum((x*U-nearest(x,N)*N)**2 for x in v)<=norm2(v)*U**2


def signed(N,d):
    m=N//2
    states=list(product(range(-m,m+1),repeat=d))
    checks=0
    for j,k in combinations(states,2):
        # Lexicographic order fixes the first differing coordinate.
        r=next(i for i in range(d) if j[i]!=k[i])
        if j[r]>-m:
            q=[-x for x in j];q[r]+=1
        elif k[r]<m:
            q=[-x for x in k];q[r]-=1
        else:
            q=[-x for x in j];q[r]=0
        require(max(map(abs,q))<=N-m,'shared signed suffix')
        v=[a+b for a,b in zip(j,q)]
        w=[a+b for a,b in zip(k,q)]
        require(v[r] and w[r] and feasible(v,N) and feasible(w,N),'feasibility')
        # Cauchy bounds (||v||+||w||)^2 by 2*(||v||^2+||w||^2).
        require(50*norm2([a-b for a,b in zip(v,w)])>norm2(v)+norm2(w),'disjoint balls')
        checks+=1
    return checks


def all_positive(N):
    # Positive scalar alphabet {21/32, 1}. The last layer can expose output labels directly.
    total=0
    for j in range(N):
        k=(924*N+484*j)//(5*N)
        upper=min(N,N*(5*k-756)//396)
        require(j<=upper<=N,'reachable count')
        if upper<N:
            require(k<231 and 5*k*N<=924*N+484*j<5*(k+1)*N,'floor')
            require(36*(21*N+11*upper)<=5*k*N<36*(21*N+11*(upper+1)),'BF16 limit')
        total+=N-upper
    # Smallest W in [0,N] that can reach the summed potential.
    lo,hi=0,N
    while lo+1<hi:
        m=(lo+hi)//2
        if m*(2*N+1-m)//2>=total:hi=m
        else:lo=m
    return total,hi


def transition_checks():
    # Enumerate every deterministic map to two states at each layer, merging equal
    # reachable count sets. The free clock is allowed to change the map at each step.
    def endpoints(bitsets):
        return [((x&-x).bit_length()-1,x.bit_length()-1) for x in bitsets if x]
    def potential(t,bitsets):
        e=endpoints(bitsets)
        return sum(t-max(u for l,u in e if l<=j) for j in range(t))
    def fit(t,bitsets):
        return all(36*(21*t+11*u)<=5*((924*t+484*l)//(5*t))*t for l,u in endpoints(bitsets))
    cells={(1,0)}
    visits=0;last={}
    for t in range(7):
        dest=set()
        for pair in cells:
            earlier=potential(t,pair)
            for mask in range(16):
                parts=[0,0]
                for i,v in enumerate(pair):
                    for x in (0,1):parts[(mask>>(2*i+x))&1]|=v<<x
                require(potential(t+1,parts)-earlier<=min(2,t+1),'growth bound')
                dest.add(tuple(parts));visits+=1
        cells=dest
        passing=sum(fit(t+1,v) for v in cells)
        if passing:require(all_positive(t+1)[1]<=2,'false width bound')
        last[t+1]=dict(reachable_count_sets=len(cells),feasible_terminal_sets=passing)
    return dict(transition_checks=visits,layers=last)


def q(y,pivot,N):
    return 100*sum((v-N*(pivot if j==0 else 3 if j==1 else 0))**2 for j,v in enumerate(y))-norm2(y)


def meet(N,left,right):
    d=len(left);m=N//(80*d)
    delta=max(abs(a-b) for a,b in zip(left,right))
    i=next(k for k,(a,b) in enumerate(zip(left,right)) if abs(a-b)==delta)
    if left[i]>right[i]:left,right=right,left
    # Reorder axes so that the first is the largest difference. Axis 2 is arbitrary.
    axes=[i]+[k for k in range(d) if k!=i]
    J,K=([v[k] for k in axes] for v in (left,right))
    require(d>=2 and 4<=delta<=4*m and all(0<=v<=4*m and v%4==0 for v in J+K),'coordinates')
    mid=[(a+b)//2 for a,b in zip(J,K)]
    disc=1719*N*N-198**2*norm2(mid[2:])
    require(0<disc<42**2*N*N,'real intersection')
    c0=(9*N+1)//2
    c1=(600*N+isqrt(disc)+99)//198
    require((198*c1-600*N-99)**2<=disc<=(198*c1-600*N+99)**2,'round radical')
    suffix=[c0-mid[0],c1-mid[1]]+[0]*(d-2)
    require(min(suffix)>=0 and max(suffix)<=5*(N-m),'nonnegative realizability')
    x,y=([a+b for a,b in zip(z,suffix)] for z in (J,K))
    for z in (x,y):
        require(8*N<2*z[0]<10*N and 5*N<2*z[1]<7*N and
                all(0<=2*a<N for a in z[2:]),'other BF16 coordinates')
    require(q(x,4,N)<0<q(x,5,N) and q(y,5,N)<0<q(y,4,N),'exclusive words')
    return delta


def positive_nonzero():
    # All pairs in seven small finite cubes, followed by extremes with d=64.
    total=0
    for d,N in [(2,320),(2,321),(3,480),(3,481),(3,960),(4,640),(4,641)]:
        m=N//(80*d)
        for j,k in combinations(product(range(0,4*m+1,4),repeat=d),2):
            meet(N,j,k)
            total+=1
    rng=Random(SEED);large=0
    for d,N in [(64,65535),(64,65536),(64,2**256+1),(7,1010000000000000000047)]:
        m=N//(80*d)
        for j in range(128):
            left=[4*rng.randint(0,m) for i in range(d)]
            right=[4*rng.randint(0,m) for i in range(d)]
            if j==0:left=[0]*d;right=[4*m]*d
            if j==1:left=[0]*d;right=[4]*d
            if j==2:left=[4*m]*d;right=[4*(m-1)]*d
            meet(N,left,right)
            large+=1
    require(F(91*3,8)>F(42*5,8)+F(99,20)+F(99*25,64*20),'strict separation')
    return dict(exhaustive_pairs=total,larger_pairs=large,seed=SEED)


def report():
    require(not feasible([1],2**134) and feasible([1],2**130),'underflow control')
    require(feasible([0],2**134) and not feasible([-1],2**134),'zero control')
    require(len(GRID)==0x3f81 and GRID[-1]==U,'grid')
    signed_pairs=sum(signed(n,d) for d in range(1,4) for n in range(2,7))
    c=F(1152-5*184+5*sum(1152-5*k for k in range(185,231)),484*396)
    require(c==F(26567,191664)>F(361,2662),'staircase integral')
    for t in [1,2,4,7,10,64,121,484,65536]:
        p,_=all_positive(t)
        require(p>=c*t*t,'discrete staircase')
    return dict(signed_distinctions=signed_pairs,positive_nonzero=positive_nonzero(),
        example_65536=dict(signed_64_bits=(65537**64-1).bit_length(),
        nonnegative_contact_64_bits=(13**64-1).bit_length(),
        strong_scalar_positive_width=all_positive(65536)[1],
        strong_scalar_positive_potential=all_positive(65536)[0]),
        strong_scalar_constant=str(c),transitions=transition_checks(),
        one_over_2pow134='infeasible',one_over_2pow130='feasible',
        minimum_anchor_mass_widths={str(n):(n<<120).bit_length() for n in [1024,65536,2**20,2**32,2**64]})
if __name__=='__main__':print(json.dumps(report(),sort_keys=True,indent=2))
