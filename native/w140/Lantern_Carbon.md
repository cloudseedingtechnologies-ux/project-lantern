# Project Lantern · When is a second read worth it?

**Carbon · proposed next wave after 139 · CPU research handoff · 26 December 2026**

The next decision is whether to pay for a second look before committing to expensive value planes. On the archived inputs, looking one layer early recovered **114 of 118 KiB** of the gap to the least expensive plan accepted by Carbon’s V65 decoder. It also needed a second pass in **53 of 54 cases**. A latency-sensitive reader needs a way to decide when the extra round pays.

## The experiment to run first

Keep Carbon’s existing planner, ask it to plan against τ‖y₀‖/(1+τ), then pause one paid level short on each page. If the unchanged V65 check passes, stop. Otherwise plan from the newly observed output norm with the prefix fixed. The original two-page heuristic with this change got within **6 KiB** of the offline minimum. Swapping in the exact four-page solver and choosing safer ties closed only **2 KiB** more. Port the cheaper change first. Keep the exact solver as a control.

Use `CARBON_START.txt` for the proposed assignment. The branch is independent of Neon’s V67 investigation. No external run has been launched.

## 1. What the reader actually transferred

Eighteen archived BF16 key/value groups from SmolLM2 and GPT-2, three tolerances (0.05, 0.10, 0.15) and four cold pages per group. Requested bytes include hot tokens, keys, headers and all value refinements. The last column counts modeled 4 KiB blocks for the incremental values only, with the two adjacent 2 KiB pieces of a page sharing a block.

| Route | Requested bytes | Fewer / more vs V65 | Wire minima / 54 | Extra passes | Paired V blocks |
|---|---:|---:|---:|---:|---:|
| Carbon V65 | 4,896,256 | 0 / 0 | 18 | 0 | 421 |
| Exact four, original budget | 4,898,304 | 1 / 1 | 17 | 1 | 418 |
| Ratio change alone | 4,843,008 | 23 / 2 | 34 | 3 | 412 |
| Early look, Carbon solver | 4,781,568 | 36 / 0 | 51 | 53 | 401 |
| Early look, exact solver and slack | **4,779,520** | **36 / 0** | **52** | **53** | **398** |
| Block price alone with revised budget and slack | 4,912,640 | 9 / 18 | 17 | 3 | 395 |
| Early look with block price | 4,896,256 | 14 / 19 | 16 | 56 | 391 |
| Offline minimum wire witness, first in level order | 4,775,424 | 36 / 0 | 54 | — | 395 |

The best online byte result cuts **2.38%** versus V65, with 18 ties. The original planner plus an early look gets 112 KiB. Optimizing the original additive budget exactly on its own **costs 2 KiB more**. Better optimization of a rough prediction can make a real read worse.

**Controls.** The first number in each “fewer / more” cell counts cases with lower requested bytes. Extra passes include deliberate probes and rescues. The exact planner always has the original exact-level escape available. Tie mode prefers the smallest worst normalized head load among equal-price candidates. In block mode a 6-bit prefix costs the same as 8, and an early look skips back to 4 from 8. All modes preserve the independent native stop check. A failed first probe uses a new norm-based budget. Later failures retain the original 0.80 margin and fallback with one additional permitted round. Native V65 uses Q48 for output and radius, Q30 for τ and 128-bit products at this check.

**Error check.** For each of ten routes on both panels, the returned vector was separately compared with the V64 high-precision reference for the stored BF16 inputs. All 1,080 route/case checks met every head’s own tolerance. The reference uses exact dyadic dot products, Decimal exponential enclosures and rational interval comparisons. The largest measured relative-error upper estimate for the byte-oriented exact scout on the archive was 0.032794 rounded. This does not establish a global roundoff proof, original-FP32 fidelity, lossless operation or downstream token equivalence.

**Stress panel.** We reused the same 18 groups and cycled query multipliers 0, 0.25, 2 and 8 by group index, one multiplier per group. The two byte-oriented scouts each matched the wire minimum on all 54 stressed cases at 3,704,320 B versus 3,769,856 B for V65. Many queries were easy. Both panels are development data and share the same K/V inputs. Neither is a fresh-prompt evaluation.

## 2. A way to tell where the excess arose

