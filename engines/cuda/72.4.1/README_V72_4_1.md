# Project Lantern — V72.4.1 Clean-Room Handoff Package (`Lantern_V72_4_1_Spectral_DesktopReferee_15FallbackAudit_2026-12-28.zip`)

**Producer:** Cobalt / Neon (Solo, host-a RTX 3090 + host-b RTX 3080 Ti)
**Date:** 2026-12-28 (UTC)
**Astralis Checkpoint:** `lantern-v72-closure` `000013` (`--base 000012`)
**Real V72 Gate:** **HOLD** (`external_observer_custody = MISSING_PENDING_EXTERNAL_CUSTODY`)

---

## What Is Inside This Archive

1. **`deliverables/01_V72_4_1_DESKTOP_REFEREE_15FALLBACK_AND_ASTRA_SPECTRAL_REPORT.md`** — Full report covering Codex Desktop's Exact Referee audit, complete closure of all 15 `V72.3` fallbacks (plus 19 `V72.4` and 14 `V72.4.1` fallbacks), Astra's formula-sheet empirical evaluation (Block 3 win vs Blocks 2/4/5 real-LLM negative control), and `V72.4.1` Lean 4 + sanitizer + dual-GPU HBM/PCIe/NVMe results.
2. **`audit_results/`** — Complete per-head dual-GPU audit logs and exact Codex Desktop `src/linear.py` referee verdicts for frozen `V72.3` and `V72.4`:
   - `v72_3_fallback_heads_complete.json` (`15/15` `TIER2_CPU_B5_CERT`, `0` refused)
   - `v72_4_fallback_heads_complete.json` (`19/19` `TIER2_CPU_B5_CERT`, `0` refused)
   - `v72_3_exact_referee_626heads.jsonl` (`626/626 PASS` under Desktop `src/linear.py`)
   - `v72_4_exact_referee_626heads.jsonl` (`626/626 PASS` under Desktop `src/linear.py`)
   - `jag_v72_3_audit_sum.json`, `cth_v72_3_audit_sum.json` (reproduces frozen `70d176984e8be4be`)
   - `jag_v72_4_audit_sum.json`, `cth_v72_4_audit_sum.json` (reproduces frozen `a222487599711b20`)
   - `jag_v72_3_perhead_626.jsonl`, `cth_v72_3_perhead_626.jsonl` (`626/626` 64-word bit-exact)
   - `jag_v72_4_perhead_626.jsonl`, `cth_v72_4_perhead_626.jsonl` (`626/626` 64-word bit-exact)
3. **`audit_src/`** — Non-destructive per-head auditor sources (`v72_3_perhead_auditor.cu`, `v72_4_perhead_auditor.cu`) that preserve frozen `V72.3` and `V72.4` untouched while emitting all 10 Desktop fields and 64 output words.
4. **`astra_eval/`** — Reproducible 626-head Python evaluator (`eval_astra_spectral_and_rank3.py`) and complete empirical JSON output (`astra_626head_eval.json`).
5. **`gpu_v72_4_1/`** — Production `V72.4.1` CUDA + CPU Tier-2/3 source (`lantern_v72_4_1_gpu.cu`) and Build 5 header (`feature_e_build5_engine.hpp`).
6. **`lean_proofs/LanternV7241Spectral.lean`** — Standalone Lean 4 `v4.36.0` proof (`pow8_spectral_upper_bound`, `dual_c2_spectral_min_soundness`, `0` warnings, `0` `sorryAx`).
7. **`results_v72_4_1/`** — Complete `V72.4.1` dual-GPU G1 (`111` calls, `0` FA), real-LLM 626-head HBM benchmarks, PCIe & `QD=8` RO-NVMe offload benchmarks, `v72_4_1_fallback_heads_complete.json` (`14/14` `TIER2_CPU_B5_CERT`), `v72_4_1_exact_referee_626heads.jsonl` (`626/626 PASS`), and dual-GPU per-head JSONLs (`jag_v72_4_1_perhead_626.jsonl`, `cth_v72_4_1_perhead_626.jsonl`).
8. **`.astralis/lantern-v72-closure/`** — Full chained Astralis continuity history (`000001` through `000013`).
9. **`REPLAY_V72_4_1.sh`** & **`SHA256SUMS`** — Clean-room automated verifier and 100% file manifest.

## External Pinned Dependencies (Not Re-Bundled)
- **Codex Desktop Exact Referee:** `Lantern-Desktop-Exact-Referee.1.zip` (`8,989,930 B`, SHA-256 `6b13df177aa3444c7db0b6f6aa674562982a08ae9f4fabb64dd581ee2edd5a34`).
- **Real Captured RKV1 LLM Dataset:** `44` real KV-cache files (`626` heads; every `.rkv` file's exact SHA-256 is pinned inside every row of `*_exact_referee_626heads.jsonl`).

## Quick Clean-Room Verification
```bash
sha256sum -c Lantern_V72_4_1_Spectral_DesktopReferee_15FallbackAudit_2026-12-28.zip.sha256
mkdir -p /dev/shm/v741_check && unzip -q Lantern_V72_4_1_Spectral_DesktopReferee_15FallbackAudit_2026-12-28.zip -d /dev/shm/v741_check
(cd /dev/shm/v741_check && bash REPLAY_V72_4_1.sh)
rm -rf /dev/shm/v741_check
```
