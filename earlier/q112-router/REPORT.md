# Q112 inside the full Lantern V72 router

**Finding • confirmed on Carbon W142.** The pinned release can return success and an incorrect certified vector through ordinary routing. At T=32,804 it can even certify a negative coordinate when the exact coordinate is strictly positive. A second example has a well-scaled exact answer of one. This establishes reachability on the identified numerical engine. No model, storage hardware or inference traffic was involved.

## What counts as accepted

The CLI built from untouched 408 source, lines 139–199, reads the submitted K, V and Q arrays, uses 402’s public seal_progressive_wire_packets_v71, constructs ProgressiveWireLinkV68, then calls the public route_progressive_gate_v72. The 14 integer and six double settings match the original default policy, no trailer, spectral enabled, no hint, stored-tensor semantics and a pre-scaled Q. The named FP32 and BF16 tests change only delivery precision. The public 407 code calls the softmax and fallback with scale 1 (lines 1419 and 1923, see also 800 and 3032). No case sets a fallback override or directly calls a fallback to obtain a test result.

The executable must exit normally, indicate success at the outer request, and supply a delivered vector, head status and counters. A bad Tier 1B acceptance also requires status 2 and a violated mathematical contract. The label in 407 is kCertifiedKulischQ128Fallback. The actual arithmetic uses Q112 fixed point held in unsigned 128-bit words. See 407 lines 1010–1031, 1077–1141 and 1922–1956. The head’s status and counter are recorded at 2051–2057. Entry 408 writes the returned vector and five error terms at lines 236–265. When the batch fails, its zero placeholders are ignored. All non-delivered heads count as refused even if a sibling individually passed.

## A four-entry counterexample

Use one 64-dimensional head, 256 cold pages of 128 rows, four initial hot rows and 32 tail rows. At zero-based indices the only nonzero entries are Q[0]=1, K[1,0]=−2^−40, V[0,0]=1 and V[1,0]=−1. All are exactly representable even as normal BF16 values. A conventional unscaled query for a 1/√64 implementation would be 8 times this pre-scaled query. The sign conclusion holds either way.

With δ=2^−40 the exact answer lies entirely on the first axis. Its coordinate is

    y₀ = (1 − exp(−δ)) / (T − 1 + exp(−δ)) > 0.

The sign alone is decisive. Every negative return violates any relative tolerance below one. At T=32,804 the published CLI reports success, head status 2, one Tier 1B, zero refusals, no conditional shrink and zero extra passes. The first coordinate is −3.0484087306398322×10^−5; all 63 others are zero. The target is approximately +2.7725115893565255×10^−17. The reported weight and arithmetic upper terms are roughly 1.93×10^−34 and 1.69×10^−21. The altered signs in 12_reverse give the opposite error. Moving the two nonzero rows into the first cold page (19_cold) still gives the wrong answer. See 04_pair.bin.gz and observed/original/04_pair.bin.

In the 255-page four-head control, hold the key and query fixed in each head and add only a zero row after the cold pages. The head with gap 2^−40 gave +2.7755575615616292×10^−17 at T=32,768 and −3.0516646830818474×10^−5 at T=32,769. Both were accepted via Tier 1B. At T=32,804 both 255 and 256 pages gave the same coordinate. With the same input and three delivery formats, the small-gap heads failed while the 2^−30 fast-path control succeeded. A separate program in independent/ omitted the config argument and exercised three heads, two sink rows and five layouts. It verified 9 correct and 6 incorrect delivered heads. Its logs matched byte-for-byte with GCC -O0 and -O3. Repeated layouts are controls, not independent statistical samples.

## A target far from zero

01_plain and 02_null_key share Q=(s,s,s,1,0,…), s=2^26, identical V=e₀, and all-zero keys except the last key with fourth coordinate −1. The second request changes only the very first key to (s,s,−2s,0,…). Its exact dot product remains zero. The exact output is e₀ for any normalized weights, in both requests. The first request returns 0.9999999999994267 on the fast path. The second naturally takes Tier 1B and returns 0.000011214685105610851. That is 99.9988785% relative error at a 10% requirement. Cancellation changes the fast-path uncertainty, exposing the fallback. Large inputs are unnecessary for reachability. In 03_bounded all components have magnitude ≤1 and the exact vector is 2^−50 e₀. Two equal-key opposite entries cancel along a second axis. The same erroneous ratio recurs.

## Why this happens

Let S=2^112 represent one. For a valid numerator n and denominator D, the desired normalized integer is floor(nS/D) with an exact remainder flag for rounding upwards. An exact maximum term has n=S. For 2^127 < D < 2^128, the first 15 doubling steps reach 2^127 before a single subtraction is possible. The 16th doubles to 2^128, which wraps to zero in an unsigned 128-bit word. The rest of the loop sees zero. The maximum term receives the interval [0,0] and an erroneous exact flag. For D≤2^127 every valid remainder is strictly smaller than D, so its double fits. This argument addresses this particular failure mode only.

