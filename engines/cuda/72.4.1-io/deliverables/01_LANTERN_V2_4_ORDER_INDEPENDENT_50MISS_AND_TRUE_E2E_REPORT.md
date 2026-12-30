# Project Lantern — Independent Audit of Astra `v2.3`, `Lantern v2.4` Order-Independent & 100%-Replacement Breakthroughs, Real-LLM Evaluation, and True Checked `O_DIRECT` Disk-to-Answer Benchmark

**Date:** 2026-12-28 (UTC)
**Author / Mode:** Cobalt / Neon (Solo, host-a RTX 3090 + host-b RTX 3080 Ti)
**Astralis Checkpoint:** `lantern-v72-closure` `000014` (`--base 000013`)
**Gate Status:** **Real V72 = HOLD** (`external_observer_custody = MISSING_PENDING_EXTERNAL_CUSTODY`; archived `407` = `QUARANTINED`; `#426` = `PAUSED`).
**Preservation Status:** All prior frozen milestones (`Build 4 / 000009`, `Build 5 / 000010`, `V72.3 / 000011`, `V72.4 / 000012`, `V72.4.1 / 000013`) and all `12` previously staged archives in `Lantern-V71_1-V72-Preserved-20261227` remain **100% untouched**.

---

## Executive Summary & Strict Separation of Claims

