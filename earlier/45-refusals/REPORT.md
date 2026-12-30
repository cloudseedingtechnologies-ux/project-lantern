# Lantern · Recovering the 45 new refusals

**Independent CPU replay, December 27, 2026. The original-format maximum is 15 of 45. All 15 were delivered and checked at 10%.** No worker assignment changed. Real V72 remains on HOLD.

## The population

These are 45 calls, with repeated inputs across formats and switches. Each was wrongly accepted by Carbon’s original 407 implementation and then refused by the four-change diagnostic. The other 57 earlier refusals have a different history. The parent replay ZIP has SHA-256 `0e1889ea6080e5e66cb8f8e6e1266985f837cea302c88469c62c17e6b5a8fae6`.

| Signal or gap | Calls | Recovered | First output word in FP64 | Remaining |
|---|---:|---:|---|---:|
| 708.75, amplitude 2²⁰ | 6 | 2 | 00d5f4700c50316d | 4 |
| 709, amplitude 2²⁰ | 6 | 2 | 00d119338698b243 | 4 |
| 712, amplitude 2²⁰ | 6 | 2 | 008b3db254ef1a44 | 4 |
| 712, amplitude 1 | 6 | 2 | 000000d9ed92a779 | 4 |
| 720, amplitude 2²⁰ | 6 | 2 | 00012b71eff2f22b | 4 |
| 744, amplitude 2²⁰ | 6 | 2 | 000000000000308d | 4 |
| 768, amplitude 2²⁰ | 6 | 0 | refused | 6 |
| 65,537-token balanced pair | 3 | 3 | 3ff0000000000000 | 0 |
| **Total** | **45** | **15** | | **30** |

The first six rows recover FP64 with selective fallback both on and off. The balanced pair recovers FP64, FP32 and BF16 with fallback on. Its three fallback-off calls were already refused in the original. No setting was switched. The two lower-precision words for the balanced pair are 3f800000 and 3f80. All other 63 coordinates are zero in these recovered vectors.

## Results across the registered replay

| CPU comparison | Accurate | Wrong | Refused |
|---|---:|---:|---:|
| Original 407 | 54 | 69 | 57 |
| Previous four changes | 78 | 0 | 102 |
| This experiment | 99 | 0 | 81 |

The new attempt kept all 78 accepted vectors byte-identical. It also recovered the prior FP64 refusals at gaps 704, 708 and 708.5 with both flag settings. Those six are outside the 15. Counts describe controlled comparisons. They are dependent and cannot estimate prevalence. No new GPU or throughput claim follows.

## Why 15 is the maximum

For a single nonzero value A at score −g with 131 other zero scores and values, the exact first coordinate is

    t = A exp(−g) / (131 + exp(−g)).

Write [L,U] for a proven positive enclosure of t. For a 64-vector z, the requested inequality is 100 ‖z − t e₀‖² ≤ t². It requires 0.9 t ≤ z₀ ≤ 1.1 t. If 11 U < 10 s, where s is the smallest positive value of the requested format, there is no answer. Extra nonzero coordinates only add error. This remains true with gradual underflow enabled.

| Format | Smallest positive s | Excluded calls |
|---|---:|---:|
| FP32 | 2⁻¹⁴⁹ | 14 |
| BF16 | 2⁻¹³³ | 14 |
| FP64 | 2⁻¹⁰⁷⁴ | 2 |

At gap 768 even the allowed upper limit is less than 0.000000517 of the smallest positive FP64 number. Returning zero for any positive target would have 100% error. A positive absolute floor or an altered error metric would change the problem.

## How the native experiment works

**Tiny values.** The normal FP64 computation recognizes a single nonzero scalar with a signed power-of-two amplitude, equal background keys, and a query and relevant keys exactly on the 2⁻⁸ grid with magnitudes at most 32,768. It requires full decoding, zero progression debit, the original A1 contract, IEEE round-to-nearest and gradual underflow. It works before the selective Tier 1 branch. Existing route code 0 now includes this extra computation. No speedup or cost equivalence is claimed.

