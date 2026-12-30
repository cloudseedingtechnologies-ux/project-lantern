"""Exact minimum cost of signed cancellation at nearby unequal keys."""
from bisect import insort
def path(s,A,B,certificate=False):
    """Twice each dynamic cost is C + sum w |x - knot|. Integral data only."""
    n=len(s)
    if not n or len(A)!=n or len(B)!=n-1:raise ValueError('length')
    if min(A)<0 or (B and min(B)<0):raise ValueError('negative')
    # Prefix variables z_i = s_0+...+s_i + h_i. Endpoints z_{-1}=0, z_{n-1}=sum s.
    knots=[[0,2*A[0]]] if A[0] else []
    total=2*A[0]
    prefix=constant=0
    route=[(0,0)]
    for j,x in enumerate(s):
        if j:
            # Infimal convolution with 2 A_j |x| clips slopes to [-2A_j, 2A_j].
            rem=total//2-A[j]
            r=None
            while rem>0:
                a,b=knots[0],knots[-1]
                take=min(a[1],b[1],rem)
                constant+=take*(b[0]-a[0])
                a[1]-=take;b[1]-=take
                total-=2*take;rem-=take
                r=(a[0],b[0])
                if not b[1]:knots.pop()
                if a is not b and not a[1]:knots.pop(0)
            if certificate:route.append(r)
        prefix+=x
        if j+1<n and B[j]:
            insort(knots,[prefix,2*B[j]])
            total+=2*B[j]
    twice=constant+sum(w*abs(prefix-y)for y,w in knots)
    if twice&1:raise ArithmeticError('nonintegral path cost')
    if not certificate:return twice//2
    z=prefix;edges=[]
    for j in range(n-1,0,-1):
        prefix-=s[j]
        if route[j] is not None:
            lo,hi=route[j]
            z=min(hi,max(lo,z))
        edges.append(z-prefix)
    edges.reverse()
    if value(s,A,B,edges)!=twice//2:raise ArithmeticError('flow')
    return twice//2,edges
def value(s,A,B,h):
    u=[0,*h,0]
    return sum(x*abs(t-l+r)for x,t,l,r in zip(A,s,u[:-1],u[1:],strict=True))+sum(b*abs(e)for b,e in zip(B,h,strict=True))
def greedy(s,A,B):
    # One-pass local pairing. Geometric adjacency only, never substitutes two unequal keys.
    rem=list(s)
    total=0
    for i,b in enumerate(B):
        x,y=rem[i],rem[i+1]
        if x*y<0 and A[i]+A[i+1]>b:
            take=min(abs(x),abs(y))
            delta=take if x>0 else -take
            rem[i]-=delta;rem[i+1]+=delta
            total+=take*b
    return total+sum(a*abs(x)for x,a in zip(rem,A,strict=True))
def close(s,A,B,policy):
    if policy=='A':return path(s,A,B)
    if policy=='U':return sum(w*abs(x)for w,x in zip(A,s,strict=True))
    if policy=='G':return greedy(s,A,B)
    if policy=='L':
        # Anchored summation by parts, with a direct option.
        L=sum(w*abs(x)for w,x in zip(A,s,strict=True))
        p=0;c=0
        for x,w in zip(s[:128],B[:128],strict=True):
            p+=x;c+=w*abs(p)
        p=0
        for x,w in zip(reversed(s[129:]),reversed(B[128:]),strict=True):
            p+=x;c+=w*abs(p)
        return min(L,c+A[128]*abs(sum(s)))
    raise ValueError(policy)
