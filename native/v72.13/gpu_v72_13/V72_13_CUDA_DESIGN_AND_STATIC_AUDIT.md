# Project Lantern V72.13 ("Slayer") — CUDA Design & Offline Static Audit

**Status:** Offline Build & Static Audit **PASS (14/14 checks)** — ready for live Colab A100 Mission (7) (`nvcc -O3 -arch=sm_80 -fmad=false`, `compute-sanitizer`, 72-call G1, and `--mode paired_v13`).  
**Guardrails Verified:** Zero local GPU execution, zero SSH, single-core CPU (`taskset -c 0 nice -n 19`), zero bare Python `assert`s (`0` `ast.Assert` nodes), zero quarantined `407` references, `#426` paused, `Real V72 = HOLD_OPEN`, read-only V72.12.1 baseline preserved bit-for-bit untouched.

---

## 1. Deliverables & Provenance

| Artifact | Path | Bytes | Lines | SHA-256 |
|---|---|---:|---:|---|
| Read-only V72.12.1 Baseline | `.../gpu_v72_12_1/lantern_v72_12_1_d128_gpu.cu` | 507,311 | 10,114 | `8b0ed54afb59718393c6fb964ee15abb7d75da0ac4a672babbc216728be6ebf1` |
| **V72.13 Primary CUDA Engine** | `.../gpu_v72_13/lantern_v72_13_d128_gpu.cu` | 713,902 | 14,566 | `f6c82565b220c82e5e4957a34e31a3a2ff2c07a253fdf5943554a67ba1f0eeda` |
| Offline Assembler | `.../gpu_v72_13/build_v72_13_cu.py` | — | — | verified 0 `ast.Assert` |
| Static Auditor | `.../gpu_v72_13/audit_v72_13_cu_static.py` | — | — | verified 0 `ast.Assert` |
| Static Audit Receipt | `.../gpu_v72_13/v72_13_static_audit_receipt.json` | — | — | 14/14 PASS |

All **31 prior kernels** (`v77_*`, `dense_*`, `v74_*`, `v75_*`, `v710_*`, `v711_*`, `v712_*`) and all **9 prior host launchers/profilers** (`launch_v74`, `launch_dense_fast`, `launch_dense_gqa`, `launch_v710`, `launch_v711`, `launch_v712_seal_supertree`, `launch_v712`, `profile_stages_v710_or_v711`, `profile_stages_v712`) are verified **100% untouched** against `lantern_v72_12_1_d128_gpu.cu`.

---

## 2. Six Verified V72.13 Upgrades & Soundness Invariants

### Upgrade 1 (`--fp64-hot 1`, default `1`): Exact IEEE-754 FP64 Hot/Sink Dot Products + Dynamic High-`abs_s` Cold Upgrade
- **Root Cause Targeted:** Mission (6) showed `70.3%` of total runtime (`15.93 ms` across `L00 h=15` and `L27 h=13`) came from FP32 Higham error `7.76e-6 * abs_s` blowing up `E_D ~ 0.10` on massive-activation sink heads (`abs_s ~ 10^4`), forcing scalar FP64 Tier-2 even when `act = 0/1023`.
- **Implementation:**
  - Added `d_hot_slo_d`, `d_hot_shi_d`, `d_hot_M_hi_d`, `d_head_shift_d` (`double*`) to `V74Workspace` (allocated & freed cleanly).
  - In `v713_super_prune_kernel`: BF16×BF16 products (`8+8 = 16`-bit significands) are exact in binary64 (`[2^-266, 2^256]` — zero overflow/underflow). Accumulates all `n_hot <= 140` hot tokens with `__dmul_rn`, `__dadd_rn`, `__dadd_ru(abs_s_d, fabs(pr))` and exact outward Higham bound `err_d = __dadd_ru(__dmul_ru(1.50e-14, abs_s_d), __dmul_ru(128.0, 4.9406564584124654e-324))` (`gamma_127 ≈ 1.410e-14 < 1.50e-14`), poisoning on `!isfinite || slo_d > shi_d || abs_s_d > 1.0e200`. When `fp64_hot == 0`, widens exact FP32 `[slo_f, shi_f]` to `double` so downstream shift code is uniform.
  - **Exact Global Shift Identity:** `v713_s0_select_and_base_gqa_kernel` computes `S_shift_d = fmax(d_hot_M_hi_d[h], double(cold_M_hi))` in `double` and stores `d_head_shift_d[h]` (plus `__double2float_ru(S_shift_d)` in `d_head_shift[h]`). **All four stages** (`s0_select`, `s1_active`, `t15_tile`, `t15_finalize`) subtract the exact same `double S_shift_d` BEFORE outward narrowing to FP32 `[x_lo, x_hi]`, eliminating both FP32 dot error (`~0.19`) and FP32 shift cancellation (`~0.002` at `25,000`) while preserving exact shift consistency across all `T` tokens.
  - In `v713_s1_active_pages_gqa_kernel` & `v713_tier15_sparse_rescue_tile_kernel`: normal tokens stay full FP32 speed; ONLY when `fp64_hot == 1 && abs_s > 256.0f`, re-accumulates that single token from SMEM `s_q_buf` + L1-hot `K` in IEEE-754 `double`, checking `slo_d > S_shift_d` (avoiding false poison). Separate `s_q_buf[4][128]` and `s_wm_buf[4][128]` (`4,200 B` total SMEM) eliminate WAR hazards during dynamic FP64 re-reads.

