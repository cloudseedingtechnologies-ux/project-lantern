# Project Lantern V72.12 — Lean 4 (`v4.36.0`) Machine-Checked Proofs Report (2-Level Super-Page Pruning, Parallel Thresholding, Attack-10 `2^-149` Grid & Carbon `±127 → ±130`)

- **Toolchain**: `leanprover/lean4:v4.36.0` (strictly `Init`-only, zero Mathlib, `-DwarningAsError=true`, `relaxedAutoImplicit = false`)
- **Verification Command**: `export PATH="/home/research/.elan/toolchains/leanprover--lean4---v4.36.0/bin:$PATH" && cd /opt/lantern/scratch/v72_12_break_dense_gqa_2026-12-28/lean_v72_12 && taskset -c 0 nice -n 19 lake build Checks` (strictly 1 CPU core, zero GPU)
- **Flagship Count**: **`89`** compiler-verified public flagship theorems across **`13`** `LanternCore` modules (`77` prior flagships across `12` existing modules preserved 100% untouched + **`12` new V72.12 constructive flagships** in `LanternCore/V7212SuperPageAndTick127.lean`)
- **Compiler Evidence Graph**: `formal_checks_graph_v72_12.json` (and `formal_checks_graph.json`), SHA-256 `b43a53af4db91de0a61667c3c7b4a2f4e0ee33f4262edb4b1362e26e781902e5` (`35,793` bytes)
- **Meta-Audit Gate Summary (`6/6` JSON Gates + `#hypothesis_scan` + `4/4` `GateTests`)**:
  - `roots_guard_init_only_clean`: `true` (`LanternCore` transitively imports ONLY `Init`)
  - `no_project_axioms_clean`: `true` (`0` custom `axiom` declarations)
  - `axiom_scan_standard_clean`: `true` (`0` `sorryAx`, `0` `native_decide` / `Lean.ofReduceBool` / `Lean.trustCompiler`)
  - `axiom_scan_constructive_modules_clean`: `true` (`11/13` modules — including `LanternCore.V7212SuperPageAndTick127` — use **`0` `Classical.choice`**, depending at most on `[propext, Quot.sound]`)
  - `trust_escape_scan_clean`: `true` (`0` `unsafe`, `opaque`/`partial`, `@[implemented_by]`, `@[extern]`, `@[csimp]`)
  - `hypothesis_scan`: `89` flagships verified (`whnfR` + bundled-struct unpacked), `5` explicitly separated domain hypothesis heads accounted for (`SealContainmentPremise`, `Gate32Certificate`, `WidthExecutionPremise`, `V7212TwoLevelSealPremise`, `V7212TwoLevelGateCertificate`)
  - `core_path_guard_clean`: `true` (`13` `LanternCore` headline modules strictly self-contained)
  - `Checks.GateTests`: `4/4` negative self-tests actively refused synthetic violations
- **Standing Guardrails & Claim Separation**: `Real V72 = HOLD`, `#426` paused, zero quarantined legacy paths, zero local GPU execution, and mathematical kernel-verified theorems are strictly separated from CPU replay observations and unmeasured live-GPU runtime throughput projections. Honest negative results and trust-boundary catches (`v72_12_unsound_superpage_seal_breaks_gate_witness`, `farkas_dual_obstruction_certificate_sound`, and `tick127_contiguous_130_and_tick131_honest_barrier`) are preserved as first-class machine-checked theorems.

---

## 1. New Theorems Catalog (`12` Constructive Flagships in `LanternCore/V7212SuperPageAndTick127.lean`)

### Part A — V72.12 2-Level Dyadic Super-Page Pruning & Parallel Threshold Selection (`6` Flagships)

