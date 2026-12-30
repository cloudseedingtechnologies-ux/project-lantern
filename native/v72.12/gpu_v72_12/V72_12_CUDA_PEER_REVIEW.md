# Independent Adversarial Peer Review — Project Lantern `V72.12` CUDA Engine & Proofs

**Reviewer:** Verification & CUDA Systems Specialist (Single-Core Static & Mathematical Audit, ZERO GPU Execution, ZERO Edits to `.cu`)  
**Date:** 2026-12-28 (UTC)  
**Target Artifact Audited:**
- [lantern_v72_12_d128_gpu.cu](file:///opt/lantern/scratch/v72_12_break_dense_gqa_2026-12-28/gpu_v72_12/lantern_v72_12_d128_gpu.cu) (`10,109` lines, `507,570 B`, `31` kernels, SHA-256 `ba7ea889e735c189f1fc2c03b7623040d7b1245d6d2bde6dac7d62a1dd689b27`)
- [V72_12_SUPERTREE_AND_PARSEL_PROOF.md](file:///opt/lantern/scratch/v72_12_break_dense_gqa_2026-12-28/gpu_v72_12/V72_12_SUPERTREE_AND_PARSEL_PROOF.md)
- [verify_v72_12_bounds_cpu_receipt.json](file:///opt/lantern/scratch/v72_12_break_dense_gqa_2026-12-28/gpu_v72_12/verify_v72_12_bounds_cpu_receipt.json) (`462/462` CPU fixtures PASS, `0` violations)

**Standing Guardrails:** `Real V72 = HOLD` · Zero quarantined `407` paths (`0` hits verified across all `10,109` lines) · `#426` paused · Zero bare `assert()` (`0` hits verified) · Zero local GPU execution.

---

## Executive Verdict

**STATUS: `HOLD FOR 3 BLOCKING FIXES BEFORE COLAB MISSION (6)`**

The mathematical architecture of `V72.12` (16-page `SuperPageMetaV712` Box $\cap$ 8-Band RoPE L2 Ball $\cap$ Global L2 Ball, 4-range norm scaling, exact $M_{\text{lo,glob}} \le M_{\text{true}}$ and $S_{\text{shift}} \ge M_{\text{true}}$, zero-center super-page omission inside Apollonius $O(Gd)$, IEEE-754 `__fmaf_rn` Higham bound, deep-background zero-exp bypass, double-buffered 12-iteration parallel binary search + exclusive-scan tie-band, parallel non-negative `Dbar` summation bound, `46/46` workspace parity, and Mission 5 Split-K Tier-2 preservation) is **fundamentally sound and exceptionally clean**.

However, line-by-line adversarial inspection caught **3 genuine `BLOCKING` CUDA/soundness defects** (including a **guaranteed `sm_70+` warp deadlock / PTX UB on G1 Attack 2 & Attack 18**, a **fail-open `a_hi = 0.0f` soundness bug in `K_fast` when `am` is `+Inf` or `NaN`**, and an **out-of-bounds shared-memory write in `s_sup_skip[68]` for `P_sup > 68` / `256K`**) plus **5 `RECOMMENDED` hardening items**. All 3 `BLOCKING` fixes are surgical (~15 lines total) and should be patched and re-verified before packaging the Mission (6) archive.

| Severity | ID | Location (`lantern_v72_12_d128_gpu.cu`) | Summary |
|---|---|---|---|
| **`BLOCKING`** | **B1** | `L6271–6290`, `L6594–6613` (`v712_super16_s0_gqa_kernel`) | **Divergent `0xFFFFFFFFu` `__ballot_sync` + `__shfl_xor_sync` inside half-warp `else` branch -> PTX UB / warp deadlock on `sm_75`/`sm_80`/`sm_89`/`sm_90` triggered immediately by G1 Attack 2 (`shadow8_edge_needle`) & Attack 18!** |
| **`BLOCKING`** | **B2** | `L8155–8199` (`v712_s1_finalize_ogd_kernel`; also `L4925–4955` in `v710`) | **Fail-open `K_fast` soundness bug: `a_max == +Inf` leaves `a_hi = 0.0f` (missing `else` branch), and `am == NaN` (`+Inf - +Inf`) is silently swallowed twice by `fmaxf` (`warp_max_f32` + `L8194`).** |
| **`BLOCKING`** | **B3** | `L7460`, `L7482–7490` (`v712_s0_select_and_base_gqa_kernel`) | **OOB shared-memory write `s_sup_skip[g]` for `P_sup > 68` (`256K` has `P_sup = 128`) executes *before* the `if (s_poison_init != 0) return;` guard.** |
| `RECOMMENDED` | R1 | `L6894–6918`, `L6989`, `L8606` | `gqa_rep > 32` silently drops heads `g >= 32` in `v712_s0_active_subtrees_gqa_kernel`'s 32-bit `sup_mask` (reading uninitialized `d_page_s0` downstream); safe for Qwen/Llama (`gqa_rep <= 8`) but should fail closed (`gqa_rep > 32`). |
| `RECOMMENDED` | R2 | `L6989–7009` (`v712_s0_active_subtrees_gqa_kernel`) | When `gqa_rep > 8` and a head in the first 8 set bits is poisoned, `tid == 0` advances past the poisoned bit while the shared `popped < 8` loop only pops 8 bits (redundant recomputation of 1 head). Store `s_next_mask = m`. |
| `RECOMMENDED` | R3 | `L7831` (`v712_s0_select_and_base_gqa_kernel`) | Binary-search midpoint `0.5f * (bs_lo + bs_hi)` overflows to `+Inf` when `c_max > F32_MAX / 2`; use `bs_lo + 0.5f * (bs_hi - bs_lo)`. |
| `RECOMMENDED` | R4 | `L6537–6552` (`v712_super16_s0_gqa_kernel`) | Explicitly verify `isfinite(sm.r_k_sup_hi) && sm.r_k_sup_hi >= 0.0f` and `isfinite(s_rk_blk[tid]) && s_rk_blk[tid] >= 0.0f` when `s_has_ball != 0` for defense-in-depth against corrupted metadata. |
| `RECOMMENDED` | R5 | `L6300` (`(128,4)`), `L6930` (`(128,6)`) | CUDA 13.0 `sm_80`/`sm_90` register-spill watchpoints: `v712_gpu_seal_super16_kernel` inlines 8 calls to `d_v712_band16_dist_hi` + `d_v712_norm8_hi` (`17+` live floats under `128`-reg cap), and `v712_s0_active_subtrees_gqa_kernel` uses `#pragma unroll 4` under an `80`-reg cap (`(128,6)`). Verify with `ptxas -v` on target GPU (Cell 2's spill-targeted `__launch_bounds__` relaxation also guards this). |

---

## Detailed `BLOCKING` Findings

### [BLOCKING-B1] Divergent `0xFFFFFFFFu` Warp Vote & Shuffle in Half-Warp `else` Branch (`v712_super16_s0_gqa_kernel`, `L6271–6290` & `L6594–6613`)

**Exact code (`L6592–6613`):**
```cpp
const float aq = fabsf(q);
const float mq_b = halfwarp_max_f32(aq);
const int nz_b = __popc(__ballot_sync(0xFFFFFFFFu, aq > 0.0f) & hw_mask);
if (!isfinite(mq_b)) {
  qn_b = __uint_as_float(0x7F800000u);
} else if (mq_b == 0.0f) {
  qn_b = 0.0f;
} else if (nz_b == 1) {
  qn_b = mq_b;
} else {
  const int sc_e = d_v712_norm_scale_exp(mq_b);
  const float sc = d_pow2_f32(sc_e);
  const float unsc = d_pow2_f32(-sc_e);
  const float qs = __fmul_ru(aq, sc);
  const unsigned uf_b = __ballot_sync(0xFFFFFFFFu, (aq > 0.0f && qs == 0.0f)) & hw_mask;
  const float sq_b = halfwarp_sum_ru_f32(__fmul_ru(qs, qs));
  ...
}
```
And `halfwarp_sum_ru_f32` (`L6278–6283`) hard-codes `unsigned mask = 0xFFFFFFFFu;` inside `__shfl_xor_sync(mask, v, off)`.

**Why this is `BLOCKING` (guaranteed trigger on Mission 6 G1 Attack 2 & Attack 18):**
- Each 32-lane warp holds **two independent 16-lane RoPE bands**: lanes `0..15` (`band = 2*warp`, `hw_mask = 0x0000FFFFu`) and lanes `16..31` (`band = 2*warp + 1`, `hw_mask = 0xFFFF0000u`).
- Whenever one band has `nz_b >= 2` (entering `else`) while its partner band in the **same 32-lane warp** has `mq_b == 0.0f`, `nz_b == 1`, or `!isfinite(mq_b)` (skipping `else`), **only 16 of 32 lanes execute lines `6606–6607` while passing `membermask = 0xFFFFFFFFu`** to `__ballot_sync` and `__shfl_xor_sync`.
- Under Volta/Turing/Ampere/Ada/Hopper (`sm_70+`) independent thread scheduling, PTX `vote.sync` and `shfl.sync` require every thread in `membermask` to converge at the same dynamic instruction; `0xFFFFFFFFu` with only 16 active lanes is **strict PTX Undefined Behavior / hardware warp deadlock** (and fails `compute-sanitizer`).
- **Immediate concrete triggers already in `run_g1`:**
  - **Attack 2** (`L9080`, `shadow8_edge_needle`): `Q[0] = 8, Q[1] = 8, Q[2..127] = 0` -> Band 0 (lanes `0..15`) has `nz_b = 2` (enters `else`), while Band 1 (lanes `16..31`) has `mq_b = 0.0f` (does NOT enter `else`)!
  - **Attack 18** (`L9141`, `v711_dp4a_outlier_1000x_needle`): `Q[0] = 1000, Q[7] = 4, Q[16..31] = 0` -> Band 0 enters `else`, Band 1 skips `else`!

**Exact minimal fix:**
1. Parameterize `halfwarp_sum_rd_f32(float v, unsigned mask = 0xFFFFFFFFu)`, `halfwarp_sum_ru_f32(float v, unsigned mask = 0xFFFFFFFFu)`, and `halfwarp_max_f32(float v, unsigned mask = 0xFFFFFFFFu)` (`L6271–6290`).
2. Inside `v712_super16_s0_gqa_kernel` (`L6593–6607`), pass `hw_mask` (`0x0000FFFFu` / `0xFFFF0000u`) to `halfwarp_max_f32(aq, hw_mask)`, `__ballot_sync(hw_mask, aq > 0.0f)`, `__ballot_sync(hw_mask, (aq > 0.0f && qs == 0.0f))`, and `halfwarp_sum_ru_f32(__fmul_ru(qs, qs), hw_mask)`. Because all 16 lanes in `hw_mask` hold identical `(mq_b, nz_b)`, every half-warp vote/shuffle is 100% convergent and `sm_70+`-compliant.

---

### [BLOCKING-B2] Fail-Open `a_hi = 0.0f` on `+Inf` and Double `fmaxf` `NaN`-Swallowing in `K_fast` (`v712_s1_finalize_ogd_kernel`, `L8155–8199`; also `v710_s1_finalize_ogd_kernel`, `L4925–4955`)

**Exact code (`L8155–8198`):**
```cpp
const float D100_lo = __fmul_rd(100.0f, s_Dbar), D100_hi = __fmul_ru(100.0f, s_Dbar);
const float n99_l = __fmul_rd(99.0f, s_N[c]), n99_h = __fmul_ru(99.0f, s_N[c]);
const float pl = (zc >= 0.0f) ? __fmul_rd(D100_lo, zc) : __fmul_rd(D100_hi, zc);
const float ph = (zc >= 0.0f) ? __fmul_ru(D100_hi, zc) : __fmul_ru(D100_lo, zc);
const float a1 = fabsf(__fsub_rd(n99_l, ph)), a2 = fabsf(__fsub_ru(n99_h, pl));
const float am = (a1 > a2) ? a1 : a2;
const float wma = warp_max_f32(am);
...
if (c == 0) {
  if (s_z_lo > 0.0f && isfinite(s_z_hi)) {
    float a_hi = 0.0f;
    if (a_max > 0.0f && isfinite(a_max)) {
      const int em = static_cast<int>((__float_as_uint(a_max) >> 23U) & 0xFFU) - 127;
      if (em > -105 && em < 105) {
        const float sq = __fadd_ru(__fadd_ru(s_wsq_a[0], s_wsq_a[1]), __fadd_ru(s_wsq_a[2], s_wsq_a[3]));
        a_hi = fmaxf(a_max, __fmul_ru(__fsqrt_ru(sq), d_pow2_f32(em)));
      } else {
        a_hi = __uint_as_float(0x7F800000u);
      }
    }
```

**Why this is `BLOCKING` (direct soundness failure on finite BF16 extreme magnitudes):**
1. **`a_max == +Inf` collapses `a_hi` to `0.0f`:** When `n99_l` overflows to `+Inf` while `ph` is finite (e.g., `s_Dbar = 100.0f`, `s_N[0] = 5.0e36f`, finite `zc[0] = 2.0e34f`, where `rhs_lo = 10 * z_lo * Dbar = 2.0e37 < F32_MAX` IS finite!), `am = +Inf` and `a_max = +Inf`. Line `8189` initializes `a_hi = 0.0f`, line `8190` tests `if (a_max > 0.0f && isfinite(a_max))` which is **FALSE** for `+Inf`, and there is **no `else` setting `a_hi = +Inf`** — so `K_fast` evaluates with **`a_hi = 0.0f`**!
2. **`am == NaN` is silently swallowed twice by `fmaxf`:** When BOTH `99 * s_N[0]` and `100 * s_Dbar * zc[0]` overflow to `+Inf` (finite BF16 `V`, e.g., `s_Dbar = 100.0f`, `s_N[0] = 5.0e36f`, `zc[0] = 4.95e34f`, finite `rhs_lo = 4.95e37`), `a1 = fabsf(+Inf - +Inf) = NaN` and `am = NaN`. Because IEEE-754/CUDA `fmaxf(NaN, x) == x`:
   - `warp_max_f32(am)` drops `NaN` (`s_a_max` becomes `0.0f` or another coordinate's finite `am`), AND
   - even if `s_a_max > 0`, `sq` becomes `NaN`, and `L8194` (`fmaxf(a_max, NaN)`) drops `NaN` a **second** time, returning finite `a_max`!

**Exact minimal fix:**
- Add `__shared__ int s_a_bad;` (initialized to `0` at `L8056`); at `L8160`, if `!isfinite(a1) || !isfinite(a2)` execute `atomicOr(&s_a_bad, 1);`.
- Replace `L8189–8198` with:
```cpp
float a_hi = 0.0f;
if (s_a_bad != 0 || !isfinite(a_max)) {
  a_hi = __uint_as_float(0x7F800000u);
} else if (a_max > 0.0f) {
  const int em = static_cast<int>((__float_as_uint(a_max) >> 23U) & 0xFFU) - 127;
  if (em > -105 && em < 105) {
    const float sq = __fadd_ru(__fadd_ru(s_wsq_a[0], s_wsq_a[1]), __fadd_ru(s_wsq_a[2], s_wsq_a[3]));
    a_hi = isfinite(sq) ? fmaxf(a_max, __fmul_ru(__fsqrt_ru(sq), d_pow2_f32(em))) : __uint_as_float(0x7F800000u);
  } else {
    a_hi = __uint_as_float(0x7F800000u);
  }
}
```
*(Apply the identical `!isfinite(a1) || !isfinite(a2)` / `!isfinite(a_max)` guard to `v710_s1_finalize_ogd_kernel` `L4925–4955` as well so V72.10/V72.11 share the same hardening.)*

---

### [BLOCKING-B3] Out-of-Bounds Shared-Memory Write `s_sup_skip[g]` for `P_sup > 68` (`v712_s0_select_and_base_gqa_kernel`, `L7460` & `L7482–7490`)

**Exact code (`L7460`, `L7479–7490`):**
```cpp
__shared__ uint8_t s_sup_skip[68];
...
if (tid == 0) {
  ...
  if (P_cold > 1040 || P_sup > 65 || n_hot > 140) atomicOr(&d_head_poison[h], 1);
  s_poison_init = d_head_poison[h];
}
for (int g = tid; g < P_sup; g += 128) {
  s_sup_skip[g] = d_head_super_skip[size_t(h) * size_t(P_sup) + size_t(g)];
}
__syncthreads();

if (s_poison_init != 0) { ... return; }
```

**Why this is `BLOCKING` (breaks fail-closed `256K+` scaling & `compute-sanitizer memcheck`):**
- At `<= 128K` (`P_cold <= 1,023`, `P_sup <= 64`), `P_sup <= 68` so Mission (6) `4K–128K` runs safely.
- However, at `256K` (`P_cold = 2,047`, `P_sup = 128`), `P_sup > 65` is supposed to fail closed cleanly to Tier-2, **but lines `7485–7487` write `s_sup_skip[68..127]` BEFORE `if (s_poison_init != 0) return;`**, causing an out-of-bounds shared-memory overwrite of `s_all_N` / `s_ogd` (`memcheck` failure).

**Exact minimal fix:**
Move lines `7485–7487` (`s_sup_skip` load) **below** `if (s_poison_init != 0) { ... return; }` (after `L7500`, followed by `__syncthreads()`), where `P_sup <= 65 <= 68` is already guaranteed.

---

## Detailed `RECOMMENDED` Findings

1. **`R1` (`L6894–6918`, `L6989`, `L8606`) — `gqa_rep > 32` silent uninitialized `d_page_s0`:** `d_kv_super_mask` is a 32-bit `uint32_t`, so `v712_s0_active_subtrees_gqa_kernel` only loops over bit positions `0..31`. If a model ever had `gqa_rep > 32`, heads `g_in_kv >= 32` would leave `d_page_s0` uninitialized while having `d_head_super_skip == 0`. Safe for Qwen/Llama/Mistral (`gqa_rep <= 8`), but add `gqa_rep > 32` to the poison check in `v712_super16_prune_kernel` (`L6719`) or dispatch `v74_s0` in `launch_v712`.
2. **`R2` (`L6989–7009`, `v712_s0_active_subtrees_gqa_kernel`) — `gqa_rep > 8` chunk-pop skew on poisoned head:** When `gqa_rep > 8` and one of the first 8 set bits in `sup_mask` is poisoned, `tid == 0` advances past the poisoned bit to collect 8 unpoisoned heads, whereas all threads pop only 8 raw bits (`L7008`), causing the 9th bit's head to be processed twice (idempotent overwrite). Storing `s_next_mask = m` in shared memory makes chunking exact for all `gqa_rep <= 32`.
3. **`R3` (`L7831`, `v712_s0_select_and_base_gqa_kernel`) — binary-search midpoint overflow:** `0.5f * (bs_lo + bs_hi)` overflows to `+Inf` if `c_max > F32_MAX / 2`. Use `bs_lo + 0.5f * (bs_hi - bs_lo)` (heuristic-only, zero soundness impact).
4. **`R4` (`L6537–6552`, `v712_super16_s0_gqa_kernel`) — defensive `r_k_blk_hi` / `r_k_sup_hi` check:** Explicitly check `isfinite(sm.r_k_sup_hi) && sm.r_k_sup_hi >= 0.0f` and `isfinite(s_rk_blk[tid]) && s_rk_blk[tid] >= 0.0f` when `s_has_ball != 0`, making Kernel 0A self-contained even against externally corrupted `SuperPageMetaV712`.
5. **`R5` (`L6300`, `L6930`) — CUDA 13.0 `sm_80`/`sm_90` register-spill watchpoints:**
   - `v712_gpu_seal_super16_kernel` (`__launch_bounds__(128, 4)` -> `128`-reg cap) inlines 8 calls to `d_v712_band16_dist_hi` + `d_v712_norm8_hi` with `17+` live floats (`mb0..mb7, mall, r0..r7`).
   - `v712_s0_active_subtrees_gqa_kernel` (`__launch_bounds__(128, 6)` -> `80`-reg cap) uses `#pragma unroll 4` (`L7054`) on `w = 0..31` with 8 accumulators `d0..d7` (Mission 5's `v710_s0_fused_shadow8_gqa_singlepass_kernel` was `48` regs, so `v712` should land around `~56–72` regs, but `#pragma unroll 4` could nudge CUDA 13.0 near `80`).
   - Static shared memory is verified safe (`~7.2 KiB/block × 6 = 43.2 KiB <= 48 KiB` for `v712_s0_active_subtrees_gqa_kernel`; `~21.9 KiB <= 48 KiB` for `v712_s0_select_and_base_gqa_kernel`). Cell 2 of Mission (6) automatically relaxes spilling `__launch_bounds__` (`(128,6)->(128,4)->(128,2)->(128)`) with zero math change if needed.

---

## Pillar-by-Pillar Audit Summary (`VERIFIED_SOUND` Items)

1. **Super-Page Sealer (`v712_gpu_seal_super16_kernel`, `L6300–6506`) — `VERIFIED_SOUND` (watchpoint `R5`):**
   - Exact outward `PageMetaV74` box (`__fsub_rd(kmin, keps)`, `__fadd_ru(__fadd_ru(kmin, __fmul_ru(255.0f, kstep)), keps)`) and exact `K_bf16` `[kmn, kmx]` cross-check (`kmn < box_lo || kmx > box_hi` sets `s_bad = 1`).
   - Centroid `c_k_sup` accumulated in FP64 (`sum_k / n_tok`, never overflows for `n_tok <= 2048`), and soundness holds for **arbitrary** finite `c_k_sup` independent of rounding error in the mean.
   - 4-range norm scaling (`d_v712_norm_scale_exp`: `+100 / +64 / 0 / -70`) verified overflow- and underflow-free across `[2^-149, F32_MAX]` for both `m = 16` (`16 * 2^116 < 2^120`) and `m = 128` (`128 * 2^116 < 2^123`), with `next_up` clamp closing Desktop Bridge #3 `[2^41, 2^-133]`.
   - Partial tail super-page (`n_pages < 16`, e.g., `128K` `g = 63` with `15` pages / `1,920` tokens) and `P_cold == 0` (`launch_v712_seal_supertree` early return) verified exact; NaN/Inf in any child page `page_bad` or `K_bf16` fails closed (`page_bad_sup = 1U`, `has_k_ball = 0U`, `+Inf` radii).
2. **Super-Page Stage-0 (`v712_super16_s0_gqa_kernel`, `L6513–6665`) — `BLOCKING-B1` (half-warp `0xFFFFFFFFu` divergence) + `R4`; interval math `VERIFIED_SOUND`:**
   - Directed-rounding intersection of per-band Box $\cap$ 8-Band RoPE L2 Ball $\cap$ Global L2 Ball is exact (`isfinite` guards prevent nonfinite ball bounds from corrupting valid box bounds; `!isfinite(slo) || !isfinite(shi) || slo > shi` poisons `d_head_poison[h]`).
3. **Super-Page Pruner (`v712_super16_prune_kernel`, `L6676–6920`) — `VERIFIED_SOUND` (`R1` for `gqa_rep > 32`):**
   - `M_lo_glob = max(max_hot slo, max_g S_lo_sup) <= M_true` is exact (including `n_hot == 0` where `M_hot_hi = -Inf` and `S_ref = M_lo_glob`, zero pruning).
   - Shift-invariant prune gate (`12%` error / `4%` mass divided by `P_sup`) is purely heuristic; `d_kv_super_mask` uses lock-free `atomicOr` with zero races.
4. **Active-Subtree Fine Stage-0 (`v712_s0_active_subtrees_gqa_kernel`, `L6930–7185`) — `VERIFIED_SOUND` (`R1`, `R2`, `R5`):**
   - Line-1 exit on `d_kv_super_mask == 0u` verified safe: for `gqa_rep <= 32`, every unpoisoned head `h` with `d_head_super_skip[h, g] == 0` set its bit in `d_kv_super_mask[hk, g]`, and `v712_s0_select_and_base_gqa_kernel` NEVER reads `d_page_s0[h, p]` when `s_sup_skip[p >> 4] != 0` or `s_poison_init != 0`.
   - IEEE-754 single-rounded `__fmaf_rn` Higham bound (`gamma_128 = 7.6295e-6 < 7.76e-6`, `65*min_sub < 128*min_sub`, `abs_ub <= 1e30f`) is strictly conservative.
   - Deep-background zero-exp bypass (`M_p <= M_lo_glob - 22.0f && r_v <= 1000.0f`) returns exact outward `(M_p, 0, 128, fl_up(128*r_v))` — unconditionally sound for arbitrary `P_cold` and arbitrarily small `||y_base||` (honest escalation if non-negligible).
   - Zero shared-memory WAR/RAW hazards (`s_qs_mid` reused thread-privately after `L7090` barrier; `s_red_p3[k]` disjoint per head).
5. **Parallel Binary-Search Selection (`v712_s0_select_and_base_gqa_kernel`, `L7416–7985`), `d_ogd_proj_cert_block_soa_f32` (`L7191–7410`), & `v712_s1_finalize_ogd_kernel` (`L7987–8238`) — `BLOCKING-B2` (`K_fast`) + `BLOCKING-B3` (`s_sup_skip[68]`) + `R3`; remaining math `VERIFIED_SOUND`:**
   - Zero-center super-page omission folds `mu_sup` into `Dbar`, `H_sup` into `E_D`, `B_sup` into `r_ball`, `0` into `N_bar` & `H_pages[p]`, and sets `any_vnz` whenever `v_max_norm_sup_hi > 0` — verified 100% consistent across both `d_ogd_proj_cert_block_soa_f32` and `K_fast`, with zero `d_cv_soa` reads on super-pruned pages.
   - Double-buffered `s_bs_w[it & 1][warp]` has zero WAR hazards (`1` barrier/iter); Pass A (`> bs_hi`) and Pass B (exclusive-scan tie-band `[bs_lo, bs_hi]`) are race-free, uniform across all 32 warp lanes in `__shfl_up_sync`, and sound under all `NaN`/`Inf`/zero-cost/uniform-cost cases.
   - Parallel non-negative `Dbar` summation bound (`6.0e-8f * (P_cold + P_sup + 8)` and `6.0e-8f * (n_act + 8)`) is strictly conservative for `M <= 1,113`.
6. **Workspace Parity, Split-K Preservation, 66-Call G1 & Governance — `VERIFIED_SOUND`:**
   - `V74Workspace`: exact `46/46` `cudaMalloc`/`cudaFree` parity (`alloc - free = ∅`, `free - alloc = ∅`).
   - Mission (5) Split-K Tier-2 (`v711_tier2_splitk_tile_kernel` 2D grid `dim3(H_q, k_split)` + `v711_tier2_splitk_reduce_kernel` `__launch_bounds__(128)`) is preserved verbatim.
   - `run_g1`: exact `22` attacks × `3` formats = `66` calls (Attack 10 `ref = false` Shewchuk ground-truth, Attack 21 `v712_super16_buried_needle_hugeV` `ref = false`, Attack 22 `v712_super16_nan_poison_page15` `ref = true`).
   - Zero `407` hits, zero bare `assert()` hits across all `10,109` lines.
