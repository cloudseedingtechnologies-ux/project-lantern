import LanternCore
import Checks.Roots
import Checks.TrustAudit
import Checks.Hypotheses
import Checks.CorePath
import Checks.ExportGraph

/-!
# Checks — Master Compile-Time Audit Driver for Project Lantern (`99` Public Flagships + `3` Private Helpers)

Running `lake build` executes:
  1. `#flagship` pinning on all 99 public standalone theorems across all 14 LanternCore modules
     (plus 3 private helper theorems scanned module-wide by gates 3–5).
  2. `#roots_guard` (Init-only zero-Mathlib isolation + lakefile.toml parity).
  3. `#no_project_axioms` (zero custom `axiom` declarations).
  4. `#axiom_scan` (ceiling `[propext, Classical.choice, Quot.sound]`, zero `sorryAx`/`native_decide`)
     + `#axiom_scan_constructive_modules` (12/14 modules strictly ZERO `Classical.choice`!).
  5. `#trust_escape_scan` (module-root filtered, catches `unsafe`, `opaque`/`partial`, `@[implemented_by]`,
     `@[extern]`, `@[csimp]`).
  6. `#hypothesis_scan` (`whnfR`-normalized + bundled-struct unpacking).
  7. `#core_path_guard` (strict `LanternCore.*` closure).
  8. `#export_formal_graph "formal_checks_graph.json"` and
     `#export_formal_graph "formal_checks_graph_v26_v27.json"`.
  9. `Checks.GateTests` (negative self-tests proving our gates actively refuse violations!).
-/

-- ============================================================================
-- 1. Register ALL 99 Public LanternCore Flagship Theorems
--    (All 89 prior flagships preserved untouched + 10 new Astra v2.6 / Neon v2.7 flagships!)
-- ============================================================================

-- Module 1: LanternCore.Build5Soundness (16 theorems)
#flagship LanternBuild5Soundness.exact_11E_gate_sufficiency
#flagship LanternBuild5Soundness.exact_general_tau_gate_sufficiency
#flagship LanternBuild5Soundness.naive_10E_gate_unsound
#flagship LanternBuild5Soundness.absInt_nonneg
#flagship LanternBuild5Soundness.absInt_triangle
#flagship LanternBuild5Soundness.absInt_mul
#flagship LanternBuild5Soundness.c2_interval_pivot_distance_bound
#flagship LanternBuild5Soundness.c2_pivot_shift_identity
#flagship LanternBuild5Soundness.page_pivot_identity
#flagship LanternBuild5Soundness.page_dev_bound
#flagship LanternBuild5Soundness.c2_zero_mean_omission_bound
#flagship LanternBuild5Soundness.common_shift_dd_enclosure
#flagship LanternBuild5Soundness.exact_zero_nonzero_target_impossible
#flagship LanternBuild5Soundness.outward_ratio_enclosure
#flagship LanternBuild5Soundness.two_stage_c2_budget_composition
#flagship LanternBuild5Soundness.c2_scale_homogeneity

-- Module 2: LanternCore.V724Soundness (4 public flagships + 1 private helper)
#flagship LanternV724Soundness.exact_99_100_10_equivalence
#flagship LanternV724Soundness.dual_c2_cauchy_schwarz_min_bound
#flagship LanternV724Soundness.moment_l2_ball_clamp_soundness
#flagship LanternV724Soundness.o_gd_projection_kink_bound

-- Module 3: LanternCore.V7241Spectral (2 public flagships + 2 private helpers)
#flagship LanternV7241Spectral.pow8_spectral_upper_bound
#flagship LanternV7241Spectral.dual_c2_spectral_min_soundness

-- Module 4: LanternCore.V725AffineMultiAnchor (4 theorems)
#flagship LanternV725AffineMultiAnchor.astra_v24_joint_ellipse_cs
#flagship LanternV725AffineMultiAnchor.astra_v24_affine_10pct_exact_fraction
#flagship LanternV725AffineMultiAnchor.astra_v25_multi_anchor_selection_soundness
#flagship LanternV725AffineMultiAnchor.exact_centroid_2m149_grid_monotonicity

-- Module 5: LanternCore.V726V28Proofs (7 theorems)
#flagship LanternV726V28Proofs.v27_boundary_identity_11
#flagship LanternV726V28Proofs.v27_boundary_identity_9
#flagship LanternV726V28Proofs.v28_unimodular_farey_min_denom
#flagship LanternV726V28Proofs.v28_abel_prefix_nonneg
#flagship LanternV726V28Proofs.v28_abel_prefix_ge_zero
#flagship LanternV726V28Proofs.v28_simplex_convex_cone_soundness
#flagship LanternV726V28Proofs.v26_billion_anchor_2term_remainder_bound

