# Carbon V72.13 Exact Math, Evidence Engine v3.4 & Lean 4.36 (`105` Flagships) Verification Report

- **Date:** `2026-12-28`
- **Specialist:** Carbon (`V72.13` Exact Math, EE v3.4 Cleanroom Replay & Lean 4.36 Specialist)
- **Working Root:** `/opt/lantern/scratch/v72_13_slayer_and_qforge_m7_2026-12-28/`
- **Guardrails Enforced (`100%` Compliant):**
  - Single-core CPU execution strictly under `taskset -c 0 nice -n 19` (`0` local GPU execution, `0` SSH to `node-a`).
  - `0` `ast.Assert` nodes across all authored Python scripts (`run_ee34_receipt_and_check_probe.py`, `verify_v72_13_bounds_cpu.py`, `verify_lean105_and_manifest.py`).
  - `0` `sorryAx`, `0` `native_decide`, and `0` custom project axioms in Lean 4.36; `14/14` prior `LanternCore/*.lean` modules preserved 100% byte-identical (`SHA-256` verified).
  - `0` mutations to read-only intake `/opt/lantern/scratch/astra_a100_firefly_and_ee34_intake_2026-12-28/`.
  - `0` quarantined `407` paths anywhere; `#426 = PAUSED`, `Real V72 = HOLD_OPEN`.

---

## 1. Task 1 — Independent Cleanroom Replay of Astra's `Evidence_Engine_v3_4.zip` (`ee34_audit/`)

- **Strongest Supported Conclusion:** Astra's `Evidence_Engine_v3_4.zip` (`3,490,295` B, SHA-256 `70145ffe6387d4bd555465c21de3de6a296845425c2b10536f5a77965f2b1f32`) passes **`158/158`** `SHA256SUMS` manifest parity (both pre-replay, post-replay, and via `neptune-elysium-prime/scripts/audit.py`), passes all **`10/10`** offline replay checks (`replay.py --serial`, exit `0`, `82.8220s` on single core), and `colab/check.py` is **100% READY** to validate the upcoming live A100 Firefly `.PASS.zip` bundle (`receipt_checked = true` on valid SM 8.0 A100 receipt; `4/4` negative mutations fail closed with exit `1`).
- **Honest Environment Catch:** System `/usr/bin/python3` (`3.13.5`) lacks global `numpy`, so running `replay.py --serial` under bare `/usr/bin/python3` passes checks `1..6` and fails at check `7` (`colab/check.py`) with `ModuleNotFoundError: No module named 'numpy'`. Running under `/home/research/projects/qforge-atlas/external/antigravity-lane/venv-pl/bin/python3 -IBS` (`CPython 3.13.5`, `NumPy 2.5.5`) passes all `10/10` checks cleanly without touching network or site modifications.
- **Exact `10/10` Serial Replay Outputs (`ee34_audit/replay_serial_stdout.txt`):**
  1. `manifest 158 PASS` (pre-check)
  2. `firefly/serve34.py`: `parent 256`, `fresh1 512`, `fresh2 768`, `fresh3 1024`
  3. `bridge/run.py`: `Bridge PASS 8659188a21a4428c12bd247bef9b6f366c7a9dfdbc991451cefe13edb2af08b4`
  4. `paired/replay.py`: `PASS paired 5866c35dc9e9d1913086baaf67912dfe12bda4859787390463ff2a8f50660ea4`
  5. `paired/audit.py`: `PASS paired independent lane audit 689bb1e8726e77d167839a675a1e594be04cbae9ddda6004c9cb8438597fdb41`
  6. `cobalt/replay.py`: `Mission 6 receipts PASS 840 Counter({1: 587, 0: 154, 15: 93, 2: 6}) Counter({15: 93}) {'V12': 9.03518, 'GQA': 2.782414, 'per_head': 11.17388}`
  7. `router/replay.py`: `Router verified 9651b2d47fd46aa174f1598688ced6022e88ee389f4c7f59981f12ca05f4bf9c Counter({'route_higher': 111, 'route_lower': 4, 'lost': 0, 'gained': 0, 'word_differences': 0})`
  8. `colab/check.py`: `{"checksum_fnv1a64": "16416690239502056341", "gpu_execution": false, "inputs": "3c3055bafc2d5915b8c1472c55bc2d1ec9b25f6ce07681934c64d51f62cfc5a0", "notebook_matches_script": true, "outputs": "9f5324b23a6cb7124e60744906b15bf76ba8ffd03e1aae73381e80ed98ea8704", "pairs": 1000256, "receipt_checked": false}`
  9. `firefly/audit34.py`: `PASS independent audit 24 logs, 98304 offered, 80319 matched, 17985 declined`
  10. `sensitivity.py` + `rollup.py`: `PASS repriced overlays 16`, `summary PASS {'layers_0_27_budget_ms': 0.49357, 'current_ms': 31.7574, 'pct': 70.29721599348325, 'wins': 0}`, post-check `manifest 158 PASS`, `PASS 10 offline checks`
