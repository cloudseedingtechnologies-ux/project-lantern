# Project Lantern V72.12 & Astra v2.5 — Hardened `checkroot_v25.py` & Colab Ultra Mission (6) Notebook Report

**Date:** 2026-12-28 (UTC)  
**Workspace:** `/opt/lantern/scratch/v72_12_break_dense_gqa_2026-12-28/checkroot_patch_and_m6/`  
**Standing Guardrails:** `Real V72 = HOLD` · Zero quarantined `407` paths · `#426` paused · Zero local GPU execution · Zero SSH · Strictly single-core `taskset -c 0 nice -n 19 python3 -B` CPU verification (`15.877 s`) · Zero bare `assert`s (`require_ok` fail-closed checks across all Python modules and all 6 generated notebook code cells).

---

## Executive Summary (Mathematical Proofs vs. Empirical CPU Verification vs. Unmeasured Live-GPU Scope)

| Deliverable | Category | Verdict | Headline Result |
|---|---|---|---|
| **A. Hardened `checkroot_v25.py`** | Exact Integer Verification & CPU Regression | **ALL PASS (`100%`)** | Closes **all 4** V72.11 audit gaps (`Gap 1` `0x35a1` slot-8 fallback-shard exploit, `Gap 2` row bounds/length & canonical `p`, `Gap 3` v2.5 `500 B` zero-column trailing bytes & `anchor`/`bpow` bounds, `Gap 4` zero bare `assert`s). Passes **`992/992`** streams (`416` v2.4 + `512` translation + `64` unseen v2.5) with `strict_canonical=True` on BOTH `485 B` and `500 B` formats; rejects **`256/256` (`100%`)** single-bit corruptions on `v2.4` AND **`256/256` (`100%`)** on `v2.5` (**`512/512`** combined, vs unmodified `checkroot.py` missing **`128/128`** fallback-shard corruptions). |
| **B. Colab Ultra Mission (6) Generator** | Schema-Ready DRY-RUN Packaging & AST Proof | **DRY-RUN VERIFIED (`6/6` cells)** | Upgrades Mission (5) to **6-way** benchmarking (`Dense_PerHead`, `Dense_GQA`, `V72.7`, `V72.10_GQA`, `V72.11_DP4A_SplitK`, **`V72.12_SuperTree_ParSel`**), **66-call G1** (22 attacks × 3 formats incl. Attacks 21 & 22), full **8-stage** per-kernel profiler (`super_s0_ms, super_prune_ms, s0_ms, select_ms, s1_ms, fin_ms, t15_ms, t2_ms`), dynamic zero-spill kernel check (`>= 25` + `spillers` diagnostic + optional `--expected-kernels N` lock), and `L07`/`L21` barrier spotlight. **`6/6`** code cells pass `ast.parse` with **`0`** bare `assert`s. **Live GPU latency/speedup for V72.12 remains UNMEASURED until Mission (6) executes on Colab GPU.** |

---

## Artifact Manifest & Exact SHA-256 Digests

