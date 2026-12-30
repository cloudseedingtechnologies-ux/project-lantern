"""Direct mathematical comparison of local receiver states. No producer or search runs."""
import json
import math
import sys
from fractions import Fraction as Q
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "limits")]
from families import twins
import endpoints as E
import trial

R = E.R
POLY = R.coeffs(E.ROOT / "sources")
ZERO = (0,)*64


def check(ok, name):
    if not ok:
        raise ValueError(name)


def moments(rows, k, pad, a):
    # Compare every coefficient of the true exponential sums as polynomials in exp(1/32).
    c = k//2
    table = [[0]*65 for _ in range(k+1)]
    for (x, h, l), b, v, m in rows:
        check(h == l == 0 and 0 <= x+c <= k, "score")
        for i, t in enumerate((1,)+v):
            table[x+c][i] += m*t
    t = 3*a if abs(a) == 1 else 2*a
    for j, data in enumerate(table):
        q = math.comb(k, j)
        check(data[0] == 2*q + 4*(pad != 0 and j == c), "denominator")
        check(data[4] == t*q*(-1)**(k-j) and
              not any(data[1:4]+data[5:]), "numerator")
    for d in range(k+1):
        u = sum(row[4]*(j-c)**d for j, row in enumerate(table))
        check(u == (0 if d < k else t*math.factorial(k)), "finite difference")
    # Remaining 60 raw columns vanish. U=0 was checked by the coefficients.
    check(all(v[4:] == ZERO[4:] for _, _, v, _ in rows), "raw support")
    return [[sum(m*v[i]*v[j] for _, _, v, m in rows)
             for i in range(4)] for j in range(4)]


def inspect(rows):
    st, meta = R.seal(rows, POLY)
    check(type(st.side) is R.Half and st.side.bits == 3 and not st.side.paired
          and not st.sw and len(st.blobs) == 6489 and meta["arm"] == "angular", "route")
    # Includes every actual field and the ordered keys, masses and pair indices.
    state = dict(vars(st), side=vars(st.side))
    order = sorted(range(len(rows)), key=lambda i: (rows[i][2], *rows[i][:2], rows[i][3]))
    q = (("private", "synthetic", len(rows), 0, 1, 0), (1, 0, 0), (0,)*61)
    x = next(st.queries([q]))
    check(not any(x.Z) and not any(st.U), "zero proposal")
    packet = E.seal(rows, st)
    if packet != b"\x00":
        check(E.decode(packet, st) == [list(rows[i][2]) for i in order], "endpoint decode")
    return (state, order, x), packet, st


def bf16(w):
    e, m = divmod(w, 128)
    return (128+m)*Q(2)**(e-134) if e else Q(m, 1 << 133)


def grid(k, pad):
    # Tight outward rational bounds on L. Tail ratio after term 25 < 1/2.
    r = sum(Q(1, 32**j*math.factorial(j)) for j in range(25))
    s = r + Q(2, 32**25*math.factorial(25))
    def scale(x, y):
        return (x-1)**k / (16*((1+y)**k + 2*bool(pad)*y**(k//2)))
    lo, hi = scale(r, s), scale(s, r)
    check(Q(2)**-126 < lo < hi < 1, "normal nonzero target")
    # Monotone on each side of the real minimizer. Only two words can win.
    x, y = 0, 0x7f7f
    while x+1 < y:
        z = (x+y)//2
        if bf16(z) < Q(416, 29)*lo:
            x = z
        else:
            y = z
    check(bf16(x) < Q(416, 29)*lo < Q(416, 29)*hi < bf16(y), "adjacency")
    small = (1-bf16(x)/(16*lo), 1-bf16(x)/(16*hi))
    large = (bf16(y)/(13*hi)-1, bf16(y)/(13*lo)-1)
    check(small[1] < large[0] or large[1] < small[0], "unique BF16 optimum")
    low, high = min(small, large)
    check(Q(3, 29) < low < high < Q(11, 100), "strict discrete penalty")
    return dict(word=f"{x if small < large else y:04x}",
                error_ppb=[math.floor(low*10**9), math.ceil(high*10**9)])


def compare(k, pad, layout, family):
    aligned = family == "aligned"
    pair = (13, 16) if aligned else (-1, 1)
    a, b = [twins(k, t, pad, layout) for t in pair]
    if aligned and pad < 2:
        check([a, b] == [trial.aliases(t, k, bool(pad)) for t in pair], "original generator")
    g, h = [moments(rows, k, pad, t) for rows, t in zip((a, b), pair)]
    check((g != h) == aligned, "full raw Gram control")
    X, A, st = inspect(a)
    Y, B, other = inspect(b)
    check(X == Y and a != b, "direct equality of state, orientation and query")
    if layout == "split":
        check(not st.pairs and len(a)%2 == 1, "unpaired path")
    if layout == "unit":
        check(st.geo.LD == 0 and st.n == 2*len(st.pairs) == len(a), "same-value pairs")
    if aligned:
        # Exact ceiling of the largest original Gram eigenvalue, by the 2x2 block.
        check(st.geo.L == 512*st.n**2 + 17*bool(pad), "raw spectral ceiling")
    if aligned and not pad:
        check(A != B and len(A) == len(B) == 9, "endpoint distinction")
        for rows, bank, wrong in ((a, st, B), (b, other, A)):
            try:
                E.verify_tag(rows, bank, wrong)
            except ValueError as e:
                check(str(e) == "false endpoint declaration", "unexpected rejection")
            else:
                raise ValueError("swapped endpoint")
    else:
        check(A == B == b"\0", "no endpoint")
    return dict(family=family, k=k, pad=pad, layout=layout, rows=len(a), n=st.n,
                caps=[st.geo.L, st.geo.LD, st.geo.LT], pairs=len(st.pairs),
                endpoints=[A.hex(), B.hex()], raw_gram_equal=(g == h))


def controls():
    for pair in [(13, 16), (-1, 1)]:
        p, q = [R.seal(twins(6, t), POLY)[0] for t in pair]
        check(p.blobs != q.blobs, "degree six visible")
    for pad in (1, 2):
        def unguarded(t):
            data = [(a,b,v[:2]+(0,)+v[3:],m) for a,b,v,m in twins(7,t,pad)]
            return R.seal(data, POLY)[0]
        p, q = map(unguarded, (13, 16))
        check(p.keys != q.keys and p.m != q.m, "ordering leak")
    for k, layout in [(9, "split"), (8, "unit")]:
        for pad in (1, 2):
            for t in (13, 16, -1, 1):
                try:
                    R.seal(twins(k,t,pad,layout), POLY)
                except ValueError as e:
                    check(str(e) == "bounded input", "wrong rejection")
                else:
                    raise ValueError("over cap")


def main():
    check(11*13 < 9*16 and Q(16-13, 16+13) == Q(3, 29), "10 percent separation")
    records = [compare(k, p, "split", family) for family in ("aligned", "opposite")
               for p in range(3) for k in (7, 8, 9) if not (p and k == 9)]
    records.extend(compare(k, 0, s, "opposite") for s in ("whole", "unit")
                   for k in (7, 8, 9) if s == "whole" or k <= 8)
    controls()
    print(json.dumps(dict(equal_states=len(records), records=records, real_minimax=["3/29","1"],
        discrete_aligned=[dict(k=k, padded=p, **grid(k, p)) for k in (7,8,9)
                          for p in (False,True) if not (k == 9 and p)],
        controls=dict(over_cap_rejections=16, swapped_tags_rejected=6,
                      visible_at_degree_6=2, ordering_leak=2)), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
