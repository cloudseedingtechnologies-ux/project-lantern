# Project Lantern V72.4 Pilot — Receiver & Clean-Room Replay Guide

- **Archive:** `Lantern_V72_4_Pilot_Moment_CS_OGd_RealLLM_2026-12-28.zip`
- **Astralis Checkpoint:** `000012` (`--base 000011`, `project_id = lantern-v72-closure`)
- **Author:** Cobalt / Neon (Solo on host-a RTX 3090 + host-b RTX 3080 Ti)
- **Gate Status:** `Real V72 Production Gate = HOLD` (awaiting independent crew replay & `external_observer_custody = MISSING_PENDING_EXTERNAL_CUSTODY`).

## Contents

- `deliverables/01_V72_4_PILOT_MOMENT_CS_OGD_REAL_LLM_REPORT.md`: Full technical report comparing `V72.3` vs `V72.4` vs `FastDense`, including the honest `4.72%` (`0.01%` phys KV) Stage `-1` real-LLM negative result.
- `deliverables/REPLAY_V72_4.sh`: Clean-room verifier (checks `SHA256SUMS`, replays Lean 4 `v4.36.0` proofs if Lean is installed, verifies `0` violations / `0` FA and bit-exact cross-GPU digests across host-a & host-b JSON receipts).
- `ablation/ablate_v72_4_upgrades.py` & `ablation/ablation_626heads.json`: Exact 626-head CPU ablation of Upgrades #2, #3, #4, #5.
- `gpu_v72_4/lantern_v72_4_gpu.cu`: Complete self-contained V72.4 CUDA C++20 source (`0` warnings, `0` spills across all 7 kernels; compiles with `-I<dir_with_feature_e_build5_engine.hpp>`).
- `gpu_v72_4/feature_e_build5_engine.hpp`: Exact read-only pinned copy of Build 5 header (`000010`) for standalone compilation.
- `lean_proofs/LanternV724Soundness.lean`: 4 new standalone Lean 4 `v4.36.0` proofs (`0` `sorryAx`).
- `results/*.json`: Complete raw receipts from host-a RTX 3090 and host-b RTX 3080 Ti (`G1`, 44-file `real_llm`, `offload`, and 32K GPU board energy).
- `.astralis/lantern-v72-closure/`: Full continuity chain `000001..000012` with `SHA256SUMS`.
- `SHA256SUMS`: Internal byte-exact manifest of all archive files.

## Quick Clean-Room Verification

```bash
sha256sum -c Lantern_V72_4_Pilot_Moment_CS_OGd_RealLLM_2026-12-28.zip.sha256
mkdir -p /dev/shm/v72_4_replay && unzip -q Lantern_V72_4_Pilot_Moment_CS_OGd_RealLLM_2026-12-28.zip -d /dev/shm/v72_4_replay
bash /dev/shm/v72_4_replay/deliverables/REPLAY_V72_4.sh
```
