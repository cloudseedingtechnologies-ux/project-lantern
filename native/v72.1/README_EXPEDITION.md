# Project Lantern V72.1 — Zero-Mean GPU Expedition Evidence Archive (`2026-12-27`, Checkpoint `000003`)

Portable, self-contained evidence archive for Cobalt / Neon's SOLO staggered dual-GPU expedition on `node-b` (`RTX 3090`, `sm_86`) and `node-a` (`RTX 3080 Ti`, `sm_86`). Zero third-party upstream archives or compiled binaries are duplicated here.

## Directory Map (All 11 Morning Deliverables)
- `deliverables/01_EXECUTIVE_SUMMARY.md` — One-page executive summary
- `deliverables/02_MATH_DERIVATION_AND_LIMITATIONS.md` — Proofs, strengthened 2-approx, Certified-Skip bound, outward FP32 proof & limitations
- `src/` — Deliverable 03: Original CUDA (`c2_kernels.cuh`, `c2_kernels_f32.cuh`, `c2_gpu_verify.cu`, `c2_gpu_bench.cu`, `c2_gpu_bench_v2.cu`), CPU outward C++23 (`c2_cpu_reference.hpp`, `test_c2_correctness_cpu.cpp`), exact rational oracle (`exact_rational_oracle.py`), fixture exporter (`export_real_fixtures.py`), and Cobalt V72 self-audit driver (`test_cobalt_v72_on_astra_witnesses.cpp`)
- `deliverables/04_NUMERICAL_VERIFICATION_REPORT.md` — Exact rational, CPU `-O0 == -O3`, AVX2, dual-GPU & `compute-sanitizer` verification ledger
- `deliverables/05_PER_GPU_BENCHMARK_TABLES.md` — Separate RTX 3090 and RTX 3080 Ti benchmark, crossover, certification & energy tables
- `deliverables/06_CROSS_DEVICE_REPRODUCIBILITY.md` — Cross-GPU bit-exact parity & architectural delta analysis
- `deliverables/07_PARETO_FRONTIER_ANALYSIS.md` — FP64 vs FP32_RU Pareto frontier & ROI vs avoided K/V bytes
- `deliverables/08_DISCOVERED_COUNTEREXAMPLES.md` — Carbon W142 post-seal bugs, Cobalt V72 `underflow_752_T544` self-audit catch, `Q/8` self-correction & C2 sharpness counterexamples
- `deliverables/09_V72_1_INTEGRATION_ORDER.md` — Decision-gated Stage 1–4 V72.1 roadmap
- `receipts/` — Complete raw JSON receipts from both workstations + PTXAS zero-spill compiler logs
- `.astralis/lantern-v72-closure/{000001,000002,000003}/` — Complete verified Astralis continuity history
- `REPLAY_EXPEDITION.sh` & `SHA256SUMS` — Non-destructive integrity, exact-rational, C++23 `-O0 == -O3`, and receipt invariant replay script

## Replay (CPU-Only, Non-Destructive)
```bash
sh REPLAY_EXPEDITION.sh
```
To rebuild and replay the CUDA binaries on any Ampere (`sm_86`) GPU with `nvcc`:
```bash
nvcc -O3 -std=c++20 -arch=sm_86 -cudart static --fmad=false -Isrc src/c2_gpu_verify.cu -o c2_gpu_verify
nvcc -O3 -std=c++20 -arch=sm_86 -cudart static --fmad=false -Xcompiler "-pthread -mavx2 -frounding-math" -Isrc src/c2_gpu_bench_v2.cu -o c2_gpu_bench_v2
```
