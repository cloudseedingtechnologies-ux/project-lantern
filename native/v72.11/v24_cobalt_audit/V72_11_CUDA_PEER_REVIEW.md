# Independent Peer Red-Team Review: Project Lantern `V72.11` Datacenter CUDA Engine

**Reviewer:** Cobalt / Neon Audit Agent (v2.4 & CUDA Red-Team)  
**Date:** 2026-12-28 (UTC)  
**Target Reviewed (Read-Only):**
- [DP4A_AND_SPLITK_T2_PROOF.md](file:///opt/lantern/scratch/v72_11_convergence_swarm_2026-12-28/gpu_v72_11/DP4A_AND_SPLITK_T2_PROOF.md)
- [lantern_v72_11_d128_gpu.cu](file:///opt/lantern/scratch/v72_11_convergence_swarm_2026-12-28/gpu_v72_11/lantern_v72_11_d128_gpu.cu) (`7,602` lines, `SHA-256: bbba4e1fd33b18c55b9e1a3fda2407a02399225422ed0bab701b284b7fab9e2a`)
- [verify_v72_11_bounds_cpu_receipt.json](file:///opt/lantern/scratch/v72_11_convergence_swarm_2026-12-28/gpu_v72_11/verify_v72_11_bounds_cpu_receipt.json)

**Constraints Upheld:** Zero local GPU execution, zero `nvcc`, zero SSH, zero edits to `gpu_v72_11/`. Static analysis + exact Python bit-level / rational checks only (`nice -n 19 python3 -B`). `Real V72 = HOLD`, zero `407`, `#426` paused.

---

## Executive Verdict

**VERDICT: SOUNDNESS & CONCURRENCY PASS — CONDITIONAL GO FOR COLAB MISSION (5)**

- **Zero soundness bugs, zero memory-safety bugs, zero shared-memory race conditions, and zero kernel-signature / syntax mismatches** (`25/25` `__global__` kernels matched at all call sites, final brace depth `0`).
- **1 Medium Pre-Compile Check** (register spill watch on `v711_s0_dp4a_shadow8_gqa_kernel` under `__launch_bounds__(128, 6)` on CUDA 13.0 `-fmad=false`) + **1 Minor Inherited Batched-Bench Bug** (`bp` missing `page_nonfinite` `memcpy` at L7097) + **5 Low/Hygiene Items** documented with exact line numbers below. None block mathematical soundness.

---

## 1. Kernel 1 Audit: `v711_s0_dp4a_shadow8_gqa_kernel` (L5364–5653) & `d_dp4a_s8` (L2394–2407)

| Check Area | Status | Exact Verification |
|---|---|---|
| Biased-INT8 XOR mapping (`^ 0x80808080u`, L5564) | **PASS (Proved)** | Exhaustively verified all `65,280` (`256 × 255`) `(u, q_s8)` pairs: `int8(u ^ 0x80) == u - 128` in `[-128, 127]` and `int8(q & 0xFF) == q` in `[-127, 127]`. Byte-lane order `(0, 8, 16, 24)` in `seal_bf16_pages_v74` (L1354–1356) matches `__shfl_down_sync` packing (L5488–5502) lane-for-lane. |
| `__dp4a` intrinsic & fallback (L2394–2407) | **PASS** | `d_dp4a_s8(int, int, int)` unambiguously binds to signed `dp4a.s32.s32` on `__CUDA_ARCH__ >= 610` (`sm_75/80/86/89/90`), never unsigned `u32`. Fallback `< 610` uses exact `int8_t` casts. |
| `kmid_lo`/`kmid_hi` & 2-limb outward `rad_tot` | **PASS (Proved)** | Exact directed FP32 chain (`kmid_lo/hi` L5399–5400, `qkm_lo/hi` L5508–5509 handling negative `q`, `w_lo/hi`, `wh_lo/hi`, `wl_lo/hi`, `wt_lo/hi`, `eta_c` L5485, `r_qquant = __fmul_ru(128.0f, sum_eta)` L5532, `rad_tot` L5533, `dot_lo/hi` L5586–5587, `slo/shi` L5588–5589). `|acc_hi|, |acc_lo| <= 128 * 128 * 127 = 2,080,768 < 2^{21} << 2^{24}` -> zero `int32` overflow and 100% bit-exact `int32 -> float`. |
| Zero-scale / NaN / subnormal / overflow traps | **PASS** | `W_max == 0` -> `alpha_hi = alpha_lo = 0, q = 0` cleanly; subnormal `W_max = 2^{-149}` -> `alpha_hi = 2^{-149}` exact; underflowing `q*kstep` (`w_mid=0, w_hi=2^{-149}`) captured in `eta_c`; `FLT_MAX` overflow in `wh_hi = __fmul_ru(__fdiv_ru(FLT_MAX, 127.0f), 127.0f)` caught at L5451–5453 and poisons `d_head_poison[h]`; `NaN` in `Q` or `slo/shi` caught by `!isfinite` (L5411, L5416, L5599) despite `fmaxf` swallowing `NaN`. |
| Shared memory & `__syncthreads()` | **PASS** | All barriers (`L5394, 5402, 5422, 5424, 5457, 5459, 5522, 5541, 5592, 5605, 5617, 5626, 5647`) are uniform and race-free. Actual static smem = `2,836 B` (`2.77 KiB`; comment L5362 says `4.3 KiB`). |

### Findings in Kernel 1
1. **[MEDIUM — Pre-Compile Spill Watch] L5364 `__launch_bounds__(128, 6)` Register-Pressure Risk on CUDA 13.0 `-fmad=false`:**
   - `v711_s0_dp4a_shadow8_gqa_kernel` keeps **16** live 32-bit accumulators (`ah0..ah7, al0..al7`, L5560–5561) across 8 inlined invocations of `finish_s0_dp4a_head` (L5649–5652, each inlining `d_exp_interval_nodiv_f32`), versus V72.10's 8 accumulators (which already required relaxing `(128, 8) -> (128, 6)` for CUDA 13.0). Under `(128, 6)` (`80` regs/thread cap on `sm_75/80/86/89/90`), `ptxas` may emit local-memory spills.
   - **Recommended Colab Action:** Check `ptxas -v` on `v711_s0_dp4a_shadow8_gqa_kernel` first. If `lmem > 0` or any spill bytes appear, either relax L5364 to `__launch_bounds__(128, 4)` (`128` regs/thread), or stage `ah/al` into `__shared__ int s_acc[8][2][128]` (`8 KiB`) and loop `for (int g = 0; g < gqa_rep; ++g)` so `d_exp_interval_nodiv_f32` is instantiated once instead of 8×.
2. **[LOW — Hygiene] L5430–5438 & L5466–5474 Per-Thread `alpha` Reset vs. `tid == 0` Publish (L5504–5506):**
   - `alpha_hi = 0.0f` (L5436) and `alpha_lo = 0.0f` (L5472) sit inside branches conditioned on thread-local `isfinite(w_mid)` / `isfinite(r_mid)`, while only `tid == 0` writes `s_alpha[g][0..1]`. Provably uniform today because finite `W_max`/`R_max` implies finite `w_mid`/`r_mid` on all 128 threads, but computing `alpha_hi`/`alpha_lo` cleanly outside the per-thread `w_mid`/`r_mid` check avoids a fragile invariant if ever refactored.

---

## 2. Kernels T2A & T2B Audit: `v711_tier2_splitk_tile_kernel` (L5661–5908) & `v711_tier2_splitk_reduce_kernel` (L5915–6075)

| Check Area | Status | Exact Verification |
|---|---|---|
| Shared-memory hazards & `__syncthreads()` | **PASS** | Audited every barrier and grid-stride loop iteration in T2A (L5684–5907) and T2B (L5936–6075): `s_poison`/`s_vnz` reset and trailing `__syncthreads()` (L5709, L5907) isolate consecutive tiles; all 11 `atomicOr(&s_poison, 1)` writes in T2A and T2B precede final reads (L5884, L6049); `s_sl` reuse across `D_glob` and `E_tiles` in T2B is separated by `__syncthreads()` (L6009). |
| Dekker 5-`TwoSum` shift & 4-term tile merge | **PASS (Proved)** | Verified exact 5-`TwoSum` identity `ref_k - gref = dm + r1 + r2 + r3`, `D_loc_lo >= 1.0` / `D_glob_lo >= 1.0`, `om_lo <= gamma_k/D_glob <= tilde_omega_k <= om_hi` (including deep underflow `ghe < -1074` where `om_hi = 2^{-1074}` and `om_lo = 0`), and `11 * E_tot <= z_l` relative-$L_2$ proof. Independently simulated Attack 19 (`T = 2564`, `2^{60}, 2^8, -2^{60}`): both `V72.10` and `V72.11` cleanly refuse (`11 * E_tot >= 1.65 >> 0.125`). |
| All-zero-V & poisoned-tile propagation | **PASS** | T2B checks `if (s_poison != 0)` (L6056) strictly before `if (s_vnz == 0)` (L6057); any nonfinite `Q/K/V` or overflow in any tile sets `dst.poison = 1`, propagating to `o.poisoned = 1U` and refusing fail-closed. |
| `d_rescue_cnt == 0` early exit & `K_SPLIT` bounds | **PASS** | Early exit is instruction 1 in both T2A (`if (rcnt <= 0) return;`, L5675) and T2B (`if (blockIdx.x >= rcnt) return;`, L5920). Exhaustively checked `k_split = min(128, max(1, (T + 1023) / 1024))` across all `T ∈ [1, 200000)`: exact disjoint partition of `[0, T)` with zero empty tiles (`n_tok > 0` for all `T < 1024`, `T = 1025`, `T = 2564`, `T = 131,076`), and `n_tok <= 0` guards are also sound. |

### Findings in Kernels T2A / T2B
3. **[LOW — NaN Defense-in-Depth] L5812 (`T2A`) & L6008 (`T2B`):**
   - `if (tid == 0 && (!isfinite(D_loc_hi) || D_loc_lo > D_loc_hi))` (and `D_glob_lo > D_glob_hi`) would miss `NaN` in `D_loc_lo` / `D_glob_lo` (unreachable today since `el64`/`gl64 >= 0` is bounded finite, but `!isfinite(D_loc_lo) || !isfinite(D_loc_hi) || !(D_loc_lo <= D_loc_hi)` is strictly tighter).
4. **[LOW — Occupancy Note] L5915 `v711_tier2_splitk_reduce_kernel` Static Shared Memory (`12,808 B`):**
   - `11×128×8 + 128×8 + 128×4 + 8 = 12,808 B` (`12.51 KiB`) per block (`4 × 12.51 = 50.03 KiB > 48 KiB` default carveout). Launch succeeds cleanly (only `3` blocks/SM active on 48 KiB carveout), and latency is unaffected since only `rcnt` blocks (typically `1–16` across 108 SMs) execute; `__launch_bounds__(128, 4)` still holds the `<= 128` reg cap.
5. **[LOW — Inherited Hygiene] L5803 / L5869 `int64_t`-in-`double` Bit-Cast (`T2A`):**
   - Storing negative `int64_t ehe` into `double d_err[t]` / `s_rl[tid]` via `__longlong_as_double` places quiet-NaN bit patterns (`0xFFFFFFFF...`) in `double` storage (inherited verbatim from V72.10 and already verified bit-exact on T4/3080Ti/3090/A100; note T2B L5933 cleanly uses `__shared__ int64_t s_ge[128]`).

---

## 3. Launcher, Workspace & Benchmark Isolation Audit (`launch_v711` L6245–6320, `profile_stages` L6322–6425, `run_real_llm` L6886–7212)

- **Workspace & VRAM Bounds (`d_t2_tiles`):** `sizeof(T2SplitTileV711) == 1,120 B` (`alignas(16)` matches L2410 comment). `V74Workspace::alloc` (L2506–2507) allocates `H_q * max_k_split * 1,120 B` (`61.25 MiB` at `B = 16, T = 131,076`), matching `launch_v711` L6310 and accounted for in `one_b` (L7083; total `~7.68 GB < 12 GB` `cap_vram` at `B = 16, 128K`).
- **Workspace Isolation & Races:** `launch_v711` clears `d_head_poison`, `d_out`, `d_work_cnt`, `d_rescue_cnt`, and `d_kv_act_mask` before Stage-0; all `d_t2_tiles` entries read by T2B are freshly written by T2A for uncertified rescue heads (`d_out[h].certified == 0U`). Serialized stream-0 timing calls in `run_real_llm` (L7133–7139) synchronize after every engine (`cudaEventSynchronize(e1)`), preventing cross-engine races.

### Findings in Launcher & Benchmark Harness
6. **[MINOR BUG — Inherited from V72.10] `run_real_llm` L7097–7104 (`bp` Does Not Copy `pool.page_nonfinite`):**
   - `std::vector<uint8_t> bp(size_t(bHkv)*size_t(pool.P_cold), 0U);` is zero-filled and never receives `std::memcpy(..., pool.page_nonfinite.data(), ...)` in the `for (int s = 0; s < B; ++s)` loop. Harmless on clean Qwen2.5 RKV captures (where `page_nonfinite` is all zeros), but would silently clear `page_bad` if a batched benchmark file ever contained nonfinite pages.
   - **1-Line Fix (L7104):** Add `std::memcpy(bp.data() + size_t(s) * pool.page_nonfinite.size(), pool.page_nonfinite.data(), pool.page_nonfinite.size());`.
7. **[LOW — Timing Accounting & Context Cap Notes]:**
   - `profile_stages_v710_or_v711` (L6333–6338) records `ev[0]` **after** the 5 `cudaMemsetAsync` calls, whereas `run_real_llm` L7137–7139 times `launch_v710`/`launch_v711` **including** those memsets. Expect `sum(stage_ms)` to be `~0.05–0.15 ms` lower than end-to-end `p50_ms` (note this clearly in Mission 5 telemetry).
   - `v710_s0_select_and_base_gqa_kernel` (L4062) enforces `P_cold <= 1,040` (`T <= 133,252`). This cleanly covers `128K` (`T = 131,076`, `P_cold = 1,023`), but Mission 5 should not attempt `256K` (`P_cold = 2,047`) without enlarging `s_pMu/s_pH/s_pB/s_cost/s_act`.
   - At `T = 128K, B = 16` on `rcnt == 0` sparse layers (`L07`, `L21`), uncapped Tier-1.5 launches `16,384` empty early-exit blocks (`~30–50 µs` on A100) and Split-K Tier-2 launches `4,096` empty early-exit blocks (`~5–15 µs`) — negligible vs `~5–6 ms` layer time, worth verifying in `v711_stage_ms.t15_ms` / `t2_ms`.

---

## Pre-Colab Mission (5) Action Checklist
1. **Must-check during Colab compile:** Inspect `ptxas -v` on `v711_s0_dp4a_shadow8_gqa_kernel` (`L5364`) — if any spill/lmem bytes appear under CUDA 13.0 `(128, 6)`, switch L5364 to `__launch_bounds__(128, 4)` (or stage `ah/al` in smem).
2. **Optional quick cleanups (non-blocking for soundness):** Add the 1-line `bp` `memcpy` at L7104; harden L5812/L6008 with `!isfinite(D_*_lo) || !(D_*_lo <= D_*_hi)`; move `alpha_hi`/`alpha_lo` fallback outside per-thread `isfinite(w_mid)`/`isfinite(r_mid)` at L5430/L5466; optionally include the 5 `cudaMemsetAsync` calls inside `ev[0]..ev[1]` (or report `memset_ms` separately) so `sum(stage_ms) == e2e_ms`.
