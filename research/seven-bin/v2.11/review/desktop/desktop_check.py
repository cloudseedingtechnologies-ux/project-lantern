#!/usr/bin/env python3
"""Independent Desktop audit. Python 3.10+ stdlib; treats both pinned ZIPs as data.
python3 -IBS desktop_check.py BASE.zip NEAREST.zip > receipt.json
"""
import csv
import gzip
import hashlib
import io
import json
import math
import random
import re
import sys
import zipfile
from collections import Counter, defaultdict
from functools import cache
from pathlib import Path

BASE = '9278478ac23ab8bd925c0e158ba48dfff38aff83c8ad3992bc34c61e635494ce'
NEW = '6be98285213d214ecbf307c23925cf3f952dee192bf6a6e95cef729f46efec4c'
UNIT = 1 << 133
W = 1 << 216
PPQ = 10**15


def check(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def open_zip(data, pin, prefix=''):
    check(digest(data) == pin, 'archive digest')
    z = zipfile.ZipFile(io.BytesIO(data))
    check(len(z.namelist()) == len(set(z.namelist())), 'duplicate archive name')
    return lambda path: z.read(prefix + path)


def index(rows, key):
    result = {}
    for r in rows:
        k = key(r)
        check(k not in result, ('duplicate record', k))
        result[k] = r
    return result


def ceil_ratio(a, b):
    return -((-a) // b)


def exponential_grid():
    # A single small positive exponential. The tail after j=21 is less
    # than twice term 22 since every following ratio is < 1/2.
    den = math.factorial(22) * 256**22
    num = sum(den // (math.factorial(i)*256**i) for i in range(22))
    lo, hi = num*W // den, ceil_ratio((num+2)*W, den)
    table = {0: (W, W)}
    for t in range(1, 769):
        a, b = table[t-1]
        a, b = a*lo // W, ceil_ratio(b*hi, W)
        table[t] = a, b
        table[-t] = W*W // b, ceil_ratio(W*W, a)
    check(all(0 < a <= b and b-a <= 10**6 for a,b in table.values()), 'exp widths')
    return table


EXP = exponential_grid()


def grid(code):
    """Numerical value in multiples of the smallest positive BF16."""
    e, f = divmod(code & 32767, 128)
    check(0 <= code <= 65535 and e < 255, 'nonfinite BF16 or malformed word')
    q = ((128+f) << (e-1)) if e else f
    return -q if code & 32768 else q


def parse_hex(text, n=64):
    check(len(text) == n*4 and re.fullmatch('[a-f0-9]+', text), 'hex length or format')
    return [grid(int(text[i:i+4],16)) for i in range(0, len(text), 4)]


def round_bf(a, b, strict=False):
    """a/b in [-1,1]. Select the binade then divide by the local spacing."""
    check(0 <= abs(a) <= b and b > 0, 'rounding domain')
    mag = abs(a)*UNIT
    shift = max(0, (mag//b).bit_length()-8)
    d = b << shift
    mantissa, rem = divmod(mag, d)
    check(not strict or 2*rem != d, 'midpoint')
    if 2*rem > d or (2*rem == d and mantissa % 2):
        mantissa += 1
    code = mantissa + 128*shift  # Also handles exponent carry and subnormals.
    return code | (32768 if a < 0 and code else 0)


def format_words(codes):
    return ''.join(f'{code:04x}' for code in codes)


def sample_rows(seed, family, transfer, count):
    # Match the published PRNG consumption, even for values later replaced.
    rng = random.Random(seed)
    def signed(width, n):
        return tuple(rng.randint(-width, width) for _ in range(n))
    def negate(t):
        return tuple(-u for u in t)
    result = []
    for i in range(count):
        xyz, b = signed(8, 3), [0]*61
        if transfer:
            for j in rng.sample(range(61), 4):
                b[j] = rng.choice((-1, 1))
        elif i < 61:
            b[i] = rng.choice((-4, 4))
        elif i < 64:
            xyz = tuple(8*int(k == i) for k in range(61,64))
        else:
            for _ in range(rng.randint(1,4)):
                j = rng.randrange(61)
                b[j] += rng.choice((-1,1))
        v = signed(16, 64)
        if family == 'coherent':
            v = tuple(q + 5*(-1)**k for k,q in enumerate(signed(9,64)))
        if transfer and i in (1,3):
            xyz, b = map(negate, result[-1][:2])
        if family == 'paired' and i % 2:
            v = negate(result[-1][2])
            if i >= (4 if transfer else 64):
                xyz = tuple(max(-8, min(8, x+rng.choice((-1,0,0,1)))) for x in result[-1][0])
                if not transfer:
                    j = i % 64
                    v = v[:j] + (min(16, v[j]+1),) + v[j+1:]
        check(max(map(abs,v)) <= 16, 'value bound')
        result.append((xyz,tuple(b),v))
    return result


def questions(offset, n, gains=(0,1,2,4,8,16)):
    r = random.Random(2209400+offset*1000+n)
    queries = []
    for draw in range(6):
        axes = [1,1,2]
        r.shuffle(axes)
        direction = [v*r.choice((-1,1)) for v in axes]
        d = tuple(r.randint(-4,4) for _ in range(61))
        for T in (1,2):
            for g in gains:
                queries.append((draw,T,g,tuple(T*x for x in direction),d))
    return queries


def original_inputs(source):
    init, alt, blocks = [], hashlib.sha256(), {}
    for i, family in enumerate(('coherent','signed','paired')):
        rows = sample_rows(22091+i, family, False, 512)
        calls = []
        for n in (64,128,256,512):
            calls.append(questions(i,n))
            blocks['initial',family,n] = rows[:n], [1]*n, calls[-1]
        init.append((rows,calls))
        rows = sample_rows(923371+i, family, True, 512)
        alt.update(repr(rows).encode())
        for mode in ('plain','two_cell'):
            for n in (128,512):
                calls = questions(9+i,n)
                mass = [1]*n
                if mode == 'two_cell':
                    mass[:2] = [256,256]
                blocks[mode,family,n] = rows[:n], mass, calls
                for q in calls:
                    alt.update(repr(q).encode())
    initial = digest(json.dumps(init, separators=(',',':')).encode())
    check(initial == json.loads(source('fixtures.json'))['latent_inputs_sha256'], 'initial stream')
    check(alt.hexdigest() == json.loads(source('observations/transfer.json'))['latent_sha256'], 'transfer stream')
    return blocks, {'initial':initial, 'transfer':alt.hexdigest()}


def load_poly(raw):
    # Direct evaluation of the Q32 specification at x/32, scaled by 32^6.
    lookup = {}
    for p in json.loads(raw)['polynomials']:
        degree = p['degree']
        if degree in (4,6):
            for x in range(-64, 65):
                lookup[p['radius'],degree,x] = sum(c*x**j*32**(6-j)
                    for j,c in enumerate(p['coefficients_Q32']))
    return lookup


@cache
def correction(u):
    a,b = EXP[4*u]
    x = (a << 20)//W
    check(x == (b << 20)//W, 'axis atom unresolved')
    return x - (1 << 20) - (u << 14)


def prepare(rows, masses):
    check(sum(masses) <= 1024 and min(masses) > 0, 'mass bound')
    return [(a,[(j,v) for j,v in enumerate(b) if v],v,m)
            for (a,b,v),m in zip(rows,masses,strict=True)]


def reference(prepared, query, poly):
    _,T,g,u,d = query
    gd = [g*z for z in d]
    totals = defaultdict(lambda: [0]*64)
    weights = Counter()
    prop = [0]*64
    mass_sum = 0
    scalar = []
    for (x,y,z), features, v, m in prepared:
        p = x*u[0]+y*u[1]+z*u[2]
        t = sum(gd[i]*b for i,b in features)
        tick = p*8+t
        check(abs(tick) <= 768, 'score domain')
        weights[tick] += m
        accumulator = totals[tick]
        h = sum(abs(b)*correction(gd[i] if b > 0 else -gd[i]) for i,b in features)
        if any(abs(b) == 4 for i,b in features):
            h *= 2
        q = m*(poly[T,6,p]*2**23 + poly[T,4,p]*(t*2**15+h))
        check(q > 0, 'nonpositive proposal weight')
        mass_sum += q
        scalar.append((tick,q))
        for j, value in enumerate(v):
            accumulator[j] += value*m
            prop[j] += value*q
    old = format_words(round_bf(value,16*mass_sum) for value in prop)
    target = Target(weights,totals)
    target.scalar = scalar
    target.data = prepared
    return target, old


@cache
def monomials(xyz, degree):
    x,y,z = xyz
    return tuple(x**i*y**j*z**k for i in range(degree+1)
                 for j in range(degree+1-i) for k in range(degree+1-i-j))


@cache
def taylor30(t):
    denom = 256**30*math.factorial(30)
    return (sum(t**j*(denom//(256**j*math.factorial(j))) for j in range(31)) << 85)//denom


def validate_fit(data, scalar, packet, result, old, actual_sign):
    # Evaluate the proof from raw rows in generator order. The pairs are
    # consecutive by construction. Orient each by increasing value vector.
    ids,coeffs = packet
    check(len(ids)==len(coeffs)==len(set(ids))<=len(data)//2 and
          all(type(k) is int and 0<=k<6489 for k in ids) and
          all(type(c) is int and 0<abs(c)<2**62 for c in coeffs),'invalid fit')
    check(result['bits']==max(abs(c).bit_length() for c in coeffs),'coefficient width')
    core = []
    axis = defaultdict(list)
    for k,c in zip(ids,coeffs):
        if k < 84:
            core.append((k,c))
        else:
            power,term = divmod(k-84,183)
            axis[term].append((power,c))
    denominator = price = fit_total = 0
    center,raw,rest = [0]*64,[0]*64,[0]*64
    for l in range(0,len(data),2):
        pair_index = sorted((l,l+1),key=lambda i:data[i][2])
        i,j = pair_index
        delta = [a+b for a,b in zip(data[i][2],data[j][2])]
        check(sum(map(abs,delta))<=1, 'pair identity')
        residual = []
        for k in pair_index:
            xyz,b,v,m = data[k]
            t,q = scalar[k]
            p = m*taylor30(t)
            denominator += p
            d6,d4 = monomials(xyz,6),monomials(xyz,4)
            fitted = sum(d6[a]*c for a,c in core)
            for a,x in b:
                secondary = a+(61 if x>0 else 122)
                weight = 8 if abs(x)==4 else abs(x)
                fitted += x*sum(d4[h]*c for h,c in axis[a])
                fitted += weight*sum(d4[h]*c for h,c in axis[secondary])
            fit_total += abs(fitted)*m
            f = q + ((m*fitted)<<35)
            residual.append(p-f)
            for a,u in enumerate(v):
                center[a] += u*f
                raw[a] += u*p
        c = residual[0]-residual[1]
        price += abs(c)
        for a,u in enumerate(delta):
            center[a] += u*residual[1]
            rest[a] += c*data[i][2][a]
    check(fit_total*16 < 2**127,'packed fit overflow')
    check(all(x==y+z and abs(z)<=16*price for x,y,z in zip(raw,center,rest)),'moment identity')
    eps = sum(r[3] for r in data)*3206557
    rad = 16*(price+eps)
    check(rad==result['charge'] and denominator>eps,'charged radius')
    # Scale each residual by the true positive denominator. Bound the
    # coefficient from denominator uncertainty separately for each lane.
    def risk(values):
        lo=hi=0
        for x,v in zip(center,values,strict=True):
            d=abs(x*UNIT - 16*denominator*v)
            uncertainty = rad*UNIT+16*eps*abs(v)
            lo+=max(0,d-uncertainty)**2
            hi+=(d+uncertainty)**2
        return lo,hi
    nlo,nhi=risk([0]*64)
    elo,ehi=risk(parse_hex(old))
    if actual_sign=='PASS':
        check(100*ehi<=nlo and result['hex']==old,'uncertified retention')
    else:
        check(100*elo>nhi and 40000*risk(parse_hex(result['hex']))[1]<=nlo,'uncertified correction')
        for j,x in enumerate(center):
            word=int(result['hex'][4*j:4*j+4],16)
            for den in (16*(denominator-eps),16*(denominator+eps)):
                for num in (x-rad,x+rad):
                    check(round_bf(num,den,True)==word,'certificate straddles cell')


class Target:
    """Center M/(16L). Omitted mass R in [0,D] changes each coordinate
    by at most 2D/L, since both the center and the omitted mean are in [-1,1]."""
    def __init__(self, weights, totals):
        self.weights, self.totals = weights, totals
        L = sum(n*EXP[t][0] for t,n in weights.items())
        D = sum(n*(EXP[t][1]-EXP[t][0]) for t,n in weights.items())
        self.center = [sum(vals[j]*EXP[t][0] for t,vals in totals.items()) for j in range(64)]
        self.den = 16*L
        self.rad = 32*D if any(any(vec) for vec in totals.values()) else 0
        self.norm = self.loss([0]*64)
        check(self.norm[0] > 0 or self.norm[1] == 0, 'inconclusive target norm')

    def loss(self, values):
        # Prefix-only input minimizes over all real suffixes.
        lo = hi = 0
        for j,v in enumerate(values):
            diff = abs(self.center[j]*UNIT - self.den*v)
            lo += max(0,diff - self.rad*UNIT)**2
            hi += (diff + self.rad*UNIT)**2
        return lo, hi

    def nearest(self):
        codes = []
        for x in self.center:
            a, b = max(-self.den,x-self.rad), min(self.den,x+self.rad)
            c = round_bf(a,self.den,True)
            check(c == round_bf(b,self.den,True), 'possible rounding boundary')
            codes.append(c)
        return format_words(codes)

    def classify(self, values, factor=100):
        x,y = self.loss(values)
        low, high = self.norm
        if factor*y <= low:
            return 'PASS'
        if factor*x > high:
            return 'MISS'
        raise ValueError('unresolved loss bound')

    def ppq(self, values):
        lo, hi = self.loss(values)
        a, b = self.norm
        check(a > 0, 'undefined relative error at zero')
        lower = math.isqrt(lo * PPQ**2 // b)
        upper = math.isqrt(hi * PPQ**2 // a)
        if upper**2*a < hi*PPQ**2:
            upper += 1
        check(0 <= upper-lower <= 1, 'wide interval')
        return [lower,upper]


def tie_exclusion(target, candidate, optimum):
    """Rule out a BF16 tie to Desktop 1.0 on 1644. A tail lane can move
    only if its second-best cost fits the total available excess."""
    excess = target.loss(candidate)[1] - target.loss(optimum)[0]
    check(excess > 0, 'no finite slack')
    free = []
    def lane_loss(j, v):
        x = abs(target.center[j]*UNIT - target.den*v)
        return max(0,x-target.rad*UNIT)**2, (x+target.rad*UNIT)**2
    for j in range(8,64):
        v = optimum[j]
        bits = round_bf(abs(v),UNIT)
        adjacent = [grid(bits+1),grid(bits-1) if bits else -1]
        if v < 0:
            adjacent = [-q for q in adjacent]
        alt = min(lane_loss(j,a)[0] for a in adjacent)
        if alt - lane_loss(j,v)[1] <= excess:
            free.append(j)
    # Necessary homogeneous equations at distinct ticks. A full column
    # rank modulo 65537 implies full column rank over Q, excluding a tie.
    fixed = [j for j in range(64) if j not in free]
    matrix = []
    for t,vec in target.totals.items():
        last = sum((optimum[j]-candidate[j])*vec[j] for j in fixed)
        matrix.append([target.weights[t]]+[vec[j] for j in free]+[last])
    mod = 65537
    rank = 0
    for j in range(len(matrix[0])):
        k = next((k for k in range(rank,len(matrix)) if matrix[k][j] % mod),None)
        check(k is not None, 'rank unresolved')
        matrix[k], matrix[rank] = matrix[rank], matrix[k]
        pivot = matrix[rank]
        inv = pow(pivot[j], -1, mod)
        for k in range(rank+1,len(matrix)):
            factor = (matrix[k][j]*inv) % mod
            matrix[k] = [(a-factor*b) % mod for a,b in zip(matrix[k],pivot,strict=True)]
        rank += 1
    return dict(modulus=mod, rank=rank, distinct_ticks=len(matrix), free_tail_indices=free)


def compare_miss(key,line,t,old,decision,evidence):
    expb, base, supplement, trials, first, result, pfx = [table.pop(key) for table in evidence]
    check(all(int(r[name]) == line for r,name in (
        (expb,'receipt_line'),(base,'line'),(supplement,'line'),(result,'line'),(pfx,'line'))), 'line identity')
    check(re.fullmatch('[a-f0-9]{32}\\.\\.\\.', expb['new_bf16_hex']) and
          expb['old_bf16_hex'] == old[:32]+'...', 'prefix shape or original mismatch')
    prefix = expb['new_bf16_hex'][:32]
    check(prefix == supplement['observed_prefix_8'] == base['cobalt_observed_8']
          == pfx['observed_prefix_hex'], 'observed prefix')
    baseline = decision['hex']
    check(old == base['original_64'] and baseline == base['desktop_64'] ==
          supplement['base_64'] == trials['base'], 'baseline identity')
    check(trials['identity'] == decision['id'] == supplement['id'] == base['desktop_id'], 'trial identity')
    nearest = t.nearest()
    check(nearest == trials['hex'] == supplement['optimal_64'] == pfx['nearest_64'], 'optimal words')
    check(trials['status'] == 'proved', 'trial status')
    ids, coeff = trials['packet']
    check(len(ids)==len(set(ids))==len(coeff)==int(supplement['optimal_terms'])<=key[2]//2
          and all(type(x) is int and 0<=x<6489 for x in ids)
          and all(type(x) is int and 0<abs(x)<2**62 for x in coeff), 'support or coefficient limits')
    width = max(abs(x).bit_length() for x in first['packet'][1])
    rejected = first['status'] == 'wide coefficient'
    check(rejected == (width > 62), 'first trial width')
    if not rejected:
        check(first['hex'] == nearest, 'first trial words')
    validate_fit(t.data,t.scalar,trials['packet'],trials,old,'MISS')
    if not rejected:
        validate_fit(t.data,t.scalar,first['packet'],first,old,'MISS')
    bn, nn = parse_hex(baseline), parse_hex(nearest)
    ob = parse_hex(prefix,8)
    opt = ob+nn[8:]
    check(t.classify(nn,40000)==t.classify(bn,40000)=='PASS', 'replacement bound')
    values = {'original':parse_hex(old), 'v10':bn, 'v11':nn, 'best_real':ob, 'best_finite':opt,
              'prefix_v10_tail':ob+bn[8:], 'reconstructed':parse_hex(base['cobalt_rebuilt_64'])}
    check(values['reconstructed'][:8] == ob, 'rebuilt prefix')
    intervals = {k:t.ppq(v) for k,v in values.items()}
    for field,name,name2 in [('original','old',None), ('v10','desktop','desktop_ppq'),
                             ('v11','bf16_floor','nearest_64_ppq'), ('best_real','prefix_only','real_best_ppq'),
                             ('best_finite','best_completion','finite_best_ppq')]:
        check(intervals[field] == result[name] and (not name2 or intervals[field] == pfx[name2]), ('ppq',line,field))
    check(intervals['prefix_v10_tail'] == pfx['observed_prefix_with_desktop_tail_ppq'], 'hybrid ppq')
    for col,field in [('optimal','v11'),('best_completion','best_finite')]:
        check([int(supplement[col+'_'+end+'_ppq']) for end in ('lower','upper')] ==
              intervals[field], 'matched interval')
    check(int(supplement['base_upper_ppq']) == intervals['v10'][1], 'matched base upper')
    for col,field in [('desktop','v10'),('original','original'),('cobalt_rebuilt','reconstructed')]:
        check([int(base[col+'_'+end+'_ppq']) for end in ('lo','hi')] == intervals[field], 'base intervals')
    check(intervals['v11'][1] < intervals['v10'][0] < intervals['v10'][1] <
          intervals['reconstructed'][0], 'improvements')
    check(sum(x!=y for x,y in zip(nn,ob)) > 0, 'prefix already optimal')
    out = dict(line=line,key=key,relative_ppq=intervals,terms=len(ids),trial1_width_rejected=rejected,
               nearest_lanes_changed_from_v10=sum(x!=y for x,y in zip(nn,bn)),
               prefix_differences=sum(x!=y for x,y in zip(nn,ob)),
               finite_v11_margin_lower_ppq=intervals['best_finite'][0]-intervals['v11'][1])
    for label in ('v10','v11'):
        for domain in ('finite','real'):
            lo,hi = intervals['best_'+domain]
            x,y = intervals[label]
            check(y < lo or x > hi, 'unresolved strict comparison')
            out[label+'_beats_'+domain] = y < lo
    if line == 1644:
        check(intervals['prefix_v10_tail'][1] < intervals['v10'][0], '1644 counterexample')
        out['v10_no_finite_tie'] = tie_exclusion(t,bn,opt)
    return out


def run_original(source, expb, b, n, poly):
    blocks, fingerprints = original_inputs(source)
    direction = index(enumerate(map(json.loads,source('observations/directional.jsonl').splitlines()),1),
                      lambda pair:tuple(pair[1][:6]))
    decisions = index((r for r in map(json.loads,gzip.decompress(b('integration/run/decisions.jsonl.gz')).splitlines())
                       if r['panel']=='first' and r['key'][0] in ('initial','plain','two_cell')), lambda r:tuple(r['key']))
    def table(data, size):
        return index(csv.DictReader(io.StringIO(data.decode())),lambda r:(r['batch'],r['family'],
                        *(int(r[c]) for c in (size,'draw','T','gain'))))
    def keyed(rows):
        return index(rows,lambda r:tuple(r['key']))
    evidence = [keyed(expb),table(b('reports/matched50.csv'),'rows'),table(n('matched.csv'),'n'),
                keyed(json.loads(n('trial02/records.json'))['attempts']),
                keyed(json.loads(n('trial01/records.json'))['attempts']),
                keyed(json.loads(n('prefix_bounds.json'))['rows']),
                keyed(json.loads(n('prefixcheck/results.json'))['cases'])]
    check(len(direction)==len(decisions)==1728 and all(len(t)==50 for t in evidence), 'record counts')
    retained, misses = [], []
    fingerprints_seen = set()
    for h,(rows,m,queries) in blocks.items():
        prepared = prepare(rows,m)
        ident = digest(repr(sorted(zip(rows,m))).encode())
        for query in queries:
            key = h+query[:3]
            line,r = direction.pop(key)
            d = decisions.pop(key)
            t,old = reference(prepared,query,poly)
            fingerprints_seen.add((ident,query[3],tuple(query[2]*x for x in query[4])))
            check(old == r[6]['d64'][-1] == d['old_hex'], ('D64',line,key))
            state = t.classify(parse_hex(old))
            check(state == d['original'], ('original status',line))
            if state == 'PASS':
                check(old == d['hex'], 'retention')
                retained.append((t.ppq(parse_hex(old))[1],line))
            else:
                misses.append(compare_miss(key,line,t,old,d,evidence))
    check(not direction and not decisions and not any(evidence), 'unjoined rows')
    misses.sort(key=lambda r:r['line'])
    s = dict(fixture_digests=fingerprints, queries=len(retained)+len(misses),effective_inputs=len(fingerprints_seen),
             kept=len(retained),strict_misses=len(misses),nearest_coordinates=64*len(misses),
             worst_kept_upper_ppq=max(retained)[0],trial1_wide_rejections=sum(r['trial1_width_rejected'] for r in misses),
             peak_terms=max(r['terms'] for r in misses),minimum_finite_margin_lower_ppq_and_line=
             min((r['finite_v11_margin_lower_ppq'],r['line']) for r in misses))
    for label in ('v10','v11'):
        s[label+'_worst_replacement_upper_ppq'] = max(r['relative_ppq'][label][1] for r in misses)
        for domain in ('finite','real'):
            field = label+'_beats_'+domain
            s[field] = sum(r[field] for r in misses)
            s[field+'_exceptions'] = [r['line'] for r in misses if not r[field]]
    check(s['v10_beats_finite_exceptions']==[1644] and s['v11_beats_finite']==50 and
          s['v10_beats_real_exceptions']==s['v11_beats_real_exceptions']==[1644,1674], 'comparison counts')
    return s,misses


def load_sources(base_file, nearest_file):
    base = open_zip(Path(base_file).read_bytes(),BASE,'Lantern-Desktop-Pair-Sums-v1.0.0/')
    new = open_zip(Path(nearest_file).read_bytes(),NEW,'Lantern-Nearest-BF16-v1.1.0/')
    v23 = open_zip(base('drive/Lantern_v2_3_Portable.zip'),
                  '517854cda026c60eaeae7759dc7abd9dcda7eed0b1f08b1d23e346099bbd3e17')
    v22 = open_zip(v23('Lantern_v2_2_Portable.zip'),
                  '41502b9258dbbf490832f2218cce6c3e2f3b286b08c5fc404fd68269c107435d')
    v24 = open_zip(base('drive/Lantern_V2_4_OrderIndep_50Miss_And_TrueE2E_2026-12-28.zip'),
                  'f667cf1afaafcf05ad0ebe806512869f6cfbb7959bcc3104e8a14b7d09f984ac')
    expb = json.loads(v24('v24_experiments/expB_50_strict_misses_replacement.json'))['records']
    return v22, expb, base, new, load_poly(v22('poly.json'))


def followup_inputs():
    for j in range(24):
        n = 128 << (j//8)
        mode = (j//2) % 4
        seed = 7131800+j
        rows = sample_rows(seed, 'paired', mode in (1,3), n)
        m = [1]*n
        if mode == 1:
            m[:2] = [128,128]
        if mode in (2,3):
            rng = random.Random(771302+j)
            for k in rng.sample(range(n), 1 if mode==2 else 12):
                m[k] = rng.randint(2,5)
        yield j,seed,n,mode,rows,m


def strip_identity(item):
    return {k:v for k,v in item.items() if k not in ('key','id')}


def run_fresh(n, poly):
    raw = gzip.decompress(n('fresh/calls.jsonl.gz'))
    check(digest(raw) == '9ff2b0f9b4750caee825571cf13f5089da92dc8952ef657d0eba18f6a7c84745', 'fresh inputs')
    calls = iter(map(json.loads,raw.splitlines()))
    scores = index(json.loads(n('fresh_scores.json'))['rows'],lambda r:tuple(r['key']))
    unique, all_ids, record, changes = set(), set(), [], Counter()
    for j,seed,count,mode,rows,masses in followup_inputs():
        paired = {}
        ident = digest(repr(sorted(zip(rows,masses))).encode())
        queries = questions(478011+j,count,(16,))
        for kind in ('original','permuted'):
            order = list(range(count))
            if kind == 'permuted':
                random.Random(914502+j).shuffle(order)
            data = prepare([rows[i] for i in order],[masses[i] for i in order])
            doc = next(calls)
            check(doc['stream']==[kind,seed,count], 'fresh stream')
            wideproof = index(doc['base_proof'],lambda p:p[0])
            for q,a,b,p in zip(queries,doc['outputs'],doc['baseline'],doc['proof'],strict=True):
                key = [kind,seed,count,*q[:3]]
                check(a['key']==b['key']==key and a['id']==b['id']==p[0] and p[0] not in all_ids,
                      'fresh key or ID')
                all_ids.add(p[0])
                fields = (doc['meta'],strip_identity(a),strip_identity(b),p[1:],wideproof.pop(p[0], [None])[1:])
                t,old = reference(data,q,poly)
                check(old==a['old_hex']==b['old_hex'],'fresh D64')
                state = t.classify(parse_hex(old))
                check(state==a['original']==b['original'],'fresh sign')
                change = state == 'MISS'
                action = 'replaced' if change else 'kept'
                check(action==a['status'],'fresh action')
                nearest = t.nearest()
                if change:
                    check(nearest == a['hex'] and b['hex']!=old and a['hex']!=old, 'fresh nearest')
                    check(t.classify(parse_hex(a['hex']),40000)==t.classify(parse_hex(b['hex']),40000)
                          =='PASS', 'fresh correction limit')
                else:
                    check(old==a['hex']==b['hex'],'fresh retention')
                before,v11,wide = [t.ppq(parse_hex(s)) for s in (old,a['hex'],b['hex'])]
                check(not change or v11[1]<wide[0], 'fresh strict improvement')
                summary = dict(key=key[1:],regime=mode,old_ppq=before,v11_ppq=v11,wide_ppq=wide,action=action)
                if kind == 'original':
                    validate_fit(data,t.scalar,p[1],a,old,state)
                    unique.add((ident,q[3],tuple(q[2]*x for x in q[4])))
                    grade = scores.pop(tuple(key))
                    check(grade['old_ppq']==before and grade['regime']==mode and
                          grade['old']==('FAIL' if change else 'PASS'), 'fresh grade original')
                    for method,label,result in (('wide',b,wide),('project',a,v11)):
                        r = grade[method]
                        check(r['action']==action and [r['lower'],r['upper']]==result
                              and r['nearest']==(label['hex']==nearest),'fresh grade')
                    paired[tuple(key[1:])] = fields,summary
                    record.append(summary)
                    changes[mode] += int(change)
                else:
                    check(paired.pop(tuple(key[1:]))==(fields,summary),'fresh order mismatch')
            check(not wideproof, 'unconsumed wide proof')
        check(not paired, 'unmatched order')
    check(not scores and next(calls,None) is None and len(unique)==len(record)==288
          and len(all_ids)==576, 'fresh coverage')
    changed = [r for r in record if r['action']=='replaced']
    check(len(changed)==100,'fresh replacement count')
    return dict(queries=len(record),distinct_inputs=len(unique),both_orders_recomputed=len(record),
                presentations=len(all_ids),strict_misses=len(changed),kept=len(record)-len(changed),
                nearer_than_wide=sum(r['v11_ppq'][1]<r['wide_ppq'][0] for r in changed),
                corrected_by_regime=[changes[i] for i in range(4)],nearest_coordinates=64*len(changed),
                worst_replacement_upper_ppq=max(r['v11_ppq'][1] for r in changed),
                worst_wide_replacement_upper_ppq=max(r['wide_ppq'][1] for r in changed),
                withheld=0),record,unique


def run_reuse(n,poly,fresh):
    raw = gzip.decompress(n('reuse_pass/records.jsonl.gz'))
    check(digest(raw)=='8a1c71cdcb354f446a80ce1ac7c01e7f80569bbb72874094a460d7e15df7eaa3','reuse inputs')
    grades = index(json.loads(n('reuse_grades.json'))['cases'],lambda row:tuple(row[0]))
    distinct,changes,kept,calls = set(),[],0,0
    outputs = map(json.loads,raw.splitlines())
    for (j,seed,count,mode,rows,masses),doc in zip(followup_inputs(),outputs,strict=True):
        data = prepare(rows,masses)
        ident = digest(repr(sorted(zip(rows,masses))).encode())
        queries = questions(611710+j,count)
        head = ['reuse',seed,count]
        check(doc['head']==head,'reuse identity')
        physical = [(*row,m) for row,m in zip(rows,masses,strict=True)]
        canon = [[head+list(q[:3]),q[3],q[4]] for q in queries]
        check(digest(json.dumps([physical,canon],separators=(',',':')).encode())==doc['commit'],'reuse input digest')
        for q,(key,before,sign,after) in zip(queries,doc['rows'],strict=True):
            calls += 1
            distinct.add((ident,q[3],tuple(q[2]*x for x in q[4])))
            t,old = reference(data,q,poly)
            check(key==head+list(q[:3]) and before==old and sign==t.classify(parse_hex(old)),'reuse D64')
            if sign == 'PASS':
                check(after==old,'reuse retention')
                kept += 1
            else:
                check(after==t.nearest() and t.classify(parse_hex(after),40000)=='PASS','reuse nearest')
                changes.append((q[2],t.ppq(parse_hex(after))[1]))
            action = 'kept' if after==old else 'replaced'
            check(grades.pop(tuple(key))==[key,*t.ppq(parse_hex(old)),action,*t.ppq(parse_hex(after))],
                  'reuse intervals')
    check(not grades and calls==1728 and len(changes)==105 and len(distinct)==1698,'reuse totals')
    return dict(calls=calls,distinct_inputs=len(distinct),overlap_with_fresh=len(distinct & fresh),
                kept=kept,strict_misses=len(changes),nearest_coordinates=len(changes)*64,
                corrected_by_gain=dict(Counter(item[0] for item in changes)),withheld=0,
                worst_replacement_upper_ppq=max(x[1] for x in changes))


def controls():
    # Exhaust all adjacent BF16 boundaries in [-1,1] for both signs,
    # including subnormal values, exponent carries and signed zero.
    tested = 0
    for k in range(0x3f80):
        midpoint4 = 2*(grid(k)+grid(k+1))
        for sign in (-1,1):
            for offset,want in ((-1,k),(0,k+k%2),(1,k+1)):
                code = round_bf(sign*(midpoint4+offset),4*UNIT)
                check(code == (want | (32768 if sign<0 and want else 0)), 'nearest-even test')
            tested += 1
    check(grid(0x8000)==grid(0)==0,'negative zero')
    rejected = []
    for label, fn in (('nonfinite',lambda:grid(0xff80)), ('NaN',lambda:grid(0x7fc1)),
                      ('ambiguous round',lambda:round_bf(1,2*UNIT,True)),
                      ('truncated',lambda:parse_hex('0000'*63))):
        try:
            fn()
        except ValueError:
            rejected.append(label)
        else:
            raise ValueError('control escaped '+label)
    zero = Target({-41:2,32:2},{-41:[0]*64,32:[0]*64})
    check(zero.classify([0]*64)=='PASS' and zero.classify([1]+[0]*63)=='MISS','zero test')
    # y=25/32=200/256. One unit of 1/256 is 0.5%, 20 units is 10%.
    exact = Target({0:2},{0:[25]+[0]*63})
    for factor,step in ((100,20),(40000,1)):
        for sign in (-1,1):
            for excess in (0,1):
                z = [(200+sign*(step+excess))*UNIT//256]+[0]*63
                check(exact.classify(z,factor)==('MISS' if excess else 'PASS'),'quality boundary')
    eps = 1+ceil_ratio(32*2**85*3**31,29*math.factorial(31))
    check(eps==3206557,'Taylor charge')
    largest = 0
    for tick,(a,b) in EXP.items():
        p = taylor30(tick)*W
        difference = max(abs((a<<85)-p),abs((b<<85)-p))
        largest = max(largest,ceil_ratio(difference,W))
    check(largest<=eps,'Taylor error over all ticks')
    return dict(midpoints_with_both_sides=tested,rejections=rejected,zero='PASS',
                exact_threshold_and_one_step_tests=8,taylor_ticks=len(EXP),
                observed_grid_error_upper=largest,charged_error_upper=eps)


def main():
    if len(sys.argv)!=3:
        raise SystemExit(__doc__)
    sources = load_sources(*sys.argv[1:])
    n,poly = sources[-2:]
    tests = controls()
    orig,misses = run_original(*sources)
    fresh,ledger,unique = run_fresh(n,poly)
    reuse = run_reuse(n,poly,unique)
    report = dict(result='PASS',scope='Desktop synthetic numerical evidence only',
                  base_sha256=BASE,supplement_sha256=NEW,relative_error_unit='1e-15',
                  controls=tests,original=orig,fresh=fresh,scan_reuse=reuse,
                  direct_fit_checks=dict(trial1=50-orig['trial1_wide_rejections'],trial2=len(misses),
                                         fresh_unique=len(ledger)),
                  original_misses=misses,fresh_rows=ledger)
    print(json.dumps(report,indent=2,sort_keys=True))


if __name__=='__main__':
    main()
