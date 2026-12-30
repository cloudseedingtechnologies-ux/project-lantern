"""Deterministic public controls and serial timing for sieve.py. No study imports."""
from math import gcd
from pathlib import Path
from statistics import median
from time import perf_counter_ns, process_time_ns
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import sieve

# Derive canonical rays from every legal signed query, independently of sieve.py.
def ray(x,y):
    c = gcd(x,y)
    if x < 0 or (x == 0 and y < 0):
        c = -c
    return x//c, y//c


QUERIES = tuple((x,y) for x in range(-16,17) for y in range(-16,17)
                if 1 <= abs(x)+abs(y) <= 16)
DIRS = sorted({ray(*q) for q in QUERIES},key=lambda r:(sum(map(abs,r)),r))


def need(ok,s):
    if not ok:
        raise ValueError(s)


def pad(rows):
    need(len(rows) <= 2048, 'too many terms')
    return tuple(rows)+((0,0,0,0,0,0),)*(2048-len(rows))


def product_fixture(normals):
    # Product of (X^b Y^(-a) - 1). A ray is a zero iff it is in normals.
    coeff = {(0,0):1}
    for a,b in normals:
        out = {}
        for (x,y),v in coeff.items():
            out[x+b,y-a] = out.get((x+b,y-a),0)+v
            out[x,y] = out.get((x,y),0)-v
        coeff = {k:v for k,v in out.items() if v}
    ox = 128+min(k[0] for k in coeff)
    oy = 128+min(k[1] for k in coeff)
    rows = []
    for (x,y),s in sorted(coeff.items()):
        while s:
            v = min(128,max(-128,s))
            rows.append((x-ox,y-oy,0,v,-v,0))
            s -= v
    return pad(rows)