- **Live A100 `.PASS.zip` Validator Readiness (`colab/check.py`):**
  - Embedded C++17 `HOST_CPP_SRC` compiled cleanly (`g++ -std=c++17 -O3 -ffp-contract=off -Wall -Wextra -Werror`, `0` warnings) and reproduced `colab/check.py`'s NumPy oracle bit-for-bit across all `1,000,256` pairs (`inputs = 3c3055bafc...c5a0`, `outputs = 9f5324b23a...8704`, `FNV1a-64 = 16416690239502056341`).
  - Synthetic valid SM 8.0 A100 `.PASS.zip` passed with `"receipt_checked": true` (exit `0`).
  - `4/4` adversarial mutations (`wrong_sm86_device`, `corrupted_gpu_words_hash`, `nonzero_local_spill`, `failed_run_flag`) were actively rejected (exit `1`).

---

## 2. Task 2 — Exact-Rational / 110-Digit CPU Mathematical Verification (`math_v72_13/`)

- **Script:** `math_v72_13/verify_v72_13_bounds_cpu.py` (`74,449` B, `0` `ast.Assert` nodes, exact `fractions.Fraction` + `110`-digit `decimal.Decimal`, `71.4035s` single-core runtime, exit `0`, **`0` total violations**).
- **Foundation 1 — IEEE-754 FP64 Hot-Sink Dot Product & Outward Shift-Narrowing (`--fp64-hot 1`):**
  - Proved exact Higham bound in `Fraction`: $\gamma_{128}^{(\text{fp64})} = \frac{128 \cdot 2^{-53}}{1 - 128 \cdot 2^{-53}} = \frac{1}{2^{46} - 1} = \frac{1}{70368744177663} \approx 1.42108547152 \times 10^{-14} < 1.50 \times 10^{-14}$, with exact BF16×BF16 binary64 products (`16 <= 53` significand bits).
  - Across `6/6` `128`-dim BF16 massive-activation sink heads (`abs_s ∈ {1e3, 2.5e4, 1e6, 1e10}`, catastrophic cancellation `2^14 - 2^14 + 2^-6`, and BF16 subnormals):
    - On Qwen2.5 `L27 h=13` (`abs_s = 24962.61`), FP32 `7.76e-6 * abs_s` blows up `E_D / D_bar = 0.191926 > 1/10` (`1.0` saturated on `1e6`, `1e10`, and `2^14 - 2^14 + 2^-6`; `0.76869` on subnormal cancellation).
    - FP64 `1.50e-14 * abs_s` + outward `double -> float` shift-narrowing `[x_lo, x_hi]` strictly enclosed `100%` of exact `Fraction` shifted scores, collapsed score error by **`5.1733e8x`** (`> 5e8x`) and unsaturated intrinsic `E_D / D_bar` by **`5.1220e8x`** (`> 5e8x`), and certified **`6/6` heads at Stage-0** (`K/rhs ∈ [0.02565, 0.02881] <= 1`, `true_rel_err ∈ [0.01043, 0.01073] <= 0.1`).