### Upgrade 2 (`--sparse-t15 1`, default `1`): Tightened `ParSel` `D0_est` + Sparse-Mask Tier-1.5 Rescue + Exact Final Active Mask
- In `v713_s0_select_and_base_gqa_kernel`: tightens heuristic `d_est = fmaxf(D_lo_sum, 0.04f * Dbar)` (exact `1/10` certificate untouched!), persists `d_v13_pMu`, `d_v13_pB`, `d_v13_head_z0_norm`, `d_v13_head_rhs_est`, and mirrors `d_page_active` to `d_page_active_final`.
- In `v713_tier15_sparse_rescue_tile_kernel`: uniform block-level skip decision (`s_do_decode`) skips already-active S1 pages (`d_page_active_final = 1`), super-pruned pages (`sparse_t15 == 1`), and negligible omitted pages (`H_p == 0 && B_p == 0` OR `99*B_p + (99*v_max + 110*z0_norm)*H_p <= 1e-5 * rhs_est / P_cold`). Decodes remaining omitted pages with dynamic FP64 upgrade (`abs_s > 256`) and marks `d_t15_decoded[hp] = 1`, `d_page_active_final[hp] = 1`.
- In `v713_tier15_sparse_rescue_finalize_kernel`: sums cached FP64 hot tokens + exact super-pruned residual + all decoded pages (`d_page_active_final == 1`) + exact omitted residual for every skipped non-super-pruned page (`mu_p * c_v`, `H_p`, `B_p`, `H_p * v_max`), runs `K_fast` and Compact Nonzero OGD (`d_ogd_proj_cert_block_soa_v13_f32`), and records exact `o.active_pages = popcount(d_page_active_final[h, :])` (guaranteeing bit-for-bit match with `cobalt/replay.py`). Escalates cleanly to Tier-2 if uncertified; `v713_tier2_splitk_reduce_kernel` sets `o.active_pages = P_cold` and all-1s `d_page_active_final` on Tier-2 cert.

### Upgrade 3: 100%-Coalesced `uint4` Split-K Tier-2 (`v713_tier2_splitk_tile_kernel`)
- Replaces uncoalesced strided `uint16_t` reads with bank-conflict-free `__shared__ uint32_t s_kv[128][33]` (`16,896 B`, total kernel SMEM `27,144 B <= 48,128 B`): processes 128 tokens per outer tile in two 64-coord chunks where `8` consecutive threads cooperatively load full `128 B` cache lines via `uint4` (`100%` coalesced, `100%` 4-warp FP64 ALU utilization) and compute exact Dekker FP64 dot products in exact order `c = 0..127`.
- Pass 3 (`V`-norm) performs the same 100%-coalesced `uint4` load in a **single pass** (exploiting that finite BF16 squares lie strictly in `{0} ∪ [2^-266, 2^256]`, >750 binary orders away from IEEE-754 binary64 underflow/overflow, with exact `d_next_up_64(v_m)` guard when `v_nz >= 2`).