def cases():
    yield 'empty',pad([]),set(DIRS)
    many = [(i%64*3-90, i//64-8, 1,i%257-128,(-1)**i,128) for i in range(1024)]
    yield 'separated',pad(many+[(x,y,-a,-b,-c,-d) for x,y,a,b,c,d in many]),set(DIRS)
    yield 'constant',((128,-128,0,0,0,-128),)*2048,set()
    yield 'dense_mass',tuple((i%257-128,i//257-128,128,-128,1,1) for i in range(2048)),set()
    yield 'dense_slope',pad(many+[(x-2,y-3,-a,-b,-c,-d) for x,y,a,b,c,d in many]),{(3,-2)}
    yield 'far_slope',pad([(-128,128,0,0,128,1),(-127,113,0,0,-128,-1)]),{(15,1)}
    yield 'two_axes',pad([(1,0,1,0,0,0),(0,1,0,1,0,0),(0,0,-1,-1,0,0)]),set()
    # First form a vanishes on (0,1), but the Y projection is (Y-1)^2.
    yield 'false_candidate',pad([(1,0,1,0,0,0),(0,2,1,0,0,0),(0,1,-2,0,0,0)]),set()
    for name,slopes in (('vertical',[(0,1)]), ('horizontal',[(1,0)]),
                        ('three',[(1,0),(0,1),(3,-2)]),
                        ('repeated',[(3,-2)]*8+[(2,1)]*7),
                        ('sixteen',DIRS[:16]), ('late_one',[(1,0)]*17),
                        ('late_none',[(8,9)]*17), ('late_seventeen',DIRS[:17])):
        yield name,product_fixture(slopes),set(slopes)&set(DIRS)


def direct(rows, shortcut=False, linear=False):
    """Competitive direct baseline. Collapse four coordinates into one scalar.

    Per-fiber component sums have magnitude <=262144, strictly below 2^20.
    Reduction mod 2^20 and induction shows a packed zero iff all four vanish.
    """
    if len(rows) != 2048:
        raise ValueError('count')
    grouped = {}
    for row in rows:
        if len(row)!=6 or any(type(i) is not int or i < -128 or i > 128 for i in row):
            raise ValueError('row')
        x,y,p,q,r,s = row
        grouped[x,y] = grouped.get((x,y),0)+p+(q<<20)+(r<<40)+(s<<60)
    points = [(x,y,value) for (x,y),value in grouped.items() if value]
    if not points:
        return frozenset(DIRS)
    if shortcut and sum(grouped.values()):
        return frozenset()
    chosen = DIRS
    if linear:
        # Signed first moments can exceed the lane of the packed total.
        # Decode the signed components of each grouped point, form the first
        # moments separately, and keep all directions if the first form is zero.
        u = [0]*4
        v = [0]*4
        for x,y,z in points:
            for i in range(4):
                c = (z+(1 << 19)) % (1 << 20)-(1 << 19)
                z = (z-c) >> 20
                u[i] += c*x
                v[i] += c*y
        chosen = [(a,b) for a,b in DIRS if all(a*h+b*k==0 for h,k in zip(u,v))]
    answers = set()
    for a,b in chosen:
        sums = {}
        for x,y,value in points:
            t = a*x+b*y
            sums[t] = sums.get(t,0)+value
        if not any(sums.values()):
            answers.add((a,b))
    return frozenset(answers)


def plain_truth(rows):
    """Use four explicit signed sums on every physical row for every direction."""
    flags = set()
    for a,b in DIRS:
        cols = {}
        for x,y,p,q,r,s in rows:
            t = a*x+b*y
            w = cols.get(t)
            if w is None:
                cols[t] = [p,q,r,s]
            else:
                w[0] += p
                w[1] += q
                w[2] += r
                w[3] += s
        if all(v == [0,0,0,0] for v in cols.values()):
            flags.add((a,b))
    return flags


def verify():
    need(len(QUERIES)==544 and len(DIRS)==160 and frozenset(sieve.DIRECTIONS)==frozenset(DIRS), 'rays')
    result={}
    for name,rows,expected in cases():
        got,keys,degree,projections = sieve.profile(rows)
        need(got==expected==direct(rows)==direct(rows,True)==direct(rows,True,True)==plain_truth(rows)==sieve.zero_flags(rows),name)
        if name.startswith('late_'):
            need(degree is None and projections==160, 'fallback')
        if name=='false_candidate':
            need(degree==1 and projections==1 and not got, 'candidate filtering')
        result[name]=dict(nonzero_keys=keys, first_degree=degree, projections=projections, flags=sorted(got))
    invalid = [pad([])[:-1],pad([])+((0,0,0,0,0,0),),pad([(0,0,0,0,1)]),
               pad([(0,129,0,0,0,0)]),pad([(0,0,0,-129,0,0)]),pad([(False,0,0,0,0,0)])]
    for bad in invalid:
        try:
            sieve.zero_flags(bad)
        except ValueError:
            continue
        raise ArithmeticError('invalid rows accepted')
    cost = [a+abs(b) for a,b in DIRS]
    need(sum(cost[:71]) == 511 and sum(cost[:72]) == 522,'global width bound')
    return dict(legal_queries=len(QUERIES), directions=len(DIRS), invalid_rejected=len(invalid),
                costs71_72=[sum(cost[:71]),sum(cost[:72])], cases=result)


def timing(repeats=9):
    # Reporting wall and CPU together exposes host contention.
    methods = [('direct',direct), ('direct_plus_sum',lambda r:direct(r,True)),
               ('degree_one',lambda r:direct(r,True,True)), ('sieve',sieve.zero_flags)]
    out={}
    for name,rows,expected in cases():
        series = {m:[] for m,f in methods}
        for m,f in methods:
            need(f(rows)==expected, 'warmup')
        for rep in range(repeats):
            shift = rep % len(methods)
            for m,f in methods[shift:]+methods[:shift]:
                a = perf_counter_ns()
                b = process_time_ns()
                ans = f(rows)
                cpu = process_time_ns()-b
                wall = perf_counter_ns()-a
                need(ans==expected, 'timed result')
                series[m].append([wall,cpu])
        out[name] = {m:dict(median_wall_ns=median(v[0] for v in xs),
                            median_cpu_ns=median(v[1] for v in xs), trials=xs)
                     for m,xs in series.items()}
    return dict(repeats=repeats, layout='[wall_ns, CPU_ns]', python=sys.version.split()[0],
                platform=sys.platform, cases=out)


if __name__ == '__main__':
    print(json.dumps(timing() if '--time' in sys.argv else verify(),indent=2,sort_keys=True))
