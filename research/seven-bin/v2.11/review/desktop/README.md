# Desktop numerical review

**PASS for the supplied synthetic inputs.** The independent checker took only the two pinned ZIPs, read them as data, regenerated inputs, and recomputed original D64 words, signs, error bounds and nearest corrections. It imported no producer code. The historical 56-word suffixes remain unknown. This evidence provides no model, GPU or V72 qualification.

| Population | Calls scored | Distinct effective inputs | Kept | Corrected | Largest correction error, upper bound |
|---|---:|---:|---:|---:|---:|
| Original, Desktop 1.1 | 1,728 | 1,704 | 1,678 | 50 | 0.1959652368443% |
| Fresh, one count per order pair | 288 | 288 | 188 | 100 | 0.2245900645012% |
| Separate scan reuse | 1,728 | 1,698 | 1,623 | 105 | 0.2024429999445% |

All corrections passed the separate 0.5% relative L2 test. The original 10% threshold governed retention. The largest original-panel **retained** upper error reached 9.9239988833359%. All 3,200 corrected original coordinates, 6,400 fresh coordinates and 6,720 reuse coordinates were strictly inside their BF16 cells. These counts include coordinates already equal to the new answer. Both fresh orders yielded the same numerical results, state metadata and proof payloads after removing presentation identities. All 100 fresh corrections beat the wider comparator and neither method withheld a result. The reuse test employed the same 24 streams as the fresh panel with different questions. Its 105 corrections all had gain 16. Effective input identity uses the sorted physical rows with masses, u and gain times d.

## What the historical prefix proves

The relative error is the Euclidean error divided by the positive norm of the target. Minimizing over the 56 missing words means minimizing each squared coordinate error separately. A real suffix can equal the target. A finite BF16 suffix must pay the nearest-rounding error. Each test fixes only the eight observed words from v2.4 expB. The reconstructed full vectors enter an additional comparison only.

| Candidate | Strict wins over every finite BF16 completion | Strict wins over every real completion |
|---|---:|---:|
| Desktop 1.0 | 49/50 | 48/50 |
| Desktop 1.1 | 50/50 | 48/50 |

The following are lower endpoints of outward intervals of width one, in units of 10⁻¹⁵ relative error. Divide by 10¹³ for percent.

| Receipt line | 1.0 | 1.1 | Best finite completion | Best real completion |
|---|---:|---:|---:|---:|
| 1644 | 1,239,880,509,087 | 1,208,782,197,196 | 1,212,563,110,818 | 398,834,066,607 |
| 1674 | 2,003,287,082,221 | 1,803,429,650,262 | 2,220,002,439,342 | 1,424,697,288,070 |

Line 1644 is the closest finite comparison. The 1.1 lead is at least 3,780,913,621 units. Attaching the 1.0 tail to the observed prefix yields an upper error of 1,235,780,355,443 units, strictly better than 1.0. This hypothetical vector disproves any guarantee that 1.0 wins on that line. The actual 1.0 comparison against the lost historical output remains unknown. For unrestricted real tails, a better completion and a tie are each possible on 1644 and 1674 for both versions.

An independent check also rules out a finite BF16 tie with 1.0 on line 1644. For each tail coordinate the checker compares both immediate neighbors of its optimum against the total slack available for a tie. This forces 40 of 56 coordinates. For any equal-loss candidate, clearing the attention denominator yields an integer polynomial in exp(1/256), after multiplying by a monomial to remove negative exponents. This number is transcendental because its 256th power is e. Hence every coefficient must vanish. Grouping rows by tick gives columns for the mass, each unfixed coordinate and the fixed part of the difference dotted with the values. The coefficient multiplying the last column must be nonzero. The grouped matrix has 46 rows and full column rank 18 modulo 65,537, so no such relation exists over the rationals.

## Reproduction and limits

Run with CPython 3.12 or 3.13 and the standard library only. From this directory, set `archive_dir` to the folder holding both ZIPs. Use a new output path.

```sh
python3 -IBS desktop_check.py \
  "$archive_dir/Lantern-Desktop-Pair-Sums-v1.0.0.zip" \
  "$archive_dir/Lantern-Nearest-BF16-v1.1.0.zip" > fresh-receipt.json
cmp receipt.json fresh-receipt.json
```

- The checker bounds exp(1/256) with a 21st-degree sum plus twice term 22 for the upper tail. Directed multiplication and reciprocal bounds on a 216-bit fractional grid cover all 1,537 ticks. With lower mass L and residual mass at most D, each normalized value lies within 2D/L of its lower-weight mean. All final comparisons use integers. The maximum Taylor-30 error over the discrete grid is bounded by 3,205,530 scaled units, within the charged 3,206,557.
- Direct feature evaluation verifies the fitted residuals, pair identity, charge and error tests for 18 accepted first trials, 50 second trials and 288 fresh proofs. The 32 over-width first trials remain excluded. Both fresh presentations have the same proof coefficients, so the checker evaluates each distinct fit once. Proof generation, seal construction and timing are outside this numerical check.
- Controls exercise all 32,512 signed BF16 midpoints within the domain and values on both sides, zero, malformed and nonfinite words, and exact 10% and 0.5% boundaries. See `receipt.json` for per-miss intervals and all fresh comparisons.
