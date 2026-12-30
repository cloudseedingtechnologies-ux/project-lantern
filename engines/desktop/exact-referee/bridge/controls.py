"""Offline, CPU, exact rational controls on a few expressions in V72.3.
Usage: python3 -IBS controls.py PATH_TO_ORIGINAL_ZIP NEW_DIR
No candidate source imported or run. No real data. No native delivery claim.
"""
from fractions import Fraction as F
from hashlib import sha256
from pathlib import Path
import json, os, re, sys, zipfile

def require(ok):
    if not ok:
        raise ValueError('check failed')

def digest(b):
    return sha256(b).hexdigest()

pins = {
    'gpu_v72_3/lantern_v72_3_gpu.cu':'d88cb24daf2d13e2aa6cab8ef7607140c6e1ac888e408b53c4b60d680bd834f7',
    'lean_proofs/LanternBuild5Soundness.lean':'8ff86fe723412ca4aabb13d0163d2254a30d3027a1b1861aecc7784418d76bda',
    'lean_proofs/lean4_verify.log':'5ec2311f8c828ca4ec7bc23480c24b9f68f8ac64c27168a7b64c8e3e935d28cb'
}
zip_pin = '66f3a5f21b064d6cbe625d168780ca2d866acc7fc9ce5328732d0c122c235e90'
require(len(sys.argv)==3)
os.umask(0o077)
p = Path(sys.argv[1])
out = Path(sys.argv[2])
require(not out.exists() and not out.is_symlink())
require(digest(p.read_bytes()) == zip_pin)
with zipfile.ZipFile(p) as z:
    lines = z.read('SHA256SUMS').decode().splitlines()
    actual = {n:digest(z.read(n)) for n in z.namelist() if n != 'SHA256SUMS'}
    require(len(lines) == len(actual) == len(z.infolist()) - 1 == 96)
    require(actual == {s[66:]:s[:64] for s in lines})
    require(all(actual[k] == v for k,v in pins.items()))
    lean = z.read('lean_proofs/LanternBuild5Soundness.lean').decode()
    log  = z.read('lean_proofs/lean4_verify.log').decode()
    names = re.findall(r'^#print axioms (\w+)$', lean, re.M)
    require(len(set(names)) == len(names) == 10)
    require([line.split("'")[1].split('.')[-1] for line in log.splitlines()] == names)
    require('sorryAx' not in log and 'hmean : absInt (pageResidualSum xs) ≤ n_delta' in lean)

def pow2(e):
    return F(2)**e

def rounded(x, form='d', up=False):
    """Nearest-even, or toward +infinity for nonnegative inputs. Finite controls only."""
    x = F(x)
    if not x:
        return F(0)
    if x < 0:
        require(not up)
        return -rounded(-x,form)
    n, emin = {'d': (53,-1022), 'f':(24,-126), 'bf':(8,-126)}[form]
    e = x.numerator.bit_length() - x.denominator.bit_length()
    if pow2(e) > x:
        e -= 1
    gap = pow2(max(e,emin) - n + 1)
    q = x / gap
    return (-(-q // 1) if up else round(q))*gap

def seq(xs):
    s = F(0)
    for x in xs:
        s = rounded(s+x)
    return s

def page(xs):
    require(len(xs) == 128 and all(rounded(x,'bf') == x for x in xs))
    c = rounded(seq(xs)/128,'f')
    exact = sum(xs,F(0))/128 - c
    md = seq(rounded(x-c) for x in xs)/128
    require(md == 0)
    reported = rounded(rounded(F(1,10**36)), 'f', True)
    # Equal logits with four additional zero-valued hot rows
    p = rounded(F(1,132))
    ref = seq(rounded(p*x) for x in [0]*4 + xs)
    y = sum(xs,F(0))/132
    return dict(stored_c=c, reported_delta=reported, mean_residual=exact,
                mean_bound_valid=abs(exact)<=reported, host_reference=ref, true_target=y)

s = pow2(-54)
bad = page([1,s,-1]+[0]*125)
require(not bad['mean_bound_valid'] and bad['stored_c'] == 0)
require(bad['mean_residual']==pow2(-61) and bad['reported_delta'] < pow2(-119))
require(bad['true_target']==s/132 and bad['host_reference']==0)
require(128*bad['reported_delta'] < s)  # C2 idealized w_i = l_i = u_i = a = 1
ok = page([1,-1]+[0]*126)
require(ok['mean_bound_valid'] and ok['true_target']==ok['host_reference']==0)

def check_z(y,ref,z):
    err = abs(z-ref)
    ratio = rounded(err/ref) if ref>0 else err
    approx = ratio <= rounded(rounded(F(1,10))+rounded(F(1,10**12)))
    exact = 10*abs(z-y) <= abs(y)
    return dict(true_y=y, reference=ref, hypothetical_z=z, comparison_accepts=approx, exact_accepts=exact)

votes = [check_z(bad['true_target'],0,0), check_z(0,0,F(1,16)),
         check_z(0,0,0), check_z(10,10,11), check_z(10,10,12)]
require([(v['comparison_accepts'],v['exact_accepts']) for v in votes] ==
        [(True,False),(True,False),(True,True),(True,True),(False,False)])

def key_page(m):
    # K = [m, 255, ..., 255]. Both endpoint codes exact.
    require(rounded(m,'bf')==m and rounded(255,'bf')==255)
    kstep = rounded(rounded(rounded(255-m)/255),'f')
    require(kstep==1 and rounded(rounded(255-m)/kstep)==255)
    kmax_hat = rounded(m+255*kstep)
    maxeps = abs(255-kmax_hat)
    require(maxeps==0)
    return dict(min=m, max=255, code=255, step=kstep, reported_k_eps=maxeps,
                exact_abs_error=abs(255-(m+255*kstep)))

miss=key_page(-pow2(-60))
baseline=key_page(0)
require(miss['exact_abs_error']==pow2(-60) and baseline['exact_abs_error']==0)

def norm(fmt,m,a,shifts):
    require(rounded(a,fmt)==a and rounded(m,fmt)==m)
    sm,sa = m,a
    for e in shifts:
        sm,sa = rounded(sm*pow2(e),fmt), rounded(sa*pow2(e),fmt)
    require(sa==0 and sm*pow2(-sum(shifts))==m and rounded(sm**2,fmt)==sm**2)
    # m is a power of two, so square, sqrt, zero additions and reverse shifts are exact.
    hi = sm*pow2(-sum(shifts))
    require(hi**2 < m**2+a**2)
    return dict(format=fmt, max=m, small=a, shifts=shifts, small_after=sa, 
                reported_norm_hi=hi, exact_squared_deficit_power_of_two=2*(a.numerator.bit_length()-a.denominator.bit_length()))

require(rounded(pow2(-133),'bf')==pow2(-133))
norms=[norm('f',pow2(41),pow2(-133),[-40]),norm('d',pow2(2),pow2(-1074),[-1,-1])]
report = json.dumps(dict(zip_sha256=zip_pin, member_hashes=pins, producer_log_names=names,
    lean_replayed=False, native_calls=0, C2=[bad,ok], hypothetical_checks=votes,
    key=[miss,baseline], norms=norms), default=str, indent=2, sort_keys=True)+'\n'
out.mkdir(mode=0o700)
d = out/'controls.json'
with d.open('xb') as fp:
    fp.write(report.encode())
    fp.flush()
    os.fsync(fp.fileno())
require(d.read_bytes()==report.encode())