The relevant threshold is the integer sum of shifted exponent terms. For each term at most S, T≤32,768 precludes this divider overflow. Above that length the actual mass and selected route matter. At the same T=32,804, 14_lowmass makes 16,384 irrelevant-value tokens contribute exp(−1) each. Tier 1B then returns a correct positive result. A small gap can cause near cancellation, but the trace shows a broken normalization regardless of target size.

**Separate accumulation fault.** In 407 lines 1124–1127 the denominator itself accumulates in U128. Reaching 65,536 unit masses already requires bit 128. At T=65,538 with one lower score, exact shifted mass is 65,537+exp(−1). The stored sum wraps to about 1+exp(−1). The original and divider-only build each certify 47,911.655009096 for an exact target of 1. The 65,536 case with one lower score stays just below this sum boundary and the original refuses. Never infer a safe or unsafe universal length from the two examples.

## Extra test with a unique maximum

The extra/ rows were created after the 20-case matrix. They use nine tail rows with scores −i/16 and Vᵢ=(−1)^i binomial(8,i)e₀/128 for i=0…8. All other values are zero and all other logits share a negative background. The unique maximum is row i=0. The exact numerator is (1−exp(−1/16))^8 / 128, strictly positive. Every input has magnitude at most one.

| T | Background | Shifted mass, approx. | Original z₀ | Meaning |
|---:|---:|---:|---:|---|
| 32,804 | −1/512 | 32,738.11 | +4.3328×10^−17 | Correct |
| 32,804 | −1/1,024 | 32,770.09 | −2.3840×10^−7 | Wrong sign |
| 35,000 | −1/16 | 32,878.10 | −2.3762×10^−7 | Wrong sign |

All three runs were accepted by Tier 1B. At T=35,000 the largest score exceeds its nearest neighbor by 1/16. The widened candidate passes all three. This construction excludes a requirement for tied maxima or an arbitrarily tiny logit difference. It deliberately uses output cancellation.

## Causal controls and proposed action

| Build on identical requests | Correct | Wrong acceptance | Withheld |
|---|---:|---:|---:|
| Released W142 | 18 | 22 | 1 |
| Divider comparison only | 39 | 2 | 0 |
| Before-add range guard | 13 | 0 | 28 |
| Wider sums and remainders | 41 | 0 | 0 |

Counts cover 41 heads across 20 selected jobs. Of 29 delivered original Tier 1B heads, 22 were wrong, including 18 sign reversals. These frequencies cannot estimate deployment incidence. Eight primary jobs (17 heads) repeated byte-identically under -O0. The original built-in suite reported 36/36 fresh checks and 208 inherited controls. Those checks also matched in the widened candidate.

**Containment.** Before either addition, require 0≤e_lo≤e_hi≤S and e_hi≤2^127−sum_hi. If this fails, decline the affected route or request a separately verified reference. This keeps the original divider inside its safe remainder-doubling domain. Because the existing outer API refuses the whole job when any head fails, 28 heads went undelivered in the guard experiment, including individually correct siblings.

**Longer-term candidate.** The wide diff uses a 128-bit lower word and a 64-bit carry word for each denominator and remainder, enforces a valid numerator, checks the denominator and separates quotient evaluation from reading its exactness flag. For positive signed 32-bit T and each term ≤S, D<2^143. The pre-subtraction remainder is <2^144. The code splits a doubling across limbs and subtracts with a borrow. Its 112-bit fractional quotient and the representation of 1 fit U128. This width argument assumes valid tensor shapes and prior operations. It is not a proof of the other polynomial, conversion, accumulation, allocation or budget stages. The proposed primitive matched Python on 12,600 deterministic sum/division records including range refusals.

**Independent receiver check.** In an instrumented temporary copy, nine complete responses matched their original bytes. For the 12 Tier 1B calls traced, compute the sum of lower weight endpoints and the sum of upper endpoints with separate wide arithmetic. Require sum(lower) ≤ S ≤ sum(upper). All seven incorrect calls excluded 1 and all five correct calls contained 1. The wrong-sign pair’s total upper mass was only about 0.0000304841 in normalized units. This invariant is necessary. Incorrectly permuted weights can still sum to one. Keep the returned-vector oracle and per-head accounting.

## Reference and scope

For each binary request the reference groups identical K,V rows, forms exact rational dot products, groups by logit, and verifies the cancellation of all other vector components. On shifted gaps in [0,1], alternating Taylor sums of degrees 33 and 32 give rational lower and upper bounds for exp(−gap). Sum with sign-aware interval multiplication and divide by the strictly positive denominator interval. The constant-mean identity tightens applicable cases to a point. Compare the exact binary64 delivery to the whole interval at both 1/10 and the driver’s encoded binary64 tolerance. All decisions agree. A separate checker bounds 1−exp(−x) directly between x−x²/2 and x. No scientific conclusion rests on a floating-point exp or another attention engine as ground truth.

This is a synthetic finite counterexample and a provisional repair comparison. Separate source and parser paths share the same upstream code and CPU host. No claim about customer traffic, other implementations, GPU speed, measured NVMe behavior or a framework-wide safety property follows. Confirm the actual deployed source and run these gates before accepting a successor.
