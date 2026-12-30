/-
  LanternBuild5Soundness.lean — Project Lantern V72.2 / V72.3 (Build 5 / Build 6)
  Formal Kernel-Verified Soundness Theorems in Pure Lean 4 (v4.36.0, zero Mathlib, zero sorry!)

  Mechanizes six foundational mathematical invariants of Build 5 / V72.3:
    1. `exact_11E_gate_sufficiency` & `exact_general_tau_gate_sufficiency`:
       Exact relative-error certification `11 * E <= h -> 10 * E <= y` without knowing `y`,
       plus constructive refutation `naive_10E_gate_unsound` showing `10 * E <= h` fails!
    2. `c2_interval_pivot_distance_bound` & `c2_zero_mean_omission_bound`:
       Exact C2 zero-mean omitted-page error bound over arbitrary page length `n`,
       arbitrary weight intervals `l_i <= w_i <= u_i`, and arbitrary pivot `a >= 0`!
    3. `common_shift_dd_enclosure`:
       Build 5A double-double common-shift invariance and interval containment
       `d_lo - M_hi <= L_t - max_j L_j <= min 0 (d_hi - M_lo) <= 0`!
    4. `exact_zero_nonzero_target_impossible`:
       Feature E separate exact-zero rule: delivering `z = 0` when `y_norm > 0`
       can NEVER satisfy relative tolerance `tau < 1` (proving positive tail error must refuse!).
    5. `outward_ratio_enclosure`:
       Monotone outward interval division `e_lo / D_hi <= e / D <= e_hi / D_lo`
       (cleared denominators over exact integers, matching U192 Q112 verified refinement!).
    6. `two_stage_c2_budget_composition`:
       Full end-to-end two-stage certification composition (`E_act + E_omit + E_out`)
       implying exact relative-error guarantee on the delivered vector `z_deliv`!
-/

namespace LanternBuild5Soundness

-- ============================================================================
-- 1. FEATURE E EXACT 11*E <= ||h||_2 RELATIVE-ERROR GATE & 10*E REFUTATION
-- ============================================================================

/-- Exact Feature E gate for tau = 1/10 (cleared denominator):
    If `h_norm <= y_norm + E` (reverse triangle inequality `||h|| - ||y|| <= ||y - h|| <= E`)
    and `11 * E <= h_norm`, then `10 * E <= y_norm` (i.e. `E <= (1/10) * y_norm`)! -/
theorem exact_11E_gate_sufficiency
    (y_norm h_norm E : Int)
    (h_tri : h_norm ≤ y_norm + E)
    (h_gate : 11 * E ≤ h_norm) :
    10 * E ≤ y_norm := by
  omega

/-- General rational tolerance `tau = p / q` with `0 < p < q`:
    If `(q + p) * E <= p * h_norm` and `h_norm <= y_norm + E`, then `q * E <= p * y_norm`! -/
theorem exact_general_tau_gate_sufficiency
    (p q y_norm h_norm E : Int)
    (hp : 0 < p)
    (h_tri : h_norm ≤ y_norm + E)
    (h_gate : (q + p) * E ≤ p * h_norm) :
    q * E ≤ p * y_norm := by
  have h1 : p * h_norm ≤ p * (y_norm + E) := Int.mul_le_mul_of_nonneg_left h_tri (Int.le_of_lt hp)
  have h2 : (q + p) * E ≤ p * (y_norm + E) := Int.le_trans h_gate h1
  have h3 : q * E + p * E ≤ p * y_norm + p * E := by
    rw [Int.add_mul] at h2
    rw [Int.mul_add] at h2
    exact h2
  exact Int.le_of_add_le_add_right h3

/-- Constructive refutation of the naive `10 * E <= h_norm` gate:
    Witness `h_norm = 10, E = 1, y_norm = 9` satisfies `h_norm <= y_norm + E` and `10 * E <= h_norm`,
    yet VIOLATES `10 * E <= y_norm` (`10 > 9`, i.e., relative error is `1/9 = 11.11% > 10%`)! -/
