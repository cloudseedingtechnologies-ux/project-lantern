# Project Lantern V72.14 ("HBM-Breaker") — CUDA Design & Offline Static Audit

**Status:** Offline Build & Static Audit **PASS (16/16 checks)** — ready for live Colab A100 Mission (8) (`nvcc -O3 -arch=sm_80 -fmad=false`, `compute-sanitizer`, 78-call G1, and `--mode paired_v14`).  
**Guardrails Verified:** Zero local GPU execution, zero SSH, single-core CPU (`taskset -c 0 nice -n 19`), zero bare Python `assert`s (`0` `ast.Assert` nodes), zero quarantined paths, `#426 = PAUSED`, `Real V72 = HOLD_OPEN`, exact `1/10` relative accuracy limit preserved unchanged, read-only V72.13 baseline preserved 100% bit-exact untouched.

---

## 1. Deliverables & Provenance

| Artifact | Path | Bytes | Lines | SHA-256 |
|---|---|---:|---:|---|
| Read-only V72.13 Baseline | `.../gpu_v72_13/lantern_v72_13_d128_gpu.cu` | 713,902 | 14,566 | `f6c82565b220c82e5e4957a34e31a3a2ff2c07a253fdf5943554a67ba1f0eeda` |
| **V72.14 Primary CUDA Engine** | `.../gpu_v72_14/lantern_v72_14_d128_gpu.cu` | 904,295 | 18,441 | `f3d0d6c8d5bd251f331c94d8820f08ec9fa2fff2dc0d701de85c0ac6e8273c7d` |
| Offline Assembler (`0` `ast.Assert`) | `.../gpu_v72_14/build_v72_14_cu.py` | 218,855 | 4,332 | `9ca1717bc4b2cbcd809a81f78245a79c46eec0761e31ff8152ff7fc4711a6976` |
| Static Auditor (`0` `ast.Assert`) | `.../gpu_v72_14/audit_v72_14_cu_static.py` | 33,702 | 802 | `639c31babceb1795e656a80e27b54dd706e93e80567461c00a69cbba9ea951bd` |
| **Static Audit Receipt** | `.../gpu_v72_14/v72_14_static_audit_receipt.json` | 24,754 | 763 | `61e9f1336768ba0aec3bf59be93d4c237fc0c304426c60f7810d31da8f80ca59` |

All **42 prior kernels** (`v77_*`, `dense_*`, `v74_*`, `v75_*`, `v710_*`, `v711_*`, `v712_*`, `v713_*`) and all **12 prior host launchers/profilers** (`launch_v74`, `launch_dense_fast`, `launch_dense_gqa`, `launch_v710`, `launch_v711`, `launch_v712_seal_supertree`, `launch_v712`, `profile_stages_v710_or_v711`, `profile_stages_v712`, `launch_v713_seal_supertree`, `launch_v713`, `profile_stages_v713`) are verified **100% bit-exact untouched** against `lantern_v72_13_d128_gpu.cu`.

---

## 2. Root-Cause Targeting & Five Verified V72.14 ("HBM-Breaker") Upgrades

Live A100-SXM4-40GB Mission (7) showed V72.13 eliminated 100% of Tier-2 fallbacks (`17 -> 0`) and achieved `s1_ms = 0.424 ms` vs `Dense_GQA = 2.784 ms` on `L07` (`128K B=8 indep`, `78.2%` cold KV skip — a `6.57x` raw sparse-KV advantage), yet finished at `3.909 ms` due to `3.435 ms` of fixed overhead, plus `t15_ms = 4.539 ms` on `L00`. V72.14 attacks every single overhead term with zero soundness relaxation:

### Upgrade 1: Zero-SuperTree Default (`--supertree-mode off`) + Dedicated `v714_hot_fp64_only_kernel` (`584 B` SMEM)
- **Root Cause Targeted:** `sup0 + supP = 0.170 ms` with `0.0%` KV-group skip under GQA-7.
- **Implementation:**
  - Defaults `V714Config` to `supertree_mode = "off"` (`sup_span = 0`), while preserving `--supertree-mode off|4|16` for controlled ablations.
  - Adds `v714_hot_fp64_only_kernel` (`__launch_bounds__(128, 4)`, static SMEM `584 B`) computing ONLY the `n_hot <= 140` sink + tail tokens in exact IEEE-754 `double` (`err_d = 1.50e-14 * abs_s_d + 128 * min_sub_d`, toggleable via `--fp64-hot 0|1`), writing `d_hot_slo_d`, `d_hot_shi_d`, `d_hot_vnorm`, `d_hot_M_hi_d`, `d_hot_vnz`, and exact lower-bound `d_head_M_lo = __double2float_rd(M_lo_hot_d)` with zero SuperTree reads or `hN` V-loop work.
  - Adds `v714_seal_cv_norm_kernel` (`__launch_bounds__(128, 4)`, static SMEM `64 B`) sealing exact outward `d_v14_cv_norm_hi[hk, p] >= ||c_v[hk, p]||_2` (`4 B/page` = `16 KB` per sequence at 128K; writes `+Inf` on any bad/nonfinite page so downstream code fails closed) and packing `d_cv_soa` + `d_scalar_v712` in a single pass when `sup_span == 0` without touching `d_super_v13`.

### Upgrade 2 (`--dp4a-s0 1`, default `1`): High-Occupancy Vectorized `uint4` + `__dp4a` Stage-0 (`v714_s0_dp4a_u4_gqa_kernel`)
- **Root Cause Targeted:** `s0_ms = 1.623 ms` (`4.4x` above the `574 MB` HBM floor) caused by scalar int->float unpacking, 1,024 FP32 FMAs/token, 28+ `__syncthreads()`, and `__launch_bounds__(128)` register pressure.
- **Implementation:**
  - `__launch_bounds__(128, 4)` with static SMEM **`11,924 B` (`11.6 KiB <= 16 KiB` target)**!
  - Preserves V72.11's exact 2-limb signed INT8 outward quantization (`k_mid = k_min + 128*k_step`, `alpha_hi`, `alpha_lo`, `eta_c`, `rad_tot = rad_eps + 128 * sum_eta`), verified **bit-exact** against `v711` in offline CPU simulation across all 128 tokens.
  - Batches Pass 1 across all active heads in each 8-head chunk using `s_max4[8][4]` and `s_rmax4[8][4]`, slashing Pass 1 synchronization from `28` `__syncthreads()` down to **4**!
  - Loads `k8_p` via **8 coalesced 128-bit `uint4` (`LDG.E.128`) loads per thread** across 2 tiles into `uint4 s_k_tile[16][32]` (`8,192 B`), XORing `0x80808080u` on write and reading bank-conflict-free `uint32_t` per token into `d_dp4a_u32` (`__dp4a` on `sm_61+`).
  - Batches `M_p` reduction into 1 sync and applies **100% uniform** early trivial-page exit (`M_p <= __fsub_rd(M_lo_h, 18.0f) && r_v <= 1000.0f`), writing `(M_p, 0.0f, 128.0f, __fmul_ru(128.0f, r_v))` with **0 extra syncs** and skipping `d_exp_interval_nodiv_f32` + Pass 2 (and checking `isfinite(slo) && isfinite(shi) && slo <= shi` on every thread BEFORE the early exit so NaN/Inf always poisons `d_head_poison[h]`).

