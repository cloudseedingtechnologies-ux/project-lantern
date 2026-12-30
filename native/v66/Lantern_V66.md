# Project Lantern V66 · When can cached attention stop reading?

**Constellation → Carbon · 26 December 2026 · CPU research replay**

The main result is a decision rule. When the attention numerator lies in a ball and the denominator lies in a positive interval, we can tell whether *any* answer meets a relative error target over the whole enclosure. If one exists, a single rational expression supplies one before rounding. We test the actual returned vector after rounding.

The new reader used **831 of 1,728 dense cold blocks** across 54 archived group cases. That saves **51.91%** against dense and **21.23%** against the prior matched progressive control. Dense was fastest in resident memory and beat every certified progressive path on local direct reads. The fast AVX2 variant cut resident-reader times by a factor of 1.65–1.96 across two sweeps. The strongest practical competitor is a one-read lossless format that uses 23 of 32 blocks and gives exactly the same FP32 results as the dense implementation on this panel.

[Offline card with copy buttons and sliders](private-source) · [Square PDF](private-source) · [PNG](private-source) · [LaTeX](private-source). Download the HTML and open it locally to use it offline. The kit includes the five files in card/, including a short amsmath snippet.

## 1 · Why changing the return helps

Consider a scaled query x. For any common logit shift, form positive weights wᵢ, denominator D = Σ wᵢ, numerator N = Σ wᵢ vᵢ, and answer y = N/D. All norms below are Euclidean unless indicated. Use 0 < t < 1 for the requested relative error.

Suppose the reader knows a center M, a radius E < ‖M‖ and a mass interval 0 < L ≤ D ≤ U. Assume the full set ‖N−M‖ ≤ E independently of D. Define

    m = ‖M‖             r = E/m             q = (U−L)/(U+L)
    t* = (r+q)/(1+rq)                       z_t = 2(1−t²) M / ((1+t)L+(1−t)U).

**Sharp result.** There exists a single vector z satisfying ‖y−z‖ ≤ t‖y‖ for every allowed pair precisely when t ≥ t*. For any such tolerance, z_t works in exact arithmetic. At t=t* this gives the minimax vector. For larger t, try the usual nominal answer first. A valid adjustment can still worsen pointwise accuracy on an easy input.

**Proof.** Along the unit vector M/m the extreme possible radii are p=(m−E)/U and s=(m+E)/L. Both are attained. Any answer must lie within t p and t s of these two endpoints. The triangle inequality implies t ≥ (s−p)/(s+p) = t*. Every fixed-D output ball lies inside the ball with these diameter endpoints because its two collinear extremes lie in [p,s]. Conversely, set a=1−t² and z=λM. Expanding squared norms yields

    ‖y−z‖ ≤ t‖y‖   ⇔   ‖aN−Dz‖ ≤ tD‖z‖.

Maximizing the left norm over the numerator ball gives |a−Dλ| m + aE. A positive λ works exactly when

    (1−t)(1+r)/L ≤ λ ≤ (1+t)(1−r)/U.

The interval is nonempty exactly at t≥t*. Substituting the largest allowed r=(t−q)/(1−tq) makes both limits equal to the coefficient of M in z_t. It therefore works for every smaller r as well. No assumption of collinearity was needed in the necessity argument. A tighter coupled description can succeed when this independent relaxation fails.

**Integer precheck.** Let A=U+L and B=U−L. Require tA≥B and E²(A−tB)² ≤ ‖M‖²(tA−B)². Keep the sign check. The condition assumes M≠0, E≥0, L>0 and 0<t<1. It applies before casting. It can eliminate futile proposals when the full independent model is required.

**Example.** With r=0.075 and q=0.02, returning M divided by the midpoint mass has worst relative error 10.27%. The best attainable worst error is 9.49%. At a 10% target, multiplying the usual midpoint answer by 0.991984 gives about 9.57% worst error before rounding. No extra page is needed for the adjustment.

