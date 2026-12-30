# Lantern 2.5 • Tighter bounds on the same 500 bytes

**CPU research branch · 28 Dec 2026 · Real V72 HOLD**  
The primary weighted variant recovered 190 of 235 fresh requests that previously needed detail shards. The centered comparison recovered 215. All readers delivered all 1,040 requests eventually. A separate experiment after scoring recovered the remaining 45 or 20 by applying a second check to the same root. This measures less access to summaries. It establishes no hardware speedup.

## What was held constant

Use the scalar contract in staged_scalar/parent/PROOF.md. There are 2,048 signed rows, scalar key and four value ticks each in [−128,128], nonzero integer query tick |q| ≤ 16. The gate tests the actual BF16 words at the inclusive squared threshold $100\|y-z\|^2\le\|y\|^2$. Reserve the same 171,665 logical bytes and charge up to 24,576 units under the corrected v2.4 numerical meter. Limit requests to 15 summary reads, two raw pages and ten gate attempts. The prototype uses no raw reads after sealing and at most nine summaries. Setup and seal validation are separate from query charges. All competing v2.5 roots use 500 payload bytes and 12 bytes of zero padding. The baseline stores a radius exponent. The other four use that byte for an integer bound, so the version and method must travel with the stream. The common table remains at Q128. Use the same raw physical rows for every method.

## Frozen results

PLAN.md and pins.json precede the one local seed in draw.json. No third-party timestamp. Four related one-coordinate constructions at each support radius from 64 to 128 receive both signs at query magnitudes 15 and 16. Stream order, placement, signs and multiplicity are seeded. Each family has 65 streams, hence 260 correlated requests. All coefficients are charged in the actual numerical kernels. Scores include failed attempts and fallback. Columns show totals over the new requests.

| Reader | First gate | Detail needed | Final YES | Credits | Floor divisions |
|---|---:|---:|---:|---:|---:|
| Cobalt selective | 805 | 235 | 1,040 | 1,211,182 | 6,459 |
| Common scale, old radius | 805 | 235 | 1,040 | 1,161,742 | 1,275 |
| Exact support | 916 | 124 | 1,040 | 1,048,549 | 1,164 |
| Weighted, primary | 995 | 45 | 1,040 | 955,558 | 1,085 |
| Centered, comparison | 1,020 | 20 | 1,040 | 962,943 | 1,060 |

Weighted wins on total credits. Centered wins on first-gate coverage. On the new set 12 and 14 accurate answers respectively changed from the Cobalt words. Neither lost an approval. Centered held at the first gate only for the needle family, at |q|=16 and radii 109 through 128. Parent and draw populations should stay separate. The latter deliberately concentrates on a difficult near-cancellation pattern.

We reproduced Cobalt selective on all 2,432 older requests, matching total credits, divisions and root count per panel. All 256 requests of Cobalt's separate unseen ledger matched row-wise in input, tree, words, stage and charges. All five readers retained 2,416 prior root successes and held the 16 unrepresentable cases. Across all 3,472 requests, weighted used 3,913,240 credits and 6,301 divisions vs Cobalt's 4,342,810 and 28,615. Per-query maxima for weighted were 12,634 and four. No false deliveries observed.

## The complete numerical binding

The original v2.4 standalone checkroot checked the root. Earlier full comparisons also checked the underlying tree through independent23. seal25.py now reconstructs all 31 slots, including merged fallback slots 8 through 15, half histograms, signed residuals, coefficient bytes, flags and padding. It uses the two physical halves, validates the tick domain, computes prefix quotients backwards, checks convolution and reconstructs the selected factor order and shift. It returns the immutable verified bytes. To run a new reader, call reader25.bind(raw,m,tree,mode,rom) once per immutable seal with the correct method and trusted ROM. The returned callable takes a query. For the original A13 at layer cap 13 or Cobalt, call seal25.validate(raw,m,tree,mode) before using the corresponding original reader. Only use the returned bytes. The mode must come from trusted experiment context. An arbitrary digest cannot prove correct sealing. Different physical streams with the same summaries can each validate, so record identity separately when needed.

All 7,512 complete seals passed across six formats (including A13, whose root payload is 485 bytes) and 1,252 stream records. The test altered four byte positions in each slot on 24 selected trees. All 2,976 changes were rejected. The gate and readings use audited immutable bytes. Every sealed box and output in the comparison was checked with the prior rational interval reference and exact corner predicate. A separate 120-digit Decimal reference with radius one on a $10^{112}$ grid and integer checks verified all 17,280 YES deliveries and their saved upper bounds. The independent bound uses exact coefficient cancellation for zero residuals. The other 80 decisions were 16 impossible cases repeated across five readers. Those use $1.1\|y\|<2^{-133}$ and nonzero y. The physical check reuses input generators and trusts Decimal's correctly rounded exp. An initial diagnostic using independent numerator and denominator boxes alone could not prove a reported zero bound. The final diagnostic checks every key's residual in that case.

## Why the finer radius is sound