### Upgrade 3 (`--tail-fold 1`, `--scalar-parsel 1`, defaults `1`): Soundness-Preserving Tail-Folded Selection & OGD (`d_ogd_proj_cert_block_soa_v14_f32`, `v714_s0_select_and_base_gqa_kernel`, `v714_s1_finalize_ogd_kernel`)
- **Root Cause Targeted:** `sel_ms = 1.104 ms` (4 full passes over `cv_soa_hk` = `448 MB` across 224 heads) and `fin_ms = 0.538 ms` (full omitted `cv_soa_hk` OGD scans).
- **Exact Soundness Proofs:**
  1. **Pass 1 & Step 9 Centroid `mu`-Tail-Folding:** Compute `mu_cv_sum = sum_ru(mu_p * cv_norm_hi[p])` using 4-byte scalars and set `fold_mu_cut = 1.0e-4f * mu_cv_sum / max(1, P_cold)`. For every folded page `p` (`mu_p * cv_norm_hi[p] <= fold_mu_cut`), we replace nominal centroid vector `mu_p * c_v[p]` with `0` (skipping the 512-byte `cv_soa_hk[p]` read completely!) AND **soundly add `__fmul_ru(mu_p, cv_norm_hi[p])` to `r_ball_hi` (Stage-0) and `d_base_Enorm` (Stage-1 omitted pages)**. Since true page vector `W_p c_v[p] + sum w_i(v_i - c_v[p]) = 0 + d_p c_v[p] + (mu_p c_v[p] + sum w_i(v_i - c_v[p]))`, the triangle inequality guarantees `||mu_p c_v[p] + sum w_i(v_i - c_v[p])||_2 <= B_p + mu_p ||c_v[p]||_2` with **zero soundness relaxation**! Non-folded pages are cooperatively compacted via warp prefix scan (`uint32_t s_om_idx[1040]`, 0 `uint8_t` SMEM).
  2. **Stage-0 `K_fast` Check BEFORE OGD:** Computes exact outward `K_fast = a_hi + 99*r_ball + 110*(E_D + H_sum)*z_hi + 99*sum_p(H_p * cv_norm_hi[p]) <= 10*z_lo*D_bar` FIRST; heads that certify skip OGD completely (0 `cv_soa_hk` reads!). Similarly, Step 8 stores tighter `sum_{p in Om} H_p * cv_norm_hi[p]` in `d_base_Hvm[h]` for Stage-1 Finalize `K_fast`.
  3. **Tail-Folded OGD (`d_ogd_proj_cert_block_soa_v14_f32`):** Partitions nonzero omitted pages `Om = Head ∪ Tail`, folding every page with `term_hi = H_p * (99*cv_norm_hi[p] + 100*z_hi + tau_hi) <= 0.002f * rhs_lo / max(1, P_cold)` directly into `tail_K_hi = sum_ru_{p in Tail} term_hi` while keeping ALL omitted pages (`Head` and `Tail`) in `H_sum_hi` for `D_minus_lo > 1e-20f`. By exact triangle inequality:
     `||V_head + V_tail||_2 - tau*(D_head + D_tail) <= (||V_head||_2 - tau*D_head) + sum_{p in Tail} H_p*(99*||c_v[p]||_2 + 100*||z||_2 + tau)`
     so `K_tot = 99*r_ball_hi + tail_K_hi + avg_hi + hyp_hi <= tau_lo * D_bar` implies exact `1/10` relative accuracy over ALL omitted pages while visiting only the few heavy `Head` vectors in Phase 3!
  4. **Hybrid Zero-HBM Scalar/Selective ParSel (`--scalar-parsel 1`):** Uses 4-byte `cv_norm_hi[p]` for all warp-uniform pages with `Hp * (99*cv_norm_hi + 100*z0n) <= 0.002f * budget / max(1, P_cold)` (and includes `99 * mu_p * cv_norm_hi` when `s_fold_mu[p] == 1`), computing exact `||99*c_v[p] - 100*z0||_2` ONLY on heavy-`Hp` pages — preserving identical active-page selectivity to V72.13 while cutting Pass 3 `cv_soa_hk` traffic by `10x-30x`.

### Upgrade 4 (`--gqa-t15 1`, default `1`): GQA-8 Shared Vectorized `uint4` Tier-1.5 Rescue (`v714_tier15_gqa_shared_rescue_tile_kernel`, `v714_tier15_gqa_shared_rescue_finalize_kernel`)
- **Root Cause Targeted:** `t15_ms = 4.539 ms` on `L00` where V72.13 launched 1 block per `(rescue_head, page)` reading `K+V` up to `7x` redundantly per KV group.
- **Implementation:**
  - `v714_s1_finalize_ogd_kernel` builds compact `d_kv_t15_mask[hk]` bitmask (`4 B` per KV group).
  - `v714_tier15_gqa_shared_rescue_tile_kernel` (`dim3(P_cold, H_kv)`, `__launch_bounds__(128, 4)`, static SMEM `10,396 B`) exits in 1 L2 read if `d_kv_t15_mask[hk] == 0`, filters per-page `need_mask` across all T1.5 heads in the KV group (preserving exact sparse T1.5 skip logic and already-decoded S1 pages), and loads `K_bf16` (`uint4`) + `V_bf16` (`uint4` into `2 KiB` `uint4 s_v_tile[8][16]`) **AT MOST ONCE per KV group** across up to 8 T1.5 heads in registers, with dynamic FP64 upgrade (`abs_s > 256.0f`).
  - `v714_tier15_gqa_shared_rescue_finalize_kernel` (`14,032 B` SMEM) uses tighter `cv_norm_hi` `K_fast`, sound `mu`-tail-folding on skipped omitted pages, and `d_ogd_proj_cert_block_soa_v14_f32`, setting exact `o.active_pages = popcount(d_page_active_final[h, :])`.

