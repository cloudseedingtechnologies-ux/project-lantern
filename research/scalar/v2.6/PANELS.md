# Fresh scalar cancellation panels • Lantern v2.6

## Design

This generator is separate from the reader and the numerical oracle. It imports only Python's built-in libraries. It uses no stored challenge instances, case labels or candidate-specific outputs. It draws 448 physical streams and yields four correlated requests per stream in deterministic order for a single 64-character lowercase hexadecimal seed on CPython 3.12. There are 1,792 requests, 224 per family. Each stream has 2,048 rows of five integer ticks in [−128,128]. Every query is nonzero with magnitude at most 16. All outcomes count. No filtering, redraws, tuning to the draw or early stopping. Any uncertainty estimates should preserve whole streams as units. These constructed frequencies are unrelated to real-model prevalence.

The hidden query identities are not inputs to sealing. The harness must use the same physical bytes, index order, degree and queries for all methods. Use only sealed numeric fields and the public query in the adaptive decision. Never use a family name, stream index, seed, design rule, generator state or reference answer. Each family has 28 streams of degree six and 28 of degree seven. Key reflection, four-axis permutation and independent axis signs are drawn per stream. Magnitudes mix small queries and large ones through 16. Public development seeds were 64 zero characters and 64 lowercase f characters. Each generated 448 distinct physical streams and passed the parent integer wire round trip and 31-slot tree build for every stream. No candidates were scored to design these tests.

## Families

Let X = exp(q/512). Each coordinate's signed numerator is a sum of key powers in X, with the value scale applied separately. A difference on d+1 keys with step s contributes a multiple of X^k (1−X^s)^d. For shaping only, use the rational degree-40 Taylor sum at the selected query and limit its denominator. No approximation here serves as an accuracy proof.

| Family | Construction before signs and reflection |
|---|---|
| zero | All signed contributions cancel within each key. Every vector must be exactly zero. |
| tiny | Two nonzero axes with unit steps and order 15 or 16. Each stream receives both ±1, one magnitude 7–11 and one magnitude 12–16. |
| cloud | Four independent signed sums of 20 low-order stencils over a broad key range. |
| wide | Three spaced differences per axis with overlapping supports. Orders 3–8 and steps 4–17. |
| translated | A near root of u − vX^s translated to one to three axes, with distant small stencils. |
| squared | A repeated contact (u − vX^s)^2 on one to four axes. Two thirds of stream indices approximately also carry a remote difference. |
| cosh | Opposite query signs near the two contacts of v(X^s + X^(−s)) − u. Half have a remote difference. |
| contrast | Oppositely signed stencils near both ends and a central defect on a rotating axis. |

Padding consists of random opposite-value pairs at a shared key and a single zero-valued row if needed. These rows affect the denominator. Random shuffle precedes one of five layouts, using value sign and magnitude through a signed coordinate sort, ascending key, absolute key then key, key modulo 16, or retaining the shuffle. Physical input fingerprints must be recorded separately from summary identities.

## Why the draw fits

If S is the sum across keys of the largest absolute signed mass among the four axes at that key, the greedy split needs at most S/128 + 257 physical rows. The worst bounds below have room for padding. Stencil absolute mass is at most amplitude times 2^d. Tiny uses at most 131,072 ticks, cloud 81,920, wide 73,728 and contrast 98,336. In translated and squared, positive Taylor arguments are at most 3/8 so the series is bounded by 8/5. This gives at most 3(23,500 × 2.6 + 1,024) = 186,372 for translated and (165 × 2.6)^2 + 4,096 = 188,137 for squared, where repeated axis values share rows. In cosh the positive Taylor sum is below exp(2) < 8. The negative sum is below 1 by grouping the alternating terms in pairs. Thus S ≤ 18,000 × (2 + 8 + 1) + 2,048 = 200,048. The generator raises on a domain error and never resamples a case.

## Tiny controls

At |q| = 1 all row weights lie between 3/4 and 4/3 and 0 < |1−X| ≤ 1/511. A nonzero two-axis target therefore obeys

    0 < ||y||₂ ≤ √2 (4/3)² / (128 × 2048 × 511^15).

Even 11/10 of that upper bound is below 2^−133, the smallest positive BF16 magnitude. Every nonzero BF16 vector is too large, and returning zero incurs unit relative error. This predicts 112 impossible calls, all to remain in the ledger. Evaluate every request independently against physical inputs. The reader must never infer a verdict from this design fact.