For each nonzero quotient after the exact factors $(1-X)^p$, let $b_k$ be its signed mass, $2^a\ge\sum|b_k|$ its dyadic scale, h the anchor and $x_k=(k-h)/128$. Always constrain $|x_k|\le1$. Weighted stores the smallest positive integer R satisfying

$$2^a R^{19}\ \ge\ \sum_k |b_k|\,|k-h|^{19}.$$

It can be smaller than the actual support radius. Use it only in the order-19 tail. The geometric ratio bound still uses the maximum actual displacement, hence at most $4/20$. With $z=R|q|$, the tail in coefficient units is bounded by

$$\left\lceil \frac{5\,2^{38}z^{19}}{304\,W\,128^{19}}\right\rceil,\qquad W=4^{18}18!.$$

Keep the full 28 units for coefficient rounding. The first 1,003 positive z have tail 1. For the rest, replace the fraction inside the ceiling by $25441633801 z^{19}/2^{224}$. All 2,048 integer cases including the short branch match exactly. The addition chain uses powers 2,4,8,16 and a final multiply by the square, the base and the constant. The implementation explicitly meters each numerical step. By carrying the common scale $W2^{192}$ from Horner through every coordinate to the homogeneous gate, both endpoint divisions per nonzero column also disappear. The remaining divisions propose BF16 words. The detail path still uses Q128.

With fixed h the W-scaled exact endpoints lie inside the old outward-divided endpoints. Multiplication by the same fixed-sign interval and directed rounding preserve containment because the finer grid refines the coarse grid. Radii are nested coarse ≥ support ≥ weighted. All 10,416 adjacent box inclusion checks passed. This argument concerns boxes only. Selecting new BF16 proposals can still change verdicts. The centered comparison changes h when support width exceeds 128. It minimizes the convex signed-coordinate distance cost $\sum |b_k||k-h|^{19}$ over feasible integer centers with the leftmost tie, so no box inclusion is assumed. Sealing uses ternary search and the checker uses discrete bisection.

## Exploratory second check on the same moments

After scoring, we reduced powers 19 through 26 modulo the monic polynomial $2T_{19}(z/2)$ with $z=2x$. The normalized Chebyshev residual has magnitude at most two for $|z|\le2$. If $2T_{19}(z/2)=z^{19}+\sum_{j<19}c_jz^j$, generate missing scaled moments online by $M_n=-\sum_{j<19}c_j M_{n-19+j}$, starting at $M_j=2^j C_j$ for the nineteen stored coefficients. The coefficient of the polynomial rather than a new measurement supplies each recurrence weight. Define $L(v)_n=\sum_{j<19}|c_j|2^{j-19}v_{n-19+j}$. Quantization growth starts at $A_j=1$ with $A_n=L(A)_n$. The normalized power-reduction error starts at $B_j=0$ with $B_n=2^{-18}+L(B)_n$. Summing the weighted errors and the remaining exponential tail gives, in stored units,

$$\sum_{n=0}^{26}\frac{4^n}{n!}\left(\tfrac12 A_n+2^{38} B_n\right) + 2^{38}\tfrac54 \frac{4^{27}}{27!}<27.300+3.605+0.569<32.$$

fold.py checks these bounds exactly. Use scale $8^{26}26!\,2^{96}$ for the second box. The cost includes both attempts. The same decoded root stays in workspace. Eight extra moment slots and a small polynomial state fit the earlier scratch allowance. The meter enforces the 1,023-bit magnitude limit on every executed step.

The centered reader's remaining 20 cases and the weighted reader's 45 all passed from the root at the second attempt. These overlap. Total fresh charges after replacing detail with this retry were 975,571 credits and 1,060 divisions for centered or 983,202 and 1,085 for weighted. This trades additional arithmetic for fewer summary reads. One centered and two weighted words changed at the vector level versus their own previous fallback. The 16 impossible requests still required detail then held, adding 28,362 credits and 16 divisions per method across those requests. This is post-hoc and needs a new frozen challenge. The earlier 120-digit audit covers the frozen records. Retry boxes and words were checked separately by the rational referee and 32-corner predicate.

## Reproduce

From the package root on CPython 3.12.16, choose absent staging and output directories. Cobalt's original driver is imported with the v2.4 modules on the path. Neither original package is modified.

    python3 -IBS unpack.py staged_scalar
    python3 -IBS scalar/replay.py staged_scalar/parent staged_scalar/swarm new_run
    cmp new_run/paired.csv scalar/observed/paired.csv
    cmp new_run/summary.json scalar/observed/summary.json
    python3 -IBS scalar/words25.py staged_scalar/parent staged_scalar/swarm new_run | cmp - scalar/words25.json
    python3 -IBS scalar/fold.py staged_scalar/parent staged_scalar/swarm new_run | cmp - scalar/fold.json

The setup timings in times.csv vary with CPU load. Shared input construction and per-method preparation are separated from the offline checks. No resident-memory measurement, end-to-end speed or unrestricted attention conclusion follows.