| # | Qualified Theorem Name | Exact Statement Meaning | Kernel Axioms |
|---:|---|---|---|
| 1 | `LanternV7212SuperPageAndTick127.superpage_axis_box_encloses_all_children` | For any query vector `q ∈ ℤ^D` (arbitrary positive, negative, or zero coordinate signs), any non-empty group `G = p0 :: pRest` of child page coordinate boxes `[k_{min,p,c}, k_{max,p,c}]`, any child page `pBox ∈ G`, and any token key `K_t` in `pBox`, the super-page coordinate hull `hullG = superpageAxisHull p0 pRest` preserves dimension `q.length`, coordinatewise encloses `pBox`, contains `K_t`, satisfies `boxScoreLo q hullG ≤ boxScoreLo q pBox` and `boxScoreHi q pBox ≤ boxScoreHi q hullG`, and encloses `boxScoreLo q hullG ≤ dotVec q K_t ≤ boxScoreHi q hullG`. | `[propext, Quot.sound]` (`0 sorryAx`, `0 Classical.choice`) |
| 2 | `LanternV7212SuperPageAndTick127.global_max_lower_bound_from_hot_and_superpages` | Proves `M_lo := max(max_{t ∈ hot} s_{lo,t}, max_G S_lo(G)) ≤ M_true = max_t s_t`, and therefore for every super-page `[S_lo, S_hi]` and every token score `s_t ∈ [S_lo, S_hi]`, `s_t - M_true ≤ min(0, S_hi - M_lo) ≤ S_hi - M_lo` and `W(s_t - M_true) ≤ W(S_hi - M_lo)` for every monotone weight map `W : Int → Int` without touching child pages. | `[propext, Quot.sound]` (`0 sorryAx`, `0 Classical.choice`) |
| 3 | `LanternV7212SuperPageAndTick127.superpage_zero_center_omission_and_needle_safety` | Via constructive arbitrary-dimension Cauchy-Schwarz and Minkowski triangle inequality over `ℤ^d`, proves that replacing a pruned super-page `G` by zero center `vecZero d` incurs exact Euclidean `L_2` norm error `‖∑_{p ∈ G} ∑_{t ∈ p} w_t (V_t - 0)‖_2^2 ≤ (U_sup * v_{max,sup}(G))^2` where `v_{max,sup}(G) = max_{p ∈ G} v_{max,p}`, AND proves **needle non-miss safety**: any buried needle token `K_needle` in `G` with score `> tau_box` forces `boxScoreHi q hullG ≥ dotVec q K_needle > tau_box`, refuting `boxScoreHi q hullG ≤ tau_box`. | `[propext, Quot.sound]` (`0 sorryAx`, `0 Classical.choice`) |
| 4 | `LanternV7212SuperPageAndTick127.parallel_threshold_partition_budget_sound` | For any candidate page list `pages` (`0 ≤ p.err ≤ p.cost`) and any threshold `tau` (from parallel binary search or any heuristic), partitioning into active `A = {p : tau < p.cost}` and omitted `O = {p : p.cost ≤ tau}` is exact, strictly disjoint, covers `pages` with `|A| + |O| = |pages|` and exact total cost conservation, is monotone in `tau ≤ tau'`, and guarantees `sumPageCosts O ≤ B → sumPageErrs O ≤ B` independent of selection order. | `[propext, Quot.sound]` (`0 sorryAx`, `0 Classical.choice`) |
| 5 | `LanternV7212SuperPageAndTick127.v72_12_two_level_budget_composition_sound` | Composes super-pruned (`ESup`) + fine-omitted (`EFine`) + active (`EAct`) + hot (`EHot`) + output rounding (`EOut`) error bounds with explicit separation of `V7212TwoLevelSealPremise` (`grant`) vs `V7212TwoLevelGateCertificate` (`definitional`): proves `errZYNorm ≤ E_tot`, `10 * E_tot ≤ yNorm`, `10 * errZYNorm ≤ yNorm` (`11 E_tot ≤ ‖z‖_2 → 10 ‖z - y‖_2 ≤ ‖y‖_2`), and `yNorm = 0 → E_tot = 0 ∧ errZYNorm = 0`. | `[propext, Quot.sound]` (`0 sorryAx`, `0 Classical.choice`) |
| 6 | `LanternV7212SuperPageAndTick127.v72_12_unsound_superpage_seal_breaks_gate_witness` | Honest trust-boundary separation witness: exhibits `st_bad` (`ESup = 0` vs true `eSup = 20`) passing `V7212TwoLevelGateCertificate` (`11 * 1 ≤ 110`) while violating `V7212TwoLevelSealPremise` and failing `10 * errZYNorm ≤ yNorm` (`200 > 90`). | `[propext, Quot.sound]` (`0 sorryAx`, `0 Classical.choice`) |