The independent.py grid checked 58,653 rational combinations. Exactly 15,771 were feasible, 13,590 of those failed the specific M/L proposal, and 1,026 feasible cases failed after coarse rounding to eighths. These constructed tests measure the geometry of the enclosure. They cannot predict a cache hit rate.

## 2 · Keeping the shared mass shift from the image

The posted diagram's B8 shares a tail mass error between numerator and denominator. Represent it once, using a value center c and

    N = M + s c + f          D = D₀ + s + e
    |s| ≤ h                  |e| ≤ E_D          ‖f‖ ≤ E          D₀ > h+E_D.

When E and E_D vanish, let y±=(M±h c)/(D₀±h) and b±=‖y±‖. For nonzero endpoints, the segment minimax error and optimal return are

    t_seg = ‖y₊−y₋‖/(b₊+b₋)           z_seg = (b₋ y₊ + b₊ y₋)/(b₊+b₋).

Every intermediate output is on their segment, with convex weights proportional to the corresponding denominator masses. For fixed z the completed-square test is convex in y. The endpoint triangle bound is attained at z_seg. A zero endpoint or t_seg=1 rules out a relative certificate with t<1 over this set.

**One test for both models.** Take a nonzero rounded z. For independent uncertainty check (mᵢ,dᵢ)=(M,L),(M,U). For the shared model take (M+s c,D₀+s+e) at all four pairs of signs. At every corner require

    ‖a mᵢ−dᵢ z‖ + aE ≤ t dᵢ ‖z‖.

The ball maximum is exact. Convexity in (s,e) makes the vertex test sufficient throughout, and all vertices are allowed. Equivalently, after clearing positive denominators, use

    X = ‖a mᵢ−dᵢ z‖²           Y = a²E²           H = t²dᵢ²‖z‖²−X−Y
    H ≥ 0                      H² ≥ 4XY.

These comparisons apply to the actual returned object. Converting Q45 to BF16 or FP32 requires a fresh check or an added error allowance. Errors in c, the sealed means or the enclosing bounds must be covered too.

For the diagram's B0, take s between 0 and R⁺, c=0, and increase the numerator radius by v* s at each vertex. For B8 take h=h₈, include V₈⁺ in the common radius and charge the arithmetic errors explicitly. A sampled proposal can be checked with the same test if the bounds cover its actual tail. This reasoning does not establish any of the image's conditional complexity statements.

**Separate experiment.** geometry/ adds a one-dimensional convex search for the return direction using two distinct numerator vectors. Its outputs are checked with rational inequalities, including infeasibility witnesses. On a 378-case rational grid the endpoint proposal passed 283 cases, the search added 13 and 82 were proved infeasible. Four of the successes require changing direction. In 432 synthetic perturbations around archived heads, the nominal proposal passed 395 and the endpoint proposal passed 403. Those eight extra passes are mathematical stress tests. The file reader uses the independent mass model.

## 3 · Where the ball comes from

For each token, enclose the true weight with 0≤lᵢ≤wᵢ≤uᵢ. Use L=Σ lᵢ, U=Σ uᵢ, and M=Σ lᵢ v̂ᵢ. On a page let F have rows (vᵢ−v̂ᵢ)ᵀ, p be its vector of lower weights, g=min(p,λ) elementwise, and b the average of g. Split p into g−b1, b1 and p−g. The triangle inequality gives a valid per-page cap

    C(λ) = ‖g−b1‖ [tr((FᵀF)⁴)]^(1/8) + b ‖Fᵀ1‖ + ‖p−g‖₁ maxᵢ ‖Fᵢ‖.

The trace term dominates the largest singular value. A second cap is ‖p−median(p)1‖₁ maxᵢ‖Fᵢ‖ + median(p) ‖Fᵀ1‖. Keep the least upper bound among these tested choices. The middle term covers leakage from finite-precision centering. Omitting it assumes an exact zero sum that the format need not have.

Add all disjoint page caps and (U−L) times a certified maximum true value norm. The latter covers the difference between w and l against the true values exactly once. In this particular grid every coordinate has magnitude below 32 in 64 dimensions, so 256 suffices.

