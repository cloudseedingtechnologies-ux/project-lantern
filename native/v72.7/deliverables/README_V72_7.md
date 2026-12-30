# Project Lantern V72.7 — Source, Receipts & Verification Archive

**Archive:** `Lantern_V72_7_GpuExactSealer_V211Audit_2026-12-28.zip`  
**Checkpoint:** `.astralis/lantern-v72-closure/000017` (`--base 000016`)  
**Gate Policy:** `Real V72 = HOLD` (`external_observer_custody = MISSING_PENDING_EXTERNAL_CUSTODY`). Zero quarantined `407` paths. Zero prebuilt binaries or bulk raw tensor files included.

## Contents
- `deliverables/01_V72_7_GPU_EXACT_SEALER_AND_V2_11_SEAM_REPORT.md` — Complete technical report, amortization math, multi-device parity, Desktop 626/626 audit, and Astra v2.11 seam challenge.
- `deliverables/REPLAY_V72_7.sh` — Deterministic clean-room replay script (verifies manifest hashes, compiles Lean 4 proofs, checks zero `407` paths, and verifies all JSON receipts).
- `gpu_v72_7/build_v72_7.py` — Deterministic source generator from V72.6 to V72.7.
- `gpu_v72_7/lantern_v72_7_gpu.cu` — V72.7 `D=64` GPU-sealed engine (`15/15` zero-stack/zero-spill kernels).
- `gpu_v72_7/lantern_v72_7_d128_gpu.cu` — Standalone V72.7 `D=128` GPU-sealed engine (`14/14` zero-stack/zero-spill kernels).
- `gpu_v72_7/make_synth_d128_rkv.cpp` — Deterministic SplitMix64 generator for synthetic `D=128 32K` (`3B`/`7B`) benchmark geometries.
- `gpu_v72_7/audit_v72_7_desktop_referee.py` — Independent Codex Desktop `src/linear.py` + `8/8` multi-device parity verifier.
- `gpu_v72_7/logs/` — Full `ptxas` logs (`29/29` zero-spill), `gpu_centroid_audit`, `G1`, and `6/6` `compute-sanitizer` logs.
- `gpu_v72_7/results/` — Dual-GPU (`RTX 3090` & `RTX 3080 Ti`) `gpu_seal_bench`, parity JSONs, `44`-file `626`-head `V72.7` summary, and `desktop_exact_referee_v72_7_626heads.json` (`626/626 PASS`).
- `v211_challenge/` — `challenge_v211_seam.py` + `v211_seam_challenge_results.json` (independent verification of Astra `Lantern_v2_11_Portable.zip`, SHA-256 `68d8b5610540e4ba0b2ef366068d390d58ed3adf201d5ef85cde02b33aa18ae4`, plus two `|T| > 2^{38}` `HOLD` witnesses).
- `included_v210_v211_work/` — Standalone Lean 4 proofs (`LanternV727V210V211Proofs.lean`, `8` new theorems = `34/34` cumulative), `v2.11` 3-limb Barrett division eliminator (`3,170/3,170` extra divisions eliminated), and key-space PCA bisection pilot (`key_bisected.json`).
- `.astralis/lantern-v72-closure/000017/` — Complete Astralis checkpoint metadata & manifest.