### Part B — Machine-Checked Core Algebraic Lemmas of Carbon's Seven-Bin `±127 → ±130` Breakthrough & Attack-10 (`6` Flagships)

| # | Qualified Theorem Name | Exact Statement Meaning | Kernel Axioms |
|---:|---|---|---|
| 7 | `LanternV7212SuperPageAndTick127.unimodular_unitriangular_shear_preserves_rank` | Any unitriangular integer row operation `R_i ← R_i + c * R_j` (`i ≠ j`, `c ∈ ℤ`) is bijective on `ℤ^n` with explicit inverse `R_i ← R_i - c * R_j`, satisfies `(E_{ij}(c) M) v = E_{ij}(c) (M v)`, preserves exact zero kernel / linear independence (`M v = 0 ↔ (E_{ij}(c) M) v = 0`), preserves exact integer entry divisibility (`d ∣ M ↔ d ∣ E_{ij}(c) M`), preserves any alternating row-linear determinant functional by unit `+1`, and every `n × n` unit lower-triangular integer matrix `L` satisfies recursive Laplace `detMat n L = 1`. | `[propext, Quot.sound]` (`0 sorryAx`, `0 Classical.choice`) |
| 8 | `LanternV7212SuperPageAndTick127.mixed_multiplicity_hermite_root_count_164_gt_163` | Proves the general multi-node Hermite polynomial root-multiplicity degree theorem in `ℤ[X]` via exact Horner synthetic division and coprime linear-factor transfer (`P.length ≤ sumHermiteMult specs → hasNonZero P = false`), instantiates Carbon's `13`-node `±127` mixed-multiplicity spec (`5 * 12 + 8 * 13 = 164 > 163`) forcing every degree-`≤ 163` vanishing combination to vanish identically, and proves strict ascending-degree echelon linear independence (`c * B_top + R_lower = 0 → c = 0 ∧ R_lower = 0`). | `[propext, Quot.sound]` (`0 sorryAx`, `0 Classical.choice`) |
| 9 | `LanternV7212SuperPageAndTick127.bernstein_convex_hull_enclosure_on_unit_interval` | Constructively proves exact binomial partition of unity `∑_{k=0}^d C(d,k) n^k (D-n)^{d-k} = D^d` (`D > 0`, `0 ≤ n ≤ D`), Bernstein convex-hull enclosure `(min_k b_k) * D^d ≤ P̃(n, D) ≤ (max_k b_k) * D^d`, and variation range bound `|P̃(n_1, D) - P̃(n_2, D)| ≤ (max_k b_k - min_k b_k) * D^d` grounding exact integer de Casteljau Bernstein primitive bounds. | `[propext, Quot.sound]` (`0 sorryAx`, `0 Classical.choice`) |
| 10 | `LanternV7212SuperPageAndTick127.farkas_dual_obstruction_certificate_sound` | Constructive exact rational Farkas duality over `ℤ`: if `w_r ≥ 0` (`r < R`) satisfies `∑_{r < R} w_r H_j(x_r) = 0` (`j < J`) and `∑_{r < R} w_r G(x_r) > B * ∑_{r < R} w_r` (`B ≥ 0`), then `0 < ∑ w_r`, and for **every** rational linear combination `c_j = c_num_j / q_c` (`q_c > 0`), `q_c * B < max_{r < R} |q_c G(x_r) + ∑_j c_num_j H_j(x_r)|` with an explicit constructive witness index `r < R` (`0 < w_r`), plus Carbon's `3562274 > 1000000` (`≥ 3.562274 > 1`) uniform-`p = 12` margin. | `[propext, Quot.sound]` (`0 sorryAx`, `0 Classical.choice`) |
| 11 | `LanternV7212SuperPageAndTick127.exact_2m149_grid_cancellation_preserves_2m54_needle` | Formalizes Mission (5) Attack-10 at exact scale `2^149`: summing `[+2^149, 2^95, -2^149]` in a `128`-token page yields exact sum `2^95` (`2^-54`), exact `128`-token centroid `2^88` (`2^-61`, exact IEEE-754 binary32 normal `2^23 * 2^65` with exponent `-61 ∈ [-126, 127]`, zero division remainder, `delta_v = 0`, zero `128`-token residual sum), and algebraic order invariance `(a + eps) + (-a) = eps`, whereas `53`-bit significand truncation and round-to-nearest-even (`ULP = 2^97` on `[1, 2)`) lose `2^-54` to `0 ≠ 2^95`. | `[propext]` (`0 sorryAx`, `0 Classical.choice`, `0 Quot.sound`) |
| 12 | `LanternV7212SuperPageAndTick127.tick127_contiguous_130_and_tick131_honest_barrier` | Proves contiguous signed-tick interval closure `[-126, 126] ∪ {±127} ∪ {±128, ±129, ±130} = [-130, 130]` (`1,520 + 1 = 1,521` positive ticks → `3,043` signed ticks), AND proves the honest algebraic growth barrier at `T = ±131`: `126 * 127^156 < 131^156` and `24 * 1000000 * 127^156 < 191109 * 131^156` (`> 24 > 1` on degree-`155` Row 4). | `[propext, Quot.sound]` (`0 sorryAx`, `0 Classical.choice`) |