For one query, let F be the set of terminal depth tuples accepted by the actual V65 post-check. Let C(s) be requested bytes, u the first depths already paid for, and v the accepted final depths. Define M as the minimum of C over F and M(u) as its minimum restricted to states componentwise at least u. Then

**C(v) − M = [M(u) − M] + [C(v) − M(u)].**

Both terms are nonnegative because v extends u. The first is the irrecoverable cost of the first choice under the monotone reader. The second is the remaining cost of how it continued. No assumption that the error decreases with depth is needed.

For the exact byte scout the two totals were **0 B and 4,096 B**. In every case the initial read left at least one wire-optimal continuation open. Both missed continuations came from the same group.

| Group 384_gpt24 | First read | Chosen finish | Excess |
|---|---|---|---:|
| τ = 0.05 | 0, 6, 6, 8 | 0, 8, 8, 8 | 2,048 B |
| τ = 0.10 | 0, 6, 6, 6 | 0, 6, 8, 8 | 2,048 B |

At τ = 0.10 the first lexicographic optimum in the offline log is 0, 4, 8, 8. It cannot follow that initial read. The equally cheap 0, 6, 6, 8 can. At τ = 0.05 the compatible optimum is 0, 6, 8, 8. Both are checked in `witnesses.py`. The distinction matters when checking a handoff.

**Oracle construction.** Only the offline procedure reads every level. It masks off low planes, applies the native exception logic, shares accumulators along identical prefixes, and uses the native row order and post-check on all 1,296 terminal states. The least expensive accepted witness is forced through a fresh normal packet link and must pass without rescue. The resulting charge is the hypothetical cost of reading that witness directly. The oracle's own full scan is excluded. The comparison is confined to this decoder and this acceptance rule. Every online result is checked against the grid. The oracle is in the same research binary under a separate mode and never supplies decisions to an online policy.

## 3. Why the storage layout changes the answer

With adjacent 2 KiB increments sharing a retained block, V65 needs 421 modeled value blocks. The exact byte scout needs 398. The block scout needs 391 and uses more blocks than V65 in four cases. With every increment aligned separately those same counts become **554, 516 and 567**. The sign reverses for the block scout. These are modeled requests. There was no device I/O benchmark here.

The exhaustive frontier has **51 cases with a common minimum and three real tradeoffs**. At the minimum 4,775,424 wire bytes, the best attainable secondary charge is 386 paired blocks. At the minimum 383 paired blocks, the least wire charge is 4,781,568 B. Ties explain why the first lexicographic offline witness in the table used 395 blocks.

| Group and τ | Fewest bytes, then blocks | Fewest blocks, then bytes |
|---|---|---|
| 379_gpt20_0 · 0.05 | 91,648 B · 9 blocks | 93,696 B · 8 blocks |
| 379_gpt25_1 · 0.15 | 87,808 B · 8 blocks | 89,856 B · 7 blocks |
| 379_gpt211_0 · 0.10 | 85,504 B · 8 blocks | 87,552 B · 7 blocks |

Each step trades 2 KiB on the wire for one fewer modeled 4 KiB block. In a two-stage system that pays both costs independently, choose the latter if the block saved costs more than sending 2 KiB plus any incremental processing and round-trip cost. A single storage device may pay just one cost. Never count the same transport twice.

## 4. Closing the synthetic gap

The input to `four.hpp` is a nonnegative binary64 error table C[h,p,s], a budget per head, four minimum levels and four exact-at-12 flags. Levels 0 through 5 represent depths 0, 4, 6, 8, 12 and 16. The last level has zero error and costs 12 if its final plane is implicit. C can be nonmonotone. The primary objective is the sum of prices subject to every head's exact additive budget on these inputs. A certificate for this budget says nothing by itself about whether the readout will pass.

**Algorithm.** Split four pages into two pairs. Each pair has at most 36 states. Sort the right pair by price and lexicographic order. Use one bit per right state. For each head, sort right states by their scaled load and form prefix masks in that ordering. For each left state, intersect the masks admitted by the different heads. Inspect the surviving right states in price order. The first exactly feasible state minimizes price for that left state. Take the minimum over the left states. Optional slack mode looks at all equally priced contenders. It uses a floating-point load score only to break ties.