- **Foundation 2 — 4-Page Centroid Super-Page Omission Soundness (`--supertree-mode 4 --centroid-sup 1`):**
  - Verified exact Euclidean triangle inequality $r_{v,\text{sup}} = \max_{p \in G}(r_v[p] + \|c_v[p] - c_{v,\text{sup}}\|_2) \ge \max_{t \in G} \|V_t - c_{v,\text{sup}}\|_2$ across **`256`** adversarial & realistic 4-page (`512`-token) blocks (**`131,072`** exact token checks, **`0`** violations).
  - Verified exact relative `1/10` certificate (`+ μ_G c_{v,sup}` to `N`, `+ 99(U_G r_{v,sup} + H_G \|c_{v,sup}\|_2)` to `99 r_ball`, `+ 110 H_G \|z\|` to `110 E_D \|z\|`): `128` cold blocks certified (`max_true_rel_err = 0.012604 <= 0.1`), **`0` false accepts** across all `256` blocks + **`64` hostile buried-needle traps** (`0/64` false accepts).
  - Quantified `D=128` RoPE `2,048`-token tightness gain: `4`-page + centroid is **`8.6314x` min / `11.3482x` median / `13.8920x` max** tighter than `16`-page zero-center.
- **Foundation 3 — Sparse-Mask Tier-1.5 Omitted-Page Residual Conservation (`--sparse-t15 1`):**
  - Across **`128`** multi-page heads (`1,024` cold pages total: **`448`** active pages decoded in $A_{15}$, **`576`** negligible pages untouched in $O_{15}$ while retaining exact `mu_p * c_v[p]`, `H_p`, `B_p`, `H_p * (v_max[p] + delta_v[p])`): **`128/128` certified** against 110-digit softmax reference (`max_true_rel_err = 0.011359 <= 0.1`, **`0` soundness violations**; `4` heads would violate `10%` if $O_{15}$ residuals were unsafely dropped).
- **Foundation 4 — Coalesced `32 x 64` Split-K Dekker Accumulation Order Invariance:**
  - Across **`64`** extreme cancellation vectors (`D=128`), strip-tiled (`32 x 64`, 2 strips of `64` columns) coalesced shared-memory `K` loading produced **`64/64` bit-identical** IEEE-754 binary64 `(dhi, dlo, derr)` triples to scalar `c = 0..127` Dekker accumulation (`0` bit mismatches) and strictly enclosed **`64/64`** exact `Fraction` dot products.

---

## 3. Task 3 — `Init`-Only Lean 4.36 `LanternCore` Expansion (`99 -> 105` Flagships) (`lean_v72_13/`)

- **Build & Kernel Audit:** `lake build Checks` under Lean `4.36.0` (`-DwarningAsError=true`, `relaxedAutoImplicit = false`) succeeded in `6.7644s` (`46` jobs, `0` warnings, `0` errors).
- **Headline Counts (`lean_v72_13/formal_checks_graph_v72_13.json` & `verify_lean105_receipt.json`):**
  - **Total Compiler-Verified Public Flagships:** **`105`** (`99 -> 105`, `+6` in `LanternCore.V7213SlayerSoundness`)
  - **Constructive Zero-`Classical.choice` Flagships:** **`99 / 105`** (`6` historical `Classical.choice` flagships unchanged; `6/6` new V72.13 flagships are `0 Classical.choice`)
  - **`sorryAx` / `native_decide` / Custom Project Axioms:** **`0` / `0` / `0`**
  - **Trust Gates:** **`6 / 6` `true`** (`roots_guard_init_only_clean`, `no_project_axioms_clean`, `axiom_scan_standard_clean`, `axiom_scan_constructive_modules_clean`, `trust_escape_scan_clean`, `core_path_guard_clean`) + `hypothesis_scan OK`
  - **Negative Self-Tests (`Checks.GateTests`):** **`4 / 4` `PASS`**
  - **Frozen Module Preservation:** **`14 / 14`** prior `LanternCore/*.lean` modules verified **100% byte-identical** (`SHA-256` match) to `lean_v26_v27`
