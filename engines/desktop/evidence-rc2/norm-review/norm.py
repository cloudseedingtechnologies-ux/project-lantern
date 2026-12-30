"""Static arithmetic controls for the CPU norm and final comparison.
No native code is loaded, linked, compiled or executed. Standard library only.
Run python3 -IBS norm.py BUILD5.zip ABSENT_OUTPUT_DIRECTORY
"""
import hashlib, json, os, sys
from fractions import Fraction as F
from pathlib import Path
from zipfile import ZipFile

ZIP = '8eea433ccb50058707c926f0caf407773152554623e68b6525f7800ee5391a3b'
HEADERS = {
    'src/feature_e_build5_engine.hpp':'4af53063dd77244cbdbc53d13ae0e073a899ba51360d9556b26a496e90b3d997',
    'src/feature_e_build5_wire_bridge.hpp':'a29d49f5887d7dc179ab4a7b7bbc64637f0eda24dbccb41d84d1644e9cf50e7f',
    'src/lantern_v72_2_build5.hpp':'535d304c5a83f5ed38c344e485fb39a0111014b247247ba24a067c665400b044',
}
def require(test, msg):
    if not test:
        raise ValueError(msg)
def sha(b):
    return hashlib.sha256(b).hexdigest()
def pin(p):
    require(sha(p.read_bytes()) == ZIP, 'Build 5 archive identity')
    with ZipFile(p) as z:
        for name, expected in HEADERS.items():
            data = z.read(name)
            require(sha(data) == expected, name)
            if name.endswith('_engine.hpp'):
                lines = data.decode().splitlines()
    for n, s in [(376,'double lo = (n_s_lo * r1) * r2;'),
                 (1095,'norm2_bounds_64_b5(z_deliv, z_lo, z_hi);'),
                 (1112,'const double lhs = mul_up_nonneg_b5(11.0, E_total);'),
                 (1124,'const bool ok = (11.0 * E_total <= z_lo);')]:
        require(lines[n-1].strip() == s, 'moved arithmetic site')
def p2(i):
    return F(2)**i
U, ETA, MIN, MAX = p2(-53), p2(-1074), p2(-1022), p2(1024)-p2(971)
def expo(x):
    require(x > 0, 'positive exponent input')
    j = x.numerator.bit_length() - x.denominator.bit_length()
    return j - int(x < p2(j))
def spacing(x):
    return p2(max(-1074, expo(x)-52)) if x else ETA
def rn(x):
    d = spacing(abs(x))
    t = round(F(x)/d)*d   # exact nearest, ties to even using Fraction
    require(abs(t) <= MAX, 'finite controls only')
    return t
def step(x, direction):
    require(x >= 0 and direction in (-1,1), 'step')
    if not x:
        return ETA if direction > 0 else F(0)
    gap = spacing(x)
    if direction < 0 and x > MIN and x == p2(expo(x)):
        gap /= 2
    return x+direction*gap
def mul(x,y,d):
    return step(rn(x*y),d) if x and y else F(0)
def add(x,y,d):
    if not x or not y:
        return x+y
    q = rn(x+y)
    b = rn(q-x)
    r = rn(rn(x-rn(q-b))+rn(y-b))
    require(q+r == x+y, 'TwoSum remainder')
    return step(q,d) if d*r > 0 else q
def half(i):
    return i//2 if i >= 0 else -((-i)//2)
def root(x,d):
    # Exact RNE of each operation in the normalized Newton loop and its guard.
    e = expo(x)
    i = e//2
    s = x*p2(-2*i)
    require(1 <= s < 4, 'normalized radicand')
    a = rn(s+1)/2
    for _ in range(8):
        a = rn(a+rn(s/a))/2
    q = a*p2(i)
    j = half(e)
    b = x*p2(-2*j)
    for _ in range(4):
        r = q*p2(-j)
        if d*(rn(r*r)-b) < 0 or d*(mul(r,r,-d)-b) < 0:
            q = step(q,d)
        else:
            break
    require(d*(q*q-x) >= 0, 'square root guard')
    return q
def norm(v):
    require(1 <= len(v) <= 64 and all(rn(x) == x for x in v), 'binary64 vector')
    m = max(map(abs,v))
    if not m:
        return F(0), F(0), F(0)
    e = expo(m)
    j = half(e)
    t = e-j
    result = []
    for d in (-1,1):
        b = F(0)
        for x in v:
            a = rn(rn(abs(x)*p2(-j))*p2(-t))
            b = add(b,mul(a,a,d),d)
        n = root(b,d)
        if d == -1:
            first = rn(n*p2(j))
            last = rn(first*p2(t))
            lower = max(m,last)
            # Alternative modeled repair. No source code changes.
            conservative = max(m,step(last,-1) if last <= MIN and last*p2(-t) > first else last)
            result.append(lower)
        else:
            last = mul(mul(n,p2(j),d),p2(t),d)
            result.append(last if last >= lower else step(lower,1))
    return result[0],result[1],conservative
