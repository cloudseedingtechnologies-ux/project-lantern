"""Additional arithmetic-only BF16 cases. Never counted in the rc1 grid.
The caller supplies evaluate(QKV_bytes) returning the six ordered observations.
"""
import struct
from fractions import Fraction as F
from hashlib import sha256
from math import factorial, isqrt
from functools import lru_cache


def require(test, why):
    if not test:
        raise ValueError(why)


@lru_cache(None)
def word(x):
    u, = struct.unpack('<I', struct.pack('<f', x))
    require(not (u & 65535) and (u >> 23) & 255 != 255, 'not BF16')
    return u >> 16


def dense(v):
    return tuple(F(v.get(j, 0)) for j in range(64))


def physical(scores, rows, moved):
    # The two huge terms in every score cancel exactly, leaving scores[i].
    # The odd multiplier on the token index is coprime to 132.
    q = {1: 2**89, 31: 1, 62: 2**89}
    buf = [0]*(64*265)
    def put(offset, vec):
        for j, x in vec.items():
            buf[offset + j] = word(x)
    put(0, q)
    for i in range(132):
        k = (37*i+5) % 132 if moved else i
        put(64*(1+k), {1: 2**70, 31: scores[i], 62: -(2**70)})
        put(64*(133+k), rows[i])
    return struct.pack('<16960H', *buf)


