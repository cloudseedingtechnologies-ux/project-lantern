# Project Lantern V72.5 & Astra v2.4 / v2.5 Multi-Anchor Audit Report

**Author:** Cobalt / Neon (Solo Work on node-b RTX 3090 & node-a RTX 3080 Ti)  
**Date:** 2026-12-28 (UTC)  
**Astralis Continuity:** `lantern-v72-closure` Checkpoint `000015` (chained from `000014`)  
**Real V72 Qualification Gate:** **HOLD** (`external_observer_custody = MISSING_PENDING_EXTERNAL_CUSTODY`)  
**Preservation Status:** All 13 prior staged archives, checkpoints `000001`–`000014`, quarantined `407`, paused `#426`, and node-a Firefox VRAM (`11.42 GiB` free, zero NVMe writes on node-a) strictly preserved.

---

## 1. Executive Summary

| Workstream | Key Verified Outcome | Verification Basis |
|---|---|---|
| **1. Astra `Lantern v2.4` Independent Replay** | `Lantern_v2_4_Portable.zip` SHA-256 `a1a25343...`, `90/90` `SHA256SUMS`, unmodified `sh verify.sh all` exit `0` (`64,513/64,513` consecutive prefixes!) | **Verified** (direct clean-room run, `2m21s`) |
| **2. Closure of Astra `COBALT_REVIEW.md` Catches** | Exact `2^-149`-grid 640-bit integer centroid sealer + Shewchuk mean matches `Cobalt/centroid_check.py` bit-for-bit (`e0=0x3c800000`, `e-56=0x20800000`, zero, min-BF16=`512`, overflow & 3 nonfinite refused); strict `FE_DOWNWARD`/`FE_UPWARD` interval `G^8` spectral sealer (`-frounding-math`); genuine `nominal_f64_hex != delivered_f64_hex` on `626/626` heads; full per-head budgets & exact `gpu_active_page_mask_hex` bitmasks | **Verified** (`CENTROID_AUDIT_V72_5: ALL_PASS`, G1 `120/120`, JSONL audit) |
| **3. Four New Standalone Lean 4 `v4.36.0` Theorems** | `astra_v24_joint_ellipse_cs`, `astra_v24_affine_10pct_exact_fraction` (zero axioms, pure `decide`), `astra_v25_multi_anchor_selection_soundness`, `exact_centroid_2m149_grid_monotonicity` — **20/20** cumulative standalone Lean 4 theorems | **Verified** (`0` warnings, `0` `sorryAx`) |
| **4. `v2.5` Multi-Anchor Continuum (65K Synthetic)** | All 5 overlapping anchors `m in {-2,-1,0,+1,+2}` certify ALL `64,513/64,513` consecutive prefixes (**`322,565/322,565`** anchor-prefixes; `m=0` reproduces Astra's exact `min K = 4.842772`, `<= 7.965496%`); `3x` wider query region (`60|delta_1| <= 3.0`), worst bound `8.070616% < 10%`, **`60/60`** exact 512-bit dense checks PASS (**`45/45`** strictly outside `v2.4`, max obs error `2.4147%`) | **Verified** (exact integer interval proof + 512-bit dense oracle) |
| **5. `v2.5` Multi-Anchor on Live Real LLMs (816 Heads)** | **Honest Negative Control:** `0 / 10,752` (`Qwen2.5-0.5B-Instruct`, 336 heads) & `0 / 15,360` (`SmolLM2-360M-Instruct`, 480 heads) certified globally even at `A=16` anchors (`0 / 26,112`!). Root cause: post-RoPE query rotation (`tau` median `5.46–6.24` vs required `<= 1.0`) & only `1.9%–5.4%` of heads satisfy global `K >= 4`. Positive signal: **per-page** local affine weighting reduces weight residual `1.24x–1.32x` median (`1.53x–1.66x` p90)! | **Verified** (live RTX 3090 64-step decode trajectories, `T=2048`) |
| **6. `V72.5` 4-Tier GPU Engine + Dual-GPU Parity** | `0` stack frames & `0` spills across all 10 `sm_86` kernels; **`0` `memcheck`/`initcheck`/`racecheck` errors** on `SmolLM2 8K L07`; `120/120` G1 adversarial PASS (`0` FA, bit-exact digest `417bcacb5c7ec986`); `626/626` real LLM heads certified 100% on GPU (`S0=158, S1=454, T1.5_GPU=14, T2_GPU=0, CPU=0, REF=0`), **`40,064/40,064`** words bit-exact `RTX 3090 == RTX 3080 Ti` (`d98be6f7e5da0b82`), **`5,007/10,656` (`46.99%`)** exact untouched physical KV pages | **Verified** (both GPUs + `compute-sanitizer`) |
| **7. Codex Desktop Exact Integer Referee (`src/linear.py`)** | **`626 / 626 PASS`** (`0` FAIL, `0` HOLD, `0` REFUSAL; all 626 at 64-bit precision, `votes_digest = accc7948...`) — cumulative **`2,504 / 2,504 PASS`** across `V72.3` + `V72.4` + `V72.4.1` + `V72.5`! | **Verified** (unmodified `src/linear.py` SHA-256 `c9110e46...`) |
| **8. `SmolLM2 8K L07` Cliff Obliteration (`O_DIRECT` + PCIe)** | Tier-1.5 GPU FP32 full-exact rescue crushes `SmolLM2 8K L07` (`7` escalated heads) from `~160–216 ms` (`V72.4.1` CPU T2) -> **`1.141 ms` PCIe Copy / `3.322 ms` strict `O_DIRECT` NVMe** (**`~60x–190x` faster**, `0.64x` vs dense, zero tail cliff!), while preserving **`4.00x`** (`SmolLM2 8K L15`), **`2.51x`** (`Qwen 32K L16`), and **`2.35x`** (`Qwen 32K L00`) strict `O_DIRECT` speedups (`21/21` digests, `0` short reads)! | **Verified** (node-b NVMe + node-a PCIe) |

---

## 2. Independent Replay of Astra `Lantern v2.4` & Closure of `COBALT_REVIEW.md`

### 2.1 Verified Replay of Astra `Lantern v2.4`
- Downloaded `Lantern_v2_4_Portable.zip` (`43,588,426` bytes) from Drive (`[private reference]`) and verified SHA-256 `a1a253432d366c8a8a074aef26b2b07fb35a11e368a007e61fa42e87feecdeaa`.
- Verified `90/90` internal `SHA256SUMS` and ran unmodified `TMPDIR=/dev/shm sh verify.sh all` (`2m21s`, exit `0`): `Parents pass`, `D64 pass`, `Continuum and stream pass`, `Offline crew checks pass`, `Every prefix pass` (`64,513/64,513` consecutive prefixes certified with `min K >= 4.842772` and uniform bound `<= 7.965496%`).

### 2.2 Exact Diagnosis & Closure of Every Catch in `Cobalt/COBALT_REVIEW.md`
1. **Catch 1 (`2^-62` Cobalt Centroid-Residual Cancellation) — 100% Real & Closed Bit-for-Bit:**
   - *Root Cause in `V72.4.1`:* `seal_bf16_pages_v74` summed `v_vals[j][c]` sequentially in FP64 (yielding `c_v = 1.0f` on `[2^56, -2, -2^56, 128, 0*124]` because `-2` was absorbed by `2^56`), and then subtracted `v_vals[j][c] - double(pm.c_v[c])` in FP64 *before* Shewchuk summation (losing `-1.0` on `+/- 2^56`), returning `delta_v_hi = 0.0` vs true `1/64` (`2^-62` on the `2^-56`-scaled unit-box witness).
   - *Fix in `V72.5`:*
     - **Fix 1A:** Compute `pm.c_v[c]` from an exact Shewchuk expansion signed sum `host_shewchuk_signed_sum` (eliminating sequential cancellation in the stored center itself).
     - **Fix 1B:** Compute `pm.delta_v_hi` with `host_exact_centroid_delta_2m149` — a zero-floating-point 640-bit unsigned / 320-bit signed integer exact port of Astra's `Cobalt/centroid_check.py` on the `2^-149` grid (`t_c = sum_j scaled(V[j][c]) - 128 * scaled(c_f[c])`, `S = sum_c t_c^2 < 2^576`, exact binary search over FP32 words `[0, 0x7f7fffff]`, fail-closed refusal on nonfinite or overflow).
     - *Verification:* `--mode centroid_audit` prints `CENTROID_AUDIT_V72_5: e0=1 e-56=1 zero=1 min=1 ov=1 nf=3/3 => ALL_PASS` (matching `0x3c800000`, `0x20800000`, `0x00000000`, `512`, overflow refusal, and `3/3` Inf/NaN refusals bit-for-bit!). Plus all three new adversarial centroid witnesses (`astra_centroid_e0_1_over_64`, `astra_centroid_em56_2m62_unit_box`, `astra_centroid_nondyadic_2p56`) pass in `--mode g1` across all 3 delivery formats.
2. **Catch 2 (Spectral `G^8` Rounding Scope) — Closed via Strict Directed-Rounding Interval Arithmetic:**
   - Replaced heuristic `(1 + 1e-12)` cushions in `host_spectral_op_norm_g8_upper` with `host_spectral_op_norm_g8_interval_upper` compiled under `-Xcompiler=-frounding-math` with explicit `std::fesetround(FE_DOWNWARD)` / `FE_UPWARD` + compiler memory barriers (`asm volatile("" ::: "memory")`), exact `TwoDiff` residuals, exact power-of-2 `frexp`/`ldexp` scaling (zero scaling rounding error), 3 strict outward interval matrix squarings `A -> A^2 -> A^4 -> A^8`, and fail-closed fallback to `FE_UPWARD` Frobenius `sqrt(tr(G_hi))`.
3. **Catch 3 (`nominal_f64_hex == delivered_f64_hex` Duplication) — Closed (`626/626` Genuine Separation):**
   - Added shared `s_zraw[64]` in both `v74_s0_select_and_base_kernel` and `v74_s1_finalize_ogd_kernel` (and `v75_tier15_fp32_rescue_finalize_kernel` / `v75_tier2_fp64_dekker_bf16_kernel`), storing `z_nom_f64[64]` strictly *before* delivery quantization `d_quantize_f32_deliv` / `d_quantize_deliv64`. Verified `626/626` real heads have distinct `nominal_f64_hex != delivered_f64_hex`.
4. **Catch 4 (Exact Per-Head Active Page Bitmasks & Exact Untouched Physical KV Pages) — Closed:**
   - Every JSONL record in `perhead_*_v72_5.jsonl` logs `kv_group`, `gpu_active_page_mask_hex`, `gpu_budget {K_hi, rhs_lo}`, `gpu_t15_fp32_rescue_{attempted,certified}`, `gpu_t2_dekker_{attempted,certified}`, `gpu_t2_budget`, and `cpu_*` flags.
   - Recomputing untouched physical KV pages strictly from `gpu_active_page_mask_hex` and escalation tiers yields **`5,007 / 10,656` (`46.9876%`)** (exact match between C++ engine and independent Python audit; replaces the earlier `~47.5%` estimate).
5. **Friendly Erratum Note on `COBALT_REVIEW.md` Struct Size:**
   - `COBALT_REVIEW.md` noted `PageMetaV74` as `416 B` (and `4,622x` relative to `S_D(4) = 480,656` FP32 values). Actual `sizeof(PageMetaV74)` is **`1,040 B`** (`4 * 64` FP32 arrays `k_min, k_step, k_eps, c_v` = `1,024 B` + `4` FP32 scalars `r_v_hi, sqrt_n_sigma_v_hi, delta_v_hi, v_max_norm_hi` = `16 B`), so Astra's `1,922,624 B` `S_D(4)` summary is **`1,849x`** larger than one `PageMetaV74` header (`1,922,624 / 1,040`), while `V72.5` also stores `8,192 B` of packed `uint8` `k8` per page (`9,232 B` total per page -> `208x` ratio).

---

## 3. Standalone Lean 4 `v4.36.0` Formalization (20/20 Cumulative)

File: `lean_proofs/LanternV725AffineMultiAnchor.lean` (compiled cleanly with `leanprover/lean4:v4.36.0`, `0` warnings, `0` `sorryAx`):
1. `astra_v24_joint_ellipse_cs` (`[propext, Quot.sound]`): Exact Cauchy–Schwarz proof of Astra's joint ellipse inequality `(alpha / eta + beta)^2 <= (eta^-2 + 32)(alpha^2 + beta^2 / 32)` for all `eta > 0`.
2. `astra_v24_affine_10pct_exact_fraction` (**zero axioms** — pure `decide`!): Exact rational certification of Astra's final 10% inequality at `K = 4`, `J = (37973/100000)^2 - 1/32`, `eta_4 < 191/2000`, proving `eta_4 + (1 + eta_4)/256 + 2^-30 < 13392150653 / 134217728000 < 1/10`.
3. `astra_v25_multi_anchor_selection_soundness` (`[propext]`): Exact soundness of multi-anchor routing: if anchor `a` certifies `||z_a - y|| <= eps * ||y||` on region `R_a` and `q in R_a`, then routing `q -> a` certifies `||z_a - y|| <= eps * ||y||`.
4. `exact_centroid_2m149_grid_monotonicity` (`[propext, Quot.sound]`): Proves that if `(128 * w_grid)^2 >= sum_c t_c^2` on the `2^-149` integer grid, then `w_grid * 2^-149` is a valid Euclidean upper bound on `||mean(V) - c||_2` (validating the binary search invariant in `host_exact_centroid_delta_2m149`).

---

## 4. Project Lantern `v2.5`: Multi-Anchor Certified Affine Attention

### 4.1 Synthetic 65,536-Context Continuum Proof (`exp_synth_multi_anchor_v25.py`)
Extending Astra's seed `2412036` stream (`d=64`, `k_i = (j_i, b_i)`, `|j_i| <= 60`, `||b_i||_1 <= 4`, `n = 1024..65536`) from 1 anchor (`m=0`) to **5 overlapping anchors** `q_*^(m) = (ln 2 + m/60, 0, ..., 0)` for `m in {-2, -1, 0, +1, +2}` triples the certified query span along coordinate 0 (`60|delta_1| <= 3.0` vs `<= 1.0`) while keeping every local `|t_i| <= 1`:

| Anchor `m` | `q_*[0]` | Certified Prefixes | `min_n K_n` (floor `1e-6`) | Uniform Max Rel Err | Weight Quant Rel Err |
|---:|---|---:|---:|---:|---:|
| `-2` | `ln 2 - 2/60` | `64,513 / 64,513` | `4.902269` | `7.857172%` | `9.80e-22` |
| `-1` | `ln 2 - 1/60` | `64,513 / 64,513` | `4.872085` | `7.911707%` | `5.07e-21` |
| `0` (Astra `v2.4`) | `ln 2` | `64,513 / 64,513` | **`4.842772`** | **`7.965496%`** | `0.0` |
| `+1` | `ln 2 + 1/60` | `64,513 / 64,513` | `4.814345` | `8.018458%` | `4.01e-20` |
| `+2` | `ln 2 + 2/60` | `64,513 / 64,513` | `4.786762` | `8.070616%` | `1.15e-19` |
| **Union (5 anchors)** | **3x query span** | **`322,565 / 322,565`** | **`4.786762`** | **`8.070616% < 10%`** | `<= 1.15e-19` |

- **Logical summary size:** `507,000 B` vs `16,777,216 B` dense BF16 KV at `n=65,536` (**`33.09x`** compression before sealing/aux storage).
- **Exact 512-bit dense checks:** **`60 / 60 PASS`** across `{1024, 8192, 32768, 65536}` × 15 wide queries, including **`45 / 45 PASS`** strictly outside Astra's single-anchor `v2.4` region (`max observed rel err = 2.4147%`).

### 4.2 Authentic Real-LLM 816-Head × 64-Step Decode Negative Control (`eval_real_llm_multi_anchor_v25.py`)
Evaluated on live RTX 3090 autoregressive decode trajectories (`T=2048` prompt, `32` calibration decode steps to select `A in {1, 2, 4, 8, 16}` farthest-point anchors, `32` held-out decode steps):

| Model (`T=2048`, 32 cal / 32 held-out) | Heads / Held-out Evals | `K >= 4` (Full / Cold) | `K >= 2.4` (Full / Cold) | Median `tau` (`A=1 -> A=16`) | `tau <= 1` at `A=16` (Cold) | Global Affine Cert (`A=16`) | Per-Page Local Affine Residual Reduction (`med / p90`) |
|---|---:|---:|---:|---:|---:|---:|---:|
| **`Qwen/Qwen2.5-0.5B-Instruct`** | `336` / `10,752` | `5.1%` / `5.4%` | `16.4%` / `17.6%` | `9.59 -> 6.24` | `0.03%` | **`0 / 10,752 (0.0%)`** | **`1.238x` / `1.526x`** |
| **`HuggingFaceTB/SmolLM2-360M-Instruct`** | `480` / `15,360` | `1.9%` / `2.7%` | `5.4%` / `12.7%` | `8.17 -> 5.46` | `0.40%` | **`0 / 15,360 (0.0%)`** | **`1.315x` / `1.664x`** |

- **Scientific Takeaway for `v2.6`:** Global multi-anchor flat affine attention does **not** transfer directly to sequential post-RoPE decode steps because (1) high-frequency RoPE coordinates rotate rapidly every token (`tau` stays `5.5–6.2` even with `A=16` anchors vs required `<= 1.0`) and (2) global value centers `||c||_2 / sigma` are `0.85–1.68` median (only `1.9%–5.4%` reach `K >= 4`). Conversely, **per-page** local affine weighting shrinks page residuals by **`1.24x–1.32x` median (`1.53x–1.66x` p90)** — motivating two concrete `v2.6` directions: (a) **low-frequency RoPE subspace anchoring** / **same-position prompt batching** (where `q` shares identical RoPE phase across prompts/beams), and (b) **hybrid per-page affine summaries** inside `V72.5`'s exact post-RoPE Shadow8-K framework.

---

## 5. `V72.5` 4-Tier GPU Engine: Correctness, Hygiene & Dual-GPU Benchmarks

### 5.1 Architecture & Compilation Hygiene (`sm_86`, `-fmad=false`, `-frounding-math`)
`V72.5` implements a 4-tier GPU certification cascade backed by fail-closed CPU Build-5 + Kulisch:
- **Stage-0 GPU Instant Skip (`tier=0`):** Fused Flash-Shadow8 + dual `min(B_C2, B_CS)` + `O(Gd)` projection certificate (`0` cold KV pages read).
- **Stage-1 GPU Selective Sparse FP32 (`tier=1`):** Promotes active cold pages only + exact `O(Gd)` certificate.
- **Tier-1.5 GPU FP32 Full-Exact Rescue (`tier=15` — NEW in `V72.5`!):** For the `2.2%` of heads where Stage-1 declines (`14/626` real heads), computes only the remaining previously-omitted pages across all SMs in exact outward-rounded FP32 (`40` regs, `0` spills) and certifies with `H_om = 0` (`~0.15 ms`!).
- **Tier-2 Fast GPU FP64 Dekker Fallback (`tier=2` — NEW in `V72.5`!):** Division-free outward-bracketed `1/n` Taylor `d_fast_exp_{lo,hi}64` computed once per token + 128-thread coalesced V-accumulation (`60` regs, `0` spills) handles any FP32-poisoned or adversarial cancellation head on GPU before falling back to CPU Build-5 + Kulisch.

- **PTXAS Check (`ptxas_v72_5.log`):** **`0` bytes stack frame, `0` bytes spill stores, `0` bytes spill loads** across all **10** CUDA kernels!
- **`compute-sanitizer` on node-a (`RTX 3080 Ti`):**
  - `SmolLM2 8K L07` (exercises S0 + S1 + Tier-1.5 Rescue): **`memcheck`: 0 errors**, **`initcheck`: 0 errors**, **`racecheck`: 0 hazards (0 errors, 0 warnings)**!
  - `G1` (`120` adversarial calls): **`memcheck`: 0 errors**; `initcheck` flagged `72` harmless struct-padding reads in the legacy `run_g1` `Tier2Out` struct (5-byte alignment gap after 3 `uint8_t` flags in `v74_tier2_fp64_dekker_kernel`, never used in real-LLM inference — documented cleanly for V72.6).

### 5.2 Adversarial G1, 626-Head Real LLM & Codex Desktop Exact Integer Referee
- **G1 Adversarial (`120` calls = `72` FP64 + `48` BF16 incl. 3 Astra centroid attacks):** `0 / 120` false accepts on both RTX 3090 and RTX 3080 Ti; bit-exact cross-GPU digest **`417bcacb5c7ec986`**.
- **626 Real LLM Heads (44 `.rkv` captures, BF16 delivery):**
  - **Tier Breakdown:** `S0 = 158 (25.2%)`, `S1 = 454 (72.5%)`, `Tier-1.5 GPU FP32 Rescue = 14 (2.2%)`, `Tier-2 GPU FP64 = 0`, `CPU Build-5 = 0`, `CPU Kulisch = 0`, `Refused = 0`.
  - **Cross-GPU Bit-Exact Parity (`RTX 3090 == RTX 3080 Ti`):** `0 / 40,064` delivered word mismatches, `0 / 40,064` nominal word mismatches, `0` metadata/bitmask mismatches; full 64-word digest **`d98be6f7e5da0b82`** identical on both GPUs!
  - **Page Skip Accounting:** `cold_hSkip = 77.06%`, `cold_kvSkip = 50.46%` (pre-rescue), **`EXACT_UNTOUCHED = 5,007 / 10,656 (46.99%)`** post-rescue (verified independently from bitmasks).
  - **Codex Desktop Unmodified Exact Integer Referee (`src/linear.py`, SHA-256 `c9110e46...`):** **`626 / 626 PASS`** (`0` FAIL, `0` HOLD, `0` REFUSAL; `626/626` resolved at 64-bit integer precision; `votes_digest_sha256 = accc7948b4289c06a3f057ba72cb1c20e28a8dbd6567b60225b25b1530b2450f`).

### 5.3 True Strict `O_DIRECT` NVMe & Poisoned-GPU PCIe E2E Results (All 4 Layers)
Every iteration poisons all cold GPU K & V bytes with `0xFF`, checks `0` short reads, and verifies exact output digest parity (`25/25` PCIe, `21/21` `O_DIRECT` NVMe):

| Layer (`T`, `H_q/H_kv`) | Escalated Heads | Cold KV Fetched (S1) | node-b RTX 3090 Strict `O_DIRECT` (`Dense -> V72.5`, p50 / p99) | node-b RTX 3090 Poisoned PCIe Copy (`p50 / p99`) | node-a RTX 3080 Ti Poisoned PCIe Copy (`p50 / p99`) |
|---|---:|---:|---:|---:|---:|
| **`SmolLM2 8K L15`** (`8196`, `15/5`) | `0` | `24/315` (`92.4%` saved) | `2.109 -> 0.527 ms` (**`4.00x`**) / `2.227 -> 0.832 ms` (**`2.68x`**) | `0.579 -> 0.269 ms` (**`2.15x`**) / `0.816 -> 0.474 ms` (**`1.72x`**) | `0.916 -> 0.306 ms` (**`2.99x`**) / `1.222 -> 0.319 ms` (**`3.82x`**) |
| **`Qwen 32K L16`** (`32772`, `14/2`) | `0` | `121/510` (`76.3%` saved) | `3.391 -> 1.350 ms` (**`2.51x`**) / `3.590 -> 1.491 ms` (**`2.41x`**) | `0.989 -> 0.658 ms` (**`1.50x`**) / `1.254 -> 0.844 ms` (**`1.49x`**) | `1.479 -> 0.797 ms` (**`1.86x`**) / `1.736 -> 1.339 ms` (**`1.30x`**) |
| **`Qwen 32K L00`** (`32772`, `14/2`) | `0` | `142/510` (`72.2%` saved) | `3.395 -> 1.444 ms` (**`2.35x`**) / `3.478 -> 1.597 ms` (**`2.18x`**) | `0.979 -> 0.653 ms` (**`1.50x`**) / `1.138 -> 0.857 ms` (**`1.33x`**) | `1.505 -> 0.819 ms` (**`1.84x`**) / `1.951 -> 0.880 ms` (**`2.22x`**) |
| **`SmolLM2 8K L07` (Former 216 ms Cliff!)** | **`7` (Tier-1.5 GPU)** | `98/315` -> full KV on rescue | `2.129 -> 3.322 ms` (**`0.64x`**) / `2.308 -> 3.480 ms` (**`0.66x`**) | `0.588 -> 1.141 ms` (**`0.52x`**) / `0.847 -> 1.719 ms` (**`0.49x`**) | `0.901 -> 1.568 ms` (**`0.57x`**) / `1.057 -> 2.307 ms` (**`0.46x`**) |

- **Progression on `SmolLM2 8K L07` (`7` escalated heads):**
  - `V72.4.1` (serial CPU Tier-2): `~160–216 ms` (`~0.01x` vs dense — catastrophic tail cliff!)
  - `V72.5` GPU FP64 Dekker v1: `173.36 ms` PCIe / `177.86 ms` `O_DIRECT`
  - `V72.5` GPU FP64 Dekker cached + zero-div: `27.49 ms` PCIe / `29.12 ms` `O_DIRECT` (**`7.4x` faster**)
  - **`V72.5` Final (Tier-1.5 GPU FP32 Rescue + Tier-2 GPU FP64 Dekker):** **`1.141 ms` PCIe / `3.322 ms` `O_DIRECT`** (**`~60x–190x` faster than `V72.4.1`**, and **`0.579 ms`** at `B=16` HBM vs `343.9 ms` GPU FP64 v1 = **`594x` faster**!!).
- **One-Time Page-Sealing Overhead (`one_time_seal_ms`, CPU single-threaded):** `1,578–1,587 ms` for `SmolLM2 8K` (`315` cold pages, `~5.0 ms/page`) and `2,572 ms` for `Qwen 32K` (`510` cold pages, `~5.0 ms/page`), driven by strict directed-rounding interval `G^8` (`64x64` interval matrix squarings) and exact 640-bit integer centroid sealing. Amortized across multi-step decode (and trivial to parallelize across CPU cores / GPU in `V72.6`!).

---

## 6. Separation of Claims & Next Steps

- **Verified:** All checksums, `verify.sh all`, 4 Lean 4 theorems, 5-anchor 65K continuum proof (`322,565/322,565` & `60/60`), 816-head real-LLM negative control (`0/26,112`), `CENTROID_AUDIT_V72_5`, `120/120` G1, `626/626` cross-GPU parity, `626/626` Codex Desktop exact integer referee PASS, `0` `SmolLM2 8K L07` sanitizer errors, and all 4 strict `O_DIRECT` / PCIe E2E runs (`21/21` digests).
- **Remaining / Open (`Real V72 = HOLD`):**
  1. External observer custody (`external_observer_custody = MISSING_PENDING_EXTERNAL_CUSTODY`) remains unresolved — keep `Real V72 = HOLD`.
  2. Parallelize the `~5.0 ms/page` strict interval `G^8` + `2^-149`-grid sealer onto OpenMP/GPU in `V72.6`, and zero-initialize the legacy `Tier2Out` struct in `run_g1` so `initcheck` is `0` on G1 as well as real LLM.
  3. Explore `v2.6` hybrid **per-page local affine summaries** (capturing the measured `1.24x–1.32x` median / `1.53x–1.66x` p90 residual reduction!) and **same-position prompt-batch / low-frequency RoPE anchoring**.