theorem naive_10E_gate_unsound :
    ∃ y_norm h_norm E : Int,
      0 < y_norm ∧ 0 < E ∧ h_norm ≤ y_norm + E ∧ 10 * E ≤ h_norm ∧ ¬ (10 * E ≤ y_norm) := by
  exact ⟨9, 10, 1, by omega, by omega, by omega, by omega, by omega⟩

-- ============================================================================
-- 2. C2 ZERO-MEAN OMITTED-PAGE INEQUALITY (ARBITRARY LENGTH n, PIVOT a >= 0)
-- ============================================================================

def absInt (x : Int) : Int := if 0 ≤ x then x else -x

theorem absInt_nonneg (x : Int) : 0 ≤ absInt x := by
  unfold absInt
  split <;> omega

theorem absInt_triangle (x y : Int) : absInt (x + y) ≤ absInt x + absInt y := by
  unfold absInt
  split <;> split <;> split <;> omega

theorem absInt_mul (x y : Int) : absInt (x * y) = absInt x * absInt y := by
  unfold absInt
  by_cases hx : 0 ≤ x <;> by_cases hy : 0 ≤ y
  · have hxy : 0 ≤ x * y := Int.mul_nonneg hx hy
    simp [hx, hy, hxy]
  · have hy' : y < 0 := Int.lt_of_not_ge hy
    by_cases hx0 : x = 0
    · subst hx0; simp
    · have hx' : 0 < x := by omega
      have hxy : x * y < 0 := Int.mul_neg_of_pos_of_neg hx' hy'
      have hnot : ¬ (0 ≤ x * y) := Int.not_le.mpr hxy
      simp [hx, hy, hnot, Int.mul_neg]
  · have hx' : x < 0 := Int.lt_of_not_ge hx
    by_cases hy0 : y = 0
    · subst hy0; simp
    · have hy' : 0 < y := by omega
      have hxy : x * y < 0 := Int.mul_neg_of_neg_of_pos hx' hy'
      have hnot : ¬ (0 ≤ x * y) := Int.not_le.mpr hxy
      simp [hx, hy, hnot, Int.neg_mul]
  · have hx' : x < 0 := Int.lt_of_not_ge hx
    have hy' : y < 0 := Int.lt_of_not_ge hy
    have hxy : 0 ≤ x * y := Int.le_of_lt (Int.mul_pos_of_neg_of_neg hx' hy')
    simp [hx, hy, hxy, Int.neg_mul_neg]

/-- Exact C2 interval-pivot envelope lemma:
    If `l <= w <= u`, then `|w - a| <= max (u - a) (a - l)` for EVERY pivot `a`! -/
theorem c2_interval_pivot_distance_bound (l w u a : Int) (hl : l ≤ w) (hu : w ≤ u) :
    absInt (w - a) ≤ max (u - a) (a - l) := by
  unfold absInt
  split
  · exact Int.le_trans (by omega : w - a ≤ u - a) (Int.le_max_left _ _)
  · exact Int.le_trans (by omega : -(w - a) ≤ a - l) (Int.le_max_right _ _)

/-- Weighted residual sum over a page of tokens `(w_i, d_i)` where `d_i = v_i - c`: -/
def weightedSum : List (Int × Int) → Int
  | [] => 0
  | (w, d) :: rest => w * d + weightedSum rest

def residualSum : List (Int × Int) → Int
  | [] => 0
  | (_, d) :: rest => d + residualSum rest

def pivotDeviationSum (a : Int) : List (Int × Int) → Int
  | [] => 0
  | (w, d) :: rest => (w - a) * d + pivotDeviationSum a rest

/-- Exact algebraic pivot-shift identity:
    `sum_i w_i * d_i == sum_i (w_i - a) * d_i + a * sum_i d_i`! -/
