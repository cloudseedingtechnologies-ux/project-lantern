"""Integer upper bounds on lambda_max of a supplied positive semidefinite Gram.

spectral_cap(G) accepts a full real symmetric integer matrix.
eighth_cap(A) reuses an already computed A=G**8. In that case take the
minimum with trace(G) separately. No NumPy, float, value rows or queries.
"""
from math import isqrt


def _ceilroot(x):
    return 1+isqrt(x-1) if x else 0


def _eighth(x):
    return _ceilroot(_ceilroot(_ceilroot(x)))


def _validate(M):
    n=len(M)
    if any(len(r)!=n or any(type(x) is not int for x in r) for r in M):
        raise ValueError('square integer matrix required')
    if any(r[i]<0 or any(r[j]!=M[j][i] for j in range(i)) for i,r in enumerate(M)):
        raise ValueError('Gram must be symmetric with nonnegative diagonal')


def _square(M):
    """Square using signed vector encoding and one final bias per row."""
    n=len(M)
    if n==0:
        return []
    # Each output entry is a dot product of two rows by symmetry.
    # Cauchy gives an absolute bound by the largest row norm squared.
    bound=max(sum(x*x for x in r) for r in M)
    width=max(1,(bound.bit_length()+8)//8)
    step=8*width
    half=1<<(step-1)
    # The encoded row stores signed coordinates. Its ordinary base digits
    # can carry across lanes until the final bias is applied after summation.
    words=[sum(x<<(j*step) for j,x in enumerate(r)) for r in M]
    bias=sum(half<<(j*step) for j in range(n))
    result=[]
    for r in M:
        total=bias+sum(a*b for a,b in zip(r,words))
        buf=total.to_bytes(n*width,'little')
        result.append([int.from_bytes(buf[j:j+width],'little')-half for j in range(0,n*width,width)])
    return result


def _eighth_cap(A,rounds):
    if not A:
        return 0
    W=[[abs(x) for x in row] for row in A]
    w=list(map(sum,W))
    if not any(w):
        return 0
    row2=[sum(x*x for x in r) for r in A]
    frob2=sum(row2)
    val=min(max(w),sum(r[i] for i,r in enumerate(A)),_ceilroot(frob2))
    # Positive diagonal rescaling on the nonzero rows of |A|.
    for _ in range(rounds):
        z=[sum(a*b for a,b in zip(r,w)) for r in W]
        val=min(val,max((a+b-1)//b for a,b in zip(z,w) if b))
        w=z
    # A block Rayleigh bound. Start with a largest-norm column (A=A^T).
    v=A[max(range(len(A)),key=row2.__getitem__)]
    for _ in range(rounds):
        p=sum(x*x for x in v)
        if not p:
            break
        u=[sum(a*b for a,b in zip(r,v)) for r in A]
        q=sum(a*b for a,b in zip(v,u))
        s=sum(x*x for x in u)
        coupling=p*s-q*q
        residual=p*p*frob2 - 2*p*s + q*q
        beta=_ceilroot(residual)
        root=_ceilroot((q-beta)**2+4*coupling)
        val=min(val,(q+beta+root+2*p-1)//(2*p))
        v=u
    return _eighth(val)


def eighth_cap(A,rounds=2):
    """Bound lambda_max(G) from A=G**8. Caller supplies the exact eighth power."""
    if type(rounds) is not int or rounds<0:
        raise ValueError('nonnegative iteration count required')
    _validate(A)
    return _eighth_cap(A,rounds)


def spectral_cap(G,rounds=2):
    """Bound lambda_max(G), assuming a full positive semidefinite integer Gram."""
    if type(rounds) is not int or rounds<0:
        raise ValueError('nonnegative iteration count required')
    _validate(G)
    trace=sum(r[i] for i,r in enumerate(G))
    if trace==0:
        if any(any(row) for row in G):
            raise ValueError('zero trace inconsistent with nonzero Gram')
        return 0
    A=G
    for _ in range(3):
        A=_square(A)
    return min(trace,_eighth_cap(A,rounds))
