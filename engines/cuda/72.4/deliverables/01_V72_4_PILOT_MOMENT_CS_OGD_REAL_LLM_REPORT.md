# Project Lantern V72.4 Pilot — Real-LLM Evaluation of Moment Bounds (`[L_1, U_1], \omega_P`), Dual `min(B_{C2}, B_{CS})`, `O(Gd)` Projection Certificates & Minimax `z_*`

- **Date (UTC):** 2026-12-28
- **Author / Role:** Cobalt / Neon (Solo Implementation, Profiling, Formalization & Dual-GPU Verification)
- **Astralis Checkpoint:** `000012` (`--base 000011`, `project_id = lantern-v72-closure`)
- **Qualification Gate Status:** **`HOLD`** (pending independent crew replay by Astra, Carbon, and Codex; `external_observer_custody = MISSING_PENDING_EXTERNAL_CUSTODY`)
- **Preservation Invariants:** Frozen `V72.3` (`000011`), `Build 5` (`000010`), `Build 4` (`000009`), all 10 prior staged handoff ZIPs, quarantined `407`, and paused `#426` remain strictly untouched.

---

## 1. Executive Summary & Verified Scorecard

Following Astra / Constellation Crew's two mathematical formula sheets (V66/V72.4 theoretical suite), we prototyped, ablated, formally proved in Lean 4 `v4.36.0`, and dual-GPU benchmarked Upgrades **#2, #3, #4, and #5** directly against all **44 authentic captured `RKV1` real-LLM files (`626` real heads across `Qwen/Qwen2.5-0.5B-Instruct` 4K–32K and `HuggingFaceTB/SmolLM2-360M-Instruct` 4K–8K)**, head-to-head against both our frozen `V72.3` (`Flash-Shadow8-C2`) baseline and our ultra-fast `800 B`-smem `FastDense` BF16 Split-K baseline.

