import LanternCore

/-!
# LanternChallenge — Standalone Comparator-Format Frozen Challenge File (119 Flagships)

Adapted from `constantterm/gln/Challenge.lean` (Apache-2.0) for external `comparator` / `nanoda`.
Kept intentionally outside `defaultTargets` because comparator challenges use `sorry` stubs.
-/

set_option autoImplicit false
set_option relaxedAutoImplicit false
set_option linter.unusedVariables false

namespace LanternChallenge

section
-- === LanternCore.Build5Soundness (16 flagships) ===

theorem spec_LanternBuild5Soundness_exact_11E_gate_sufficiency :
    ∀ (y_norm h_norm E : Int),
  Int.instLEInt.le h_norm (instHAdd.hAdd y_norm E) →
    Int.instLEInt.le (instHMul.hMul 11 E) h_norm → Int.instLEInt.le (instHMul.hMul 10 E) y_norm := by sorry

theorem spec_LanternBuild5Soundness_exact_general_tau_gate_sufficiency :
    ∀ (p q y_norm h_norm E : Int),
  Int.instLTInt.lt 0 p →
    Int.instLEInt.le h_norm (instHAdd.hAdd y_norm E) →
      Int.instLEInt.le (instHMul.hMul (instHAdd.hAdd q p) E) (instHMul.hMul p h_norm) →
        Int.instLEInt.le (instHMul.hMul q E) (instHMul.hMul p y_norm) := by sorry

theorem spec_LanternBuild5Soundness_naive_10E_gate_unsound :
    Exists fun (y_norm : Int) =>
  Exists fun (h_norm : Int) =>
    Exists fun (E : Int) =>
      And (Int.instLTInt.lt 0 y_norm)
        (And (Int.instLTInt.lt 0 E)
          (And (Int.instLEInt.le h_norm (instHAdd.hAdd y_norm E))
            (And (Int.instLEInt.le (instHMul.hMul 10 E) h_norm)
              (Not (Int.instLEInt.le (instHMul.hMul 10 E) y_norm))))) := by sorry

theorem spec_LanternBuild5Soundness_absInt_nonneg :
    ∀ (x : Int), Int.instLEInt.le 0 (LanternBuild5Soundness.absInt x) := by sorry

theorem spec_LanternBuild5Soundness_absInt_triangle :
    ∀ (x y : Int),
  Int.instLEInt.le (LanternBuild5Soundness.absInt (instHAdd.hAdd x y))
    (instHAdd.hAdd (LanternBuild5Soundness.absInt x) (LanternBuild5Soundness.absInt y)) := by sorry

theorem spec_LanternBuild5Soundness_absInt_mul :
    ∀ (x y : Int),
  Eq (LanternBuild5Soundness.absInt (instHMul.hMul x y))
    (instHMul.hMul (LanternBuild5Soundness.absInt x) (LanternBuild5Soundness.absInt y)) := by sorry

theorem spec_LanternBuild5Soundness_c2_interval_pivot_distance_bound :
    ∀ (l w u a : Int),
  Int.instLEInt.le l w →
    Int.instLEInt.le w u →
      Int.instLEInt.le (LanternBuild5Soundness.absInt (instHSub.hSub w a))
        (Int.instMax.max (instHSub.hSub u a) (instHSub.hSub a l)) := by sorry

theorem spec_LanternBuild5Soundness_c2_pivot_shift_identity :
    ∀ (a : Int) (xs : List (Prod Int Int)),
  Eq (LanternBuild5Soundness.weightedSum xs)
    (instHAdd.hAdd (LanternBuild5Soundness.pivotDeviationSum a xs)
      (instHMul.hMul a (LanternBuild5Soundness.residualSum xs))) := by sorry

theorem spec_LanternBuild5Soundness_page_pivot_identity :
    ∀ (a : Int) (xs : List LanternBuild5Soundness.PageTok),
  Eq (LanternBuild5Soundness.pageWeightedSum xs)
    (instHAdd.hAdd (LanternBuild5Soundness.pagePivotDevSum a xs)
      (instHMul.hMul a (LanternBuild5Soundness.pageResidualSum xs))) := by sorry

theorem spec_LanternBuild5Soundness_page_dev_bound :
    ∀ (a r : Int),
  Int.instLEInt.le 0 r →
    ∀ (xs : List LanternBuild5Soundness.PageTok),
      (∀ (t : LanternBuild5Soundness.PageTok),
          List.instMembership.mem xs t →
            And (Int.instLEInt.le t.l t.w)
              (And (Int.instLEInt.le t.w t.u)
                (Int.instLEInt.le (LanternBuild5Soundness.absInt t.d) r))) →
        Int.instLEInt.le
          (LanternBuild5Soundness.absInt (LanternBuild5Soundness.pagePivotDevSum a xs))
          (instHMul.hMul r (LanternBuild5Soundness.pageIntervalEnv a xs)) := by sorry

theorem spec_LanternBuild5Soundness_c2_zero_mean_omission_bound :
    ∀ (a r n_delta : Int),
  Int.instLEInt.le 0 a →
    Int.instLEInt.le 0 r →
      ∀ (xs : List LanternBuild5Soundness.PageTok),
        (∀ (t : LanternBuild5Soundness.PageTok),
            List.instMembership.mem xs t →
              And (Int.instLEInt.le t.l t.w)
                (And (Int.instLEInt.le t.w t.u)
                  (Int.instLEInt.le (LanternBuild5Soundness.absInt t.d) r))) →
          Int.instLEInt.le
              (LanternBuild5Soundness.absInt (LanternBuild5Soundness.pageResidualSum xs)) n_delta →
            Int.instLEInt.le
              (LanternBuild5Soundness.absInt (LanternBuild5Soundness.pageWeightedSum xs))
              (instHAdd.hAdd (instHMul.hMul r (LanternBuild5Soundness.pageIntervalEnv a xs))
                (instHMul.hMul a n_delta)) := by sorry

theorem spec_LanternBuild5Soundness_common_shift_dd_enclosure :
    ∀ (L_t L_max R d_lo d_hi M_lo M_hi : Int),
  Int.instLEInt.le L_t L_max →
    And (Int.instLEInt.le d_lo (instHSub.hSub L_t R))
        (Int.instLEInt.le (instHSub.hSub L_t R) d_hi) →
      And (Int.instLEInt.le M_lo (instHSub.hSub L_max R))
          (Int.instLEInt.le (instHSub.hSub L_max R) M_hi) →
        And (Int.instLEInt.le (instHSub.hSub d_lo M_hi) (instHSub.hSub L_t L_max))
          (And
            (Int.instLEInt.le (instHSub.hSub L_t L_max)
              (Int.instMin.min 0 (instHSub.hSub d_hi M_lo)))
            (Int.instLEInt.le (Int.instMin.min 0 (instHSub.hSub d_hi M_lo)) 0)) := by sorry

theorem spec_LanternBuild5Soundness_exact_zero_nonzero_target_impossible :
    ∀ (p q y_norm : Int),
  Int.instLTInt.lt p q →
    Int.instLTInt.lt 0 y_norm →
      Not (Int.instLEInt.le (instHMul.hMul q y_norm) (instHMul.hMul p y_norm)) := by sorry

theorem spec_LanternBuild5Soundness_outward_ratio_enclosure :
    ∀ (e_lo e e_hi D_lo D D_hi : Int),
  Int.instLEInt.le 0 e_lo →
    Int.instLEInt.le e_lo e →
      Int.instLEInt.le e e_hi →
        Int.instLTInt.lt 0 D_lo →
          Int.instLEInt.le D_lo D →
            Int.instLEInt.le D D_hi →
              And (Int.instLEInt.le (instHMul.hMul e_lo D) (instHMul.hMul e D_hi))
                (Int.instLEInt.le (instHMul.hMul e D_lo) (instHMul.hMul e_hi D)) := by sorry

theorem spec_LanternBuild5Soundness_two_stage_c2_budget_composition :
    ∀ (y_norm h_norm err_total E_repr E_weight E_omit_c2 E_arith E_out : Int),
  Int.instLEInt.le 0 err_total →
    Int.instLEInt.le err_total
        (instHAdd.hAdd
          (instHAdd.hAdd (instHAdd.hAdd (instHAdd.hAdd E_repr E_weight) E_omit_c2) E_arith) E_out) →
      Int.instLEInt.le h_norm (instHAdd.hAdd y_norm err_total) →
        Int.instLEInt.le
            (instHMul.hMul 11
              (instHAdd.hAdd
                (instHAdd.hAdd (instHAdd.hAdd (instHAdd.hAdd E_repr E_weight) E_omit_c2) E_arith)
                E_out))
            h_norm →
          Int.instLEInt.le (instHMul.hMul 10 err_total) y_norm := by sorry

theorem spec_LanternBuild5Soundness_c2_scale_homogeneity :
    ∀ (alpha alpha_hi page_wsum B_loc : Int),
  Int.instLEInt.le 0 alpha →
    Int.instLEInt.le alpha alpha_hi →
      Int.instLEInt.le (LanternBuild5Soundness.absInt page_wsum) B_loc →
        Int.instLEInt.le (LanternBuild5Soundness.absInt (instHMul.hMul alpha page_wsum))
          (instHMul.hMul alpha_hi B_loc) := by sorry

end

section
-- === LanternCore.V724Soundness (4 flagships) ===

theorem spec_LanternV724Soundness_exact_99_100_10_equivalence :
    ∀ (N_sq NZ D Z_sq : Int),
  Iff
    (Int.instLEInt.le
      (instHMul.hMul 100
        (instHAdd.hAdd (instHSub.hSub N_sq (instHMul.hMul (instHMul.hMul 2 D) NZ))
          (instHMul.hMul (instHMul.hMul D D) Z_sq)))
      N_sq)
    (Int.instLEInt.le
      (instHAdd.hAdd
        (instHSub.hSub (instHMul.hMul (instHMul.hMul 99 99) N_sq)
          (instHMul.hMul (instHMul.hMul (instHMul.hMul (instHMul.hMul 2 99) 100) D) NZ))
        (instHMul.hMul (instHMul.hMul (instHMul.hMul (instHMul.hMul 100 100) D) D) Z_sq))
      (instHMul.hMul (instHMul.hMul (instHMul.hMul 100 D) D) Z_sq)) := by sorry

theorem spec_LanternV724Soundness_dual_c2_cauchy_schwarz_min_bound :
    ∀ (err B_c2 B_cs : Int),
  Int.instLEInt.le (LanternV724Soundness.absInt err) B_c2 →
    Int.instLEInt.le (LanternV724Soundness.absInt err) B_cs →
      Int.instLEInt.le (LanternV724Soundness.absInt err) (Int.instMin.min B_c2 B_cs) := by sorry

theorem spec_LanternV724Soundness_moment_l2_ball_clamp_soundness :
    ∀ (t b_box b_ball : Int),
  Int.instLEInt.le t b_box →
    Int.instLEInt.le t b_ball → Int.instLEInt.le t (Int.instMin.min b_box b_ball) := by sorry

theorem spec_LanternV724Soundness_o_gd_projection_kink_bound :
    ∀ (x t R Bp Bm S K_hyp : Int),
  Int.instLEInt.le 0 S →
    Int.instLEInt.le 0 K_hyp →
      Int.instLEInt.le (instHSub.hSub x t) Bp →
        Int.instLEInt.le (instHSub.hSub (Int.instNegInt.neg x) t) Bm →
          Int.instLEInt.le (instHMul.hMul S S)
              (instHMul.hMul 4 (instHAdd.hAdd (instHMul.hMul x x) (instHMul.hMul R R))) →
            Int.instLEInt.le
                (instHAdd.hAdd (instHMul.hMul (instHSub.hSub Bp Bm) (instHSub.hSub Bp Bm))
                  (instHMul.hMul (instHMul.hMul 4 R) R))
                (instHMul.hMul K_hyp K_hyp) →
              Int.instLEInt.le (instHSub.hSub S (instHMul.hMul 2 t))
                (instHAdd.hAdd (instHAdd.hAdd Bp Bm) K_hyp) := by sorry

end

section
-- === LanternCore.V7241Spectral (2 flagships) ===

theorem spec_LanternV7241Spectral_pow8_spectral_upper_bound :
    ∀ (lam M U : Int),
  Int.instLEInt.le 0 lam →
    Int.instLEInt.le 0 U →
      Int.instLEInt.le
          (instHMul.hMul (instHMul.hMul (instHMul.hMul lam lam) (instHMul.hMul lam lam))
            (instHMul.hMul (instHMul.hMul lam lam) (instHMul.hMul lam lam)))
          M →
        Int.instLEInt.le M
            (instHMul.hMul (instHMul.hMul (instHMul.hMul U U) (instHMul.hMul U U))
              (instHMul.hMul (instHMul.hMul U U) (instHMul.hMul U U))) →
          Int.instLEInt.le lam U := by sorry

theorem spec_LanternV7241Spectral_dual_c2_spectral_min_soundness :
    ∀ (err B_c2 B_frob B_spec : Int),
  Int.instLEInt.le (LanternV7241Spectral.absInt err) B_c2 →
    Int.instLEInt.le (LanternV7241Spectral.absInt err) B_frob →
      Int.instLEInt.le (LanternV7241Spectral.absInt err) B_spec →
        Int.instLEInt.le (LanternV7241Spectral.absInt err)
          (Int.instMin.min B_c2 (Int.instMin.min B_frob B_spec)) := by sorry

end

section
-- === LanternCore.V725AffineMultiAnchor (4 flagships) ===

theorem spec_LanternV725AffineMultiAnchor_astra_v24_joint_ellipse_cs :
    ∀ (a b s e : Int),
  Int.instLEInt.le
    (instHMul.hMul (instHMul.hMul 32 (instHAdd.hAdd (instHMul.hMul a s) (instHMul.hMul b e)))
      (instHAdd.hAdd (instHMul.hMul a s) (instHMul.hMul b e)))
    (instHMul.hMul (instHAdd.hAdd (instHMul.hMul s s) (instHMul.hMul (instHMul.hMul 32 e) e))
      (instHAdd.hAdd (instHMul.hMul (instHMul.hMul 32 a) a) (instHMul.hMul b b))) := by sorry

theorem spec_LanternV725AffineMultiAnchor_astra_v24_affine_10pct_exact_fraction :
    have J_num : Int :=
  instHSub.hSub (instHMul.hMul (instHMul.hMul 32 37973) 37973) (instHMul.hMul 100000 100000);
have J_den : Int := instHMul.hMul (instHMul.hMul 32 100000) 100000;
And
  (Int.instLTInt.lt (instHMul.hMul (instHMul.hMul J_num 2000) 2000)
    (instHMul.hMul (instHMul.hMul 191 191)
      (instHSub.hSub (instHMul.hMul 16 J_den) (instHMul.hMul 32 J_num))))
  (And
    (instLENat.le
      (instHAdd.hAdd
        (instHAdd.hAdd (instHMul.hMul 191 (instHMul.hMul 256 1073741824))
          (instHMul.hMul (instHAdd.hAdd 2000 191) 1073741824))
        (instHMul.hMul 2000 256))
      (instHMul.hMul 13392150653 4096))
    (instLTNat.lt (instHMul.hMul 10 13392150653) 134217728000)) := by sorry

theorem spec_LanternV725AffineMultiAnchor_astra_v25_multi_anchor_selection_soundness :
    ∀ (y_sq : Int) (anchors : List (Prod Bool Int)),
  (∀ (a : Prod Bool Int),
      List.instMembership.mem anchors a →
        Eq a.fst Bool.true → Int.instLEInt.le (instHMul.hMul 100 a.snd) y_sq) →
    ∀ (chosen : Prod Bool Int),
      Eq (List.find? (fun (a : Prod Bool Int) => a.fst) anchors) (Option.some chosen) →
        Int.instLEInt.le (instHMul.hMul 100 chosen.snd) y_sq := by sorry