theorem c2_pivot_shift_identity (a : Int) :
    ∀ xs : List (Int × Int), weightedSum xs = pivotDeviationSum a xs + a * residualSum xs
  | [] => by simp [weightedSum, pivotDeviationSum, residualSum]
  | (w, d) :: rest => by
      have ih := c2_pivot_shift_identity a rest
      simp only [weightedSum, pivotDeviationSum, residualSum]
      rw [ih, Int.mul_add]
      have hterm : w * d = (w - a) * d + a * d := by
        rw [Int.sub_mul]
        omega
      omega

/-- Outward C2 interval envelope sum `sum_i max(u_i - a, a - l_i)` over enclosed triples `(l_i, w_i, u_i, d_i)` -/
structure PageTok where
  l : Int
  w : Int
  u : Int
  d : Int

def pageWeightedSum : List PageTok → Int
  | [] => 0
  | t :: rest => t.w * t.d + pageWeightedSum rest

def pageResidualSum : List PageTok → Int
  | [] => 0
  | t :: rest => t.d + pageResidualSum rest

def pageIntervalEnv (a : Int) : List PageTok → Int
  | [] => 0
  | t :: rest => max (t.u - a) (a - t.l) + pageIntervalEnv a rest

def pagePivotDevSum (a : Int) : List PageTok → Int
  | [] => 0
  | t :: rest => (t.w - a) * t.d + pagePivotDevSum a rest

theorem page_pivot_identity (a : Int) :
    ∀ xs : List PageTok, pageWeightedSum xs = pagePivotDevSum a xs + a * pageResidualSum xs
  | [] => by simp [pageWeightedSum, pagePivotDevSum, pageResidualSum]
  | t :: rest => by
      have ih := page_pivot_identity a rest
      simp only [pageWeightedSum, pagePivotDevSum, pageResidualSum]
      rw [ih, Int.mul_add]
      have hterm : t.w * t.d = (t.w - a) * t.d + a * t.d := by
        rw [Int.sub_mul]
        omega
      omega

theorem page_dev_bound (a r : Int) (hr : 0 ≤ r) :
    ∀ xs : List PageTok,
      (∀ t ∈ xs, t.l ≤ t.w ∧ t.w ≤ t.u ∧ absInt t.d ≤ r) →
      absInt (pagePivotDevSum a xs) ≤ r * pageIntervalEnv a xs
  | [], _ => by simp [pagePivotDevSum, pageIntervalEnv, absInt]
  | t :: rest, h => by
      have ht := h t (List.mem_cons_self ..)
      have hrest := page_dev_bound a r hr rest (fun x hx => h x (List.mem_cons_of_mem t hx))
      simp only [pagePivotDevSum, pageIntervalEnv]
      have htri := absInt_triangle ((t.w - a) * t.d) (pagePivotDevSum a rest)
      have hmul : absInt ((t.w - a) * t.d) = absInt (t.w - a) * absInt t.d := absInt_mul _ _
      have hdist : absInt (t.w - a) ≤ max (t.u - a) (a - t.l) :=
        c2_interval_pivot_distance_bound t.l t.w t.u a ht.1 ht.2.1
      have hstep1 : absInt (t.w - a) * absInt t.d ≤ absInt (t.w - a) * r :=
        Int.mul_le_mul_of_nonneg_left ht.2.2 (absInt_nonneg _)
      have hstep2 : absInt (t.w - a) * r ≤ max (t.u - a) (a - t.l) * r :=
        Int.mul_le_mul_of_nonneg_right hdist hr
      have hhead : absInt ((t.w - a) * t.d) ≤ r * max (t.u - a) (a - t.l) := by
        rw [hmul]
        have hcomm : max (t.u - a) (a - t.l) * r = r * max (t.u - a) (a - t.l) := Int.mul_comm _ _
        exact Int.le_trans hstep1 (hcomm ▸ hstep2)
      rw [Int.mul_add]
      exact Int.le_trans htri (Int.add_le_add hhead hrest)

