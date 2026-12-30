# Project Lantern V72.3 — Clean-Room Handoff Package

**Astralis Checkpoint:** `000011` (`base = 000010`, Build 5 & Build 4 untouched)  
**Contents:**
- `deliverables/01_V72_3_REAL_LLM_KV_AND_FASTER_THAN_DENSE_REPORT.md`: Complete technical report.
- `lean_proofs/LanternBuild5Soundness.lean` & `lean4_verify.log`: 10/10 standalone Lean 4 `v4.36.0` soundness theorems (`0` `sorryAx`, `0` custom axioms).
- `gpu_v72_3/lantern_v72_3_gpu.cu` & `nvcc_ptxas_v72_3.log`: Full `V72.3` (`Flash-Shadow8-C2`) CUDA source + `sm_86` `ptxas` register/spill log (`0` warnings, `0` spills across all 7 kernels).
- `real_kv_capture/capture_real_llm_kv.py` & `real_kv_manifest.json`: Authentic post-RoPE BF16 `(Q, K, V)` extraction script + SHA-256 manifest for all 44 `RKV1` files (`626` real heads from `Qwen/Qwen2.5-0.5B-Instruct` 4K–32K and `HuggingFaceTB/SmolLM2-360M-Instruct` 4K–8K; raw 334 MiB `.rkv` blobs omitted from compact ZIP and fully reproducible via `capture_real_llm_kv.py`).
- `results/`: Complete host-a (`RTX 3090`) & host-b (`RTX 3080 Ti`) JSON receipts (`G1` adversarial, `compute-sanitizer`, 44-file real-LLM eval, PCIe/DRAM + `O_DIRECT` RO-NVMe offload, GPU board energy summaries).
- `.astralis/lantern-v72-closure/000001..000011`: Complete unbroken Astralis checkpoint lineage.
- `REPLAY_V72_3.sh`: Automated clean-room verification script.
- `SHA256SUMS`: Full archive internal checksum manifest.

## Quick Clean-Room Verification
```bash
bash REPLAY_V72_3.sh
```
