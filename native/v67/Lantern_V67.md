# Project Lantern V67  /  Cobalt · Neon

**26 December 2026 · Solo CPU handoff · Development evidence**

Start with the **24-byte variant**. It saved one 4 KiB block in 12 of 54 archived cases, tied in 42 and increased reads in none. On the same cases the larger pair table saved three additional blocks overall but increased reads in one case. The 24-byte choice is an exploratory candidate selected on this panel. Freeze it before collecting new traces.

The result concerns requested bytes. **No end-to-end speedup has been established.** The extra work at page preparation is material. Preserve dense attention, full23 and the original V66 reader as controls. No checkpoint from the paused Antigravity run was opened or changed for this release.

## What changed

The V66 image omitted important details of the implementation. V66 already tried a nominal output first and already had a separate solver for the two distinct numerator directions at four corners. The file reader also stored complete keys. On its Q60 Python replay the maximum relative weight interval width (U−L)/L was 4.637 × 10⁻¹⁶. Tightening that term is worth pursuing on a partial-key path. It is a poor first target here. Neon's synthetic 6.3× and 20.6× changes in tolerance have no attached seeds or generator in the supplied note. They remain unreplicated.

Instead we addressed the value residual. Adding four independent error radii assumes all four errors can align. At seal time we bound the inner products between residuals on distinct pages. At query time we bound the squared norm of their sum, including the cross terms. A compact table replaces the implicit worst alignment of 1 where the data justify a lower value. Its bytes fit in the existing 11-block header on the entire panel. The source key stream and the 12 refinement blocks are unchanged. The residual cap and version tags change.

The 24-byte path stores four upward-rounded coefficients for each of six unordered pairs of pages, only when both pages are at their first 4-bit refinement. Missing entries receive the conservative coefficient 1. The 6-byte path takes the maximum of the four. All dimensions and integer proofs are in PROOFS.md.

## Measured results

18 group snapshots from the V66 archive, 9 GPT-2 and 9 SmolLM2. Four cold pages each have 128 tokens and 64 channels. Three tolerances give 54 group decisions and 108 individual head checks per variant. Results reuse the same snapshots and include adjacent positions. They are correlated. Each decision must pass the exact integer test on its Q45 return and a separate 190-digit Decimal and rational reference comparison.

| Method | Extra header bytes | 5% blocks | 10% blocks | 15% blocks | Total | Page-order requests |
|---|---:|---:|---:|---:|---:|---:|
| V66 control | 0 | 294 | 273 | 264 | 831 | 236 |
| Two-sided clipping, V66 caps | 0 | 294 | 273 | 264 | 831 | 236 |
| Centered spectral cap and clipping | 0 | 291 | 272 | 261 | 824 | 234 |
| Six pair maxima | 6 | 287 | 272 | 261 | 820 | 233 |
| Six pair matrices | 24 | 287 | 272 | 260 | **819** | **233** |
| All pair maxima | 54 | 288 | 271 | 258 | 817 | 234 |
| All pair matrices when space allows | 54 or 216 | 288 | 271 | 257 | **816** | 235 |

The 24-byte version saved 49,152 requested bytes (1.44%) across 54 decisions. The largest variant saved 61,440 bytes (1.81%). Of 18 headers, 15 held 216 bytes, three used 54. The original padding ranged from 70 to 1,523 bytes. A future packet with inadequate space must use a smaller table or omit the pair refinement. Physical storage remains 23 blocks per group. Raw dense reads 32 per group, full23 reads 23. Most savings relative to dense already came from V66.

| Worst observed relative error | 5% budget | 10% budget | 15% budget |
|---|---:|---:|---:|
| V66 | 1.826% | 4.023% | 5.705% |
| 24 bytes | 1.893% | 4.404% | 8.094% |
| 54 or 216 bytes | 1.885% | 4.404% | 8.094% |

On the main panel the 24-byte reader needed one extra refinement stage overall versus two for V66 and three for the largest variant. The larger variant spent one extra block on 384_gpt25 at 15%. When a stricter accuracy preference matters, keep V66 or lower the requested tolerance. An accepted head says nothing by itself about next-token agreement.

**Stress.** Five additional query variants on each of the same 18 key/value arrays at 10% yielded 180 more head checks per tested method. V66 consumed 1,209 blocks, the 54-byte version 1,202 and the largest version 1,201. Worst errors were 4.916%, 5.161% and 5.161%. The 24-byte candidate was screened later on the main panel only. Require fresh data and these perturbations before promotion.

