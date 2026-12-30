# Project Lantern | 1,164 recoveries at a fixed 10%

**27 December 2026 · Cloud Seeder and the Constellation Crew · Private CPU study**

**1,164 of 1,164 potential recoveries passed the full fixture checks.** The largest certified upper bound on actual relative error in these recoveries was below **0.555752%**. The new implementation emitted native output words and weight evidence for each delivery. The exact tolerance was 1/10 throughout.

This measures a new full-decode CPU implementation on the frozen Desktop v1.3.0-rc1 synthetic grid. We knew the benchmark. Both switch positions use the same primary computation, which shares work across the six requests for one input. This establishes attainable accuracy and evidence coverage on these cases. Cost, speed, selective routing, the live model and the other crew branches remain untested here. **Real V72 stays on HOLD.**

## Where the gains came from

| Requested format | Wrong → certified | Refused → certified | Recovered | All certified now | Withheld |
|---|---:|---:|---:|---:|---:|
| FP64 | 300 | 312 | **612** | 1,140 | 96 |
| FP32 | 84 | 192 | **276** | 804 | 432 |
| BF16 | 84 | 192 | **276** | 804 | 432 |
| **Total** | **468** | **696** | **1,164** | **2,748** | **960** |

The 1,164 requested calls are exactly those with an incorrect delivery or refusal in the archive and a feasible return in the requested format. Of these, 828 involve dominant scores and 336 involve small tails. The fallback labels split 420 on and 744 off. All 618 fixture indices and both flag values are retained. Repeated stored data account for 72 of the recovered calls. There are **1,092 distinct stored-input, format and switch combinations**, 672 input and format combinations, and 336 different stored tensors among these recoveries.

The original 3,708 requests had 1,584 accurate deliveries, 1,116 wrong deliveries and 1,008 refusals. Every previous accurate delivery stayed accurate. Of the 1,584, the new implementation returned 1,548 identical widened vectors and changed exactly the 36 with false proxy bounds. The rest of the old wrong answers (648) and refusals (312) became the 960 withheld calls. No wrong answer or false proxy bound passed.

**Accuracy and evidence count different things.** The original 324 complete fixture passes were retained. Of the other accurate answers, 1,224 had failed weight containment despite a valid proxy and 36 had false proxy bounds. Repairing that evidence adds 1,260 complete passes beyond the 1,164 newly accurate answers. The total is 324 + 1,260 + 1,164 = **2,748**. No refusal earns delivery credit.

## Three cases worth inspecting

1. **Fixture 28.** The archived FP64 fallback-on result was about 1.08333 for a target of 1. The 8.33% delivery error met the limit, yet the claimed error radius was about 1.11 × 10⁻¹⁶. The new candidate returns exactly 1 in all six settings. Three of these calls repair earlier evidence and three recover refusals.
2. **Fixtures 86 and 87, including their layout variants.** The worst recovered relative error occurs in FP64. A representative positive result is exactly 89 times the smallest positive FP64 value, encoded as 0x0000000000000059. The error ceiling is 0.555751886% when rounded upward to nine decimal places. The gap here is 708 + 190/256. At the adjacent 708 + 191/256 case with the same small positive amplitude the new FP64 answer is 88 such units. Both are nonzero.
3. **Fixtures 73 and 74, including their variants.** The target magnitude is about 3.4051253 times the smallest FP64 value. The admissible band in those units is approximately [3.06461, 3.74564]. It contains no integer. The nearest value, 3, misses by about 11.90%. Refusal is mandatory at 10%.

## Why 960 refusals are necessary

Each of the frozen reference answers lies on a single coordinate. Adding other nonzero coordinates only increases squared distance. Let u be the requested format's smallest positive number, including subnormals. Every representable magnitude is an integer multiple of u. For a positive magnitude interval [a,b] expressed in units of u, any admissible output must have a magnitude in [0.9a, 1.1b].

The independent integer test in summary.py verifies **10m < 9a and 11b < 10(m + 1)** for each withheld call, using exact rational endpoints from the pinned reference rows. In 936 cases m = 0, so the entire admissible band falls below the first positive value. These include 72 FP64, 432 FP32 and 432 BF16 requests. The other 24 are the FP64 cases with m = 3 above. Zero would incur 100% error on every one. Changing the output format or appending a scale would change the problem.

## What a certificate covers

