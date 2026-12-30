# 01 · Executive Summary — Project Lantern V72.1: The Zero-Mean GPU Expedition (`Feature C2 / M5b`)

- **Date / Author:** 2026-12-27 · Cobalt / Neon (SOLO, bounded staggered dual-GPU run on `node-b` RTX 3090 + `node-a` RTX 3080 Ti; total GPU runtime `< 5 min`; peak temps `65.9°C` / `59.8°C`; zero system changes, zero live NVMe saturation, zero external uploads)
- **Status:** **Real V72 qualification remains `HOLD`** · **Carbon W142 Tier 1B Q112 (`407`) remains `QUARANTINED` outside trusted V72.1 certification**

## Answer to the Central Question
> *Can the zero-mean omitted-page bound (`Feature C2 / M5b`) deliver a meaningful improvement in actual certified attention efficiency after accounting for the cost of computing the bound itself?*

**Yes — conditionally, and with three crisp architectural caveats established on real silicon:**

1. **Honest Self-Correction on Real SmolLM2 (`Q` Scaling):** Checkpoint `000002` accidentally divided `verify_v71`'s already-pre-scaled `Q` by `8`, inflating Shadow4 `median(L/U)` to `0.728` (`-57.1%` debt). On **true pre-scaled `Q` (`Q @ K^T`)**, Shadow4's 4-bit key intervals are much wider (`median L/U = 0.079` on archived `P=4` heads, `0.137` on 32K `Realistic`, `0.607` on 32K `Flat`), which imposes an irreducible interval-width floor $H_0 = \frac{r}{2}\sum(u_i - l_i)$. Consequently:
   - On short `P=4` Shadow4 heads (`176` real pages), C2 cuts radius debt by only **`3.88%`** and skips **`0` pages**.
   - On **32K long-context SmolLM2-derived heads (`P=256`, `9` heads)**, C2 cuts radius debt by **`17.2%` (`Shadow4`) / `30.0%` (`Exact-K`)** on `Realistic`, **`17.2% / 30.1%`** on `AdvSpiky`, and **`63.4% / 78.0%`** on `Flat`, skipping **`1.25%–2.93%` (`Shadow4`)** and **`2.50%–6.31%` (`Exact-K`)** of K-promoted pages (`320 KiB–3.38 MiB` avoided across 9 heads, `0` false certifications).
2. **Hardware-Outward `FP32_RU` Makes Astra's No-Sort `M3` Literally Free (`0.0%–0.19%` Overhead) & Accelerates Exact Median `14.8×`:** Consumer Ampere GPUs (`sm_86`) run FP64 at `1/64` rate (`~556 GFLOP/s`), making naive FP64 bitonic median (`F64_M2a_Bitonic`) compute-bound at `7,788 µs` (`70 GB/s`) for `262,144` pages (`128K B=256`). Moving outward interval bounds to **Ampere hardware round-to-`+∞` FP32 (`__fadd_ru`, `__fsub_ru`, `__fmul_ru`, `1 KiB/page`, `0` soundness violations across `>4M` pages)** breaks open the HBM2e roofline on BOTH GPUs:
   - **`F32_M3_Pure` (Astra no-sort weighted mean):** **`313.9 µs`** vs `313.3 µs` for `F32_M0_Orig` on RTX 3090 (**`865.9 GB/s`**, **`0.19%` overhead**, **`112.8 µJ/head`**, **`2.76M` 32K heads/s**) — and **`321.5 µs` vs `321.5 µs` (`0.00%` overhead!)** on RTX 3080 Ti!
   - **`F32_M4d_RegMed4` (Cobalt 32 lane-medians of 4, 0 smem, 40 regs):** **`485.4 µs`** (`540 Mpg/s`, `169.5 µJ/head`), recovering **`99%–100%`** of exact median skipped pages (`1.5×–2.2×` more skipped pages than `M3` on spiky/realistic 32K workloads!).
   - **`F32_M2a_Bitonic` (Exact weighted median in full-rate FP32, 0 smem, 40 regs):** **`526.3 µs`** (`498 Mpg/s`, `188.7 µJ/head` — **`14.8×` faster** and **`9.3×` lower energy** than `F64_M2a_Bitonic`!).
   - *(In FP64 mode, Cobalt's INT32-key **`F64_M2b_Ballot32`** wins outright at `2,993 µs`, **`2.60×` faster** than `F64_M2a_Bitonic` and even faster than `F64_M3_Pure` at `3,165 µs`!)*
3. **Device-Resident vs CPU-Fed Crossover & Certified-Skip Hybrid (`M5`):**
   - **Device-resident (Shadow4 on GPU):** `GPU_DEV_F32` dominates CPU AVX2 at **every batch size `B = 1..256`** (`3.85–6.04 µs` at `B = 1`, `11×–72×` faster at `B = 64..256`), giving **`~20×–50×` ROI** against avoided K/V I/O!
   - **CPU-fed over PCIe:** Transfer overhead (`29–52 µs` at `B = 1..2`) means **`CPU_1T/8T AVX2 FE_UPWARD`** beats GPU E2E for `M0` and `M3_Pure` at **every `B = 1..256`** (`8.4 µs` vs `45.9 µs` at `B = 1` on i9-14900K!), while GPU E2E wins only for exact `M2` (`37.5 µs` vs `132.5 µs` at `B = 1`).
   - **Cobalt's `M5_HybridCertSkip`** (using our proved lower bound $B_{\text{opt}} \ge \frac{1}{2}(B(a_{\text{mean}}) + H_0)$) avoids **`94.9%–99.2%` of all sorts** across all 17 true-`Q` suites while matching exact `M2` certification **`100.0%` (`0` mismatches)**!

## Key Arithmetic & Verification Outcomes
- **100% Bit-Exact Cross-GPU Reproducibility:** RTX 3090 and RTX 3080 Ti agreed bit-for-bit (`0` mismatches across all 17 certification suites, `176` real pages, `10,000` random pages, and `180` shared Track A rows), with **`0` `compute-sanitizer` errors** on both GPUs and **`5,000/5,000` exact rational + `20/20` C++23 (`-O0 == -O3`) passes**.
- **Carbon W142 Follow-Up Confirmed + Self-Audit Catch:** Confirmed Astra's `407:876` `kUnderflowTail == 0.0` bug and `T = 544 / 132` router failures on unmodified Carbon `408`; honest self-audit also caught that **Cobalt's own unmodified V72** wrongly accepts `underflow_752_T544` (`K[1,0]=-752, V[1,0]=2^120`) on the active hot sink (logged in Deliverable `08` for Feature E closure!).
