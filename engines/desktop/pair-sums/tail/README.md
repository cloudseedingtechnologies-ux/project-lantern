# CPU proof of concept for dense BF16 fallback

**Synthetic, offline, exact tolerance 1/10. Real V72 remains HOLD.** This is a separate numerical prototype. It has no CUDA, router, storage, page-skipping or model code. It tests whether a cheaper checked path could exploit the structure of seven fallback calls sharing five K/V blocks. Cobalt / Neon's V2.4 `true_e2e_bench/lantern_v72_4_1_interleaved_odirect.cu` lines 2612–2651 reassemble dense K/V inside the fallback head loop. The prototype prepares one private, reusable K/V copy per group.

**Result.** The two checked paths each returned 32 PASS and 9 HOLD on 41 independent synthetic fixtures. All 32 delivered vectors met the independent error bound. All nine withheld trial vectors exceeded tolerance. The checked path covered all seven 8,196-row attempts in the five-group experiment. Its worst independent error upper endpoint was 0.198097% rounded outward. The separate eighth, impossible positive-tail case stayed HOLD.

## Replay

From the package root, with Python and NumPy already available, run

```bash
set -eo pipefail
python3 -IB tail/qualify.py | cmp - tail/qualification.json
python3 -IB tail/qualify.py --witness cancellation_0
python3 -IB tail/qualify.py --witness positive_tail_0
```

`qualification.json` matched byte for byte under CPython 3.12.14 with NumPy 2.3.5 and CPython 3.13.5 with NumPy 2.2.4 in this Cloud workspace. Every row records three SHA-256 digests of row-major little-endian BF16 word arrays, in Q, K, V order. Trial strings concatenate 64 four-digit hex words in coordinate order. A HOLD never delivers its trial. `--witness ID` reconstructs the full certificate including all retained earlier attempts. Optional final argument `bits` or `full` selects the bit ladder or fixed-width comparator. Proof hashes cover UTF-8 JSON with sorted keys, no whitespace, and compact separators. Verify using the input-bound replay, including the numerator and radius. Checking just a reported positive slack would be insufficient.

The historical timings use one CPU thread in this shared environment. Re-run with `python3 -IB tail/bench.py` and `python3 -IB tail/bench.py --reuse` for fresh measurements. Timing output is intentionally variable. Existing timing receipts stay untouched. The only dependency beyond the standard library is NumPy. No source archive is executed.

## Scope and release rule

Input consists of raw native `numpy.uint16` BF16 words for Q of length 64, and K and V of shape n × 64, with 1 ≤ n ≤ 32,772. Scale equals one. The target is

```
s_i = dot(Q, K_i)
g_i = max(s) − s_i
y = Σ exp(−g_i) V_i / Σ exp(−g_i).
```

All supplied rows participate. Treat the stored words as exact. There is no extra 1/16 value scale here. Nonfinite inputs or malformed packets raise ValueError before delivery. Processing errors must also stop delivery. The only successful return is `result == "PASS"` with `delivered` present. The trial uses direct round-to-nearest, ties-to-even of a rational center to BF16. Qualification covers the final vector's relative L2 error. Correct rounding of each unknown real coordinate, a normalized per-weight certificate, other formats, external observation, omitted pages and performance on physical hardware remain outside this proof.

## Why the gate works

**Scores.** In units of 2^-133 every finite BF16 value is an integer. A normal with exponent field e and fraction f has magnitude (128+f)·2^(e−1). Subnormals use magnitude f. Each input can drop a common power of two exactly. If the reduced operand widths sum to at most 56, every 64-term signed product sum has absolute value below 2^62 and every score difference below 2^63. Wider inputs use Python arbitrary-precision integer products on bounded row blocks. The score computation retains cancellation even when opposing products have enormous exponents. Shift the exact gap with saturation to obtain min(floor(2^24 g), 2^29). Exact maxima are tracked separately.

**Weight bounds.** The table builder in `certified.py` starts at t=2^-24. The alternating series brackets exp(−t) between 1−t+t²/2−t³/6 and 1−t+t²/2. Products of positive intervals can be rounded down at lower endpoints and up at upper endpoints. Repeated squaring at 96 fractional bits builds the powers for steps 1, 2^10 and 2^20 in grid units. Table accumulation and projection to 31 fractional bits preserve enclosure. Three lookups split a 29-bit index into 10, 10 and 9 bits. For a grid cell m, use the upper endpoint at m and the lower at m+1. The low table includes its carry entry. This follows from monotonicity of exp(−g). Exact maxima are [1,1]. For g≥32, [0,2^-31] suffices since e>2. All fixed-point table products, including upward bias, stay below 2^63. The bitwise comparator builds the same enclosure one power of two at a time using 30 binary positions for the carry.

**Accumulation.** With weight brackets [l_i,h_i]/2^p, work in denominator units 2^(p+1). Let v_i be the exact integer value vector. Use

```
N = Σ(l_i+h_i) v_i             d ∈ [2Σl_i, 2Σh_i]
R_j = max_i |v_ij| Σ(h_i−l_i)
```

The real numerator lies in the coordinate box N ± R. If necessary tighten R_j to Σ(h_i−l_i)|v_ij|. On at most 128 rows one may group equal **exact** scores first, replacing the sum of absolute values by the absolute group sum for their shared weight. This proves exact cancellation when appropriate.

