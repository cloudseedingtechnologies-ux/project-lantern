"""Independent A1 numerical reader for the full-decode, scale-one candidate.
Use verify(raw,row,proof) after binding raw BF16 bytes to the wire and request.
The reader imports neither a candidate implementation nor a fixture reference.
"""
from fractions import Fraction as F
from functools import lru_cache
from struct import unpack

T, D = 132, 64
VUNIT = 1 << 133
GUNIT = VUNIT**2
Q = 1 << 1280
H = 1 << 2304
FORM = {'FP64': (11,52), 'FP32': (8,23), 'BF16': (8,7)}


def _test(ok, name):
    if not ok:
        raise ValueError(name)


def _ceil(p,q):
    return -((-p)//q)


@lru_cache(8192)
def _bf(w):
    """Exact value in units of 2^-133."""
    e = (w >> 7) & 255
    _test(e != 255, 'nonfinite input')
    n = w & 127
    if e:
        n = (n+128) << (e-1)
    return -n if w>>15 else n


@lru_cache(8192)
def _exp(g):
    """Return enclosing integers at scale H. Uses alternating Taylor, not Bernoulli."""
    _test(g >= 0,'negative gap')
    if g == 0:
        return H,H
    if g >= 1280*GUNIT:
        # e > 2 entails exp(-gap) < 2^-1280.
        return 0,H//Q
    x = F(g,4096*GUNIT)
    _test(0 < x < 1,'Taylor domain')
    # Terms decrease. Degree 95 is below and degree 96 above.
    term = s = F(1)
    for j in range(1,97):
        term *= -x/j
        s += term
    a = (s-term)*H
    b = s*H
    l,h = a.numerator//a.denominator, _ceil(b.numerator,b.denominator)
    for _ in range(12):
        l,h = l*l//H,_ceil(h*h,H)
    _test(0 < l <= h <= H,'Taylor bracket')
    return l,h


@lru_cache(8192)
def _bits(x,mode):
    """Rational -> requested IEEE encoding, one ties-to-even rounding."""
    ex,fr = FORM[mode]
    bias = (1<<(ex-1))-1
    sign = int(x<0) << (ex+fr)
    if not x:
        return 0
    p,q = abs(x.numerator),x.denominator
    e = p.bit_length()-q.bit_length()
    if p<<max(0,-e) < q<<max(0,e):
        e -= 1
    # Subnormal grid at emin, implicit-bit significand when normal.
    e = max(e,1-bias)
    q <<= max(0,e-fr)
    p <<= max(0,fr-e)
    n,r = divmod(p,q)
    n += (2*r > q or (2*r == q and n%2 == 1))
    code = ((e+bias-1)<<fr)+n
    _test(code < ((1<<ex)-1)<<fr, 'output overflow')
    return sign|code


@lru_cache(8192)
def _d(word):
    e = (word>>52)&2047
    _test(e < 2047,'nonfinite evidence')
    n = word & ((1<<52)-1)
    if e:
        n = (n+(1<<52)) << (e-1)
    return F(-n if word>>63 else n, 1<<1074)


def _words(s,n,mode):
    _test(type(s) is str,'hex type')
    size = {'FP64':8,'FP32':4,'BF16':2}[mode]
    _test(len(s)==2*size*n,'hex length')
    b=bytes.fromhex(s)
    _test(len(b)==size*n,'word length')
    return unpack('<'+str(n)+{8:'Q',4:'I',2:'H'}[size], b)


@lru_cache(16)
def _proof(raw,proof):
    # Decode the physical order from bytes. Never infer the target from a case name.
    words = unpack('<16960H',raw)
    _test(all((w & 0x7f80) != 0x7f80 for w in words), 'nonfinite source')
    q = [(j,_bf(w)) for j,w in enumerate(words[:D]) if _bf(w)]
    scores = [sum(u*_bf(words[D*(i+1)+j]) for j,u in q) for i in range(T)]
    top=max(scores)
    actual=[]
    for s,(g,a,b) in zip(scores,proof,strict=True):
        _test(g==top-s,'gap')
        l,h=_exp(g)
        _test(0 <= a*(H//Q) <= l <= h <= b*(H//Q) <= H,'mass containment')
        actual.append((l,h))
    A=sum(a for g,a,b in proof)
    B=sum(b for g,a,b in proof)
    L=sum(l for l,h in actual)
    U=sum(h for l,h in actual)
    _test(0<A<=B and 0<L<=U,'positive denominator')
    # Bounds on each physical weight. For the independent reference use
    # l_i/U <= w_i <= h_i/L. For the actual value calculation group by sign
    # first and divide the resulting interval by [L,U] at the end.
    lo_mass=hi_mass=center_mass=charge=0
    lo=[0]*D
    hi=[0]*D
    center=[0]*D
    for i,((_,a,b),(l,h)) in enumerate(zip(proof,actual,strict=True)):
        left,right = Q*a//B, min(Q,_ceil(Q*b,A))
        c=a+b
        _test(0<=left<=right<=Q,'weight order')
        _test(left*U<=Q*l and right*L>=Q*h,'weight containment')
        _test(left*(A+B)<=Q*c<=right*(A+B),'center containment')
        # Therefore radius max(center-left/Q,right/Q-center) encloses every
        # legal weight, and the width (right-left)/Q also bounds displacement.
        lo_mass+=left
        hi_mass+=right
        center_mass+=c
        start = D*(T+1+i)
        for j,w in enumerate(words[start:start+D]):
            if not w:
                continue
            v=_bf(w)
            charge += (right-left)*abs(v)
            center[j]+=v*c
            lo[j]+=v*(l if v>=0 else h)
            hi[j]+=v*(h if v>=0 else l)
    _test(lo_mass<=Q<=hi_mass and center_mass==A+B,'normalization')
    vals=tuple(F(v,(A+B)*VUNIT) for v in center)
    targets=tuple((F(a,(U if a>=0 else L)*VUNIT),F(b,(L if b>=0 else U)*VUNIT))
                  for a,b in zip(lo,hi,strict=True))
    return vals,targets,F(charge,Q*VUNIT)


def _far(bounds,points):
    return sum(max(abs(a-p),abs(b-p))**2 for (a,b),p in zip(bounds,points,strict=True)
               if a or b or p)


def _diff(p,q):
    return sum((a-b)**2 for a,b in zip(p,q,strict=True) if a!=b)


def verify(raw, row, proof):
    """Numerical verification only. The caller checks identity and packet decoding."""
    _test(type(raw) is bytes and len(raw)==33920,'source length')
    _test(type(row) is dict and all(k in row for k in ('mode','fallback','ok','budget','y','z','native')),'row fields')
    mode=row['mode']
    _test(type(mode) is str and mode in FORM,'mode')
    _test(type(row['ok']) is bool and type(row['fallback']) is bool,'status')
    _test(isinstance(proof,(list,tuple)) and len(proof)==T and
          all(isinstance(t,(list,tuple)) and len(t)==3 and all(type(x) is int for x in t)
              for t in proof),'proof shape')
    weighted,targets,charge=_proof(raw,tuple(map(tuple,proof)))
    budget=tuple(map(_d,_words(row['budget'],6,'FP64')))
    _test(min(budget)>=0,'negative charge')
    if not row['ok']:
        _test(row['y']==row['z']==row['native']=='','refusal has output')
        return True
    rep,bw,bp,ba,bo,E=budget
    _test(rep==bp==0,'stored full decode')
    _test(bw>=charge and _far(targets,weighted)<=bw*bw,'weight budget')
    ybits=_words(row['y'],D,'FP64')
    zbits=_words(row['z'],D,'FP64')
    native=_words(row['native'],D,mode)
    y=tuple(map(_d,ybits))
    z=tuple(map(_d,zbits))
    _test(ybits==tuple(_bits(t,'FP64') for t in weighted),'nominal RNE')
    _test(native==tuple(_bits(t,mode) for t in weighted),'direct RNE')
    # This candidate canonicalizes an exact-zero input to its final converter.
    _test(native==tuple(_bits(t,mode) for t in y),'final RNE')
    ex,fr=FORM[mode]
    for word,wide,x in zip(native,zbits,z,strict=True):
        _test(word>>(ex+fr)==wide>>63,'native sign preservation')
        e=(word>>fr)&((1<<ex)-1)
        _test(e<(1<<ex)-1,'native nonfinite')
        n=(word&((1<<fr)-1)) + ((1<<fr) if e else 0)
        shift=max(1,e)-((1<<(ex-1))-1)-fr
        _test(F((-n if word>>(ex+fr) else n)<<max(0,shift),1<<max(0,-shift))==x,'native widening')
    _test(_diff(weighted,y)<=ba*ba,'arithmetic charge')
    _test(_diff(y,z)<=bo*bo,'output charge')
    _test(E>=sum(budget[:4]),'pre-output sum')
    _test(_far(targets,y)<=E*E,'proxy containment')
    # The exact relative-error quadratic is separable and convex in the
    # true answer. Each coordinate's maximum on its interval is an endpoint.
    err=sum(max(100*(x-t)**2-t*t for t in ends)
            for x,ends in zip(z,targets,strict=True) if x or any(ends))
    _test(err<=0,'delivered accuracy')
    if not any(z):
        _test(not any(y) and E==0,'false zero')
    else:
        # ||99 y-100 z|| + 99 E <= 10 ||z||. Keep the sign before squaring.
        p=sum((99*a-100*b)**2 for a,b in zip(y,z,strict=True) if a or b)
        b2=(99*E)**2
        delta=100*sum(a*a for a in z if a)-p-b2
        _test(delta>=0 and delta**2>=4*p*b2,'Box-03')
    return True
