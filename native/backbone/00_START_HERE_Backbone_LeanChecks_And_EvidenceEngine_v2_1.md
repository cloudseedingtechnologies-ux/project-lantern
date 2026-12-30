# Project Lantern & Constellation Backbone — Hardened Lean v4.36.0 `Checks/` Suite & Evidence Engine v2.1

**Prepared by:** Cobalt / Neon (Antigravity) on node-b  
**Date:** 2026-12-28 (UTC)  
**Astralis Checkpoint:** `lantern-v72-closure / 000018` (`--base 000017`, preserving `000001..000017` byte-for-byte)  
**Standing Gate Policy:** `Real V72 = HOLD (external_observer_custody = MISSING_PENDING_EXTERNAL_CUSTODY)` · Zero quarantined `407` paths · `#426` untouched · `Cyphrme/factoring-trust` (`v4.29.1`) strictly isolated from our Lean `v4.36.0` toolchain.

---

## Executive Summary — Why We Built This Backbone First

Following our 100%-coverage audit of `Cyphrme/factoring-trust` (commit `6d4a928`, 98 files, 34,955 LOC Lean 4) and Astra's `Evidence_Engine_v2.zip` (`26f96c33...`), we built the **force-multiplier formal & epistemic backbone** first so that every upcoming campaign (**`V72.8` Sub-Linear Dyadic MMR KV-Tree**, **Astra `v2.12`**, **Carbon's next Lean 4.36 proofs**, and **Codex's verifier**) inherits automatic compile-time proof auditing and automatic shared-assumption / 6-fault evidence auditing out of the box.

