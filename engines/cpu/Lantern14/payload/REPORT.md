# Lantern | The last 14 arithmetic refusals

**27 December 2026 · Private CPU research · Real V72 remains on HOLD**

**12 of 14** are certifiable with the existing binary64 budget fields and a new proof of exact cancellation. **All 14** are certifiable at the same 10% limit if the verifier also supports a tagged, finer representation of the error budget. The latter two must still be refused when that extension is unavailable.

This study concerns the 14 feasible refusals from the previous 120-call arithmetic suite. The count represents three stored tensors, seven input and output-format combinations, and two switch positions each. Both positions share the same full-decode computation. The earlier 3,708-call grid remains separate.

| Original stress case | Recovered with original budget fields | Including the extension | Largest relative error |
|---|---:|---:|---:|
| Equal scores and exact cancellation | 6/6 | 6/6 | Exact zero |
| Tiny residual after cancellation | 6/6 | 6/6 | 3.125% |
| One FP64 step above zero | 0/2 | 2/2 | Below 3.010455% |
| **Total** | **12/14** | **14/14** | **3.125%** |

The 70 earlier deliveries stayed byte-identical. The 36 excluded requests still have no output within 10% in the requested format. This brings the 120-call suite to **82 certified deliveries and 38 refusals** with the original budget fields, or **84 and 36** with the optional extension. The 14 new deliveries passed request binding and all 12 numerical predicates through the study adapter. The two extension-only results have separate verdicts in the CSV.

## How the 12 cancellations work

Group the 132 tokens by **exact** dot product. For a group of size n with sum of value vectors S, compute its mean S/n by integer cross multiplication. If all groups have one shared vector mean μ, then S = nμ for every group. Members of a group have identical real softmax weights. Its contribution to the numerator is its exponential mass times nμ. Summing gives μ times the positive denominator, so the result equals μ exactly.

The engine additionally proves that the rational weight centers are equal within each group and sum to one. They therefore return the same μ. The weighted-vector uncertainty is exactly zero even though each individual weight retains a positive interval width. The proof checks every coordinate, every token and the weight enclosures. The previous reader charged every width separately and rejects all twelve at its weight-budget test. **The new witness is required** even with the original six fields.

- For the true zero case, six groups of 22 have zero sums. Every returned coordinate and the entire pre-output radius are exactly zero. A relative percentage would be undefined.
- For the tiny residual, four groups of 33 have the same mean, with only coordinate 27 nonzero. Its exact value is 2⁻¹²⁴/33. The BF16 output is 2⁻¹²⁹, so its ratio to the exact target is 33/32. The resulting 3.125% error is the largest observed here. The FP32 and FP64 errors are below 0.000003%.

A control perturbed one score in each example by 2⁻¹³³. The verifier rejected the old grouping proof. The compiled engine charged positive weight uncertainty and returned independently checked nonzero vectors in all 12 altered settings. These extra controls earn no recovery credit.

## Why the final two need a different budget representation

Write u = 2⁻¹⁰⁷⁴, the smallest positive binary64 value. The two calls share the same input with a gap of 740 and one value of 3/2 at coordinate 29. The exact target on that coordinate is t = (3/2)/(1 + 131 exp(740)). The independent logarithm check proves

    0.97077525599990736212495015240838 < t/u
                                     < 0.97077525599990736212495015240839

The only valid FP64 vector has u on coordinate 29 and zeros elsewhere. Its native active word is 0x0000000000000001. Its relative error lies between 3.010454151923236359% and 3.010454151923236360%.

For proxy y, returned z and pre-output error radius E, the unchanged condition is

    ‖99y − 100z‖₂ + 99E ≤ 10‖z‖₂.

Any binary64 proxy needs a positive radius to enclose t, which lies strictly between two representable values. Any positive binary64 radius is at least u. Then 99E ≥ 99u > 10u. This rules out **every** binary64 proxy and binary64 radius under this condition. Rounding the radius to zero would assert a false bound.

For y = z = u on the active coordinate, the ceiling is E ≤ u/11. The current method has two strictly positive components, weight and arithmetic error. It rounds each component outward separately. The native runs and exact rational reconstruction agreed on the following outcomes.

| Error unit | Weight charge | Arithmetic charge | Radius E | Verdict |
|---|---:|---:|---:|---|
| u | u | u | 2u | Refuse |
| u/16 | u/16 | u/16 | u/8 | Refuse |
| u/32 | u/32 | u/32 | u/16 | Pass |

**F5** is an experimental record tag. For these two rows the engine multiplies the exact component bounds by 32 before outward binary64 encoding. The reader divides each budget field by 32 as an exact rational. The nominal vector, final output, 10% comparison and input bytes keep their original units. Five extra fractional bits are minimal for these two separately rounded positive charges on this grid. An aggregated radius would be a different certificate design. The legacy parser rejects F5. Consumers should require explicit support and preserve refusal otherwise.

## Reproduction and evidence

The archived parent ZIP has SHA-256 `5199f67d3b8afd70a321265750b5eacd2b3147d0ee3e6a00411a956b10373f9b`. The new bundle contains that unchanged owner copy. After checking the new ZIP and sidecar, extract privately, inspect the code, and run from the extracted root.

```sh
sha256sum --check --strict --quiet SHA256SUMS
cd payload
python3 -IBS replay.py
```

This verifies the parent suite, paired records, exact witness checks, log bounds, format exclusions and receipts using CPython 3.12 or 3.13 and its standard library. For a fresh native CPU reproduction, run the following from payload on 64-bit Linux with g++, GMP C++ headers and libraries and UBSan.

```sh
python3 -IBS replay.py --rebuild
```

- **engine.cpp** implements the new full-decode candidate. **native.py** builds three configurations and captures the actual vectors, control inputs and error budgets. Build and input hashes are recorded before execution.
- **mean_check.py** recomputes all tied groups in rational arithmetic. **extra_tail.py** independently pins and reconstructs the small FP64 input and uses logarithm bounds. **audit.py** also checks the original stress reference, a separate Taylor enclosure, native output words and the original Desktop numerical predicates on the new inputs. The record adapter and proof rules are part of this study.
- **results/Lantern_14.csv** lists each of the 14 returns and all mandatory checks. **results/all120.csv** records every transition. **results/ledger.json** binds the source, earlier observation, input, frame, mode, switch, weight proof, new records and format tag. **results/verdict.json** lists negative controls.
- **results/strict.zlib** and **results/fine.zlib** hold full transcripts. The encoding follows the parent report with the F5 exception above. The four-bit transcript was byte-identical to strict. **results/split.zlib** stores the near-tie controls. The baseline capture inside the original archive also serves as the byte-identical main-grid transcript.
- The three configurations were GCC 14.2 with -O3, -O0, and -O1 with undefined-behavior checks. All reproduced the same output bytes. The original 3,708-call grid was unchanged in both profiles, including the 960 necessary refusals. The compressed captures, build receipt and offline replay are preserved.

**Scope.** These are finite synthetic tests on known inputs. Both raw stored tensors and newly generated full-depth packets yielded identical records for all 120 settings. The synthetic packet writer uses placeholder progressive caps. Only full decoding was evaluated. The study shares some reference code with the parent. It is independent of the running crew builds and has no new external adjudication. No native archived 407 code, GPU, live deployment, performance comparison, or change to #426 was involved.

**Recommended next step.** Review and test the equal-mean witness first. Keep F5 separately versioned until producer and reader agree on the unit, enforce the tag, and reject missing or mismatched evidence.