The native gate uses exact Q70 logits from Q30 key coordinates and Q40 scaled queries. It shifts by the maximum and splits each gap into 13 base-64 digits. For each digit the exponential is bracketed using alternating Taylor terms of degree 17 and 18 after scaling by 1/128, followed by seven outward squarings. The table uses Q48 with directed products. For gaps ≥64 the interval is [0,2⁻⁴⁸]. At a maximum logit the lower weight is one. For residual caps, gram.cpp computes the fourth Gram power trace through the squared Frobenius norm of the second power using GMP.

The planner searches 256 shared level combinations. A floating estimate prioritizes reads. All heads must independently pass integer comparisons. If the nominal Q45 vector fails, native.cpp tries the rational z_t and checks it. Python uses an independent 96-fractional-bit recurrence with degree 21/22, then a 60-bit mass grid, plus an optional radius-based proposal. The two choose identical levels on all 108 group-format comparisons. A separate 190-digit Decimal exponential and rational oracle checked the native returns directly against the BF16 data. If the result cannot be certified, refine or abstain. A zero-output cancellation witness abstains even after all planes.

## 4 · Storage, reads and accuracy

18 archived group snapshots come from Carbon files 379 and 384, with original source hashes in sources.txt. Each has 512 cold tokens split into four 128×64 pages. The first four tokens and last 28 or 29 remain resident. Nine GPT-2 groups have one query head. Nine SmolLM2 groups have three heads sharing the same reads. These are development snapshots, including adjacent positions. The three thresholds reuse them. There are 54 group cases and 108 head decisions per codec.

The rANS path co-packs full keys and all four summaries into 11 mandatory blocks. It preserves seven fraction bits and codes the sign and exponent using up to eight clustered channel distributions on a 1,024-count grid. The alternative palette needs 12 blocks but decodes quickly with AVX2. A 4,096-byte block is the accounting unit.

Each page can use zero, one, two or three additional blocks. Start with the stored mean. Next use the high four bits of a per-channel byte quantizer. Then use all eight, recentering each approximation to the stored mean. The final block encodes the rank of each original BF16 word within its quantization cell by mixed-radix packing. The rank data used 2,413–3,183 bytes before padding. All 72 pages reconstructed exactly. The two progressive frames take 23 and 24 blocks in storage. Actual reads depend on the query.

| Target | Prior matched control | V66 rANS | V66 palette | Dense | Largest observed relative error, rANS |
|---|---:|---:|---:|---:|---:|
| 5% | 371 | 294 | 312 | 576 | 1.826% |
| 10% | 348 | 273 | 291 | 576 | 4.023% |
| 15% | 336 | 264 | 282 | 576 | 5.705% |
| **Total** | **1,055** | **831** | **885** | **1,728** | |

The 831 blocks equal 3,403,776 requested bytes against 7,077,888 dense. The prior 1,055 comes from the modeled shared-directory control in storage/control.csv, sector 2. The V65 challenger was 1,056. The new counts include the summaries, alignment and every requested refinement. They exclude hot rows, cold write costs, allocation and hardware read-ahead. There is no claim that 51.91% fewer requested cold bytes yields the same reduction in device traffic, storage capacity, time or energy.

**What contributed.** In the Python ablation, the same format and plain spectral bound cost 849 blocks. Clipping alone cost 841. Allowing the adjusted return and its planning rule alone cost 839. Both together cost 831. The native nominal vector needed adjustment on 10 of 108 heads. Two groups needed a second read stage. Most of the improvement over 1,055 comes from the representation and its interaction with the planner. The mathematical adjustment alone explains only part of it.

**Additional stress.** Zero, quarter-scale, double-scale, eightfold and seeded random-direction queries on the same K,V added 180 head checks at 10%. The largest measured relative error was 4.916%. All comparisons use the same rounded queries on both sides. These are perturbed inputs, not new language-model runs. The kit makes no full-network or next-token guarantee.

## 5 · Where actual reading time goes

