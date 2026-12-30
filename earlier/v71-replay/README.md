# Project Lantern · when two readers agree on the wrong answer

Independent review for Cloud Seeder • 26 December 2026 Pacific

**Decision.** Retain the clamp repair and the three-way block accounting. Keep the stronger exact-real guarantee open pending a bound on the arithmetic that produces the returned vector. Wave 141 Gate V71 (Carbon) and Wave 142 frozen V71 (Cobalt) are separate implementations.

## Quick reproduction

This private kit includes frozen source copies, two small synthetic drivers, recorded results, an optional ledger driver and a follow-up prompt. No network or GPU is needed. In a clean, writable extraction on x86-64 Linux with Python 3.10+, GNU coreutils and g++ supporting C++23, run

    bash replay.sh

This verifies the manifest, builds fresh binaries and compares all 56 recorded synthetic rows. A match reproduces the discrepancy. Check the CSV flags before interpreting it as a successful certification. The reference is Python rational arithmetic with no softmax approximation. Generic builds use x86-64 with contraction off. The recorded three-tier Carbon runs used GCC 14.2.0. Cobalt uses buffered pread in this experiment. No node-b device timing is inferred. The script writes a new replay directory and preserves the supplied files. Use a separate directory for testing fixes.

## A one-head test with a known exact answer

Set Q=K=0. Use 544 tokens, four sink rows, four 128-token pages, 28 tail rows and width 64. At scale s, the first three V rows each repeat one scalar across their 64 coordinates. All other V entries are zero. All inputs are exactly representable in BF16. Every true weight is 1/544.

| Order of rows, before multiplying by s | Exact output per coordinate | Observed FP64 output |
|---|---:|---:|
| 2⁶⁵, 544, −2⁶⁵ | s | 0 |
| 2⁶⁵, −2⁶⁵, 544 | s | s |

The two scales were 1 and 2⁻⁶⁵. At unit scale the first contribution is about 6.78 × 10¹⁶. Adjacent binary64 numbers there are 8 apart, so adding the middle contribution of 1 rounds back to the first term. The final subtraction then yields zero. At the second scale the largest input has magnitude 1 and the same order dependence remains. These are variants of one constructed case. Their frequency says nothing about normal workloads.

- **Carbon** returned success with 100% exact-real relative error on four FP64 cancellation rows, across both scales with 0- or 174-byte trailers. All four reordered FP64 controls returned the exact answer. FP32 and BF16 declined all 16 requests, including controls. O0, O3 and O1 with ASan/UBSan produced identical CSVs.
- **Cobalt** returned success and zero on all eight Lantern cancellation rows, with zero reported cold residual. The eight matching dense rows also yielded zero. All 16 reordered controls passed. See notes/COBALT_README.md for the settings.
- **Scope**. A contract relative to the same floating-point dense computation can still hold in this example. For real mathematical attention, the norm of the error equals the norm of the exact result, above the 10% tolerance. Exact cold values do not resolve arithmetic errors on hot rows.

In Carbon 402 lines 1574–1581, the hot weighted sum uses sequential FP64 accumulation. Lines 1941–1943 call the unscaled check and line 174 accepts zero residual. In Cobalt's core header the corresponding early return is at lines 1768–1771. Both dense and progressive paths share accumulation logic. The two readers are useful performance comparators, but the shared rounding path makes them unsuitable as each other's sole numerical oracle. A certified mathematical result needs a bound on total error even at full precision. On a failed bound, refine the arithmetic or decline certification. See Carbon_Next.txt.

## What reproduced in Carbon's branch