-- Module 6: LanternCore.V727V210V211Proofs (8 theorems)
#flagship LanternV727V210V211Proofs.v210_split_weight_high_sign_sound
#flagship LanternV727V210V211Proofs.v210_split_weight_full_sign_sound
#flagship LanternV727V210V211Proofs.v210_exact_square_impossibility
#flagship LanternV727V210V211Proofs.v210_cofactor_positivity
#flagship LanternV727V210V211Proofs.v211_pow2_horner_eliminates_65th_division
#flagship LanternV727V210V211Proofs.v211_m70_slack_check
#flagship LanternV727V210V211Proofs.v211_m94_slack_check
#flagship LanternV727V210V211Proofs.v211_barrett_const_div_exact

-- Module 7: LanternCore.V728AdaptiveMmrTree (10 constructive flagships — ZERO Classical.choice!)
#flagship LanternV728AdaptiveMmrTree.mmr_aabb_interval_merge_sound
#flagship LanternV728AdaptiveMmrTree.mmr_chan_parallel_variance_exact
#flagship LanternV728AdaptiveMmrTree.mmr_chan_parallel_variance_monotone
#flagship LanternV728AdaptiveMmrTree.astra_m2_block_moment_annihilation
#flagship LanternV728AdaptiveMmrTree.astra_10pct_opening_threshold_iff
#flagship LanternV728AdaptiveMmrTree.astra_signed_sum_disjoint_10pct
#flagship LanternV728AdaptiveMmrTree.astra_appendable_suffix_separation
#flagship LanternV728AdaptiveMmrTree.astra_binomial_moment_inversion_m2
#flagship LanternV728AdaptiveMmrTree.direct_bin_histogram_residual_enclosure_sound
#flagship LanternV728AdaptiveMmrTree.adaptive_mmr_subtree_skip_preserves_10pct_gate

-- Module 8: LanternCore.V729CrossPageCancellation (4 constructive flagships — ZERO Classical.choice!)
#flagship LanternV729CrossPageCancellation.same_key_precancel_shrinks_interval_sound
#flagship LanternV729CrossPageCancellation.monotone_divided_diff_subinterval_hull_sound
#flagship LanternV729CrossPageCancellation.outward_knot_avoidance_preserves_containment
#flagship LanternV729CrossPageCancellation.closed_512B_crosspage_zero_pigeonhole_obstruction

-- Module 9: LanternCore.V7291CrewSynergyProofs (5 constructive flagships — ZERO Classical.choice!)
#flagship LanternV7291CrewSynergyProofs.desktop_paired_slack_exclusion_sound
#flagship LanternV7291CrewSynergyProofs.desktop_nearest_vector_weighted_l2_height_bound
#flagship LanternV7291CrewSynergyProofs.packed_k4_k8_outward_logit_enclosure_sound
#flagship LanternV7291CrewSynergyProofs.progressive_k4_k8_vonly_monotone_refinement_sound
#flagship LanternV7291CrewSynergyProofs.astra_v23_sparse_key_exact_grouping_sound

-- Module 10: LanternCore.AbelPrefix (5 constructive flagships — ZERO Classical.choice!)
#flagship LanternAbelPrefix.abel_prefix_with_boundary_sound
#flagship LanternAbelPrefix.abel_general_weight_summation_by_parts
#flagship LanternAbelPrefix.abel_zero_sum_terminal_cancellation
#flagship LanternAbelPrefix.abel_iterated_difference_extraction_sound
#flagship LanternAbelPrefix.abel_v24_selector_and_factor_shrink_sound

-- Module 11: LanternCore.OutwardInterval (7 constructive flagships — ZERO Classical.choice!)
#flagship LanternOutwardInterval.outward_signed_interval_mul_sound
#flagship LanternOutwardInterval.delta_pair_fixed_sign_sound_and_straddle_boundary
#flagship LanternOutwardInterval.signed_linear_comb_enclosure_sound
#flagship LanternOutwardInterval.box_32corner_delivered_word_rel_err_sound
#flagship LanternOutwardInterval.outward_execution_width_1023bit_sound
#flagship LanternOutwardInterval.separated_seal_containment_width_composition
#flagship LanternOutwardInterval.unsound_seal_passes_layout_and_gate_witness

