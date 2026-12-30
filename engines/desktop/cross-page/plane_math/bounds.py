"""Independent finite-domain and bit-width calculations for deployed planar ROMs."""
from fractions import Fraction
from functools import lru_cache
from hashlib import sha256
from math import comb, prod
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
A = run_path(str(HERE/"audit.py"))
WEIGHT = run_path(str(HERE.parent/"plane_truth"/"oracle.py"))["_weight"]
Q = 1 << 224
QUERIES = A["QUERIES"]
NODES = {
    10:(-2027,-1863,-1548,-1107,-577,0,577,1107,1548,1863,2027),
    14:(-2037,-1948,-1774,-1522,-1204,-833,-426,0,426,833,1204,1522,1774,1948,2037),
    16:(-2039,-1970,-1833,-1634,-1380,-1078,-740,-376,0,376,740,1078,1380,1634,1833,1970,2039)
}


def need(ok,what):
    if not ok:
        raise ValueError(what)


@lru_cache(maxsize=1)
def exps():
    result = {}
    for t in range(-2048,2049):
        lo,hi = WEIGHT(t,384)
        need(lo >> 40 == hi >> 40, "ambiguous exponential floor")
        result[t] = (lo >> 40,lo,hi)
    need(result[-2048][1]*2048 > 32 << 384 and
         result[2048][2]*2048 < 131072 << 384, "zero-path denominator")
    return result


def lagrange(d):
    # Direct rational monomial coefficients from the 344-bit node floors.
    nodes = NODES[d]
    out = [Fraction(0)]*(d+1)
    for x in nodes:
        den = prod(x-y for y in nodes if x!=y)
        w = Fraction(exps()[x][0],den << 120)
        row = [1]
        for y in nodes:
            if x != y:
                row = [a-y*b for a,b in zip([0]+row,row+[0])]
        out = [u+w*v for u,v in zip(out,row)]
    rounded = []
    for f in out:
        k,r = divmod(f.numerator,f.denominator)
        rounded.append(k+int(2*r > f.denominator or (2*r == f.denominator and k%2)))
    return tuple(rounded)