def bound():
    # For s in [1,4), prove 4 adjacent steps suffice after 8 iterations.
    beta = F(1,4)+F(5,4)*U
    trace = [str(beta)]
    for _ in range(8):
        require(0 <= beta < F(1,3), 'Newton domain')
        b = U+(1+U)*(beta*beta+U)/(2*(1-beta))
        beta = -((-b)//p2(-128))*p2(-128)  # round the bound upwards
        require(beta >= b, 'proof rounding')
        trace.append(str(beta))
    require(beta < F(151,100)*U and 2*beta < 4*U, 'four correction steps')
    return trace
def compute():
    vals = []
    examples = [(1,1,1),(10,4),(11,),(12,),(12,4),(6,8),(1,)*64]
    for x in examples:
        v = tuple(k*ETA for k in x)
        lo,hi,fix = norm(v)
        n = sum(k*k for k in x)
        padded = mul(F(11),ETA,1)
        raw = rn(11*ETA)
        require(hi*hi >= n*ETA**2 and fix*fix <= n*ETA**2, 'directed interval')
        require((lo-ETA/2)**2 <= n*ETA**2, 'overshoot limit')
        require(padded > lo or n >= 121, 'default gate')
        vals.append(dict(components_eta='64 ones' if len(x)==64 else list(x), norm_squared_eta2=n,
            lower_eta=int(lo/ETA), upper_eta=int(hi/ETA), restored_lower_eta=int(fix/ETA),
            claimed_lower_valid=lo**2 <= n*ETA**2, charge_eta=1, exact_11E_condition=n>=121,
            default_accept=padded<=lo, bit4_removed_accept=raw<=lo))
    require(vals[0]['lower_eta']==2 and not vals[0]['claimed_lower_valid'],'three minima')
    require(vals[1]['lower_eta']==11 and vals[1]['bit4_removed_accept'] and
            not vals[1]['default_accept'], 'alternate gate control')
    require(not vals[2]['default_accept'] and vals[2]['exact_11E_condition'] and
            vals[3]['default_accept'],'equality and positive controls')
    r = F(47,512)
    require(r*r*116<=1 and r/(1-r)>F(1,10), 'legitimate charge and excessive relative error')
    # Exact target (1-r)z, valid bound E = eta from a single pre-output term.
    counter = dict(pre_and_final_eta=[10,4], true_scale=str(1-r), true_error_squared_eta2=str(116*r*r),
                   actual_relative_error=str(r/(1-r)), full_budget_eta=1, default_lhs_eta=12,
                   bit4_removed_lhs_eta=11, exact_squared_lhs_eta2=121, exact_squared_norm_eta2=116)
    # Ordinary-scale ablation example with no subnormal norm issue.
    E = rn(F(1,11))
    L, H, _ = norm((F(1),))
    require(L==1 and 11*E==1+p2(-55) and rn(11*E)==L and mul(F(11),E,1)>L,
            'ordinary scale 11E')
    excess = E/(1-E)-F(1,10)
    require(excess==F(1,327534518354217890),'exact relative excess')
    normal = dict(pre_and_final=[1], E=str(E), target=str(1-E), exact_11E=str(11*E),
                  exact_relative_error=str(E/(1-E)), excess=str(excess),
                  bit4_removed_accept=True, default_accept=False)
    # Positive overflow of the lower restoration, with an exactly modeled scaled lower root.
    # Five components of 2^1023. The lower scaled square-sum equals the 5-term fold below.
    b=F(0)
    for _ in range(5):
        b=add(b,mul(F(1),F(1),-1),-1)
    pre_scale = root(b,-1)*p2(1023)
    require(pre_scale>=p2(1024) and pre_scale**2<=5*p2(2046), 'overflow guard')
    # Scaling in both directions, downscaling tiny terms, and representation cutovers.
    vectors = [(p2(e),p2(e),p2(e)) for e in (-1074,-1073,-1050,-1023,-1022,-1021,-1,0,1,900,1023)]
    vectors.extend([(p2(1023),ETA),(1+U*2,ETA),(MIN-ETA,ETA),(MIN-ETA,p2(-1048)),(0,)*64])
    for v in vectors:
        a,b,c=norm(v)
        sq=sum(x*x for x in v)
        require(max(a-ETA/2,0)**2<=sq<=b*b and c*c<=sq,'scaled control')
    # Compare using integers only, independently of the rational norm trace.
    # nearest rounding of sqrt(n) to the eta lattice is exact for these small n.
    # Distance from a half integer is at least 1/(4*(2*64+2)), far above the
    # model's small normal rounding errors. This sweep is an abstract lattice test.
    from math import isqrt
    grid=unsafe=legacy=0
    for n in range(1,4097):
        f=isqrt(n)
        L=f+int(4*n>(2*f+1)**2)
        for e in range(1,7):
            grid+=1
            unsafe+=int(11*e+1<=L and 121*e*e>n)
            legacy+=int(11*e<=L and 121*e*e>n)
    require(unsafe==0 and legacy>0,'abstract lattice')
    proof=bound()
    return dict(scope='Static CPU source review and exact synthetic arithmetic. No candidate executed.',
                archive_sha256=ZIP,header_sha256=HEADERS,eta='2^-1074',u='2^-53',
                newton_upper_bounds=proof,newton_last_bound_over_u=str(F(proof[-1])/U),
                controls=vals, other_scaled_controls=len(vectors), abstract_lattice_pairs=grid,
                lattice_default_unsafe=unsafe,lattice_bit4_removed_unsafe=legacy,
                ablation_only_certificate_example=counter, normal_ablation=normal,
                positive_overflow_control="5 components of 2^1023, rescaled lower overflows", native_calls=0)
def main():
    if len(sys.argv)!=3:
        raise SystemExit('usage: python3 -IBS norm.py BUILD5.zip ABSENT_OUTPUT_DIRECTORY')
    os.umask(0o077)
    p,out=map(Path,sys.argv[1:])
    pin(p)
    record=compute()
    out.mkdir(mode=0o700)
    b=(json.dumps(record,sort_keys=True,indent=2)+'\n').encode()
    path=out/'norm.json'
    with path.open('xb') as f:
        f.write(b)
    require(path.read_bytes()==b,'write verification')
    print('norm.json',sha(b))
if __name__=='__main__':
    main()