-- Module 12: LanternCore.HistogramNesting (5 constructive flagships — ZERO Classical.choice!)
#flagship LanternHistogramNesting.conditional_subinterval_hull_nesting_preserved
#flagship LanternHistogramNesting.pre_rounded_subinterval_enclosure_and_widening_witness
#flagship LanternHistogramNesting.checked_intersection_unconditional_nesting_sound
#flagship LanternHistogramNesting.common_scale_monotone_hull_unconditional_nesting_sound
#flagship LanternHistogramNesting.cobalt_1m_packed_histogram_arena_sound

-- Module 13: LanternCore.V7212SuperPageAndTick127 (12 constructive flagships — ZERO Classical.choice!)
#flagship LanternV7212SuperPageAndTick127.superpage_axis_box_encloses_all_children
#flagship LanternV7212SuperPageAndTick127.global_max_lower_bound_from_hot_and_superpages
#flagship LanternV7212SuperPageAndTick127.superpage_zero_center_omission_and_needle_safety
#flagship LanternV7212SuperPageAndTick127.parallel_threshold_partition_budget_sound
#flagship LanternV7212SuperPageAndTick127.v72_12_two_level_budget_composition_sound
#flagship LanternV7212SuperPageAndTick127.v72_12_unsound_superpage_seal_breaks_gate_witness
#flagship LanternV7212SuperPageAndTick127.unimodular_unitriangular_shear_preserves_rank
#flagship LanternV7212SuperPageAndTick127.mixed_multiplicity_hermite_root_count_164_gt_163
#flagship LanternV7212SuperPageAndTick127.bernstein_convex_hull_enclosure_on_unit_interval
#flagship LanternV7212SuperPageAndTick127.farkas_dual_obstruction_certificate_sound
#flagship LanternV7212SuperPageAndTick127.exact_2m149_grid_cancellation_preserves_2m54_needle
#flagship LanternV7212SuperPageAndTick127.tick127_contiguous_130_and_tick131_honest_barrier

-- Module 14: LanternCore.V26AdaptiveMoments (10 constructive flagships — ZERO Classical.choice!)
#flagship LanternV26AdaptiveMoments.discrete_holder_power_mean_transfer_19
#flagship LanternV26AdaptiveMoments.power_mean_slack_mass_and_missing_A_counterexample
#flagship LanternV26AdaptiveMoments.v26_truncation_tail_and_schedule_thresholds_sound
#flagship LanternV26AdaptiveMoments.v26_compact_relative_10pct_algebraic_equivalence
#flagship LanternV26AdaptiveMoments.v26_compact_gate_endpoint_convexity_sound
#flagship LanternV26AdaptiveMoments.v26_zero_target_and_tiny_bf16_exclusion_sound
#flagship LanternV26AdaptiveMoments.v26_factor_restoration_and_anchor_shift_enclosure
#flagship LanternV26AdaptiveMoments.v26_hybrid_signed_refinement_box_sound
#flagship LanternV26AdaptiveMoments.v26_nonpositive_denominator_breaks_gate_witness
#flagship LanternV26AdaptiveMoments.v27_causal_nearmiss_deg18_futility_sound

-- Module 15: LanternCore.V7213SlayerSoundness (6 constructive flagships — ZERO Classical.choice!)
#flagship LanternV7213SlayerSoundness.v7213_fp64_hot_shift_outward_narrowing_sound
#flagship LanternV7213SlayerSoundness.v7213_super4_centroid_triangle_radius_sound
#flagship LanternV7213SlayerSoundness.v7213_super4_centroid_omission_rel10_sound
#flagship LanternV7213SlayerSoundness.v7213_sparse_t15_omitted_residual_sound
#flagship LanternV7213SlayerSoundness.v7213_coalesced_dekker_order_invariant
#flagship LanternV7213SlayerSoundness.v7213_centroid_beats_zero_center_superpage_witness

-- Module 16: LanternCore.V7214HbmBreakerSoundness (6 constructive flagships — ZERO Classical.choice!)
#flagship LanternV7214HbmBreakerSoundness.v7214_centroid_tail_fold_sound
#flagship LanternV7214HbmBreakerSoundness.v7214_ogd_head_tail_split_sound
#flagship LanternV7214HbmBreakerSoundness.v7214_aligned_tail_fold_no_underestimate
#flagship LanternV7214HbmBreakerSoundness.v7214_dp4a_cold_fp64_hot_hybrid_interval_sound
#flagship LanternV7214HbmBreakerSoundness.v7214_gqa_shared_t15_mask_noninterference
#flagship LanternV7214HbmBreakerSoundness.v7214_tail_fold_witness_constructive

