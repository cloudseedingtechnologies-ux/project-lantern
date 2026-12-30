# 07 · Pareto Frontier of Compute Cost vs Debt Reduction & Actual Skipped Pages

## 1. The Architectural Inversion: FP64 (`1/64` Rate) vs Hardware-Outward FP32 (Full Rate)
On consumer Ampere GPUs (`sm_86`, RTX 3090 & RTX 3080 Ti), FP64 runs at `1/64` of FP32/INT32 throughput. This creates **two completely distinct Pareto frontiers** depending on whether intervals are evaluated in outward FP64 or outward FP32:

### A. Hardware-Outward `FP32_RU` Pareto Frontier (Recommended Primary GPU Path — `0` Soundness Violations!)
Measured at `128K_B256_P1024` (`262,144` pages = `33.55M` tokens) on RTX 3090 (RTX 3080 Ti shows identical ordering):

| Pareto Status | Variant | `p50` (µs) | Cost vs `F32_M0` | Energy (`32K`) | Synthetic Debt/`M0` | 32K Real Shadow4 Skip | 32K Real Exact-K Skip |
|---|---|---:|---:|---:|---:|---:|---:|
| **Baseline** | `F32_M0_Orig` | 313.3 | `1.000×` | 109.4 µJ/hd | 1.0000 | 0 (0.00%) | 0 (0.00%) |
| **PARETO #1 (Zero-Cost Knee)** | **`F32_M3_Pure`** | **313.9** | **`1.002×`** | **112.8 µJ/hd** | **0.6914** | 5 (1.19%) | 13 (4.10%) |
| **PARETO #2 (Spiky Sweet Spot)** | **`F32_M4d_RegMed4`** | **485.4** | **`1.549×`** | **169.5 µJ/hd** | **0.6413** | **10 (2.38%)** | **19 (5.99%)** |
| **PARETO #3 (Exact Optimum)** | **`F32_M2a_Bitonic`** | **526.3** | **`1.680×`** | **188.7 µJ/hd** | **0.6402** | **10 (2.38%)** | **20 (6.31%)** |
| *Dominated* | `F32_M4a/b/c` (`S=8/16/32`) | 482.6–484.9 | `1.54×` | — | 0.6438–0.6567 | worse debt at same µs as `RegMed4` | worse debt at same µs |
| *Dominated* | `F32_M2b_Ballot32` | 560.1 | `1.788×` | 221.7 µJ/hd | 0.6402 | identical debt, `6.4%` slower than `F32_M2a_Bitonic` | identical debt |

**Why `F32_M4a/b/c` are strictly dominated by `F32_M4d_RegMed4`:** On Ampere in FP32, `S8`, `S16`, `S32`, and `RegMed4` all execute in `~483–485 µs` (within `0.5%` — all register/HBM latency bound!), yet `RegMed4` uses **all 128 tokens** instead of a subset and gets within `0.17%` of exact `M2_Opt` (capturing `99%–100%` of exact skipped pages!).

### B. Outward `FP64_RU` Frontier (Extreme-Exponent Fallback Path `> 1e35` or `< 1e-35`)
When FP64 outward evaluation is required, the frontier **inverts completely**:
- **Single Dominant Winner:** **`F64_M2b_Ballot32`** (`2,993 µs`, `87.6 Mpg/s`, `debt/M0 = 0.6402`, `772 µJ/hd`) **strictly dominates BOTH `F64_M3_Pure` (`3,165 µs`, worse debt `0.6914`) AND `F64_M2a_Bitonic` (`7,788 µs`, `2.60×` slower!)** because INT32 warp-ballot selection offloads all pivot comparisons off Ampere's `1/64`-rate FP64 pipe!
- `F64_M2a_F32Piv` (`3,039 µs`, `debt/M0 = 0.6402`) is a close runner-up (`1.5%` behind `F64_M2b_Ballot32`).
- `F64_M1_UnwMed` (`7,403 µs`) and `F64_M2a_Bitonic` (`7,788 µs`) are **strictly dominated** on consumer Ampere GPUs.

### C. Adaptive Head-Level Frontier (`M5_HybridCertSkip` vs `M5_PrevReuse`)
- **`M5_HybridCertSkip`** combines `F32_M3_Pure` (`0.19%` cost over `M0`) with Certified-Skip (`B_opt >= (B(a_mean) + H0) / 2`) so exact `M2` runs on only **`0.8%–5.1%` of head-prefix checks** (`94.9%–99.2%` of sorts avoided!) while achieving **`100.0%` of `M2_Opt`'s exact skipped pages (`0` mismatches)**!
  - *Important nuance discovered on silicon:* Computing `skip_lb` adds 2 inward reductions; therefore in `FP32_RU` where `F32_M2a_Bitonic` is already only `+213 µs` (`+0.8 µs/head` at `B=256`, `+2.2 µs` at `B=1`) over `F32_M3_Pure`, running **`M5_HybridCertSkip` as a 2-pass head-level gate (`F32_M3_Pure` first; escalate to `F32_M2a_Bitonic` ONLY on heads failing `M3` whose `B_opt_lb <= slack`)** achieves near-`M0` average cost with exact `M2` skipped-page optimality!
- **`M5_PrevReuse` (Adjacent-Head Pivot Reuse):** Recovers `~55%–85%` of `M2`'s skipped pages on Realistic/AdvSpiky, but drops sharply to `17%–24%` of `M2`'s skipped pages on Flat (`0.87%` vs `5.23%`) because flat pages shift pivot scale across queries; strictly dominated by `F32_M3_Pure` (`0.19%` overhead over `M0` with fresh exact mean!).

## 2. Honest End-to-End ROI (Compute Cost vs Saved K/V Bytes)
- **Device-resident GPU serving (`32K_LC_Realistic`):**
  - `F32_M3_Pure`: costs **`+0.78 µs`** at `B=1` (`+0.002 µs/head` at `B=64`), avoids **`160–416 KiB`** (`0.5–1.4` pages/head ≈ `15–40 µs` NVMe / `0.5 µs` HBM) → **clear positive ROI (`~20×–50×` against NVMe)**.
  - `F32_M4d_RegMed4` / `F32_M2a_Bitonic`: costs **`+2.0–3.0 µs`** at `B=1` (`+0.16–0.20 µs/head` at `B=64`), avoids **`320–640 KiB`** (`1.1–2.2` pages/head = **`2×` more skipped pages than `M3`!**) → **highest net savings on Realistic & AdvSpiky when device-resident!**
- **CPU-fed PCIe offload:** **Negative ROI for `M3` (and `M4d` on Gen3 `node-a`)** — PCIe transfer (`29–52 µs` at `B=1..2`) exceeds CPU AVX2 `FE_UPWARD` compute (`8.4 µs` at `B=1`). Keep `M3` on CPU AVX2 whenever Shadow4 lives on CPU!
- **Short `P=4` wide-interval Shadow4 (`L/U = 0.079`):** **Zero skipped pages (`0` ROI)** — skip C2 automatically when `L_p / U_p < 0.05` or `P <= 4`!