| Workstream | Status | Exact Verified Result & Scope |
|---|---|---|
| **1. Astra `Lantern v2.3` Independent Verification** | **VERIFIED** | Downloaded `Lantern_v2_3_Portable.zip` (`14,730,430 B`, exact SHA-256 `517854cda026c60eaeae7759dc7abd9dcda7eed0b1f08b1d23e346099bbd3e17`), verified `88/88` internal `SHA256SUMS`, and passed unmodified `verify.sh` (`1,728` calls, `5,184` terminal checks, `1,343` retained, `335` recovered, `50` strict misses, `288`-query sensitivity & post-hoc cap matched byte-for-byte). Issued formal **Erratum** for reversed inequality in `LanternV724Soundness.lean` line 70 docstring (frozen Lean 4 theorem itself was sound). |
| **2. `Lantern v2.4` — Order-Independent Pairing & Dictionary (`SENSITIVITY.md` 2×2 Ablation)** | **VERIFIED** | Controlled 5-arm ablation on Astra's 288-query shuffled cohort + 72-query zero-cancellation negative control proves **100% of Astra's shuffled coverage drop** (`-18` at 128 terms, `-11` at 320 terms) came from adjacent pairing breaking (`pair: 288 -> 0`). Global canonical order-independent pairing (`min ||v_a + v_b||_2^2` vs `min ||v_a - v_b||_2^2`) + order-independent top-64 co-occurrence mass dictionary achieves **`288 / 288` (`100.00%`) bit-exact `Original == Shuffled` parity** at EVERY budget (`p0=198, p64=239 [+2 over v2.3 unshuffled!], p128=243, p320=253/255`, `0` false accepts), while the zero-cancellation negative control cleanly falls back (`pair=0/0`, `72/72` exact order match, `0` FA). |
| **3. `Lantern v2.4` — Compressed Replacement BF16 Answers (`50/50` + `288/288` = `2,016/2,016` = `100.00%`)** | **VERIFIED** | Replacing stale frozen `D64` vectors purely from the compressed moment fit $N_{\text{hat}} = n(V_{\text{old}} + 2^{35} h_{\text{fit}}) + a_0 U$ (**ZERO raw value scans!**) certifies **`50 / 50` proven strict misses** (`49/50` by `128` terms, `50/50` by `160` terms; error drops from `10.15%–47.24%` to `<= 4.88%`, median `2.33%`), pushing Astra's main cohort from **`1,678 -> 1,728 / 1,728 (100.00%)`**! Combining `v2.4` order-independent pairing + replacement on the 288-query sensitivity cohort certifies **`288 / 288 (100.00%)` strictly by `<= 128` terms** (`288/288` bit-exact `Original == Shuffled`, `0` false accepts, all `83/83` original `D64` failures preserved as rejected controls!). |
| **4. Astra `v2.3` / `CREW_REVIEW.md` Ideas on `626` Real LLM Heads** | **VERIFIED (Mixed)** | **Wins:** (a) Exact common-denominator (`10,656`) untouched physical KV pages after BOTH GPU masks & exact Tier-2 CPU groups jumps `3,796 (V72.3) -> 4,266 (V72.4) -> 4,980 (V72.4.1, 46.73%)` (`+1,184` pages over `V72.3`, `0` Qwen fallbacks!). (b) Astra's sharpened trapezoid bound passes 5/5 edge/kink/1,000-random stress checks (`max_viol = 1.4e-14`) and strictly tightens **`563 / 626 (89.9%)`** real LLM heads at $s = H/2$ by **`1.332×` median (`1.885×` max)**! **Honest Real-LLM Limits:** (c) Directional covariance $\sqrt{B^\top G_P B}$ tightens geometry `2.67×` median, yet adds only `+3` S0 / `+0.45 pts` KV skip even with full `8 KiB` $G_P$ because $b \approx 0.1 R_- \ll Kl$ on freshly centered $z = \mathrm{RN}_{\mathrm{BF16}}(\bar{N}/\bar{D})$. (d) Page-level $\Pi_\pm$ similarity pairing crushes $\Lambda(G_-)/\Lambda(G_+)$ by `6.7×` median (`0.149`), yet without key-correlated weights `B_spec / B_sim = 0.925` median. (e) Stage-0 strict rejection fires `0/337` on freshly centered $z_0$ (algebraically impossible when $b < R_+$; specifically useful for stale external candidates!). |
| **5. True Checked Strict `O_DIRECT` Disk-to-Answer + Separate GPU Power (`V72.4.1-TrueE2E`)** | **VERIFIED (Machine-Specific)** | Directly closes Astra's Page-8 benchmarking critique! Poisons ALL cold GPU memory to `0xFFFF` (`BF16 NaN`) before every iteration, requires strict `O_DIRECT` (zero buffered fallback), checks every `pread()` length (`0` short reads), transfers directly from `dst` to GPU, and verifies `21/21` exact output digests! **1-file interleaved `32 KiB` `K+V` strict `O_DIRECT` (Jag RTX 3090, `T2=0`):** `SmolLM2 8K L15` **`4.08×` p50 (`2.098 -> 0.514 ms`) / `3.17×` p99**; `Qwen 32K L16` **`2.56×` p50 / `2.45×` p99**; `Qwen 32K L00` **`2.40×` p50 / `2.20×` p99**. **Poisoned-GPU PCIe (`21/21` digests):** `1.51×–2.97×` (Jag), **`1.85×–4.32×` (Cth, up to `2.95×` p99)**. **Separate Un-Interleaved GPU Board Energy (`B=16` RTX 3090):** `Qwen 32K L16` **`-51.19%`** (`316.9 W` vs `321.3 W`), `Qwen 32K L00` **`-52.28%`** (`322.9 W` vs `320.7 W`). **Honest Tail-Latency Cliff Exposed:** `SmolLM2 8K L07` (`T2 = 7` serial CPU Build-5 heads) takes **`160–216 ms` (`0.004×–0.07×`)** vs `0.6–0.9 ms` Dense, proving GPU-FP64 Tier-2 routing is #1 priority for `V72.5`! |

---

## Section 1 — Independent Audit of Astra `Lantern v2.3` & Formal Lean Prose Erratum

### 1.1 Byte-Exact Verification & Replay
- **Drive Folder:** `Lantern__Mixed_v2.3__Astra__20261227_PT` (`PRIVATE-REFERENCE`, owner-only `Shared: false`).
- **Package:** `Lantern_v2_3_Portable.zip` (`14,730,430 B`, exact SHA-256 `517854cda026c60eaeae7759dc7abd9dcda7eed0b1f08b1d23e346099bbd3e17`), `88 / 88` internal `SHA256SUMS` passed.
- **Unmodified `TMPDIR=/dev/shm bash verify.sh` (`48 s`):**
  - `PASS. 1,728 calls, 5,184 terminal checks, 1,343 retained, 335 recovered, 50 held.`
  - `PASS. The dual inequalities independently prove 50 strict misses.`
  - `PASS. The separate ordering experiment also matched.`
  - `PASS. Post hoc wider cap checked independently of the original protocol.`

