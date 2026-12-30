"""Exact rational certificates and synthetic edge checks. No data or generator imports."""
from fractions import Fraction as F
from math import comb, factorial, prod
from pathlib import Path
import ast, math
from hashlib import sha256
import json

H = F(1,10)
U = F(1,1 << 133)
Q = 1 << 344
NROWS = 2048
TOL = F(118,10**11)


def need(test, name):
    if not test:
        raise ArithmeticError(name)


def up(x, digits=16):
    """Upward-rounded decimal text for positive exact rational results."""
    scale = 10**digits
    n = -((-x*scale)//1)
    return f'{n//scale}.{n%scale:0{digits}d}'


def q344():
    tail = F(4**17,factorial(17))/(1-F(4,18))
    upper = sum(F(4**j,factorial(j)) for j in range(17))+tail
    need(upper < 55 and 1/(1-F(63,512)) < 2, 'exponential constants')
    need(F(55*4**161,factorial(161)) < F(1,1<<440), 'Q440 Horner remainder')
    low,high = -(1+3*55),58*55
    shift,rad = F(low+high,2),F(high-low,2)
    eps = rad/(Q+shift)
    need((shift,rad)==(1512,1678), 'rescaling')
    # For a successful nonzero nearest target, ||y|| >= U/(1+eta).
    rho = 2*(1+H)*eps/U
    yes = (1+H)*rho+2*eps*(1+rho)/(1-eps)
    need(yes < F(1,1<<199), 'positive margin')
    # Two branches for a failed proposal. If the small test succeeds, the
    # exclusion follows immediately; otherwise we have a norm lower bound.
    split = F(1,8)
    close = (2+H)*2*(1+split)*eps/U
    need(close < F(1,1<<198), 'negative margin')
    denom = U*(1-eps)-4*eps
    need(denom>0, 'subnormal norm lower bound')
    far = (2+H)*4*eps/denom
    need(far < split-H, 'negative far branch')
    need(yes < F(1,1<<196) and close < F(1,1<<195), 'requested bounds')
    maxnorm = U/(H-F(1,256))
    need(128*NROWS*(1+H)*maxnorm < 1-H, 'no equality at threshold')
    return dict(shift=int(shift), radius=int(rad), yes_power=199, exclude_power=198,
                yes_bound_over_margin=up(yes*(1<<199)),
                exclude_bound_over_margin=up(close*(1<<198)),
                far_bound_times_2pow197=up(far*(1<<197)),
                equality_max_target_in_subnormals=up(maxnorm/U))


def polynomial_gate():
    A = NROWS*TOL
    B = 256*A
    eps = 55*TOL
    need(TOL < F(1,55) and 2*eps<1, 'all mass lower endpoints positive')
    # Case 1. Any symmetric box centered sufficiently close, clipping allowed.
    def clipped(m):
        r = B/m
        need(2*r<1, 'clipped numerator norm')
        return (F(1,256)+128*55*NROWS*U/m+2*r+2*eps+2*eps*(1+r)/(1-eps))/(1-2*r)
    need(clipped(F(1,70)) < H, 'generic box')
    # Case 2. Exact center from positive common weights.
    c = F(1,256)+F(257,256)*eps/(1-eps)
    shift = 128*NROWS*(55+2*TOL)*U
    threshold = B+((1+H)*B+shift)/(H-c)
    def physical(m):
        need(m>2*B, 'physical numerator norm')
        return (c*(m-B)+B+shift)/(m-2*B)
    need(threshold < F(1,129) and physical(F(1,129)) < H, 'positive center')
    return dict(tolerance=str(TOL), mass_radius=str(A), vector_radius=str(B),
                clipped_1_over_55=up(clipped(F(1,55))), clipped_1_over_70=up(clipped(F(1,70))),
                physical_1_over_55=up(physical(F(1,55))), physical_1_over_129=up(physical(F(1,129))),
                sufficient_physical_norm=up(threshold))


def poly_value(coeff,x):
    y = 0
    for c in reversed(coeff):
        y = y*x+c
    return y


def witness():
    # Exact Taylor-to-Chebyshev projection in x=t/2048.
    n, m, bits = 32,16,36
    tail = F(55*4**(n+1),factorial(n+1))
    dropped = F(0)
    cheb = [F(0)]*(m+1)
    for k in range(n+1):
        for j in range(k+1):
            u = F((1<<k)*comb(k,j),factorial(k))
            degree = abs(k-2*j)
            if degree <= m:
                cheb[degree] += u
            else:
                dropped += u
    basis = [[1],[0,1]]
    for k in range(2,m+1):
        p = [0]+[2*x for x in basis[-1]]
        for i,x in enumerate(basis[-2]):
            p[i] -= x
        basis.append(p)
    mon = [sum(cheb[k]*basis[k][j] for k in range(j,m+1)) for j in range(m+1)]
    q = [round(a*(1<<bits)) for a in mon]
    round_error = sum(abs(a-F(b,1<<bits)) for a,b in zip(mon,q,strict=True))
    need(round_error <= F(m+1,1<<(bits+1)), 'coefficient rounding')
    need(dropped+tail+F(m+1,1<<(bits+1)) < TOL, 'continuum bound')
    # Recompute Taylor and dyadic polynomial on all grid points by integer Horner.
    taylor = [512**(n-k)*(factorial(n)//factorial(k)) for k in range(n+1)]
    scaled = [q[k]*2048**(m-k) for k in range(m+1)]
    d1,d2 = 512**n*factorial(n),(1<<bits)*2048**m
    gap,tick = max((abs(d1*poly_value(scaled,t)-d2*poly_value(taylor,t)),t)
                   for t in range(-2048,2049))
    grid = F(gap,d1*d2)+tail
    need(grid <= dropped+tail+round_error < TOL, 'grid check')
    # A signed Lagrange functional on a symmetric subset annihilates degree <=15.
    pos = (3,6,9,11,13,14,15,16)
    nodes = sorted({0,*pos,*(-x for x in pos)})
    weights = [F(1,prod(s-v for v in nodes if v!=s)) for s in nodes]
    for k in range(17):
        need(sum(c*s**k for c,s in zip(weights,nodes,strict=True)) == (k==16), 'Lagrange')
    lower = F(1,4**16*factorial(16))/sum(map(abs,weights))
    need(lower > TOL, 'degree fifteen obstruction')
    return dict(monomial_coefficients_q36=q, variable='x=t/2048', terms=len(q),
                taylor_chebyshev_upper=up(dropped+tail,22), continuum_upper=up(dropped+tail+round_error,22),
                grid_upper=up(grid,22), grid_points=4097, max_taylor_gap_tick=tick,
                degree15_lower_exact=str(lower), degree15_nodes=[128*s for s in nodes])


def weights():
    # Only the split table constructor and readers. No study initialization.
    path = Path(__file__).resolve().parent.parent/'study/rom.py'
    src = path.read_bytes()
    module = ast.parse(src)
    keep = ('enc','dec','floor_exp','common','common_read')
    module.body = [f for f in module.body if isinstance(f,ast.FunctionDef) and f.name in keep]
    ns = dict(math=math, need=need, BITS=344)
    exec(compile(module,'rom_subset.py','exec'),ns)
    read = ns['common_read']
    buf = ns['common']()
    need(len(buf)==129*44, 'split table bytes')
    # Degree-160 Taylor in a single exact common denominator. Apart from
    # the truncation order this evaluation shares no directed Horner steps.
    m = 160
    denominator = 512**m*factorial(m+1)
    coeff = [512**(m-i)*(factorial(m+1)//factorial(i)) for i in range(m+1)]
    remainder = 55*4**(m+1)*512**m
    max_gap = 0
    for t in range(-2048,2049):
        a,b = divmod(t,64)
        h = read(buf,'high',a)*read(buf,'low',b)//Q
        s = poly_value(coeff,t)
        r = remainder if t else 0
        l,u = s-r,s+r
        need(h*denominator <= Q*l <= Q*u <= (h+58)*denominator,'original table bound')
        need((Q-166)*u <= h*denominator and
             (h+58)*denominator <= (Q+3190)*l,'rescaled table bound')
        max_gap = max(max_gap,Q*u-h*denominator)
    return dict(checked=4097, max_upper_gap_q344=up(F(max_gap,denominator)),
                split_sha256=sha256(buf).hexdigest(), rom_sha256=sha256(src).hexdigest())


def edges():
    # Actual kernels at their arithmetic boundary, unmetered. No draw imported.
    root = Path(__file__).resolve().parent.parent
    ns = {}
    sources = {}
    for name in ('input/old/numeric.py','study/fast.py'):
        blob = (root/name).read_bytes()
        sources[name] = sha256(blob).hexdigest()
        exec(compile(blob,name,'exec'),ns)
    def trial(name,d,n,a,b,expected,nonzero=True):
        box = [(d-a,d+a),(n-b,n+b)]+[(0,0)]*3
        words,ok = ns['rectangle_wide'](box)
        need((words,ok) == ns['rectangle'](box), 'ordinary and wide gates disagree')
        excluded = ns['exclude'](box,words,nonzero)
        need((words[0],ok,excluded)==expected and not any(words[1:]),name)
        return dict(case=name, first_word=words[0], yes=ok, excluded=excluded)
    d = NROWS*Q
    tick = 128*d//(1<<133)
    checks = [
        trial('verified_zero',d,0,0,0,(0,True,False),False),
        trial('half_ulp',d,tick//2,0,0,(0,False,True)),
        trial('negative_half_ulp',d,-tick//2,0,0,(0,False,True)),
        trial('one_and_half',d,3*tick//2,0,0,(2,False,True)),
        trial('one_ulp',d,tick,0,0,(1,True,False)),
        trial('abstract_inclusive_boundary',11*d,10*tick,0,0,(1,True,False)),
        trial('unit_clip',d,128*d+128,1,128,(16256,True,False)),
        trial('verified_zero_uncertain_interval',d,0,0,1,(0,False,False),False),
    ]
    for name,eta,expected in (('positive_margin',H-F(1,1<<199),(1,True,False)),
                              ('negative_margin',H+F(1,1<<198),(1,False,True))):
        factor = (1+eta).numerator
        d = (64*Q//factor)*factor
        n = (128*d*U)/(1+eta)
        need(n.denominator==1, 'test box normalization')
        checks.append(trial(name,d,int(n),29*NROWS,29*NROWS*128,expected))
    return dict(source_sha256=sources, synthetic_boxes=checks)


if __name__ == '__main__':
    print(json.dumps(dict(q344=q344(), polynomial=polynomial_gate(),
                          witness=witness(), edges=edges(), weights=weights()), sort_keys=True, indent=2))