The score gap is an integer in units of 2⁻¹⁶. For gaps 128 through 1024, reduce x = g/1024. The degree 31 and 30 alternating polynomials bracket exp(−x). Every product and division is enclosed on a 96-fraction-bit grid. Ten outward squarings with a separately tracked exponent recover exp(−g) without storing it as a tiny floating-point intermediate. If [l,u] × 2^(e−96) encloses t₀ = exp(−g) and N is the number of background rows, (l−1)/N and u/N enclose the normalized mantissa of t₀/(N+t₀). Indeed l < 2⁹⁷ and t₀ < 2⁻¹²⁸ give l t₀ < 1 ≤ N. Outward division and normalization preserve containment.

For acceptance, both endpoints must round to the same binary64 word, the integer interval must meet 10%, and the scaled sufficient gate must pass. One full last-place unit covers rounding. Five units conservatively cover the outward additions in the reported total. The code also checks that ceiling explicitly. The original-format output is just a binary64 word. No shared exponent is needed for those 12 tail results. The implementation intentionally declines to use this branch near unresolved rounding boundaries or with fewer than 64 units of signal. Unsupported shapes retain the earlier route logic, without a general correctness claim for those paths.

**Long sum.** The lower and upper Q112 denominators use a 128-bit low limb and a 64-bit high limb. The division remainder has the same width. For an int-sized count, a sum of terms at most 2¹¹² stays below 2¹⁴³. Doubling the remainder stays below 2¹⁴⁴. The implementation checks interval order, takes the floor and ceiling explicitly and keeps the original returned-vector gate. The independent proof groups 65,537 inputs by equal keys. The 65,536-row group and one-row group both have mean e₀. In particular the equal-key contributions ±2⁶⁵ cancel, so the exact answer is e₀ for every format.

## Evidence and limits

- Two native g++ 14.2.0 builds at -O0 and -O3 reproduced the same raw transcripts. Original Desktop v1.2 drivers were unchanged. The strict Desktop checks found zero incorrect acceptances, failed pre-output bounds, conditional gate failures or output diagnostic misses. Qualification remains HOLD.
- A separate Python integer reference starts from 1 − x ≤ exp(−x) ≤ 1/(1+x) with x = g/2¹²⁸ and takes 128 outward squarings. It verifies both endpoints round identically and gives a strict representability exclusion where applicable. A second verifier independently reconstructs the long pair and tests two deliberately altered controls.
- The checker tests all delivered coordinates and the claimed bounds with rational arithmetic. The squared 10% expression is convex in the target, so its maximum over an interval occurs at an endpoint. The worst upper bound over the 15 is below **0.003048%**, at gap 744. Keeping the tiny values required subnormal support.
- Additional C++ checks with undefined-behavior instrumentation matched 2,111 integer division pairs, 917 mass intervals and eight sum sizes against independent arithmetic. The signed, moved coordinate and unsupported-input controls passed.
- The per-call register is in results/rows.csv. Exact rational enclosures and all 30 exclusion witnesses are in checks/reference.json. The bundle includes the four prior raw logs, build receipts, both new captures, source transformations and the verification commands. All sources of record stayed unchanged.

## Separate storage experiment

The optional folder tests a new representation that requires consumer support. Each 64-vector carries a two-byte signed binary exponent, with normalized values in its existing word width. A native C++ encoder driven by the observed queries, keys and values produced the same bytes as a separate rational encoder on the 30 otherwise impossible calls. Exact decoding verified all 30 at 10%, with an upper error bound of 0.2057191% and 120 rejected negative controls. Those 30 vectors used 6,460 bytes including the 60 extra exponent bytes. Framing and alignment costs are excluded.

This is an offline encoding demonstration for one-axis vectors. A consumer must preserve the exponent throughout downstream arithmetic. Casting back into the original unscaled format would lose the result again. These 30 possible deliveries under a different contract add **zero** to the original-format count.