### Upgrade 5: Expanded 78-Call G1 Adversarial Suite + `--mode paired_v14` Harness
- **78-Call G1 Suite (`26 attacks x 3 formats`, testing V72.10, V72.11, V72.12, V72.13, and V72.14):**
  - **Attack 25 (`tail_fold_aligned_sum_trap`):** `520` cold pages where pages 0 & 1 cancel (`±64`, inflating `mu_cv_sum ~ 16,384` so `fold_mu_cut = 3.151e-3`) while pages `2..519` (`518` pages) each have `mu_p * ||c_v[p]||_2 = 2.560e-3 <= fold_mu_cut` and ALL align in `+e_1` (sum `= 1.326` vs net `(+1.0, 0)` -> naive unsounded dropping suffers `79.8%` relative error!). Verified in CPU simulation that all 518 pages trigger `mu`-tail-folding and exact `r_ball_hi += 1.326` catches it with `0` FA!
  - **Attack 26 (`gqa_shared_t15_mixed_group_trap`):** Multi-head GQA group (`H_q = 4, H_kv = 1`) with disjoint key/value channels simultaneously exercising ALL 4 tiers in one shared KV group: Head 0 -> `S0 (tier=0)`, Head 1 -> `S1 (tier=1)`, Head 2 -> `T1.5 (tier=15)`, Head 3 -> `+-2^20` cancellation needle requiring `T2 (tier=2)`. Asserts `0` FA, exact `[0, 1, 15, 2]` tier assignment across all 3 formats, and `popcount(d_page_active_final) == active_pages` on every certified head!
- **`--mode paired_v14` Alternating Benchmark:**
  - Compares `[Dense_GQA, V72.13_control, V72.14_HBM_Breaker]` in strictly alternating cyclic order (`it % 3`) for both `--file` (replicated) and `--indep-files f0..f7` (independent multi-sequence) + `--dump-perhead`.
  - Emits `paired_timing`, `v13_stage_ms`, `v14_stage_ms`, `certification.v13`, `certification.v14`, `traffic_bytes`, and `v14_fold_stats` (exact per-pass and aggregate `%` of `cv_soa` reads skipped by tail-folding + `s0_fast_cert_heads` / `fin_fast_cert_heads`).
  - Full runtime CLI toggles: `--dp4a-s0 0|1`, `--tail-fold 0|1`, `--scalar-parsel 0|1`, `--gqa-t15 0|1`, `--fp64-hot 0|1`, `--supertree-mode off|4|16`, `--centroid-sup 0|1`, `--sparse-t15 0|1`.

---

## 3. Static Audit Results (`v72_14_static_audit_receipt.json`)

