# Cancellation at two centers

This is a separate synthetic branch for a restricted signed attention family. At the exact relative Euclidean limit of 1/10 the two-center method certifies all 343 BF16-feasible requests among 603 distinct tests. Every other request has a verified representability obstruction. This is a result on a constructed panel. For an unbounded stream there is a separate sufficient theorem at valid completed block boundaries.

| Distinct requests | Total | Absolute 32-bit fraction | Center 0, Q7 | Either center, Q7 | Impossible in BF16 |
|---|---:|---:|---:|---:|---:|
| Alternating binomial signs, orders 1–6 | 402 | 130 | 188 | 188 | 214 |
| Tail after equal-key cancellation | 161 | 123 | 123 | 123 | 38 |
| Exact zero | 7 | 7 | 7 | 7 | 0 |
| Crossing at ln 2 | 33 | 5 | 3 | 25 | 8 |
| All | 603 | 265 | 321 | 343 | 260 |

Center 0 recovers 58 cases lost by the absolute bracket and loses two. The second center recovers those two and 20 others. Q192 at center 0 also certifies 343, as an ablation only. The proposed router uses the first certified Q7 proposal, trying center 0 then ln 2. The worst delivered relative error on this panel is at most 6.3140116119595%. A new permutation of each case preserves decisions, chosen words and independently checked error bounds. Q7 means seven fractional bits in the smooth exponential factor alone.

## Score model and certificate

Use keys (j,b) with j an integer from −144 to 0 and b an integer from 0 to 6. These are BF16-exact. The score is j ln 2 + bt with t=T/A, A=2^149, |T|≤A. Thus the query model includes an exact logarithmic coefficient. Let X=exp(|t|). For negative t reverse the seven bins after factoring out exp(6t). For each bin accumulate exact counts and signed BF16 value vectors weighted by 2^(144+j). Values are in [−1,1]^64 and stored as integers in units of 2^−133. The target in these units is the ratio of two degree-at-most-six polynomials N(X)/D(X) with positive mass. Every update is additive, including exact cancellation of opposite signs. No early conversion of tiny weight terms to BF16 is allowed.

The danger at a root is rounding X nearly to 1 or 2 before evaluating N. Use phi(u)=(exp(u)−1)/u with phi(0)=1. For |u|≤1, the degree-six Taylor polynomial for phi can be evaluated by starting at 1 and replacing c by 1+uc/(j+1) for j from six down to one. Round each step to a multiple of 1/Q, Q=128. With round-to-nearest-even the propagated rounding error is bounded by (e−1)/(2Q)<7/(8Q). The omitted terms contribute at most 2/8!<1/(8Q). Hence the factor error is below 1/Q. The separate high-precision comparison uses degree 48 and Q=2^192 with the same argument.

For center 0 use u=|t|, form X around 1+u c and take radius u/Q. The lower factor can be clipped to 1. For the second use L=floor(A ln 2) and u=|t|−L/A, forming X around 2(1+u c). The log pin is verified by summing 70 terms of twice the atanh series at 1/3 with a geometric tail. Because 0≤ln 2−L/A<1/A and u<1/3, using 2(|u|/Q+2/A) below and 2|u|/Q above covers the log floor and all factor error. Intersect with [1,3] and clip the proposed center to that interval. The factor error shrinks with the displacement from the selected anchor.

For an interval [l,h] set X=(l+h w)/(1+w), w≥0. Multiply (D,N) by (1+w)^6 and clear a common positive scale. Write the resulting coefficient pairs as (D_k,N_k). Every D_k is positive. The normalized target is a convex combination of N_k/D_k with weights proportional to D_k w^k, including the limiting endpoint. For the delivered integer BF16 vector z verify 100 ‖D_k z−N_k‖² ≤ ‖N_k‖² for all seven pairs. The good set of real targets is a ball, as completing the square gives ‖99y−100z‖ ≤ 10 ‖z‖. Thus all true targets pass. The zero target requires z=0. The absolute comparison uses an independently generated outward interval for X on the 2^−32 grid and the same coefficient test.

## Arbitrary-length class, with a strict block grammar

Choose a fixed center a∈{0,1}, order r=1,…,6 and BF16 prototype v with each nonzero coordinate of magnitude between 1/4 and 1. Each block has 2^r rows in any order. For b=0,…,r require exactly binomial(r,b) copies with key (j−ab,b) and value (−1)^(r−b) v. The shift j can change at each block subject to the key limits. Every completed block contributes a positive scalar times the same pair of polynomials. Their normalized ratio, at every nonempty prefix ending on a valid block boundary, is exactly

    y = v tanh((t−a ln 2)/2)^r.

A parser can discard completed blocks. Keep seven counters, one shift, one order byte, status bits and the prototype. Query one canonical block only. Incomplete prefixes decline, and malformed inputs poison the parser. This avoids a growing count through the grammar and boundary restriction. It says nothing about unrestricted streams, arbitrary cancellation patterns or guaranteed output after every token.

