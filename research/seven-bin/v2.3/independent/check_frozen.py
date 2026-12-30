"""Offline reviewer for the frozen D64 answers. CPython 3.12, no package dependencies."""
import csv
import io
import json
import random
import re
import struct
import sys
from collections import Counter
from hashlib import sha256
from itertools import product
from math import isqrt
from pathlib import Path

PINS = {
    "fixtures.py": "586b3cfe7d4e65a1b8e54fd44c10034d083f2dec20160d653ab61bcdb54e56e0",
    "challenge.py": "01b598d2083749e2cf62e21c25907b92d1cdc262ec63d508312cb9cb6510a820",
    "fixtures.json": "1a762470c76e55c4d3370037ae306a79eab0b886cd5fd365bad4daf721681637",
    "observations/transfer.json": "fc26fc32be871797c768c3ecc9eae0ed3346abb6577ea972b57b4889abe1bdcb",
    "observations/directional.jsonl": "0af44cfe60529377157339ea9b76b2a7d6b43681b63ea1d2f810027e4e7a89f3",
    "Lantern_D64_Deferrals.csv": "90ce7ed2279d6e2a8b9b689012a7cba314259c1783f40bb2b8edb52646220cf1",
}
R = 10**15
S = 1 << 512
FAMILIES = ('coherent', 'signed', 'paired')
ROUTES = ('initial', 'plain', 'two_cell')
DIRS = (0, 1, 2, 4, 8, 16)


def check(condition, label):
    if not condition:
        raise ArithmeticError(label)


def exp_grid():
    # x = 2^-232, 1+x <= exp(x) <= 1/(1-x).
    # Square outward exactly 224 times to enclose exp(1/256).
    step = S >> 232
    lo = S + step
    hi = (S*S + S-step-1)//(S-step)
    for _ in range(224):
        lo = (lo*lo) >> 512
        hi = (hi*hi + S-1) >> 512
    # Scores are shifted by subtracting their minimum. All powers are nonnegative.
    powers = [(S,S)]
    for _ in range(1536):
        a,b = powers[-1]
        v = (a*lo) >> 512
        w = (b*hi + S-1) >> 512
        check(b < v <= w and w-v < S >> 160, 'weight enclosure')
        powers.append((v,w))
    return powers


def from_bf16(buf):
    if len(buf) != 128:
        raise ValueError("BF16 vector length")
    out = []
    for word in struct.unpack(">64H", buf):
        exp = word >> 7 & 255
        frac = word & 127
        if exp == 255:
            raise ValueError("nonfinite BF16")
        # Multiply by 2^133 to make all representable magnitudes integers.
        a = ((128 + frac) << (exp-1)) if exp else frac
        out.append(-a if word >> 15 else a)
    return out


def sq_band(a,b):
    check(a <= b, "coordinate order")
    return (0 if a <= 0 <= b else min(a*a,b*b), max(a*a,b*b))