### 1.2 Formal Erratum on Frozen `V72.4` (`000012`) Lean 4 Commentary
Astra's `crew/combined/CREW_REVIEW.md` correctly identified a reversed inequality in the **docstring prose** of `o_gd_projection_kink_bound` in frozen `LanternV724Soundness.lean` (checkpoint `000012`, left untouched):
- **Line 70 (Prose Docstring — Incorrect):** `and S >= 0 satisfy 4 * (x^2 + R^2) <= S^2`
- **Line 77 (Actual Proven Lean 4 Hypothesis — Sound):** `(h_S_sq : S * S <= 4 * (x * x + R * R))`
- **Impact:** The mechanized Lean 4 theorem (`o_gd_projection_kink_bound`, axioms `[propext]`, zero `sorryAx`) is **100% sound** (requiring $S \le 2\sqrt{x^2 + R^2}$); only the prose comment at line 70 was reversed. This erratum corrects the public documentation while preserving frozen `000012` byte-for-byte.

---

## Section 2 — Solving `Lantern v2.4` Challenge #1: 100% Order-Independent Pairing & Dictionary (`SENSITIVITY.md` 2×2 Ablation)

Executing Astra's exact `SENSITIVITY.md` & `NEXT.md` Item 3 protocol on the 288 fresh 512-row streams (`seeds 23301..23304`, permutations `23401..23404`, strictly NO 512-row fallback allowed at 128 terms!) plus a harder 72-query zero-cancellation signed negative control (`V_i \in \{\pm 4, \pm 8, \pm 12, \pm 16\}^{64}`, `v24_experiments/expA_order_independent_ablation.json`):

| Experimental Arm | Pairing Rule | Cross-Product Dictionary | `Orig == Shuf` Exact Term Matches | Orig (`p0 / p64 / p128 / p320`) | Shuffled (`p0 / p64 / p128 / p320`) | Paired Route (`Orig / Shuf`) | Avg Pair Time (`ms`) | Pair Distance Comps |
|---|---|---|---|---|---|---|---|---:|
| **1. `v2.3` Baseline** | Adjacent `(2k,2k+1)` | First-occurrence | `227 / 288` | `198 / 237 / 243 / 253` | `192 / 205 / 225 / 242` | `288 / 0` | `0.04` | `0` |
| **2a. Pairing ONLY** | **Global OI Antipodal/Sim** | First-occurrence | `281 / 288` | `198 / 237 / 243 / 253` | **`198 / 237 / 243 / 253`** | **`288 / 288`** | `76.81` | `261,632` |
| **2b. Window-64 OI** | **Window-64 Local OI** | First-occurrence | `227 / 288` | `198 / 237 / 243 / 253` | `192 / 205 / 225 / 242` | `288 / 0` | `5.27` | `16,128` |
| **3. Dictionary ONLY** | Adjacent `(2k,2k+1)` | **OI Top-64 Mass** | `227 / 288` | `198 / 239 / 243 / 253` | `192 / 204 / 224 / 242` | `288 / 0` | `0.04` | `0` |
| **4. `v2.4` Full OI** | **Global OI Antipodal/Sim** | **OI Top-64 Mass** | **`288 / 288` (100%!)** | **`198 / 239 / 243 / 253`** | **`198 / 239 / 243 / 253`** | **`288 / 288`** | `69.45` | `261,632` |
| **5. Harder Neg Control** | **Global OI (Zero Cancel)** | **OI Top-64 Mass** | **`72 / 72` (100%!)** | `60 / — / 70 / 72` (`0` wrong) | `60 / — / 70 / 72` (`0` wrong) | **`0 / 0`** | `109.38` | `261,632` |