**Center 0.** For t=0 all signs cancel exactly. For 2^−19 ≤ |t| ≤ 1 let u=|t|, d=X−1 and f(d)=d/(2+d). For d at either outward endpoint, the ratio of the proposed f to the endpoint f lies between 128/129 and 128/127, since the proposed factor is at least one. The proposed f is at least u/3. Every nonzero proposed coordinate is normal since (2^−19/3)^6/4>2^−126. Direct BF16 rounding costs a relative 1/256 at most. Thus the relative error is bounded by (257/256)(128/127)^6−1 < 5.228%.

**Center ln 2.** For 0 ≤ t ≤ 1 and |t−ln 2| ≥ 2^−18 use u=t−L/A. Write U=X/2 and f(U)=(U−1)/(U+1). The proposed Uhat and each endpoint U are within h|u|, h=1/128+2^−129. Indeed |u|≥2^−18−1/A. The smooth factor is increasing by its integral representation and is at least 1/(2 ln 2)>5/7 on the displacement domain. Therefore |Uhat−1|≥(5/7−1/128)|u|, even after clipping to [1/2,3/2] since |u|<7/10. The sign is preserved. The relative deviation of proposed f from either endpoint f is at most

    2h / ((3/2)(5/7 − 1/128 − h)) < 3/200.

Here |f(Uhat)|>2^−20, so all nonzero proposed coordinates are normal. The rounded error is bounded by (257/256)(203/200)^6−1 < 9.772%.

For both proofs, the Bernstein coefficient ratios for the canonical block are signed products of r endpoint factors times v. This follows by expanding (X−2^a)^r and (X+2^a)^r after the substitution. Degree elevation multiplies both by (1+w)^(6−r) and therefore preserves containment. For reversed bins at center 0 there is an additional common X^(6−r), again with nonnegative transformed coefficients. The same product bounds thus certify every tested coefficient. Both proofs include actual output rounding. Outside these sufficient regions the exact integer gate still decides.

The finite parser tests include 768 and 288 completed blocks respectively, plus 15,360 and 5,760 abstentions on incomplete prefixes. The completed-prefix results can be verified from a single canonical block due to the algebra above.

## Bit ledger and audit

- Finite grouped path up to 65,536 physical rows. Seven unsigned mass lanes of 21 bytes each and 7 × 64 signed value lanes of 37 bytes each. Mass ≤2^160, signed magnitude ≤2^293. Add a three-byte count and one status byte for 16,727 logical persistent bytes. A separately pinned 19-byte log constant is shared. The checked count cap refuses overflow. A canonical shifted block can be formed in the same lane budget.
- For the unbounded grammar, each fixed-center parser needs 138 logical bytes including the 128-byte prototype. The shifted one also uses the shared 19-byte constant. Two parsers are not required for a single fixed grammar. Input, output and temporary gate storage are separate. Query T fits 19 signed bytes. The construction uses exact u numerators and never rounds them to Q7.
- For either Q7 anchor use common scale H=2^156. Each positive multiplier in a control is at most 20·3^6 H^6 < 2^951. Thus D<2^1111, each |N|<2^1244, and 100 times the sum of 64 squared differences fits below 2^2503. A 2,560-bit comparator budget suffices, with ordinary multiword operations. The Q192 comparison uses a separate 4,800-bit ceiling. All Python calculations use arbitrary precision to emulate bounded values. The widths are analytical bounds, not native performance measurements.
- The dense oracle rebuilds inputs from raw words with direct outward Taylor enclosures of exp(bt), 260 terms past the constant and 1,024 fraction bits. It tests every candidate and independently bounds all BF16 outputs using the two representable neighbors around a point in each target interval. If a closer value exists its distance cannot beat the interval lower bound from those neighbors. Exact score-class cancellation proves true zeros. An initial oracle run stopped on a zero-straddling interval, prompting the exact-zero check. Seven overlapping crossing probes were removed before reporting unique requests.
- Distinct code paths share synthetic input generation and a common task specification. The parameter choices were developed on these cases. There is no held-out or native result. The benchmark evaluates comparison branches eagerly, including Q192 for ablation. The delivery decision uses only the two Q7 branches.

## Replay

From this directory use fresh output paths and Python 3.12 with standard libraries.

```sh
out=$(mktemp -d)
python3 -IBS run.py "$out/results"
python3 -IBS shifted_blocks.py "$out/shifted_blocks.json"
cmp evidence/summary.json "$out/results/summary.json"
cmp evidence/verdicts.csv "$out/results/verdicts.csv"
cmp evidence/shifted_blocks.json "$out/shifted_blocks.json"
```

The query column stores T in units of 2^−149. The output field contains 64 ordered BF16 words in hex for accepted requests. Maximum errors use outward units of 10^−15.