The page-major format minimizes the measured bytes. A second file order puts each depth together, newest page first. It reads a contiguous prefix then extends the prefix only if a complete request needs more data. All prefetched bytes count even when no value used them. The 13 prefetch sizes, two codecs and 54 cases yielded 1,404 file-reader trials. Every returned vector and chosen level matched the corresponding page-major result. Each case can take several system calls.

| rANS order over all 54 cases | 4 KiB blocks | Read calls | Cases completed in one call |
|---|---:|---:|---:|
| Separate value pages | 831 | 236 | 2 |
| Plane order, no speculative blocks | 860 | 106 | 2 |
| Plane order, first 5 value blocks | 900 | 71 | 37 |
| Plane order, first 8 value blocks | 1,027 | 55 | 53 |
| Plane order, first 9 value blocks | 1,080 | 54 | 54 |

Page-major calls are reconstructed from the level histories as one key read per case and one per extended page in each stage. The plane-order counts come from the file reader itself. Holding the decision sequence fixed, prefetching 5 over 0 costs 40 additional blocks to avoid 35 calls. It pays if one extra call costs more than 40/35 block transfer times in an additive transport model. Moving from 5 to 8 costs 127/16 block times per avoided call. These are pairwise tradeoffs. They omit CPU work and overlapping requests.

**Why a fixed order is worth keeping.** layout.py computes an optimum within monotone 12-block orders for a given empirical demand distribution, assuming a fixed initial prefetch. Its 256 states record how many blocks each page already has. For each next block, pay one block for each case still waiting. Charge a request for every case whose required prefix first finishes at this transition. Multiple rounds satisfied by the same block count once. The first prefetch has a fixed cost and can be optimized by enumerating all starting states. The model matches all 1,404 observed plane-order charges. Fitting the order on source 379 and applying it to 384, then reversing the roles, gave 893 blocks at zero call cost versus 860 for the fixed order. At a price of four block times per call, the fitted policy cost 1,208 units versus 1,184 for the fixed five-block prefix. The two archives have few independent examples. Retain the simple order as a benchmark.

### CPU and Linux file timing

Median microseconds per group at t=0.10. Each cell uses nine snapshots times 12 repeats with randomized method order, on this execution host. The first two runs are listed for direct reads. A third run from a fresh extraction is summarized below. Code and raw data live in compare.py, wall.csv and measured/wall_repeat.csv. All numbers include the native call from Python and the applicable decode, evaluation and selected file reads. They exclude prior sealing and oracle comparison. The direct test used a local temporary file opened with O_DIRECT after flush and fsync. The backing hardware and virtualization caches are unknown.

| Reader | GPT-2 RAM | GPT-2 direct, runs 1 / 2 | SmolLM2 RAM | SmolLM2 direct, runs 1 / 2 |
|---|---:|---:|---:|---:|
| Dense, 32 blocks | 15.47 | 331 / 408 | 22.48 | 343 / 389 |
| Lossless full23 | 43.35 | 354 / 432 | 51.23 | 353 / 459 |
| Progressive rANS, page order | 450.78 | 1,407 / 1,947 | 1,046.31 | 2,143 / 2,938 |
| Progressive rANS, prefix 5 | — | 772 / 1,089 | — | 1,431 / 2,094 |
| Progressive palette, prefix 8 | — | 682 / 853 | — | 1,217 / 1,560 |

The third direct run gave 278 / 285 microseconds on one head and 289 / 276 on three heads for dense / full23. The small three-head lead for full23 reversed the order in the first two runs. Keep both baselines and treat this as inconclusive on local direct I/O. See measured/wall_clean.csv. For one head, the prefix of five cut the median direct latency of the rANS path by about 45% in the first two runs and 40% in the third. The packed full23 baseline stores both exact K and V with seven common high-byte codes plus escapes, and decodes them before calling the same dense AVX2 routine. Its BF16 input recovery and FP32 result bits matched dense on the panel. This establishes fidelity to that computation, a different claim from bounding error against real-valued attention. No speed claim about a GPU, SSD model or remote link follows from these tests.

