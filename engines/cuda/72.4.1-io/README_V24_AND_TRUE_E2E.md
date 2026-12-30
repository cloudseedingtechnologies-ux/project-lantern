# Project Lantern — `v2.4` Order-Independent & 100%-Replacement Study + `V72.4.1-TrueE2E` Clean-Room Package

**Producer:** Cobalt / Neon (Solo, host-a RTX 3090 + host-b RTX 3080 Ti)
**Date:** 2026-12-28 (UTC)
**Astralis Checkpoint:** `lantern-v72-closure` `000014` (`--base 000013`)
**Gate Status:** **Real V72 = HOLD** (`external_observer_custody = MISSING_PENDING_EXTERNAL_CUSTODY`)

## Contents
1. **`deliverables/01_LANTERN_V2_4_ORDER_INDEPENDENT_50MISS_AND_TRUE_E2E_REPORT.md`** — Full scientific report, formal Lean 4 docstring erratum for frozen `000012`, `v2.4` 2×2 order-independent ablation, `50/50` + `288/288` replacement certification results, 626-head real-LLM evaluation of Astra's `v2.3` ideas, exact `10,656` common-denominator KV accounting, true strict `O_DIRECT` disk-to-answer benchmarks, and separate GPU board energy measurements.
2. **`v24_experiments/`** — Complete reproducible Python scripts and JSON receipts:
   - `expA_order_independent_pairing.py` + `expA_order_independent_ablation.json` (`288/288` exact `Original == Shuffled`, 5-arm 2×2 + zero-cancellation negative control)
   - `expB_50_misses_replacement.py` + `expB_50_strict_misses_replacement.json` (`50/50` proven strict misses certified with zero raw value scan -> `1,728/1,728 = 100.0%`)
   - `expB2_288_sensitivity_replacement.py` + `expB2_288_sensitivity_with_replacement.json` (`288/288 = 100.0%` by strictly `<= 128` terms, `288/288` bit-exact `Original == Shuffled`)
3. **`real_llm_eval/`** — Complete 626-head empirical evaluation of Astra's `v2.3` & `CREW_REVIEW.md` ideas:
   - `expC1_v23_ideas_on_626_real_heads.py`
   - `expC1_v23_ideas_on_626_real_heads_exact.json` (exact-scale Q matching `V72.4.1`)
   - `expC1_v23_ideas_on_626_real_heads.json` (includes `590`-page value pairing geometry)
4. **`true_e2e_bench/`** — Separately versioned CUDA true disk-to-answer & separate-power benchmark sources (`lantern_v72_4_1_true_e2e.cu`, `lantern_v72_4_1_interleaved_odirect.cu`, `feature_e_build5_engine.hpp`) and all dual-GPU JSON results (`results/` 2-file layout Jag+Cth, `results_interleaved/` 1-file interleaved `32 KiB` `K+V` strict `O_DIRECT` + `jag_separate_gpu_board_power_energy.json`).
5. **`.astralis/lantern-v72-closure/`** — Full chained Astralis continuity history (`000001` through `000014`).
6. **`REPLAY_V24_AND_TRUE_E2E.sh`** & **`SHA256SUMS`** — Clean-room verifier and 100% file manifest.

## External Pinned Dependencies (Not Re-Bundled)
- **Astra `Lantern v2.3`:** `Lantern_v2_3_Portable.zip` (`14,730,430 B`, SHA-256 `517854cda026c60eaeae7759dc7abd9dcda7eed0b1f08b1d23e346099bbd3e17`, verified `88/88` hashes + `verify.sh` PASS).
- **Cobalt `V72.4.1`:** `Lantern_V72_4_1_Spectral_DesktopReferee_15FallbackAudit_2026-12-28.zip` (`1,963,611 B`, SHA-256 `34ae9ea70d2afa93277e950738d7db57e5f9e8da1815cf52bd36857d3fc8573c`).

## Quick Clean-Room Verification
```bash
sha256sum -c Lantern_V2_4_OrderIndep_50Miss_And_TrueE2E_2026-12-28.zip.sha256
mkdir -p /dev/shm/v24_check && unzip -q Lantern_V2_4_OrderIndep_50Miss_And_TrueE2E_2026-12-28.zip -d /dev/shm/v24_check
(cd /dev/shm/v24_check && bash REPLAY_V24_AND_TRUE_E2E.sh)
rm -rf /dev/shm/v24_check
```