- **6 New Constructive Public Flagships in `LanternCore/V7213SlayerSoundness.lean`:**
  1. `LanternV7213SlayerSoundness.v7213_fp64_hot_shift_outward_narrowing_sound` — axioms: `[propext, Quot.sound]` (`0 Classical.choice`)
  2. `LanternV7213SlayerSoundness.v7213_super4_centroid_triangle_radius_sound` — axioms: `[propext, Quot.sound]` (`0 Classical.choice`)
  3. `LanternV7213SlayerSoundness.v7213_super4_centroid_omission_rel10_sound` — axioms: `[propext, Quot.sound]` (`0 Classical.choice`)
  4. `LanternV7213SlayerSoundness.v7213_sparse_t15_omitted_residual_sound` — axioms: `[propext, Quot.sound]` (`0 Classical.choice`)
  5. `LanternV7213SlayerSoundness.v7213_coalesced_dekker_order_invariant` — axioms: `[propext, Quot.sound]` (`0 Classical.choice`)
  6. `LanternV7213SlayerSoundness.v7213_centroid_beats_zero_center_superpage_witness` — axioms: **`[]` (`does not depend on any axioms`!)**

---

## 4. Claim Ceiling & Trust Boundary (`evidence-gated-math-discovery`)

- **Verified Formal & Exact Arithmetic Scope:** Kernel-verified Lean `4.36.0` proofs over exact integer/rational-scaled models (`ℤ^d` / `ℕ`) + exact `Fraction` / 110-digit `Decimal` / IEEE-754 bit-exact binary64/binary32 CPU verification + offline deterministic replay of `Evidence_Engine_v3_4.zip`.
- **Claim Ceiling & Unresolved Gates:** Live SM 8.0 A100 Firefly GPU `.PASS.zip` receipt validation (`colab/check.py /path/to/*.PASS.zip`) and live QForge Mission 7 GPU kernel latency measurements remain gated on external A100/node-a hardware execution (`0` local GPU runs executed here per standing guardrails; `#426 = PAUSED`, `Real V72 = HOLD_OPEN`).

---

## 5. Exact Artifact Manifest (Paths, Byte Sizes, SHA-256 Digests)

All paths below are relative to `/opt/lantern/scratch/v72_13_slayer_and_qforge_m7_2026-12-28/`:

| Artifact Path | Bytes | SHA-256 Digest |
| :--- | ---: | :--- |
| `ee34_audit/EE34_INDEPENDENT_AUDIT.md` | `9,267` | `f26ed470475da451642c8cdac6ac0bd4be372b7d1a4012d9289d7fce55ac3034` |
| `ee34_audit/ee34_independent_replay_receipt.json` | `8,257` | `90cb56443f3900a26a6eb2a33ec90f45f211ec16bb3a0b357098456b91da253a` |
| `ee34_audit/replay_serial_stdout.txt` | `1,750` | `422761d2fb077cf8342ef27269b2f2157717c0804d8b7d429f06dd93deed9b4c` |
| `ee34_audit/run_ee34_receipt_and_check_probe.py` | `19,002` | `87a88be51598d905c57449596eb3297efce15bd397e821ea1805c7e1931c4aab` |
| `math_v72_13/verify_v72_13_bounds_cpu.py` | `74,449` | `b46e40401b950f20109838c8c87204df52124f7ab8c6e8c1a364c1d011911cd6` |
| `math_v72_13/verify_v72_13_bounds_cpu_receipt.json` | `6,762` | `6a16152a5ebc54cbad70c45f0dfcacdc558e89cbb97e861fdbb0d4fab5cdc46c` |
| `lean_v72_13/LanternCore/V7213SlayerSoundness.lean` | `87,904` | `4b2c2b6b2d9dee72d138c91da52fa9aa3e862ab95867aaf95d8a443b2f0eb297` |
| `lean_v72_13/LanternCore.lean` | `562` | `96a4da1db7275e29b57fa9c7fcad80b50d3f6dbfe89580a0203bedf9d0adf1cd` |
| `lean_v72_13/Checks.lean` | `14,206` | `56b64be6e3aef682872424fb0dd42b9f01c98bfed2e0692873c930323c5c5412` |
| `lean_v72_13/Checks/TrustAudit.lean` | `7,135` | `2ee9e77d93bc27e8d9b70d20116dc8d42f3f9380762b3bd31d4c23e7e816c27c` |
| `lean_v72_13/Checks/CorePath.lean` | `2,920` | `f1aa7e29e80b3f3bec3a257a586b51114e3497f9a8a5e530c814b4f8a8e1da12` |
| `lean_v72_13/formal_checks_graph_v72_13.json` | `46,460` | `d6eeb1a9ef2afee8d8261047acbfb9fe33141131ec163af30938ac31422e97a3` |
| `lean_v72_13/lake_build_checks_stdout.txt` | `110,799` | `2ab4706b73443d7a548d7c2e7efdf52c02e8db151962b1a7c4b58a6e36ea06ca` |
| `lean_v72_13/verify_lean105_and_manifest.py` | `10,906` | `cd7dec7817996d2bb42d7d67345f0da4fe99e6a9083deb6b752c605c43cd8e75` |
| `lean_v72_13/verify_lean105_receipt.json` | `14,561` | `42fdf1f12053c795f7a26fc9678fd0a169370fd8b2da707e675f87945fd2068c` |

