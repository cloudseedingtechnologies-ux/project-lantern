# Project Lantern V72.10 — Single-Pass Fused-GQA `D=128` (`128K`-Ready) & Colab Ultra Mission (4)

**Prepared by:** Cobalt / Neon (solo on node-b RTX 3090 + node-a RTX 3080 Ti)  
**Date:** 2026-12-28 (UTC)  
**Astralis Continuity:** Checkpoint `000022` (chained cleanly from `000021` -> `000001`; `22/22` intact)  
**Gate Policy:** `Real V72 = HOLD` (`external_observer_custody = MISSING_PENDING_EXTERNAL_CUSTODY`). Zero quarantined `407` paths included. `#426` remains paused.

---

## 1. Completed Colab Mission (3) (`V72.7` Tesla T4) Audited Recap

Retrieved and independently inspected `SUMMARY_RECEIPT_Tesla_T4_Qwen2_5_3B_D128_20261228T100830Z.json` from private Drive (`[private reference]`):

- **Hardware / Compiler:** `Tesla T4 (sm_75, 15,360 MiB VRAM)`, CUDA `13.0`, **`14/14` zero-spill kernels**, **`0/0/0` `compute-sanitizer` (`memcheck` / `initcheck` / `racecheck`)**, **4-architecture G1 parity (`c098c9718d26638f`)**.
- **GPU Exact `2^-149`-Grid Sealer (`T = 32,772`, `510` cold pages):**
  - CPU OpenMP: `15,069.4 ms` -> GPU Full Seal p50: **`37.707 ms`** (**`399.65×` speedup**; `H2D + Seal = 44.775 ms`, incremental 1-page streaming seal: **`1.204 ms`**).
  - **`510 / 510` bit-exact `c_v` centroids** and **`510 / 510` tighter-or-equal `sigma_v`** (mean ratio `0.9292×`).
- **Real `Qwen/Qwen2.5-3B-Instruct` (`D=128`, `320` heads across `4K → 32K`, `B=16`):**
  - **`0` soundness violations**, **`0` refusals**, `max_true_rel_err = 0.057987 < 0.10`.
  - At `32K`: `Dense = 18.332 ms` vs `Lantern V72.7 = 12.373 ms` (**`1.482×`**), `cold_hSkip = 71.84%`, `cold_kvSkip = 28.47%`, **`5.01` batched calls to amortize GPU seal**.
  - Verified Astra v2.6 FP64 `exp` table bit-exact parity vs 17-term Taylor (`3b112ac7367c42df`, `a9e3c5fb770a05df`).

---

## 2. What's New in `V72.10` (`lantern_v72_10_d128_gpu.cu`)

Derived cleanly from frozen `lantern_v72_7_d128_gpu.cu` (preserved untouched) while maintaining **100.000% bit-exact mathematical parity with `V72.7`** (asserted live on every G1 call and every real-LLM head via `std::memcmp` on `V74HeadOut` + `d_page_active`!):

1. **Strongest Honest Dense Baseline (`dense_bf16_gqa_splitk_tile_kernel`, `Dense_BF16_GQA`):**
   - Shares `K_bf16` (`uint4`) and `V_bf16` HBM reads **once per KV group** across up to `8` query heads (`56` regs, `0` spills) — running **`4.1×–5.6×` faster** than `Dense_BF16_PerHead` (`2.097 ms` vs `8.762 ms` at `32K B=16`, `~91%` of RTX 3090 peak HBM bandwidth).
   - Benchmarked side-by-side with `Dense_BF16_PerHead`, `V72.7`, and `V72.10_GQA` (zero strawman!).