-- Explicitly separated V72.11 / V72.12 / Astra v2.4 domain hypotheses (seal vs gate vs integer width)
register_hypothesis LanternOutwardInterval.SealContainmentPremise grant
register_hypothesis LanternOutwardInterval.Gate32Certificate definitional
register_hypothesis LanternOutwardInterval.WidthExecutionPremise arithmetic
register_hypothesis LanternV7212SuperPageAndTick127.V7212TwoLevelSealPremise grant
register_hypothesis LanternV7212SuperPageAndTick127.V7212TwoLevelGateCertificate definitional

-- ============================================================================
-- 2. Execute All 7 Compile-Time Meta-Audit Gates & Export JSON for EE v2.3 / V72.12 / V72.13 / V72.14
-- ============================================================================

#roots_guard
#no_project_axioms
#axiom_scan
#axiom_scan_constructive_modules
#trust_escape_scan
#hypothesis_scan
#core_path_guard
#export_formal_graph "formal_checks_graph.json"
#export_formal_graph "formal_checks_graph_v26_v27.json"
#export_formal_graph "formal_checks_graph_v72_13.json"
#export_formal_graph "formal_checks_graph_v72_14.json"

-- ============================================================================
-- 3. Negative Self-Tests (`Checks.GateTests` — "The Gates Actively Refuse!")
-- ============================================================================
namespace Checks.GateTests

open Lean Elab Command

-- Synthetic secret predicate + transparent `abbrev` alias to test Hardening #4 (`whnfR`)!
def SecretOraclePremise (n : Nat) : Prop := n = n
abbrev InnocentAlias (n : Nat) : Prop := SecretOraclePremise n
theorem aliased_sneak (n : Nat) (_h : InnocentAlias n) : n = n := rfl

-- Verify pure gate functions catch synthetic violations right inside `lake build`!
run_cmd do
  let env ← getEnv
  -- Test 1: Hardening #4 (`whnfR`) MUST peel `InnocentAlias` and expose unregistered `SecretOraclePremise`!
  let heads ← liftTermElabM <| Checks.Hypotheses.collectFlagshipHeads ``aliased_sneak
  let unreg := Checks.Hypotheses.unregisteredIn #[] heads
  if !unreg.contains ``SecretOraclePremise then
    throwError "GateTest 1 FAILED: whnfR did not expose SecretOraclePremise behind InnocentAlias! got={heads.toList}"

  -- Test 2: Constructive axiom ceiling MUST actively catch the 3 historical `Classical.choice` theorems!
  let choiceBad ← Checks.TrustAudit.mathAxiomViolationsM Checks.TrustAudit.constructiveAllowedAxioms none
  if !choiceBad.any (fun p => p.1 == ``LanternBuild5Soundness.c2_zero_mean_omission_bound && p.2 == ``Classical.choice) then
    throwError "GateTest 2 FAILED: constructive axiom scanner did not flag Classical.choice on c2_zero_mean_omission_bound!"

  -- Test 3: `corePathViolations` MUST catch `Checks.Roots` if passed as a headline module!
  let badCore := Checks.CorePath.corePathViolations env #[`Checks.Roots]
  if !badCore.contains `Checks.Roots then
    throwError "GateTest 3 FAILED: corePathViolations failed to flag Checks.Roots outside LanternCore!"

  -- Test 4: Hardening #1 — verify `ownedByMathModule` rejects `Checks.Roots` by MODULE root,
  --         while accepting `LanternCore` theorems strictly by MODULE root!
  if Checks.TrustAudit.ownedByMathModule env ``Checks.Roots.projectRoots then
    throwError "GateTest 4a FAILED: ownedByMathModule misclassified Checks.Roots!"
  if !Checks.TrustAudit.ownedByMathModule env ``LanternV727V210V211Proofs.v211_barrett_const_div_exact then
    throwError "GateTest 4b FAILED: ownedByMathModule missed LanternCore theorem!"

  logInfo "GateTests OK: 4/4 negative self-tests actively refused synthetic violations (whnfR alias, Classical.choice detector, core-path escape, module-root ownership)"

end Checks.GateTests