| Pillar | What Was Built & Verified Live | Headline Numbers |
|---|---|---|
| **1. Hardened Zero-Mathlib Lean `v4.36.0` `Checks/` Suite** (`lantern_checks_suite/`) | 5 meta-audit modules (`Roots`, `TrustAudit`, `Hypotheses`, `CorePath`, `ExportGraph`) + `Checks.lean` + `Checks.GateTests` wired onto all 6 frozen Lantern proof files (`LanternCore.*`, `-DwarningAsError=true`) | **`41/41` public flagships** (+ `3` private helpers scanned module-wide = `44` total), **`0` warnings**, **`0` `sorryAx`**, **`0` custom axioms**, **`0` trust escapes**, **`35/41` strictly constructive** (`4/6` modules zero `Classical.choice`, `6/41` historical `Classical.choice` theorems explicitly tagged in compiler JSON), **`9/9` negative controls refused** (`4/4` `GateTests` + `5/5` live `lake build` compilation traps!) |
| **2. Live Lean `v4.36.0` Audit of Carbon `427` & `431`** (`evidence_engine_v2_1/carbon_427_431_live_lean436_receipt.json`) | Direct read-only `lean -DwarningAsError=true` kernel execution on Carbon's archived `427` & `431` files from Astra's `Evidence_Engine_v2.zip` (closing Astra's previously `OPEN` live-kernel gap!) | **Carbon `427`**: `exit=1`, `1` error (line 147:6 type mismatch), `28/40` clean, `12/40` `sorryAx`, `0` `Classical.choice`. **Carbon `431`**: `exit=1`, `17` errors (Lean 4.36 `def` vs `theorem` for `Prop` + type mismatch at line 103:52), `24/40` clean, `16/40` `sorryAx`, `0` `Classical.choice`. Total: **`52/80` clean, `28/80` `sorryAx`**. |
| **3. Evidence Engine v2.1 (`evidence_engine_v2_1/`)** | Pure-stdlib Python engine extending Astra's `v2.0`: `autodiscover.py` (4 zero-hint scanners) + `faults_v2_1.py` (all 6 formal faults from `Evidence/Faults.lean` + `sealedB` + `owedCount` + `Evidence.core`) + `run_ee_v2_1.py` + `test_ee_v2_1_controls.py` | **`14/14` formal controls PASS** (`-P -B == -P -B -O` byte-identical!), **`28/28` byte-exact parity** with Astra's `baseline.json`, **100% zero-hint auto-discovery** of Carbon `429`/`433` `phi_slice_q`, Q-Forge `429 -> 109` inflation + `c77_cubin_sha256`, and Atlas Waves `107`/`108` (`2,558/2,560` mismatches, `>= 1,790` incompatible under any permutation!), plus full live audit of **`V72.7` 3-GPU (RTX 3090 + RTX 3080 Ti + Colab Tesla T4) + `LanternChecks` + Astralis `000001..000017` (`84/84` files, `0` errors)**! |

---

## 1. Hardened Lean `v4.36.0` `Checks/` Suite — All 5 Hardening Upgrades Over `Cyphrme/factoring-trust`

Our standalone zero-Mathlib `Checks/` library (`lantern_checks_suite/Checks/`) upgrades `Cyphrme/factoring-trust`'s `Checks/` pattern with all 5 hardening fixes identified in our audit:

1. **Module-Root Ownership (Closing Namespace Spoofing):** `ownedByMathModule` checks `env.getModuleIdxFor? n` against `LanternCore.*` rather than checking the declaration's string prefix — verified live by **NegTest B**, which injected `namespace Checks opaque spoofedEscape : Nat := 0 end Checks` inside `LanternCore/V727V210V211Proofs.lean` and was immediately refused by `#trust_escape_scan`.
2. **Full `ci.isUnsafe` + `opaque`/`partial` + `@[implemented_by]` + `@[extern]` + `@[csimp]` Scanning:** Verified live by **NegTest E** (`@[implemented_by]` refused) and **NegTest B** (`opaque` refused).
3. **Constructive Ceiling Enforcement (`#axiom_scan_constructive_modules`) + Per-Theorem JSON Tagging:** Enforces ZERO `Classical.choice` across all four constructive modules (`V724Soundness`, `V7241Spectral`, `V725AffineMultiAnchor`, `V727V210V211Proofs` — verified live by **NegTest D**) while honestly recording the exact `6/41` historical `Classical.choice` theorems (`Build5Soundness.{absInt_mul, c2_scale_homogeneity, c2_zero_mean_omission_bound, page_dev_bound}`, `V726V28Proofs.{v28_abel_prefix_ge_zero, v28_abel_prefix_nonneg}`) in `formal_checks_graph.json`.
4. **`Meta.whnfR` Anti-Alias & Bundled-Struct Unpacking (`Checks/Hypotheses.lean`):** Peels transparent `abbrev` aliases and inspects bundled `Prop` fields on structures — verified live by **`GateTest 1`**, which exposed `SecretOraclePremise` hidden behind `abbrev InnocentAlias`.
5. **Direct Compiler-Verified JSON Export (`#export_formal_graph "formal_checks_graph.json"`):** Replaces fragile Python regex scraping of `#print axioms` with direct `Lean.collectAxioms` + `Meta.whnfR` compiler JSON output ingested straight into Evidence Engine v2.1.

### Negative-Control Summary (`9/9` Actively Refused)
- **4/4 In-Build `Checks.GateTests`:** `whnfR` alias sneak, `Classical.choice` detector, `corePathViolations`, and `ownedByMathModule` module-root isolation.
- **5/5 Live `/dev/shm` `lake build Checks` Compilation Traps:**
  - `NegTest A`: `sorry` injected into `V727V210V211Proofs.lean` → **REFUSED** (`-DwarningAsError=true` + `sorryAx`).
  - `NegTest B`: `namespace Checks opaque spoofedEscape` inside `V727V210V211Proofs.lean` → **REFUSED** (`#trust_escape_scan`).
  - `NegTest C`: `axiom neg_custom_oracle : False` → **REFUSED** (`#no_project_axioms`).
  - `NegTest D`: `Classical.em` injected into constructive module `V727V210V211Proofs.lean` → **REFUSED** (`#axiom_scan_constructive_modules`).
  - `NegTest E`: `@[implemented_by neg_fast]` → **REFUSED** (`#trust_escape_scan`).

---

## 2. Live Lean `v4.36.0` Kernel Audit of Carbon `427` & `431` (Resolving Astra's Open Formal Gap)

In Astra's `Evidence_Engine_v2.md`, Carbon's `427` and `431` PureInit Lean 4.36 files had `lean_kernel_executed_locally: false` and remained `OPEN` awaiting Cobalt's live Lean `v4.36.0` kernel run. Running unmodified read-only `lean -DwarningAsError=true` on the SHA-256-verified archived copies from `Evidence_Engine_v2.zip` (`26f96c33...`) produced:

| Archived File (Untouched) | SHA-256 Prefix | Exit Code | Compiler Errors | Clean Theorems (0 `sorryAx`) | Failing Theorems (`sorryAx`) | `Classical.choice` | First Failure |
|---|---|---:|---:|---:|---:|---:|---|
| `427_Wave142_1R2_PureInit_Lean436_JointCentroid...lean` | `ec5c14096b1c83e4...` | `1` | `1` | `28 / 40` | `12 / 40` | `0 / 40` | Line `147:6`: `Type mismatch` |
| `431_Wave142_1R2_PureInit_Lean436_IntervalBox...lean` | `c8ed4cd725179729...` | `1` | `17` | `24 / 40` | `16 / 40` | `0 / 40` | Line `24:0`: `Definition natSuccNeZero is a proposition; use theorem instead of def` (+ line `103:52` type mismatch) |

**Scientific takeaway for Carbon & Astra:** Zero `Classical.choice` was used anywhere in `427` or `431` (matching Carbon's constructive intent), and `52/80` theorems already pass cleanly, but **`28/80` theorems did not type-check under Lean `v4.36.0`** (`18` errors total). Carbon's next pass can repair those 18 errors in minutes and drop both files directly into our `Checks/` harness for live zero-warning certification.

---

## 3. Evidence Engine v2.1 — Zero-Hint Auto-Discovery, All 6 Formal Faults & `Evidence.core`

### 3.1 Four Zero-Hint Automatic Discovery Scanners (`autodiscover.py`)
1. **Scanner A (Normalized Python AST Fingerprinting):** Computes both exact (docstring-stripped) AND alpha-renamed (parameter/local-variable normalized) structural AST SHA-256 hashes across all `.py` files, catching renamed copy-pasted evaluators (`NC_EE10`) while cleanly rejecting semantic diffs like `+` vs `-` (`NC_EE11`).
2. **Scanner B (Artifact, Digest & Rolling-Snapshot Overlap Scanner):** Finds byte-exact duplicate files, shared 64/96/128/256-bit hex digests across JSON receipts, and rolling-snapshot record multiplicity inflation (`appearances > distinct`).
3. **Scanner C (Global Cross-Stream Nominal-ID Equivocation & Astralis Chain Auditor):** Detects identical nominal IDs carrying conflicting payloads across joined streams (plus exact per-group permutation incompatibility bounds) AND audits Astralis `.astralis/<project>/000001..0000NN` chains (`SHA256SUMS` + `Base manifest SHA-256` links + content-addressed chain root).
4. **Scanner D (Compiler-Verified Lean `formal_checks_graph.json` Ingester):** Direct ingestion from Lean `v4.36.0` compiler metadata — zero regex scraping of proofs.

### 3.2 Live Audit 1 — Astra's `Evidence_Engine_v2` (`99` Unpacked Members, SHA-256 `26f96c33...`)
- **100% Backwards-Compatible v2.0 Parity:** `28/28` claims match Astra's `baseline.json` byte-for-byte (`CHECKED: 5`, `CONDITIONAL: 13`, `OPEN: 7`, `BLOCKED: 3`).
- **Auto-Discovered With Zero Hand-Coded Hints:**
  - Carbon `429` & `433` exact shared `phi_slice_q` AST (`5` cross-file exact AST match groups across `18` scanned `.py` files / `153` functions) → triggers **`accommodatedPart`** (`QUARANTINED_ACCOMMODATED`) on claimed independent oracle corroboration!
  - Q-Forge `4` rolling comparator snapshots (`429` appearances of `109` distinct records = `320` repeats, inflation ratio `0.745921`) → triggers **`inflatedPart`** (`QUARANTINED_INFLATED`) on `snapshot`!
  - Q-Forge `6` search receipts sharing identical `c77_cubin_sha256` binary digest!
  - Atlas Waves `107` (`208`) vs `108` (`213`) global nominal-ID equivocation: `2,560` overlapping IDs, **`2,558` exact payload mismatches**, only `2` matches, and **`1,790` incompatible even under arbitrary per-seed permutation** → triggers global **`equivocal`**!
  - Live Lean `v4.36.0` Carbon `427`/`431` receipt → triggers **`unentailedPart` (`lean_sorryAx_in_every_route`) + `shadowed`** (`QUARANTINED_SHADOWED`)!

### 3.3 Live Audit 2 — Project Lantern `V72.7` (3-GPU) + `LanternChecks` + Astralis `000001..000017`
- **Bound Artifacts Auto-Discovery:** Automatically verified `c098c9718d26638f` shared across RTX 3090 == RTX 3080 Ti (`desktop_exact_referee_v72_7_626heads.json`) and Colab Tesla T4 (`SUMMARY_RECEIPT_Tesla_T4_Qwen2_5_3B_D128_20261228T100830Z.json`), plus `d1a9bdb09b72f341` / `06936217f0edd566` exact sealer parity across RTX 3090 == RTX 3080 Ti.
- **Astralis Chain `000001..000017`:** `17/17` checkpoints intact, `84/84` hashed files verified, `11/11` `Base manifest SHA-256` links verified, `0` positional base forks, content-addressed chain head:
  `368a6a1d5195797fff5062ee9b74481d16b69e81e3be7327d238c18d9bf48e89`.
- **`Evidence.core` Surgical Verdict:**
  - **Certified in `Evidence.core` (`3/3` deterministic claims, `0` faults):**
    - `claim.lean_41_flagships_kernel_verified` (`41/41` flagships, `35` constructive + `6` `Classical.choice`, `0` `sorryAx`),
    - `claim.v72_7_3gpu_parity_and_referee` (RTX 3090 == RTX 3080 Ti == Tesla T4, `626/626` Codex Desktop `src/linear.py` PASS, `399.65×` live T4 GPU sealer speedup on real `Qwen2.5-3B-Instruct`),
    - `claim.astralis_chain_unbroken` (`000001..000017`, `84/84` files).
  - **Held Outside `Evidence.core` (`HOLD_OPEN`):**
    - `claim.real_v72_production_gate` (`external.observer.custody = MISSING`; `NC_EE14` proves internal GPU receipts cannot self-corroborate past `unentailedPart` + `accommodatedPart`).

### 3.4 Positive & Negative Controls (`14/14` PASS, `-P -B == -P -B -O` Byte-Identical)
`NC_EE01` (`circularPart` + core salvage), `NC_EE02` (`shadowed_join`), `NC_EE03` (`equivocal` `collision_not_union_closed`), `NC_EE04` (`alternative_not_fault` positive control), `NC_EE05` (`unentailedPart` scope + `sorryAx`), `NC_EE06` (`inflatedPart` + `inflated_anti`), `NC_EE07` (`accommodatedPart` + `accommodated_mono`), `NC_EE08` (`sealedB` unfalsifiability), `NC_EE09` (`Evidence.core` unique greatest fault-free subset), `NC_EE10` (alpha-renamed AST catches renamed evaluator), `NC_EE11` (different arithmetic rejected), `NC_EE12` (Astralis tamper + Base-SHA mismatch rejected), `NC_EE13` (Astra v2.0 `28/28` byte-exact parity), `NC_EE14` (`Real V72 = HOLD` immune to internal self-corroboration).

---

## 4. Clean-Room Replay & Next Immediate Launch Targets

Run `./REPLAY_BACKBONE.sh` inside any unpacked copy of this archive (with Lean `v4.36.0` + Python `3.10+` on `PATH`) to verify `SHA256SUMS`, zero-`407`, `lake build Checks` (`-DwarningAsError=true`), `14/14` Evidence Engine v2.1 controls (`-P -B == -P -B -O`), and live `lantern_v72_7_graph_v2_1.json` binding verification!

**Ready Next (Protected by This Backbone From Line 1):**
1. **Project Lantern `V72.8` — Sub-Linear Dyadic MMR KV-Tree (`Log/BoundaryIff.lean` + `Log/MMR.lean`):** Associative `O(D)` / `O(D^2)` bounding-box & parallel-covariance dyadic peak merges breaking the linear-in-$P$ scan barrier (`O(\log P)` top-down exact branch-and-bound + `O(\log P)` amortized incremental append, immediately audited by `Checks/` and `Evidence Engine v2.1`!).
2. **Lantern `v2.12` Beyond $|T|=2^{38}$:** Extend 3-limb deep arithmetic to close our two verified $T=2^{50}$ and $T=2^{60}$ `HOLD` witnesses with constructive Lean `v4.36.0` proofs verified under `#axiom_scan_constructive_modules`.
3. **Carbon `427` & `431` Lean `v4.36.0` Repair:** Carbon can now fix the 18 exact compiler errors pinned in `carbon_427_431_live_lean436_receipt.json` and run them through `Checks/` for zero-`sorryAx` certification.