### Byte-Identical Prior `14/14` `LanternCore/*.lean` Modules (`lean_v72_13/LanternCore/` == `lean_v26_v27/LanternCore/`)

| Module | Bytes | SHA-256 Digest |
| :--- | ---: | :--- |
| `LanternCore/AbelPrefix.lean` | `30,811` | `7facef655b513dc7ef678a57bc1b4348769816ac7b7d03962daf77034f5b65dc` |
| `LanternCore/Build5Soundness.lean` | `15,296` | `8ff86fe723412ca4aabb13d0163d2254a30d3027a1b1861aecc7784418d76bda` |
| `LanternCore/HistogramNesting.lean` | `27,087` | `712c2862d0b2e651f6639bf428c26f31413e0ab4896632590f1f404b7061712c` |
| `LanternCore/OutwardInterval.lean` | `83,001` | `ef94aa0e99286ded9acc99d688aa5047ddbb2942700e0412d17118aa5163440e` |
| `LanternCore/V26AdaptiveMoments.lean` | `107,214` | `b928df02b51473eba346b5cb0f1c86091508b0d8815c2a3a9cfaa9a2d67eb2e3` |
| `LanternCore/V7212SuperPageAndTick127.lean` | `125,020` | `7ae9567b51a084d41a4fc079f58dc7b49a588aa56aaf678da4a0c3d15642654e` |
| `LanternCore/V7241Spectral.lean` | `2,949` | `d5812f98949593a14fb56f631a12bd4fb58edc569ded38feb1e2352df38f0114` |
| `LanternCore/V724Soundness.lean` | `8,007` | `e4f5c903230678794e77f94fbfac5049c773a3bae49bcc87ce1a91f219bc3ad1` |
| `LanternCore/V725AffineMultiAnchor.lean` | `6,587` | `29d52de810fc2b8aa213bd9dcc7cc630ce0e040fb79f189474bd73b63cb8be8c` |
| `LanternCore/V726V28Proofs.lean` | `10,221` | `37a830e1bca7312888f0dd7ae07e8f7fc8304b04f5b926eef5fd88ae371af89d` |
| `LanternCore/V727V210V211Proofs.lean` | `11,414` | `301e781dc2ea39b64248a1b2cbb6aabe9a353212df87fbf6145779485d5b25a8` |
| `LanternCore/V728AdaptiveMmrTree.lean` | `20,088` | `2850824af52529d1fb4edabfede9afd83f8d45eae4fdb2118ed1aed07ba3b06c` |
| `LanternCore/V7291CrewSynergyProofs.lean` | `13,597` | `9d51bfcde8640259da56befb83c7e6bdcfe83daea67ba00023c1f3da8f3b825a` |
| `LanternCore/V729CrossPageCancellation.lean` | `17,280` | `83e8b8ef95f35639173cbe808c94ce185d6c2f81731892fd2576c4132a997e94` |