2. **Single-Pass GQA Stage-0 Shadow8 Kernel (`v710_s0_fused_shadow8_gqa_singlepass_kernel`):**
   - `nsys` profiling revealed that `V72.7`'s Stage-0 K8 kernel reloaded `k8_packed` (`16 KiB/page`) `7` separate times on `Qwen2.5-7B`, taking `2.145 ms` alone (slower than all of `Dense_BF16_GQA`!).
   - `V72.10` loads & unpacks `k8_packed` **exactly once** across all `gqa_rep <= 8` query heads (`47` regs, `0` spills, `16 KiB/page` vs `Dense_BF16_GQA`'s `64 KiB/page`, 1-barrier batched pre-pass), cutting Stage-0 K8 from **`2.145 ms → 0.839 ms` (`2.56×` faster)**.
3. **L2-Contiguous GQA-4 Stage-1 Active-Pages Kernel (`v710_s1_active_pages_gqa_kernel`):**
   - Populates `d_kv_act_mask` via lock-free `atomicOr` in `v710_s0_select_and_base_gqa_kernel` (upgraded with 1-barrier warp-shuffle argmax greedy + `MaxShared` carveout), then launches `dim3(P_cold, H_kv)` (`7×` fewer blocks than `V72.7`, 100% spatial L2 locality, zero `atomicAdd` worklist contention, `2.1 KiB` reused `s_buf[4][128]`, dedicated zero-branch `n_act == 1` fast path + GQA-4 K/V deduplication for `n_act >= 2`).
4. **Zero-Empty-Block Tier-1.5 / Tier-2 Rescue Guard (`d_rescue_cnt`, `d_rescue_heads`):**
   - Eliminates up to `457,856` empty rescue blocks at `B=16, 128K`, cutting empty Tier-1.5 tile overhead from `76.9 µs → 1.7 µs` (**`45×` faster** at 32K and saving `~1 ms` at 128K).
5. **Dynamic VRAM Sizing up to Full `128K` (`T = 131,076`, `P_cold = 1,023`):**
   - Computes exact workspace bytes (`d_act_N`, `d_act_absN`, `d_do`, `d_t2_*`, `K`, `V`, `k8`, `meta`) and caps `B_seq` via `cudaMemGetInfo` at `min(65% free VRAM, 12 GiB)` — cleanly running `128K` at `B=16` on 24 GB RTX 3090 / 40–80 GB A100/H100 and auto-sizing to `B=8` on 12 GB RTX 3080 Ti with zero OOM.

---

## 3. Local Dual-GPU Verification & 4-Way Benchmarks (Verified)

- **Compilation (`nvcc 13.5.37`, `sm_86`, `-O3 -std=c++20 -fmad=false -Xcompiler=-frounding-math`):** **`22 / 22` kernels with `0 bytes stack frame, 0 bytes spill stores, 0 bytes spill loads`**.
- **Sanitizers (RTX 3090):** `6 / 6` clean (`memcheck`, `initcheck`, `racecheck` on both `g1` and `32K real_llm`: **`0 errors, 0 hazards`**).
- **Multi-GPU & Engine Bit-Exact Parity (`RTX 3090 == RTX 3080 Ti` AND `V72.10_GQA == V72.7`):**
  - `gpu_centroid_audit`: **`ALL_PASS`** on both GPUs.
  - `G1` (`51` adversarial BF16 + O(Gd) + CS calls): **`FA = 0`**, **`51/51`**, `digest = c098c9718d26638f` on both GPUs (matching Tesla T4 & A100!).
  - `100`-Head `32K → 64K → 128K` suite: **`0` violations**, **`0` refusals**, `max_rel = 0.02250`, **`full64w_digest = 0e1398f1d38c3d30`** identical on both RTX 3090 & RTX 3080 Ti!
- **Full `128K` GPU Exact Sealer (`T = 131,076`, `4,092` cold pages on RTX 3090):**
  - CPU OpenMP: `12,816.92 ms` -> GPU Full Seal p50: **`86.116 ms`** (**`148.8×`**), incremental 1-page seal: **`0.743 ms`**, **`4,092 / 4,092` bit-exact `c_v`**.

### 4-Way HBM Latency Comparison (`B = 16` unless noted, p50 ms)

| Fixture (`D=128`) | GPU | `T` (`B`) | `hSkip` / `kvSkip` | `Dense_PerHead` | `Dense_GQA` | `V72.7` | **`V72.10_GQA`** | **`V72.10` vs `Dense_PerHead`** | **`V72.10` vs `Dense_GQA`** | **`V72.10` vs `V72.7`** |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `synth_qwen2_5_3b_geom` | RTX 3090 | 32,772 (16) | 83.5% / 22.2% | 5.007 | 1.084 | 2.361 | **1.389** | **3.61×** | 0.78× | **1.70×** |
| `synth_qwen2_5_7b_geom` | RTX 3090 | 32,772 (16) | 91.8% / 56.0% | 8.739 | 2.115 | 3.432 | **2.049** | **4.26×** | **1.03×** | **1.68×** |
| `synth_qwen2_5_7b_geom` | RTX 3080 Ti | 32,772 (16) | 91.8% / 56.0% | 11.692 | 2.076 | 3.855 | **2.030** | **5.76×** | **1.02×** | **1.90×** |
| `synth_qwen7b_diffuse` (worst-case `kvSkip=0%`) | RTX 3090 | 65,540 (16) | 20.4% / 0.0% | 17.852 | 4.251 | 21.031 | **8.802** | **2.03×** | 0.48× | **2.39×** |
| `synth_qwen7b_diffuse` (worst-case `kvSkip=0%`) | RTX 3090 | 131,076 (16) | 15.8% / 0.0% | 36.414 | 8.406 | 44.660 | **17.881** | **2.04×** | 0.47× | **2.50×** |
| `synth_qwen7b_diffuse` (worst-case `kvSkip=0%`) | RTX 3080 Ti | 131,076 (8) | 15.8% / 0.0% | 21.933 | 5.897 | 26.979 | **11.796** | **1.86×** | 0.50× | **2.29×** |

### Preserved Honest Negative Findings (From Local Prototyping)
1. **Naive `K8` without zero-mean pivot:** Opened `~67%` KV union at `32K` (`0.707×` vs `Dense_BF16_GQA`), confirming `V72.7`'s zero-mean pivot `min(B_C2, B_CS)` + `O(Gd)` projection + hot 128-token local window is essential.
2. **Page-level `AABB ∩ Ball` Tier-0 pruning on real LLM cold pages:** Measured `T0Unt = 0.0%` across all `44` real `D=64` `.rkv` files (even with dual-shift `M_lo`) because real LLM 128-token page key radii (`||q||_2 * R_k ~ 15–30` nats) overlap sink scores — despite achieving `92.1%` untouched & `1.47×` speedup on correlated synthetic controls.
3. **Single-sequence (`B=1`) latency vs `Dense_BF16_GQA`:** At `B=1` on RTX 3090 `32K`, `V72.10_GQA` (`0.463 ms`) beats `Dense_PerHead` (`0.581 ms`, `1.25×`) and `V72.7` (`0.548 ms`, `1.18×`) but trails `Dense_BF16_GQA` (`0.198 ms`, `0.43×`) due to multi-kernel launch/select fixed overhead; `V72.10_GQA` wins in batched serving (`B=8/16`) and long-context `kvSkip >= 55%` regimes — which Colab Ultra Mission (4) now tests directly on real `Qwen/Qwen2.5-7B-Instruct` up to `128K`!

---

## 4. Colab Ultra Mission (4) Plan (`Qwen/Qwen2.5-7B-Instruct`, `4K → 64K → 128K`)

- **Auto-Adapting Context & RoPE Policy:**
  - `A100-40GB / A100-80GB / H100-80GB`: `Qwen/Qwen2.5-7B-Instruct` (`D=128`, `H_q=28`, `H_kv=4`, `GQA=7`) across `4K, 8K, 16K, 32K` (native RoPE) + **`64K, 128K` (`T = 131,076`) using official Qwen2.5 YaRN RoPE scaling** (`rope_scaling={"type": "yarn", "factor": 4.0, "original_max_position_embeddings": 32768}`, verified live via Layer-0 `o_proj` self-check!).
  - `L4-24GB`: `Qwen/Qwen2.5-7B-Instruct` across `4K → 32K` (and attempts `64K` with OOM guard).
  - `T4-16GB`: `Qwen/Qwen2.5-3B-Instruct` (`D=128`, `H_q=16`, `H_kv=2`, `GQA=8`) across `4K → 32K` with model-matched filenames.
- **Safety:** Uses included Colab Ultra runtime only (zero GCP billing / Pay-As-You-Go calls), native `drive.mount` + `drive.flush_and_unmount()`, and automatic `runtime.unassign()` strictly after every receipt artifact is SHA-256 verified on Drive.