@lru_cache(None)
def tail_factor(g):
    # Enclose e independently by its positive series through order 48.
    # For n>=48 the omitted sum is < 1/(48! * 48) by the geometric bound.
    # Raise to an integer power by repeated outward integer multiplication.
    a = sum((F(1, factorial(i)) for i in range(49)), F())
    b = a + F(1, factorial(48)*48)
    d = 1 << 180
    lf, hf = int(d*a), -((-d*b)//1)
    low = high = d
    for _ in range(g):
        low, high = low*lf//d, -((-high*hf)//d)
    return F(d, d+131*high), F(d, d+131*low)


def samples():
    # Every equal-score group has the same vector mean, irrespective of mass.
    mixed = {0: 1, 6: -0.5, 19: 2**-35, 22: -2**-60, 63: -2}
    reflected = {63-j: -x for j, x in mixed.items()}
    specs = [
        ('true-zero', 12, {}, 0, True),
        ('uncertain-zero', 22, {}, 2**95, True),
        ('uniform-mean', 132, mixed, 2**100, False),
        ('signed-reorder', 132, reflected, 2**100, True),
        ('tiny-cancel', 33, {27: 2**-124}, 2**90, True),
        ('four-groups', 33, mixed, 2**88, False),
        ('six-groups', 22, reflected, 2**80, True),
        ('bf16-min', 12, {5: 12*2**-133}, 0, True),
        ('below-bf16', 132, {39: -2**-133}, 0, True),
        ('many-groups', 4, {1: -4, 31: 4, 62: 12}, 2**94, True),
    ]
    all_modes = {'FP64', 'FP32', 'BF16'}
    for name, n, v, big, moved in specs:
        scores = [-7*(i//n) for i in range(132)]
        rows = [{0: big, 23: -big} if i % n == 0 else
                {0: -big, 23: big} if i % n == 1 else
                v if i % n == 2 else {} for i in range(132)]
        want = (set() if name in ('uncertain-zero', 'tiny-cancel') else
                {'FP64', 'FP32'} if name == 'below-bf16' else all_modes)
        yield name, physical(scores, rows, moved), dense(v), (F(1,n),)*2, want
    for name, g, v, want in [
        ('short-gap', 1, mixed, all_modes),
        ('signed-short', 1, reflected, all_modes),
        ('subnormal-bf16', 85, {47: -1}, all_modes),
        ('below-fp32', 22, {32: 2**-133}, {'FP64'}),
        ('tiny-multiaxis', 700, reflected, {'FP64'}),
        ('subnormal-fp64', 740, {5: -1024, 38: 512}, {'FP64'}),
        ('one-quantum', 740, {29: 1.5}, set()),
        ('between-quanta', 740, {51: 1}, set()),
        ('below-fp64', 752, {13: -2}, set()),
        ('cutoff', 1280, {17: 2**100}, set()),
    ]:
        raw = physical([-g]+[0]*131, [v]+[{}]*131, True)
        yield name, raw, dense(v), tail_factor(g), want


def readvec(h, n):
    return tuple(map(F, struct.unpack('<%dd' % n, bytes.fromhex(h))))


def norm2(a):
    return sum((u*u for u in a if u), F())


def representable(v, endpoints, mode):
    # Compare the nearest format vector with the whole scalar segment.
    # Individual coordinate nearest choices minimize squared distance.
    p, floor = {'BF16':(8,-133),'FP32':(24,-149),'FP64':(53,-1074)}[mode]
    def nearest(x):
        u = abs(x)
        e = u.numerator.bit_length()-u.denominator.bit_length()
        e -= int(u < F(2)**e)
        step = F(2)**max(floor, e-p+1)
        n, r = divmod(u,step)
        n += int(2*r>step or 2*r==step and n%2)
        return (-n if x<0 else n)*step
    lo, hi = endpoints
    z = tuple(nearest(x*lo) for x in v)
    require(z==tuple(nearest(x*hi) for x in v), 'rounding unresolved')
    def gap(t):
        return 100*norm2(a-b*t for a,b in zip(z,v)) - t*t*norm2(v)
    if max(gap(lo),gap(hi))<=0:
        return True
    vertex = 100*sum(a*b for a,b in zip(z,v))/(99*norm2(v))
    require(gap(min(hi,max(lo,vertex)))>0,'attainability unresolved')
    return False


def run(evaluate):
    results = []
    counts = {m: 0 for m in ['FP64','FP32','BF16']}
    worst = F()
    feasible_declines = []
    excluded = 0
    for name, raw, direction, factor, want in samples():
        rows = list(evaluate(raw))
        require(len(rows)==6, name+' count')
        mask = []
        for b, row in enumerate(rows):
            mode = ('FP64','FP32','BF16')[b//2]
            tag = name+' '+mode+' '+str(b)
            require(row['mode']==mode and row['fallback'] is (b%2==0),tag+' ordering')
            mask.append('A' if row['ok'] else 'R')
            legal = representable(direction,factor,mode)
            if not legal:
                excluded += 1
            if not row['ok']:
                if legal:
                    feasible_declines.append(dict(case=name,mode=mode,fallback=row['fallback']))
                require(mode not in want and not row['z'] and not row['native'],tag+' refusal')
                continue
            require(legal,tag+' grid')
            counts[mode] += 1
            y, z, terms = [readvec(row[k], n) for k,n in [('y',64),('z',64),('budget',6)]]
            native = bytes.fromhex(row['native'])
            if mode=='BF16':
                native = b''.join(b'\0\0'+native[k:k+2] for k in range(0,len(native),2))
            if mode!='FP64':
                native = struct.pack('<64d', *struct.unpack('<64f',native))
            require(native.hex()==row['z'],tag+' native words')
            E = terms[5]
            require(min(terms)>=0 and sum(terms[:4])<=E,tag+' component charges')
            require(norm2(a-b for a,b in zip(y,z))<=terms[4]**2,tag+' output')
            a = norm2(99*u-100*v for u,v in zip(y,z))
            b2 = (99*E)**2
            rem = 100*norm2(z)-a-b2
            require(rem>=0 and rem**2>=4*a*b2,tag+' Box-03')
            # Convex squared-error comparisons require just the endpoints.
            for scalar in factor:
                truth = [u*scalar for u in direction]
                dist = norm2(u-v for u,v in zip(z,truth))
                t2 = norm2(truth)
                require(100*dist<=t2,tag+' accuracy')
                require(norm2(u-v for u,v in zip(y,truth))<=E**2,tag+' proxy')
                if t2:
                    worst = max(worst,dist/t2)
                else:
                    require(E==norm2(y)==norm2(z)==0,tag+' exact zero')
        results.append(dict(case=name,raw_sha256=sha256(raw).hexdigest(),decisions=''.join(mask)))
    ceiling = isqrt(worst*10**18 // 1)
    if ceiling*ceiling < worst*10**18:
        ceiling += 1
    return dict(scope='additional arithmetic only, excluded from main scores',fixtures=len(results),
                calls=6*len(results),accepted_by_mode=counts,
                worst_nonzero_error_ppb=ceiling,format_excluded=excluded,
                feasible_declines=feasible_declines,cases=results)