- All five Drive sources 402–406 matched the supplied SHA-256 digests. The separate 397 dependency matched the pin in 404. The C++ self-test reported old violation counts of 4, 4 and 12 at 15% and zero across those repaired fixtures. It uses a tighter call to the same method as its comparator. This is distinct from the independent rational check above.
- O0, O3 Haswell, and O1 with address and undefined-behavior sanitizers gave matching self-test JSON. The host blocked LeakSanitizer under tracing on the first attempt. The successful sanitizer run disabled leak detection only. The optimized binary had no direct libm or GMP dependency or matching imported math functions in the inspected list. The cumulative 208 count includes 144 historical credits initialized in 397 at line 2414. Two sets of 32 controls run here.
- At saturation, put Q=2³⁰, H=2048 × 2⁴⁸. The legacy condition is (Q+q+2)(H+2) ≤ 8Hq. It first holds at q = ceil((Q+2)(H+2)/(7H−2)) = 153391690, or q/Q ≈ 0.14285714365541935. The ideal threshold is 1/7. This concerns the old clamp alone. The chat variant minimizing sqrt(c/(64−c)) for c≥1 instead gives 1/sqrt(63). Use the first proof in 406. The two-page fixture in 402 specifies an identical construction in all 64 coordinates.
- Python 404 regenerated 405 byte-for-byte in normal and optimized modes. It embeds the ledger rows, selected control outcomes, predictor and scale summaries. A separate driver in this kit actually fed 403 the archived and held-out inputs and compared each returned head with a NumPy long-double softmax reference. That reference provides an independent numerical check, not a formal proof.

## Fresh ledger results

All 18 aggregate rows agreed on the fields checked by compare.py. Nine configurations × (54 archive evaluations + 12 held-out evaluations) = 594 configuration/case evaluations. These reuse 18 archive groups and four held-out groups at three tolerances. Zero observed violations against the extended-precision reference. Perturbing the 54 archive values by factors 2¹² and 2⁻³⁰ preserved the full 174-byte one-pass plans and aggregate results. The local maximum relative error was 0.08290049266818487, versus 0.08290049266818496 in the supplied receipt. Different reference arithmetic can affect these last digits.

| Archive mode | Full blocks / 1,854 | Cold K+V / 1,728 | Resident K, V only / 864 | Extra passes |
|---|---:|---:|---:|---:|
| 99-byte one-pass | 1,151 | 1,043 | 341 | 4 |
| 174-byte one-pass | 1,151 | 1,043 | 341 | 4 |
| 174-byte causal | 1,141 | 1,033 | 331 | 47 |

In the 18 paired evaluations, previous-query hints reduced extra passes from 16 to 4. Wire use rose from 1,534,524 to 1,571,388 bytes and paired V blocks from 118 to 127. That is a tradeoff to time at matched p99. The batch path uses an in-memory packet link and modeled blocks. The separate header layout self-test allows a buffered fallback. No physical NVMe speedup follows from this replay.

## Further verification

From the kit root, use the included ledger files to check the saved comparison.

    python3 -IBS compare.py > comparison.csv
    cmp observed/ledger_comparison.csv comparison.csv

To regenerate from raw inputs, use the already-held W140 inputs.npz and 399 verifier as the two external paths. These private input files are omitted. ledger.py checks exact source pins and reads the embedded data literal without running 399. Use NumPy with long double wider than binary64. On a Haswell-compatible CPU the original optimized build and command were equivalent to

    g++ -std=c++23 -ffp-contract=off -Wall -Wextra -Werror -O3 -march=haswell carbon/403*.cpp -o evaluator
    OPENBLAS_NUM_THREADS=1 python3 -IB ledger.py ./evaluator /path/to/inputs.npz /path/to/399_verifier.py replay-ledger 0 1 2 3 4 5 6 7 8 hint sc12 sc-30
    python3 -IBS compare.py replay-ledger > fresh.csv
    cmp fresh.csv observed/ledger_comparison.csv

Original Carbon materials are in carbon/ and unchanged Cobalt source files are in cobalt/. The original report is historical. Cobalt’s [V70 ZIP]([private source]) is present on the private Drive. Its nine files matched its manifest. No files were sent to other platforms or added to Drive.