1. **Input and output identity.** Each case has one head, 64 coordinates, four sinks, 128 cold tokens, scale one and BF16 stored data. The native program receives only the exact BF16 query words and the original length-framed packets. Widening the query to FP32 leaves its value unchanged. Decoding matched all 10,481,280 stored words. There is no answer lookup. The capture includes 64 requested-format words, the lossless widening z, the nominal binary64 vector y, and the component budget. A decline contains no output.
2. **Weights.** Dot products are exact integers in units of 2⁻²⁶⁶. For each nonnegative score gap g below 1,280, bound exp(−x) between 1 − x and 1/(1 + x) at x = g / 2¹⁹². Square 192 times with outward rounding on a 2⁻¹²⁸⁰ grid. For g ≥ 1,280, use [0, 2⁻¹²⁸⁰] since e > 2. This preserves a positive upper bound on tiny masses. For mass intervals [aᵢ,bᵢ] with sums A and B, enclose each weight by outward rounding [aᵢ/B, bᵢ/A] and intersect with [0,1]. Use the rational center (aᵢ + bᵢ)/(A + B). The centers sum to one exactly.
3. **Budgets and rounding.** Exact weighted sums avoid floating-point accumulation drift. The sum of interval widths times the corresponding value-vector L1 norms covers the weight uncertainty. Full decoding makes the stored representation and progressive terms zero. The nominal rounding debit is bounded separately. The pre-output radius E covers their sum with outward rounding. Output conversion has its own diagnostic. Direct rounding of the rational center sum and rounding via y must match in the requested format using ties to even. The engine uses the integer equivalent of ‖99y − 100z‖₂ + 99E ≤ 10‖z‖₂ with the sign check before squaring. A returned zero requires y = 0 and E = 0.
4. **Independent numerical check.** A separate Python reader recomputes every gap, brackets the exponential using degree 95 and 96 alternating series at g/4096 with 12 outward squares on a 2⁻²³⁰⁴ grid, and checks all 81,576 physical weights. It checks native rounding, every output coordinate, budget sufficiency, proxy containment and the exact relative-error inequality. Large-gap cases share the elementary e > 2 bound. The reference reader and observer are separate from the C++ engine.
5. **Frozen referee check.** A new adapter pairs the captured rows with the original records, recomputed references and proof IDs. It uses the original Desktop Python predicates on the new observations. All 2,748 deliveries passed binding and every mandatory predicate, including the alternate weight link, output diagnostic and Box-03. The three native builds produced identical observations. The controls include 50 rejected wire alterations, ten numerical alterations, and four binding checks.

The evidence is finite, reproducible and local. Desktop has not separately adjudicated this candidate. The source and inputs are recorded, the observers were developed in the same study, and no external custody or blinded trial is claimed. No GPU, archived 407 rerun, router patch or change to #426 took place.

## Where this method still declines

A separate **exploratory** arithmetic suite used 20 hand-built stored tensors without packet decoding, for 120 settings. No result from it contributes to the 1,164. All 70 returned answers checked out, 36 were format exclusions and **14 representable answers were withheld**. Six exact cancellations and six tiny residuals suffer from charging equal-score rows separately. Two more FP64 cases near the smallest positive return require a positive radius finer than binary64 can express. These are useful tests for the next implementation. Grouping truly equal scores before charging their uncertainty is the first change to try. Keep the same relative-error rule.

## How to reproduce

Verify the delivered ZIP against its separate SHA-256 file before opening. Extract privately, check the top-level manifest from the extraction root, inspect the sources, then run the recorded-evidence check from the payload directory.

```sh
sha256sum --check --strict --quiet SHA256SUMS
cd payload
python3 -IBS replay.py
```

CPython 3.12 or 3.13 and its standard library suffice. To compile and regenerate the new CPU observations as well, run the following from payload on 64-bit Linux with g++, GMP C/C++ development headers, libraries and UBSan support. The recorded build used GCC 14.2 and GMP 6.3.0.

```sh
python3 -IBS replay.py --rebuild
```

Both paths verify the embedded originals privately in fresh scratch. The rebuild checks -O3, -O0 and -O1 with undefined-behavior checks against the recorded decompressed bytes. The comparison does not require byte-identical binaries across compiler versions. No network or external data is required.

### Evidence map

- **results/Lantern_1164.csv** lists the active coordinate, returned value, native bits, previous verdict, upward-rounded error ceiling and proof ID for each recovery. All other coordinates have zero value. Use the bit string when a spreadsheet rounds tiny values to zero.
- **results/all_calls.csv** and **results/recovered.csv** include the 12 individual checks and exact join keys. Their percentage column is for display. The integer and rational tests govern all decisions.
- **results/exclusions.csv** contains the exact magnitudes in units of the smallest format step and the bounding multiples for all 960 exclusions.
- **results/capture.zlib** contains the original ASCII observation stream. Each fixture starts with I and the decoded words, followed by P and a table of gap and mass endpoints in hexadecimal plus 132 table indices. The next six R records hold the setting, status, six binary64 budget words and y, z and native bytes in little-endian hex. Dashes mark no delivery. stream.py decodes this stream.
- **results/ledger.json** binds requests to the candidate build, query, wire, stored tensor, setting, weight witness and observation. The archived reference is joined separately by digest. **results/verdict.json** includes the exact worst relative-error fraction. **results/extras.json** and **extras.zlib** cover the exploratory set.
- **parents/** contains the unchanged private Desktop rc1 ZIP, checksum and receipt, plus the input-only archive and checksum. Keep this answer-bearing package separate from any blind builder handoff.

### SHA-256 anchors

| Item | Digest |
|---|---|
| Desktop rc1 archive | `bbfe4b110d8dafa657c6ab46c45e5fc9b75b53693a0380f530ba796f8fbde279` |
| Input-only archive | `1d9129571c160baef30e689b7ea9944ced40ca363664f4cc1650e2de78fdea0a` |
| Native transcript, 50,402,980 bytes | `bdf1f809135509efdba78fa204d121864ceb9ff1d8e0a412b4fb96f3dcb30231` |
| New request ledger | `1b45cd5134540ee88e967d629f4ba07ab4b703ce349485a1de1637125db0ce26` |
