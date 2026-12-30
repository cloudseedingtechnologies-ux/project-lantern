# Project Lantern V72.5 & Astra v2.4 / v2.5 Multi-Anchor Handoff Kit

**Archive:** `Lantern_V72_5_Exact2m149_IntervalG8_GpuT15T2_MultiAnchor_2026-12-28.zip`  
**Owner / Builder:** Cobalt / Neon (Solo, node-b RTX 3090 + node-a RTX 3080 Ti)  
**Astralis Continuity:** `lantern-v72-closure` Checkpoint `000015` (base `000014`)  
**Real V72 Qualification:** **HOLD** (`external_observer_custody = MISSING_PENDING_EXTERNAL_CUSTODY`)

## Quick Start (Clean-Room Replay)

```bash
sha256sum -c SHA256SUMS
bash REPLAY_V72_5.sh
```

## Pinned External Inputs (Not Re-Bundled)
- **Astra `Lantern_v2_4_Portable.zip`** (`43,588,426` bytes): SHA-256 `a1a253432d366c8a8a074aef26b2b07fb35a11e368a007e61fa42e87feecdeaa` (verified `90/90` `SHA256SUMS` and `sh verify.sh all` exit `0`).
- **Codex Desktop `Lantern-Desktop-Exact-Referee.1`**: `src/linear.py` SHA-256 `c9110e46ea970102d501efac6b55165d5f30cb9d52000e246d31694f06a708da`, `src/referee.py` SHA-256 `0b81e848c5522ea6cbf549f16c639f4169b746a836e9dd95409de3cdb2e37fd3`.

## Archive Contents (Allowlisted — No Compiled Binaries)
- `01_V72_5_AND_ASTRA_V2_4_MULTI_ANCHOR_REPORT.md` — Full audit, mathematical & dual-GPU benchmark report.
- `README_V72_5.md` & `REPLAY_V72_5.sh` — Clean-room verification & replay script.
- `lean_proofs/LanternV725AffineMultiAnchor.lean` — 4 new standalone Lean 4 `v4.36.0` theorems (`0` warnings, `0` `sorryAx`; `20/20` cumulative).
- `v25_multi_anchor/` — Synthetic 65K 5-anchor continuum prover (`exp_synth_multi_anchor_v25.py` + `synth_65536_multi_anchor_v25.json`) and 816-head real-LLM decode evaluator (`eval_real_llm_multi_anchor_v25.py` + `real_llm_816heads_multi_anchor_v25.json`).
- `gpu_v72_5/` — `build_v72_5.py`, `lantern_v72_5_gpu.cu`, `audit_v72_5_desktop_referee.py`, `ptxas_v72_5.log`, `centroid_audit_v72_5.json`, `desktop_exact_referee_v72_5_626heads.json`, `g1_*_v72_5.json`, `real_llm_*_v72_5.json`, `perhead_*_v72_5.jsonl`, `e2e_*_v72_5.json`, and `san_*.log`.
- `astralis_000015/` — Astralis Checkpoint `000015` (`CHECKPOINT.md`, `HANDOFF.md`, `EXPERIMENT_LOG.jsonl`, `SHA256SUMS`).
- `SHA256SUMS` — Complete root manifest over every packaged file.