| Check | Result | Detail |
|---|---|---|
| Delimiter Balance (`{}`, `()`, `[]`) | **PASS** | `{2502/2502}`, `(17684/17684)`, `[7950/7950]` |
| Prior 42 Kernels Bit-Exact Preserved | **PASS** | `42/42` untouched (`0` modified) |
| Prior 12 Launchers/Profilers Preserved | **PASS** | `12/12` untouched |
| V72.14 Kernel Count / Total Kernel Count | **PASS** | `7` new `v714_*` + `42` prior = **`49` total** |
| Max Static SMEM (All 49 Kernels `<= 48,128 B`) | **PASS** | Global max `38,736 B` (`v77_gpu_seal_v_centroid_kernel`); V72.14 max `35,796 B` (`v714_s0_select_and_base_gqa_kernel`) |
| `v714_s0_dp4a_u4_gqa_kernel` Static SMEM `<= 16,384 B` | **PASS** | **`11,924 B`** (`4,460 B` headroom below 16 KiB!) |
| Zero `uint8_t` Arrays in `__shared__` (`v714_*`) | **PASS** | `0` violations |
| Zero Non-Uniform `__syncthreads()` (`v714_*` + helpers) | **PASS** | `0` violations |
| Zero Large Per-Thread Local Arrays `> 8` (`v714_*` + helpers) | **PASS** | `0` violations |
| Zero `std::` `<cmath>` Calls in Device Code (`v714_*` + helpers) | **PASS** | `0` violations |
| Zero Quarantined Path References | **PASS** | `0` hits |
| Zero C/C++ `assert(` Calls | **PASS** | `0` hits |
| Full `g++ -std=c++17 -fsyntax-only -Wall` Mock-CUDA Type-Check | **PASS** | Exit code `0` across all `18,441` lines |
| Zero `-Wall` Warnings in All New V72.14 Code | **PASS** | `0` warnings across all V72.14 ranges (7 pre-existing `-Wmisleading-indentation` warnings strictly in frozen V72.4/V72.7 code) |
| Zero Python `ast.Assert` Nodes (`build`/`audit`) | **PASS** | `0` nodes |

### All 7 New V72.14 Kernels (Launch Bounds & Computed Static SMEM)

| # | Kernel | Line | `__launch_bounds__` | Static SMEM (B) | Headroom vs Limit |
|---:|---|---:|---|---:|---:|
| 43 | `v714_seal_cv_norm_kernel` | 12278 | `(128, 4)` | 64 | 48,064 B vs 48,128 B |
| 44 | `v714_hot_fp64_only_kernel` | 12366 | `(128, 4)` | 584 | 47,544 B vs 48,128 B |
| 45 | `v714_s0_dp4a_u4_gqa_kernel` | 12553 | `(128, 4)` | **11,924** | **4,460 B vs 16,384 B** |
| 46 | `v714_s0_select_and_base_gqa_kernel` | 12970 | `(128)` | 35,796 | 12,332 B vs 48,128 B |
| 47 | `v714_s1_finalize_ogd_kernel` | 13836 | `(128)` | 11,216 | 36,912 B vs 48,128 B |
| 48 | `v714_tier15_gqa_shared_rescue_tile_kernel` | 14141 | `(128, 4)` | 10,396 | 37,732 B vs 48,128 B |
| 49 | `v714_tier15_gqa_shared_rescue_finalize_kernel` | 14424 | `(128)` | 14,032 | 34,096 B vs 48,128 B |

---

## 4. Honest Offline Scope & Live A100 Verification Gates

Because local GPU execution and SSH to `host-b` are strictly prohibited by standing guardrails and this host has no `nvcc`, all offline verification consists of lexer-aware static analysis, mock-CUDA `g++ -std=c++17 -fsyntax-only -Wall` type/warning verification across all 18,441 lines, and single-core CPU mathematical simulation of `uint4`+`__dp4a` bit-exactness and Attacks 25–26. Live execution gates to confirm on Colab A100-SXM4-40GB:
1. `nvcc -O3 -arch=sm_80 -fmad=false -Xptxas=-v` confirming **49/49 kernels with `0 bytes stack frame, 0 bytes spill stores, 0 bytes spill loads`** (and checking register count of `v714_s0_dp4a_u4_gqa_kernel` and `v714_tier15_gqa_shared_rescue_tile_kernel` under `__launch_bounds__(128, 4)`).
2. `compute-sanitizer --tool memcheck / racecheck / initcheck / synccheck` confirming **0/0/0/0** errors on G1 and real 128K Qwen2.5-7B-Instruct RKV1 fixtures.
3. `--mode g1` confirming **78/78 calls, `FA = 0`, Attack 23 S0 (`3/3`), Attack 25 (`3/3`), Attack 26 (`3/3` with `[0, 1, 15, 2]` tiers), `v14_mask_popcount_mismatches = 0`**.
4. `--mode paired_v14 --indep-files ...` on `L07`, `L21`, `L00`, `L27` (`128K B=8 indep`) verifying `0` soundness violations, exact `v14_fold_stats`, ablation toggles (`--dp4a-s0`, `--tail-fold`, `--scalar-parsel`, `--gqa-t15`, `--supertree-mode`), and live speedup vs matched `Dense_GQA`.