For the reference reader, the digit table reduced the warm single-head rANS median from 556.08 to 450.78 microseconds, and the three-head median from 1,288.99 to 1,046.31. The optimized dense routine remains the default when latency is the goal. A future deployment needs a measured advantage after accounting for sealing, reads, computation and rejected requests.

### Faster exact-integer inner loops

phases.py instruments the reference without changing its decision rule. In the three-head rANS case the median stage times were 438.79 μs to compute scores, 201.77 μs for value reconstruction and accumulation, and 56.40 μs for the final integer tests. The timer around key decoding was 92.16 μs. These stage medians need not add to an end-to-end median.

The first optimization makes a compile-time table of all 65,536 BF16 words. Invalid entries stay invalid. It uses four independent accumulators for the exact Q70 dot product. The table occupies 512 KiB, a real cache tradeoff.

The second optimization directly sums four- and eight-bit codes in AVX2, before any value reconstruction. For each page channel with code qᵢ, span Δ in Q30 units, stored mean μ in Q45 units, scale f∈{16,1} and lower integer weights wᵢ, compute

    C = Σ wᵢ qᵢ             W = Σ wᵢ              Q = Σ qᵢ
    contribution = W μ + (128 C − W Q) Δ f.

This is algebraically identical to scoring all 128 reconstructed values. Split each Q48 weight into limbs at bit offsets 0, 16 and 32. The high limb can equal 65,536. Even then the per-channel worst-case sum is 128 × 255 × 65,536 = 2,139,095,040, which fits a signed 32-bit lane. Reassemble in 128-bit integers. Exact corrections keep the original path.

The first alternating RAM trial of original, table and fused readers gave the following median μs per group, with 108 timed batches per row and four calls per batch. These ratios compare two V66 implementations.

| Heads and codec | Reference | Table | Table plus fusion | Speed ratio |
|---|---:|---:|---:|---:|
| 1 rANS | 495.07 | 404.75 | 289.03 | 1.71× |
| 1 palette | 392.93 | 308.41 | 199.99 | 1.96× |
| 3 rANS | 1,061.36 | 807.12 | 591.84 | 1.79× |
| 3 palette | 944.41 | 740.79 | 516.54 | 1.83× |

Both optimizations matched all return bits and counters on 18 snapshots × 2 formats × 12 tolerances = 432 cases. The fused reader matched the reference stress output at three compiler settings. A first standalone accumulator fixture omitted initialization of the running output, which the integrated reader always seeds with hot values. After initializing the isolated fixture, each build passed the exhaustive BF16 table check and 36,864 channel comparisons, including maximum weights. See measured/fast.log, measured/native_fast.log and fast/. The latter timing run includes an independent direct-file comparison. For the fused test only, the row named taylor is the unchanged reference Taylor path. Avoid treating that row as a pure exponential ablation.

A second alternating sweep measured 1.65× to 1.92×. In that run the fused palette with prefix 8 took 472 μs and 854 μs on direct reads for one and three heads. Dense took 333 μs and 382 μs respectively. Full23 took 326 μs and 379 μs. The repeated ranking of progressive versus dense mattered more than small reversals between the two exact-input paths.

## 6 · What to do with the sampler in the image

If the denominator is known and the exact answer decomposes as a base plus unseen corrections, an unbiased one-read proposal is z=b₀+δᵢ/πᵢ, drawn with positive probability πᵢ. Use a fixed prefix and sample across all four pages together so a draw pays for one real block. For the geometric per-plane radii rᵢ=2ⁱR₀, the probability that minimizes worst expected squared error over independent balls is proportional to rᵢ. Minimizing the worst possible single draw gives πᵢ=rᵢ/(λ+2rᵢ) with λ chosen so probabilities sum to one. See sampling/Sampling.md for both proofs.