/-- Complete C2 Zero-Mean Omitted-Page Theorem:
    For ANY page of tokens with `l_i <= w_i <= u_i`, `|v_i - c| <= r`, and `|sum_i (v_i - c)| <= n_delta`,
    for EVERY nonnegative pivot `a >= 0`:
      `|sum_i w_i (v_i - c)| <= r * sum_i max(u_i - a, a - l_i) + a * n_delta`! -/
theorem c2_zero_mean_omission_bound
    (a r n_delta : Int) (ha : 0 ≤ a) (hr : 0 ≤ r) (xs : List PageTok)
    (htoks : ∀ t ∈ xs, t.l ≤ t.w ∧ t.w ≤ t.u ∧ absInt t.d ≤ r)
    (hmean : absInt (pageResidualSum xs) ≤ n_delta) :
    absInt (pageWeightedSum xs) ≤ r * pageIntervalEnv a xs + a * n_delta := by
  rw [page_pivot_identity a xs]
  have h1 := absInt_triangle (pagePivotDevSum a xs) (a * pageResidualSum xs)
  have h2 := page_dev_bound a r hr xs htoks
  have h3 : absInt (a * pageResidualSum xs) ≤ a * n_delta := by
    rw [absInt_mul]
    have ha_abs : absInt a = a := by unfold absInt; simp [ha]
    rw [ha_abs]
    exact Int.mul_le_mul_of_nonneg_left hmean ha
  exact Int.le_trans h1 (Int.add_le_add h2 h3)

-- ============================================================================
-- 3. BUILD 5A DOUBLE-DOUBLE COMMON-SHIFT INVARIANCE & INTERVAL CONTAINMENT
-- ============================================================================

/-- Shifting all logits by ANY shared exact constant `R` leaves `L_t - L_max` invariant,
    and outward interval arithmetic on shifted logits `[d_lo, d_hi]` with max `[M_lo, M_hi]`
    strictly encloses `L_t - L_max <= 0`! -/
theorem common_shift_dd_enclosure
    (L_t L_max R d_lo d_hi M_lo M_hi : Int)
    (h_le_max : L_t ≤ L_max)
    (h_dt : d_lo ≤ L_t - R ∧ L_t - R ≤ d_hi)
    (h_M : M_lo ≤ L_max - R ∧ L_max - R ≤ M_hi) :
    d_lo - M_hi ≤ L_t - L_max ∧ L_t - L_max ≤ min 0 (d_hi - M_lo) ∧ min 0 (d_hi - M_lo) ≤ 0 := by
  refine ⟨?_, ?_, Int.min_le_left 0 (d_hi - M_lo)⟩
  · omega
  · apply Int.le_min.mpr
    constructor <;> omega

-- ============================================================================
-- 4. FEATURE E SEPARATE EXACT-ZERO RULE: NONZERO TARGET CAN NEVER CERTIFY 0
-- ============================================================================

/-- If `z_deliv = 0` and true `y_norm > 0`, then error equals `y_norm`, so for ANY
    strict relative tolerance `p / q < 1` (`0 < p < q`), `q * y_norm <= p * y_norm` is FALSE! -/
theorem exact_zero_nonzero_target_impossible
    (p q y_norm : Int) (hq : p < q) (hy : 0 < y_norm) :
    ¬ (q * y_norm ≤ p * y_norm) := by
  intro h
  have hdiff : (q - p) * y_norm ≤ 0 := by
    rw [Int.sub_mul]
    omega
  have hpos : 0 < (q - p) * y_norm := Int.mul_pos (by omega) hy
  omega

-- ============================================================================
-- 5. MONOTONE OUTWARD INTERVAL DIVISION (U192 / Q112 REFINEMENT & FAST PATH)
-- ============================================================================

/-- Cleared-denominator outward ratio enclosure:
    If `0 <= e_lo <= e <= e_hi` and `0 < D_lo <= D <= D_hi`, then
    `e_lo / D_hi <= e / D <= e_hi / D_lo`! -/