---

## 2. Claim Ceiling & Scope Boundaries

1. **Formal Kernel Scope vs. Live Hardware Scope**: The `89` flagship theorems in `LanternCore` are kernel-verified mathematical theorems over exact integers, polynomial rings `ℤ[X]`, and rational cleared-denominator inequalities. They certify mathematical soundness of V72.12 2-level axis-box pruning, parallel threshold partitioning, `2^-149` fixed-point cancellation, and the core algebraic lemmas underlying Carbon's `±127 → ±130` certificate; they do **not** measure live GPU wall-clock latency or supersede parent centered-reader transfer lemmas.
2. **Honest Boundaries Preserved**:
   - `v72_12_unsound_superpage_seal_breaks_gate_witness` formally demonstrates that `V7212TwoLevelGateCertificate` cannot substitute for `V7212TwoLevelSealPremise`.
   - `farkas_dual_obstruction_certificate_sound` and `tick127_contiguous_130_and_tick131_honest_barrier` preserve both the uniform-`p = 12` single-row obstruction at `T = ±127` and the degree-`151..163` scaling boundary (`> 24 > 1`) at the new first omitted prime tick `T = ±131`.

---

## 3. File Manifest & Exact SHA-256 Hashes (`lean_v72_12`)

- `LanternCore/V7212SuperPageAndTick127.lean` (`125,020` B): `7ae9567b51a084d41a4fc079f58dc7b49a588aa56aaf678da4a0c3d15642654e`
- `LanternCore.lean` (`484` B): `adbc2cea07b870fa94a5c9b12711739a48e0f498e1f5fa2b1b5bd84c549f61f7`
- `Checks.lean` (`12,639` B): `0b7d12d2c2e17d47eaf08a6f535c3355b6d0673c77a5ac9e58936e59663458d4`
- `Checks/TrustAudit.lean` (`7,063` B): `0e8561bc32a06256ab8414da5e4180f6645c6f83dd4820074cbc7a54d79a25b7`
- `Checks/CorePath.lean` (`2,848` B): `a58c0b614d29d4bef05b995799baed29e89ab1013f1ce4bc6e787f637110e618`
- `formal_checks_graph_v72_12.json` (`35,793` B): `b43a53af4db91de0a61667c3c7b4a2f4e0ee33f4262edb4b1362e26e781902e5`
- `formal_checks_graph.json` (`35,793` B): `b43a53af4db91de0a61667c3c7b4a2f4e0ee33f4262edb4b1362e26e781902e5`
- `formal_checks_graph_v72_11.json` *(preserved untouched)* (`28,502` B): `e4530cdc7cf23b5c215062c35e5b881503c458a05f8630ee40f8c862f2b87eb4`