A single integer projection is allowed only when n · max|reduced v| · 2^(p+1) ≤ 2^63−1. Reducing p requires downward and upward rounding of the corresponding interval endpoints. Unresolved instances retry at full precision. The fixed-width path uses signed magnitude limbs of at most 15 bits, so each sum of absolute products is bounded by 32,772 · 32,767 · 2^32 < 2^63. Reassemble limbs in unbounded Python integers. Division of the signed center uses integer quotient and remainder followed by one RN-even step, including subnormals.

**Very long tails.** If crude tail intervals block certification, omit saturated terms only from the next proposal and charge all of them to its proof. In units 2^384, charge each omitted row by 2^(384−min(384,floor(g_i))). This is a positive upper bound because exp(−g_i) ≤ 2^-floor(g_i). Extend the denominator upper bound by the total and each numerator radius by the total times its column's maximum absolute value. A tiny positive mass can never be discarded as an exact zero by this step.

**Final BF16 gate.** Denote by Z the proposed BF16 vector in integer lattice units. For actual numerator X and positive denominator d, the squared relative condition is equivalent by expansion to

```
||99 X − 100 d Z||² ≤ 100 d² ||Z||² .
```

For a fixed d the maximum left side over the box is Σ(|99N_j−100dZ_j|+99R_j)². Subtract the right side. The resulting function of d is convex because its quadratic coefficient is 9,900||Z||² and the remaining nonsmooth terms are nonnegative multiples of absolute affine functions. Its maximum on the closed denominator interval occurs at an endpoint. The smaller of the two right-minus-left integer slacks must be nonnegative. Equality passes. A zero answer requires a proved zero numerator. An inconclusive bound yields HOLD.

## Independent verification and controls

`oracle.py` embeds BF16 words into binary32, decodes exact rational lattice integers, computes logits by independent Python integer sums and groups equal scores. It uses an exact decimal conversion of the gap, nearest-rounded Decimal exp at 126 significant digits, adjacent representable values and outward integer endpoints at scale 2^1200. For g≥1,200 it uses [0,2^-1200]. It checks the original inequality 100||X−dZ||² ≤ ||X||² by interval lower and upper bounds. The oracle shares no gate or lookup implementation. Its status is diagnostic and never participates in selection. `qualify.py` also checks exact logits, every weight bracket and containment of the independent numerator and denominator enclosures. The verification covered each retained provisional attempt on the two main interval paths.

- The 41 fixtures include 25 structured controls, eight full-range seeded probes, seven synthetic large queries and one full-size mandatory refusal. All fixture recipes and PCG64 seeds are in `synthetic.py`. Additional checks cover 65,280 finite BF16 words, 65,278 halfway ties, 1,198 exponential probes per mode, a 32,772-row accumulation, two row shuffles and two signed coordinate permutations.
- Exact 10% equality passed with zero slack. The 1/9 relative-error example remained HOLD. Equal-logit groups proved cancellation. Opposite maximum products retained a unit contribution. A minimum-subnormal winner remained valid with a maximum-value competitor 712 logits down. The positive and negative isolated tails were withheld, including gaps 708+190/256 and 708+191/256 on positive tails.
- Eight malformed inputs were rejected. Changing a delivered word, dropping the radius, modifying the denominator or pairing a proof with a changed packet failed input-bound replay. Caller mutation after preparation left the owned copy unchanged. These are numerical regression checks. They supply no external attestation.

## Timing and next decision

| Path | Table setup | Five K/V preparations | Seven online attempts | Complete pass | Separate eighth attempt including setup |
|---|---:|---:|---:|---:|---:|
| Three tables, adaptive accumulation | 2.05 ms | 48.99 ms | 11.59 ms | 63.78 ms | 15.93 ms HOLD |
| Bit ladder, adaptive accumulation | 0.16 ms | 47.41 ms | 22.96 ms | 72.81 ms | 16.64 ms HOLD |
| Three tables, fixed 15-bit limbs | 2.19 ms | 59.06 ms | 15.09 ms | 77.44 ms | 15.30 ms HOLD |
| Unchecked NumPy float64 | <0.01 ms | 38.24 ms | 4.58 ms | 45.39 ms | 8.31 ms, trial fails |

Each entry is a separate median over nine rotating runs following one discarded warmup. Medians need not add. The primary complete pass ranged from 58.33 to 98.44 ms. It was faster than the bit ladder in all nine paired repetitions and faster than fixed limbs in eight. The unguarded dense method was faster in all nine. It rounded the impossible positive tail to zero. The checked methods withheld the same invalid trial. The full paths include input copying and hashing, numerical work, BF16 conversion and construction of the in-memory result. Excluded are process startup, imports, synthetic input generation, independent audit, serialization, disk and GPU work. Arrays were already available in host memory. No Cobalt code or real L07 measurements enter these timings.

**Most actionable change.** In a separate ten-pair alternating study, reusing five checked K/V preparations gave a 47.60 ms complete median versus 60.74 ms for seven preparations, a 21.6% reduction. It won all ten pairs with identical proof hashes. The absolute medians shifted between runs on this shared machine. Compare methods within each trial series. `timing.json` preserves the first run. `reuse.json` records the follow-up after adding the unshared option and permutation controls.

In a future authorized receiver experiment, bind immutable K/V storage to the source hash, layout and generation. Decode once per affected group and discard the prepared state on any generation change or incomplete read. Bind each response separately to Q and all 64 returned words. Retain the existing independently reviewed fallback for HOLD and verify every result before any integration decision.
