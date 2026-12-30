# Project Lantern V72.11 — Lean 4 (`v4.36.0`) Machine-Checked Proofs Report (`PROOF.md` + `COBALT.md`)

- **Toolchain**: `leanprover/lean4:v4.36.0` (strictly `Init`-only, zero Mathlib, `-DwarningAsError=true`, `relaxedAutoImplicit = false`)
- **Verification Command**: `taskset -c 0 nice -n 19 lake build Checks` (strictly 1 CPU core, zero GPU)
- **Flagship Count**: `77` compiler-verified public flagship theorems across `12` `LanternCore` modules (`60` prior flagships preserved 100% untouched + `17` new V72.11 constructive flagships)
- **Compiler Evidence Graph**: `formal_checks_graph_v72_11.json` (and `formal_checks_graph.json`), SHA-256 `e4530cdc7cf23b5c215062c35e5b881503c458a05f8630ee40f8c862f2b87eb4` (`28,502` bytes)
- **Meta-Audit Gate Summary**:
  - `roots_guard_init_only_clean`: `true` (`LanternCore` transitively imports ONLY `Init`)
  - `no_project_axioms_clean`: `true` (`0` custom `axiom` declarations)
  - `axiom_scan_standard_clean`: `true` (`0` `sorryAx`, `0` `native_decide` / `Lean.ofReduceBool` / `Lean.trustCompiler`)
  - `axiom_scan_constructive_modules_clean`: `true` (`10/12` modules — including all 3 new V72.11 modules — use `0` `Classical.choice`, depending at most on `[propext, Quot.sound]`)
  - `trust_escape_scan_clean`: `true` (`0` `unsafe`, `opaque`/`partial`, `@[implemented_by]`, `@[extern]`, `@[csimp]`)
  - `hypothesis_scan`: `77` flagships verified (`whnfR` + bundled-struct unpacked), `3` explicitly separated domain hypothesis heads registered (`SealContainmentPremise`, `Gate32Certificate`, `WidthExecutionPremise`)
  - `core_path_guard_clean`: `true` (`12` `LanternCore` headline modules strictly self-contained)
  - `Checks.GateTests`: `4/4` negative self-tests actively refused synthetic violations
- **Standing Guardrails**: `Real V72 = HOLD`, `#426` paused, zero quarantined `407` paths, proofs strictly separated from numerical observations, and honest boundary/negative catches preserved as machine-checked theorems.

---

## 1. New Theorems Catalog (`17` Constructive Flagships Across `3` New Modules)

### A. `LanternCore/AbelPrefix.lean` (`5` theorems — Astra v2.4 `PROOF.md`, `abel.py`, `checkroot.py`)

