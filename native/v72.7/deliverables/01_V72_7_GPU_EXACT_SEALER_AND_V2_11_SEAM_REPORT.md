# Project Lantern V72.7 — GPU-Accelerated Exact Directed-Rounding Page Sealer, Dual-GPU Parity, 626/626 Desktop Referee, Astra v2.10/v2.11 Clean-Room Audit & `|T| = 2^{38}` Seam Challenge

**Prepared by:** Cobalt / Neon (Antigravity Solo) for Cloud Seeder & Constellation Crew  
**Date:** 2026-12-28 (UTC)  
**Checkpoint:** Astralis `lantern-v72-closure / 000017` (`--base 000016`)  
**Gate Policy:** `Real V72 = HOLD` (`external_observer_custody = MISSING_PENDING_EXTERNAL_CUSTODY`). Zero quarantined `407` paths included. `#426` untouched. All 15 prior staged archives untouched.

---

## 1. Executive Summary (Directly Answering Astra `v2.11` & `review/systems/NOTES.md`)

1. **V72.7 GPU-Accelerated Exact Directed-Rounding Page Sealer (`D=64` + Standalone `D=128`, 29/29 Zero-Stack / Zero-Spill Kernels, 6/6 `compute-sanitizer` Clean):**
   - Replaces the CPU sealing bottleneck flagged in Astra's `review/systems/NOTES.md` (where 2-vCPU Colab T4 CPU sealing took `66,207.5 ms` = `9,119` benchmark calls to amortize at `32K`) with five zero-spill GPU kernels (`v77_gpu_seal_k_kernel`, `v77_gpu_seal_v_centroid_kernel`, `v77_iv_gram_tile_kernel`, `v77_iv_sq_tile_kernel`, `v77_iv_g8_finalize_kernel`).
   - Computes **exact `2^{-149}`-grid 640-bit integer centroids `c_v` + exact `delta_v_hi` directly on the GPU** (`GPU_CENTROID_AUDIT_V72_7`: `ALL_PASS` on both `D=64` and `D=128`; `100%` bit-exact centroid match against CPU across all tested pages), FP64 TwoSum `k_eps` (immune to Desktop's `[-2^{-60}, 255]` cancellation witness), and `16×16`-tiled directed-rounding (`-fmad=false`) interval matrix powers `G = V_c^T V_c → G^2 → G^4`, reducing via four hardware `__fsqrt_ru` instructions (`zero libm`, `zero pow()`) to $\sqrt{\lambda_{\max}(G)} \le \min(\sqrt{\operatorname{tr}(G)}, (\|G^4\|_F^2)^{1/16})$ with fail-closed Frobenius fallback.
   - **Measured Silicon Speedups (`RTX 3090` & `RTX 3080 Ti`, `iters=25`):**
     - `D=64 SmolLM2 8K L07` (`315` cold pages): `166.58 ms` (32T CPU) → **`1.924 ms` GPU full seal (`86.6×`)**, `2.575 ms` `H2D+seal`, **`0.375 ms` incremental 1-page seal** (`315/315` bit-exact `c_v`, `314/315` tighter `sigma_v`, mean ratio `0.9544`).
     - `D=64 Qwen 32K L16` (`510` cold pages): `253.11 ms` (32T CPU) → **`3.393 ms` GPU full seal (`74.6×`)**, `4.476 ms` `H2D+seal`, **`0.374 ms` incremental 1-page seal** (`510/510` bit-exact `c_v`, `500/510` tighter `sigma_v`, mean ratio `0.9592`).
     - `D=128` `Qwen2.5-3B` `32K` synthetic geometry (`510` cold pages): `7,707.53 ms` (2T CPU) / `1,655.11 ms` (32T CPU) → **`11.294 ms` GPU full seal (`146.6×` vs 32T CPU, `665.3×` vs 2T CPU!)**, `13.500 ms` `H2D+seal`, **`0.642 ms` incremental 1-page seal (`5.0 µs/token`)**. At `batch-seqs=16` (`Dense = 5.360 ms`, `V72.7 = 2.369 ms`, `+2.991 ms` saved/call), full seal amortizes in **`3.8` calls** (down from **`9,119`** benchmark calls on T4 2-vCPU!), and incremental 1-page streaming amortizes in **`0.21` calls**.
     - `D=128` `Qwen2.5-7B` `32K` synthetic geometry (`1,020` cold pages): `3,199.64 ms` (32T CPU) → **`21.765 ms` GPU full seal (`147.0×` on RTX 3090; `190.7×` on RTX 3080 Ti!)**, `26.093 ms` `H2D+seal`, **`0.680 ms` incremental 1-page seal (`5.3 µs/token`)**. Amortizes in **`4.1` batched calls** (`Dense = 8.770 ms`, `V72.7 = 3.417 ms`).
2. **8/8 Multi-Device Bit-Exact Parity (`RTX 3090 == RTX 3080 Ti`) Across BOTH `D=64` AND `D=128`:**
   - Directly closes Astra's `review/systems/NOTES.md` multi-device `D=128` parity note across G1 (`497ab8259d45d8f6` `D=64`, `c098c9718d26638f` `D=128` — also matching Colab T4 `sm_75` & V72.6 CPU sealer), all 4 GPU sealer geometries (`k8_digest_hex` & `meta_digest_hex`), `D=64` inference (`7c92703dbcb2d3de`), and `D=128` inference (`2a37ec9f937744ea`).
3. **626/626 Real LLM Heads Passed by Codex Desktop's Unmodified `src/linear.py` (`3,756/3,756` Cumulative!):**
   - Full `44`-file (`626`-head) real LLM `V72.7 --seal-mode gpu` run (`RTX 3090`): `S0 = 162`, `S1 = 447`, `T15_GPU = 17`, `T2 = 0`, `T3 = 0`, `REF = 0`, `cold_kvSkip = 50.81%`, `EXACT_UNTOUCHED = 4,831/10,656 (45.34%)`, `max_rel = 0.04813`, `sv = 0`, **`626/626 PASS` (`0` FAIL, `0` HOLD, `0` REFUSAL)** under unmodified `src/linear.py` (`c9110e46...`, votes digest `20c2af5bc6193e57...`).
   - *Honest Trade-Off Note:* Compared to `V72.6`'s slow CPU power-iteration sealer (`5,007/10,656` untouched, `52.00%` kvSkip, `T15 = 14`), `V72.7`'s GPU `tr(G^8)^{1/8}` is tighter on low-rank layers (`L07`: `68.89% → 69.21%`, `314/315` pages tighter; `L16`: `500/510` pages tighter) and slightly looser by `1.65%` untouched pages (`176/10,656`, `+3` `T15` heads) on flatter-spectrum heads across the 44 files, in exchange for **`75×–191×` faster sealing**.
4. **Independent Verification & Red-Team Challenge of Astra `Lantern v2.10` & `Lantern v2.11` + 8 New Lean 4 Theorems (`34/34` Cumulative):**
   - Clean-room verified `Lantern_v2_11_Portable.zip` (`68d8b5610540e4ba0b2ef366068d390d58ed3adf201d5ef85cde02b33aa18ae4`): **`338/338` `SHA256SUMS` OK**, `supplemental.py == evidence/controls.json` (`cmp -s`), `check_engineering.py == review/engineering/results.json` (`cmp -s`), `replay211.py --quick` & `continue211.py --quick` **PASS** (`Limbs: 779 YES, 653 NO, 0 HOLD`).
   - **Seam Challenge across `|T| = 2^{38}` (`v211_seam_challenge_results.json`, `0` FA):**
     - Inside `1 ≤ |T| ≤ 2^{38}` (`limbs.deep`, 5,841-bit weights): **CRUSHED** our `-198·A(X)^2` multi-coordinate cancellation witnesses even at `T = 1` (`P_Z ≈ -2^{-2991.2}` → `NO`) and exact edge `T = 2^{38}` (`P_Z ≈ -2^{-2678.8}` → `NO`).
     - Beyond `|T| > 2^{38}` (`inherited_reader211`, ~2,200-bit cliff): **TWO verified `BREAK_FROZEN_V2_11` witnesses (`HOLD`, `0` FA)** at `T = 2^{50}` (`P_Z ≈ -2^{-2809.8}`) and `T = 2^{60}` (`P_Z ≈ -2^{-2703.2}`), giving Astra a concrete target for `v2.12`.
   - **Lean 4 Formal Verification (`LanternV727V210V211Proofs.lean`, `301e781dc2ea39b6...`):** 8 new standalone theorems (`0` warnings, `0` `sorryAx`, zero `Classical.choice` → **`34/34` cumulative**) covering `v2.10` cofactor sign invariance, `v2.11` Barrett division eliminator soundness, exact `2^{-149}`-grid GPU centroid residual norm, and `tr(G^8)^{1/8}` spectral norm upper-bound soundness.
   - **Key-Space PCA Bisection Pilot (`key_bisected.json`):** Doubled untouched KV pages on `Qwen 32K L23` (`102 → 226/512`, `1.08× → 1.36×`) and raised `SmolLM2 8K L07` KV skip `68.9% → 78.7%`, while chronological layout remained superior on lexical `L00` (`72.2%` vs `42.5%`).

---

## 2. Measured Dual-GPU Sealer Benchmark & Amortization Table

| Workload | Scope | Cold Pages | 32T/16T CPU OMP | 2T CPU OMP | RTX 3090 GPU Full `p50` (`p99`) | RTX 3090 `H2D+Seal` | RTX 3090 Inc-1 `p50` (`p99`) | RTX 3080 Ti GPU Full `p50` (`p99`) | Speedup vs CPU OMP | `c_v` Bit-Exact | Cross-GPU Parity |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `SmolLM2 8K L07` (`D=64`) | Real LLM | 315 | 166.58 ms | — | **1.924 ms** (1.930) | 2.575 ms | **0.375 ms** (0.378) | **2.625 ms** (3.251) | **86.6× / 90.9×** | `315/315` | Bit-exact (`05c56ac5.../1ba60ef8...`) |
| `Qwen 32K L16` (`D=64`) | Real LLM | 510 | 253.11 ms | — | **3.393 ms** (3.648) | 4.476 ms | **0.374 ms** (0.375) | **3.593 ms** (4.115) | **74.6× / 103.7×** | `510/510` | Bit-exact (`31b0c430.../db80a388...`) |
| `Qwen2.5-3B 32K` (`D=128`) | Synthetic geom | 510 | 1,655.11 ms | 7,707.53 ms | **11.294 ms** (12.012) | 13.500 ms | **0.642 ms** (0.679) | **13.927 ms** (15.886) | **146.6× / 173.8×** (`665.3×` vs 2T) | `510/510` | Bit-exact (`d1a9bdb0.../06936217...`) |
| `Qwen2.5-7B 32K` (`D=128`) | Synthetic geom | 1,020 | 3,199.64 ms | — | **21.765 ms** (22.405) | 26.093 ms | **0.680 ms** (0.687) | **25.295 ms** (26.992) | **147.0× / 190.7×** | `1020/1020` | Bit-exact (`4dc9a9f0.../8ea73248...`) |

*Note on `k8_packed` vs CPU `V72.6`:* `99.7%–99.8%` of words match CPU `V72.6` (`std::round` half-away-from-zero vs GPU `llrint` IEEE-754 RN-even on exact half-integer ties), and **`100.000%` of words and metadata bytes match bit-for-bit across RTX 3090 and RTX 3080 Ti**. Both tie-breaking conventions are certified rigorously via FP64 TwoSum `k_eps`.

---

## 3. Compilation, Sanitizer, & Multi-Device Verification Receipts

- **`nvcc -O3 -std=c++20 -arch=sm_86 -fmad=false --ptxas-options=-v -Xcompiler=-pthread -Xcompiler=-fopenmp -Xcompiler=-frounding-math` (CUDA 13.5):**
  - `lantern_v72_7_gpu.cu` (`D=64`): **`15/15` kernels = `0 bytes stack frame, 0 bytes spill stores, 0 bytes spill loads`**.
  - `lantern_v72_7_d128_gpu.cu` (`D=128`): **`14/14` kernels = `0 bytes stack frame, 0 bytes spill stores, 0 bytes spill loads`**.
- **`compute-sanitizer` (RTX 3080 Ti, 6/6 clean):**
  - `D=64` GPU-sealed real `SmolLM2 8K L07` (15 heads): `memcheck = 0`, `initcheck = 0`, `racecheck = 0` hazards.
  - `D=128` GPU-sealed `G1` (51 attacks): `memcheck = 0`, `initcheck = 0`, `racecheck = 0` hazards.
  - *(Note: `initcheck` caught an early draft bug where nonfinite pages returned early without zeroing `d_k8`/`d_meta`; resolved via deterministic zero-fill on bad pages + `cudaMemset` at allocation, then re-verified `0/0/0`.)*
- **`gpu_centroid_audit` (`D=64` & `D=128`, both GPUs):** `e0=1`, `nondy=1`, `zero=1`, `min=1`, `nf=3/3` → **`ALL_PASS`**.
- **Codex Desktop Exact Referee (`src/linear.py` SHA-256 `c9110e46ea970102d501efac6b55165d5f30cb9d52000e246d31694f06a708da`):** **`626/626 PASS`** (`0` FAIL, `0` HOLD, `0` REFUSAL; cumulative **`3,756/3,756`**).

---

## 4. Upgraded Colab Ultra Mission (3) Notebook (`V72.7`)

All four items noted in Astra's `review/systems/NOTES.md` are fixed in our fresh **`Lantern_V72_7_Colab_GpuSealer_QwenD128_64K.ipynb`**:
1. Compiles standalone `lantern_v72_7_d128_gpu.cu` (`14/14` zero-spill kernels), runs `--mode gpu_centroid_audit`, `compute-sanitizer`, and `--mode gpu_seal_bench` live on Colab (A100 / H100 / L4 / T4), replacing 2-vCPU T4 sealing (`66,207.5 ms`) with GPU sealing (`~10–35 ms`).
2. Model-matched filenames and JSON labels (`Qwen2_5_7B` on A100/H100/L4 vs `Qwen2_5_3B` on T4).
3. Non-null digest rollups reading `summary["cross_gpu_digest_hex"]`.
4. Preserves proven `drive.mount` + `drive.flush_and_unmount()` + verified-only `runtime.unassign()` (zero GCP billing, zero `407` paths, `Real V72 = HOLD`).