theorem spec_LanternV725AffineMultiAnchor_exact_centroid_2m149_grid_monotonicity :
    ∀ (S u u' : Int),
  Int.instLEInt.le 0 u →
    Int.instLEInt.le u u' →
      Int.instLEInt.le S (instHMul.hMul (instHMul.hMul 128 u) (instHMul.hMul 128 u)) →
        Int.instLEInt.le S (instHMul.hMul (instHMul.hMul 128 u') (instHMul.hMul 128 u')) := by sorry

end

section
-- === LanternCore.V726V28Proofs (7 flagships) ===

theorem spec_LanternV726V28Proofs_v27_boundary_identity_11 :
    ∀ (d n z : Int),
  have h11 : Int := instHSub.hSub (instHMul.hMul 11 n) (instHMul.hMul (instHMul.hMul 10 z) d);
  Eq
    (instHMul.hMul 11
      (instHSub.hSub (instHMul.hMul n n)
        (instHMul.hMul 100
          (instHMul.hMul (instHSub.hSub n (instHMul.hMul z d))
            (instHSub.hSub n (instHMul.hMul z d))))))
    (instHSub.hSub (instHMul.hMul (instHMul.hMul 20 d) (instHMul.hMul z h11))
      (instHMul.hMul 9 (instHMul.hMul h11 h11))) := by sorry

theorem spec_LanternV726V28Proofs_v27_boundary_identity_9 :
    ∀ (d n z : Int),
  have h9 : Int := instHSub.hSub (instHMul.hMul 9 n) (instHMul.hMul (instHMul.hMul 10 z) d);
  Eq
    (instHMul.hMul 9
      (instHSub.hSub (instHMul.hMul n n)
        (instHMul.hMul 100
          (instHMul.hMul (instHSub.hSub n (instHMul.hMul z d))
            (instHSub.hSub n (instHMul.hMul z d))))))
    (instHSub.hSub (instHMul.hMul (instHMul.hMul (-20) d) (instHMul.hMul z h9))
      (instHMul.hMul 11 (instHMul.hMul h9 h9))) := by sorry

theorem spec_LanternV726V28Proofs_v28_unimodular_farey_min_denom :
    ∀ (p q r s a b : Int),
  GT.gt q 0 →
    GT.gt s 0 →
      Eq (instHSub.hSub (instHMul.hMul r q) (instHMul.hMul p s)) 1 →
        Int.instLTInt.lt (instHMul.hMul p b) (instHMul.hMul a q) →
          Int.instLTInt.lt (instHMul.hMul a s) (instHMul.hMul r b) → GE.ge b (instHAdd.hAdd q s) := by sorry

theorem spec_LanternV726V28Proofs_v28_abel_prefix_nonneg :
    ∀ (a : Nat → Int) (rho D : Int),
  Int.instLEInt.le 0 rho →
    Int.instLEInt.le rho D →
      ∀ (n : Nat),
        (∀ (k : Nat), instLENat.le k n → Int.instLEInt.le 0 (LanternV726V28Proofs.prefSum a k)) →
          GE.ge (LanternV726V28Proofs.abelSum a rho D n)
            (instHMul.hMul (LanternV726V28Proofs.prefSum a n) (instHPow.hPow rho n)) := by sorry

theorem spec_LanternV726V28Proofs_v28_abel_prefix_ge_zero :
    ∀ (a : Nat → Int) (rho D : Int),
  Int.instLEInt.le 0 rho →
    Int.instLEInt.le rho D →
      ∀ (n : Nat),
        (∀ (k : Nat), instLENat.le k n → Int.instLEInt.le 0 (LanternV726V28Proofs.prefSum a k)) →
          Int.instLEInt.le 0 (LanternV726V28Proofs.abelSum a rho D n) := by sorry

theorem spec_LanternV726V28Proofs_v28_simplex_convex_cone_soundness :
    ∀ (nA1 nA2 nAcomb D1 D2 nZ lam1 lam2 : Int),
  Int.instLEInt.le 0 lam1 →
    Int.instLEInt.le 0 lam2 →
      Int.instLEInt.le nAcomb (instHAdd.hAdd (instHMul.hMul lam1 nA1) (instHMul.hMul lam2 nA2)) →
        Int.instLEInt.le nA1 (instHMul.hMul (instHMul.hMul 10 D1) nZ) →
          Int.instLEInt.le nA2 (instHMul.hMul (instHMul.hMul 10 D2) nZ) →
            Int.instLEInt.le nAcomb
              (instHMul.hMul
                (instHMul.hMul 10 (instHAdd.hAdd (instHMul.hMul lam1 D1) (instHMul.hMul lam2 D2)))
                nZ) := by sorry

theorem spec_LanternV726V28Proofs_v26_billion_anchor_2term_remainder_bound :
    instLENat.le (instHMul.hMul 1 (instHPow.hPow 2 94))
  (instHMul.hMul 3 (instHPow.hPow (instHPow.hPow 2 31) 3)) := by sorry

end

section
-- === LanternCore.V727V210V211Proofs (8 flagships) ===

theorem spec_LanternV727V210V211Proofs_v210_split_weight_high_sign_sound :
    ∀ (D_X e_num G q sum_cT L1_c : Int),
  Int.instLTInt.lt 0 D_X →
    Int.instLEInt.le (Int.instNegInt.neg (instHMul.hMul e_num L1_c))
        (instHSub.hSub sum_cT (instHMul.hMul D_X q)) →
      Int.instLEInt.le (instHSub.hSub sum_cT (instHMul.hMul D_X q)) (instHMul.hMul e_num L1_c) →
        Int.instLTInt.lt (instHMul.hMul e_num L1_c) (instHMul.hMul D_X G) →
          And (Int.instLTInt.lt G q → Int.instLTInt.lt 0 sum_cT)
            (Int.instLTInt.lt q (Int.instNegInt.neg G) → Int.instLTInt.lt sum_cT 0) := by sorry

theorem spec_LanternV727V210V211Proofs_v210_split_weight_full_sign_sound :
    ∀ (D_X e_num G_u R q cL sum_cJX L1_c : Int),
  Int.instLTInt.lt 0 D_X →
    And
        (Int.instLEInt.le
          (instHSub.hSub sum_cJX (instHMul.hMul D_X (instHAdd.hAdd (instHMul.hMul R q) cL)))
          (instHMul.hMul e_num L1_c))
        (Int.instLEInt.le (Int.instNegInt.neg (instHMul.hMul e_num L1_c))
          (instHSub.hSub sum_cJX (instHMul.hMul D_X (instHAdd.hAdd (instHMul.hMul R q) cL)))) →
      Int.instLTInt.lt (instHMul.hMul e_num L1_c) (instHMul.hMul D_X G_u) →
        And
          (Int.instLTInt.lt G_u (instHAdd.hAdd (instHMul.hMul R q) cL) → Int.instLTInt.lt 0 sum_cJX)
          (Int.instLTInt.lt (instHAdd.hAdd (instHMul.hMul R q) cL) (Int.instNegInt.neg G_u) →
            Int.instLTInt.lt sum_cJX 0) := by sorry

theorem spec_LanternV727V210V211Proofs_v210_exact_square_impossibility :
    ∀ (lam C : Int),
  Int.instLTInt.lt 0 lam →
    Ne C 0 → Int.instLTInt.lt (Int.instNegInt.neg (instHMul.hMul lam (instHMul.hMul C C))) 0 := by sorry

theorem spec_LanternV727V210V211Proofs_v210_cofactor_positivity :
    ∀ (C a D b : Int),
  Or
      (And (Int.instLEInt.le 0 C)
        (Int.instLEInt.le 0 (instHAdd.hAdd (instHMul.hMul a D) (instHMul.hMul b C))))
      (And (Int.instLEInt.le C 0)
        (Int.instLEInt.le (instHAdd.hAdd (instHMul.hMul a D) (instHMul.hMul b C)) 0)) →
    Int.instLEInt.le 0 (instHMul.hMul C (instHAdd.hAdd (instHMul.hMul a D) (instHMul.hMul b C))) := by sorry

theorem spec_LanternV727V210V211Proofs_v211_pow2_horner_eliminates_65th_division :
    ∀ (M D_X numX W' x rem : Int),
  Int.instLEInt.le 4 M →
    Int.instLTInt.lt 0 D_X →
      Eq W' (instHAdd.hAdd (instHMul.hMul M x) rem) →
        Int.instLEInt.le 0 rem →
          Int.instLTInt.lt rem M →
            Int.instLEInt.le 0 (instHSub.hSub (instHMul.hMul M numX) (instHMul.hMul D_X W')) →
              Int.instLTInt.lt (instHSub.hSub (instHMul.hMul M numX) (instHMul.hMul D_X W'))
                  (instHMul.hMul 3 D_X) →
                And (Int.instLEInt.le 0 (instHSub.hSub numX (instHMul.hMul D_X x)))
                  (Int.instLTInt.lt (instHSub.hSub numX (instHMul.hMul D_X x))
                    (instHMul.hMul 2 D_X)) := by sorry

theorem spec_LanternV727V210V211Proofs_v211_m70_slack_check :
    instLTNat.lt (instHAdd.hAdd 3 (instHSub.hSub (instHPow.hPow 2 70) 1))
  (instHMul.hMul 2 (instHPow.hPow 2 70)) := by sorry

theorem spec_LanternV727V210V211Proofs_v211_m94_slack_check :
    instLTNat.lt (instHAdd.hAdd 3 (instHSub.hSub (instHPow.hPow 2 94) 1))
  (instHMul.hMul 2 (instHPow.hPow 2 94)) := by sorry

theorem spec_LanternV727V210V211Proofs_v211_barrett_const_div_exact :
    ∀ (f S_bar M_f cur q r_q : Int),
  Int.instLTInt.lt 0 f →
    Int.instLTInt.lt 0 S_bar →
      Int.instLEInt.le 0 cur →
        Int.instLTInt.lt cur S_bar →
          Int.instLTInt.lt (instHSub.hSub S_bar f) (instHMul.hMul M_f f) →
            Int.instLEInt.le (instHMul.hMul M_f f) S_bar →
              Eq (instHMul.hMul cur M_f) (instHAdd.hAdd (instHMul.hMul S_bar q) r_q) →
                Int.instLEInt.le 0 r_q →
                  Int.instLTInt.lt r_q S_bar →
                    And (Int.instLEInt.le 0 (instHSub.hSub cur (instHMul.hMul q f)))
                      (Int.instLTInt.lt (instHSub.hSub cur (instHMul.hMul q f)) (instHMul.hMul 2 f)) := by sorry

end

section
-- === LanternCore.V728AdaptiveMmrTree (10 flagships) ===

theorem spec_LanternV728AdaptiveMmrTree_mmr_aabb_interval_merge_sound :
    ∀ (L1 U1 L2 U2 s : Int),
  Or (And (Int.instLEInt.le L1 s) (Int.instLEInt.le s U1))
      (And (Int.instLEInt.le L2 s) (Int.instLEInt.le s U2)) →
    And (Int.instLEInt.le (LanternV728AdaptiveMmrTree.minZ L1 L2) s)
      (Int.instLEInt.le s (LanternV728AdaptiveMmrTree.maxZ U1 U2)) := by sorry

theorem spec_LanternV728AdaptiveMmrTree_mmr_chan_parallel_variance_exact :
    ∀ (n1 n2 U1 U2 Q1 Q2 M1 M2 : Int),
  Eq M1 (instHSub.hSub (instHMul.hMul n1 Q1) (instHMul.hMul U1 U1)) →
    Eq M2 (instHSub.hSub (instHMul.hMul n2 Q2) (instHMul.hMul U2 U2)) →
      Eq
        (instHMul.hMul (instHMul.hMul n1 n2)
          (instHSub.hSub (instHMul.hMul (instHAdd.hAdd n1 n2) (instHAdd.hAdd Q1 Q2))
            (instHMul.hMul (instHAdd.hAdd U1 U2) (instHAdd.hAdd U1 U2))))
        (instHAdd.hAdd
          (instHMul.hMul (instHAdd.hAdd n1 n2)
            (instHAdd.hAdd (instHMul.hMul n2 M1) (instHMul.hMul n1 M2)))
          (instHMul.hMul (instHSub.hSub (instHMul.hMul n2 U1) (instHMul.hMul n1 U2))
            (instHSub.hSub (instHMul.hMul n2 U1) (instHMul.hMul n1 U2)))) := by sorry

theorem spec_LanternV728AdaptiveMmrTree_mmr_chan_parallel_variance_monotone :
    ∀ (n1 n2 U1 U2 M1 M2 : Int),
  Int.instLTInt.lt 0 n1 →
    Int.instLTInt.lt 0 n2 →
      Int.instLEInt.le 0 M1 →
        Int.instLEInt.le 0 M2 →
          And
            (Int.instLEInt.le 0
              (instHMul.hMul (instHAdd.hAdd n1 n2)
                (instHAdd.hAdd (instHMul.hMul n2 M1) (instHMul.hMul n1 M2))))
            (Int.instLEInt.le
              (instHMul.hMul (instHAdd.hAdd n1 n2)
                (instHAdd.hAdd (instHMul.hMul n2 M1) (instHMul.hMul n1 M2)))
              (instHAdd.hAdd
                (instHMul.hMul (instHAdd.hAdd n1 n2)
                  (instHAdd.hAdd (instHMul.hMul n2 M1) (instHMul.hMul n1 M2)))
                (instHMul.hMul (instHSub.hSub (instHMul.hMul n2 U1) (instHMul.hMul n1 U2))
                  (instHSub.hSub (instHMul.hMul n2 U1) (instHMul.hMul n1 U2))))) := by sorry

theorem spec_LanternV728AdaptiveMmrTree_astra_m2_block_moment_annihilation :
    ∀ (u a : Int),
  And
    (Eq
      (instHAdd.hAdd (instHAdd.hAdd (instHAdd.hAdd a (Int.instNegInt.neg a)) (Int.instNegInt.neg a))
        a)
      0)
    (And
      (Eq
        (instHAdd.hAdd
          (instHAdd.hAdd
            (instHAdd.hAdd (instHMul.hMul (-1) a) (instHMul.hMul 0 (Int.instNegInt.neg a)))
            (instHMul.hMul 0 (Int.instNegInt.neg a)))
          (instHMul.hMul 1 a))
        0)
      (And
        (Eq
          (instHAdd.hAdd
            (instHAdd.hAdd
              (instHAdd.hAdd (instHMul.hMul u a)
                (instHMul.hMul (instHAdd.hAdd u 1) (Int.instNegInt.neg a)))
              (instHMul.hMul (instHAdd.hAdd u 2) (Int.instNegInt.neg a)))
            (instHMul.hMul (instHAdd.hAdd u 3) a))
          0)
        (And
          (Eq
            (instHAdd.hAdd
              (instHAdd.hAdd
                (instHAdd.hAdd (instHMul.hMul a a)
                  (instHMul.hMul (Int.instNegInt.neg a) (Int.instNegInt.neg a)))
                (instHMul.hMul (Int.instNegInt.neg a) (Int.instNegInt.neg a)))
              (instHMul.hMul a a))
            (instHAdd.hAdd
              (instHAdd.hAdd
                (instHAdd.hAdd (instHMul.hMul (Int.instNegInt.neg a) (Int.instNegInt.neg a))
                  (instHMul.hMul a a))
                (instHMul.hMul a a))
              (instHMul.hMul (Int.instNegInt.neg a) (Int.instNegInt.neg a))))
          (Eq
            (instHAdd.hAdd
              (instHAdd.hAdd
                (instHAdd.hAdd (instHMul.hMul (instHMul.hMul (-1) (-1)) a)
                  (instHMul.hMul (instHMul.hMul 0 0) (Int.instNegInt.neg a)))
                (instHMul.hMul (instHMul.hMul 0 0) (Int.instNegInt.neg a)))
              (instHMul.hMul (instHMul.hMul 1 1) a))
            (instHMul.hMul 2 a))))) := by sorry

theorem spec_LanternV728AdaptiveMmrTree_astra_10pct_opening_threshold_iff :
    ∀ (s U : Int),
  Int.instLEInt.le 0 U →
    Iff
      (Int.instLEInt.le
        (LanternV728AdaptiveMmrTree.maxZ
          (instHSub.hSub (instHMul.hMul 10 (instHSub.hSub s U))
            (LanternV728AdaptiveMmrTree.absZ (instHSub.hSub s U)))
          (instHSub.hSub (instHMul.hMul 10 (instHAdd.hAdd s U))
            (LanternV728AdaptiveMmrTree.absZ (instHAdd.hAdd s U))))
        (LanternV728AdaptiveMmrTree.minZ
          (instHAdd.hAdd (instHMul.hMul 10 (instHSub.hSub s U))
            (LanternV728AdaptiveMmrTree.absZ (instHSub.hSub s U)))
          (instHAdd.hAdd (instHMul.hMul 10 (instHAdd.hAdd s U))
            (LanternV728AdaptiveMmrTree.absZ (instHAdd.hAdd s U)))))
      (Int.instLEInt.le (instHMul.hMul 10 U) (LanternV728AdaptiveMmrTree.absZ s)) := by sorry

theorem spec_LanternV728AdaptiveMmrTree_astra_signed_sum_disjoint_10pct :
    ∀ (q z S' : Int),
  Int.instLTInt.lt 0 q →
    Or (Eq S' (-3)) (Or (Eq S' (-1)) (Eq S' 3)) →
      Int.instLEInt.le
          (LanternV728AdaptiveMmrTree.absZ
            (instHSub.hSub (instHMul.hMul 10 z) (instHMul.hMul 10 q)))
          q →
        Int.instLEInt.le
            (LanternV728AdaptiveMmrTree.absZ
              (instHSub.hSub (instHMul.hMul 10 z) (instHMul.hMul (instHMul.hMul 10 S') q)))
            (instHMul.hMul (LanternV728AdaptiveMmrTree.absZ S') q) →
          False := by sorry

theorem spec_LanternV728AdaptiveMmrTree_astra_appendable_suffix_separation :
    ∀ (x y q z : Int),
  Int.instLTInt.lt 0 q →
    Int.instLEInt.le (instHAdd.hAdd x 2) y →
      Int.instLEInt.le
          (LanternV728AdaptiveMmrTree.absZ
            (instHSub.hSub (instHMul.hMul 10 z)
              (instHMul.hMul (instHMul.hMul 10 (instHAdd.hAdd x (instHSub.hSub 1 y))) q)))
          (instHMul.hMul (LanternV728AdaptiveMmrTree.absZ (instHAdd.hAdd x (instHSub.hSub 1 y)))
            q) →
        Int.instLEInt.le
            (LanternV728AdaptiveMmrTree.absZ
              (instHSub.hSub (instHMul.hMul 10 z)
                (instHMul.hMul (instHMul.hMul 10 (instHAdd.hAdd y (instHSub.hSub 1 y))) q)))
            (instHMul.hMul (LanternV728AdaptiveMmrTree.absZ (instHAdd.hAdd y (instHSub.hSub 1 y)))
              q) →
          False := by sorry

theorem spec_LanternV728AdaptiveMmrTree_astra_binomial_moment_inversion_m2 :
    ∀ (V0 V1 V2 r : Int),
  have C0 : Int := instHAdd.hAdd (instHAdd.hAdd V0 V1) V2;
  have C1 : Int := instHAdd.hAdd V1 (instHMul.hMul 2 V2);
  have C2 : Int := V2;
  And (Eq (instHAdd.hAdd (instHSub.hSub C0 C1) C2) V0)
    (And (Eq (instHSub.hSub C1 (instHMul.hMul 2 C2)) V1)
      (And (Eq C2 V2)
        (Eq
          (instHAdd.hAdd (instHAdd.hAdd V0 (instHMul.hMul r V1))
            (instHMul.hMul (instHMul.hMul r r) V2))
          (instHAdd.hAdd (instHAdd.hAdd C0 (instHMul.hMul (instHSub.hSub r 1) C1))
            (instHMul.hMul (instHMul.hMul (instHSub.hSub r 1) (instHSub.hSub r 1)) C2))))) := by sorry

theorem spec_LanternV728AdaptiveMmrTree_direct_bin_histogram_residual_enclosure_sound :
    ∀ (w w_mid δ v M : Int),
  Int.instLEInt.le 0 δ →
    Int.instLEInt.le 0 M →
      Int.instLEInt.le (LanternV728AdaptiveMmrTree.absZ (instHSub.hSub w w_mid)) δ →
        Int.instLEInt.le (LanternV728AdaptiveMmrTree.absZ v) M →
          Int.instLEInt.le
            (LanternV728AdaptiveMmrTree.absZ
              (instHSub.hSub (instHMul.hMul w v) (instHMul.hMul w_mid v)))
            (instHMul.hMul δ M) := by sorry

theorem spec_LanternV728AdaptiveMmrTree_adaptive_mmr_subtree_skip_preserves_10pct_gate :
    ∀ (Y Y_hat E_skip E_round : Int),
  Int.instLEInt.le (LanternV728AdaptiveMmrTree.absZ (instHSub.hSub Y_hat Y))
      (instHAdd.hAdd E_skip E_round) →
    Int.instLEInt.le (instHMul.hMul 11 (instHAdd.hAdd E_skip E_round)) Y_hat →
      Int.instLEInt.le (instHMul.hMul 10 (LanternV728AdaptiveMmrTree.absZ (instHSub.hSub Y_hat Y)))
        Y := by sorry

end

section
-- === LanternCore.V729CrossPageCancellation (4 flagships) ===

theorem spec_LanternV729CrossPageCancellation_same_key_precancel_shrinks_interval_sound :
    ∀ (p n t L U F : Int),
  Int.instLEInt.le 0 t →
    Int.instLEInt.le t p →
      Int.instLEInt.le t n →
        Int.instLEInt.le L F →
          Int.instLEInt.le F U →
            have p' : Int := instHSub.hSub p t;
            have n' : Int := instHSub.hSub n t;
            And (Eq (instHMul.hMul (instHSub.hSub p' n') F) (instHMul.hMul (instHSub.hSub p n) F))
              (And
                (And
                  (Int.instLEInt.le (instHSub.hSub (instHMul.hMul p' L) (instHMul.hMul n' U))
                    (instHMul.hMul (instHSub.hSub p n) F))
                  (Int.instLEInt.le (instHMul.hMul (instHSub.hSub p n) F)
                    (instHSub.hSub (instHMul.hMul p' U) (instHMul.hMul n' L))))
                (And
                  (And
                    (Int.instLEInt.le (instHSub.hSub (instHMul.hMul p L) (instHMul.hMul n U))
                      (instHSub.hSub (instHMul.hMul p' L) (instHMul.hMul n' U)))
                    (Int.instLEInt.le (instHSub.hSub (instHMul.hMul p' U) (instHMul.hMul n' L))
                      (instHSub.hSub (instHMul.hMul p U) (instHMul.hMul n L))))
                  (And
                    (Eq
                      (instHSub.hSub
                        (instHSub.hSub (instHSub.hSub (instHMul.hMul p U) (instHMul.hMul n L))
                          (instHSub.hSub (instHMul.hMul p L) (instHMul.hMul n U)))
                        (instHSub.hSub (instHSub.hSub (instHMul.hMul p' U) (instHMul.hMul n' L))
                          (instHSub.hSub (instHMul.hMul p' L) (instHMul.hMul n' U))))
                      (instHMul.hMul (instHMul.hMul 2 t) (instHSub.hSub U L)))
                    (Int.instLEInt.le 0 (instHMul.hMul (instHMul.hMul 2 t) (instHSub.hSub U L)))))) := by sorry

theorem spec_LanternV729CrossPageCancellation_monotone_divided_diff_subinterval_hull_sound :
    ∀ (L_lo U_lo F_lo L_hi U_hi F_hi F_k L_glob U_glob : Int),
  Int.instLEInt.le L_lo F_lo →
    Int.instLEInt.le F_lo U_lo →
      Int.instLEInt.le L_hi F_hi →
        Int.instLEInt.le F_hi U_hi →
          Or (And (Int.instLEInt.le F_lo F_k) (Int.instLEInt.le F_k F_hi))
              (And (Int.instLEInt.le F_hi F_k) (Int.instLEInt.le F_k F_lo)) →
            Int.instLEInt.le L_glob L_lo →
              Int.instLEInt.le L_glob L_hi →
                Int.instLEInt.le U_lo U_glob →
                  Int.instLEInt.le U_hi U_glob →
                    And
                      (And (Int.instLEInt.le (LanternV729CrossPageCancellation.minZ L_lo L_hi) F_k)
                        (Int.instLEInt.le F_k (LanternV729CrossPageCancellation.maxZ U_lo U_hi)))
                      (And
                        (Int.instLEInt.le L_glob (LanternV729CrossPageCancellation.minZ L_lo L_hi))
                        (Int.instLEInt.le (LanternV729CrossPageCancellation.maxZ U_lo U_hi) U_glob)) := by sorry

theorem spec_LanternV729CrossPageCancellation_outward_knot_avoidance_preserves_containment :
    ∀ (F : Int → Int) (lo_k hi_k x_lo x_hi k L_lo U_lo L_hi U_hi : Int),
  Int.instLEInt.le x_lo lo_k →
    Int.instLEInt.le hi_k x_hi →
      Int.instLEInt.le lo_k k →
        Int.instLEInt.le k hi_k →
          Int.instLEInt.le L_lo (F x_lo) →
            Int.instLEInt.le (F x_lo) U_lo →
              Int.instLEInt.le L_hi (F x_hi) →
                Int.instLEInt.le (F x_hi) U_hi →
                  Or (∀ (a b : Int), Int.instLEInt.le a b → Int.instLEInt.le (F a) (F b))
                      (∀ (a b : Int), Int.instLEInt.le a b → Int.instLEInt.le (F b) (F a)) →
                    And (And (Int.instLEInt.le x_lo k) (Int.instLEInt.le k x_hi))
                      (And
                        (Int.instLEInt.le (LanternV729CrossPageCancellation.minZ L_lo L_hi) (F k))
                        (Int.instLEInt.le (F k) (LanternV729CrossPageCancellation.maxZ U_lo U_hi))) := by sorry

theorem spec_LanternV729CrossPageCancellation_closed_512B_crosspage_zero_pigeonhole_obstruction :
    ∀ (node_bytes key_axes : Nat),
  instLENat.le 1 node_bytes →
    instLENat.le (instHMul.hMul 2 node_bytes) key_axes →
      ∀
        (enc :
          Fin (instHPow.hPow 241 key_axes) → Fin (instHPow.hPow 2 (instHMul.hMul 8 node_bytes))),
        Exists fun (a : Fin (instHPow.hPow 241 key_axes)) =>
          Exists fun (b : Fin (instHPow.hPow 241 key_axes)) => And (Ne a b) (Eq (enc a) (enc b)) := by sorry

end

section
-- === LanternCore.V7291CrewSynergyProofs (5 flagships) ===

theorem spec_LanternV7291CrewSynergyProofs_desktop_paired_slack_exclusion_sound :
    ∀ (F_Z : Int) (slacks : List Int),
  Eq (instHMul.hMul 2 F_Z) (instHMul.hMul (-99) (LanternV7291CrewSynergyProofs.sumSq slacks)) →
    And (Int.instLEInt.le F_Z 0)
      (And
        ((Exists fun (v : Int) => And (List.instMembership.mem slacks v) (Ne v 0)) →
          Int.instLTInt.lt F_Z 0)
        ((∀ (v : Int), List.instMembership.mem slacks v → Eq v 0) → Eq F_Z 0)) := by sorry

theorem spec_LanternV7291CrewSynergyProofs_desktop_nearest_vector_weighted_l2_height_bound :
    ∀ (D_star N Q S_d S_w Z V_sq : Int),
  Int.instLTInt.lt 0 D_star →
    Eq S_w
        (instHAdd.hAdd (instHSub.hSub Q (instHMul.hMul (instHMul.hMul 2 Z) N))
          (instHMul.hMul D_star (instHMul.hMul Z Z))) →
      Int.instLEInt.le S_d S_w →
        Int.instLEInt.le
            (instHMul.hMul (instHSub.hSub N (instHMul.hMul D_star Z))
              (instHSub.hSub N (instHMul.hMul D_star Z)))
            (instHMul.hMul N N) →
          Int.instLEInt.le Q (instHMul.hMul D_star V_sq) →
            Int.instLEInt.le S_d (instHMul.hMul D_star V_sq) := by sorry

theorem spec_LanternV7291CrewSynergyProofs_packed_k4_k8_outward_logit_enclosure_sound :
    ∀ (terms : List (Prod Int (Prod Int (Prod Int Int)))),
  (∀ (t : Prod Int (Prod Int (Prod Int Int))),
      List.instMembership.mem terms t →
        Int.instLEInt.le
          (LanternV7291CrewSynergyProofs.absZ (instHSub.hSub t.snd.fst t.snd.snd.fst))
          t.snd.snd.snd) →
    Int.instLEInt.le
      (LanternV7291CrewSynergyProofs.absZ (LanternV7291CrewSynergyProofs.dotDiff terms))
      (LanternV7291CrewSynergyProofs.radSum terms) := by sorry

theorem spec_LanternV7291CrewSynergyProofs_progressive_k4_k8_vonly_monotone_refinement_sound :
    ∀ (s4_lo s4_hi s8_lo s8_hi sr_lo sr_hi s_true E4 E8 Er Y_hat : Int),
  Int.instLEInt.le s4_lo s8_lo →
    Int.instLEInt.le s8_lo sr_lo →
      Int.instLEInt.le sr_lo s_true →
        Int.instLEInt.le s_true sr_hi →
          Int.instLEInt.le sr_hi s8_hi →
            Int.instLEInt.le s8_hi s4_hi →
              Int.instLEInt.le Er E8 →
                Int.instLEInt.le E8 E4 →
                  And (And (Int.instLEInt.le s4_lo s_true) (Int.instLEInt.le s_true s4_hi))
                    (And (And (Int.instLEInt.le s8_lo s_true) (Int.instLEInt.le s_true s8_hi))
                      (And
                        (And
                          (Int.instLEInt.le (instHSub.hSub sr_hi sr_lo) (instHSub.hSub s8_hi s8_lo))
                          (Int.instLEInt.le (instHSub.hSub s8_hi s8_lo)
                            (instHSub.hSub s4_hi s4_lo)))
                        (Int.instLEInt.le (instHMul.hMul 11 E4) Y_hat →
                          And (Int.instLEInt.le (instHMul.hMul 11 E8) Y_hat)
                            (Int.instLEInt.le (instHMul.hMul 11 Er) Y_hat)))) := by sorry

theorem spec_LanternV7291CrewSynergyProofs_astra_v23_sparse_key_exact_grouping_sound :
    ∀ (w : Int → Int) (k0 : Int) (ts : List (Prod Int Int)),
  And
    (Eq (LanternV7291CrewSynergyProofs.weightedGroup w k0 ts)
      (instHMul.hMul (w k0) (LanternV7291CrewSynergyProofs.groupSum k0 ts)))
    (Eq (LanternV7291CrewSynergyProofs.groupSum k0 ts) 0 →
      Eq (LanternV7291CrewSynergyProofs.weightedGroup w k0 ts) 0) := by sorry

end

section
-- === LanternCore.AbelPrefix (5 flagships) ===

theorem spec_LanternAbelPrefix_abel_prefix_with_boundary_sound :
    ∀ (cs : List Int),
  Ne cs List.nil →
    ∀ (u s : Int),
      have bs : List Int := LanternAbelPrefix.abelPrefixDropLast cs;
      And (Eq (instHAdd.hAdd bs.length 1) cs.length)
        (And
          (Eq
            (LanternAbelPrefix.addToLast (LanternAbelPrefix.listSum cs)
              (LanternAbelPrefix.mulOneSubXAux 0 bs))
            cs)
          (And
            (Eq (LanternAbelPrefix.homEval cs u s)
              (instHAdd.hAdd (instHMul.hMul (instHSub.hSub s u) (LanternAbelPrefix.homEval bs u s))
                (instHMul.hMul (LanternAbelPrefix.listSum cs)
                  (instHPow.hPow u (instHSub.hSub cs.length 1)))))
            (Eq (LanternAbelPrefix.polyEval cs u)
              (instHAdd.hAdd (instHMul.hMul (instHSub.hSub 1 u) (LanternAbelPrefix.polyEval bs u))
                (instHMul.hMul (LanternAbelPrefix.listSum cs)
                  (instHPow.hPow u (instHSub.hSub cs.length 1))))))) := by sorry

theorem spec_LanternAbelPrefix_abel_general_weight_summation_by_parts :
    ∀ (W : Nat → Int) (cs : List Int),
  Ne cs List.nil →
    have bs : List Int := LanternAbelPrefix.abelPrefixDropLast cs;
    And
      (Eq (LanternAbelPrefix.weightedSumAt W 0 cs)
        (instHAdd.hAdd (LanternAbelPrefix.diffWeightedSumAt W 0 bs)
          (instHMul.hMul (LanternAbelPrefix.listSum cs) (W (instHSub.hSub cs.length 1)))))
      (Eq (LanternAbelPrefix.listSum cs) 0 →
        Eq (LanternAbelPrefix.weightedSumAt W 0 cs) (LanternAbelPrefix.diffWeightedSumAt W 0 bs)) := by sorry

theorem spec_LanternAbelPrefix_abel_zero_sum_terminal_cancellation :
    ∀ (cs : List Int),
  Ne cs List.nil →
    Eq (LanternAbelPrefix.listSum cs) 0 →
      ∀ (u s : Int),
        have bs : List Int := LanternAbelPrefix.abelPrefixDropLast cs;
        And (Eq (LanternAbelPrefix.mulOneSubXAux 0 bs) cs)
          (And
            (Eq (LanternAbelPrefix.homEval cs u s)
              (instHMul.hMul (instHSub.hSub s u) (LanternAbelPrefix.homEval bs u s)))
            (And
              (Eq (LanternAbelPrefix.polyEval cs u)
                (instHMul.hMul (instHSub.hSub 1 u) (LanternAbelPrefix.polyEval bs u)))
              (Eq (LanternAbelPrefix.hasNonZero cs) Bool.true →
                And (instLENat.le 2 cs.length) (Eq (LanternAbelPrefix.hasNonZero bs) Bool.true)))) := by sorry

theorem spec_LanternAbelPrefix_abel_iterated_difference_extraction_sound :
    ∀ (p : Nat) (cs bs : List Int),
  Eq (LanternAbelPrefix.iterAbelExtract p cs) (Option.some bs) →
    ∀ (u s : Int),
      And (Eq (instHAdd.hAdd bs.length p) cs.length)
        (And (Eq (LanternAbelPrefix.iterMulOneSubX p bs) cs)
          (And
            (Eq (LanternAbelPrefix.homEval cs u s)
              (instHMul.hMul (instHPow.hPow (instHSub.hSub s u) p)
                (LanternAbelPrefix.homEval bs u s)))
            (Eq (LanternAbelPrefix.polyEval cs u)
              (instHMul.hMul (instHPow.hPow (instHSub.hSub 1 u) p)
                (LanternAbelPrefix.polyEval bs u))))) := by sorry

theorem spec_LanternAbelPrefix_abel_v24_selector_and_factor_shrink_sound :
    ∀ (layers : Nat) (normCap : Int) (cs : List Int),
  Int.instLEInt.le (LanternAbelPrefix.l1Norm cs) normCap →
    ∀ (u s : Int),
      have sel : Prod Nat (List Int) := LanternAbelPrefix.abelSelectBest layers normCap cs;
      And
        (And (instLENat.le sel.fst layers)
          (Int.instLEInt.le (LanternAbelPrefix.l1Norm sel.snd) normCap))
        (And
          (And (Eq (instHAdd.hAdd sel.snd.length sel.fst) cs.length)
            (Eq (LanternAbelPrefix.iterMulOneSubX sel.fst sel.snd) cs))
          (And
            (And
              (Eq (LanternAbelPrefix.homEval cs u s)
                (instHMul.hMul (instHPow.hPow (instHSub.hSub s u) sel.fst)
                  (LanternAbelPrefix.homEval sel.snd u s)))
              (Eq (LanternAbelPrefix.polyEval cs u)
                (instHMul.hMul (instHPow.hPow (instHSub.hSub 1 u) sel.fst)
                  (LanternAbelPrefix.polyEval sel.snd u))))
            (And (Ne (LanternAbelPrefix.listSum cs) 0 → Eq sel (Prod.mk 0 cs))
              (Int.instLEInt.le (instHMul.hMul 31 (LanternAbelPrefix.absZ (instHSub.hSub s u))) s →
                Int.instLEInt.le
                  (instHMul.hMul (instHPow.hPow 31 sel.fst)
                    (LanternAbelPrefix.absZ (instHPow.hPow (instHSub.hSub s u) sel.fst)))
                  (instHPow.hPow s sel.fst))))) := by sorry

end

section
-- === LanternCore.OutwardInterval (7 flagships) ===

theorem spec_LanternOutwardInterval_outward_signed_interval_mul_sound :
    ∀ (S_x S_y Q l h dl dh x y : Int),
  Int.instLTInt.lt 0 S_x →
    Int.instLTInt.lt 0 S_y →
      Int.instLTInt.lt 0 Q →
        Int.instLEInt.le (instHMul.hMul S_x l) x →
          Int.instLEInt.le x (instHMul.hMul S_x h) →
            Int.instLEInt.le (instHMul.hMul S_y dl) y →
              Int.instLEInt.le y (instHMul.hMul S_y dh) →
                have lo4 : Int :=
                  LanternOutwardInterval.min4 (instHMul.hMul l dl) (instHMul.hMul l dh)
                    (instHMul.hMul h dl) (instHMul.hMul h dh);
                have hi4 : Int :=
                  LanternOutwardInterval.max4 (instHMul.hMul l dl) (instHMul.hMul l dh)
                    (instHMul.hMul h dl) (instHMul.hMul h dh);
                have out : Prod Int Int :=
                  LanternOutwardInterval.outwardMul4 Q (Prod.mk l h) (Prod.mk dl dh);
                And
                  (And
                    (Int.instLEInt.le (instHMul.hMul (instHMul.hMul S_x S_y) lo4)
                      (instHMul.hMul x y))
                    (Int.instLEInt.le (instHMul.hMul x y)
                      (instHMul.hMul (instHMul.hMul S_x S_y) hi4)))
                  (And
                    (And
                      (Int.instLEInt.le
                        (instHMul.hMul (instHMul.hMul (instHMul.hMul S_x S_y) Q) out.fst)
                        (instHMul.hMul x y))
                      (Int.instLEInt.le (instHMul.hMul x y)
                        (instHMul.hMul (instHMul.hMul (instHMul.hMul S_x S_y) Q) out.snd)))
                    (Int.instLEInt.le out.fst out.snd)) := by sorry

theorem spec_LanternOutwardInterval_delta_pair_fixed_sign_sound_and_straddle_boundary :
    ∀ (Q l h dl dh : Int),
  Int.instLEInt.le l h →
    Int.instLEInt.le dl dh →
      Or (Int.instLEInt.le 0 dl) (Int.instLEInt.le dh 0) →
        And
          (Eq (LanternOutwardInterval.deltaPairFast Q (Prod.mk l h) dl dh)
            (LanternOutwardInterval.outwardMul4 Q (Prod.mk l h) (Prod.mk dl dh)))
          (And
            (Eq (LanternOutwardInterval.outwardMul4 1 (Prod.mk (-10) 10) (Prod.mk (-1) 2))
              (Prod.mk (-20) 20))
            (Eq (LanternOutwardInterval.deltaPairFast 1 (Prod.mk (-10) 10) (-1) 2)
              (Prod.mk (-10) 10))) := by sorry

theorem spec_LanternOutwardInterval_signed_linear_comb_enclosure_sound :
    ∀ (S W err val_true : Int) (terms : List (Prod Int (Prod Int (Prod Int Int)))),
  Int.instLTInt.lt 0 S →
    Int.instLTInt.lt 0 W →
      (∀ (t : Prod Int (Prod Int (Prod Int Int))),
          List.instMembership.mem terms t →
            And (Int.instLEInt.le (instHMul.hMul S t.snd.fst) t.snd.snd.snd)
              (Int.instLEInt.le t.snd.snd.snd (instHMul.hMul S t.snd.snd.fst))) →
        Int.instLEInt.le
            (LanternOutwardInterval.absZ
              (instHSub.hSub val_true (LanternOutwardInterval.linCombTrue terms)))
            (instHMul.hMul S err) →
          have lo : Int := LanternOutwardInterval.linCombLo terms;
          have hi : Int := LanternOutwardInterval.linCombHi terms;
          have out_lo : Int := LanternOutwardInterval.divFloor (instHSub.hSub lo err) W;
          have out_hi : Int := LanternOutwardInterval.divCeil (instHAdd.hAdd hi err) W;
          And
            (And (Int.instLEInt.le (instHMul.hMul S lo) (LanternOutwardInterval.linCombTrue terms))
              (Int.instLEInt.le (LanternOutwardInterval.linCombTrue terms) (instHMul.hMul S hi)))
            (And (Int.instLEInt.le (instHMul.hMul (instHMul.hMul S W) out_lo) val_true)
              (Int.instLEInt.le val_true (instHMul.hMul (instHMul.hMul S W) out_hi))) := by sorry

theorem spec_LanternOutwardInterval_box_32corner_delivered_word_rel_err_sound :
    ∀ (U S : Int) (box : LanternOutwardInterval.Box5) (truth : LanternOutwardInterval.Vec5)
  (z : LanternOutwardInterval.Vec4),
  Int.instLTInt.lt 0 U →
    LanternOutwardInterval.SealContainmentPremise S box truth →
      LanternOutwardInterval.Gate32Certificate U box z →
        And (Int.instLTInt.lt 0 truth.d)
          (And
            (Int.instLEInt.le
              (instHMul.hMul 100 (LanternOutwardInterval.relErrSqLHS U truth.d truth.n z))
              (LanternOutwardInterval.relErrSqRHS U truth.n))
            (Eq truth.n (LanternOutwardInterval.Vec4.mk 0 0 0 0) →
              Eq z (LanternOutwardInterval.Vec4.mk 0 0 0 0))) := by sorry

theorem spec_LanternOutwardInterval_outward_execution_width_1023bit_sound :
    ∀ (y_err v_ep d_ep : Int) (s : Nat) (box : LanternOutwardInterval.Box5)
  (z : LanternOutwardInterval.Vec4),
  Int.instLEInt.le (LanternOutwardInterval.absZ y_err)
      (instHMul.hMul (instHMul.hMul 56 (instHPow.hPow 2 38)) LanternOutwardInterval.W18) →
    instLENat.le s 184 →
      Int.instLTInt.lt (LanternOutwardInterval.absZ v_ep) (instHPow.hPow 2 230) →
        Int.instLEInt.le (LanternOutwardInterval.absZ d_ep) (instHPow.hPow 2 128) →
          LanternOutwardInterval.WidthExecutionPremise box z →
            And (Int.instLTInt.lt LanternOutwardInterval.W18 (instHPow.hPow 2 89))
              (And
                (LanternOutwardInterval.FitsMagBits 511 (instHMul.hMul y_err (instHPow.hPow 2 s)))
                (And (LanternOutwardInterval.FitsMagBits 358 (instHMul.hMul v_ep d_ep))
                  (And
                    (LanternOutwardInterval.FitsMagBits 1023
                      (LanternOutwardInterval.gateFaceLHS (instHPow.hPow 2 133) box.dLo box z))
                    (And
                      (LanternOutwardInterval.FitsMagBits 1023
                        (LanternOutwardInterval.gateFaceLHS (instHPow.hPow 2 133) box.dHi box z))
                      (And
                        (LanternOutwardInterval.FitsMagBits 1023
                          (LanternOutwardInterval.gateFaceRHS box.dLo z))
                        (LanternOutwardInterval.FitsMagBits 1023
                          (LanternOutwardInterval.gateFaceRHS box.dHi z))))))) := by sorry

theorem spec_LanternOutwardInterval_separated_seal_containment_width_composition :
    ∀ (S : Int) (box : LanternOutwardInterval.Box5) (truth : LanternOutwardInterval.Vec5)
  (z : LanternOutwardInterval.Vec4),
  LanternOutwardInterval.SealContainmentPremise S box truth →
    LanternOutwardInterval.Gate32Certificate (instHPow.hPow 2 133) box z →
      LanternOutwardInterval.WidthExecutionPremise box z →
        And
          (And (Int.instLTInt.lt 0 truth.d)
            (Int.instLEInt.le
              (instHMul.hMul 100
                (LanternOutwardInterval.relErrSqLHS (instHPow.hPow 2 133) truth.d truth.n z))
              (LanternOutwardInterval.relErrSqRHS (instHPow.hPow 2 133) truth.n)))
          (And
            (LanternOutwardInterval.FitsMagBits 1023
              (LanternOutwardInterval.gateFaceLHS (instHPow.hPow 2 133) box.dLo box z))
            (And
              (LanternOutwardInterval.FitsMagBits 1023
                (LanternOutwardInterval.gateFaceLHS (instHPow.hPow 2 133) box.dHi box z))
              (And
                (LanternOutwardInterval.FitsMagBits 1023
                  (LanternOutwardInterval.gateFaceRHS box.dLo z))
                (LanternOutwardInterval.FitsMagBits 1023
                  (LanternOutwardInterval.gateFaceRHS box.dHi z))))) := by sorry

theorem spec_LanternOutwardInterval_unsound_seal_passes_layout_and_gate_witness :
    Exists fun (box_bad : LanternOutwardInterval.Box5) =>
  Exists fun (truth_raw : LanternOutwardInterval.Vec5) =>
    Exists fun (z_deliv : LanternOutwardInterval.Vec4) =>
      And (LanternOutwardInterval.WidthExecutionPremise box_bad z_deliv)
        (And (LanternOutwardInterval.Gate32Certificate (instHPow.hPow 2 133) box_bad z_deliv)
          (And (Not (LanternOutwardInterval.SealContainmentPremise 1 box_bad truth_raw))
            (Not
              (Int.instLEInt.le
                (instHMul.hMul 100
                  (LanternOutwardInterval.relErrSqLHS (instHPow.hPow 2 133) truth_raw.d truth_raw.n
                    z_deliv))
                (LanternOutwardInterval.relErrSqRHS (instHPow.hPow 2 133) truth_raw.n))))) := by sorry

end

section
-- === LanternCore.HistogramNesting (5 flagships) ===

theorem spec_LanternHistogramNesting_conditional_subinterval_hull_nesting_preserved :
    ∀ (L_lo U_lo F_lo L_hi U_hi F_hi F_k L_glob U_glob : Int),
  Int.instLEInt.le L_lo F_lo →
    Int.instLEInt.le F_lo U_lo →
      Int.instLEInt.le L_hi F_hi →
        Int.instLEInt.le F_hi U_hi →
          Or (And (Int.instLEInt.le F_lo F_k) (Int.instLEInt.le F_k F_hi))
              (And (Int.instLEInt.le F_hi F_k) (Int.instLEInt.le F_k F_lo)) →
            Int.instLEInt.le L_glob L_lo →
              Int.instLEInt.le L_glob L_hi →
                Int.instLEInt.le U_lo U_glob →
                  Int.instLEInt.le U_hi U_glob →
                    And
                      (And (Int.instLEInt.le (LanternHistogramNesting.minZ L_lo L_hi) F_k)
                        (Int.instLEInt.le F_k (LanternHistogramNesting.maxZ U_lo U_hi)))
                      (And (Int.instLEInt.le L_glob (LanternHistogramNesting.minZ L_lo L_hi))
                        (Int.instLEInt.le (LanternHistogramNesting.maxZ U_lo U_hi) U_glob)) := by sorry

theorem spec_LanternHistogramNesting_pre_rounded_subinterval_enclosure_and_widening_witness :
    ∀ (R W T p n A B V_true : Int),
  Int.instLTInt.lt 0 R →
    Int.instLTInt.lt 0 W →
      Int.instLEInt.le 0 p →
        Int.instLEInt.le 0 n →
          Int.instLEInt.le
              (instHSub.hSub (instHAdd.hAdd (instHMul.hMul T W) (instHMul.hMul p A))
                (instHMul.hMul n B))
              V_true →
            Int.instLEInt.le V_true
                (instHSub.hSub (instHAdd.hAdd (instHMul.hMul T W) (instHMul.hMul p B))
                  (instHMul.hMul n A)) →
              have L_pre : Int :=
                LanternHistogramNesting.divFloor
                  (instHSub.hSub
                    (instHAdd.hAdd T (instHMul.hMul p (LanternHistogramNesting.divFloor A W)))
                    (instHMul.hMul n (LanternHistogramNesting.divCeil B W)))
                  R;
              have U_pre : Int :=
                LanternHistogramNesting.divCeil
                  (instHSub.hSub
                    (instHAdd.hAdd T (instHMul.hMul p (LanternHistogramNesting.divCeil B W)))
                    (instHMul.hMul n (LanternHistogramNesting.divFloor A W)))
                  R;
              have L_cs : Int :=
                LanternHistogramNesting.divFloor
                  (instHSub.hSub (instHAdd.hAdd (instHMul.hMul T W) (instHMul.hMul p A))
                    (instHMul.hMul n B))
                  (instHMul.hMul R W);
              have U_cs : Int :=
                LanternHistogramNesting.divCeil
                  (instHSub.hSub (instHAdd.hAdd (instHMul.hMul T W) (instHMul.hMul p B))
                    (instHMul.hMul n A))
                  (instHMul.hMul R W);
              And
                (And (Int.instLEInt.le (instHMul.hMul (instHMul.hMul R W) L_pre) V_true)
                  (Int.instLEInt.le V_true (instHMul.hMul (instHMul.hMul R W) U_pre)))
                (And
                  (And (Int.instLEInt.le (instHMul.hMul (instHMul.hMul R W) L_cs) V_true)
                    (Int.instLEInt.le V_true (instHMul.hMul (instHMul.hMul R W) U_cs)))
                  (And (And (Int.instLEInt.le L_pre L_cs) (Int.instLEInt.le U_cs U_pre))
                    (And
                      (Int.instLTInt.lt
                        (LanternHistogramNesting.divFloor
                          (instHSub.hSub
                            (instHAdd.hAdd 0
                              (instHMul.hMul 2 (LanternHistogramNesting.divFloor 2 3)))
                            (instHMul.hMul 2 (LanternHistogramNesting.divCeil 1 3)))
                          2)
                        (LanternHistogramNesting.divFloor
                          (instHSub.hSub (instHAdd.hAdd (instHMul.hMul 0 3) (instHMul.hMul 2 2))
                            (instHMul.hMul 2 1))
                          (instHMul.hMul 2 3)))
                      (Int.instLTInt.lt
                        (LanternHistogramNesting.divCeil
                          (instHSub.hSub (instHAdd.hAdd (instHMul.hMul 0 3) (instHMul.hMul 2 1))
                            (instHMul.hMul 2 2))
                          (instHMul.hMul 2 3))
                        (LanternHistogramNesting.divCeil
                          (instHSub.hSub
                            (instHAdd.hAdd 0
                              (instHMul.hMul 2 (LanternHistogramNesting.divCeil 1 3)))
                            (instHMul.hMul 2 (LanternHistogramNesting.divFloor 2 3)))
                          2))))) := by sorry

theorem spec_LanternHistogramNesting_checked_intersection_unconditional_nesting_sound :
    ∀ (S L_glob U_glob L_tight U_tight x_true : Int),
  Int.instLTInt.lt 0 S →
    Int.instLEInt.le (instHMul.hMul S L_glob) x_true →
      Int.instLEInt.le x_true (instHMul.hMul S U_glob) →
        Int.instLEInt.le (instHMul.hMul S L_tight) x_true →
          Int.instLEInt.le x_true (instHMul.hMul S U_tight) →
            have L_int : Int := LanternHistogramNesting.maxZ L_glob L_tight;
            have U_int : Int := LanternHistogramNesting.minZ U_glob U_tight;
            And (Int.instLEInt.le L_int U_int)
              (And
                (And (Int.instLEInt.le (instHMul.hMul S L_int) x_true)
                  (Int.instLEInt.le x_true (instHMul.hMul S U_int)))
                (And (And (Int.instLEInt.le L_glob L_int) (Int.instLEInt.le U_int U_glob))
                  (And (And (Int.instLEInt.le L_tight L_int) (Int.instLEInt.le U_int U_tight))
                    (Int.instLEInt.le (instHSub.hSub U_int L_int)
                      (LanternHistogramNesting.minZ (instHSub.hSub U_glob L_glob)
                        (instHSub.hSub U_tight L_tight)))))) := by sorry

theorem spec_LanternHistogramNesting_common_scale_monotone_hull_unconditional_nesting_sound :
    ∀ (D_common : Int) (N_L N_U : Int → Int) (g_lo x_lo k x_hi g_hi F_k T_lo T_true T_hi p n t : Int),
  Int.instLTInt.lt 0 D_common →
    And (Int.instLEInt.le g_lo x_lo)
        (And (Int.instLEInt.le x_lo k)
          (And (Int.instLEInt.le k x_hi) (Int.instLEInt.le x_hi g_hi))) →
      And (Int.instLEInt.le (N_L k) F_k) (Int.instLEInt.le F_k (N_U k)) →
        Or
            (∀ (a b : Int),
              Int.instLEInt.le a b →
                And (Int.instLEInt.le (N_L a) (N_L b)) (Int.instLEInt.le (N_U a) (N_U b)))
            (∀ (a b : Int),
              Int.instLEInt.le a b →
                And (Int.instLEInt.le (N_L b) (N_L a)) (Int.instLEInt.le (N_U b) (N_U a))) →
          And (Int.instLEInt.le T_lo T_true) (Int.instLEInt.le T_true T_hi) →
            Int.instLEInt.le 0 t →
              Int.instLEInt.le t p →
                Int.instLEInt.le t n →
                  have p' : Int := instHSub.hSub p t;
                  have n' : Int := instHSub.hSub n t;
                  have H_loc_L : Int := LanternHistogramNesting.minZ (N_L x_lo) (N_L x_hi);
                  have H_loc_U : Int := LanternHistogramNesting.maxZ (N_U x_lo) (N_U x_hi);
                  have H_glob_L : Int := LanternHistogramNesting.minZ (N_L g_lo) (N_L g_hi);
                  have H_glob_U : Int := LanternHistogramNesting.maxZ (N_U g_lo) (N_U g_hi);
                  have L_tight_cs : Int :=
                    LanternHistogramNesting.divFloor
                      (instHSub.hSub (instHAdd.hAdd T_lo (instHMul.hMul p' H_loc_L))
                        (instHMul.hMul n' H_loc_U))
                      D_common;
                  have U_tight_cs : Int :=
                    LanternHistogramNesting.divCeil
                      (instHSub.hSub (instHAdd.hAdd T_hi (instHMul.hMul p' H_loc_U))
                        (instHMul.hMul n' H_loc_L))
                      D_common;
                  have L_glob_cs : Int :=
                    LanternHistogramNesting.divFloor
                      (instHSub.hSub (instHAdd.hAdd T_lo (instHMul.hMul p H_glob_L))
                        (instHMul.hMul n H_glob_U))
                      D_common;
                  have U_glob_cs : Int :=
                    LanternHistogramNesting.divCeil
                      (instHSub.hSub (instHAdd.hAdd T_hi (instHMul.hMul p H_glob_U))
                        (instHMul.hMul n H_glob_L))
                      D_common;
                  have V_true : Int := instHAdd.hAdd T_true (instHMul.hMul (instHSub.hSub p n) F_k);
                  And
                    (And (Int.instLEInt.le (instHMul.hMul D_common L_tight_cs) V_true)
                      (Int.instLEInt.le V_true (instHMul.hMul D_common U_tight_cs)))
                    (And (Int.instLEInt.le L_glob_cs L_tight_cs)
                      (Int.instLEInt.le U_tight_cs U_glob_cs)) := by sorry

theorem spec_LanternHistogramNesting_cobalt_1m_packed_histogram_arena_sound :
    And
  (And (Eq (instHMul.hMul (instHMul.hMul 13 257) 20) 66820)
    (And (instLTNat.lt 65536 66820) (Eq (instHSub.hSub 66820 65536) 1284)))
  (And
    (And (Eq (LanternHistogramNesting.totalPeakBytes 13) 50629)
      (And
        (Eq (instHAdd.hAdd (LanternHistogramNesting.totalPeakBytes 13) (instHMul.hMul 257 20))
          55769)
        (And (instLENat.le (instHAdd.hAdd 55769 4096) 65536)
          (Eq (instHSub.hSub 65536 55769) 9767))))
    (And
      (∀ (j n : Nat) (S : Int),
        instLTNat.lt j 13 →
          instLENat.le n (instHPow.hPow 2 (instHAdd.hAdd 7 j)) →
            Int.instLEInt.le (LanternHistogramNesting.absZ S) (instHMul.hMul 128 n.cast) →
              And
                (instLTNat.lt n
                  (instHPow.hPow 2 (instHMul.hMul 8 (LanternHistogramNesting.peakCountBytes j))))
                (And
                  (Int.instLEInt.le
                    (Int.instNegInt.neg
                      (instHPow.hPow 2
                        (instHSub.hSub (instHMul.hMul 8 (LanternHistogramNesting.peakSumBytes j))
                          1)))
                    S)
                  (Int.instLEInt.le S
                    (instHSub.hSub
                      (instHPow.hPow 2
                        (instHSub.hSub (instHMul.hMul 8 (LanternHistogramNesting.peakSumBytes j))
                          1))
                      1))))
      (∀ (n : Nat) (S : Int),
        instLENat.le n (instHPow.hPow 2 20) →
          Int.instLEInt.le (LanternHistogramNesting.absZ S) (instHMul.hMul 128 n.cast) →
            And (instLTNat.lt n (instHPow.hPow 2 32))
              (And (Int.instLEInt.le (Int.instNegInt.neg (instHPow.hPow 2 31)) S)
                (Int.instLEInt.le S (instHSub.hSub (instHPow.hPow 2 31) 1)))))) := by sorry

end

section
-- === LanternCore.V7212SuperPageAndTick127 (12 flagships) ===

theorem spec_LanternV7212SuperPageAndTick127_superpage_axis_box_encloses_all_children :
    ∀ (q K_t : List Int) (p0 : List (Prod Int Int)) (pRest : List (List (Prod Int Int)))
  (pBox : List (Prod Int Int)),
  (∀ (b : List (Prod Int Int)),
      List.instMembership.mem (List.cons p0 pRest) b → Eq b.length q.length) →
    List.instMembership.mem (List.cons p0 pRest) pBox →
      Eq (LanternV7212SuperPageAndTick127.keyInAxisBoxB K_t pBox) Bool.true →
        have hullG : List (Prod Int Int) :=
          LanternV7212SuperPageAndTick127.superpageAxisHull p0 pRest;
        And
          (And (Eq hullG.length q.length)
            (And (Eq (LanternV7212SuperPageAndTick127.boxSubsumesB hullG pBox) Bool.true)
              (Eq (LanternV7212SuperPageAndTick127.keyInAxisBoxB K_t hullG) Bool.true)))
          (And
            (And
              (Int.instLEInt.le (LanternV7212SuperPageAndTick127.boxScoreLo q hullG)
                (LanternV7212SuperPageAndTick127.boxScoreLo q pBox))
              (Int.instLEInt.le (LanternV7212SuperPageAndTick127.boxScoreHi q pBox)
                (LanternV7212SuperPageAndTick127.boxScoreHi q hullG)))
            (And
              (Int.instLEInt.le (LanternV7212SuperPageAndTick127.boxScoreLo q hullG)
                (LanternV7212SuperPageAndTick127.dotVec q K_t))
              (Int.instLEInt.le (LanternV7212SuperPageAndTick127.dotVec q K_t)
                (LanternV7212SuperPageAndTick127.boxScoreHi q hullG)))) := by sorry

theorem spec_LanternV7212SuperPageAndTick127_global_max_lower_bound_from_hot_and_superpages :
    ∀ (h0 : Int) (hRest : List Int) (slo0 shi0 : Int) (supRest : List (Prod Int Int)) (s0 : Int)
  (sRest : List Int) (W : Int → Int),
  (∀ (h : Int),
      List.instMembership.mem (List.cons h0 hRest) h →
        Exists fun (s : Int) =>
          And (List.instMembership.mem (List.cons s0 sRest) s) (Int.instLEInt.le h s)) →
    (∀ (g : Prod Int Int),
        List.instMembership.mem (List.cons (Prod.mk slo0 shi0) supRest) g →
          Exists fun (s : Int) =>
            And (List.instMembership.mem (List.cons s0 sRest) s) (Int.instLEInt.le g.fst s)) →
      (∀ (a b : Int), Int.instLEInt.le a b → Int.instLEInt.le (W a) (W b)) →
        have hotMaxLo : Int := LanternV7212SuperPageAndTick127.listMaxNE h0 hRest;
        have supMaxLo : Int :=
          LanternV7212SuperPageAndTick127.listMaxNE slo0 (List.map Prod.fst supRest);
        have M_lo : Int := LanternV7212SuperPageAndTick127.maxZ hotMaxLo supMaxLo;
        have M_true : Int := LanternV7212SuperPageAndTick127.listMaxNE s0 sRest;
        And
          (And (Int.instLEInt.le hotMaxLo M_true)
            (And (Int.instLEInt.le supMaxLo M_true) (Int.instLEInt.le M_lo M_true)))
          (∀ (S_lo S_hi s_t : Int),
            List.instMembership.mem (List.cons s0 sRest) s_t →
              Int.instLEInt.le S_lo s_t →
                Int.instLEInt.le s_t S_hi →
                  And
                    (Int.instLEInt.le (instHSub.hSub s_t M_true)
                      (LanternV7212SuperPageAndTick127.minZ 0 (instHSub.hSub S_hi M_lo)))
                    (And
                      (Int.instLEInt.le
                        (LanternV7212SuperPageAndTick127.minZ 0 (instHSub.hSub S_hi M_lo))
                        (instHSub.hSub S_hi M_lo))
                      (Int.instLEInt.le (W (instHSub.hSub s_t M_true))
                        (W (instHSub.hSub S_hi M_lo))))) := by sorry

theorem spec_LanternV7212SuperPageAndTick127_superpage_zero_center_omission_and_needle_safety :
    ∀ (d : Nat) (U_sup tau_box : Int) (pg0 : Prod Int (List (Prod Int (List Int))))
  (pgRest : List (Prod Int (List (Prod Int (List Int))))) (q K_needle : List Int)
  (box0 : List (Prod Int Int)) (boxRest : List (List (Prod Int Int)))
  (pNeedle : List (Prod Int Int)),
  (∀ (p : Prod Int (List (Prod Int (List Int)))),
      List.instMembership.mem (List.cons pg0 pgRest) p →
        And (Int.instLEInt.le 0 p.fst)
          (∀ (t : Prod Int (List Int)),
            List.instMembership.mem p.snd t →
              And (Eq t.snd.length d)
                (And (Int.instLEInt.le 0 t.fst)
                  (Int.instLEInt.le (LanternV7212SuperPageAndTick127.vecNormSq t.snd)
                    (instHMul.hMul p.fst p.fst))))) →
    Int.instLEInt.le (LanternV7212SuperPageAndTick127.superpageWeightSum (List.cons pg0 pgRest))
        U_sup →
      (∀ (b : List (Prod Int Int)),
          List.instMembership.mem (List.cons box0 boxRest) b → Eq b.length q.length) →
        List.instMembership.mem (List.cons box0 boxRest) pNeedle →
          Eq (LanternV7212SuperPageAndTick127.keyInAxisBoxB K_needle pNeedle) Bool.true →
            Int.instLTInt.lt tau_box (LanternV7212SuperPageAndTick127.dotVec q K_needle) →
              have vmaxSup : Int :=
                LanternV7212SuperPageAndTick127.listMaxNE pg0.fst (List.map Prod.fst pgRest);
              have omittedVec : List Int :=
                LanternV7212SuperPageAndTick127.superpageZeroCenterSum d (List.cons pg0 pgRest);
              have hullG : List (Prod Int Int) :=
                LanternV7212SuperPageAndTick127.superpageAxisHull box0 boxRest;
              And
                (And (Int.instLEInt.le 0 vmaxSup)
                  (And (Eq omittedVec.length d)
                    (Int.instLEInt.le (LanternV7212SuperPageAndTick127.vecNormSq omittedVec)
                      (instHMul.hMul (instHMul.hMul U_sup vmaxSup) (instHMul.hMul U_sup vmaxSup)))))
                (And
                  (Int.instLEInt.le (LanternV7212SuperPageAndTick127.dotVec q K_needle)
                    (LanternV7212SuperPageAndTick127.boxScoreHi q hullG))
                  (And
                    (Int.instLTInt.lt tau_box (LanternV7212SuperPageAndTick127.boxScoreHi q hullG))
                    (Not
                      (Int.instLEInt.le (LanternV7212SuperPageAndTick127.boxScoreHi q hullG)
                        tau_box)))) := by sorry

theorem spec_LanternV7212SuperPageAndTick127_parallel_threshold_partition_budget_sound :
    ∀ (tau tau' B : Int) (pages : List LanternV7212SuperPageAndTick127.PageCandidate),
  (∀ (p : LanternV7212SuperPageAndTick127.PageCandidate),
      List.instMembership.mem pages p →
        And (Int.instLEInt.le 0 p.err) (Int.instLEInt.le p.err p.cost)) →
    Int.instLEInt.le tau tau' →
      have A : List LanternV7212SuperPageAndTick127.PageCandidate :=
        LanternV7212SuperPageAndTick127.activePages tau pages;
      have O : List LanternV7212SuperPageAndTick127.PageCandidate :=
        LanternV7212SuperPageAndTick127.omittedPages tau pages;
      And
        (And
          (∀ (p : LanternV7212SuperPageAndTick127.PageCandidate),
            Iff (List.instMembership.mem A p)
              (And (List.instMembership.mem pages p) (Int.instLTInt.lt tau p.cost)))
          (∀ (p : LanternV7212SuperPageAndTick127.PageCandidate),
            Iff (List.instMembership.mem O p)
              (And (List.instMembership.mem pages p) (Int.instLEInt.le p.cost tau))))
        (And
          (∀ (p : LanternV7212SuperPageAndTick127.PageCandidate),
            Not (And (List.instMembership.mem A p) (List.instMembership.mem O p)))
          (And
            (And
              (∀ (p : LanternV7212SuperPageAndTick127.PageCandidate),
                Iff (List.instMembership.mem pages p)
                  (Or (List.instMembership.mem A p) (List.instMembership.mem O p)))
              (And (Eq (instHAdd.hAdd A.length O.length) pages.length)
                (Eq
                  (instHAdd.hAdd (LanternV7212SuperPageAndTick127.sumPageCosts A)
                    (LanternV7212SuperPageAndTick127.sumPageCosts O))
                  (LanternV7212SuperPageAndTick127.sumPageCosts pages))))
            (And
              (Int.instLEInt.le (LanternV7212SuperPageAndTick127.sumPageCosts O)
                (LanternV7212SuperPageAndTick127.sumPageCosts
                  (LanternV7212SuperPageAndTick127.omittedPages tau' pages)))
              (And (Int.instLEInt.le 0 (LanternV7212SuperPageAndTick127.sumPageErrs O))
                (And
                  (Int.instLEInt.le (LanternV7212SuperPageAndTick127.sumPageErrs O)
                    (LanternV7212SuperPageAndTick127.sumPageCosts O))
                  (Int.instLEInt.le (LanternV7212SuperPageAndTick127.sumPageCosts O) B →
                    Int.instLEInt.le (LanternV7212SuperPageAndTick127.sumPageErrs O) B)))))) := by sorry

theorem spec_LanternV7212SuperPageAndTick127_v72_12_two_level_budget_composition_sound :
    ∀ (st : LanternV7212SuperPageAndTick127.V7212BudgetState),
  LanternV7212SuperPageAndTick127.V7212TwoLevelSealPremise st →
    LanternV7212SuperPageAndTick127.V7212TwoLevelGateCertificate st →
      have E_tot : Int := LanternV7212SuperPageAndTick127.v7212TotalCertifiedBudget st;
      And (Int.instLEInt.le 0 E_tot)
        (And (Int.instLEInt.le st.errZYNorm E_tot)
          (And (Int.instLEInt.le (instHMul.hMul 10 E_tot) st.yNorm)
            (And (Int.instLEInt.le (instHMul.hMul 10 st.errZYNorm) st.yNorm)
              (Eq st.yNorm 0 → And (Eq E_tot 0) (Eq st.errZYNorm 0))))) := by sorry

theorem spec_LanternV7212SuperPageAndTick127_v72_12_unsound_superpage_seal_breaks_gate_witness :
    Exists fun (st_bad : LanternV7212SuperPageAndTick127.V7212BudgetState) =>
  And (LanternV7212SuperPageAndTick127.V7212TwoLevelGateCertificate st_bad)
    (And (Not (LanternV7212SuperPageAndTick127.V7212TwoLevelSealPremise st_bad))
      (Not (Int.instLEInt.le (instHMul.hMul 10 st_bad.errZYNorm) st_bad.yNorm))) := by sorry

theorem spec_LanternV7212SuperPageAndTick127_unimodular_unitriangular_shear_preserves_rank :
    ∀ (n m i j : Nat) (c d : Int) (x : List Int) (M : List (List Int)) (v : List Int)
  (detFn : List (List Int) → Int) (L : Nat → Nat → Int),
  Ne i j →
    Eq M.length n →
      (∀ (row : List Int), List.instMembership.mem M row → Eq row.length m) →
        instLTNat.lt i n →
          instLTNat.lt j n →
            (∀ (r1 r2 : List Int),
                Eq r1.length m →
                  Eq r2.length m →
                    Eq
                      (detFn
                        (LanternV7212SuperPageAndTick127.listSetAt M i
                          (LanternV7212SuperPageAndTick127.vecAdd r1
                            (LanternV7212SuperPageAndTick127.vecScale c r2))))
                      (instHAdd.hAdd (detFn (LanternV7212SuperPageAndTick127.listSetAt M i r1))
                        (instHMul.hMul c
                          (detFn (LanternV7212SuperPageAndTick127.listSetAt M i r2))))) →
              Eq
                  (detFn
                    (LanternV7212SuperPageAndTick127.listSetAt M i
                      (LanternV7212SuperPageAndTick127.listGetAt List.nil M j)))
                  0 →
                (∀ (r : Nat), instLTNat.lt r n → Eq (L r r) 1) →
                  (∀ (r col : Nat), instLTNat.lt r col → instLTNat.lt col n → Eq (L r col) 0) →
                    And
                      (And
                        (Eq
                          (LanternV7212SuperPageAndTick127.shearVec i j (Int.instNegInt.neg c)
                            (LanternV7212SuperPageAndTick127.shearVec i j c x))
                          x)
                        (And
                          (Eq
                            (LanternV7212SuperPageAndTick127.shearVec i j c
                              (LanternV7212SuperPageAndTick127.shearVec i j (Int.instNegInt.neg c)
                                x))
                            x)
                          (Eq
                            (LanternV7212SuperPageAndTick127.shearMat i j (Int.instNegInt.neg c)
                              (LanternV7212SuperPageAndTick127.shearMat i j c M))
                            M)))
                      (And
                        (And
                          (Eq
                            (LanternV7212SuperPageAndTick127.matVecMul
                              (LanternV7212SuperPageAndTick127.shearMat i j c M) v)
                            (LanternV7212SuperPageAndTick127.shearVec i j c
                              (LanternV7212SuperPageAndTick127.matVecMul M v)))
                          (Iff
                            (Eq (LanternV7212SuperPageAndTick127.matVecMul M v)
                              (LanternV7212SuperPageAndTick127.vecZero n))
                            (Eq
                              (LanternV7212SuperPageAndTick127.matVecMul
                                (LanternV7212SuperPageAndTick127.shearMat i j c M) v)
                              (LanternV7212SuperPageAndTick127.vecZero n))))
                        (And
                          (Iff
                            (∀ (row : List Int),
                              List.instMembership.mem M row →
                                ∀ (e : Int),
                                  List.instMembership.mem row e →
                                    Exists fun (q : Int) => Eq e (instHMul.hMul d q))
                            (∀ (row : List Int),
                              List.instMembership.mem
                                  (LanternV7212SuperPageAndTick127.shearMat i j c M) row →
                                ∀ (e : Int),
                                  List.instMembership.mem row e →
                                    Exists fun (q : Int) => Eq e (instHMul.hMul d q)))
                          (And
                            (Eq (detFn (LanternV7212SuperPageAndTick127.shearMat i j c M))
                              (instHMul.hMul 1 (detFn M)))
                            (And (Eq (instHMul.hMul 1 (detFn M)) (detFn M))
                              (Eq (LanternV7212SuperPageAndTick127.detMat n L) 1))))) := by sorry

theorem spec_LanternV7212SuperPageAndTick127_mixed_multiplicity_hermite_root_count_164_gt_163 :
    ∀ (specs : List (Prod Int Nat)) (P163 B_top R_lower : List Int) (c : Int) (d_top : Nat),
  Eq (LanternV7212SuperPageAndTick127.pairwiseDistinctNodesB specs) Bool.true →
    instLENat.le P163.length 164 →
      (∀ (sp : Prod Int Nat),
          List.instMembership.mem LanternV7212SuperPageAndTick127.carbon127HermiteSpec sp →
            Eq (LanternV7212SuperPageAndTick127.iterHornerVanishesB sp.fst sp.snd P163) Bool.true) →
        Ne (LanternV7212SuperPageAndTick127.polyCoeffAt B_top d_top) 0 →
          instLENat.le R_lower.length d_top →
            Eq
                (LanternV7212SuperPageAndTick127.hasNonZero
                  (LanternV7212SuperPageAndTick127.polyAdd
                    (LanternV7212SuperPageAndTick127.vecScale c B_top) R_lower))
                Bool.false →
              And
                (∀ (P : List Int),
                  instLENat.le P.length (LanternV7212SuperPageAndTick127.sumHermiteMult specs) →
                    (∀ (sp : Prod Int Nat),
                        List.instMembership.mem specs sp →
                          Eq (LanternV7212SuperPageAndTick127.iterHornerVanishesB sp.fst sp.snd P)
                            Bool.true) →
                      Eq (LanternV7212SuperPageAndTick127.hasNonZero P) Bool.false)
                (And
                  (And (Eq LanternV7212SuperPageAndTick127.carbon127HermiteSpec.length 13)
                    (And
                      (Eq
                        (LanternV7212SuperPageAndTick127.pairwiseDistinctNodesB
                          LanternV7212SuperPageAndTick127.carbon127HermiteSpec)
                        Bool.true)
                      (And (Eq (instHAdd.hAdd (instHMul.hMul 5 12) (instHMul.hMul 8 13)) 164)
                        (And (instLTNat.lt 163 164)
                          (And
                            (Eq
                              (LanternV7212SuperPageAndTick127.sumHermiteMult
                                LanternV7212SuperPageAndTick127.carbon127HermiteSpec)
                              164)
                            (Eq (LanternV7212SuperPageAndTick127.hasNonZero P163) Bool.false))))))
                  (And (Eq c 0)
                    (Eq (LanternV7212SuperPageAndTick127.hasNonZero R_lower) Bool.false))) := by sorry

theorem spec_LanternV7212SuperPageAndTick127_bernstein_convex_hull_enclosure_on_unit_interval :
    ∀ (d : Nat) (b : Nat → Int) (n n1 n2 D : Int),
  Int.instLTInt.lt 0 D →
    And (Int.instLEInt.le 0 n) (Int.instLEInt.le n D) →
      And (Int.instLEInt.le 0 n1) (Int.instLEInt.le n1 D) →
        And (Int.instLEInt.le 0 n2) (Int.instLEInt.le n2 D) →
          have bLo : Int := LanternV7212SuperPageAndTick127.controlMin b d;
          have bHi : Int := LanternV7212SuperPageAndTick127.controlMax b d;
          And
            (And (Int.instLTInt.lt 0 (instHPow.hPow D d))
              (Eq (LanternV7212SuperPageAndTick127.bernsteinEvalScaled d (fun (x : Nat) => 1) n D)
                (instHPow.hPow D d)))
            (And
              (And
                (Int.instLEInt.le (instHMul.hMul bLo (instHPow.hPow D d))
                  (LanternV7212SuperPageAndTick127.bernsteinEvalScaled d b n D))
                (Int.instLEInt.le (LanternV7212SuperPageAndTick127.bernsteinEvalScaled d b n D)
                  (instHMul.hMul bHi (instHPow.hPow D d))))
              (Int.instLEInt.le
                (LanternV7212SuperPageAndTick127.absZ
                  (instHSub.hSub (LanternV7212SuperPageAndTick127.bernsteinEvalScaled d b n1 D)
                    (LanternV7212SuperPageAndTick127.bernsteinEvalScaled d b n2 D)))
                (instHMul.hMul (instHSub.hSub bHi bLo) (instHPow.hPow D d)))) := by sorry

theorem spec_LanternV7212SuperPageAndTick127_farkas_dual_obstruction_certificate_sound :
    ∀ (R J : Nat) (w G : Nat → Int) (H : Nat → Nat → Int) (c_num : Nat → Int) (B q_c : Int),
  Int.instLEInt.le 0 B →
    Int.instLTInt.lt 0 q_c →
      (∀ (r : Nat), instLTNat.lt r R → Int.instLEInt.le 0 (w r)) →
        (∀ (j : Nat),
            instLTNat.lt j J →
              Eq
                (LanternV7212SuperPageAndTick127.finSum
                  (fun (r : Nat) => instHMul.hMul (w r) (H j r)) R)
                0) →
          Int.instLTInt.lt (instHMul.hMul B (LanternV7212SuperPageAndTick127.finSum w R))
              (LanternV7212SuperPageAndTick127.finSum (fun (r : Nat) => instHMul.hMul (w r) (G r))
                R) →
            have V : Nat → Int := fun (r : Nat) =>
              instHAdd.hAdd (instHMul.hMul q_c (G r))
                (LanternV7212SuperPageAndTick127.finSum
                  (fun (j : Nat) => instHMul.hMul (c_num j) (H j r)) J);
            And
              (And (Int.instLTInt.lt 0 (LanternV7212SuperPageAndTick127.finSum w R))
                (Eq
                  (LanternV7212SuperPageAndTick127.finSum
                    (fun (r : Nat) => instHMul.hMul (w r) (V r)) R)
                  (instHMul.hMul q_c
                    (LanternV7212SuperPageAndTick127.finSum
                      (fun (r : Nat) => instHMul.hMul (w r) (G r)) R))))
              (And
                (Int.instLTInt.lt (instHMul.hMul q_c B)
                  (LanternV7212SuperPageAndTick127.maxAbsOnGrid V R))
                (And
                  (Exists fun (r : Nat) =>
                    And (instLTNat.lt r R)
                      (And (Int.instLTInt.lt 0 (w r))
                        (Int.instLTInt.lt (instHMul.hMul q_c B)
                          (LanternV7212SuperPageAndTick127.absZ (V r)))))
                  (instLTNat.lt 1000000 3562274))) := by sorry

theorem spec_LanternV7212SuperPageAndTick127_exact_2m149_grid_cancellation_preserves_2m54_needle :
    let ulp53 : Int := (2 : Int) ^ 97
    let c_exact : Int := (2 : Int) ^ 88
    (LanternV7212SuperPageAndTick127.attack10Page2m149.length = 128 ∧
     LanternV7212SuperPageAndTick127.listSum [(2 : Int) ^ 149, (2 : Int) ^ 95, -((2 : Int) ^ 149)] = (2 : Int) ^ 95 ∧
     LanternV7212SuperPageAndTick127.listSum LanternV7212SuperPageAndTick127.attack10Page2m149 = (2 : Int) ^ 95 ∧
     (∀ a eps : Int, (a + eps) + (-a) = eps ∧ (a + (-a)) + eps = eps)) ∧
    (LanternV7212SuperPageAndTick127.listSum LanternV7212SuperPageAndTick127.attack10Page2m149 / 128 = c_exact ∧
     LanternV7212SuperPageAndTick127.listSum LanternV7212SuperPageAndTick127.attack10Page2m149 % 128 = 0 ∧
     128 * c_exact = (2 : Int) ^ 95 ∧
     c_exact = ((2 : Int) ^ 23) * ((2 : Int) ^ 65) ∧
     (-126 : Int) ≤ (88 : Int) - 149 ∧ (88 : Int) - 149 ≤ 127 ∧
     c_exact - c_exact = 0 ∧
     LanternV7212SuperPageAndTick127.listSum (LanternV7212SuperPageAndTick127.attack10Page2m149.map (fun v => v - c_exact)) = 0) ∧
    (LanternV7212SuperPageAndTick127.truncToPosStep ulp53 ((2 : Int) ^ 149 + (2 : Int) ^ 95) = (2 : Int) ^ 149 ∧
     LanternV7212SuperPageAndTick127.truncToPosStep ulp53 ((2 : Int) ^ 149 + (2 : Int) ^ 95) + (-((2 : Int) ^ 149)) = 0 ∧
     LanternV7212SuperPageAndTick127.roundNearestEvenPosStep ulp53 ((2 : Int) ^ 149 + (2 : Int) ^ 95) = (2 : Int) ^ 149 ∧
     LanternV7212SuperPageAndTick127.roundNearestEvenPosStep ulp53 ((2 : Int) ^ 149 + (2 : Int) ^ 95) + (-((2 : Int) ^ 149)) = 0 ∧
     (0 : Int) ≠ (2 : Int) ^ 95) := by sorry

theorem spec_LanternV7212SuperPageAndTick127_tick127_contiguous_130_and_tick131_honest_barrier :
    And
  (And
    (∀ (T : Int),
      Int.instLEInt.le (-130) T →
        Int.instLEInt.le T 130 →
          Or (And (Int.instLEInt.le (-126) T) (Int.instLEInt.le T 126))
            (Or (Or (Eq T (-127)) (Eq T 127))
              (Or (Eq T (-128))
                (Or (Eq T 128) (Or (Eq T (-129)) (Or (Eq T 129) (Or (Eq T (-130)) (Eq T 130))))))))
    (And (Eq (instHAdd.hAdd 1520 1) 1521) (Eq (instHAdd.hAdd (instHMul.hMul 2 1521) 1) 3043)))
  (And (Int.instLTInt.lt (instHMul.hMul 126 (instHPow.hPow 127 156)) (instHPow.hPow 131 156))
    (Int.instLTInt.lt (instHMul.hMul (instHMul.hMul 24 1000000) (instHPow.hPow 127 156))
      (instHMul.hMul 191109 (instHPow.hPow 131 156)))) := by sorry

end

section
-- === LanternCore.V26AdaptiveMoments (10 flagships) ===

theorem spec_LanternV26AdaptiveMoments_discrete_holder_power_mean_transfer_19 :
    ∀ (pts : List (Prod Nat Nat)) (A R p : Nat),
  instLENat.le (LanternV26AdaptiveMoments.sumWeights pts) A →
    instLENat.le 1 p →
      instLENat.le p 19 →
        instLENat.le (LanternV26AdaptiveMoments.weightedMoment 19 pts)
            (instHMul.hMul A (instHPow.hPow R 19)) →
          And
            (instLENat.le (instHPow.hPow (LanternV26AdaptiveMoments.weightedMoment p pts) 19)
              (instHMul.hMul (instHPow.hPow A (instHSub.hSub 19 p))
                (instHPow.hPow (LanternV26AdaptiveMoments.weightedMoment 19 pts) p)))
            (instLENat.le (LanternV26AdaptiveMoments.weightedMoment p pts)
              (instHMul.hMul A (instHPow.hPow R p))) := by sorry

theorem spec_LanternV26AdaptiveMoments_power_mean_slack_mass_and_missing_A_counterexample :
    ∀ (pts : List (Prod Nat Nat)) (A_tight A_slack R p : Nat),
  instLENat.le (LanternV26AdaptiveMoments.sumWeights pts) A_tight →
    instLENat.le A_tight A_slack →
      instLENat.le 1 p →
        instLENat.le p 19 →
          instLENat.le (LanternV26AdaptiveMoments.weightedMoment 19 pts)
              (instHMul.hMul A_tight (instHPow.hPow R 19)) →
            have slackPt : Prod Nat Nat :=
              Prod.mk (instHSub.hSub A_slack (LanternV26AdaptiveMoments.sumWeights pts)) 0;
            And (Eq (LanternV26AdaptiveMoments.sumWeights (List.cons slackPt pts)) A_slack)
              (And
                (Eq (LanternV26AdaptiveMoments.weightedMoment p (List.cons slackPt pts))
                  (LanternV26AdaptiveMoments.weightedMoment p pts))
                (And
                  (instLENat.le (LanternV26AdaptiveMoments.weightedMoment p pts)
                    (instHMul.hMul A_slack (instHPow.hPow R p)))
                  (And (GT.gt A_slack 0 → True)
                    (And
                      (instLTNat.lt 1
                        (LanternV26AdaptiveMoments.sumWeights (List.cons (Prod.mk 3 1) List.nil)))
                      (And
                        (instLENat.le
                          (LanternV26AdaptiveMoments.weightedMoment 19
                            (List.cons (Prod.mk 3 1) List.nil))
                          (instHMul.hMul 1 (instHPow.hPow 2 19)))
                        (Not
                          (instLENat.le
                            (LanternV26AdaptiveMoments.weightedMoment 1
                              (List.cons (Prod.mk 3 1) List.nil))
                            (instHMul.hMul 1 (instHPow.hPow 2 1))))))))) := by sorry

theorem spec_LanternV26AdaptiveMoments_v26_truncation_tail_and_schedule_thresholds_sound :
    ∀ (z : Nat),
  And
    (instLENat.le z 557 →
      And (instLTNat.lt (LanternV26AdaptiveMoments.v26SelectDegree z) 18)
        (LanternV26AdaptiveMoments.tailCeilLeOne z (LanternV26AdaptiveMoments.v26SelectDegree z)))
    (And (instLENat.le z 1003 → LanternV26AdaptiveMoments.tailCeilLeOne z 18)
      (And (Not (LanternV26AdaptiveMoments.tailCeilLeOne 6 4))
        (And (Not (LanternV26AdaptiveMoments.tailCeilLeOne 108 8))
          (And (Not (LanternV26AdaptiveMoments.tailCeilLeOne 373 12))
            (And (Not (LanternV26AdaptiveMoments.tailCeilLeOne 558 14))
              (Not (LanternV26AdaptiveMoments.tailCeilLeOne 1004 18))))))) := by sorry

theorem spec_LanternV26AdaptiveMoments_v26_compact_relative_10pct_algebraic_equivalence :
    ∀ (D : Int) (coords : List (Prod Int Int)),
  And
    (Eq
      (instHSub.hSub (LanternV26AdaptiveMoments.compactResSq D coords)
        (LanternV26AdaptiveMoments.compactRhsSq D coords))
      (instHMul.hMul 99
        (instHSub.hSub (instHMul.hMul 100 (LanternV26AdaptiveMoments.origErrSq128 D coords))
          (LanternV26AdaptiveMoments.origSigSq coords))))
    (Iff
      (Int.instLEInt.le (instHMul.hMul 100 (LanternV26AdaptiveMoments.origErrSq128 D coords))
        (LanternV26AdaptiveMoments.origSigSq coords))
      (Int.instLEInt.le (LanternV26AdaptiveMoments.compactResSq D coords)
        (LanternV26AdaptiveMoments.compactRhsSq D coords))) := by sorry

theorem spec_LanternV26AdaptiveMoments_v26_compact_gate_endpoint_convexity_sound :
    ∀ (Dmin D Dmax : Int) (boxCoords : List (Prod Int (Prod Int (Prod Int Int)))),
  Int.instLTInt.lt 0 Dmin →
    Int.instLEInt.le Dmin D →
      Int.instLEInt.le D Dmax →
        (∀ (i : Nat) (hi : instLTNat.lt i boxCoords.length),
            And
              (Int.instLEInt.le (List.instGetElemNatLtLength.getElem boxCoords i hi).fst
                (List.instGetElemNatLtLength.getElem boxCoords i hi).snd.snd.fst)
              (Int.instLEInt.le (List.instGetElemNatLtLength.getElem boxCoords i hi).snd.snd.fst
                (List.instGetElemNatLtLength.getElem boxCoords i hi).snd.fst)) →
          Int.instLEInt.le (LanternV26AdaptiveMoments.compactEndpointResSq Dmin boxCoords)
              (LanternV26AdaptiveMoments.compactRhsSq Dmin
                (LanternV26AdaptiveMoments.boxInteriorCoords boxCoords)) →
            Int.instLEInt.le (LanternV26AdaptiveMoments.compactEndpointResSq Dmax boxCoords)
                (LanternV26AdaptiveMoments.compactRhsSq Dmax
                  (LanternV26AdaptiveMoments.boxInteriorCoords boxCoords)) →
              And (Int.instLTInt.lt 0 D)
                (And
                  (Int.instLEInt.le
                    (LanternV26AdaptiveMoments.compactResSq D
                      (LanternV26AdaptiveMoments.boxInteriorCoords boxCoords))
                    (LanternV26AdaptiveMoments.compactRhsSq D
                      (LanternV26AdaptiveMoments.boxInteriorCoords boxCoords)))
                  (Int.instLEInt.le
                    (instHMul.hMul 100
                      (LanternV26AdaptiveMoments.origErrSq128 D
                        (LanternV26AdaptiveMoments.boxInteriorCoords boxCoords)))
                    (LanternV26AdaptiveMoments.origSigSq
                      (LanternV26AdaptiveMoments.boxInteriorCoords boxCoords)))) := by sorry

theorem spec_LanternV26AdaptiveMoments_v26_zero_target_and_tiny_bf16_exclusion_sound :
    ∀ (Dmin D U : Int) (zeroCoords : List (Prod Int Int))
  (boxCoords : List (Prod Int (Prod Int (Prod Int Int)))) (idx : Nat)
  (hidx : instLTNat.lt idx boxCoords.length),
  Int.instLTInt.lt 0 Dmin →
    Int.instLEInt.le Dmin D →
      (∀ (i : Nat) (hi : instLTNat.lt i boxCoords.length),
          And
            (Int.instLEInt.le (List.instGetElemNatLtLength.getElem boxCoords i hi).fst
              (List.instGetElemNatLtLength.getElem boxCoords i hi).snd.snd.fst)
            (Int.instLEInt.le (List.instGetElemNatLtLength.getElem boxCoords i hi).snd.snd.fst
              (List.instGetElemNatLtLength.getElem boxCoords i hi).snd.fst)) →
        Or (Int.instLTInt.lt 0 (List.instGetElemNatLtLength.getElem boxCoords idx hidx).fst)
            (Int.instLTInt.lt (List.instGetElemNatLtLength.getElem boxCoords idx hidx).snd.fst 0) →
          Int.instLEInt.le (LanternV26AdaptiveMoments.boxMaxAbsSum boxCoords) U →
            Int.instLTInt.lt (instHMul.hMul (instHMul.hMul 11 (instHPow.hPow 2 126)) U)
                (instHMul.hMul 10 Dmin) →
              And
                (Eq (LanternV26AdaptiveMoments.origSigSq zeroCoords) 0 →
                  Int.instLEInt.le
                      (instHMul.hMul 100 (LanternV26AdaptiveMoments.origErrSq128 D zeroCoords))
                      (LanternV26AdaptiveMoments.origSigSq zeroCoords) →
                    Eq (LanternV26AdaptiveMoments.vecNormSqSecond zeroCoords) 0)
                (Not
                  (Int.instLEInt.le
                    (instHMul.hMul 100 (LanternV26AdaptiveMoments.bf16LatticeErrSq D boxCoords))
                    (instHMul.hMul (instHPow.hPow 2 252)
                      (LanternV26AdaptiveMoments.origSigSq
                        (LanternV26AdaptiveMoments.boxInteriorCoords boxCoords))))) := by sorry

theorem spec_LanternV26AdaptiveMoments_v26_factor_restoration_and_anchor_shift_enclosure :
    ∀ (Q S G0 Gf Ga y err v_true f_1mX f_Xh dl dh al ah : Int) (s e : Nat),
  Int.instLTInt.lt 0 Q →
    Int.instLTInt.lt 0 S →
      Int.instLTInt.lt 0 G0 →
        Int.instLTInt.lt 0 Gf →
          Int.instLTInt.lt 0 Ga →
            Int.instLEInt.le 0 err →
              Int.instLEInt.le
                  (instHMul.hMul (instHMul.hMul (instHSub.hSub y err) (instHPow.hPow 2 s)) G0)
                  (instHMul.hMul v_true S) →
                Int.instLEInt.le (instHMul.hMul v_true S)
                    (instHMul.hMul (instHMul.hMul (instHAdd.hAdd y err) (instHPow.hPow 2 s)) G0) →
                  Or (And (Int.instLEInt.le 0 dl) (Int.instLEInt.le dl dh))
                      (And (Int.instLEInt.le dl dh) (Int.instLEInt.le dh 0)) →
                    Int.instLEInt.le (instHMul.hMul dl Gf) (instHMul.hMul f_1mX Q) →
                      Int.instLEInt.le (instHMul.hMul f_1mX Q) (instHMul.hMul dh Gf) →
                        And (Int.instLEInt.le 0 al) (Int.instLEInt.le al ah) →
                          Int.instLEInt.le (instHMul.hMul al Ga) (instHMul.hMul f_Xh Q) →
                            Int.instLEInt.le (instHMul.hMul f_Xh Q) (instHMul.hMul ah Ga) →
                              have v0 : Prod Int Int :=
                                Prod.mk (instHMul.hMul (instHSub.hSub y err) (instHPow.hPow 2 s))
                                  (instHMul.hMul (instHAdd.hAdd y err) (instHPow.hPow 2 s));
                              have ve : Prod Int Int :=
                                LanternV26AdaptiveMoments.iteratedFactorRestore Q e v0 dl dh;
                              have out : Prod Int Int :=
                                LanternV26AdaptiveMoments.v26Pair Q ve al ah;
                              have G_tot : Int :=
                                instHMul.hMul (instHMul.hMul G0 (instHPow.hPow Gf e)) Ga;
                              And (Int.instLEInt.le ve.fst ve.snd)
                                (And (Int.instLEInt.le out.fst out.snd)
                                  (And
                                    (Int.instLEInt.le (instHMul.hMul out.fst G_tot)
                                      (instHMul.hMul
                                        (instHMul.hMul
                                          (instHMul.hMul v_true (instHPow.hPow f_1mX e)) f_Xh)
                                        S))
                                    (Int.instLEInt.le
                                      (instHMul.hMul
                                        (instHMul.hMul
                                          (instHMul.hMul v_true (instHPow.hPow f_1mX e)) f_Xh)
                                        S)
                                      (instHMul.hMul out.snd G_tot)))) := by sorry

theorem spec_LanternV26AdaptiveMoments_v26_hybrid_signed_refinement_box_sound :
    ∀ (u S_raw G D_lo D_hi D_true : Int) (rawCoords : List (Prod Int (Prod Int (Prod Int Int)))),
  Int.instLTInt.lt 0 u →
    Int.instLTInt.lt 0 S_raw →
      Int.instLTInt.lt 0 G →
        Int.instLTInt.lt 0 D_lo →
          Int.instLEInt.le (instHMul.hMul D_lo G) (instHMul.hMul D_true (instHMul.hMul u S_raw)) →
            Int.instLEInt.le (instHMul.hMul D_true (instHMul.hMul u S_raw)) (instHMul.hMul D_hi G) →
              (∀ (i : Nat) (hi : instLTNat.lt i rawCoords.length),
                  And
                    (Int.instLEInt.le
                      (instHMul.hMul (List.instGetElemNatLtLength.getElem rawCoords i hi).fst G)
                      (instHMul.hMul
                        (List.instGetElemNatLtLength.getElem rawCoords i hi).snd.snd.fst S_raw))
                    (Int.instLEInt.le
                      (instHMul.hMul
                        (List.instGetElemNatLtLength.getElem rawCoords i hi).snd.snd.fst S_raw)
                      (instHMul.hMul (List.instGetElemNatLtLength.getElem rawCoords i hi).snd.fst
                        G))) →
                Int.instLEInt.le
                    (LanternV26AdaptiveMoments.compactEndpointResSq D_lo
                      (LanternV26AdaptiveMoments.hybridBoxCoords u rawCoords))
                    (LanternV26AdaptiveMoments.compactRhsSq D_lo
                      (LanternV26AdaptiveMoments.boxInteriorCoords
                        (LanternV26AdaptiveMoments.hybridBoxCoords u rawCoords))) →
                  Int.instLEInt.le
                      (LanternV26AdaptiveMoments.compactEndpointResSq D_hi
                        (LanternV26AdaptiveMoments.hybridBoxCoords u rawCoords))
                      (LanternV26AdaptiveMoments.compactRhsSq D_hi
                        (LanternV26AdaptiveMoments.boxInteriorCoords
                          (LanternV26AdaptiveMoments.hybridBoxCoords u rawCoords))) →
                    And (Int.instLTInt.lt 0 D_true)
                      (Int.instLEInt.le
                        (instHMul.hMul 100
                          (LanternV26AdaptiveMoments.origErrSq128 D_true
                            (LanternV26AdaptiveMoments.boxInteriorCoords rawCoords)))
                        (LanternV26AdaptiveMoments.origSigSq
                          (LanternV26AdaptiveMoments.boxInteriorCoords rawCoords))) := by sorry

theorem spec_LanternV26AdaptiveMoments_v26_nonpositive_denominator_breaks_gate_witness :
    let boxZero : List (Int × Int × Int × Int) := [(0, 0, 0, 1)]
    let boxPole : List (Int × Int × Int × Int) := [(0, 0, 0, 0)]
    (LanternV26AdaptiveMoments.compactEndpointResSq 0 boxZero ≤ LanternV26AdaptiveMoments.compactRhsSq 0 (LanternV26AdaptiveMoments.boxInteriorCoords boxZero) ∧
     LanternV26AdaptiveMoments.origSigSq (LanternV26AdaptiveMoments.boxInteriorCoords boxZero) = 0 ∧
     LanternV26AdaptiveMoments.vecNormSqSecond (LanternV26AdaptiveMoments.boxInteriorCoords boxZero) ≠ 0) ∧
    (LanternV26AdaptiveMoments.compactEndpointResSq (-1) boxPole ≤ LanternV26AdaptiveMoments.compactRhsSq (-1) (LanternV26AdaptiveMoments.boxInteriorCoords boxPole) ∧
     LanternV26AdaptiveMoments.compactEndpointResSq 1 boxPole ≤ LanternV26AdaptiveMoments.compactRhsSq 1 (LanternV26AdaptiveMoments.boxInteriorCoords boxPole) ∧
     (-1 : Int) ≤ 0 ∧ (0 : Int) ≤ 1 ∧ 128 * (0 : Int) = 0) ∧
    ((99 * (-128 : Int) - 12800 * (-1) * 1) * (99 * (-128) - 12800 * (-1) * 1) ≤
        (1280 * (-1 : Int)) * (1280 * (-1)) * (1 * 1) ∧
     ¬ (LanternV26AdaptiveMoments.absZ (99 * (-128 : Int) - 12800 * (-1) * 1) ≤ 1280 * (-1) * LanternV26AdaptiveMoments.absZ 1)) := by sorry

theorem spec_LanternV26AdaptiveMoments_v27_causal_nearmiss_deg18_futility_sound :
    ∀ (D_lo D_hi D'_lo D'_hi Δ_D ZmaxSq : Int)
  (specs : List (Prod Int (Prod Int (Prod Int (Prod Int (Prod Int Int)))))) (zs_any : List Int),
  Int.instLTInt.lt 0 D_lo →
    And (Int.instLEInt.le D_lo D'_lo)
        (And (Int.instLEInt.le D'_lo D'_hi) (Int.instLEInt.le D'_hi D_hi)) →
      Int.instLEInt.le 0 Δ_D →
        And (Int.instLEInt.le D'_lo (instHAdd.hAdd D_lo Δ_D))
            (Int.instLEInt.le (instHSub.hSub D_hi Δ_D) D'_hi) →
          (∀ (i : Nat) (hi : instLTNat.lt i specs.length),
              have s : Prod Int (Prod Int (Prod Int (Prod Int (Prod Int Int)))) :=
                List.instGetElemNatLtLength.getElem specs i hi;
              And (Int.instLEInt.le s.snd.snd.fst (instHAdd.hAdd s.fst s.snd.snd.snd.snd.fst))
                (And
                  (Int.instLEInt.le (instHSub.hSub s.snd.fst s.snd.snd.snd.snd.fst)
                    s.snd.snd.snd.fst)
                  (Int.instLEInt.le s.snd.snd.fst s.snd.snd.snd.fst))) →
            have box18 : List (Prod Int (Prod Int (Prod Int Int))) :=
              LanternV26AdaptiveMoments.v27Deg18Box List.nil specs;
            have box18_any : List (Prod Int (Prod Int (Prod Int Int))) :=
              LanternV26AdaptiveMoments.v27Deg18Box zs_any specs;
            And
              (Or
                  (Int.instLTInt.lt
                    (instHMul.hMul
                      (instHMul.hMul (instHMul.hMul 1280 (instHAdd.hAdd D_lo Δ_D))
                        (instHMul.hMul 1280 (instHAdd.hAdd D_lo Δ_D)))
                      (LanternV26AdaptiveMoments.vecNormSqSecond
                        (LanternV26AdaptiveMoments.boxInteriorCoords box18)))
                    (LanternV26AdaptiveMoments.v27OptResSq D_lo Δ_D specs))
                  (Int.instLTInt.lt
                    (instHMul.hMul
                      (instHMul.hMul (instHMul.hMul 1280 D_hi) (instHMul.hMul 1280 D_hi))
                      (LanternV26AdaptiveMoments.vecNormSqSecond
                        (LanternV26AdaptiveMoments.boxInteriorCoords box18)))
                    (LanternV26AdaptiveMoments.v27OptResSq D_hi Δ_D specs)) →
                Not
                  (And
                    (Int.instLEInt.le (LanternV26AdaptiveMoments.compactEndpointResSq D'_lo box18)
                      (LanternV26AdaptiveMoments.compactRhsSq D'_lo
                        (LanternV26AdaptiveMoments.boxInteriorCoords box18)))
                    (Int.instLEInt.le (LanternV26AdaptiveMoments.compactEndpointResSq D'_hi box18)
                      (LanternV26AdaptiveMoments.compactRhsSq D'_hi
                        (LanternV26AdaptiveMoments.boxInteriorCoords box18)))))
              (Int.instLEInt.le
                  (LanternV26AdaptiveMoments.vecNormSqSecond
                    (LanternV26AdaptiveMoments.boxInteriorCoords box18_any))
                  ZmaxSq →
                Int.instLTInt.lt
                    (instHMul.hMul 4
                      (instHMul.hMul
                        (instHMul.hMul (instHMul.hMul 1280 (instHAdd.hAdd D_lo Δ_D))
                          (instHMul.hMul 1280 (instHAdd.hAdd D_lo Δ_D)))
                        ZmaxSq))
                    (LanternV26AdaptiveMoments.v27UniversalWidthSq specs) →
                  Not
                    (Int.instLEInt.le
                      (LanternV26AdaptiveMoments.compactEndpointResSq D'_lo box18_any)
                      (LanternV26AdaptiveMoments.compactRhsSq D'_lo
                        (LanternV26AdaptiveMoments.boxInteriorCoords box18_any)))) := by sorry

end

section
-- === LanternCore.V7213SlayerSoundness (6 flagships) ===

theorem spec_LanternV7213SlayerSoundness_v7213_fp64_hot_shift_outward_narrowing_sound :
    ∀ (Q s_true acc64 err64 slo64 shi64 S_shift64 dx_lo64 dx_hi64 m_q m_k : Int),
  Int.instLTInt.lt 0 Q →
    Int.instLTInt.lt (LanternV7213SlayerSoundness.absZ m_q) (instHPow.hPow 2 8) →
      Int.instLTInt.lt (LanternV7213SlayerSoundness.absZ m_k) (instHPow.hPow 2 8) →
        Int.instLEInt.le (LanternV7213SlayerSoundness.absZ (instHSub.hSub s_true acc64)) err64 →
          Int.instLEInt.le slo64 (instHSub.hSub acc64 err64) →
            Int.instLEInt.le (instHAdd.hAdd acc64 err64) shi64 →
              Int.instLEInt.le s_true S_shift64 →
                Int.instLEInt.le dx_lo64 (instHSub.hSub slo64 S_shift64) →
                  Int.instLEInt.le (instHSub.hSub shi64 S_shift64) dx_hi64 →
                    have dx_hi_clamped : Int := LanternV7213SlayerSoundness.minZ 0 dx_hi64;
                    have x_lo32 : Int := LanternV7213SlayerSoundness.divFloor dx_lo64 Q;
                    have x_hi32 : Int :=
                      LanternV7213SlayerSoundness.minZ 0
                        (LanternV7213SlayerSoundness.divCeil dx_hi_clamped Q);
                    And
                      (And
                        (Int.instLTInt.lt (instHPow.hPow 10 15)
                          (instHMul.hMul 15 (instHSub.hSub (instHPow.hPow 2 46) 1)))
                        (And
                          (Int.instLTInt.lt
                            (instHMul.hMul 15 (instHMul.hMul 5 (instHPow.hPow 10 8)))
                            (instHMul.hMul 776 (instHPow.hPow 10 7)))
                          (And
                            (Int.instLTInt.lt
                              (LanternV7213SlayerSoundness.absZ (instHMul.hMul m_q m_k))
                              (instHPow.hPow 2 16))
                            (Int.instLEInt.le (instHPow.hPow 2 16) (instHPow.hPow 2 53)))))
                      (And (And (Int.instLEInt.le slo64 s_true) (Int.instLEInt.le s_true shi64))
                        (And
                          (And (Int.instLEInt.le dx_lo64 (instHSub.hSub s_true S_shift64))
                            (And (Int.instLEInt.le (instHSub.hSub s_true S_shift64) dx_hi_clamped)
                              (Int.instLEInt.le dx_hi_clamped 0)))
                          (And (Int.instLEInt.le (instHMul.hMul Q x_lo32) dx_lo64)
                            (And
                              (Int.instLEInt.le (instHMul.hMul Q x_lo32)
                                (instHSub.hSub s_true S_shift64))
                              (And
                                (Int.instLEInt.le (instHSub.hSub s_true S_shift64)
                                  (instHMul.hMul Q x_hi32))
                                (And (Int.instLEInt.le x_lo32 x_hi32)
                                  (And (Int.instLEInt.le x_hi32 0)
                                    (Int.instLTInt.lt
                                      (instHMul.hMul Q (instHSub.hSub x_hi32 x_lo32))
                                      (instHAdd.hAdd (instHSub.hSub dx_hi_clamped dx_lo64)
                                        (instHMul.hMul 2 Q)))))))))) := by sorry

theorem spec_LanternV7213SlayerSoundness_v7213_super4_centroid_triangle_radius_sound :
    ∀ (d : Nat) (U_G : Int) (cvSup : List Int) (pg0 : LanternV7213SlayerSoundness.ChildPageCentroidData)
  (pgRest : List LanternV7213SlayerSoundness.ChildPageCentroidData),
  Eq cvSup.length d →
    (∀ (p : LanternV7213SlayerSoundness.ChildPageCentroidData),
        List.instMembership.mem (List.cons pg0 pgRest) p →
          And (Int.instLEInt.le 0 p.rv)
            (And (Int.instLEInt.le 0 p.shift)
              (And (Eq p.cv.length d)
                (And
                  (Int.instLEInt.le
                    (LanternV7213SlayerSoundness.vecNormSq
                      (LanternV7213SlayerSoundness.vecSub p.cv cvSup))
                    (instHMul.hMul p.shift p.shift))
                  (∀ (t : Prod Int (List Int)),
                    List.instMembership.mem p.toks t →
                      And (Eq t.snd.length d)
                        (And (Int.instLEInt.le 0 t.fst)
                          (Int.instLEInt.le
                            (LanternV7213SlayerSoundness.vecNormSq
                              (LanternV7213SlayerSoundness.vecSub t.snd p.cv))
                            (instHMul.hMul p.rv p.rv)))))))) →
      Int.instLEInt.le (LanternV7213SlayerSoundness.superGroupWeightSum (List.cons pg0 pgRest))
          U_G →
        have rvSup : Int :=
          LanternV7213SlayerSoundness.listMaxNE (instHAdd.hAdd pg0.rv pg0.shift)
            (List.map
              (fun (p : LanternV7213SlayerSoundness.ChildPageCentroidData) =>
                instHAdd.hAdd p.rv p.shift)
              pgRest);
        have devVec : List Int :=
          LanternV7213SlayerSoundness.superGroupCenteredDevSum d cvSup (List.cons pg0 pgRest);
        And (Int.instLEInt.le 0 rvSup)
          (And
            (∀ (p : LanternV7213SlayerSoundness.ChildPageCentroidData),
              List.instMembership.mem (List.cons pg0 pgRest) p →
                ∀ (t : Prod Int (List Int)),
                  List.instMembership.mem p.toks t →
                    And
                      (Int.instLEInt.le
                        (LanternV7213SlayerSoundness.vecNormSq
                          (LanternV7213SlayerSoundness.vecSub t.snd cvSup))
                        (instHMul.hMul (instHAdd.hAdd p.rv p.shift) (instHAdd.hAdd p.rv p.shift)))
                      (Int.instLEInt.le
                        (LanternV7213SlayerSoundness.vecNormSq
                          (LanternV7213SlayerSoundness.vecSub t.snd cvSup))
                        (instHMul.hMul rvSup rvSup)))
            (And (Eq devVec.length d)
              (Int.instLEInt.le (LanternV7213SlayerSoundness.vecNormSq devVec)
                (instHMul.hMul (instHMul.hMul U_G rvSup) (instHMul.hMul U_G rvSup))))) := by sorry

theorem spec_LanternV7213SlayerSoundness_v7213_super4_centroid_omission_rel10_sound :
    ∀ (d : Nat) (N_rest N_bar_base cvSup z : List Int)
  (pg0 : LanternV7213SlayerSoundness.ChildPageCentroidData)
  (pgRest : List LanternV7213SlayerSoundness.ChildPageCentroidData)
  (D_rest D_bar_base r_base E_D_base U_G mu_G H_G cvNorm A_hi z_lo z_hi : Int),
  Eq N_rest.length d →
    Eq N_bar_base.length d →
      Eq cvSup.length d →
        Eq z.length d →
          Int.instLEInt.le 0 r_base →
            Int.instLEInt.le 0 E_D_base →
              Int.instLEInt.le 0 H_G →
                Int.instLEInt.le 0 cvNorm →
                  Int.instLEInt.le 0 A_hi →
                    Int.instLEInt.le 0 z_lo →
                      Int.instLEInt.le 0 z_hi →
                        Int.instLEInt.le
                            (LanternV7213SlayerSoundness.vecNormSq
                              (LanternV7213SlayerSoundness.vecSub N_rest N_bar_base))
                            (instHMul.hMul r_base r_base) →
                          Int.instLEInt.le
                              (LanternV7213SlayerSoundness.absZ (instHSub.hSub D_rest D_bar_base))
                              E_D_base →
                            Int.instLEInt.le (LanternV7213SlayerSoundness.vecNormSq cvSup)
                                (instHMul.hMul cvNorm cvNorm) →
                              (∀ (p : LanternV7213SlayerSoundness.ChildPageCentroidData),
                                  List.instMembership.mem (List.cons pg0 pgRest) p →
                                    And (Int.instLEInt.le 0 p.rv)
                                      (And (Int.instLEInt.le 0 p.shift)
                                        (And (Eq p.cv.length d)
                                          (And
                                            (Int.instLEInt.le
                                              (LanternV7213SlayerSoundness.vecNormSq
                                                (LanternV7213SlayerSoundness.vecSub p.cv cvSup))
                                              (instHMul.hMul p.shift p.shift))
                                            (∀ (t : Prod Int (List Int)),
                                              List.instMembership.mem p.toks t →
                                                And (Eq t.snd.length d)
                                                  (And (Int.instLEInt.le 0 t.fst)
                                                    (Int.instLEInt.le
                                                      (LanternV7213SlayerSoundness.vecNormSq
                                                        (LanternV7213SlayerSoundness.vecSub t.snd
                                                          p.cv))
                                                      (instHMul.hMul p.rv p.rv)))))))) →
                                Int.instLEInt.le
                                    (LanternV7213SlayerSoundness.superGroupWeightSum
                                      (List.cons pg0 pgRest))
                                    U_G →
                                  Int.instLEInt.le
                                      (LanternV7213SlayerSoundness.absZ
                                        (instHSub.hSub
                                          (LanternV7213SlayerSoundness.superGroupWeightSum
                                            (List.cons pg0 pgRest))
                                          mu_G))
                                      H_G →
                                    Int.instLEInt.le (instHMul.hMul z_lo z_lo)
                                        (LanternV7213SlayerSoundness.vecNormSq z) →
                                      Int.instLEInt.le (LanternV7213SlayerSoundness.vecNormSq z)
                                          (instHMul.hMul z_hi z_hi) →
                                        Int.instLTInt.lt 0
                                            (instHSub.hSub (instHAdd.hAdd D_bar_base mu_G)
                                              (instHAdd.hAdd E_D_base H_G)) →
                                          Int.instLEInt.le
                                              (LanternV7213SlayerSoundness.vecNormSq
                                                (LanternV7213SlayerSoundness.vecSub
                                                  (LanternV7213SlayerSoundness.vecScale 99
                                                    (LanternV7213SlayerSoundness.vecAdd N_bar_base
                                                      (LanternV7213SlayerSoundness.vecScale mu_G
                                                        cvSup)))
                                                  (LanternV7213SlayerSoundness.vecScale
                                                    (instHMul.hMul 100
                                                      (instHAdd.hAdd D_bar_base mu_G))
                                                    z)))
                                              (instHMul.hMul A_hi A_hi) →
                                            (have rvSup : Int :=
                                                LanternV7213SlayerSoundness.listMaxNE
                                                  (instHAdd.hAdd pg0.rv pg0.shift)
                                                  (List.map
                                                    (fun
                                                        (p :
                                                          LanternV7213SlayerSoundness.ChildPageCentroidData) =>
                                                      instHAdd.hAdd p.rv p.shift)
                                                    pgRest);
                                              have r_ball : Int :=
                                                instHAdd.hAdd r_base
                                                  (instHAdd.hAdd (instHMul.hMul U_G rvSup)
                                                    (instHMul.hMul H_G cvNorm));
                                              have E_D : Int := instHAdd.hAdd E_D_base H_G;
                                              have D_bar : Int := instHAdd.hAdd D_bar_base mu_G;
                                              Int.instLEInt.le
                                                (instHAdd.hAdd
                                                  (instHAdd.hAdd A_hi (instHMul.hMul 99 r_ball))
                                                  (instHMul.hMul (instHMul.hMul 110 E_D) z_hi))
                                                (instHMul.hMul (instHMul.hMul 10 D_bar) z_lo)) →
                                              have rvSup : Int :=
                                                LanternV7213SlayerSoundness.listMaxNE
                                                  (instHAdd.hAdd pg0.rv pg0.shift)
                                                  (List.map
                                                    (fun
                                                        (p :
                                                          LanternV7213SlayerSoundness.ChildPageCentroidData) =>
                                                      instHAdd.hAdd p.rv p.shift)
                                                    pgRest);
                                              have N_G : List Int :=
                                                LanternV7213SlayerSoundness.superGroupTrueNumSum d
                                                  (List.cons pg0 pgRest);
                                              have W_G : Int :=
                                                LanternV7213SlayerSoundness.superGroupWeightSum
                                                  (List.cons pg0 pgRest);
                                              have N_true : List Int :=
                                                LanternV7213SlayerSoundness.vecAdd N_rest N_G;
                                              have D_true : Int := instHAdd.hAdd D_rest W_G;
                                              have N_bar : List Int :=
                                                LanternV7213SlayerSoundness.vecAdd N_bar_base
                                                  (LanternV7213SlayerSoundness.vecScale mu_G cvSup);
                                              have D_bar : Int := instHAdd.hAdd D_bar_base mu_G;
                                              have r_ball : Int :=
                                                instHAdd.hAdd r_base
                                                  (instHAdd.hAdd (instHMul.hMul U_G rvSup)
                                                    (instHMul.hMul H_G cvNorm));
                                              have E_D : Int := instHAdd.hAdd E_D_base H_G;
                                              And
                                                (Int.instLEInt.le
                                                  (LanternV7213SlayerSoundness.vecNormSq
                                                    (LanternV7213SlayerSoundness.vecSub N_true
                                                      N_bar))
                                                  (instHMul.hMul r_ball r_ball))
                                                (And
                                                  (Int.instLEInt.le
                                                    (LanternV7213SlayerSoundness.absZ
                                                      (instHSub.hSub D_true D_bar))
                                                    E_D)
                                                  (And (Int.instLTInt.lt 0 D_true)
                                                    (Int.instLEInt.le
                                                      (instHMul.hMul 100
                                                        (LanternV7213SlayerSoundness.vecNormSq
                                                          (LanternV7213SlayerSoundness.vecSub N_true
                                                            (LanternV7213SlayerSoundness.vecScale
                                                              D_true z))))
                                                      (LanternV7213SlayerSoundness.vecNormSq
                                                        N_true)))) := by sorry

theorem spec_LanternV7213SlayerSoundness_v7213_sparse_t15_omitted_residual_sound :
    ∀ (d : Nat) (decodeMask : Nat → Bool) (N_hot_true N_hot_bar z : List Int)
  (pages : List LanternV7213SlayerSoundness.SparseT15Page)
  (W_hot_true D_hot_bar r_hot ED_hot A_hi z_lo z_hi : Int),
  Eq N_hot_true.length d →
    Eq N_hot_bar.length d →
      Eq z.length d →
        Int.instLEInt.le 0 r_hot →
          Int.instLEInt.le 0 ED_hot →
            Int.instLEInt.le 0 A_hi →
              Int.instLEInt.le 0 z_lo →
                Int.instLEInt.le 0 z_hi →
                  Int.instLEInt.le
                      (LanternV7213SlayerSoundness.vecNormSq
                        (LanternV7213SlayerSoundness.vecSub N_hot_true N_hot_bar))
                      (instHMul.hMul r_hot r_hot) →
                    Int.instLEInt.le
                        (LanternV7213SlayerSoundness.absZ (instHSub.hSub W_hot_true D_hot_bar))
                        ED_hot →
                      (∀ (p : LanternV7213SlayerSoundness.SparseT15Page),
                          List.instMembership.mem pages p →
                            And (Eq p.N_true.length d)
                              (And (Eq p.N_dec.length d)
                                (And (Eq p.cv.length d)
                                  (And (Int.instLEInt.le 0 p.r_dec)
                                    (And (Int.instLEInt.le 0 p.ED_dec)
                                      (And (Int.instLEInt.le 0 p.H)
                                        (And (Int.instLEInt.le 0 p.B)
                                          (And (Int.instLEInt.le 0 p.vmax)
                                            (And (Int.instLEInt.le 0 p.deltav)
                                              (And
                                                (Eq (decodeMask p.pid) Bool.true →
                                                  And
                                                    (Int.instLEInt.le
                                                      (LanternV7213SlayerSoundness.vecNormSq
                                                        (LanternV7213SlayerSoundness.vecSub p.N_true
                                                          p.N_dec))
                                                      (instHMul.hMul p.r_dec p.r_dec))
                                                    (Int.instLEInt.le
                                                      (LanternV7213SlayerSoundness.absZ
                                                        (instHSub.hSub p.W_true p.D_dec))
                                                      p.ED_dec))
                                                (Eq (decodeMask p.pid) Bool.false →
                                                  And
                                                    (Int.instLEInt.le
                                                      (LanternV7213SlayerSoundness.vecNormSq
                                                        (LanternV7213SlayerSoundness.vecSub p.N_true
                                                          (LanternV7213SlayerSoundness.vecScale
                                                            p.W_true p.cv)))
                                                      (instHMul.hMul p.B p.B))
                                                    (And
                                                      (Int.instLEInt.le
                                                        (LanternV7213SlayerSoundness.vecNormSq p.cv)
                                                        (instHMul.hMul
                                                          (instHAdd.hAdd p.vmax p.deltav)
                                                          (instHAdd.hAdd p.vmax p.deltav)))
                                                      (Int.instLEInt.le
                                                        (LanternV7213SlayerSoundness.absZ
                                                          (instHSub.hSub p.W_true p.mu))
                                                        p.H))))))))))))) →
                        Int.instLEInt.le (instHMul.hMul z_lo z_lo)
                            (LanternV7213SlayerSoundness.vecNormSq z) →
                          Int.instLEInt.le (LanternV7213SlayerSoundness.vecNormSq z)
                              (instHMul.hMul z_hi z_hi) →
                            Int.instLTInt.lt 0
                                (instHSub.hSub
                                  (instHAdd.hAdd D_hot_bar
                                    (LanternV7213SlayerSoundness.sumT15SparseDbar decodeMask pages))
                                  (instHAdd.hAdd ED_hot
                                    (LanternV7213SlayerSoundness.sumT15SparseED decodeMask
                                      pages))) →
                              Int.instLEInt.le
                                  (LanternV7213SlayerSoundness.vecNormSq
                                    (LanternV7213SlayerSoundness.vecSub
                                      (LanternV7213SlayerSoundness.vecScale 99
                                        (LanternV7213SlayerSoundness.vecAdd N_hot_bar
                                          (LanternV7213SlayerSoundness.sumT15SparseNbar d decodeMask
                                            pages)))
                                      (LanternV7213SlayerSoundness.vecScale
                                        (instHMul.hMul 100
                                          (instHAdd.hAdd D_hot_bar
                                            (LanternV7213SlayerSoundness.sumT15SparseDbar decodeMask
                                              pages)))
                                        z)))
                                  (instHMul.hMul A_hi A_hi) →
                                (have r_ball : Int :=
                                    instHAdd.hAdd r_hot
                                      (LanternV7213SlayerSoundness.sumT15SparseRball decodeMask
                                        pages);
                                  have E_D : Int :=
                                    instHAdd.hAdd ED_hot
                                      (LanternV7213SlayerSoundness.sumT15SparseED decodeMask pages);
                                  have D_bar : Int :=
                                    instHAdd.hAdd D_hot_bar
                                      (LanternV7213SlayerSoundness.sumT15SparseDbar decodeMask
                                        pages);
                                  Int.instLEInt.le
                                    (instHAdd.hAdd (instHAdd.hAdd A_hi (instHMul.hMul 99 r_ball))
                                      (instHMul.hMul (instHMul.hMul 110 E_D) z_hi))
                                    (instHMul.hMul (instHMul.hMul 10 D_bar) z_lo)) →
                                  have A15 : List LanternV7213SlayerSoundness.SparseT15Page :=
                                    List.filter
                                      (fun (p : LanternV7213SlayerSoundness.SparseT15Page) =>
                                        decodeMask p.pid)
                                      pages;
                                  have O15 : List LanternV7213SlayerSoundness.SparseT15Page :=
                                    List.filter
                                      (fun (p : LanternV7213SlayerSoundness.SparseT15Page) =>
                                        (decodeMask p.pid).not)
                                      pages;
                                  have N_true : List Int :=
                                    LanternV7213SlayerSoundness.vecAdd N_hot_true
                                      (LanternV7213SlayerSoundness.sumT15TrueN d pages);
                                  have D_true : Int :=
                                    instHAdd.hAdd W_hot_true
                                      (LanternV7213SlayerSoundness.sumT15TrueW pages);
                                  have N_bar : List Int :=
                                    LanternV7213SlayerSoundness.vecAdd N_hot_bar
                                      (LanternV7213SlayerSoundness.sumT15SparseNbar d decodeMask
                                        pages);
                                  have D_bar : Int :=
                                    instHAdd.hAdd D_hot_bar
                                      (LanternV7213SlayerSoundness.sumT15SparseDbar decodeMask
                                        pages);
                                  have r_ball : Int :=
                                    instHAdd.hAdd r_hot
                                      (LanternV7213SlayerSoundness.sumT15SparseRball decodeMask
                                        pages);
                                  have E_D : Int :=
                                    instHAdd.hAdd ED_hot
                                      (LanternV7213SlayerSoundness.sumT15SparseED decodeMask pages);
                                  And
                                    (And (Eq (instHAdd.hAdd A15.length O15.length) pages.length)
                                      (And
                                        (Eq
                                          (instHAdd.hAdd
                                            (LanternV7213SlayerSoundness.sumT15TrueW A15)
                                            (LanternV7213SlayerSoundness.sumT15TrueW O15))
                                          (LanternV7213SlayerSoundness.sumT15TrueW pages))
                                        (Eq
                                          (LanternV7213SlayerSoundness.vecAdd
                                            (LanternV7213SlayerSoundness.sumT15TrueN d A15)
                                            (LanternV7213SlayerSoundness.sumT15TrueN d O15))
                                          (LanternV7213SlayerSoundness.sumT15TrueN d pages))))
                                    (And
                                      (Int.instLEInt.le
                                        (LanternV7213SlayerSoundness.vecNormSq
                                          (LanternV7213SlayerSoundness.vecSub N_true N_bar))
                                        (instHMul.hMul r_ball r_ball))
                                      (And
                                        (Int.instLEInt.le
                                          (LanternV7213SlayerSoundness.absZ
                                            (instHSub.hSub D_true D_bar))
                                          E_D)
                                        (And (Int.instLTInt.lt 0 D_true)
                                          (Int.instLEInt.le
                                            (instHMul.hMul 100
                                              (LanternV7213SlayerSoundness.vecNormSq
                                                (LanternV7213SlayerSoundness.vecSub N_true
                                                  (LanternV7213SlayerSoundness.vecScale D_true z))))
                                            (LanternV7213SlayerSoundness.vecNormSq N_true))))) := by sorry

theorem spec_LanternV7213SlayerSoundness_v7213_coalesced_dekker_order_invariant :
    ∀ {State Val : Type} (dekkerStep : State → Prod Val Val → State) (init : State) (q : Nat → Val)
  (K : Nat → Nat → Val) (tileBeg rLoc cOff wave tid b : Nat),
  instLTNat.lt rLoc 32 →
    instLTNat.lt cOff 64 →
      instLTNat.lt wave 4 →
        instLTNat.lt tid 128 →
          instLTNat.lt b 4 →
            And
              (And (instLTNat.lt (LanternV7213SlayerSoundness.invCoalescedWave rLoc) 4)
                (And (instLTNat.lt (LanternV7213SlayerSoundness.invCoalescedTid rLoc cOff) 128)
                  (And (instLTNat.lt (LanternV7213SlayerSoundness.invCoalescedSubCol cOff) 4)
                    (And
                      (Eq
                        (LanternV7213SlayerSoundness.coalescedWaveRow
                          (LanternV7213SlayerSoundness.invCoalescedWave rLoc)
                          (LanternV7213SlayerSoundness.invCoalescedTid rLoc cOff))
                        rLoc)
                      (Eq
                        (LanternV7213SlayerSoundness.coalescedWaveCol
                          (LanternV7213SlayerSoundness.invCoalescedTid rLoc cOff)
                          (LanternV7213SlayerSoundness.invCoalescedSubCol cOff))
                        cOff)))))
              (And
                (And (instLTNat.lt (LanternV7213SlayerSoundness.coalescedWaveRow wave tid) 32)
                  (And (instLTNat.lt (LanternV7213SlayerSoundness.coalescedWaveCol tid b) 64)
                    (And
                      (Eq
                        (LanternV7213SlayerSoundness.invCoalescedWave
                          (LanternV7213SlayerSoundness.coalescedWaveRow wave tid))
                        wave)
                      (And
                        (Eq
                          (LanternV7213SlayerSoundness.invCoalescedTid
                            (LanternV7213SlayerSoundness.coalescedWaveRow wave tid)
                            (LanternV7213SlayerSoundness.coalescedWaveCol tid b))
                          tid)
                        (Eq
                          (LanternV7213SlayerSoundness.invCoalescedSubCol
                            (LanternV7213SlayerSoundness.coalescedWaveCol tid b))
                          b)))))
                (Eq
                  (LanternV7213SlayerSoundness.coalescedTwoStripDekker dekkerStep init q K tileBeg
                    rLoc)
                  (List.foldl dekkerStep init
                    (LanternV7213SlayerSoundness.scalarRow128 q K (instHAdd.hAdd tileBeg rLoc))))) := by sorry

theorem spec_LanternV7213SlayerSoundness_v7213_centroid_beats_zero_center_superpage_witness :
    Exists fun (w : LanternV7213SlayerSoundness.Super4VsZeroWitness) =>
  And (instLENat.le w.W_G w.U_G)
    (And (instLENat.le (LanternV7213SlayerSoundness.absDiffNat w.W_G w.mu_G) w.H_G)
      (And
        (Eq (LanternV7213SlayerSoundness.witnessNtrue w)
          (instHMul.hMul (LanternV7213SlayerSoundness.witnessDtrue w) w.zDeliv))
        (And (Eq (LanternV7213SlayerSoundness.centroidGateLHS w) 240)
          (And (Eq (LanternV7213SlayerSoundness.centroidGateRHS w) 310)
            (And
              (instLENat.le (LanternV7213SlayerSoundness.centroidGateLHS w)
                (LanternV7213SlayerSoundness.centroidGateRHS w))
              (And (Eq (LanternV7213SlayerSoundness.zeroCenterUnshiftedLHS w) 338)
                (And (Eq (LanternV7213SlayerSoundness.zeroCenterUnshiftedRHS w) 300)
                  (And
                    (Not
                      (instLENat.le (LanternV7213SlayerSoundness.zeroCenterUnshiftedLHS w)
                        (LanternV7213SlayerSoundness.zeroCenterUnshiftedRHS w)))
                    (And (Eq (LanternV7213SlayerSoundness.zeroCenterShiftedLHS w) 438)
                      (And
                        (Not
                          (instLENat.le (LanternV7213SlayerSoundness.zeroCenterShiftedLHS w)
                            (LanternV7213SlayerSoundness.centroidGateRHS w)))
                        (And
                          (instLTNat.lt (LanternV7213SlayerSoundness.centroidGateLHS w)
                            (LanternV7213SlayerSoundness.zeroCenterUnshiftedLHS w))
                          (instLTNat.lt (LanternV7213SlayerSoundness.zeroCenterUnshiftedLHS w)
                            (LanternV7213SlayerSoundness.zeroCenterShiftedLHS w))))))))))))) := by sorry

end

section
-- === LanternCore.V7214HbmBreakerSoundness (6 flagships) ===

theorem spec_LanternV7214HbmBreakerSoundness_v7214_centroid_tail_fold_sound :
    ∀ (d : Nat) (N_hot_true N_hot_bar z : List Int)
  (pages : List LanternV7214HbmBreakerSoundness.FoldableCentroidPage)
  (W_hot_true D_hot_bar r_hot ED_hot A_hi z_lo z_hi : Int),
  Eq N_hot_true.length d →
    Eq N_hot_bar.length d →
      Eq z.length d →
        Int.instLEInt.le 0 r_hot →
          Int.instLEInt.le 0 ED_hot →
            Int.instLEInt.le 0 A_hi →
              Int.instLEInt.le 0 z_lo →
                Int.instLEInt.le 0 z_hi →
                  Int.instLEInt.le
                      (LanternV7214HbmBreakerSoundness.vecNormSq
                        (LanternV7214HbmBreakerSoundness.vecSub N_hot_true N_hot_bar))
                      (instHMul.hMul r_hot r_hot) →
                    Int.instLEInt.le
                        (LanternV7214HbmBreakerSoundness.absZ (instHSub.hSub W_hot_true D_hot_bar))
                        ED_hot →
                      (∀ (p : LanternV7214HbmBreakerSoundness.FoldableCentroidPage),
                          List.instMembership.mem pages p →
                            And (Eq p.N_true.length d)
                              (And (Eq p.cv.length d)
                                (And (Int.instLEInt.le 0 p.mu)
                                  (And (Int.instLEInt.le 0 p.H)
                                    (And (Int.instLEInt.le 0 p.B)
                                      (And (Int.instLEInt.le 0 p.cvNorm)
                                        (And
                                          (Int.instLEInt.le
                                            (LanternV7214HbmBreakerSoundness.vecNormSq
                                              (LanternV7214HbmBreakerSoundness.vecSub p.N_true
                                                (LanternV7214HbmBreakerSoundness.vecScale p.W_true
                                                  p.cv)))
                                            (instHMul.hMul p.B p.B))
                                          (And
                                            (Int.instLEInt.le
                                              (LanternV7214HbmBreakerSoundness.vecNormSq p.cv)
                                              (instHMul.hMul p.cvNorm p.cvNorm))
                                            (Int.instLEInt.le
                                              (LanternV7214HbmBreakerSoundness.absZ
                                                (instHSub.hSub p.W_true p.mu))
                                              p.H))))))))) →
                        Int.instLEInt.le (instHMul.hMul z_lo z_lo)
                            (LanternV7214HbmBreakerSoundness.vecNormSq z) →
                          Int.instLEInt.le (LanternV7214HbmBreakerSoundness.vecNormSq z)
                              (instHMul.hMul z_hi z_hi) →
                            Int.instLTInt.lt 0
                                (instHSub.hSub
                                  (instHAdd.hAdd D_hot_bar
                                    (LanternV7214HbmBreakerSoundness.sumFoldDbar pages))
                                  (instHAdd.hAdd ED_hot
                                    (LanternV7214HbmBreakerSoundness.sumFoldED pages))) →
                              Int.instLEInt.le
                                  (LanternV7214HbmBreakerSoundness.vecNormSq
                                    (LanternV7214HbmBreakerSoundness.vecSub
                                      (LanternV7214HbmBreakerSoundness.vecScale 99
                                        (LanternV7214HbmBreakerSoundness.vecAdd N_hot_bar
                                          (LanternV7214HbmBreakerSoundness.sumFoldedNbar d pages)))
                                      (LanternV7214HbmBreakerSoundness.vecScale
                                        (instHMul.hMul 100
                                          (instHAdd.hAdd D_hot_bar
                                            (LanternV7214HbmBreakerSoundness.sumFoldDbar pages)))
                                        z)))
                                  (instHMul.hMul A_hi A_hi) →
                                (have r_ball_fold : Int :=
                                    instHAdd.hAdd r_hot
                                      (LanternV7214HbmBreakerSoundness.sumFoldedRball pages);
                                  have E_D : Int :=
                                    instHAdd.hAdd ED_hot
                                      (LanternV7214HbmBreakerSoundness.sumFoldED pages);
                                  have D_bar : Int :=
                                    instHAdd.hAdd D_hot_bar
                                      (LanternV7214HbmBreakerSoundness.sumFoldDbar pages);
                                  Int.instLEInt.le
                                    (instHAdd.hAdd
                                      (instHAdd.hAdd A_hi (instHMul.hMul 99 r_ball_fold))
                                      (instHMul.hMul (instHMul.hMul 110 E_D) z_hi))
                                    (instHMul.hMul (instHMul.hMul 10 D_bar) z_lo)) →
                                  have kept :
                                    List LanternV7214HbmBreakerSoundness.FoldableCentroidPage :=
                                    List.filter
                                      (fun
                                          (p :
                                            LanternV7214HbmBreakerSoundness.FoldableCentroidPage) =>
                                        p.keep)
                                      pages;
                                  have folded :
                                    List LanternV7214HbmBreakerSoundness.FoldableCentroidPage :=
                                    List.filter
                                      (fun
                                          (p :
                                            LanternV7214HbmBreakerSoundness.FoldableCentroidPage) =>
                                        p.keep.not)
                                      pages;
                                  have N_true : List Int :=
                                    LanternV7214HbmBreakerSoundness.vecAdd N_hot_true
                                      (LanternV7214HbmBreakerSoundness.sumFoldTrueN d pages);
                                  have D_true : Int :=
                                    instHAdd.hAdd W_hot_true
                                      (LanternV7214HbmBreakerSoundness.sumFoldTrueW pages);
                                  have N_bar_fold : List Int :=
                                    LanternV7214HbmBreakerSoundness.vecAdd N_hot_bar
                                      (LanternV7214HbmBreakerSoundness.sumFoldedNbar d pages);
                                  have D_bar : Int :=
                                    instHAdd.hAdd D_hot_bar
                                      (LanternV7214HbmBreakerSoundness.sumFoldDbar pages);
                                  have r_ball_fold : Int :=
                                    instHAdd.hAdd r_hot
                                      (LanternV7214HbmBreakerSoundness.sumFoldedRball pages);
                                  have E_D : Int :=
                                    instHAdd.hAdd ED_hot
                                      (LanternV7214HbmBreakerSoundness.sumFoldED pages);
                                  And (Eq (instHAdd.hAdd kept.length folded.length) pages.length)
                                    (And
                                      (Int.instLEInt.le
                                        (LanternV7214HbmBreakerSoundness.vecNormSq
                                          (LanternV7214HbmBreakerSoundness.vecSub N_true
                                            N_bar_fold))
                                        (instHMul.hMul r_ball_fold r_ball_fold))
                                      (And
                                        (Int.instLEInt.le
                                          (LanternV7214HbmBreakerSoundness.absZ
                                            (instHSub.hSub D_true D_bar))
                                          E_D)
                                        (And (Int.instLTInt.lt 0 D_true)
                                          (Int.instLEInt.le
                                            (instHMul.hMul 100
                                              (LanternV7214HbmBreakerSoundness.vecNormSq
                                                (LanternV7214HbmBreakerSoundness.vecSub N_true
                                                  (LanternV7214HbmBreakerSoundness.vecScale D_true
                                                    z))))
                                            (LanternV7214HbmBreakerSoundness.vecNormSq N_true))))) := by sorry

theorem spec_LanternV7214HbmBreakerSoundness_v7214_ogd_head_tail_split_sound :
    ∀ (d : Nat) (V_base N_true z : List Int)
  (pages : List LanternV7214HbmBreakerSoundness.OgdOmittedPage)
  (D_bar K_head M_head tau z_lo z_hi : Int),
  Eq V_base.length d →
    Eq N_true.length d →
      Eq z.length d →
        Int.instLEInt.le 0 M_head →
          Int.instLEInt.le 0 tau →
            Int.instLEInt.le 0 z_hi →
              Int.instLEInt.le (instHMul.hMul z_lo z_lo)
                  (LanternV7214HbmBreakerSoundness.vecNormSq z) →
                Int.instLEInt.le (LanternV7214HbmBreakerSoundness.vecNormSq z)
                    (instHMul.hMul z_hi z_hi) →
                  (∀ (p : LanternV7214HbmBreakerSoundness.OgdOmittedPage),
                      List.instMembership.mem pages p →
                        And (Eq p.cv.length d)
                          (And (Int.instLEInt.le 0 p.Hp)
                            (And (Int.instLEInt.le 0 p.cvNorm)
                              (And
                                (Int.instLEInt.le (LanternV7214HbmBreakerSoundness.absZ p.dp) p.Hp)
                                (Int.instLEInt.le (LanternV7214HbmBreakerSoundness.vecNormSq p.cv)
                                  (instHMul.hMul p.cvNorm p.cvNorm)))))) →
                    Int.instLEInt.le
                        (LanternV7214HbmBreakerSoundness.vecNormSq
                          (LanternV7214HbmBreakerSoundness.vecAdd V_base
                            (LanternV7214HbmBreakerSoundness.sumOgdHeadVec d z pages)))
                        (instHMul.hMul M_head M_head) →
                      Int.instLEInt.le M_head
                          (instHAdd.hAdd K_head
                            (instHMul.hMul tau
                              (LanternV7214HbmBreakerSoundness.sumOgdHeadShift pages))) →
                        Int.instLTInt.lt 0
                            (instHAdd.hAdd D_bar
                              (LanternV7214HbmBreakerSoundness.sumOgdShift pages)) →
                          Int.instLEInt.le
                              (instHAdd.hAdd K_head
                                (LanternV7214HbmBreakerSoundness.ogdTailK tau z_hi pages))
                              (instHMul.hMul tau D_bar) →
                            Int.instLEInt.le tau (instHMul.hMul 10 z_lo) →
                              Eq
                                  (LanternV7214HbmBreakerSoundness.vecAdd V_base
                                    (LanternV7214HbmBreakerSoundness.sumOgdVec d z pages))
                                  (LanternV7214HbmBreakerSoundness.vecSub
                                    (LanternV7214HbmBreakerSoundness.vecScale 99 N_true)
                                    (LanternV7214HbmBreakerSoundness.vecScale
                                      (instHMul.hMul 100
                                        (instHAdd.hAdd D_bar
                                          (LanternV7214HbmBreakerSoundness.sumOgdShift pages)))
                                      z)) →
                                have V_all : List Int :=
                                  LanternV7214HbmBreakerSoundness.vecAdd V_base
                                    (LanternV7214HbmBreakerSoundness.sumOgdVec d z pages);
                                have D_true : Int :=
                                  instHAdd.hAdd D_bar
                                    (LanternV7214HbmBreakerSoundness.sumOgdShift pages);
                                And (Int.instLTInt.lt 0 D_true)
                                  (And (Int.instLEInt.le 0 (instHMul.hMul tau D_true))
                                    (And
                                      (Int.instLEInt.le
                                        (LanternV7214HbmBreakerSoundness.vecNormSq V_all)
                                        (instHMul.hMul (instHMul.hMul tau D_true)
                                          (instHMul.hMul tau D_true)))
                                      (Int.instLEInt.le
                                        (instHMul.hMul 100
                                          (LanternV7214HbmBreakerSoundness.vecNormSq
                                            (LanternV7214HbmBreakerSoundness.vecSub N_true
                                              (LanternV7214HbmBreakerSoundness.vecScale D_true z))))
                                        (LanternV7214HbmBreakerSoundness.vecNormSq N_true)))) := by sorry

theorem spec_LanternV7214HbmBreakerSoundness_v7214_aligned_tail_fold_no_underestimate :
    ∀ (d : Nat) (u : List Int) (uNorm uNormHi : Int) (p0 p1 : Prod Int Int)
  (rest items : List (Prod Int Int)),
  Eq u.length d →
    Int.instLTInt.lt 0 uNorm →
      Int.instLEInt.le (LanternV7214HbmBreakerSoundness.vecNormSq u)
          (instHMul.hMul uNormHi uNormHi) →
        Eq (LanternV7214HbmBreakerSoundness.vecNormSq u) (instHMul.hMul uNorm uNorm) →
          And (Int.instLTInt.lt 0 p0.fst) (Int.instLTInt.lt 0 p0.snd) →
            And (Int.instLTInt.lt 0 p1.fst) (Int.instLTInt.lt 0 p1.snd) →
              (∀ (it : Prod Int Int),
                  List.instMembership.mem rest it →
                    And (Int.instLEInt.le 0 it.fst) (Int.instLEInt.le 0 it.snd)) →
                And
                  (Int.instLEInt.le
                    (LanternV7214HbmBreakerSoundness.vecNormSq
                      (LanternV7214HbmBreakerSoundness.sumAlignedTailVec d u items))
                    (instHMul.hMul
                      (LanternV7214HbmBreakerSoundness.sumAlignedTailScalarFold uNormHi items)
                      (LanternV7214HbmBreakerSoundness.sumAlignedTailScalarFold uNormHi items)))
                  (And
                    (Eq
                      (LanternV7214HbmBreakerSoundness.vecNormSq
                        (LanternV7214HbmBreakerSoundness.sumAlignedTailVec d u items))
                      (instHMul.hMul
                        (LanternV7214HbmBreakerSoundness.sumAlignedTailScalarFold uNorm items)
                        (LanternV7214HbmBreakerSoundness.sumAlignedTailScalarFold uNorm items)))
                    (Int.instLTInt.lt
                      (LanternV7214HbmBreakerSoundness.sumAlignedTailRmsSq uNorm
                        (List.cons p0 (List.cons p1 rest)))
                      (LanternV7214HbmBreakerSoundness.vecNormSq
                        (LanternV7214HbmBreakerSoundness.sumAlignedTailVec d u
                          (List.cons p0 (List.cons p1 rest)))))) := by sorry

theorem spec_LanternV7214HbmBreakerSoundness_v7214_dp4a_cold_fp64_hot_hybrid_interval_sound :
    ∀
  (Q_step s_q s_k core_lo core_hi err_qk err_dqk slo_cold shi_cold s_hot_true acc_hot64 err_hot64
    slo_hot64 shi_hot64 : Int)
  (Q K qi8 ki8 : List Int) (pairs : List (Prod Int Int)),
  Int.instLTInt.lt 0 Q_step →
    Eq Q.length K.length →
      Eq K.length qi8.length →
        Eq qi8.length ki8.length →
          instLENat.le pairs.length 128 →
            (∀ (pk : Prod Int Int),
                List.instMembership.mem pairs pk →
                  And (Int.instLEInt.le (LanternV7214HbmBreakerSoundness.absZ pk.fst) 127)
                    (Int.instLEInt.le (LanternV7214HbmBreakerSoundness.absZ pk.snd) 127)) →
              Int.instLEInt.le core_lo
                  (instHMul.hMul (instHMul.hMul s_q s_k)
                    (LanternV7214HbmBreakerSoundness.dotVec qi8 ki8)) →
                Int.instLEInt.le
                    (instHMul.hMul (instHMul.hMul s_q s_k)
                      (LanternV7214HbmBreakerSoundness.dotVec qi8 ki8))
                    core_hi →
                  Int.instLEInt.le
                      (LanternV7214HbmBreakerSoundness.absZ
                        (LanternV7214HbmBreakerSoundness.dotVec Q
                          (LanternV7214HbmBreakerSoundness.vecSub K
                            (LanternV7214HbmBreakerSoundness.vecScale s_k ki8))))
                      err_qk →
                    Int.instLEInt.le
                        (LanternV7214HbmBreakerSoundness.absZ
                          (LanternV7214HbmBreakerSoundness.dotVec
                            (LanternV7214HbmBreakerSoundness.vecSub Q
                              (LanternV7214HbmBreakerSoundness.vecScale s_q qi8))
                            (LanternV7214HbmBreakerSoundness.vecScale s_k ki8)))
                        err_dqk →
                      Int.instLEInt.le slo_cold
                          (instHSub.hSub core_lo (instHAdd.hAdd err_qk err_dqk)) →
                        Int.instLEInt.le (instHAdd.hAdd core_hi (instHAdd.hAdd err_qk err_dqk))
                            shi_cold →
                          Int.instLEInt.le
                              (LanternV7214HbmBreakerSoundness.absZ
                                (instHSub.hSub s_hot_true acc_hot64))
                              err_hot64 →
                            Int.instLEInt.le slo_hot64 (instHSub.hSub acc_hot64 err_hot64) →
                              Int.instLEInt.le (instHAdd.hAdd acc_hot64 err_hot64) shi_hot64 →
                                have S_shift64 : Int :=
                                  LanternV7214HbmBreakerSoundness.maxZ shi_hot64 shi_cold;
                                have x_hot_lo32 : Int :=
                                  LanternV7214HbmBreakerSoundness.divFloor
                                    (instHSub.hSub slo_hot64 S_shift64) Q_step;
                                have x_hot_hi32 : Int :=
                                  LanternV7214HbmBreakerSoundness.minZ 0
                                    (LanternV7214HbmBreakerSoundness.divCeil
                                      (LanternV7214HbmBreakerSoundness.minZ 0
                                        (instHSub.hSub shi_hot64 S_shift64))
                                      Q_step);
                                have x_cold_lo32 : Int :=
                                  LanternV7214HbmBreakerSoundness.divFloor
                                    (instHSub.hSub slo_cold S_shift64) Q_step;
                                have x_cold_hi32 : Int :=
                                  LanternV7214HbmBreakerSoundness.minZ 0
                                    (LanternV7214HbmBreakerSoundness.divCeil
                                      (LanternV7214HbmBreakerSoundness.minZ 0
                                        (instHSub.hSub shi_cold S_shift64))
                                      Q_step);
                                And
                                  (And
                                    (Int.instLEInt.le
                                      (LanternV7214HbmBreakerSoundness.absZ
                                        (LanternV7214HbmBreakerSoundness.dp4aAccI32 pairs))
                                      2064512)
                                    (Int.instLTInt.lt 2064512
                                      (instHSub.hSub (instHPow.hPow 2 31) 1)))
                                  (And
                                    (And
                                      (Int.instLEInt.le slo_cold
                                        (LanternV7214HbmBreakerSoundness.dotVec Q K))
                                      (Int.instLEInt.le (LanternV7214HbmBreakerSoundness.dotVec Q K)
                                        shi_cold))
                                    (And
                                      (And (Int.instLEInt.le slo_hot64 s_hot_true)
                                        (Int.instLEInt.le s_hot_true shi_hot64))
                                      (And
                                        (And
                                          (Int.instLEInt.le (instHMul.hMul Q_step x_hot_lo32)
                                            (instHSub.hSub s_hot_true S_shift64))
                                          (And
                                            (Int.instLEInt.le (instHSub.hSub s_hot_true S_shift64)
                                              (instHMul.hMul Q_step x_hot_hi32))
                                            (Int.instLEInt.le x_hot_hi32 0)))
                                        (And
                                          (Int.instLEInt.le (instHMul.hMul Q_step x_cold_lo32)
                                            (instHSub.hSub
                                              (LanternV7214HbmBreakerSoundness.dotVec Q K)
                                              S_shift64))
                                          (And
                                            (Int.instLEInt.le
                                              (instHSub.hSub
                                                (LanternV7214HbmBreakerSoundness.dotVec Q K)
                                                S_shift64)
                                              (instHMul.hMul Q_step x_cold_hi32))
                                            (Int.instLEInt.le x_cold_hi32 0)))))) := by sorry

theorem spec_LanternV7214HbmBreakerSoundness_v7214_gqa_shared_t15_mask_noninterference :
    ∀ (d h : Nat) (groupHeads : List Nat) (headMask : Nat → Nat → Bool)
  (pages : List LanternV7214HbmBreakerSoundness.GqaSharedPage),
  List.instMembership.mem groupHeads h →
    And
      (∀ (pid : Nat),
        Eq (headMask h pid) Bool.true →
          Eq (LanternV7214HbmBreakerSoundness.gqaUnionMask groupHeads headMask pid) Bool.true)
      (And
        (Eq (LanternV7214HbmBreakerSoundness.gqaSharedUnionNbar d h groupHeads headMask pages)
          (LanternV7214HbmBreakerSoundness.isolatedHeadNbar d h headMask pages))
        (And
          (Eq (LanternV7214HbmBreakerSoundness.gqaSharedUnionDbar h groupHeads headMask pages)
            (LanternV7214HbmBreakerSoundness.isolatedHeadDbar h headMask pages))
          (And
            (Eq (LanternV7214HbmBreakerSoundness.gqaSharedUnionRball h groupHeads headMask pages)
              (LanternV7214HbmBreakerSoundness.isolatedHeadRball h headMask pages))
            (And
              (Eq (LanternV7214HbmBreakerSoundness.gqaSharedUnionED h groupHeads headMask pages)
                (LanternV7214HbmBreakerSoundness.isolatedHeadED h headMask pages))
              (instLENat.le
                (List.filter
                    (fun (p : LanternV7214HbmBreakerSoundness.GqaSharedPage) =>
                      LanternV7214HbmBreakerSoundness.gqaUnionMask groupHeads headMask p.pid)
                    pages).length
                (LanternV7214HbmBreakerSoundness.sumIsolatedPageFetches headMask pages
                  groupHeads)))))) := by sorry

theorem spec_LanternV7214HbmBreakerSoundness_v7214_tail_fold_witness_constructive :
    Exists fun (pages : List LanternV7214HbmBreakerSoundness.NatTailFoldPage) =>
  And (Eq pages.length 20)
    (And (Eq (LanternV7214HbmBreakerSoundness.natDroppedReads pages) 18)
      (And
        (GE.ge (instHMul.hMul 10 (LanternV7214HbmBreakerSoundness.natDroppedReads pages))
          (instHMul.hMul 9 pages.length))
        (And (Eq (LanternV7214HbmBreakerSoundness.natAllPagesValid pages) Bool.true)
          (And
            (instLTNat.lt (LanternV7214HbmBreakerSoundness.natFoldedED pages)
              (LanternV7214HbmBreakerSoundness.natFoldedDbar 1000 pages))
            (And (Eq (LanternV7214HbmBreakerSoundness.natFoldGateLHS 1000 10 10 pages) 87820)
              (And (Eq (LanternV7214HbmBreakerSoundness.natFoldGateRHS 1000 10 pages) 103800)
                (And
                  (instLENat.le (LanternV7214HbmBreakerSoundness.natFoldGateLHS 1000 10 10 pages)
                    (LanternV7214HbmBreakerSoundness.natFoldGateRHS 1000 10 pages))
                  (instLENat.le
                    (instHMul.hMul
                      (instHMul.hMul 100
                        (LanternV7214HbmBreakerSoundness.absDiffNat
                          (LanternV7214HbmBreakerSoundness.natTrueNum 1000 10 pages)
                          (instHMul.hMul (LanternV7214HbmBreakerSoundness.natTrueDen 1000 pages)
                            10)))
                      (LanternV7214HbmBreakerSoundness.absDiffNat
                        (LanternV7214HbmBreakerSoundness.natTrueNum 1000 10 pages)
                        (instHMul.hMul (LanternV7214HbmBreakerSoundness.natTrueDen 1000 pages) 10)))
                    (instHMul.hMul (LanternV7214HbmBreakerSoundness.natTrueNum 1000 10 pages)
                      (LanternV7214HbmBreakerSoundness.natTrueNum 1000 10 pages)))))))))) := by sorry

end

section
-- === LanternCore.ConstantTermGems (8 flagships) ===

theorem spec_LanternConstantTermGems_gln_method_of_types_perm_invariance :
    ∀ {A n : Nat} (w : Fin n → Fin A) (σ σInv : Fin n → Fin n),
  (∀ (i : Fin n), Eq (σInv (σ i)) i) →
    (∀ (i : Fin n), Eq (σ (σInv i)) i) →
      ∀ (valInt : Fin A → Int) (valNat : Fin A → Nat),
        And
          (∀ (a : Fin A),
            Eq (LanternConstantTermGems.letterCountFin (fun (i : Fin n) => w (σ i)) a)
              (LanternConstantTermGems.letterCountFin w a))
          (And
            (Eq (LanternConstantTermGems.sumFinInt n fun (i : Fin n) => valInt (w (σ i)))
              (LanternConstantTermGems.sumFinInt n fun (i : Fin n) => valInt (w i)))
            (Eq (LanternConstantTermGems.prodFinNat n fun (i : Fin n) => valNat (w (σ i)))
              (LanternConstantTermGems.prodFinNat n fun (i : Fin n) => valNat (w i)))) := by sorry

theorem spec_LanternConstantTermGems_gln_method_of_types_multinomial_bound :
    ∀ (A n : Nat) (a : Fin A → Nat) (w0 : List (Fin A)),
  instLENat.le
    (instHMul.hMul (LanternConstantTermGems.typeClassCard A n w0)
      (LanternConstantTermGems.wordListProd a w0))
    (instHPow.hPow (LanternConstantTermGems.sumFinNat A a) n) := by sorry

theorem spec_LanternConstantTermGems_gln_tensor_power_nat_elimination :
    ∀ (a b c C : Nat),
  And
    ((∀ (n : Nat), instLENat.le (instHMul.hMul n a) (instHAdd.hAdd (instHMul.hMul n b) c)) →
      instLENat.le a b)
    (instLTNat.lt 0 C →
      (∀ (n : Nat), instLENat.le (instHPow.hPow a n) (instHMul.hMul C (instHPow.hPow b n))) →
        instLENat.le a b) := by sorry

theorem spec_LanternConstantTermGems_gln_crossing_tensor_square_capacity_bound :
    ∀ {N ab bc cd da ac bd : Nat} (net : LanternConstantTermGems.SquareTensorNet N ab bc cd da ac bd)
  (x0 x1 x2 x3 : Fin N),
  And
    (instLENat.le (LanternConstantTermGems.squareEval net x0 x1 x2 x3)
      (instHMul.hMul ab
        (instHMul.hMul bc (instHMul.hMul cd (instHMul.hMul da (instHMul.hMul ac bd))))))
    (And (Eq (LanternConstantTermGems.crossingTensor N x0 x1 x0 x1) 1)
      (∀ (net0 : LanternConstantTermGems.SquareTensorNet N ab bc cd da 1 1),
        Eq (LanternConstantTermGems.squareEval net0 x0 x1 x2 x3)
          (LanternConstantTermGems.sumFinNat bc fun (j : Fin bc) =>
            LanternConstantTermGems.sumFinNat da fun (l : Fin da) =>
              instHMul.hMul
                (LanternConstantTermGems.sumFinNat ab fun (i : Fin ab) =>
                  ite
                    (Eq
                      ((net0.A x0 l i (Fin.mk 0 Nat.zero_lt_one)).and
                        (net0.B x1 i j (Fin.mk 0 Nat.zero_lt_one)))
                      Bool.true)
                    1 0)
                (LanternConstantTermGems.sumFinNat cd fun (k : Fin cd) =>
                  ite
                    (Eq
                      ((net0.C x2 j k (Fin.mk 0 Nat.zero_lt_one)).and
                        (net0.D x3 k l (Fin.mk 0 Nat.zero_lt_one)))
                      Bool.true)
                    1 0)))) := by sorry

theorem spec_LanternConstantTermGems_gln_monotone_complexity_block_subadd :
    ∀ {M : Type} (c : M → Nat) (diag : M → M → M) (tri : M → M → M → M) (zeroMat oneMat : M),
  Eq (c zeroMat) 0 →
    (∀ (a x b : M), instLENat.le (c (diag a b)) (c (tri a x b))) →
      (∀ (a b : M), instLENat.le (c (diag a b)) (instHAdd.hAdd (c a) (c b))) →
        (∀ (z : M),
            instLTNat.lt 0 (c z) → instLENat.le (instHAdd.hAdd 1 (c z)) (c (diag oneMat z))) →
          ∀ (ms : List M) (z : M),
            instLTNat.lt 0 (c z) →
              ∀ (k : Nat),
                And (∀ (a x b : M), instLENat.le (c (diag a b)) (c (tri a x b)))
                  (And
                    (instLENat.le (c (LanternConstantTermGems.blockDiagList diag zeroMat ms))
                      (LanternConstantTermGems.listSumNat c ms))
                    (instLENat.le (instHAdd.hAdd k (c z))
                      (c (LanternConstantTermGems.iterUnitDiag diag oneMat k z)))) := by sorry

theorem spec_LanternConstantTermGems_gln_small_carry_hom_and_prod_subadd :
    ∀ {Ω Γ Γ' G G' G'' Δ : Type} (costG : (Ω → G) → Nat) (costG' : (Ω → G') → Nat)
  (costG'' : (Ω → G'') → Nat) (costProd : (Ω → Prod G G') → Nat) (addΓ : Γ → Γ → Γ)
  (addΓ' : Γ' → Γ' → Γ') (addG subG : G → G → G) (zeroG : G) (addG' subG' : G' → G' → G')
  (addG'' subG'' : G'' → G'' → G''),
  Eq (costG fun (x : Ω) => zeroG) 0 →
    (∀ (x : G), Eq (subG x x) zeroG) →
      (∀ (T : G → G'') (f : Ω → G), instLENat.le (costG'' fun (ω : Ω) => T (f ω)) (costG f)) →
        (∀ (f : Ω → G) (g : Ω → G'),
            instLENat.le (costProd fun (ω : Ω) => Prod.mk (f ω) (g ω))
              (instHAdd.hAdd (costG f) (costG' g))) →
          ∀ (χ : Γ → G),
            (∀ (x y : Γ), Eq (χ (addΓ x y)) (addG (χ x) (χ y))) →
              ∀ (e e' : Nat) (φ : Γ → G) (ψ : Δ → Γ) (t : Δ → G) (φ' : Γ' → G') (ψ' : Δ → Γ')
                (t' : Δ → G') (T : G → G''),
                (∀ (x y : G), Eq (T (addG x y)) (addG'' (T x) (T y))) →
                  (∀ (x y : G), Eq (T (subG x y)) (subG'' (T x) (T y))) →
                    LanternConstantTermGems.HasSmallCarryBudget costG addΓ addG subG e φ ψ t →
                      LanternConstantTermGems.HasSmallCarryBudget costG' addΓ' addG' subG' e' φ' ψ'
                          t' →
                        ∀ (x y q : Nat),
                          instLTNat.lt 0 q →
                            And
                              (LanternConstantTermGems.HasSmallCarryBudget costG addΓ addG subG 0 χ
                                ψ fun (d : Δ) => χ (ψ d))
                              (And
                                (LanternConstantTermGems.HasSmallCarryBudget costG'' addΓ addG''
                                  subG'' e (fun (g : Γ) => T (φ g)) ψ fun (d : Δ) => T (t d))
                                (And
                                  (LanternConstantTermGems.HasSmallCarryBudget costProd
                                    (fun (p1 p2 : Prod Γ Γ') =>
                                      Prod.mk (addΓ p1.fst p2.fst) (addΓ' p1.snd p2.snd))
                                    (fun (p1 p2 : Prod G G') =>
                                      Prod.mk (addG p1.fst p2.fst) (addG' p1.snd p2.snd))
                                    (fun (p1 p2 : Prod G G') =>
                                      Prod.mk (subG p1.fst p2.fst) (subG' p1.snd p2.snd))
                                    (instHAdd.hAdd e e')
                                    (fun (p : Prod Γ Γ') => Prod.mk (φ p.fst) (φ' p.snd))
                                    (fun (d : Δ) => Prod.mk (ψ d) (ψ' d)) fun (d : Δ) =>
                                    Prod.mk (t d) (t' d))
                                  (Or
                                    (Eq (instHDiv.hDiv (instHAdd.hAdd x y) q)
                                      (instHAdd.hAdd (instHDiv.hDiv x q) (instHDiv.hDiv y q)))
                                    (Eq (instHDiv.hDiv (instHAdd.hAdd x y) q)
                                      (instHAdd.hAdd
                                        (instHAdd.hAdd (instHDiv.hDiv x q) (instHDiv.hDiv y q))
                                        1))))) := by sorry

theorem spec_LanternConstantTermGems_gln_witness_counting_injective_bijection :
    ∀ {m k : Nat} (run : Fin m → Fin k),
  (∀ (ω1 ω2 : Fin m), Eq (run ω1) (run ω2) → Eq ω1 ω2) →
    ∀ (Solves : Fin k → Bool) (p : Fin m → Bool),
      (∀ (ω : Fin m), Eq (Solves (run ω)) (p ω)) →
        (∀ (z : Fin k), Eq (Solves z) Bool.true → Exists fun (ω : Fin m) => Eq (run ω) z) →
          Eq (LanternConstantTermGems.countFin k Solves) (LanternConstantTermGems.countFin m p) := by sorry

theorem spec_LanternConstantTermGems_gln_gems_constructive_witness :
    And
  (Eq
    (LanternConstantTermGems.crossingTensor 2 LanternConstantTermGems.fin2_0
      LanternConstantTermGems.fin2_1 LanternConstantTermGems.fin2_0 LanternConstantTermGems.fin2_1)
    1)
  (And
    (Eq
      (LanternConstantTermGems.crossingTensor 2 LanternConstantTermGems.fin2_0
        LanternConstantTermGems.fin2_1 LanternConstantTermGems.fin2_1
        LanternConstantTermGems.fin2_0)
      0)
    (And
      (Eq
        (LanternConstantTermGems.letterCountFin
          (fun (i : Fin 4) =>
            LanternConstantTermGems.witnessWord4 (LanternConstantTermGems.witnessCycle4 i))
          LanternConstantTermGems.fin3_0)
        (LanternConstantTermGems.letterCountFin LanternConstantTermGems.witnessWord4
          LanternConstantTermGems.fin3_0))
      (And
        (Eq
          (LanternConstantTermGems.squareEval LanternConstantTermGems.witnessThinNet2
            LanternConstantTermGems.fin2_0 LanternConstantTermGems.fin2_1
            LanternConstantTermGems.fin2_1 LanternConstantTermGems.fin2_0)
          1)
        (instLENat.le
          (LanternConstantTermGems.squareEval LanternConstantTermGems.witnessThinNet2
            LanternConstantTermGems.fin2_0 LanternConstantTermGems.fin2_1
            LanternConstantTermGems.fin2_1 LanternConstantTermGems.fin2_0)
          (instHMul.hMul 2
            (instHMul.hMul 2 (instHMul.hMul 2 (instHMul.hMul 2 (instHMul.hMul 1 1))))))))) := by sorry

new_file

theorem LanternV7215Gqa8HbmCrusherSoundness_v7215_gqa8_single_pass_kv_traffic_and_exact_equivalence :
    ∀ {α β γ : Type} (f : α → β → γ) (inactive : γ)
      (q : Nat → α) (kv : β) (act : Nat → Bool) (g n : Nat),
      (∀ h : Nat, h < g →
        LanternV7215Gqa8HbmCrusherSoundness.evalSharedGqa8 f inactive q kv act g h =
        LanternV7215Gqa8HbmCrusherSoundness.evalIsolated f inactive q kv act h) ∧
      (n ≤ 8 → LanternV7215Gqa8HbmCrusherSoundness.passesForChunk 8 n ≤ LanternV7215Gqa8HbmCrusherSoundness.passesForChunk 4 n) ∧
      (5 ≤ n → n ≤ 8 →
        LanternV7215Gqa8HbmCrusherSoundness.passesForChunk 4 n = 2 ∧
        LanternV7215Gqa8HbmCrusherSoundness.passesForChunk 8 n = 1) := by sorry

theorem LanternV7215Gqa8HbmCrusherSoundness_v7215_s1_fp64_hot_sibling_isolation_sound :
    ∀ (hot hot' : Nat → Bool)
      (slo32 shi32 slo64 shi64 slo64' shi64' S_shift s_true : Nat → Int),
      (∀ h, hot h = false → slo32 h ≤ s_true h ∧ s_true h ≤ shi32 h) →
      (∀ h, hot h = true → slo64 h ≤ s_true h ∧ s_true h ≤ shi64 h) →
      (∀ h, s_true h ≤ S_shift h) →
      (∀ h h', h' ≠ h → hot' h = hot h ∧ slo64' h = slo64 h ∧ shi64' h = shi64 h) →
      (∀ h,
        let iv := LanternV7215Gqa8HbmCrusherSoundness.shiftInterval
          (LanternV7215Gqa8HbmCrusherSoundness.selectScoreInterval (hot h) (slo32 h) (shi32 h) (slo64 h) (shi64 h)) (S_shift h)
        iv.1 ≤ s_true h - S_shift h ∧ s_true h - S_shift h ≤ iv.2 ∧ iv.2 ≤ 0) ∧
      (∀ h h', h' ≠ h →
        LanternV7215Gqa8HbmCrusherSoundness.shiftInterval
          (LanternV7215Gqa8HbmCrusherSoundness.selectScoreInterval (hot' h) (slo32 h) (shi32 h) (slo64' h) (shi64' h)) (S_shift h) =
        LanternV7215Gqa8HbmCrusherSoundness.shiftInterval
          (LanternV7215Gqa8HbmCrusherSoundness.selectScoreInterval (hot h) (slo32 h) (shi32 h) (slo64 h) (shi64 h)) (S_shift h)) := by sorry

theorem LanternV7215Gqa8HbmCrusherSoundness_v7215_uint4_vtile_packing_bijection_and_exact_sum :
    ∀ (f : Nat → Int),
      (∀ tile jj, tile < 16 → jj < 8 →
        LanternV7215Gqa8HbmCrusherSoundness.tilePack tile jj < 128 ∧
        LanternV7215Gqa8HbmCrusherSoundness.tileUnpack (LanternV7215Gqa8HbmCrusherSoundness.tilePack tile jj) = (tile, jj)) ∧
      (∀ idx, idx < 128 →
        (LanternV7215Gqa8HbmCrusherSoundness.tileUnpack idx).1 < 16 ∧
        (LanternV7215Gqa8HbmCrusherSoundness.tileUnpack idx).2 < 8 ∧
        LanternV7215Gqa8HbmCrusherSoundness.tilePack (LanternV7215Gqa8HbmCrusherSoundness.tileUnpack idx).1
          (LanternV7215Gqa8HbmCrusherSoundness.tileUnpack idx).2 = idx) ∧
      (∀ vr vc, vr < 8 → vc < 16 →
        LanternV7215Gqa8HbmCrusherSoundness.vtileThreadPack vr vc < 128 ∧
        LanternV7215Gqa8HbmCrusherSoundness.vtileThreadUnpack (LanternV7215Gqa8HbmCrusherSoundness.vtileThreadPack vr vc) = (vr, vc)) ∧
      (∀ tid, tid < 128 →
        (LanternV7215Gqa8HbmCrusherSoundness.vtileThreadUnpack tid).1 < 8 ∧
        (LanternV7215Gqa8HbmCrusherSoundness.vtileThreadUnpack tid).2 < 16 ∧
        LanternV7215Gqa8HbmCrusherSoundness.vtileThreadPack (LanternV7215Gqa8HbmCrusherSoundness.vtileThreadUnpack tid).1
          (LanternV7215Gqa8HbmCrusherSoundness.vtileThreadUnpack tid).2 = tid) ∧
      (LanternV7215Gqa8HbmCrusherSoundness.sumTiledZ 16 8 f = LanternV7215Gqa8HbmCrusherSoundness.sumRangeZ 0 128 f) := by sorry

theorem LanternV7215Gqa8HbmCrusherSoundness_v7215_s0_batched_trivial_exit_bound_sound :
    ∀ (w d : Nat → Int) (r_v alpha : Int),
      0 ≤ r_v → 0 ≤ alpha →
      (∀ i, i < 128 → 0 ≤ w i) →
      (∀ i, i < 128 → w i ≤ 1) →
      (∀ i, i < 128 → d i ≤ r_v) →
      (0 ≤ LanternV7215Gqa8HbmCrusherSoundness.sumRangeZ 0 128 w ∧
       LanternV7215Gqa8HbmCrusherSoundness.sumRangeZ 0 128 w ≤ 128) ∧
      (LanternV7215Gqa8HbmCrusherSoundness.sumRangeZ 0 128 (fun i => w i * d i) ≤ 128 * r_v) ∧
      (0 ≤ alpha * LanternV7215Gqa8HbmCrusherSoundness.sumRangeZ 0 128 w ∧
       alpha * LanternV7215Gqa8HbmCrusherSoundness.sumRangeZ 0 128 w ≤ alpha * 128) ∧
      (alpha * LanternV7215Gqa8HbmCrusherSoundness.sumRangeZ 0 128 (fun i => w i * d i) ≤ alpha * (128 * r_v)) ∧
      (∀ isAct isTriv : Bool,
        LanternV7215Gqa8HbmCrusherSoundness.writeCountTrivSplit isAct isTriv = if isAct then 1 else 0) := by sorry

theorem LanternV7215Gqa8HbmCrusherSoundness_v7215_batched_s0_s1_t15_rel10_gate_preservation :
    ∀ (N_true N_bar z : List Int) (D_true D_bar R_N E_D A_hi z_lo z_hi : Int),
      N_true.length = N_bar.length →
      N_bar.length = z.length →
      0 < D_true →
      0 ≤ R_N → 0 ≤ E_D → 0 ≤ A_hi → 0 ≤ z_lo → 0 ≤ z_hi →
      LanternV7215Gqa8HbmCrusherSoundness.vecNormSq (LanternV7215Gqa8HbmCrusherSoundness.vecSub N_true N_bar) ≤ R_N * R_N →
      LanternV7215Gqa8HbmCrusherSoundness.absZ (D_bar - D_true) ≤ E_D →
      LanternV7215Gqa8HbmCrusherSoundness.vecNormSq
        (LanternV7215Gqa8HbmCrusherSoundness.vecSub
          (LanternV7215Gqa8HbmCrusherSoundness.vecScale 99 N_bar)
          (LanternV7215Gqa8HbmCrusherSoundness.vecScale (100 * D_bar) z)) ≤ A_hi * A_hi →
      z_lo * z_lo ≤ LanternV7215Gqa8HbmCrusherSoundness.vecNormSq z →
      LanternV7215Gqa8HbmCrusherSoundness.vecNormSq z ≤ z_hi * z_hi →
      A_hi + 99 * R_N + 110 * E_D * z_hi ≤ 10 * D_bar * z_lo →
      100 * LanternV7215Gqa8HbmCrusherSoundness.vecNormSq
        (LanternV7215Gqa8HbmCrusherSoundness.vecSub N_true (LanternV7215Gqa8HbmCrusherSoundness.vecScale D_true z)) ≤
        LanternV7215Gqa8HbmCrusherSoundness.vecNormSq N_true := by sorry

theorem LanternV7215Gqa8HbmCrusherSoundness_v7215_gqa7_hbm_crusher_witness_zero_axiom :
    (LanternV7215Gqa8HbmCrusherSoundness.passesForChunk 4 5 = 2 ∧ LanternV7215Gqa8HbmCrusherSoundness.passesForChunk 8 5 = 1) ∧
    (LanternV7215Gqa8HbmCrusherSoundness.passesForChunk 4 6 = 2 ∧ LanternV7215Gqa8HbmCrusherSoundness.passesForChunk 8 6 = 1) ∧
    (LanternV7215Gqa8HbmCrusherSoundness.passesForChunk 4 7 = 2 ∧ LanternV7215Gqa8HbmCrusherSoundness.passesForChunk 8 7 = 1) ∧
    (LanternV7215Gqa8HbmCrusherSoundness.passesForChunk 4 6 + LanternV7215Gqa8HbmCrusherSoundness.passesForChunk 4 1 = 3 ∧
     LanternV7215Gqa8HbmCrusherSoundness.passesForChunk 8 6 + LanternV7215Gqa8HbmCrusherSoundness.passesForChunk 8 1 = 2) ∧
    (64 * (17 + 15 * 16) = 16448 ∧ 256 < 16448 ∧ 16 ≤ 256) ∧
    (LanternV7215Gqa8HbmCrusherSoundness.tileUnpack (LanternV7215Gqa8HbmCrusherSoundness.tilePack 15 7) = (15, 7) ∧
     LanternV7215Gqa8HbmCrusherSoundness.tilePack 15 7 = 127) ∧
    (LanternV7215Gqa8HbmCrusherSoundness.vtileThreadUnpack (LanternV7215Gqa8HbmCrusherSoundness.vtileThreadPack 7 15) = (7, 15) ∧
     LanternV7215Gqa8HbmCrusherSoundness.vtileThreadPack 7 15 = 127) := by sorry

end

end LanternChallenge