| # | Qualified Theorem Name | Exact Statement Meaning | Kernel Axioms |
|---:|---|---|---|
| 1 | `LanternAbelPrefix.abel_prefix_with_boundary_sound` | For any non-empty coefficient column `cs` and `bs = abelPrefixDropLast cs`, proves `bs.length + 1 = cs.length`, exact coefficient decomposition `addToLast (listSum cs) (mulOneSubXAux 0 bs) = cs` in `ℤ[X]`, and exact homogeneous (`homEval cs u s`) and univariate (`polyEval cs u`) Abel identities with explicit terminal boundary term `(listSum cs) * u ^ (cs.length - 1)`. | `[propext, Quot.sound]` (`0 sorryAx`, `0 Classical.choice`) |
| 2 | `LanternAbelPrefix.abel_general_weight_summation_by_parts` | General discrete summation by parts `∑ c_j W(j) = ∑ b_j (W(j) - W(j+1)) + (listSum cs) * W(m)` for ANY weight sequence `W : Nat → Int` (covering transcendental/real exponential grids `W(j) = exp((j-128)q/512)`), plus exact terminal boundary cancellation when `listSum cs = 0`. | `[propext, Quot.sound]` (`0 sorryAx`, `0 Classical.choice`) |
| 3 | `LanternAbelPrefix.abel_zero_sum_terminal_cancellation` | When `listSum cs = 0`, the terminal boundary term vanishes identically (`mulOneSubXAux 0 bs = cs`, `homEval cs u s = (s - u) * homEval bs u s`, `polyEval cs u = (1 - u) * polyEval bs u`), and any non-zero zero-sum column (`hasNonZero cs = true`) has `2 ≤ cs.length` and yields a non-zero quotient (`hasNonZero bs = true`). | `[propext, Quot.sound]` (`0 sorryAx`, `0 Classical.choice`) |
| 4 | `LanternAbelPrefix.abel_iterated_difference_extraction_sound` | Iterated / repeated `(1 - u)^p` and `(s - u)^p` factor extraction: whenever `iterAbelExtract p cs = some bs`, all `p` trailing zero-sum boundary terms cancel (`bs.length + p = cs.length`), `iterMulOneSubX p bs = cs` (matching `checkroot.py`'s `(1 - X)^p u` inverse check), `homEval cs u s = (s - u)^p * homEval bs u s`, and `polyEval cs u = (1 - u)^p * polyEval bs u`. | `[propext, Quot.sound]` (`0 sorryAx`, `0 Classical.choice`) |
| 5 | `LanternAbelPrefix.abel_v24_selector_and_factor_shrink_sound` | Formalizes `abel.py`'s `prefix(col, layers)` greedy `‖b‖_1 / 31^p` order selector with `normCap` (`2^30`) and `layers` (`13`): proves `p_sel ≤ layers`, `l1Norm bs_sel ≤ normCap`, exact algebraic value invariance across all `u, s`, immediate stop `(0, cs)` when `listSum cs ≠ 0`, and `31 * |s - u| ≤ s → 31^p_sel * |(s - u)^p_sel| ≤ s^p_sel` (`|1 - X| ≤ 1/31` contraction). | `[propext, Quot.sound]` (`0 sorryAx`, `0 Classical.choice`) |

### B. `LanternCore/OutwardInterval.lean` (`7` theorems — Astra v2.4 `PROOF.md`, `poly.py`, `numeric.py`)

| # | Qualified Theorem Name | Exact Statement Meaning | Kernel Axioms |
|---:|---|---|---|
| 6 | `LanternOutwardInterval.outward_signed_interval_mul_sound` | Full 4-endpoint (`min4`/`max4` of `l*dl, l*dh, h*dl, h*dh`) signed interval multiplication and outward `(divFloor · Q, divCeil · Q)` rounding (`Q > 0`) soundly enclose `x * y` across all sign combinations (including zero-straddling intervals) at arbitrary positive real-grid scales `S_x, S_y > 0`, with ordered output endpoints `out.1 ≤ out.2`. | `[propext, Quot.sound]` (`0 sorryAx`, `0 Classical.choice`) |
| 7 | `LanternOutwardInterval.delta_pair_fixed_sign_sound_and_straddle_boundary` | Proves `poly.py`'s 2-branch `delta_pair` shortcut (`deltaPairFast`) equals full 4-corner `outwardMul4` identically whenever `[dl, dh]` has fixed sign (`0 ≤ dl ∨ dh ≤ 0`, matching `PROOF.md`: *"Signs are fixed for nonzero q"*), AND preserves an explicit zero-straddling boundary catch (`[-10, 10] × [-1, 2]`: `outwardMul4 = (-20, 20)` vs `deltaPairFast = (-10, 10)`, missing `(-10)*2 = -20`). | `[propext, Quot.sound]` (`0 sorryAx`, `0 Classical.choice`) |
| 8 | `LanternOutwardInterval.signed_linear_comb_enclosure_sound` | Outward signed linear combinations (`scaleLo`/`scaleHi` + sum + symmetric error allowance `± err` + outward `divFloor`/`divCeil` by `W > 0`) soundly enclose `∑ c_i x_i` at scale `S` and `val_true` at scale `S * W`. | `[propext, Quot.sound]` (`0 sorryAx`, `0 Classical.choice`) |
| 9 | `LanternOutwardInterval.box_32corner_delivered_word_rel_err_sound` | Pure mathematical containment theorem (separated from integer bit-width): via `99 * (100 * ||U*N - D*z||_2^2 - ||U*N||_2^2) = ||99*U*N - 100*D*z||_2^2 - ||10*D*z||_2^2`, 1D quadratic endpoint convexity, and constructive 4D Cauchy-Schwarz Lorentz-cone convexity, proves that `Gate32Certificate U box z` (testing `d ∈ {dLo, dHi}` × 4 coordinate endpoint maxima, covering all `32` vertices of the 5D box) + `SealContainmentPremise S box truth` imply `0 < truth.d`, `100 * ||z - y||_2^2 ≤ ||y||_2^2` at EVERY interior point of the 5D box, and `truth.n = 0 → z = 0`. | `[propext, Quot.sound]` (`0 sorryAx`, `0 Classical.choice`) |
| 10 | `LanternOutwardInterval.outward_execution_width_1023bit_sound` | Pure integer execution bit-width theorem (separated from real containment and sealing): proves `W18 = 4^18 * 18! < 2^89`, shifted Horner slots `< 2^511`, unrounded Q192 × Q128 `delta_pair` products `< 2^358` (`< 2^365`), and under `WidthExecutionPremise box z`, all 32-corner gate squared accumulators fit `< 2^800 < 2^1023` (`FitsMagBits 1023`). | `[propext, Quot.sound]` (`0 sorryAx`, `0 Classical.choice`) |
| 11 | `LanternOutwardInterval.separated_seal_containment_width_composition` | Modular composition keeping `SealContainmentPremise` (`grant`), `Gate32Certificate` (`definitional`), and `WidthExecutionPremise` (`arithmetic`) explicitly separated as distinct hypotheses: `SealContainmentPremise + Gate32Certificate` certify `100 * ||z - y||_2^2 ≤ ||y||_2^2`, while `WidthExecutionPremise` independently certifies `1023`-bit meter non-overflow. | `[propext, Quot.sound]` (`0 sorryAx`, `0 Classical.choice`) |
| 12 | `LanternOutwardInterval.unsound_seal_passes_layout_and_gate_witness` | Honest negative / trust-boundary separation witness (`PROOF.md` §1): exhibits `(box_bad, truth_raw, z_deliv)` passing BOTH `WidthExecutionPremise` and `Gate32Certificate (2^133)` while violating `SealContainmentPremise` and violating `100 * ||z_deliv - y_true||_2^2 ≤ ||y_true||_2^2`. | `[propext, Quot.sound]` (`0 sorryAx`, `0 Classical.choice`) |

### C. `LanternCore/HistogramNesting.lean` (`5` theorems — Astra v2.4 `COBALT.md` + `packing.py`)

| # | Qualified Theorem Name | Exact Statement Meaning | Kernel Axioms |
|---:|---|---|---|
| 13 | `LanternHistogramNesting.conditional_subinterval_hull_nesting_preserved` | Preserves the earlier conditional sub-interval hull containment & nesting statement (assuming `L_glob ≤ L_lo, L_hi` and `U_lo, U_hi ≤ U_glob`, alongside the untouched `LanternCore/V729CrossPageCancellation.lean`) directly next to the unconditional repairs. | `[propext, Quot.sound]` (`0 sorryAx`, `0 Classical.choice`) |
| 14 | `LanternHistogramNesting.pre_rounded_subinterval_enclosure_and_widening_witness` | Formalizes Cobalt's rounding exception to "never widens" (`COBALT.md` §2): proves two-stage pre-rounded evaluation (`H-Tight` rounding by `W` before weighting by `p, n` and dividing by `R`) ALWAYS preserves truth containment, sits outside single-stage common-scale `R * W` rounding on identical endpoints (`L_pre ≤ L_cs ∧ U_cs ≤ U_pre`), AND exhibits a constructive strict-widening witness (`L_pre = -2 < -1 = L_cs`, `U_cs = 1 < 2 = U_pre`) explaining the `227,328` Q128-unit full-span debit. | `[propext, Quot.sound]` (`0 sorryAx`, `0 Classical.choice`) |
| 15 | `LanternHistogramNesting.checked_intersection_unconditional_nesting_sound` | Repair 1 (`COBALT.md` §2): for ANY global box `[L_glob, U_glob]` and ANY tight box `[L_tight, U_tight]` both containing `x_true` at scale `S > 0` (with zero prior nesting assumption), `[maxZ L_glob L_tight, minZ U_glob U_tight]` unconditionally passes nonemptiness (`L_int ≤ U_int`), encloses `x_true`, nests inside BOTH boxes, and never widens either box. | `[propext, Quot.sound]` (`0 sorryAx`, `0 Classical.choice`) |
| 16 | `LanternHistogramNesting.common_scale_monotone_hull_unconditional_nesting_sound` | Repair 2 (`COBALT.md` §2): unconditional common-scale theorem! Retaining shared positive denominator `D_common > 0` across moment terms, equal-key pre-cancelled buckets `(p - t, n - t)`, and monotone divided-difference hull `[x_lo, x_hi] ⊆ [g_lo, g_hi]` before ONE final `(divFloor · D_common, divCeil · D_common)` step guarantees BOTH truth enclosure AND unconditional nesting `L_glob_cs ≤ L_tight_cs ∧ U_tight_cs ≤ U_glob_cs`. | `[propext, Quot.sound]` (`0 sorryAx`, `0 Classical.choice`) |
| 17 | `LanternHistogramNesting.cobalt_1m_packed_histogram_arena_sound` | Formalizes Cobalt's 1,048,576-row (`8,192`-page, `13`-level, `257`-key) packed histogram arena (`COBALT.md` §3 & `packing.py`): naive `13 * 257 * 20 = 66,820 > 65,536` (`+1,284` B excess); repaired arena `50,629 + 5,140 = 55,769 ≤ 65,536` (`9,767` B remaining `≥ 4,096` B scratch); and exact unsigned count + signed two's-complement non-overflow across all `13` peak levels (`j < 13`, `n ≤ 2^(7+j)`, `|S| ≤ 128*n`) and the `2^20`-row carry (`n < 2^32`, `-2^31 ≤ S ≤ 2^31 - 1`). | `[propext, Quot.sound]` (`0 sorryAx`, `0 Classical.choice`) |

---

## 2. File Manifest & SHA-256 Hashes (`lean_v72_11`)

- `LanternCore/AbelPrefix.lean` (`30,811` B): `7facef655b513dc7ef678a57bc1b4348769816ac7b7d03962daf77034f5b65dc`
- `LanternCore/OutwardInterval.lean` (`83,001` B): `ef94aa0e99286ded9acc99d688aa5047ddbb2942700e0412d17118aa5163440e`
- `LanternCore/HistogramNesting.lean` (`27,087` B): `712c2862d0b2e651f6639bf428c26f31413e0ab4896632590f1f404b7061712c`
- `LanternCore.lean` (`440` B): `5e279700dd559c61a7d9917b4d59afc43e089490cbf39598940e7402a3c67003`
- `Checks.lean` (`11,273` B): `92307890f71ce669b1eaa0eef6190463d4900c9933141ee117324482a80d2457`
- `Checks/TrustAudit.lean` (`7,022` B): `6844f24bb025cd80d1355f00357ca755517950c4797925654c7424750d8cfd79`
- `Checks/CorePath.lean` (`2,807` B): `316d91db082f2a497650deef2d1a9de785a0cb0fd16604a5a59418ba85fe4b73`
- `formal_checks_graph_v72_11.json` (`28,502` B): `e4530cdc7cf23b5c215062c35e5b881503c458a05f8630ee40f8c862f2b87eb4`
- `formal_checks_graph.json` (`28,502` B): `e4530cdc7cf23b5c215062c35e5b881503c458a05f8630ee40f8c862f2b87eb4`
