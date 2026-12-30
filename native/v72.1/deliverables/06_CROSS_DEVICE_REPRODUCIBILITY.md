# 06 · Cross-Device Reproducibility Report (`node-b` RTX 3090 vs `node-a` RTX 3080 Ti)

## 1. Exact Numerical Parity (Zero Disagreements)
The exact same statically linked Ampere `sm_86` CUDA 13.5 binaries (`nvcc V13.5.37 -O3 -std=c++20 -arch=sm_86 -cudart static --fmad=false`) were executed on `node-b` (`RTX 3090`, driver `620.70.10`) and `node-a` (`RTX 3080 Ti`, driver `620.70.06`) against SHA-256-pinned fixtures:

| Cross-Device Comparison | Result | Disagreements |
|---|---|---:|
| `verify_orig` (`14` edge + `176` real + `10,000` random pages + `44` hybrid heads) | **Bit-exact match** | **0** |
| `verify_trueQ_shadow4` (`176` real true-`Q` Shadow4 pages, FP64 & BF16 centroids) | **Bit-exact match** | **0** |
| `verify_trueQ_exactk` (`176` real true-`Q` Exact-K pages, FP64 & BF16 centroids) | **Bit-exact match** | **0** |
| `Track C` (`17` suites × `10` variants × `>20,000` head-prefix checks) | **Bit-exact match** | **0** |
| `Track A_V2` shared seed `20261227` (`180` `(shape, variant)` debt sums) | **Exact match** | **0** |
| `Track A_V2` disjoint seeds (`20261227..29` on 3090 vs `9990001..03` on 3080 Ti) | `0` soundness violations; `0` `F32 < Opt` bounds | **0** |
| `compute-sanitizer --tool memcheck` | Clean on BOTH GPUs | **0 errors** |
| Host CPU AVX2 `FE_UPWARD` (i9-14900K vs i7-12700K) against TwoSum reference | Exact parity on BOTH CPUs | **0 mismatches** |

## 2. Performance & Architectural Differences Across the Two Workstations
1. **Pareto Ranking Invariance:** The device-resident Pareto frontier (`F32_M3_Pure` -> `F32_M4d_RegMed4` -> `F32_M2a_Bitonic` in outward FP32; `F64_M2b_Ballot32` in FP64) is **100% identical on both RTX 3090 and RTX 3080 Ti** — the winning algorithm does *not* change between GPUs.
2. **HBM Bandwidth vs Boost Clock:**
   - On pure HBM2e-bandwidth-bound `128K_B256` `F32_M0`/`F32_M3_Pure`, RTX 3090 (`936 GB/s` spec) leads RTX 3080 Ti (`912 GB/s` spec) by `+2.4%–2.6%` (`313.9 µs` / `865.9 GB/s` vs `321.5 µs` / `845.5 GB/s`), and RTX 3090's 24 GiB VRAM cleanly runs `256K_B256` (`524,288` pages = `67.1M` tokens in `623.6 µs`).
   - On steady-state `32K_B64` energy loops and FP64 compute-bound kernels, `node-a`'s RTX 3080 Ti (higher `2,160 MHz` max SM boost & `370 W` board limit vs `2,100 MHz` / `350 W`) runs **`2%–5%` faster and `0.6%–10.7%` lower energy/head** (`112.13` vs `112.78 µJ/hd` on `F32_M3_Pure`, `162.71` vs `169.46 µJ/hd` on `F32_M4d_RegMed4`, `641.1` vs `717.9 µJ/hd` on `F64_M3_Pure`).
3. **PCIe Link Speed Flips the CPU-Fed E2E Crossover for `M4d_RegMed4`:**
   - `node-b` sustains `~18.6 GB/s` pinned H2D (`220 µs` for `B=16` FP32), so `GPU_F32_E2E` beats 8T CPU AVX2 on `M4d_RegMed4` starting at **`B = 1`** (`46.0` vs `47.8 µs`) and at `B = 64` (`905.9` vs `1,073.9 µs`).
   - `node-a` sustains `~11.9 GB/s` pinned H2D (`345 µs` for `B=16` FP32), so on `node-a` **i7-12700K 8T AVX2 beats `GPU_F32_E2E` on `M0`, `M3_Pure`, AND `M4d_RegMed4` across all `B = 1..256`** (`5,189 µs` vs `5,565 µs` at `B = 256`), leaving `GPU_F32_E2E` ahead only for `M2_ExactOpt` (`5,604 µs` vs `11,293 µs`, `2.02×` faster)!
   - **Device-resident conclusion is identical on both hosts:** When `[l_i, u_i]` already lives on GPU, `GPU_DEV_F32` dominates CPU AVX2 across all `B = 1..256` on both machines.