**Controls.** The Q60 route with V66 caps reproduced all 54 archived native level vectors and block counts. It uses a common midpoint-first Q45 proposal across the ablations. This is a matched planning control, not a bitwise claim for all native intermediate computations. Each bound family was separately compared against the exact lower-weight residual for all 256 states and 36 archived heads. That gives 9,216 checks per family. These truth reads are offline checks and never inform the next page choice. On every archive entry we tested a broken pair byte, broken consumed payload and truncated header. A zero-vector proposal must abstain.

## Transport and cost

A second replay stripes the value blocks by depth, newest page first. At each recorded stage it reads only the ranges requested so far. The reader may bridge a one-block gap to save a call. For the current set of ranges, merging a gap of g blocks saves one call at price g. This local rule ignores future stages. All 6,318 schedule trials used real pread calls on local temporary files, with returned bytes checked against the page-order data. These are replayed request counts. They do not measure device traffic, direct I/O or elapsed application time.

| Layout and initial prefetch | V66 blocks / calls | Large table blocks / calls |
|---|---:|---:|
| Striped contiguous runs, 0 | 831 / 131 | 816 / 129 |
| Striped prefix, 0 | 860 / 106 | 841 / 108 |
| Striped prefix, 5 | 900 / 71 | 893 / 67 |
| Striped runs bridging one block, 5 | 892 / 71 | 886 / 67 |
| Striped prefix, 8 | 1,027 / 55 | 1,027 / 55 |

At five prefetched blocks the larger table completed 41 cases in one call versus 37 for V66. The 8-block tie illustrates how prefetch can erase a mathematical improvement. At five blocks per-call overhead matters. Compare the same layout before assigning credit.

**Prep cost matters more than the byte difference.** In one reference sweep the median per-frame seal times were 82.8 ms for V66 and 848.5 ms for the larger variant. A subsequent screen measured 145.5, 225.5 and 226.6 ms for the 0, 6 and 24-byte centered options. These are single-pass illustrative Python/NumPy timings with C++ helpers and a fixed order. V67 currently also builds the V66 frame and then recomputes summaries. It is an intentionally redundant reference. Replace that double work in a native implementation. No target GPU, live inference, SSD or network measurement was made. V66 dense was already faster than the progressive path in resident memory.

## Neon's uncertain-key idea

The separate mass experiment shows where the coupled idea can matter. We proved the clipped anchor optimal within its own separable triangle bound. For four slack variables we can check the full enclosing model exactly with 16 binary masks and one small quadratic. On a seeded synthetic set the rational anchor certified 573 of 2,048 instances and the exact masks certified 1,072, including all 573. The extra 499 passes measure certificate strength on those constructed boxes. They are not extra cache hits. Direct norm tests and the quadratic agreed throughout. A further 12,864 interior samples passed inside accepted boxes. See observed/mass.json for a concrete witness.

Two corrections matter before implementation. A page with zero uncertainty penalty can still unlock a failing head after its actual mass is read. Raw gain summed across heads is a heuristic. Also, the two-read unbiased hybrid needs different sampling laws to minimize peak error and MSE. PROOFS.md gives exact counterexamples and an extension to deterministic k-read policies.

## Reproduction

Use a fresh writable extraction on little-endian x86-64 Linux with Bash, Python 3.12, NumPy, g++, GMP C++ headers/libraries and coreutils. Reference versions were Python 3.12.16, NumPy 2.3.5 and g++ 14.2. No model download, GPU or account connection is used.

```bash
bash replay.sh
```

The script verifies the manifest, extracts selected files from the preserved V66 ZIP into a new directory, builds three local libraries, replays both panels and compares nine deterministic outputs. It leaves the replay folder intact. Timings are excluded from equality tests. A different numerical library can propose a different safe spectral shift. Investigate any difference instead of replacing the archived results.

- **NEON_START.txt** is the solo continuation request.
- **PROOFS.md** covers integer verification, clipping, spectral bounds, mass coupling, scheduling and the sampling correction.
- **v67.py** seals and reads packets. **replay67.py** performs the main validation and **thin.py** the smaller table screen.
- **mass67.py** tests uncertain mass. **io67.py** replays stage requests. **summarize.py** checks V66 control totals.
- **observed/** contains the full decision, stress, wire-size, transfer, timing and mass records. **Lantern_V66.zip** is the unmodified original with its card, native code, geometry and sampling work.
- The input archive SHA-256 is d287b8319ebdb5e010f4c5ebdf930bf1cbc5d59314c544ad7958acd36b676647. V66 kit SHA-256 is b9d43638666cd7d045ca54c787598764c4aea0e6424663d1a649f5d839c5f98f.

This research reader assumes a trusted producer and immutable frame. It has no live generation, eviction or rollback protocol. Reject unsupported values, mismatched identities, stale pair entries and uncertified returns. Preserve the dense fallback.