def transform(i,m):
    # i-th forward difference on the first i+1 consecutive central nodes.
    return sum((-1)**(i-k)*comb(i,k)*(k-i//2)**m for k in range(i+1))


def decode(buf,d):
    need(d in NODES and type(buf) is bytes and len(buf)==69649, "ROM shape")
    need(len(A["DIRECTIONS"])==160 and len(QUERIES)==544, "direction counts")
    want = bytes(A["DINDEX"].get((x,y),255)
                 for x in range(-16,17) for y in range(-16,17))
    need(buf[:1089]==want, "direction address")
    cursor = 1089
    def read(n,signed):
        nonlocal cursor
        old = cursor
        cursor += n
        return int.from_bytes(buf[old:cursor],"little",signed=signed)
    prices = tuple(read(29,False) for _ in range(18))
    c = lagrange(d)
    matrix = {}
    for i in range(d+1):
        for j in range(d+1-i):
            x = read(30,True)
            need(x==c[i+j]*comb(i+j,i), "expanded polynomial")
            matrix[i,j] = x
    G = {}
    if d==16:
        for i in range(d+1):
            for m in range(i,d+1):
                y = read(8,True)
                need(y==transform(i,m), "basis matrix")
                G[i,m] = y
        for x in range(-128,129):
            h = [A["feature"](x,i,d) for i in range(d+1)]
            for m in range(d+1):
                need(sum(G[i,m]*h[i] for i in range(m+1)) == x**m, "basis identity")
    end = cursor
    need(cursor <= 8000 and not any(buf[cursor:8000]), "ROM gap")
    cursor = 8000
    levels = tuple(read(3,False) for _ in range(16))
    need(levels==A["LEVELS"] and cursor==8048 and not any(buf[cursor:]), "caps or ROM tail")
    return prices,c,matrix,G,end


def residuals(prices,c):
    floors = []
    true = []
    p = []
    for t,(f,lo,hi) in exps().items():
        v = sum(x*t**i for i,x in enumerate(c))
        p.append(v)
        floors.append(((f>>120)-v,(f>>120)-v+int(t!=0)))
        true.append((lo-(v << 160),hi-(v << 160)))
    e = prices[0]
    need(max(max(abs(x),abs(y)) for x,y in floors)==e and 0 < e < Q//128,"site maximum")
    need(max(max(abs(x),abs(y)) for x,y in true) <= e << 160,"site accuracy")
    need(min(p)-e > 0 and prices[1]==0, "positive lower mass or gap zero")
    edges = 0
    for gap in range(1,17):
        def bound(seq):
            return max(max(abs(a-d),abs(b-c)) for (a,b),(c,d) in zip(seq,seq[gap:]))
        omega = prices[gap+1]
        need(0 < omega <= 2*e and bound(floors)==omega, "edge maximum")
        need(bound(true) <= omega << 160, "edge accuracy")
        edges += len(floors)-gap
    return dict(logits=len(p), positive_gap_pairs=edges, E=e, Q=Q,
                omega=list(prices[1:]), min_lower_Q224=min(p)-e, max_upper_Q224=max(p)+e)


@lru_cache(maxsize=1)
def directions():
    # A bit in position 2048+t represents a reachable code t. This exhausts
    # all (a,b,x,y) combinations by exact shifts/unions, including zero axes.
    union = 0
    counts = []
    gaps = set()
    for a,b in QUERIES:
        first = result = 0
        for x in range(-128,129):
            first |= 1 << (a*x+128*abs(a))
        for y in range(-128,129):
            result |= first << (2048-128*abs(a)+b*y)
        reach = 128*(abs(a)+abs(b))
        need((result&-result).bit_length()-1 == 2048-reach and
             result.bit_length()-1 == 2048+reach, "logit extent")
        counts.append(result.bit_count())
        gaps.update(map(abs,(a,b,a+b,a-b)))
        union |= result
    need(gaps==set(range(17)) and union==(1<<4097)-1, "full address coverage")
    return dict(legal_queries=len(QUERIES), primitive_rays=len(A["DIRECTIONS"]),
                query_key_combinations=257*257*len(QUERIES), reachable_query_code_pairs=sum(counts),
                min_distinct_codes=min(counts),max_distinct_codes=max(counts),
                union_codes=union.bit_count(), visited_price_gaps=sorted(gaps))


def widths(d,matrix,G,residual):
    # Distinct maxima for the intermediate q_1 power product, and for the
    # complete query-scaled coefficient. A zero q_2 may erase an earlier peak.
    powers = [tuple(abs(x)**i for i in range(d+1)) for x in range(-16,17)]
    after_x = 0
    full = {ij:0 for ij in matrix}
    for a,b in QUERIES:
        x,y = powers[16+a],powers[16+b]
        for (i,j),c in matrix.items():
            v = abs(c)*x[i]
            after_x = max(after_x,v)
            full[i,j] = max(full[i,j],v*y[j])
    pw = 16**d
    cmax = max(map(abs,matrix.values()))
    before = max(full.values())
    gy = gx = before
    tr = 0
    if d==16:
        # Summing absolute terms bounds *every* partial sum. Separate
        # per-entry query maxima can safely belong to different queries.
        tr = max(map(abs,G.values()))
        first = {(i,j):sum(full[i,k]*abs(G[j,k]) for k in range(j,d+1-i))
                 for i,j in matrix}
        full = {(i,j):sum(first[k,j]*abs(G[i,k]) for k in range(i,d+1-j))
                for i,j in matrix}
        gy,gx = max(first.values()),max(full.values())
    f = A["peak"](d)
    moment = {(i,j):262144*f[i]*f[j] for i,j in matrix}
    mm = max(moment.values())
    dot = sum(full[t]*moment[t] for t in matrix)
    radius = 262144*residual["E"]
    poly_val = dot+radius
    # A second, much tighter final box bound follows from P(t) +/- E.
    w = residual["max_upper_Q224"]
    D = 2048*w
    N = 262144*w
    U = 1<<133
    M = 1<<126
    # den <= 2D, x <= den U. The exponent estimate never exceeds 133.
    # At most 126 shift bits remain after allowing seven fraction bits.
    den = 2*D
    num = 2*N*M
    rounded_numerator = max(num,den*U)
    near = 2*rounded_numerator
    edge = 99*N*M
    base = 10*D*U
    a = 10*base
    gap = a+edge
    total = 4*gap**2
    mult = {
        "powers":(16,pw), "coef_x":(cmax,pw), "coef_y":(after_x,pw),
        "transform_y":(before,tr), "transform_x":(gy,tr), "moment_dot":(gx,mm),
        "price":(2*residual["E"],262144), "center":(2*N,M),
        "clip":(den,U), "significand":(den<<126,255), "double":(2,rounded_numerator),
        "span":(99*M,N), "lift":(10,U), "base":(10*U,D), "a":(10,base),
    }
    # Small integer products not separately listed are dominated by powers.
    narrow_pairs = max(x.bit_length()+y.bit_length() for x,y in mult.values())
    pre_square = max(pw,after_x,before,gy,gx,mm,dot,radius,poly_val,den,near,gap)
    product_operands = max(pre_square,max(x for p in mult.values() for x in p))
    need(narrow_pairs <= 511 and product_operands.bit_length() <= 511,
         "pre-square width")
    need(total.bit_length() <= 1023, "gate accumulation width")
    return dict(max_non_square_operand_bit_sum=narrow_pairs,
                multiplicand_bits=product_operands.bit_length(),
                all_results_bits=total.bit_length(),moment_bits=mm.bit_length(),
                coefficient_bits=cmax.bit_length(),power_bits=pw.bit_length(),
                query_scaled_bits=before.bit_length(),transform_entry_bits=tr.bit_length(),
                transformed_y_bits=gy.bit_length(),transformed_xy_bits=gx.bit_length(),
                absolute_partial_dot_bits=dot.bit_length(),price_radius_bits=radius.bit_length(),
                denominator_endpoint_bits=D.bit_length(),numerator_endpoint_bits=N.bit_length(),
                pre_square_result_bits=pre_square.bit_length(),gate_gap_bits=gap.bit_length(),
                gate_square_bits=(gap*gap).bit_length(),gate_sum_bits=total.bit_length())


def certify(buf,d):
    prices,c,matrix,G,end = decode(buf,d)
    r = residuals(prices,c)
    n = d+1
    t = n*(n+1)//2
    lim = {p:A["ceiling"](p,d) for p in A["POLICIES"]}
    need(max(x["credits"] for x in lim.values()) <= 24576, "credit ceiling")
    need(max(x["slots"] for x in lim.values()) <= 15, "read ceiling")
    return dict(degree=d,table_sha256=sha256(buf).hexdigest(),polynomial_end=end,
                used_rom_bytes=end+48,rom_high_water=8048,stored_terms=t,
                moments_bytes=sum(map(sum,A["layout"](d))),
                coefficient_phase_slot_bound=4*t+4*n+64,
                integration_phase_slot_bound=t+2*15*8+96,
                residual=r,widths=widths(d,matrix,G,r),ceilings=lim)
