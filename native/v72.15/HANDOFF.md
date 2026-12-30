# Project Lantern V72.15 ("GQA-8 HBM Crusher") — Offline Prep & Colab Mission (9)

- **Prepared by:** Cobalt / Neon (Antigravity, solo node-b CPU-only)
- **UTC Timestamp:** `20261229T211403Z`
- **Drive Folder:** `Lantern-V72.15-GQA8-Crusher-Mission9-Prep-20261229T211403Z` (owner-only, `[private address]`)
- **Governance:** `Real V72 = HOLD_OPEN`, `#426 = PAUSED`, `0` quarantined `407` paths, exact `1/10` tolerance.

## 1. Verified Mission (8) L4 Forensic Evidence Driving V72.15
Decoding all `20,460` real `Qwen/Qwen2.5-7B-Instruct` 128K Stage-1 KV-page bitmasks (`L00/L07/L14/L21/L27`):
- **`3,324 / 16,076` Stage-1 KV passes (`-20.68%`, `1,662.0 MiB` @ `B=8`)** were redundant 2x K+V HBM reads caused by `v713_s1`'s 4-head chunking under `gqa=7`!
- **`L27` alone:** `2,029 / 2,940` active KV pages (`69.0%`) had `5-7` active heads -> **`4,969 -> 2,940` passes (`-40.83%`, `1,014.5 MiB` saved @ `B=8`)**!
- **`L07`:** `844 / 1,259` active KV pages (`67.0%`) had `n=1` active head -> direct target of our upgraded `n_act==1` coalesced 128-bit `uint4` `s_v_tile[8][16]`!
- **`dp4a_s0=1` ablation:** Lost `0.88-1.44 ms` on all 4 ablated L4 layers -> V72.15 defaults `dp4a_s0=0` and replaces 38-barrier `v713_s0` with 6-barrier `v715_s0_batched_fma_gqa8_kernel` (`-84.2%` barriers).

## 2. Offline Verification Passed (100%)
- **CUDA Engine (`gpu_v72_15/lantern_v72_15_d128_gpu.cu`):** `1004116 B`, `52` kernels (`+3` V72.15 kernels), `28` G1 attacks (`84` calls), SHA-256 `696e4caa1ae51224e2e214147e56c00425262d58cf123fc644420ec90a20685b`, full mock-CUDA `g++ -std=c++20 -fsyntax-only -Wall` = **`0` errors, `0` warnings**.
- **Lean 4.36 `LanternCore` (`lean_v72_15/`):** **`125 / 125` public flagships** (`119/125` zero-`Classical.choice`, `8` zero-axiom, `8/8` trust gates, `125/125` `#p2m_type_eq` frozen specs, `7/7` negative `GateTests`, `17/17` prior `LanternCore/*.lean` modules 100% byte-identical).
- **Exact-Rational CPU Referee (`math_v72_15/verify_v72_15_cpu.py`):** `100% PASS`, `0` bare Python `assert`s, `CLAIM.json` validated `PASS` (`decision = HOLD` pending live GPU Mission 9).

## 3. What Remains Pending
- Live Colab Mission (9) `nvcc` zero-spill compile (`52/52`), `84/84` G1, `0/0/0` `compute-sanitizer`, and paired `Dense_GQA` vs `V72.14(dp4a_off)` vs `V72.15` latency benchmark.
- Independent crew review by Astra & Codex Desktop + external `nanoda` replay.