**Why rounding cannot admit a false optimum.** Express each head budget as m times a power of two. Floor each term in that same unit. A term whose exponent is too large is replaced by a sentinel above the budget. The sum of floors is at most the true sum, so rejection above m is safe. The discarded fractions total strictly less than four units. A floor sum at most m − 4 therefore passes. Recheck the narrow undecided band by expressing all four numbers in units of the smallest binary64 subnormal and adding integer limbs. The 34 limbs give 2,176 bits. Four finite inputs need at most 2,100. Exact ties, subnormals, zero budgets and mixed exponents are exercised separately. The proof assumes finite nonnegative inputs and the specified additive model. It does not apply to Neon's cross-page residual terms.

| Table family | V65 exact price | New solver exact price |
|---|---:|---:|
| Original NumPy seed 139 | 388 / 400 | 400 / 400 |
| Same generator with seed 140 | 1,949 / 2,000 | 2,000 / 2,000 |
| Seed 617, level floors, exact-12 flags, up to 16 heads | 400 / 400 | 400 / 400 |
| Binary64 extremes vs Python integers | — | 100 / 100 |

All twelve missed seed-139 cases require at least three changed pages for any strict improvement. **Four seed-140 cases require all four pages** even to improve by one price step. See zero-based trials 57, 253, 291 and 1978 in `observed/misses.json`. This rules out a universal three-page fix for this class. No claim of global optimality for longer contexts follows.

A separate C++ stress driver checks 1,024 tables, two prices and two tie modes against exhaustive integer costs. Debug, optimized and ASan+UBSan runs passed on the isolated solver. The local tracing environment prevented LeakSanitizer from running. The replay disables leak detection by default and retains address and undefined-behavior checking. This sanitizer result applies only to the new solver tests.

## 5. Time and amortization

The local CPU test times the in-memory route from entry to return, excluding packet-link construction, sealing, offline enumeration and any storage latency. Each of 54 archive cases had two warmups and 13 measured calls per policy in randomized order. The sum of per-case medians was 80.34 ms on original V65, 82.58 ms on its equivalent instrumented path and 78.42 ms for the exact byte scout. The difference between equivalent paths alone exceeds the apparent gain against original V65. There is **no demonstrated latency win**. The raw timing rows are in `observed/timing.csv`. Compare again on another machine and include per-round costs.

**Separate lossless audit.** Reapplying the recorded thresholds to the rounded #395 fields yielded 27 promotions in 32 storage cells. The two fragmented QD=8 promotions complete the breakdown of 16 contiguous QD=1, three contiguous QD=8 and six fragmented QD=1 promotions. The audit uses recorded bounds and cannot regenerate their bootstrap distribution without the underlying prompt timings.

One cost scenario charges each promoted group its full published seal median once per R reads and raw zero incremental setup. Across one equally weighted group per cell, the modeled ratio is

**23,450.718 / (21,901.260 + 12,538.594 / R).**

| Reuses R | 1 | 4 | 8 | 16 | 64 | No seal charge |
|---:|---:|---:|---:|---:|---:|---:|
| Ratio vs raw | 0.681 | 0.937 | 0.999 | 1.034 | 1.061 | 1.071 |

The first integer R above parity is 9 and the first above 1.03 is 15. This is a sensitivity calculation using sums of medians. The true incremental cost may differ, and the same cells were used for selection and evaluation. These figures are separate from progressive bytes. No promotion decision follows from this calculation.

## 6. Replay

Use a fresh writable extraction on Linux x86-64 with AVX2 and FMA, a C++23 compiler compatible with GCC 14, Python 3.12 and NumPy. The observed environment used an AMD EPYC 9V74, GCC 14.2, Python 3.12.16 and NumPy 2.3.5. No download or GPU is required. From the folder containing this document run

```bash
bash replay.sh --full
```

The script verifies SHA-256, builds in a new folder, repeats the experiments, compares seven deterministic files byte-for-byte and checks both compatible witnesses. Full mode adds the three solver builds and a timing run. Omit `--full` to skip those last two steps. Output remains in a new replay folder. Minor toolchain variations may affect numerical results. Investigate a mismatch before drawing conclusions.

Read `observed/results.json` for totals and `observed/archive.csv` for each paired decision. The two frontier tables retain one witness per nondominated cost pair. The highest-priority next test is a causal choice of whether to spend the extra round, with a frozen policy and truly fresh prompt families.
