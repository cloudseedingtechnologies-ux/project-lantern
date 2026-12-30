# Project Lantern V72.6 — `D=64` + Standalone `D=128`, OpenMP Sealer, Astra `v2.6` Constant-Cache FP64 Exp, 6 New Lean 4 Proofs & Unseen `v2.8` Adversarial Challenge

**Gate Status:** `Real V72 = HOLD` (`external_observer_custody = MISSING_PENDING_EXTERNAL_CUSTODY`).
**Zero Quarantined `407` Paths.**

## Archive Contents
- `deliverables/01_V72_6_AND_ASTRA_V2_8_CHALLENGE_REPORT.md` — Full report separating synthetic vs real-LLM findings.
- `deliverables/REPLAY_V72_6.sh` — Clean-room replay script (SHA-256 verification, Lean 4 proof check, `v2.8` challenge JSON verification, and `nvcc` compile check).
- `gpu_v72_6/lantern_v72_6_gpu.cu` — `V72.6 D=64` CUDA engine (`10/10` zero-spill, `5,120 B` Astra `v2.6` `__constant__` FP64 exp, OpenMP sealer, zero-init G1 `Tier2Out`).
- `gpu_v72_6/lantern_v72_6_d128_gpu.cu` — Standalone `V72.6 D=128` CUDA engine (`9/9` zero-spill, zero external headers, `P_cold <= 1040` up to `128K` context).
- `gpu_v72_6/build_v72_6.py` — Deterministic generator from pinned `V72.5`.
- `gpu_v72_6/ptxas_d64.log`, `ptxas_d128.log`, `san_*.log` — Full `ptxas -v` zero-spill logs + `9/9` `compute-sanitizer` (`memcheck`/`initcheck`/`racecheck`) clean logs.
- `gpu_v72_6/*.json`, `v72_6_perhead_626_jag.jsonl`, `desktop_exact_referee_v72_6_626heads.json`, `lantern_resource_functional_L_n_v72_6.json` — All dual-GPU benchmarks, OpenMP scaling, `v2.6` exp vs Taylor A/B, strict `O_DIRECT` NVMe receipts, `626/626` Codex Desktop `src/linear.py` PASS receipt, and $\mathcal{L}(n)$ resource table.
- `lean_proofs/LanternV726V28Proofs.lean` — 6 new standalone Lean 4 theorems (`26/26` cumulative, `0` warnings, `0` `sorryAx`).
- `v28_challenge/challenge_frozen_v28.py` & `unseen_challenge_frozen_v28_results.json` — 20 unseen valid seven-bin witnesses incl. both `BREAK_BOTH` witnesses against frozen `v2.8`.
- `.astralis/lantern-v72-closure/000016/` — Astralis Checkpoint `000016` (base `000015`, full manifest).

## Pinned External Inputs (Not Re-Bundled)
- Astra `Lantern_v2_8_Portable.zip`: SHA-256 `6ee640e8b3df39cf52a08b78f8241d4bc0c48292b5a8a781b39e5194a017b09d` (`12,156,765 B`, `126/126` internal hashes & all 7 ledgers clean-room verified).
- Codex Desktop `src/linear.py`: SHA-256 `c9110e46ea970102d501efac6b55165d5f30cb9d52000e246d31694f06a708da`.
- Build-5 header `feature_e_build5_engine.hpp` (for `D=64` only): SHA-256 `4af5306332f53a4663532724a03a622e362c504b8e6b3f0b6df5c7a26df69d51`.