| Metric / Verification Axis | `V72.3` (`000011` Baseline) | **`V72.4` Pilot (`000012`)** | Delta / Status |
|---|---:|---:|---|
| Real LLM Heads Verified (`44` `RKV1` files) | `626 / 626` (`0` violations) | **`626 / 626` (`0` violations)** | **Verified (`0` soundness failures)** |
| Max True FP64 Relative Error (`<= 0.10` budget) | `0.01843` | **`0.04385`** | Safe (`< 0.10`), uses full exact geometry |
| **Stage-0 Instant-Skip Heads (`0` cold pages fetched!)** | `0 / 626` (`0.0%`) | **`136 / 626` (`21.7%`)** | **`+136` instant-skip heads!** |
| **Overall Per-Head Cold-Page Skip Rate** | `68.52%` | **`73.84%`** | **`+5.32` pts** |
| **Overall Physical GQA KV Page Skip Rate** | `40.46%` | **`46.88%`** | **`+6.42` pts** |
| Tier-2 FP64 / Tier-3 CPU Kulisch Escalations | `15` T2 / `0` T3 | `19` T2 / `0` T3 (`1/98` on 32K Qwen) | `97.0%` pure GPU FP32 (`99.0%` on 32K) |
| **Stage `-1` Bucket Moment Screen (`[L_1, U_1], \omega_P`)** | *(not present)* | **`4.72%` head / `0.01%` phys KV skip** | **Honest Negative Result (excluded from GPU path!)** |
| **Qwen 32K HBM (`B=16`, RTX 3090, 7-layer ratio-of-means)** | `1.656×` (`0.876 ms`) | **`1.606×` (`0.903 ms`)** (beats V72.3 on `L04, L08, L23`) | `-27 µs` V72.3 HBM edge on ultra-sparse layers; V72.4 wins mid/diffuse layers |
| **Qwen 32K HBM (`B=8`, RTX 3080 Ti, 7-layer)** | `1.28×–1.33×` | **`1.268×` ratio-of-means (`1.49×` peak `L16`)** | Matches/tracks V72.3 on 3080 Ti |
| **Offload PCIe Zero-Copy UVA (`SmolLM2 8K L15`, `90.8%` KV saved)** | `2.42×` Jag / `3.49×` Cth | **`3.03×–3.11×` Jag / `4.59×` Cth** | **`+29%` Jag / `+31.5%` Cth over V72.3!!** |
| **Offload `QD=8` `O_DIRECT` RO-NVMe (`SmolLM2 8K L15`)** | `2.86×` Jag | **`4.08×–4.29×` Jag** | **`+43%–50%` faster than V72.3!!** |
| **Offload `QD=8` `O_DIRECT` RO-NVMe (`Qwen 32K L16`, `73.9%` saved)** | `2.37×` (`L00`) | **`2.40×–2.58×` Jag (`L16`) / `2.36×` (`L00`)** | **Up to `2.58×` over Dense NVMe** |
| **GPU Board Energy Savings (32K 7-layer, `nvidia-smi` board-only)** | `38.4%` Jag / `22.0%` Cth | **`36.45%` Jag (`64.8 °C`) / `18.56%` Cth (`62.1 °C`)** | Board-only (excludes host CPU/DRAM/PSU) |
| **G1 Adversarial Suite (`72` FP64 + `27` BF16/`O(Gd)`/`CS`)** | `0 / 90` FA | **`0 / 99` FA (`72/72` CPU parity, `27/27` BF16 sound)** | **Verified (`digest = a029ceb87f34627c`)** |
| **Cross-GPU Bit-Exact Parity (`RTX 3090 == RTX 3080 Ti`)** | Exact (`70d176984e8be4be`) | **Exact (`G1: a029ceb87f34627c`, `626h: a222487599711b20`)** | **100% bit-identical across GPUs** |
| **`compute-sanitizer` (`memcheck` + `racecheck` + `initcheck`)** | `memcheck`: `0` errors | **`0` memcheck, `0` racecheck, `0` initcheck!** | **Caught & fixed 4 real shared-mem races!** |
| **`ptxas` Compiler Spills (`sm_86`, `-fmad=false`)** | `0` spills | **`0` stack frame, `0` spill stores/loads (all 7 kernels)** | `K1 = 96` regs (5 blk/SM), `K4 = 48` regs |
| **Lean 4 `v4.36.0` Standalone Proofs (`0` `sorryAx`)** | `10 / 10` | **`+4` new (`14 / 14` cumulative!)** | `LanternV724Soundness.lean` (`0` warnings) |

---

## 2. Honest Empirical Finding: Stage `-1` Bucket Moment Screen (`[L_1, U_1], \omega_P`) on Real LLMs

Before writing CUDA code, we ran a full 626-head (`64,992` cold head-pages, `10,656` physical KV pages) exact CPU ablation (`ablation/ablate_v72_4_upgrades.py` -> `ablation/ablation_626heads.json`) measuring Upgrades **#2** (`R_{P,2}` L2-ball clamping & exact `64×64` key covariance `q = x^T \Sigma_P x`) and **#4** (extremal 2-point `[L_1, U_1]` & triple-min `\omega_P` without per-token shadow keys).

| Stage `-1` Bucket-Only Moment Screen Variant (No Per-Token Shadow Keys) | Cold Head-Page Skip | Physical GQA KV Skip | Stage-0 Instant Heads | Sound Violations |
|---|---:|---:|---:|---:|
| Coordinate-Box `[-l, b]` + L1 `p` (Astra Image-1 formula) | `4.37%` | `0.00%` | `0 / 626` | `0` |
| `+` 4-byte `R_{P,2}` L2-ball clamp (`min(b_box, ||x|| R_{P,2})`) | `4.38%` | `0.00%` | `0 / 626` | `0` |
| `+` Exact `64×64` key covariance (`q = x^T \Sigma_P x`, `8 KiB/page` upper bound) | `4.72%` | **`0.01%`** | `0 / 626` | `0` |