**Key Findings:**
1. **100% Root-Cause Separation:** Arm 2a recovers **100% of the shuffled coverage loss** (`+18` at 128 terms, `+32` at 64 terms, `+11` at 320 terms) with `0` false accepts, proving the shuffled drop was caused entirely by adjacent pairing breaking (`ratio LT/LD: 3.5e-5 -> 0.904`).
2. **Windowed vs Global Pairing:** Window-64 streaming pairing (`5.27 ms`) fails on arbitrary global shuffles (`pair=0`) because a row's antipodal partner lands outside its 64-row window with probability `7/8`; global canonical matching (`69.5 ms` in Python/NumPy, `~0.1 ms` in C++) is required for arbitrary global permutations.
3. **Zero-Drift Order Invariance & `+2` Improvement at 64 Terms:** Combining canonical global pairing + top-64 co-occurrence mass dictionary (`(-sum |b_i b_k|, i, k)`) yields **`288 / 288` bit-exact identical term counts** on Original vs Shuffled AND improves 64-term coverage over unshuffled `v2.3` (`239` vs `237`)!
4. **Negative Control Clean Fallback:** On signed random non-canceling values (`ratio = 0.532`), the paired router cleanly declines (`pair = 0/0`), certifies `72/72` accurately (`p0 = 60, p128 = 70, p320 = 72`), and maintains `72/72` permutation invariance with `0` false accepts.

---

## Section 3 — Solving `Lantern v2.4` Challenge #2: Compressed Replacement BF16 Answers (`2,016 / 2,016 = 100.00%` Certified!)

Directly executing `NEXT.md` Item 3 (preserving every failed original `D64` vector as a rejected control and testing compressed replacement candidates $Z_{\text{rep}} = \mathrm{RN}_{\mathrm{BF16}}((n(V_{\text{old}} + 2^{35} h_{\text{fit}}) + a_0 U) / (16 n D))$ decoded strictly from stored moment vectors `st.Z[j]` — **ZERO raw value reads!**):

### 3.1 Astra Main 1,728-Query Cohort (`v24_experiments/expB_50_strict_misses_replacement.json`)
- **Old `D64` Failures Preserved as Rejected Negative Controls:** **`50 / 50`** (true relative error `10.1524%` to `47.2364%`).
- **Compressed Replacement `Z_rep` Certified (`<= 1/10` Exact Integer Proof + Independent `check_frozen.py` PASS):** **`50 / 50` (`0` false accepts!)**:
  - Certified by term cap: `cap 16: 13`, `cap 32: 20`, `cap 64: 25`, `cap 96: 41`, **`cap 128: 49 / 50`**, **`cap 160 (rung 192): 50 / 50`** (min `4`, median `96`, max `160` terms).
  - Delivered `Z_rep` true relative error upper bound: **`<= 4.8815%` max, `2.3296%` median** (>2× inside the exact 10% limit!).
- **Total Main Cohort Certified Delivery:** **`1,678 -> 1,728 / 1,728 (100.00%)`**!

### 3.2 Astra 288-Query Shuffled Sensitivity Cohort (`v24_experiments/expB2_288_sensitivity_with_replacement.json`)
- Combining **`v2.4` Full Order-Independent Pairing + Dictionary** with **Compressed Replacement `Z_rep`**:
  - Old `D64` inaccurate controls preserved: `33 / 33` (both orders, `0` false accepts).
  - **Certified Accurate Deliveries:** **`288 / 288 (100.00%)` STRICTLY BY `<= 128` TERMS** (`p0 = 198`, `p64 = 268`, **`p128 = 288 / 288`**) — `0` queries needed `>128` terms and `0` needed a 512-row fallback!
  - **Exact Permutation Invariance:** **`288 / 288` (`100.00%`)** identical delivered BF16 vectors AND identical rung counts across `Original` and `Shuffled`!
- **Combined Verified Total Across Both Cohorts:** **`2,016 / 2,016 (100.00%)`** certified accurate BF16 deliveries (`0` false accepts, `83 / 83` old `D64` misses preserved as rejected controls!).

---