theorem outward_ratio_enclosure
    (e_lo e e_hi D_lo D D_hi : Int)
    (he0 : 0 ≤ e_lo) (hel : e_lo ≤ e) (heh : e ≤ e_hi)
    (hD0 : 0 < D_lo) (hDl : D_lo ≤ D) (hDh : D ≤ D_hi) :
    e_lo * D ≤ e * D_hi ∧ e * D_lo ≤ e_hi * D := by
  have he_nn : 0 ≤ e := Int.le_trans he0 hel
  have hD_nn : 0 ≤ D := Int.le_trans (Int.le_of_lt hD0) hDl
  constructor
  · exact Int.le_trans (Int.mul_le_mul_of_nonneg_right hel hD_nn)
                       (Int.mul_le_mul_of_nonneg_left hDh he_nn)
  · exact Int.le_trans (Int.mul_le_mul_of_nonneg_left hDl he_nn)
                       (Int.mul_le_mul_of_nonneg_right heh hD_nn)

-- ============================================================================
-- 6. END-TO-END TWO-STAGE C2 + ACTIVE-SET + OUTPUT BUDGET COMPOSITION
-- ============================================================================

/-- Complete two-stage Build 5 / V72.3 budget composition:
    If `err_total <= E_repr + E_weight + E_omit_c2 + E_arith + E_out`,
    reverse triangle holds (`h_norm <= y_norm + err_total`), and the outward gate
    `11 * (E_repr + E_weight + E_omit_c2 + E_arith + E_out) <= h_norm` passes,
    then exact delivered error satisfies `10 * err_total <= y_norm` (`<= 10%`)! -/
theorem two_stage_c2_budget_composition
    (y_norm h_norm err_total E_repr E_weight E_omit_c2 E_arith E_out : Int)
    (_h_err_nn : 0 ≤ err_total)
    (h_err_ub : err_total ≤ E_repr + E_weight + E_omit_c2 + E_arith + E_out)
    (h_tri : h_norm ≤ y_norm + err_total)
    (h_gate : 11 * (E_repr + E_weight + E_omit_c2 + E_arith + E_out) ≤ h_norm) :
    10 * err_total ≤ y_norm := by
  omega

-- ============================================================================
-- 7. SCALE-INVARIANT FUSED STAGE-0 HOMOGENEITY (FLASH-SHADOW8-C2 RESCALING!)
-- ============================================================================

/-- Exact scale-homogeneity theorem for Fused Stage-0 (`Flash-Shadow8-C2`):
    If a cold page has local bound `|pageWeightedSum| <= B_loc` at local shift `M_p`,
    and the global shift rescaling factor satisfies `0 <= alpha <= alpha_hi`,
    then the globally shifted page weighted sum satisfies
    `|alpha * pageWeightedSum| <= alpha_hi * B_loc`! -/
theorem c2_scale_homogeneity
    (alpha alpha_hi page_wsum B_loc : Int)
    (h_a0 : 0 ≤ alpha) (h_ah : alpha ≤ alpha_hi) (h_B : absInt page_wsum ≤ B_loc) :
    absInt (alpha * page_wsum) ≤ alpha_hi * B_loc := by
  rw [absInt_mul]
  have ha_abs : absInt alpha = alpha := by unfold absInt; simp [h_a0]
  rw [ha_abs]
  have hB0 : 0 ≤ B_loc := Int.le_trans (absInt_nonneg _) h_B
  exact Int.le_trans (Int.mul_le_mul_of_nonneg_left h_B h_a0)
                     (Int.mul_le_mul_of_nonneg_right h_ah hB0)

-- Print axioms for every theorem to prove ZERO sorryAx and ZERO custom axioms!
#print axioms exact_11E_gate_sufficiency
#print axioms exact_general_tau_gate_sufficiency
#print axioms naive_10E_gate_unsound
#print axioms c2_interval_pivot_distance_bound
#print axioms c2_zero_mean_omission_bound
#print axioms common_shift_dd_enclosure
#print axioms exact_zero_nonzero_target_impossible
#print axioms outward_ratio_enclosure
#print axioms two_stage_c2_budget_composition
#print axioms c2_scale_homogeneity

end LanternBuild5Soundness