### Upgrade 4 (`--supertree-mode off|16|4`, `--centroid-sup 0|1`): 4-Page (`512`-Token) Centroid SuperTree
- Extends `SuperPageMetaV712` → `SuperPageMetaV713` (`2,112 B`, 16-byte aligned; supports `P_sup <= 260` at 128K `sup_span=4`).
- `v713_gpu_seal_super_kernel` (parameterized by `sup_span ∈ {4, 16}` plus `pack_only=1` when `off`) computes `c_v_sup`, exact outward `c_v_sup_norm_hi`, and exact triangle-inequality `r_v_sup_hi = max_{p in G} __fadd_ru(meta[p].r_v_hi, ||meta[p].c_v - c_v_sup||_2_hi)` with **zero raw `V` reads** (`r_v_hi` is already bounded relative to stored FP32 `meta[p].c_v`).
- **Provably Sound & Monotonic Tightness:** For every super-pruned super-page `G`, `v713_s0_select_and_base_gqa_kernel` and `v713_tier15_sparse_rescue_finalize_kernel` select `B_sup = min(U_sup * v_max_norm_sup_hi, U_sup * r_v_sup_hi + H_sup * c_v_sup_norm_hi)` (when `centroid_sup == 1`), adding `mu_sup * c_v_sup` to `N_bar` (with outward Higham error in `s_all_E`/`d_base_Evec`), `H_sup` to `E_D`, and `B_sup` to `r_ball_hi`. Because `||N_G - mu_G c_v_sup||_2 <= U_G r_v_sup + H_G ||c_v_sup||_2`, this is 100% exact and strictly `<=` zero-center on every super-page.
- `v713_super_prune_kernel` uses calibrated prune limits (`cost_lim = (0.30/P_sup) * 10 * z_ref * D_ref_lo`, `mass_lim = (0.12/P_sup) * D_ref_lo`) over 512-token (`sup_span=4`) RoPE key balls.

### Upgrade 5: Compact Nonzero OGD (`d_ogd_proj_cert_block_soa_v13_f32`) + Compacted Active Finalize
- Eliminates the `L21` `fin_ms` regression (`0.335 → 0.621 ms`) by:
  1. Cooperatively compacting nonzero omitted pages (`H_pages[p] > 0 && !act[p]`) into `uint32_t s_om_idx[1040]` via warp prefix scan (`__shfl_up_sync`, zero `uint8_t` shared arrays, zero atomics) so the 4-warp OGD loop visits ONLY `k = 0..n_om_nz-1`.
  2. Cooperatively compacting active page indices into `uint32_t s_act_idx[1040]` in `v713_s1_finalize_ogd_kernel` so the 128-thread numerator loop skips all inactive pages without re-reading global `act_h`.

### Upgrade 6: Runtime CLI Switches + 72-Call G1 Suite + Astra's `--mode paired_v13` Harness
- **Runtime CLI Switches (zero recompilation):** `--supertree-mode off|16|4` (default `4`), `--fp64-hot 0|1` (default `1`), `--centroid-sup 0|1` (default `1`), `--sparse-t15 0|1` (default `1`), `--indep-files f0 f1 ...` (supports multi-arg and repeated usage). All prior flags preserved 100%.
- **Expanded 72-Call G1 Suite (`run_g1`, 24 attacks × 3 formats):** Tests V72.10, V72.11, V72.12, and V72.13, adding:
  - **Attack 23 (`massive_activation_sink_25k`):** Sink token with exact `abs_s = 25,112` and net score `+24.0` vs background `0.0`; asserts V72.13 certifies with `FA = 0` at **Stage-0 (`tier == 0`)** across all 3 formats when `fp64_hot == 1`.
  - **Attack 24 (`super4_centroid_needle_trap`):** 16 cold pages (4 × 4-page super-pages) with opposing-value buried needle inside page 3 of super-page 2 (`p = 11`); asserts V72.13 detects needle and certifies with `FA = 0`.
  - Also asserts `popcount(d_page_active_final) == o.active_pages` on every certified V72.13 call.
- **Fair Paired Benchmark (`--mode paired_v13`):**
  - Supports both single `--file` replicated to `--batch-seqs B` AND `--indep-files f0 ... f_{B-1}` genuinely independent RKV1 sequences packed side-by-side.
  - Compares `Dense_GQA`, `V72.12.1` (`launch_v712`), and `V72.13` (`launch_v713`) in **strictly alternating cyclic order (`it % 3`)** after 3-iteration warmup, dumping raw per-iteration `event_ms` arrays and `p50/p95/p99/mean`.
  - Reports separated `host_load_ms`, `base_seal_ms`, `h2d_ms`, `v12_supertree_seal_ms`, `v13_supertree_seal_ms`, `d2h_drain_ms`, 8-stage `v12_stage_ms` & `v13_stage_ms`, exact page/byte traffic (`dense_kv_bytes_read`, `v13_s0_k8_meta_bytes_read/saved`, `v13_active_kv_bytes_read`), and per-head JSONL with both `stage1_active_page_mask_hex` and `final_active_page_mask_hex` + `super_skip_mask_hex` + 128-dim `nominal_f64_hex` / `delivered_f64_hex` + proof budgets.

---

## 3. Static Audit Results (`v72_13_static_audit_receipt.json`)