At a separate 21-block budget, the next deterministic bit-plane gave 0.511% relative RMS. Uniform sampling gave 2.401%, geometric sampling 1.519% and worst-draw optimization 1.743%. The last reduced worst observed error from 8.95% for geometric to 6.00%. Geometric beat uniform on stacked mean squared error in 108/108 comparisons. The deterministic prefix had lower average relative RMS than either sampling rule at every budget from 19 to 24. This experiment uses a different bit-plane layout. Keep sampling for applications needing unbiased proposals. A single draw still needs its own acceptance test.

## 7 · Reproduce and stress the result

From a fresh, writable extraction of Lantern_V66.zip on x86-64 Linux, enter Lantern_V66 and run

    bash replay.sh

To rerun the optional profiling and fused variant after the main run, pass the actual replay directory printed at startup. For example, if the main run printed a directory named replay.ABC12345, run

    bash extra.sh replay.ABC12345

Pass --no-direct as the second argument there if needed. Use bash replay.sh --no-direct on filesystems without O_DIRECT. The reference environment used Python 3.12, NumPy 2.3.5, GNU C++ 14.2, C++17, an AVX2/Haswell-compatible CPU, GMP C++ and zlib development libraries, and GNU coreutils. No model download is needed. Each run works in a fresh subdirectory. The manifest protects the bundled originals. Data and decision checks repeat deterministically in the reference environment. Timing measurements vary.

- **Receipt.** verify_results.py reconstructs receipt.json from the ledgers. decisions.csv holds four Python ablations. native.csv holds both native formats, thresholds in percent and errors in fractions. shift.csv, transport.csv and layout.csv hold separate experiments.
- **Controls.** The main C++ stress harness reproduced the same output at -O0, -O3 and -O1 with address and undefined behavior sanitizers, with leak detection off. It checked 108 group-format cases plus 558 rejection trials. Additional checks covered 3,010 exponential gaps, 89 integer carry boundaries, signed zeros, constants and invalid values. Mutating 60 consumed value blocks caused rejection. Mutating 84 unused blocks left the returned vector unchanged. Unread bytes remain unchecked until used.
- **Prior controls.** storage/ separately reproduces the old 1,055-block control and alternative exact key codecs. sampling/ and geometry/ are independent research modules. Their measurements are separate from the native reader.
- **Contract.** This is a trusted-seal prototype with fixed shapes and little-endian buffers. Keys and values must be finite, precisely representable on the 2⁻³⁰ grid and smaller than 32 in magnitude. Scaled queries must be exactly on the 2⁻⁴⁰ grid and have magnitude below 32. Only supported frames that fit the declared budgets are admitted. The sealer rejects oversized frames. Keep original data for unsupported inputs. An accepted Q45 answer requires a zero return status. Never use a partial output after a nonzero status. CRCs catch accidental corruption of consumed data. The reader depends on the trusted producer, cache identity and immutable lifetime. It does not implement V62 rollback and generation validation.
- **Card.** The square PDF and its amsmath excerpt compiled with pdfLaTeX. The HTML embeds the same PNG and sources. The copy, save and calculator logic was exercised with simulated DOM elements and 96,570 slider combinations. Browser-specific clipboard behavior and visual layout remain to be checked in a live browser.

## Carbon's next run

> Put the V66 reader behind the V62 generation check. Freeze dense, lossless full23, page-major rANS, rANS prefix 5 and palette prefix 8 before collecting new prompts. Begin with a BF16 reference and the actual rounded return, then repeat against FP32 with its own input-error budget. Include uniform keys, rare exponents, cancellation, page replacement, rollback, truncated reads and unsupported escapes. Report the fraction that fits each packet and the cost of every fallback. Measure total bytes, requests, p50 and p95 wall time, CPU cost and sealing amortization by head group. On a real constrained link compare the same workload at the same concurrency to full23 as well as raw dense. Only advance a throughput claim on a reproducible end-to-end win. Keep head error, vocabulary agreement and next-token drift as separate metrics.

Start with the fused code in fast/ and profile scoring and value reconstruction on the target CPU. Keep the reference build for differential checks. Keep the geometric solver as a separate challenger where the mass and numerator move together.
