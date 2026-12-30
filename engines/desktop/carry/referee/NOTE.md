# Scalar BF16 referee

The offline audit starts with the full 20,480-byte original store. Its only prior project inputs were the mathematical contract in the Contract section of the earlier referee note, that note's method description, and the earlier comparison rules. It imports no reader or earlier numerical code. Its work and caches are separate from online budgets. It cannot establish that an online method followed its access rules.

## Interface

Call `reference(raw_bytes, q)` with exactly 2,048 little-endian `<5h` rows in a Python `bytes` object. Each integer key and value tick is in [−128, 128]. The nonzero query tick is in [−16, 16]. Word vectors and endpoint vectors accept lists or tuples of four Python integers. Scales are positive integers.

| Member | Meaning |
| --- | --- |
| `closest` | Four nearest-even BF16 encodings, or `None` if rounding remains unresolved |
| `feasibility` | `POSSIBLE`, `IMPOSSIBLE` or `UNDECIDED` for some finite BF16 delivery |
| `check(words)` | Verdict `PASS`, `FAIL` or `UNCERTAIN` plus a binary64 upper bound on relative error, or `None` for an unresolved result or a nonzero vector against zero |
| `verify(status, words=None)` | Checks the actual words for a claimed `PASS`. A `HOLD` without words stays `HOLD` |
| `contains(dlo,dhi,nlo,nhi,scale)` | All five closed intervals contain the unnormalized mass D and four numerators N in integer value ticks |
| `contains_y(lo,hi,scale=1)` | All four closed intervals contain the physical components N/(128D) |
| `contains_y_at(j,lo,hi,scale=1)` | As above for a single component, indexed from 0 |

Divide each supplied endpoint by its scale. Reversal or established exclusion returns `False`. Remaining overlap after refinement raises `ArithmeticError`. Malformed requests, nonfinite words and inconsistent delivery fields raise `ValueError`. Both zero signs are accepted. Exact zero rounds to positive zero. A tiny negative coordinate can round to negative zero.

## Arithmetic

For x = qk/512, form the diagonal Padé polynomials

    P_m(x) = Σ_{j=0}^m (2m−j)! x^j / [j! (m−j)!].

Their recurrence uses P₀ = 1, P₁ = 2 + x and P_m = (4m−2)P_{m−1} + x²P_{m−2}. Multiplying each degree by 512^m permits exact integer evaluation. P₂ and P₃ are positive on [−4,4] by direct inspection, so all later denominators are positive there. Repeated integration by parts gives

    e^x P_m(−x) − P_m(x)
        = (−1)^m x^(2m+1) / m! · ∫₀¹ e^((1−t)x) t^m (1−t)^m dt.

Consequently adjacent even and odd fractions bracket e^x. The lower fraction has even degree for positive x and odd degree for negative x. The recurrence gives an absolute cross-product difference of 2|qk|^(2m−1) at degrees m and m−1 after integer scaling. When this gap divided by the denominator product reaches one grid unit or less, round the lower fraction down and the upper up. The grid uses 192, 384, 768, 1536, 3072 and finally 4096 fractional bits as needed. The zero code has weight exactly 1.

Pool only equal keys, multiplying counts and signed tick sums by outward weight bounds. A coordinate whose mean is identical in every key group has an exact rational value. This covers per-key cancellations and exact halfway cases. Otherwise both enclosing endpoints must produce the same nearest-even encoding. The squared Euclidean error separates by component, so failure of the nearest vector establishes impossibility. An unresolved nearest word or unresolved gate yields `UNDECIDED`.

Decode each delivered BF16 as Z units of 2^−133. With A = 2^126 N, compare integer bounds on 100‖ZD−A‖² and ‖A‖², accepting equality. The all-zero target accepts only zero. For overlapping bounds, an additional identity check writes the difference as a polynomial in T = exp(q/512), shifting key exponents by the minimum key. This rescales the difference by a positive factor. A power of two larger than the sum of absolute coefficient bounds serves as an evaluation point. A zero result implies all coefficients vanish by successive reduction modulo that radix. A nonzero result provides no sign information at T. Interval refinement then continues. The floating error field uses an integer square-root ceiling on a binary grid only after the verdict.

## Local controls

Run from this directory, sequentially, in the tested Linux environment.

```bash
umask 077
export TMPDIR="$PWD"
taskset -c 1 python3 -IBS controls.py
taskset -c 1 python3 -IBS -O controls.py
taskset -c 1 python3 -IBS controls.py --throughput
```

Both control receipts record 172,731 checks, including exhaustive finite decoding and adjacent midpoint tests through ±1. The decimal comparisons use independent numerical arithmetic. A separate deliberately limited 24-bit copy checks unresolved outcomes. One early test incorrectly assumed sign symmetry for the order-13, amplitude-2 finite difference. A direct decimal evaluation gave −0.494 and +0.506 subnormal units for opposite query signs. The corrected test keeps both outcomes. A varying four-word target with exact equality uses A = 32, B = 16(1+t), t = exp(q/4), D = A²+B², P = A²−B² and Q = 2AB. Its first two target ticks are (100+10P/D,10Q/D). The identity P²+Q² = D² gives equality for delivery (99,0) ticks, with zeros appended.

The separate throughput receipt records a single local CPU sizing run on 64 generated stores × 32 queries, starting each strategy with empty caches. Default grouping took 0.926 CPU seconds, forced regrouping including cache clearing took 3.848, and default grouping with 2,048 immediate delivery rechecks took 0.964. Data generation took 0.296 seconds separately. All closest-word digests matched. The caches retain at most four original stores, 24 grouped query results and 8,192 weight enclosures. These synthetic diagnostics establish neither reader performance nor outcomes on any scored panel.