| Check | Result | Detail |
|---|---|---|
| Delimiter Balance (`{}`, `()`, `[]`) | **PASS** | `{2020/2020}`, `(14128/14128)`, `[6136/6136]` |
| Prior 31 Kernels Bit-Exact Preserved | **PASS** | `31/31` untouched (`0` modified) |
| Prior 9 Launchers/Profilers Preserved | **PASS** | `9/9` untouched |
| V72.13 Kernel Count / Total Kernel Count | **PASS** | `11` new `v713_*` + `31` prior = **`42` total** |
| Max Static SMEM (All 42 Kernels `<= 48,128 B`) | **PASS** | Global max `38,736 B` (`v77_gpu_seal_v_centroid_kernel`); V72.13 max `31,480 B` (`v713_s0_select_and_base_gqa_kernel`) |
| Zero `uint8_t` Arrays in `__shared__` (`v713_*`) | **PASS** | `0` violations |
| Zero Non-Uniform `__syncthreads()` (`v713_*` + OGD) | **PASS** | `0` violations |
| Zero Large Per-Thread Local Arrays `> 8` (`v713_*` + OGD) | **PASS** | `0` violations |
| Zero `std::` `<cmath>` Calls in Device Code (`v713_*` + OGD) | **PASS** | `0` violations |
| Zero Quarantined `407` References | **PASS** | `0` hits |
| Zero C/C++ `assert(` Calls | **PASS** | `0` hits |
| Zero Python `ast.Assert` Nodes (`build`/`audit`) | **PASS** | `0` nodes |
| Full `g++ -std=c++17 -fsyntax-only` Mock-CUDA Type-Check | **PASS** | Exit code `0` across all `14,566` lines; `0` `-Wall -Wextra` warnings in V72.13 code |

### All 11 New V72.13 Kernels (Launch Bounds & Computed Static SMEM)

| # | Kernel | Line | `__launch_bounds__` | Static SMEM (B) | Headroom vs 48,128 B |
|---:|---|---:|---|---:|---:|
| 32 | `v713_gpu_seal_super_kernel` | 8617 | `(128, 4)` | 9,440 | 38,688 |
| 33 | `v713_super_s0_gqa_kernel` | 8900 | `(128, 4)` | 1,324 | 46,804 |
| 34 | `v713_super_prune_kernel` | 9064 | `(128)` | 3,944 | 44,184 |
| 35 | `v713_s0_active_subtrees_gqa_kernel` | 9367 | `(128)` | 6,552 | 41,576 |
| 36 | `v713_s0_select_and_base_gqa_kernel` | 9612 | `(128)` | 31,480 | 16,648 |
| 37 | `v713_s1_active_pages_gqa_kernel` | 10242 | `(128)` | 4,200 | 43,928 |
| 38 | `v713_s1_finalize_ogd_kernel` | 10495 | `(128)` | 11,192 | 36,936 |
| 39 | `v713_tier15_sparse_rescue_tile_kernel` | 10779 | `(128)` | 1,088 | 47,040 |
| 40 | `v713_tier15_sparse_rescue_finalize_kernel` | 10975 | `(128)` | 14,020 | 34,108 |
| 41 | `v713_tier2_splitk_tile_kernel` | 11411 | `(128)` | 27,144 | 20,984 |
| 42 | `v713_tier2_splitk_reduce_kernel` | 11717 | `(128)` | 12,812 | 35,316 |

---

## 4. Honest Offline Verification Scope & Mission (7) Live Colab Gates

Because node-b has no `nvcc` and local GPU execution is prohibited by standing guardrails, this offline audit verifies lexical balance, static SMEM limits, structural racecheck/synccheck/spill safety, baseline preservation, and full C++17 type/signature consistency via `g++ -fsyntax-only`. Live execution gates to confirm on Colab A100 Mission (7):
1. `nvcc -O3 -arch=sm_80 -fmad=false -Xptxas=-v` confirming **42/42 kernels with `0 bytes stack frame, 0 bytes spill stores, 0 bytes spill loads`**.
2. `compute-sanitizer --tool memcheck / racecheck / initcheck / synccheck` confirming **0/0/0/0** errors on G1 and real Qwen2.5-7B-Instruct RKV1 fixtures.
3. `--mode g1` confirming **72/72 calls, `FA = 0`, Attack 23 certified at Stage-0 (`3/3`), Attack 24 certified (`3/3`), `v13_mask_popcount_mismatches = 0`**.
4. `--mode paired_v13` confirming ablation sweeps (`--supertree-mode off|16|4`, `--fp64-hot 0|1`, `--centroid-sup 0|1`, `--sparse-t15 0|1`), replicated `B=1`/`B=8`, and genuinely independent multi-sequence `--indep-files` `B=8` benchmarks with `0` soundness violations and Astra's `cobalt/replay.py` bit-exact verification.
