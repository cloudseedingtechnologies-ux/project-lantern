#!/usr/bin/env python3
"""Independent integer-only audit. Supply Port32 and Factor records directories."""
import argparse
from bisect import bisect_left
from collections import Counter, defaultdict
import csv
from functools import lru_cache
from hashlib import sha256
import json
import lzma
from math import isqrt
from pathlib import Path
import struct

OLD = {"grid": "Grid", "trial": "Trial", "mix": "Mix", "ctrl": "Controls",
       **{k: k for k in ("Witness", "Low", "Marked", "Again", "Higher", "Apex")}}
NEW = ("All", "Four", "Relay", "RelayGrid", "Seal", "SealGrid", "Side", "Fixed")
BLOCK = 2048 * 10
PACKET = 15872
WIDTH = 1152
SCALE = 1 << WIDTH
F = WIDTH - 64
DIGITS = 232
DEC = 10 ** DIGITS
YES, NO = "YES", "IMPOSSIBLE"

def ensure(ok, *detail):
    if not ok:
        raise ValueError(detail)

def sha(data):
    return sha256(data).hexdigest()

def ceildiv(n, d):
    return -((-n) // d)

def series_degree():
    # First omitted term, bounded at 1/8, plus an equally large tail.
    n, den = 0, 1
    while den < 2 * SCALE:
        n += 1
        den *= 8 * n
    return n - 1

DEGREE = series_degree()

@lru_cache(None)
def exponential(j):
    """Enclose SCALE * exp(j/512), using positive Taylor terms and five squarings."""
    ensure(-2048 <= j <= 2048, 'exp argument')
    if not j:
        return SCALE, SCALE
    if j < 0:
        a, b = exponential(-j)
        return SCALE**2 // b, ceildiv(SCALE**2, a)
    # Exact Horner evaluation of the Taylor polynomial at j/16384.
    p = d = 1
    for i in range(DEGREE, 0, -1):
        d *= 16384 * i
        p = d + j * p
    a, b = SCALE * p // d, ceildiv(SCALE * p, d) + 1
    for _ in range(5):
        a, b = a * a >> WIDTH, ceildiv(b * b, SCALE)
    return a, b

def group(raw):
    """Accumulate counts and signed value sums, keeping exact constants."""
    ensure(len(raw) == BLOCK, 'truncated stream')
    g = {}
    for k, a, b, c, d in struct.iter_unpack('<5h', raw):
        ensure(-128 <= k <= 128 and -128 <= a <= 128 and -128 <= b <= 128
               and -128 <= c <= 128 and -128 <= d <= 128, 'out of domain')
        r = g.setdefault(k, [0, 0, 0, 0, 0])
        r[0] += 1
        r[1] += a
        r[2] += b
        r[3] += c
        r[4] += d
    constant = {}
    for i in range(1, 5):
        total = sum(r[i] for r in g.values())
        if all(2048 * r[i] == r[0] * total for r in g.values()):
            constant[i] = total << (F + 133 - 7 - 11)
    return g, constant

def intervals(g, constant, q):
    """Return integer enclosures in units 2^-(F+133)."""
    ensure(type(q) is int and 0 < abs(q) <= 16, 'bad query', q)
    lo, hi = [0] * 5, [0] * 5
    for k, row in g.items():
        a, b = exponential(q * k)
        for i, n in enumerate(row):
            if n:
                lo[i] += n * (a if n > 0 else b)
                hi[i] += n * (b if n > 0 else a)
    ensure(0 < lo[0] <= hi[0], 'denominator')
    out = []
    for i in range(1, 5):
        if i in constant:
            out.append((constant[i], constant[i]))
        else:
            a = (lo[i] << (F + 126)) // (hi[0] if lo[i] >= 0 else lo[0])
            b = ceildiv(hi[i] << (F + 126), lo[0] if hi[i] >= 0 else hi[0])
            ensure(a <= b and (a > 0 or b < 0), 'sign unresolved', i, q)
            out.append((a, b))
    return out

# Magnitudes in units of the smallest BF16 subnormal (2^-133). Include
# the next representable value after 1 as a sentinel for outward bounds.
def units(w):
    e = (w >> 7) & 255
    m = ((128 + (w & 127)) << (e - 1)) if e else (w & 127)
    return -m if w & 32768 else m

LATTICE = [units(w) << F for w in range(0x3f82)]

def round_endpoint(x):
    j = bisect_left(LATTICE, abs(x))
    ensure(j < len(LATTICE), 'range')
    tie = False
    if j:
        t = 2 * abs(x) - LATTICE[j] - LATTICE[j-1]
        tie = (t == 0)
        if t < 0 or (tie and (j & 1)):
            j -= 1
    return (j | (0x8000 if x < 0 else 0)), tie

def nearest(bounds):
    words, ties = [], 0
    for a, b in bounds:
        w, t = round_endpoint(a)
        u, v = round_endpoint(b)
        ensure(w == u and (a == b or not (t or v)), 'rounding unresolved')
        words.append(w)
        ties += t
    return words, ties

def norm_bounds(bounds, target):
    low = high = 0
    for (a, b), w in zip(bounds, target, strict=True):
        a -= units(w) << F
        b -= units(w) << F
        l, h = a*a, b*b
        low += 0 if a <= 0 <= b else min(l, h)
        high += max(l, h)
    return low, high

def decision(bounds, words):
    yl, yh = norm_bounds(bounds, [0]*4)
    el, eh = norm_bounds(bounds, words)
    if 100 * eh <= yl:
        verdict = YES
    elif 100 * el > yh:
        verdict = NO
    else:
        raise ValueError('norm threshold unresolved')
    if yh == 0:
        ensure(eh == 0, 'zero target')
        return verdict, None
    ensure(yl > 0, 'zero-vector ambiguity')
    lower = isqrt(el * DEC**2 // yh)
    upper = isqrt(eh * DEC**2 // yl)
    if upper * upper * yl < eh * DEC**2:
        upper += 1
    return verdict, (lower, upper)

def fmt(words):
    return ' '.join(f'{w:04x}' for w in words)

def unhex(text):
    return [int(x, 16) for x in text.split()]

def numeric(words):
    return [units(w) for w in words]

def check_answer(r, words, verdict):
    ensure(r['result'] == verdict and r['feasible'] == ('POSSIBLE' if verdict == YES else NO),
           'wrong feasibility')
    for field, expected in [('nearest', words), ('words', words if verdict == YES else [])]:
        candidate = unhex(r[field])
        ensure(numeric(candidate) == numeric(expected), 'numeric mismatch', field)
        ensure(candidate == expected and fmt(candidate) == r[field], 'bitwise mismatch', field)
    ensure(r['zero_sign'] == r['nonnearest'] == '0' and int(r['word_proof']) == (verdict == YES),
           'reported checks')

def packet_row(buf, q):
    offset = (abs(q)-1)*512 + (256 if q > 0 else 0)
    b = buf[offset:offset+256]
    ensure(len(b) == 256 and b[1] in (0, 1) and b[254:] == bytes(2), 'packet slot')
    return b[0], b[1], [int.from_bytes(b[t:t+63], 'little', signed=True)
                        for t in range(2, 254, 63)]

def check_trace(x, packet, bounds, q, words, verdict, routes):
    mask, mark, centers = packet_row(packet, q)
    route = ('ordinary', 'factor')[mark]
    frac = (102, 498)[mark]
    ensure(x['action'] == route and x['fraction'] == frac and x['radius'] == 2 and
           x['centers'] == centers and x['verdict'] == verdict and x['mask'] == mask,
           'packet/trace')
    ensure(len(routes) == 4 and set(routes) <= {'zero', 'away', 'q250', 'q656', 'unknown'},
           'sign route')
    for j, ((a, b), c, s) in enumerate(zip(bounds, centers, routes, strict=True)):
        ensure(((c-2) << (F-frac)) <= a <= b <= ((c+2) << (F-frac)),
               'radius violation', j)
        ensure((a == b == 0) == (s == 'zero') == bool(mask & (1<<j)), 'zero mask')
        ensure(s != 'unknown' or verdict == NO, 'unresolved sign for accepted vector')
        if verdict == YES and a != 0:
            ensure((a < 0 and c < 0) or (a > 0 and c > 0), 'center sign', j)
    unsigned = [w if w != 0x8000 else 0 for w in words]
    ensure(x['words'] == (unsigned if mark or verdict == YES else []), 'trace nearest')
    if mark:
        err = [c - (units(w) << frac) for c, w in zip(centers, words)]
        proof = 100*sum(v*v for v in err) - sum(c*c for c in centers)
        # The quadratic's variation over a radius-two component box.
        margin = 4*sum(abs(100*e-c) for e,c in zip(err,centers)) + 4*4*99
        ensure(proof+margin <= 0 if verdict==YES else proof-margin > 0,
               'factor box sign')
    else:
        proof = max(map(abs, centers))
        if verdict == NO:
            ensure(mask != 15 and proof+2 < (1 << (frac-1)), 'small ordinary vector')
        elif mask != 15:
            ensure(proof-2 >= (16 << frac), 'large ordinary vector')
    ensure(x['proof'] == proof, 'trace scalar')
    return route, frac, unsigned

def check_event(r, line, packet, bounds, q, words, verdict):
    ensure(sha(line) == r['proof'], 'proof hash')
    body = json.loads(line)
    ensure(body['q'] == q and all(body[k] == r[k] for k in
           ('panel','name','family','raw','method','tree')), 'event identity')
    event = body['event']
    ok = verdict == YES
    ensure(event['outcome'] == verdict and event['status'] == (YES if ok else 'HOLD') and
           event['words'] == (words if ok else []) and event['visits'] == [abs(q)]
           and event['opens'] == [] and event['attempts'] == 1 and event['table_bytes'] == 0
           and event['denied'] is None and event['negative'] is None, 'event details')
    x, = event['trace']
    route, frac, unsigned = check_trace(x, packet, bounds, q, words, verdict,
                                        r['sign_routes'].split())
    ensure(event['reason'] == route == r['route'] and
           int(r['first']) == int(r['last']) == frac, 'event route')
    side = unsigned if ok else []
    naive = unhex(r['naive'])
    ensure(r['side_words'] == fmt(side) and numeric(naive) == numeric(side)
           and int(r['changed']) == (ok and side != words)
           and int(r['naive_different']) == (ok and naive != words), 'word diagnostics')
    post = (4 + side.count(0) + words.count(32768)) if ok else 0
    # side_price is the unadjusted baseline. The trace includes signed-center
    # changes, including those that keep the same number of negative zeros.
    delta = (words.count(32768)-naive.count(32768)) if ok else 0
    ensure(int(r['post_price']) == event.get('signed_cost',0) == post
           and int(r['side_price']) + delta == x['cost'] and int(r['credits']) == event['credits']
           == x['cost'] + post, 'cost split')
    u = event['units']
    ensure(all(type(v) is int and v>=0 for v in u.values())
           and int(r['wide']) == u['wide'] and u['rom'] == 0
           and int(r['attempts']) == int(r['visits']) == 1
           and int(r['opens']) == int(r['table_bytes']) == 0, 'unit log')
    # Empirical consistency identity, not a tariff derivation.
    extra = 0 if route == 'ordinary' else 2*u['wide']-(1 if ok else 2)
    ensure(sum(u.values()) + extra == event['credits'], 'unit/credit identity')

def decimal_pair(a, b):
    # Show enough digits to separate either side of the 10% threshold.
    places = 36
    while places < DIGITS and a // 10**(DIGITS-places) <= 10**(places-1) <= ceildiv(b, 10**(DIGITS-places)):
        places = min(DIGITS, places+8)
    scale = 10**places
    def render(n):
        return f'{n//scale}.{n%scale:0{places}d}'
    return dict(lower=render(a // 10**(DIGITS-places)),
                upper=render(ceildiv(b, 10**(DIGITS-places))))

class Stats:
    def __init__(self):
        self.count = Counter()
        self.extrema = {}

    def add(self, d, ratio, name):
        self.count.update(d)
        if ratio is None:
            return
        ok = bool(d['YES'])
        kind = 'max_yes' if ok else 'min_impossible'
        a, b = ratio
        if kind in self.extrema:
            lo, hi, prev = self.extrema[kind]
            if (b<=hi if ok else a>=lo):
                name = prev
            op = max if ok else min
            a, b = op(a,lo), op(b,hi)
        self.extrema[kind] = a, b, name

    def report(self):
        return dict(self.count, **{k: dict(decimal_pair(a,b), witness=n)
                 for k, (a,b,n) in self.extrema.items()})

def measures(r, words, verdict, ties, ratio):
    yes = verdict == YES
    delta = int(r['credits'])-int(r['side_price'])-int(r['post_price'])
    return dict(calls=1, YES=int(yes), IMPOSSIBLE=int(not yes), factor=int(r['route']=='factor'),
                zero_vector=int(ratio is None), exact_zero_components=r['sign_routes'].split().count('zero'),
                ties=ties, yes_negative_zero=words.count(32768) if yes else 0,
                yes_changed=int(r['changed']), naive_different=int(r['naive_different']),
                side_price=int(r['side_price']), delta_nonzero=int(delta!=0), delta_sum=delta,
                delta_minus_one=int(delta==-1), delta_plus_one=int(delta==1), delta_plus_three=int(delta==3),
                credits=int(r['credits']), post_price=int(r['post_price']),
                numeric_disagreements=0, bitwise_disagreements=0, verdict_disagreements=0)

def totals(rows):
    yes = sum(r['result']==YES for r in rows)
    naive = sum(int(r['naive_different']) for r in rows)
    costs = [int(r['credits']) for r in rows]
    return dict(YES=yes, IMPOSSIBLE=len(rows)-yes, calls=len(rows), proved=yes,
              changed=sum(int(r['changed']) for r in rows), credits=sum(costs), peak=max(costs),
              post_price=sum(int(r['post_price']) for r in rows), visits=len(rows),
              nonnearest=0, zero_sign=0, naive_wrong=naive, naive_change=naive,
              denials=2*len(rows)+yes)

def receipt(parent, new):
    input_hashes, tags, families = {}, {}, defaultdict(Stats)
    groups = {k: Stats() for k in ('nonfixed_all', 'nonfixed_unique', 'fixed_all', 'fixed_unique')}
    seen = {'fixed': {}, 'nonfixed': {}}
    truth = sha256()
    streams = 0
    use_vs_queries = Counter()
    for tag in (*OLD, *NEW):
        path = (parent / ('ad'+OLD[tag])) if tag in OLD else (new / ('ad'+tag))
        work = new / ('w'+tag)
        meta = json.loads((work/'receipt.json').read_bytes())
        for section, dr, names in [
            ('inputs', path, ('streams.json', 'streams.xz')),
            ('files', work, ('ledger.csv', 'geometry.csv', 'events.jsonl.xz', 'packets.xz'))]:
            hashes = {n: sha((dr/n).read_bytes()) for n in names}
            ensure(hashes == meta[section], tag, 'receipt digest', section)
            input_hashes[tag+'_'+section] = hashes
        input_hashes[tag+'_receipt'] = sha((work/'receipt.json').read_bytes())
        manifest = json.loads((path/'streams.json').read_bytes())
        with (work/'ledger.csv').open(newline='') as source:
            ledger = list(csv.DictReader(source))
        with (work/'geometry.csv').open(newline='') as source:
            geometry = list(csv.DictReader(source))
        ensure(meta['events']==len(ledger) and meta['verified'] is True, tag, 'event count')
        summary = totals(ledger)
        ensure(all(meta['methods']['Zero102'].get(k,0) == v for k,v in summary.items()),
               tag, 'reported totals', summary, meta['methods'])
        rows = iter(ledger)
        stats = Stats()
        split = 'fixed' if tag == 'Fixed' else 'nonfixed'
        with lzma.open(path/'streams.xz') as src, lzma.open(work/'packets.xz') as packets, \
             lzma.open(work/'events.jsonl.xz') as events:
            for m, geo in zip(manifest, geometry, strict=True):
                raw = src.read(BLOCK)
                packet = packets.read(PACKET)
                streams += 1
                ensure(sha(raw)==m['raw'] and sha(packet)==geo['tree'], tag, 'stream/tree')
                ensure(len(packet)==PACKET and not any(packet[8192:]), tag, 'packet padding')
                g, constant = group(raw)
                mask = sum(1<<(i-1) for i,z in constant.items() if z==0)
                ensure(all(geo[k]==m[k] for k in ('panel','name','family','raw')) and
                       int(geo['keys'])==len(g) and int(geo['pairs'])==len(set(map(abs,g))-{0})
                       and int(geo['mask'])==mask, tag, 'geometry')
                slots = [packet_row(packet,q) for q in range(-16,17) if q]
                ensure(all(b[0]==mask for b in slots) and
                       sum(b[1] for b in slots)==int(geo['marks']), tag, 'packet flags')
                ensure(int(geo['base_setup'])-int(geo['base_num']) ==
                       BLOCK + (0 if mask==15 else 96), tag, 'setup identity')
                ensure(int(geo['sign_checks'])==int(geo['by_low'])+int(geo['by_high']) and
                       int(geo['unknown_checked'])==0, tag, 'sign counts')
                if len(m['queries'])!=m.get('reuse'):
                    use_vs_queries[f"{tag}/reuse={m.get('reuse')}/queries={len(m['queries'])}"] += 1
                for q in m['queries']:
                    r = next(rows)
                    name = f"{tag}/{m['name']}/{m['raw']}/{q}"
                    try:
                        ensure(int(r['q'])==q and r['method']=='Zero102' and
                               all(r[k]==geo[k] for k in ('name','panel','family','raw','tree')),
                               'ledger identity')
                        bounds = intervals(g, constant, q)
                        words, ties = nearest(bounds)
                        verdict, ratio = decision(bounds, words)
                        check_answer(r, words, verdict)
                        check_event(r, next(events), packet, bounds, q, words, verdict)
                    except Exception as ex:
                        raise ValueError(name, str(ex)) from ex
                    datum = measures(r, words, verdict, ties, ratio)
                    stats.add(datum, ratio, name)
                    groups[split+'_all'].add(datum, ratio, name)
                    key = m['raw'], q
                    signature = (m['family'], verdict, fmt(words), r['route'], r['credits'])
                    if key in seen[split]:
                        ensure(seen[split][key]==signature, name, 'duplicate inconsistency')
                    else:
                        seen[split][key] = signature
                        groups[split+'_unique'].add(datum, ratio, name)
                        families[split+'/'+m['family']].add(datum, ratio, name)
                        truth.update(f"{split} {key[0]} {q} {verdict} {fmt(words)}\n".encode())
            ensure(next(rows,None) is None and not events.read(1) and not src.read(1)
                   and not packets.read(1), tag, 'trailing data')
        tags[tag] = dict(stats.report(), streams=len(manifest), peak=summary['peak'],
                         base_setup_sum=sum(int(g['base_setup']) for g in geometry),
                         sign_checks=sum(int(g['sign_checks']) for g in geometry),
                         max_base_scratch=max(int(g['base_scratch']) for g in geometry))
    return dict(status='PASS', version='review5-v1', exp_bits=WIDTH, taylor_degree=DEGREE,
                scaled_subnormal_fraction_bits=F, streams=streams, by_tag=tags,
                totals={k:v.report() for k,v in groups.items()},
                by_family_unique={k:v.report() for k,v in families.items()},
                fixed_pairs_also_nonfixed=len(seen['fixed'].keys() & seen['nonfixed'].keys()),
                reuse_distinct_from_query_count=dict(use_vs_queries),
                unique_truth_sha256=truth.hexdigest(), checker_sha256=sha(Path(__file__).read_bytes()),
                evidence_sha256=sha(json.dumps(input_hashes,sort_keys=True).encode()))

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('PARENT_RECORDS', type=Path)
    parser.add_argument('NEW_RECORDS', type=Path)
    args = parser.parse_args()
    print(json.dumps(receipt(args.PARENT_RECORDS,args.NEW_RECORDS), indent=2, sort_keys=True))