def evaluate(data, z, powers):
    """Input rows (integer logit tick, integer vector in 1/16, multiplicity).
    Return 1/0 for accurate/inaccurate, lower and upper relative error in 1e-15.
    On a zero target the norm predicate is defined and the relative ratio is not.
    """
    check(data and len(z) == 64, "dimensions")
    shift = min(t for t,_,_ in data)
    D0 = D1 = 0
    X = [0]*64
    Y = [0]*64
    for t,row,mass in data:
        check(-768 <= t <= 768 and mass > 0 and len(row) == 64, "row")
        a,b = powers[t-shift]
        a *= mass
        b *= mass
        D0 += a
        D1 += b
        for k,x in enumerate(row):
            if x >= 0:
                X[k] += a*x
                Y[k] += b*x
            else:
                X[k] += b*x
                Y[k] += a*x
    check(0 < D0 <= D1, "normalizer")
    lN = uN = lE = uE = 0
    for x,y,w in zip(X,Y,z):
        # Endpoints for target coordinate x/(16D) times 2^133 D0 D1.
        low = (x * (D1 if x < 0 else D0)) << 129
        high = (y * (D0 if y < 0 else D1)) << 129
        v = w * D0 * D1
        lo,hi = sq_band(low,high)
        lN += lo
        uN += hi
        lo,hi = sq_band(low-v,high-v)
        lE += lo
        uE += hi
    if lN == 0:
        # Exact equal-score cancellations can be obscured by separate intervals.
        sums = {}
        for t,row,mass in data:
            part = sums.setdefault(t, [0]*64)
            for j,x in enumerate(row):
                part[j] += mass*x
        check(all(not any(s) for s in sums.values()), "target interval reaches zero")
        return int(not any(z)), None, None
    if 100*uE <= lN:
        ok = 1
    elif 100*lE > uN:
        ok = 0
    else:
        raise ArithmeticError("inconclusive 1/10 audit")
    lo = isqrt(lE*R*R//uN)
    hi = isqrt((uE*R*R-1)//lN)+1 if uE else 0
    check(lo <= hi, 'error bounds')
    return ok, lo, hi


def checks(powers):
    results = []
    def v(a):
        return (0,)*63+(a,)
    def wire(word):
        return from_bf16(struct.pack(">64H",*v(word)))
    def trial(name, stream, word, expected, endpoint=None):
        ok,a,b = evaluate(stream, wire(word), powers)
        check(ok == expected, name)
        if endpoint is not None:
            check(a == b == endpoint, name)
        results.append(name)
    for sign in (0,0x8000):
        target = 10 if sign == 0 else -10
        # |target| = 10/16, endpoints at 9/16 and 11/16.
        for magnitude in (0x3f10,0x3f30):
            low = magnitude == 0x3f10
            name = "edge_" + hex(sign | magnitude)
            sample = [(33,v(target),1)]
            trial(name,sample,sign | magnitude,1,R//10)
            trial(name+"_inside",sample,(sign | magnitude)+(1 if low else -1),1)
            trial(name+"_outside",sample,(sign | magnitude)+(-1 if low else 1),0)
    zeros = [(19,v(4),1),(-721,v(-7),2),(-721,v(14),1),(19,v(-2),2)]
    trial('cancelled',zeros,0,1)
    trial('negative_zero',zeros,0x8000,1)
    trial('smallest_subnormal_at_zero',zeros,1,0)
    for items in ([(0,v(-16),1),(1,v(16),1)],[(1,v(16),1),(0,v(-16),1)]):
        tag = 'forward' if items[0][0] == 0 else 'reverse'
        trial('tiny_zero_'+tag,items,0,0)
        trial('tiny_signed_'+tag,items,0x3b00,1)
    # Outside the synthetic value range, exercise exact accumulation and multiplicity.
    # (2^64 + 2^10 - 2^64)/132 = 256/33.
    trap = [(0,v(1<<68),1),(0,v(1<<14),1),(0,v(-(1<<68)),1),(0,v(0),129)]
    for j,t in enumerate((trap,trap[::-1],trap[1:]+trap[:1])):
        trial('large_cancel_zero_'+str(j),t,0,0,R)
        trial('large_cancel_pass_'+str(j),t,0x40f8,1)
    for nonfinite in (0x7f80, 0xff80, 0x7fc1):
        try:
            wire(nonfinite)
        except ValueError:
            results.append("reject_" + hex(nonfinite))
        else:
            raise ArithmeticError('nonfinite accepted')
    return results


# Reconstruct the published v2.2 input recipe, preserving the RNG draw order.
# No project module is imported. Both reconstructed stream digests are checked.
def inputs(f,initial):
    rng = random.Random(22091+f if initial else 923371+f)
    out = []
    for i in range(512):
        a = tuple(rng.randint(-8,8) for _ in range(3))
        b = [0]*61
        if initial:
            if i < 61:
                b[i] = rng.choice((-4,4))
            elif i < 64:
                a = tuple(8*(k==i-61) for k in range(3))
            else:
                for _ in range(rng.choice((1,2,3,4))):
                    b[rng.randrange(61)] += rng.choice((-1,1))
        else:
            for j in rng.sample(range(61),4):
                b[j] = rng.choice((-1,1))
        val = [rng.randint(-16,16) for _ in range(64)]
        if f == 0:
            val = [rng.randint(-9,9)+(5 if not k%2 else -5) for k in range(64)]
        if not initial and i in (1,3):
            a = tuple(-x for x in out[-1][0])
            b = tuple(-x for x in out[-1][1])
        if f == 2 and i%2:
            val = [-x for x in out[-1][2]]
            if i >= (64 if initial else 4):
                a = tuple(max(-8,min(8,x+rng.choice((-1,0,0,1)))) for x in out[-1][0])
                if initial:
                    val[i%64] = max(-16,min(16,val[i%64]+1))
        out.append((a,tuple(b),tuple(val)))
    return out


def queries(f,prefix):
    rng = random.Random(2209400+f*1000+prefix)
    for draw in range(6):
        weights = [1,1,2]
        rng.shuffle(weights)
        u = tuple(x*rng.choice((-1,1)) for x in weights)
        r = tuple(rng.randint(-4,4) for _ in range(61))
        for radius,g in product((1,2),DIRS):
            yield draw,radius,g,tuple(x*radius for x in u),r


def generate():
    initial = []
    transfer = sha256()
    all_rows = {}
    jobs = {}
    for f,family in enumerate(FAMILIES):
        p = inputs(f,True)
        q = inputs(f,False)
        all_rows[f,True] = p
        all_rows[f,False] = q
        initial.append((p,[list(queries(f,n)) for n in (64,128,256,512)]))
        transfer.update(repr(q).encode())
        for route in ('plain','two_cell'):
            for n in (128,512):
                for request in queries(f+9,n):
                    transfer.update(repr(request).encode())
    for route in ROUTES:
        is_init = route == 'initial'
        for f,family in enumerate(FAMILIES):
            for n in ((64,128,256,512) if is_init else (128,512)):
                for draw,radius,g,u,r in queries(f if is_init else f+9,n):
                    key = (route,family,n,draw,radius,g)
                    jobs[key] = (all_rows[f,is_init],u,r)
    return jobs,sha256(json.dumps(initial,separators=(',',':')).encode()).hexdigest(),transfer.hexdigest()


def stream(key,job):
    route,_,n,_,_,g = key
    rows,u,r = job
    result = []
    for i,(a,b,v) in enumerate(rows[:n]):
        # The normalized Walsh transform is orthogonal, so work in the latent basis.
        score = 8*sum(x*y for x,y in zip(a,u)) + g*sum(x*y for x,y in zip(b,r))
        result.append((score,v,256 if route=='two_cell' and i<2 else 1))
    return result


def main(v22,dest):
    check(not dest.exists(), "output already exists")
    files = {}
    for name,pin in PINS.items():
        b = (v22/name).read_bytes()
        check(sha256(b).hexdigest() == pin, "pin "+name)
        files[name] = b
    jobs,init_pin,transfer_pin = generate()
    check(len(jobs) == 1728, "job count")
    check(init_pin == json.loads(files["fixtures.json"])["latent_inputs_sha256"], "initial input")
    check(transfer_pin == json.loads(files["observations/transfer.json"])["latent_sha256"], "transfer input")
    lines = files["observations/directional.jsonl"].splitlines(keepends=True)
    check(len(lines) == len(jobs), "receipts")
    powers = exp_grid()
    controls = checks(powers)
    results = []
    counts = {k: Counter() for k in (*ROUTES,'all')}
    frozen_vectors = sha256()
    deferrals = list(csv.DictReader(io.StringIO(files['Lantern_D64_Deferrals.csv'].decode('ascii'))))
    seen = set()
    for number,(key,line) in enumerate(zip(jobs,lines),1):
        *identity,record = json.loads(line)
        check(len(identity)==6 and all(type(x) is str for x in identity[:2])
              and all(type(x) is int for x in identity[2:]) and tuple(identity)==key,"typed identity or order")
        gate,archived,ppb,hexstr = record['d64']
        check(type(gate) is int and gate in (0,1) and re.fullmatch('[a-f0-9]{256}',hexstr), "wire")
        vec = bytes.fromhex(hexstr)
        frozen_vectors.update(vec)
        z = from_bf16(vec)
        ok,lo,hi = evaluate(stream(key,jobs[key]),z,powers)
        check(lo is not None and hi-lo<=1, "relative enclosure precision")
        check(ok == (archived==1) and archived in (1,-1), "archived decision")
        check((hi+999999)//1000000 == ppb, "archived ppb")
        if not gate:
            row = deferrals[len(seen)]
            tuplekey = (row['batch'],row['family'],*(int(row[s]) for s in ('prefix','direction','core_radius','gain')))
            check(key == tuplekey and number == int(row['receipt_line']) and key not in seen, "CSV keys")
            check(row['dense_D64']==('accurate' if ok else 'incorrect') and int(row['D64_error_upper_ppb'])==ppb,"CSV truth")
            seen.add(key)
        for tag in (key[0], 'all'):
            counts[tag]["calls"] += 1
            counts[tag][("accepted" if gate else "deferred")+"_"+("accurate" if ok else "incorrect")] += 1
        results.append(dict(key=key,receipt_line=number,line_sha256=sha256(line).hexdigest(),
                            d64_sha256=sha256(vec).hexdigest(),gate=gate,accurate=ok,lower_ppq=lo,upper_ppq=hi))
    check(len(seen)==len(deferrals),"CSV length")
    best = max((x for x in results if not x['gate'] and x['accurate']),key=lambda item:item['upper_ppq'])
    worst = min((x for x in results if not x['gate'] and not x['accurate']),key=lambda item:item['lower_ppq'])
    for s in counts.values():
        for label in ('accepted_accurate','accepted_incorrect','deferred_accurate','deferred_incorrect'):
            s.setdefault(label,0)
    dest.mkdir(mode=0o700,parents=True)
    out = ''.join(json.dumps(row,sort_keys=True,separators=(',',':'))+'\n' for row in results).encode('ascii')
    (dest/'verdicts.jsonl').write_bytes(out)
    summary = dict(counts=counts,initial_input_sha256=init_pin,transfer_input_sha256=transfer_pin,source_sha256=PINS,
                   controls=controls,control_count=len(controls),relative_error_units='1e-15',
                   max_deferred_accurate=best,min_deferred_incorrect=worst,
                   ordered_vector_bytes_sha256=frozen_vectors.hexdigest(),verdicts_sha256=sha256(out).hexdigest(),
                   expected_vector_count=len(results),exp_grid_points=len(powers),
                   archived_verdict_mismatches=0,archived_ppb_mismatches=0,csv_mismatches=0)
    (dest/'summary.json').write_text(json.dumps(summary,indent=2,sort_keys=True)+'\n')
    print(json.dumps(summary['counts'],sort_keys=True))


if __name__ == '__main__':
    if len(sys.argv) != 3: raise SystemExit('usage: python3 -IBS check_frozen.py V22 NEW_FOLDER')
    main(Path(sys.argv[1]),Path(sys.argv[2]))