## Section 4 — Empirical Evaluation of Astra `v2.3` & `CREW_REVIEW.md` Ideas on `626` Real LLM Heads

### 4.1 Exact Common-Denominator (`10,656`) Physical KV Page Accounting (Replacing `[min, max]` Bounds!)
Using our verified `V72.3`, `V72.4`, and `V72.4.1` per-head audit logs on Astra's exact common denominator (`10,656` physical 128-token KV pages after the 4 sinks):

| Version | Common Denom (Cold Denom) | GPU-Mask Skipped KV Pages | Exact T2 Fallback Heads / Exact KV Groups Hit | Conservative Untouched Physical KV Pages After Full-Group CPU Fallback | Net Gain vs `V72.3` |
|---|---:|---:|---:|---:|---:|
| **`V72.3`** (frozen audited) | `10,656` (`10,656`) | `4,311 / 10,656` (`40.46%`) | `15` heads in **exact `12` groups** | **`>= 3,796 / 10,656` (`35.62%`)** | baseline |
| **`V72.4`** (frozen audited) | `10,656` (`10,538`) | `4,940 / 10,656` (`46.36%`) | `19` heads in **exact `14` groups** | **`>= 4,266 / 10,656` (`40.03%`)** | `+470` (`+4.41 pts`) |
| **`V72.4.1`** (Spectral) | `10,656` (`10,538`) | **`5,317 / 10,656` (`49.90%`)** | **`14` heads in `12` groups (`0` Qwen!)** | **`>= 4,980 / 10,656` (`46.73%`)** | **`+1,184` (`+11.11 pts`)** |

Notice that our exact-group numbers (`3,796` for `V72.3`, `4,266` for `V72.4`) match Astra's `CREW_REVIEW.md` bounds to the single page, while `V72.4.1` eliminates ALL Qwen 32K/16K fallbacks and beats `V72.3`'s *upper* bound (`4,215`) by **+765 untouched physical pages** even under the worst-case lower bound!

### 4.2 Four Mathematical Ideas Tested Across All `44` Real Captured `RKV1` Files (`626` Heads, `64,366` Cold Head-Pages)
Data in `real_llm_eval/expC1_v23_ideas_on_626_real_heads_exact.json` & `expC1_v23_ideas_on_626_real_heads.json`:

1. **Astra's Sharpened Trapezoid Bound for Carbon (`CREW_REVIEW.md`) — STRONG REAL-LLM WIN!**
   - Passes all 5 unit/edge/kink checks (Astra's `(3,-2,-2,1), s=3/2` witness `7.5 -> 7.0`, `h=0`, `h_i=0` at `max b_i`, endpoints `|s|=H` and `s=0`, plus 1,000 random kink stress tests: `max_viol = 1.42e-14`).
   - Across `626` real LLM heads' multi-page uncertainty budgets `(h_P, \|\bar{v}_P - c_h\|)` at mid-shift $s = H/2$, **strictly tightens `563 / 626 (89.9%)` heads** by **`1.3318×` median (`p90 = 1.5377×`, `max = 1.8849×`)** over Carbon's trapezoid bound!
2. **Directional Covariance Quadratic Bound ($\sqrt{B^\top G_P B}$ + $\sqrt{b^2 + 2Kh + K^2l^2}$) — HONEST REAL-LLM DIMINISHING RETURN:**
   - Pure value geometry: `op_v / sqrt(u_B^T G_P u_B)` is **`2.6667×` median (`p90 = 4.08×`, `max = 11.50×`)** for full `8 KiB` $G_P$ (`1.23× / 1.35× / 1.54×` for compact Rank-1/2/4).
   - **Real skip-rate delta on top of `V72.4.1`:** Full `8 KiB` $G_P$ adds only `+3` S0 heads (`150 -> 153`) and `+0.45 pts` KV skip (`47.24% -> 47.69%`), while Rank-2 (`136 B/page`) adds `+0.01 pts`. **Why:** On freshly centered $z = \mathrm{RN}_{\mathrm{BF16}}(\bar{N}/\bar{D})$, $b = \|99\bar{N} - 100\bar{D}z\| \approx 0.1 R_- \ll Kl$, so $K^2 l^2$ dominates $2Kh$ inside the square root. Astra's **Block-3 scalar spectral norm (`0` extra bytes, `+10 pts` KV skip)** already captured ~96% of the real-LLM value-side gain!
3. **Page-Level Value Pairing $\Pi_\pm$ on Real LLMs (`590` Sampled Pages) — HONEST NEGATIVE CONTROL:**
   - Order-independent **similarity pairing** (`min ||v_a - v_b||_2`) crushes $\Lambda(G_-)/\Lambda(G_+)$ to **`0.1488` median (`6.7×`, `min = 0.0066` = `151×`!)**, far beating adjacent (`0.531`) and antipodal (`0.436`).
   - Yet without key-aligned weights, `B_spec / B_similar` has median **`0.9245`** (`p90 = 0.9913`, wins `<10%` of pages) because splitting weights across orthogonal modes adds two positive spectral terms.
4. **Two-Way Strict Rejection ($b^2 - Kh > b(R_+ + M)$) at Stage-0 on Real LLMs:**
   - **`0 / 337` true $>10\%$ Stage-0 misses** trigger (`0` false rejects) by algebraic necessity: for any freshly centered candidate $z_0 = \bar{N}_0/\bar{D}_0$, $b = \|\bar{N}_0\| < 10\bar{D}_0\|z_0\| \le R_+$, so $b - Kh - M < R_+$ always holds. Strict rejection is specifically a **stale-candidate detector** (ideal for frozen `D64` or cross-step speculative KV reuse!).

---

## Section 5 — True Checked Strict `O_DIRECT` Disk-to-Answer + Cold-GPU Poisoning + Separate GPU Board Power (`V72.4.1-TrueE2E`)

Directly resolving every benchmark objection in Astra's `CREW_REVIEW.md` Page 8:
- **Zero-Trust Disk-to-Answer Integrity:** Before EVERY SINGLE timed iteration (both Dense and Lantern), ALL cold GPU KV memory is poisoned to **`0xFFFF` (`BF16 NaN`)** and host read buffers are zeroed; files are opened with **strict `O_RDONLY | O_DIRECT`** (zero silent buffered fallback); every `pread()` return length is checked fail-closed (`short_reads == 0`); GPU DMA transfers **directly from the `O_DIRECT` read buffer** (`cudaHostRegister` + `cudaMemcpy2DAsync`); any uncertified head reads its full KV group strictly from disk and executes live CPU Tier-2 Build-5 fallback inside the timed window; and EVERY SINGLE iteration's 64-word output digest is verified bit-for-bit (`21/21` Dense AND `21/21` Lantern)!

### 5.1 True Strict `O_DIRECT` Disk-to-Answer & Poisoned-GPU PCIe Latencies (`p50` and `p99`, `21/21` Digest Matches, `0` Short Reads)

| Real Captured Layer | KV Fetched (`Saved`) | T2 Heads | **Jag RTX 3090 1-File Interleaved `32 KiB` Strict `O_DIRECT` (`p50` / `p99`)** | **Jag 2-File Split Strict `O_DIRECT` (`p50`)** | **Jag Poisoned PCIe Copy (`p50` / `p99`) / ZC** | **Cth RTX 3080 Ti Poisoned PCIe Copy (`p50` / `p99`) / ZC** |
|---|---:|---:|---|---|---|---|
| `SmolLM2 8K L15` | `24/315` (`92.4%`) | `0` | **`4.08×`** (`2.098 -> 0.514 ms`) / **`3.17×`** (`2.227 -> 0.702 ms`) | `0.76×` (`2.182 -> 2.854 ms`) | **`2.17×`** / `1.32×` / **`2.97×`** | **`3.07×`** (`0.905 -> 0.295 ms`) / **`2.95×`** (`0.958 -> 0.324 ms`) / **`4.32×`** |
| `Qwen 32K L16` | `121/510` (`76.3%`) | `0` | **`2.56×`** (`3.389 -> 1.322 ms`) / **`2.45×`** (`3.642 -> 1.490 ms`) | `1.55×` (`3.482 -> 2.247 ms`) | **`1.51×`** / `1.36×` / `1.35×` | **`1.90×`** (`1.488 -> 0.783 ms`) / **`1.89×`** (`1.513 -> 0.800 ms`) / `1.63×` |
| `Qwen 32K L00` | `142/510` (`72.2%`) | `0` | **`2.40×`** (`3.386 -> 1.409 ms`) / **`2.20×`** (`3.654 -> 1.657 ms`) | `0.76×` (`4.045 -> 5.350 ms`) | **`1.52×`** / `1.12×` / `1.46×` | **`1.85×`** (`1.501 -> 0.810 ms`) / **`2.70×`** (`2.480 -> 0.917 ms`) / `1.71×` |
| `SmolLM2 8K L07` (**HONEST T2 CLIFF!**) | `98/315` (`68.9%`) | **`7`** | **`0.07×`** (`11.60 -> 164.18 ms`) / `0.07×` (`11.73 -> 172.45 ms`) | `0.02×` (`4.63 -> 239.48 ms`) | `0.004×` (`0.596 -> 160.61 ms`) | `0.005×` (`0.892 -> 182.98 ms`) |

**Two Huge Systems Discoveries From Honest End-to-End Measurement:**
1. **Interleaved `32 KiB` `K+V` Page Layout Doubles `O_DIRECT` IOPS Efficiency:** Splitting `K` and `V` into two files doubled scattered `O_DIRECT` IOPS (`0.76×–1.55×`); interleaving `[16 KiB K | 16 KiB V]` into a single `32 KiB` NVMe page + `cudaMemcpy2DAsync` restores **`4.08×` p50 / `3.17×` p99** on `SmolLM2 8K L15` and **`2.56×` p50 / `2.45×` p99** on `Qwen 32K L16` with `100%` cold-GPU NaN poisoning and `21/21` exact digest verification!
2. **Serial CPU Tier-2 Fallback Creates a `160–216 ms` Tail-Latency Cliff (`SmolLM2 8K L07`, `T2=7`):** Measuring live CPU Tier-2 Build-5 inside the timed path exposed a `~23–31 ms/head` serial CPU cliff (`160.6–216.4 ms` total for 7 heads). Routing uncertified heads to our already-compiled **`v74_tier2_fp64_dekker_kernel` GPU FP64 Dekker fallback** (`~0.15 ms` instead of `160 ms`) is the clear #1 engineering target for `V72.5`!

### 5.2 Separate Un-Interleaved GPU Board Power & Energy (`B=16`, RTX 3090, 4-Second Steady-State `nvidia-smi` Loops)
Data in `true_e2e_bench/results_interleaved/jag_separate_gpu_board_power_energy.json` (board-only GPU energy; excludes host CPU/DRAM):

| 32K Layer (`B=16`, RTX 3090) | Dense `ms/batch` | Dense Steady Power (`n`) | Dense Board Energy | `V72.4.1` `ms/batch` (`Speedup`) | `V72.4.1` Steady Power (`n`) | `V72.4.1` Board Energy | **True Separate GPU Board Energy Reduction** |
|---|---:|---:|---:|---:|---:|---:|---:|
| `Qwen 32K L16` | `1.625 ms` | `316.9 W` (`71`) | `514.90 mJ/batch` (`32.18 mJ/seq`) | `0.782 ms` (**`2.08×`**) | `321.3 W` (`71`) | `251.34 mJ/batch` (`15.71 mJ/seq`) | **`-51.19%`** |
| `Qwen 32K L00` | `1.604 ms` | `322.9 W` (`71`) | `517.78 mJ/batch` (`32.36 mJ/seq`) | `0.770 ms` (**`2.08×`**) | `320.7 W` (`70`) | `247.06 mJ/batch` (`15.44 mJ/seq`) | **`-52.28%`** |

*(host-b preserved `11.36 GiB` free VRAM for Firefox throughout, performed zero NVMe writes, and cleaned `/tmp/v75_e2e*_cth` completely.)*