| File | Role | Size | SHA-256 |
|---|---|---:|---|
| [checkroot_v25.py](file:///opt/lantern/scratch/v72_12_break_dense_gqa_2026-12-28/checkroot_patch_and_m6/checkroot_v25.py) | Standalone stdlib-only hardened v2.4 (`485 B`) & v2.5 (`500 B`) tree verifier | `22 KiB` | `89a61e83243c1d5fed606f715787f45ba171ea189a4c5e2403ce718760dee4a3` |
| [verify_checkroot_v25.py](file:///opt/lantern/scratch/v72_12_break_dense_gqa_2026-12-28/checkroot_patch_and_m6/verify_checkroot_v25.py) | Single-core verification driver (Gap 1, `992` streams, `512` bit flips, controls) | `33 KiB` | `d70b02b6ddb5c628a4d3ceb7fffeaadc2c13a75f924138f473384a51af757901` |
| [checkroot_v25_receipt.json](file:///opt/lantern/scratch/v72_12_break_dense_gqa_2026-12-28/checkroot_patch_and_m6/checkroot_v25_receipt.json) | Machine-readable structured verification receipt (`ALL_PASS`) | `8.9 KiB` | `a20e2b7394aef6955fb4c09044fb0c1f9f65fc74afb2a8d300a6fd58b6edc6b4` |
| [make_colab_v72_12_mission6_notebook.py](file:///opt/lantern/scratch/v72_12_break_dense_gqa_2026-12-28/checkroot_patch_and_m6/make_colab_v72_12_mission6_notebook.py) | Colab Ultra Mission (6) V72.12 1-click notebook generator | `71 KiB` | `ed9e84ba8fa166590d4d3ff2d704ca751f54a1b0c6f036b3a3ef419f9da7294d` |
| [Lantern_V72_12_Colab_SuperTree_ParSel_Qwen7B_D128_128K_DRYRUN.ipynb](file:///opt/lantern/scratch/v72_12_break_dense_gqa_2026-12-28/checkroot_patch_and_m6/Lantern_V72_12_Colab_SuperTree_ParSel_Qwen7B_D128_128K_DRYRUN.ipynb) | Verified DRY-RUN Mission (6) notebook (`6/6` code cells `ast.parse` PASS, `0` bare `assert`s) | `79 KiB` | `7b4ffe65f2b30ab2b8a914a092eb47112cc4427dd84aa7ca4508b691c482eb27` |

*(Unmodified frozen Astra v2.4 `checkroot.py` reference SHA-256 verified untouched: `497d4e95765837d867d634f06cfb8524ae1cdbbae1770887d5bb579e4f0764f7`.)*

---

## Deliverable A — Hardened `checkroot_v25.py` Verification Results

### 1. Exact Closure of All Four V72.11 Audit Gaps
- **Gap 1 (HIGH if standalone — Fallback Shards `8..15` Spoofing Exploit `0x35a1`):**
  - On `rows = [(-128, 65, 0, 0, 0), (-127, -63, 0, 0, 0)] + [(128, 0, 0, 0, 0)] * 2046`, mutating slot 8 byte offset `3,586` (key `-128`, `v0` sum `+65 -> +1000`):
    - Unmodified `checkroot.check(t_mut, rows, 13)` returns **`True`**, allowing `abel.read(t_mut, rom, 16, detail=True)` to certify **`0x35a1 0000 0000 0000`** (`verdict = 'NO'`, `rel_err_upper = 5,664,248.1077×` vs clean `0x2a6e`, `rel_err_upper = 0.001832`).
    - Hardened `checkroot_v25.check_tree_v24(t_mut, rows, 13)` returns **`False`** (`shard_sum_mismatch:slot=8:key=-128:col=1:got=1000:exp=65`), while accepting the clean tree (`True` under `strict_canonical=True`).
    - The identical slot-8 exploit reproduced on a v2.5 `500 B` tree (`never-shift`, delivering spoofed `0x35a1`) is likewise **100% REJECTED** by `checkroot_v25.check_tree_v25(t_v25_mut, rows, 13) == False`.
  - `verify_fallback_shards` independently recomputes all 257 signed keys (`-128..+128`), their 2-byte unsigned counts, their `4 × 3`-byte signed value sums, and all trailing zero padding (`64 B` on slots `8..14`, `50 B` on slot `15`), checking **all `4,096` bytes (`3,584..7,679`)** directly against raw physical `rows`.
- **Gap 2 (LOW — Row Bounds, Cardinality, Types & Canonical `p`):**
  - Enforces exact `len(t) == 15,872` (`31 * 512`), `len(rows) == 2,048`, exact `type(x) is int` (rejecting `bool` and `float`), `-128 <= k <= 128`, and `-128 <= v_c <= 128`.
  - Confirmed old `checkroot.check` accepted appending `(129, 50, 0, 0, 0)` on a nonzero column (`2,049` rows), whereas `check_tree_v24` and `check_tree_v25` reject `len=0, 2047, 2049`, appended `k=129`, in-place `k=±129`, `v_c=±129`, `bool`, `float`, and bad tree lengths `15871, 15873, 512`.
  - Optional `strict_canonical=True` mode verifies `p == canonical_prefix(col, layers)[0]`, cleanly distinguishing sound non-canonical `p=0` roots on `p=13` streams (`strict_canonical=False -> True`, `strict_canonical=True -> False` with `non_canonical_p:col=1:got=0:canonical=13`).
- **Gap 3 (LOW — `v2.5` `500 B` Root Integrity & Zero-Column Tail):**
  - Validates all `512` bytes of slot 0: trailing zero padding (`485..511` or `500..511`), full 99-byte zero check on `p == 255` zero columns (rejecting `3/3` dirty `anchor_lo`, `anchor_hi`, `bpow` tail bytes that unmodified `local.unpack` accepted!), `-128 <= anchor <= 128`, `0 <= bpow <= 7`, tight radius exponent `bpow == (max(1, max(|k - anchor|)) - 1).bit_length()`, and optional policy checking (`never-shift`, `always-shift`, `selective-shift`).
- **Gap 4 (Design — Zero Bare `assert`s & Zero External Dependencies):**
  - Pure Python stdlib (`math.comb`), explicit fail-closed `require_ok` raising `VerificationError(ValueError)`, boolean `check_tree_v24`/`check_tree_v25`, diagnostic `diagnose_tree_v24`/`diagnose_tree_v25`, and strict raising `verify_tree_v24`/`verify_tree_v25`.

### 2. Full `992`-Stream Regression & `512` Single-Bit Corruption Sweep

| Verification Test | Format / Scope | Result | Details |
|---|---|---:|---|
| **Suite 1: Astra v2.4 six panels** | `416` streams (`1,664` reqs) | **`416 / 416` PASS** | `strict_canonical=True` PASS on `v24_A13`, `v25_selective`, `v25_always`, `v25_never`, `v24_local` (`5 × 416 = 2,080` tree audits) |
| **Suite 2: Translation stress sweep** | `512` streams (`q=±16, k=-128..127`) | **`512 / 512` PASS** | `strict_canonical=True` PASS on `v24_A13` and `v25_selective` |
| **Suite 3: Unseen v2.5 challenge** | `64` streams (`seed="202612287211"`, `256` reqs) | **`64 / 64` PASS** | `strict_canonical=True` PASS on `v24_A13`, `v25_selective`, `v25_always`, `v25_never` |
| **Combined regression total** | **`992` streams** | **`992 / 992` PASS** | **Zero regressions** across both `485 B` (`v2.4`) and `500 B` (`v2.5`) |
| **Single-bit corruptions (`v2.4 485 B`)** | `128` root (`0..511`) + `128` shards (`3,584..7,679`) | **`256 / 256` REJECTED (`100%`)** | Old `checkroot.py` caught `128/128` root and **`0/128` shards** (`50%`) |
| **Single-bit corruptions (`v2.5 500 B`)** | `128` root (`0..511`) + `128` shards (`3,584..7,679`) | **`256 / 256` REJECTED (`100%`)** | Rejected `256/256` under BOTH `policy=None` AND `policy="selective-shift", strict_canonical=True` |
| **Negative controls** | Non-canonical `p`, bad `len(rows)`, `k=±129`, `v=±129`, `bool`/`float`, bad `len(t)`, zero-col tail, `bpow=8`, `anchor=±129`, policy mismatch | **`100%` PASS** | All controls verified in `checkroot_v25_receipt.json` |

### 3. Honest Subtlety Preserved
- Under `policy=None` (policy-agnostic soundness verification for `v2.5`), any valid `(anchor, bpow)` consistent with the shifted moments and tight radius exponent is accepted; on an extreme pathological column with `a = 30, M_0 = 0, M_1 = 1` where shifting `anchor` by `1` neither alters `bpow` nor changes quantized moments beyond `1/32` ULP, `policy=None` validates mathematical enclosure soundness, whereas specifying `policy="selective-shift"` (or `"always-shift"` / `"never-shift"`) deterministically pins `(anchor, bpow)` bit-for-bit.

---

## Deliverable B — Colab Ultra Mission (6) Notebook Generator (`make_colab_v72_12_mission6_notebook.py`)

### 1. Summary of Mission (5) → Mission (6) Upgrades
- **Proven Reliability Preserved:** Native `drive.mount("/content/drive")` + `os.sync()` + `drive.flush_and_unmount()` + verified-only `runtime.unassign()`, zero-`407` check on CLI args and every ZIP member, multi-version `transformers` 4.44–5.x YaRN 4× loader, live FP32 & BF16 Layer-0 RoPE/scale self-check vs `o_proj`, `gpu_centroid_audit`, `0/0/0` `compute-sanitizer` (`memcheck`/`initcheck`/`racecheck`), live `32K` + `128K` `gpu_seal_bench`, and `ptxas` zero-spill verification with spill-targeted `__launch_bounds__` fallback + full `spillers` diagnostics.
- **Mission (6) Upgrades:**
  1. **Dynamic Zero-Spill Kernel Gate (Parallel-Build Safe):** Cell 2 enforces `total_kernels >= 25 and zero_spills == total_kernels` by default (always printing `spillers` on any failure), with `--expected-kernels N` ready to lock the exact count once `neon_v72_12_cuda` finishes `gpu_v72_12/lantern_v72_12_d128_gpu.cu`.
  2. **66-Call G1 Adversarial Suite:** Upgrades Cell 2 from 60 calls to **66 calls** (22 attacks × 3 formats incl. Attack 21 buried-needle-in-superpage & Attack 22 NaN-in-superpage), verifying `0` false accepts on `V72.10`, `V72.11`, AND `V72.12` plus `v26_table == taylor` parity across `cross_gpu_digest_v10_hex`, `cross_gpu_digest_v11_hex`, and `cross_gpu_digest_v12_hex`.
  3. **6-Way Real-LLM Benchmark & 8-Stage Per-Kernel Profiler:** Benchmarks **`Dense_PerHead`**, **`Dense_GQA`**, **`V72.7`**, **`V72.10_GQA`**, **`V72.11_DP4A_SplitK`**, and **`V72.12_SuperTree_ParSel`** at both Batched (`B=16` on `>=60 GiB` or `T<=32K`, `B=8` on `40 GiB` `>32K`) and `B=1`, printing the full **8-stage** side-by-side table (`super_s0_ms, super_prune_ms, s0_ms, select_ms, s1_ms, fin_ms, t15_ms, t2_ms`) comparing `v710_stage_ms` vs `v711_stage_ms` vs `v712_stage_ms`, with an explicit **Hero Spotlight** on `L07` & `L21` (`V72.12` vs matched `Dense_GQA`, `select_ms` speedup, and combined `super_s0 + super_prune + s0 + select` front-end collapse) plus `L00` & `L27` Tier-2 Split-K retention.
  4. **Zero Bare `assert`s:** All checks in both the generator and all 6 notebook code cells use fail-closed `require_ok(...)`, enforced automatically by `verify_notebook_ast(...)`.

### 2. Schema-Sync Checklist Once `neon_v72_12_cuda` Lands
Before generating the final non-DRYRUN Mission (6) `.ipynb`, confirm these exact keys in `lantern_v72_12_d128_gpu.cu` (and pass `--expected-kernels N`):
- `g1`: `bf16_attack_calls == 66`, `bf16_false_accepts_v12`, `bf16_sound_pass_v12`, `cross_gpu_digest_v12_hex`.
- `real_llm` `summary`: `v12_total_sound_violations`, `cross_gpu_digest_v12_hex`.
- `real_llm` per-file record: `hbm_v72_12_supertree_parsel_p50_ms` (or fallback `hbm_v72_12_p50_ms`), `v12_s0_instant`, `v12_s1_cert`, `v12_t15_cert`, `v12_t2_cert`, `v12_refused`, `v12_sound_violations`, `v12_max_true_rel_err`, `v12_cold_hSkip_pct`, `v12_cold_kvSkip_pct`, `v12_exact_untouched_kv_pages`, optional `v12_super_prune_pct` / `v12_super_skip_pct`, and `v712_stage_ms` keys (`super_s0_ms, super_prune_ms, s0_ms, select_ms, s1_ms, fin_ms, t15_ms, t2_ms`).
