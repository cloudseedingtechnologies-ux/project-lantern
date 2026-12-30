# Side • independent BF16 nearest-even holdout

This panel separates the closest BF16 encoding from the exact 10% accuracy requirement. The challenge author inspected no new reader or prior trial outcomes. All physical streams are generated anew. The only calibration targets were prescribed mathematical midpoints. A 32-byte seed controls ordering, reflections, signs, some placements and multiplicities. Draws use SHAKE-256 with deterministic modulo reduction for variation. Every stream has four diagnostic queries and all 32 legal nonzero queries are evaluated. Treat the 1,024 requests as correlated mechanism tests.

## Files and evidence

* generate.py and data.json are the only generator inputs besides the seed. The lead received both pins before opening the holdout. calibrate.py builds the same table in a fresh directory. It reuses a difference-product construction with new rounding targets. Decimal values propose coefficients only.
* verify.py reads raw rows independently in external mode. It reports nearest words using the sign of a nonzero underflow, positive zero for exact zero, exact tie coordinates, 10% feasibility and each legal one-coordinate BF16 neighbor. A vector differing solely by a signed zero is numerically identical. Report signed-word and value disagreements separately. The independent checker is an offline witness with no claims on reader cost.
* verify.log is a 32-zero-byte-seed pilot. controls.py checks an in-memory external-directory replay, independent bit-level rounding, all supplied neighbor error bounds and three negative controls. controls0.py and controls0.log preserve a diagnostic harness failure. It had discarded interval data before a mutation test. A separate copy fixed the harness. No frozen generator change followed.
* The verifier inventory covers the independent source and pilot evidence. SHA256SUMS covers the whole folder excluding itself.

## Fixtures

| Indices | Purpose |
|---|---|
| 00–11 | Six pairs at both sides of a BF16 binade transition. Supports 2, 8, 16, 32, 128 and 256. With m rows per key, sums 511 and 514 give the two midpoints bracketing 4/m. Signed differences perturb both, with a separate tiny signal and a held high tie. |
| 12–19 | Four pairs with unequal key multiplicities. Multiplication by A X^h − (A+1) gives a sign crossing at q = (512/h) log(1+1/A), where X = exp(q/512). Reversing coefficients reflects the crossing. The witness requires flips on opposite lanes between consecutive magnitudes 2–3, 5–6, 6–7 and 14–15. |
| 20–29 | Five pairs targeted at 0.5, 127.5, 255.5, 257 and 511 in least BF16 units. Query magnitudes 1, 2, 3, 6 and 12. Offsets 2^(−155), 2^(−111), 2^(−87), 2^(−45) and 2^(−15), each verified to within one sixteenth of its requested size. Other lanes include exact ties, exact zeros, signed copies and masked coordinates. |
| 30–31 | Controls at one key and at all 257 keys. These cover the minimum attainable positive BF16 midpoint, even/odd rounding choices and exact zero. |

For streams 00–19, each of the 320 pair–tick comparisons must change two adjacent nearest words. The checker also independently proves each stream's nearest vector passes the partner's 10% test. This yields 640 valid but non-nearest substitutions. The signed midpoint and reflection tests include all ticks. They do not estimate frequency on natural data.

## Exact ties on this physical grid

Write n_k for the number of rows at key k and s_k for the signed value-tick sum in one lane. If a rational target r is attained at nonzero integer q, then

    sum_k (s_k − 128 r n_k) X^k = 0,     X = exp(q/512).

After multiplying by a power of X this is a polynomial with rational coefficients. By Hermite–Lindemann, X is transcendental. Thus all coefficients vanish. Conversely these equalities suffice for all queries. In particular 2^18 r is integral, since 2,048 rows contribute. One occupied key can realize every such r in [−1,1] by distributing the required integer sum over bounded ticks.

A positive normal BF16 midpoint in the binade of exponent e has form (2j+1) 2^(e−8), 128 ≤ j ≤ 255. Thus e ≥ −10 is necessary and sufficient for grid feasibility, and each occupied key must have multiplicity divisible by 2^(1−e). No subnormal midpoint is exact in this model. There are 1,280 attainable positive midpoint magnitudes, from 257 × 2^(−18) to 511/512. This gives a cheap exact-tie test at seal time by comparing key means. Absence of an exact tie alone does not tell which side of a near tie to use.

## Numerical proof and pilot

The witness encloses exp(t/512), |t| ≤ 2048, using the degree-192 Taylor sum with denominator 512^192 × 192!. Twice the absolute first omitted term bounds the remainder since the successive ratio is at most 4/194. It ranges the signed numerator and positive denominator and computes outward intervals for Y = 2^133 y with 448 fractional bits. Constant per-key ratios use exact arithmetic. Binary search of the BF16 magnitudes through one establishes nearest-even words. A lower bound on the sum of 200 ZY − 100 Z² − 99 Y² proves feasibility for integer BF16 units Z. A strictly negative upper bound for the nearest vector excludes all vectors. Any ambiguity aborts. The controls also compare outward squared error to inward squared norm for every accepted one-coordinate neighbor.

The zero-seed pilot found 1,000 feasible and 24 impossible requests, 1,184 tied coordinates and 8,000 legal single-coordinate non-nearest substitutions. Every feasible request had eight such neighbors in the pilot. The control suite checked 97,536 signed rounding probes and rejected a wrong digest, a mismatched binade pair and a split calibrated pair. These are pilot observations, separate from the lead's locked trial.

Codex Cloud, Python 3.12.14, single CPU core 1, nice 19. Commands run in this directory, with the final command pointed at an external copy of streams.json and streams.xz.

    sha256sum -c SHA256SUMS
    sha256sum -c VERIFIER.sha256
    taskset -c 1 nice -n 19 python3 -IBS verify.py | cmp - verify.log
    taskset -c 1 nice -n 19 python3 -IBS controls.py | cmp - controls.log
    taskset -c 1 nice -n 19 python3 -IBS verify.py --full /path/to/raw-directory