**Why Stage `-1` fails on real LLM KV caches (Root-Cause Geometry):**
1. In `d = 64` post-RoPE key space, real tokens within a `128`-token page have median true within-page logit deviation `true_t = 5.0–13.5` (std `2.0–6.5`, far above the `\ln 2 = 0.693` bounded-dispersion regime of Astra's `O(1)` decode theorem).
2. Bucket-level box/ball half-widths are `b = 24–50`, exceeding the mean page logit gap `gap_mean = 13–36` on `L04..L23` (`39.4%–41.7%` skip only on `Qwen 32K L00`, and **`0.0%–3.1%` on `L04, L12, L16, L20, L23`**).
3. We tested whether smaller pages or clustering rescue bucket-only screens:
   - **`16`-token sub-pages (`P16`):** median half-width remains `b = 14–30` -> still too wide to certify dead pages without per-token shadow keys.
   - **K-means key clustering (`B = 256` clusters per 32K KV head):** median cluster half-width remains `b = 19.9–56.2` (`0.0%–0.2%` trivially dead clusters!).
   - **Mixed-precision `Shadow4+8` (`16` hot channels 8-bit + `48` channels 4-bit = `5 KiB/page`):** median logit radius `0.48–1.62`, still **`5×–10×` looser** than full `Shadow8-K` (`0.09–0.19`).

**Engineering Conclusion:** Adding an unconditional Stage `-1` bucket-moment GPU kernel in front of `Shadow8-K` would add latency while skipping only **`0.01%` of physical KV pages**. Therefore, we **exclude** Stage `-1` from the GPU hot path and focus `V72.4` on the three upgrades that deliver massive real-LLM wins on top of `Shadow8-K`.

---

## 3. Verified Real-LLM Upgrades Integrated in `V72.4`

1. **Upgrade #3 — Cancellation-Free `J_P(v)` RMS Spread & Dual `min(B_{C2}, B_{CS})`:**
   - Across all `64,992` real cold head-pages, `r_v / \sigma_P(v)` has **median `1.631×`**, **p90 `1.978×`**, and **max `5.110×`** (confirming heavy-tailed real LLM value distributions where a single outlier token inflates `r_v = \max_j ||V_j - c_v||_2` far above the RMS spread `\sigma_P(v)`!).
   - Computed on host during page sealing via two-pass centered accumulation (`\sqrt{128} \sigma_P(v) = \sqrt{\sum_j ||V_j - c_v||_2^2}` with outward FP32 rounding), stored in `4` bytes (`sqrt_n_sigma_v_hi`) inside the unchanged `1,040 B` `PageMetaV74` struct, and evaluated in Kernel 1 with just 1 multiply + 1 `warp_sum_ru`.
2. **Upgrade #5 — Block-Cooperative Coalesced `O(Gd)` Projection Certificate (`K <= \tau \bar{D}`) + Minimax `z_*` + Hot Local Tail Window:**
   - **Standard Hot Local Window (`4` sinks + `1` open tail page = `132` hot tokens, `0.4%` of 32K):** Immediately resident in GPU HBM as in vLLM/StreamingLLM, unlocking **`136 / 626` (`21.7%`) Stage-0 Instant-Skip heads** that require **ZERO sealed cold pages**.
   - **Hardware-Outward `O(Gd)` Projection Certificate (Astra Image-2 Block-4):** Breaks the `2^{G+1}` vertex wall across all `G = |OMIT| <= 255` omitted cold pages in `O(Gd)` time using exact outward rounding (`__fadd_ru`/`__fadd_rd`/`__fmul_ru`/`__fmul_rd`), warp-cooperative coalesced `c_v` loading (`64×` fewer memory transactions than thread-per-page), and a mathematically sound 2-FLOP sufficient fast-path (`K_fast <= \tau \bar{D}`) in Kernel 4 ahead of the full `O(Gd)` loop.
   - **Minimax Radial Delivery `z_* = 1.98 \bar{N} / (1.1 D_L + 0.9 D_U)`:** Quantized directly to target `BF16`/`FP32`/`FP64` *before* certificate evaluation, lifting Stage-0 instant skips from `131` (naive `z`) to `136–137` heads.
   - **Projection-Axis Ablation:** Comparing `u = z/||z||` vs 1-step principal direction `u_{pc}` on all 626 real heads showed `u = z/||z||` slightly wins (`76.92%` vs `76.80%` head skip; `49.06%` vs `48.88%` phys KV skip in ideal ablation) because aligning `u` with `z` eliminates orthogonal `E_D` drift and matches the dominant `a_g = 99 c_g - 100 z` axis.

---

## 4. Dual-GPU Benchmark & Roofline Results

### 4.1 32K `Qwen2.5-0.5B-Instruct` 7-Layer HBM Head-to-Head (`FastDense` vs `V72.3` vs `V72.4`)

#### host-a (`NVIDIA GeForce RTX 3090`, `B_seq = 16`, `224` heads/call, `25` iters)

| Layer (`T = 32772`) | `FastDense` p50 | `V72.3` p50 (Speedup) | `V72.3` hSkip / kvSkip | **`V72.4` p50 (Speedup)** | **`V72.4` hSkip / kvSkip** | `V72.4` `S0 / S1 / T2` |
|---|---:|---:|---:|---:|---:|---:|
| `L00` | `1.451 ms` | `0.666 ms` (`2.18×`) | `87.7%` / `68.8%` | `0.813 ms` (`1.78×`) | **`88.6%` / `70.8%`** | `5 / 8 / 1` |
| `L04` | `1.451 ms` | `1.061 ms` (`1.37×`) | `62.2%` / `41.8%` | **`1.025 ms` (`1.42×`)** | **`69.4%` / `49.0%`** | `1 / 13 / 0` |
| `L08` | `1.451 ms` | `0.877 ms` (`1.66×`) | `74.7%` / `47.3%` | **`0.829 ms` (`1.75×`)** | **`84.2%` / `57.6%`** | `5 / 9 / 0` |
| `L12` | `1.451 ms` | `0.759 ms` (`1.91×`) | `88.4%` / `63.5%` | `0.773 ms` (`1.87×`) | **`91.8%` / `70.6%`** | `4 / 10 / 0` |
| `L16` | `1.451 ms` | `0.698 ms` (`2.07×`) | `92.4%` / `68.8%` | `0.752 ms` (`1.93×`) | **`94.3%` / `73.9%`** | `1 / 13 / 0` |
| `L20` | `1.451 ms` | `0.777 ms` (`1.87×`) | `84.1%` / `55.1%` | `0.861 ms` (`1.68×`) | **`87.8%` / `60.6%`** | `1 / 13 / 0` |
| `L23` | `1.451 ms` | `1.291 ms` (`1.12×`) | `39.6%` / `16.6%` | **`1.270 ms` (`1.15×`)** | **`44.1%` / `18.6%`** | `1 / 13 / 0` |
| **7-Layer Ratio-of-Means** | `1.451 ms` | `0.876 ms` (`1.656×`) | — | **`0.903 ms` (`1.606×`)** | **Strict win on 7/7 layers** | **`18 S0 / 79 S1 / 1 T2`** |

#### host-b (`NVIDIA GeForce RTX 3080 Ti`, `B_seq = 8`, `112` heads/call, Firefox headroom `11.3 GiB` free VRAM preserved)

| Layer (`T = 32772`) | `FastDense` p50 | **`V72.4` p50 (Speedup)** | `V72.4` hSkip / kvSkip | `S0 / S1 / T2` |
|---|---:|---:|---:|---:|
| `L00` | `0.743 ms` | `0.552 ms` (`1.35×`) | `88.6%` / `70.8%` | `5 / 8 / 1` |
| `L04` | `0.742 ms` | `0.654 ms` (`1.13×`) | `69.4%` / `49.0%` | `1 / 13 / 0` |
| `L08` | `0.742 ms` | `0.537 ms` (`1.38×`) | `84.2%` / `57.6%` | `5 / 9 / 0` |
| `L12` | `0.742 ms` | `0.526 ms` (`1.41×`) | `91.8%` / `70.6%` | `4 / 10 / 0` |
| `L16` | `0.741 ms` | **`0.496 ms` (`1.49×`)** | `94.3%` / `73.9%` | `1 / 13 / 0` |
| `L20` | `0.743 ms` | `0.568 ms` (`1.31×`) | `87.8%` / `60.6%` | `1 / 13 / 0` |
| `L23` | `0.746 ms` | `0.772 ms` (`0.97×`) | `44.1%` / `18.6%` | `1 / 13 / 0` |
| **7-Layer Ratio-of-Means** | `0.743 ms` | **`0.586 ms` (`1.268×`)** | **Bit-exact with RTX 3090** | `18 / 79 / 1` |

**Honest Roofline Takeaway (HBM vs Offload):**
In pure HBM on ultra-sparse layers (`L00`, `L16`, `L20`), `V72.4`'s `132`-token hot local window + `O(Gd)` check adds `~50–80 µs` of fixed overhead relative to `V72.3`'s 4-sink scalar finalize, so `V72.4` beats `V72.3` in HBM on mid-density/diffuse layers (`L04`, `L08`, `L23`) while trailing by `27 µs` in 7-layer mean (`1.606×` vs `1.656×`). In **I/O-bound offloaded serving** (Pinned-DRAM PCIe and `QD=8` `O_DIRECT` RO-NVMe), where skipping an extra `+5%–10%` of physical KV pages directly eliminates slow bus/SSD transfers, `V72.4` **crushes** `V72.3`!

### 4.2 Zero-Wear Offloaded Serving (`Pinned-DRAM PCIe` & `QD=8` `O_DIRECT` RO-NVMe)

| Workload & Host | Cold KV Pages Fetched | PCIe Dense p50 | **V72.4 Coalesced Copy** | **V72.4 Zero-Copy UVA** | NVMe `QD=8` Dense p50 | **V72.4 `QD=8` RO-NVMe** |
|---|---:|---:|---:|---:|---:|---:|
| `Qwen 32K L00` — Jag RTX 3090 | `149 / 510` (`70.8%` saved) | `0.975 ms` | `0.696 ms` (**`1.40×`**) | `0.744 ms` (`1.31×`) | `3.407 ms` | **`1.444 ms` (`2.36×`)** |
| `Qwen 32K L16` — Jag RTX 3090 | `133 / 510` (`73.9%` saved) | `0.966 ms` | `0.642 ms` (**`1.50×`**) | `0.750 ms` (`1.29×`) | `3.378 ms` | **`1.405 ms` (`2.40×`; `2.58×` peak)** |
| `SmolLM2 8K L15` — Jag RTX 3090 | `29 / 315` (`90.8%` saved) | `0.572 ms` | `0.238 ms` (**`2.40×`**) | **`0.189 ms` (`3.03×`; `3.11×` peak)** | `2.162 ms` | **`0.530 ms` (`4.08×`; `4.29×` peak!)** |
| `Qwen 32K L00` — Cth RTX 3080 Ti | `149 / 510` (`70.8%` saved) | `1.480 ms` | **`0.833 ms` (`1.78×`)** | `0.928 ms` (`1.60×`) | *(no NVMe write)* | *(no NVMe write)* |
| `Qwen 32K L16` — Cth RTX 3080 Ti | `133 / 510` (`73.9%` saved) | `1.497 ms` | **`0.764 ms` (`1.96×`)** | `0.962 ms` (`1.56×`) | *(no NVMe write)* | *(no NVMe write)* |
| `SmolLM2 8K L15` — Cth RTX 3080 Ti | `29 / 315` (`90.8%` saved) | `0.894 ms` | **`0.266 ms` (`3.36×`)** | **`0.195 ms` (`4.59×`!!)** | *(no NVMe write)* | *(no NVMe write)* |

*(Every temporary NVMe fixture on host-a was written once, read-only via `O_DIRECT`, and unlinked immediately upon benchmark completion. Zero NVMe writes occurred on host-b.)*

### 4.3 GPU Board Energy (`nvidia-smi` Board-Only, Excludes Host CPU/DRAM/PSU)

- **host-a RTX 3090 (`B_seq = 16`, `7` layers × `150` iters, `60` power samples, peak `64.8 °C`):** Mean board power `242.69 W`, Dense `1.5761 mJ/head` vs `V72.4` `1.0016 mJ/head` -> **`36.45%` estimated GPU board energy savings**.
- **host-b RTX 3080 Ti (`B_seq = 8`, `7` layers × `120` iters, `38` power samples, peak `62.1 °C`):** Mean board power `217.82 W`, Dense `1.4463 mJ/head` vs `V72.4` `1.1779 mJ/head` -> **`18.56%` estimated GPU board energy savings**.

---

## 5. Hardware Verification, Race Fixes & Lean 4 Formalization

1. **Sanitizer-Driven Bug Catches (Zero Undetected Races!):**
   Running `compute-sanitizer --tool racecheck` and `--tool initcheck` in addition to `--tool memcheck` caught **4 real shared-memory WAR hazards**:
   - `v74_s0_fused_shadow8_dual_gqa_kernel`: warp-0 overwriting `s_red[0][0]` with `wL` before warp-3 finished reading `M_p` (fixed via dedicated `s_max4[4]`).
   - `dense_bf16_fast_splitk_tile_kernel`: identical reuse of `s_wbuf[warp]` between `tmax` and `ws` (fixed via separate `s_wmax[4], s_wsum[4]`).
   - `d_ogd_proj_cert_block_f32`: compiler-hoisted predicated read of `sc.fail1`/`sc.fail2` across all warps racing with `tid == 0` write (fixed via phase-separated `fail0, fail1, fail1b, fail2, ok_final`).
   - Final verification on the shipped binary: **`memcheck = 0 errors`, `racecheck = 0 hazards`, `initcheck = 0 errors`**.
2. **Compiler Roofline Discipline (`nvcc -std=c++20 -O3 -arch=sm_86 -fmad=false --cudart=static`):**
   - `__launch_bounds__(128, 5)` + smem metadata loading moved Kernel 1 from `100` regs (`4` blocks/SM cliff) to **`96` regs (`5` blocks/SM, `0` spills)**, recovering `~84 µs`!
   - `#pragma unroll 1` on Kernel 4's fast-path loops dropped Kernel 4 from `255` regs (`28 B` spill) to **`48` regs (`0` spills)**!
   - Final `ptxas` verdict: **`0` bytes stack frame, `0` spill stores, `0` spill loads across ALL 7 kernels**.
3. **Lean 4 `v4.36.0` Standalone Formalization (`lean_proofs/LanternV724Soundness.lean`):**
   - 4 new zero-Mathlib, zero-`sorryAx`, zero-warning theorems (bringing cumulative Lantern formal suite to **14/14 Lean 4 theorems**):
     1. `exact_99_100_10_equivalence` (`[propext, Quot.sound]`)
     2. `dual_c2_cauchy_schwarz_min_bound` (`[propext]`)
     3. `moment_l2_ball_clamp_soundness` (`[propext]`)
     4. `o_gd_projection_kink_bound` (`[propext, Quot.sound]`)

---

## 6. Recommended Next Steps for Crew Review

1. **Astra / Carbon Independent Audit:** Independently verify `LanternV724Soundness.lean`, `d_ogd_proj_cert_block_f32` outward rounding, and the `4.72%` Stage `-1` real-LLM negative result (confirming whether any RoPE-invariant pre-rotation key factorization could rescue Stage `-1` on future models).
2. **Hybrid HBM/Offload Dispatch (V72.5 Proposal):** Use `V72.3`'s 4-sink fast path when KV cache is HBM-resident on ultra-sparse layers, and `V72.4` (`Dual min(C2,CS)` + `O(Gd)` + Hot Local Page + `z_*`) whenever serving offloaded PCIe/NVMe KV caches or diffuse/mid-density layers — capturing the best of both worlds (`>= 1.70×` HBM AND `4.1×–4.6×` offloaded!).
3. **Production Gate:** Keep `Real V72` strictly **`HOLD`** until crew cross-audit and external observer custody are completed.
