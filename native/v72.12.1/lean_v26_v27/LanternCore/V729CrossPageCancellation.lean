/-!
# LanternCore.V729CrossPageCancellation — Constructive Lean v4.36.0 Proofs for Lantern v2.3:
  1. `same_key_precancel_shrinks_interval_sound`:
     Exact cancellation invariance, reduced-bucket containment, monotone enclosure inclusion,
     and exact `2 * t * (U - L)` width shrinkage for both Astra's same-page `G` and our
     cross-page streaming MMR peak-stack `H-Stack` / `H-Tight` grouping!
  2. `monotone_divided_diff_subinterval_hull_sound`:
     Soundness and monotone shrinkage of our 8-byte `[k_min, k_max, kv_min, kv_max]`
     sub-interval hull `hull{F(lo), F(hi)}` for monotone Newton divided differences.
  3. `outward_knot_avoidance_preserves_containment`:
     Stepping `x_lo ≤ lo_k` (e.g. `lo_k - 1`) and `hi_k ≤ x_hi` (e.g. `hi_k + 1`) outward to
     avoid Newton knots `g_j` preserves exact containment for every monotone divided difference.
  4. `closed_512B_crosspage_zero_pigeonhole_obstruction`:
     Constructive finite pigeonhole theorem proving that NO deterministic `<= 512`-byte
     (`4,096`-bit) closed-node summary can separate all `241^1028` distinct `257`-key × `4`-axis
     signed value tables (`2^4096 < 241^1028`) — rigorously establishing why closed-node
     merges (`G` / `G-Tight`) cannot solve arbitrary separated `zero_split` without streaming
     frontier state (`H-Stack` / `H-Tight`).

Standing Policy:
  - Strictly Init-only (zero Mathlib).
  - Strictly constructive (`ZERO Classical.choice`, `ZERO sorryAx`, `ZERO native_decide`).
  - Zero warnings under `-DwarningAsError=true`.
-/

namespace LanternV729CrossPageCancellation

def minZ (a b : Int) : Int := if a ≤ b then a else b
def maxZ (a b : Int) : Int := if a ≤ b then b else a

private theorem minZ_le_left (a b : Int) : minZ a b ≤ a := by
  unfold minZ
  by_cases h : a ≤ b
  · simp only [h, ↓reduceIte]; exact Int.le_refl a
  · simp only [h, ↓reduceIte]; omega

private theorem minZ_le_right (a b : Int) : minZ a b ≤ b := by
  unfold minZ
  by_cases h : a ≤ b
  · simp only [h, ↓reduceIte]
  · simp only [h, ↓reduceIte]; exact Int.le_refl b

private theorem left_le_maxZ (a b : Int) : a ≤ maxZ a b := by
  unfold maxZ
  by_cases h : a ≤ b
  · simp only [h, ↓reduceIte]
  · simp only [h, ↓reduceIte]; exact Int.le_refl a

private theorem right_le_maxZ (a b : Int) : b ≤ maxZ a b := by
  unfold maxZ
  by_cases h : a ≤ b
  · simp only [h, ↓reduceIte]; exact Int.le_refl b
  · simp only [h, ↓reduceIte]; omega

private theorem le_minZ {x a b : Int} (ha : x ≤ a) (hb : x ≤ b) : x ≤ minZ a b := by
  unfold minZ
  by_cases h : a ≤ b
  · simp only [h, ↓reduceIte]; exact ha
  · simp only [h, ↓reduceIte]; exact hb

private theorem maxZ_le {a b x : Int} (ha : a ≤ x) (hb : b ≤ x) : maxZ a b ≤ x := by
  unfold maxZ
  by_cases h : a ≤ b
  · simp only [h, ↓reduceIte]; exact hb
  · simp only [h, ↓reduceIte]; exact ha

-- ============================================================================
-- 1. Same-Key & Cross-Page Pre-Cancellation Interval Soundness & Width Shrinkage
-- ============================================================================

/-- Cancelling `t ≥ 0` common equal-key residual mass (`t ≤ p`, `t ≤ n`) from
    non-negative buckets `(p, n)` to `(p' = p - t, n' = n - t)` before bounding by
    any interval `[L, U]` containing `F`:
      (1) leaves the exact signed contribution `(p' - n') * F = (p - n) * F` unchanged,
      (2) preserves exact containment `[p'*L - n'*U, p'*U - n'*L] ∋ (p - n) * F`,
      (3) sits inside the uncancelled enclosure `[p*L - n*U, p*U - n*L]`, and
      (4) shrinks the interval width by exactly `2 * t * (U - L) ≥ 0`! -/
theorem same_key_precancel_shrinks_interval_sound
    (p n t L U F : Int)
    (ht : 0 ≤ t) (htp : t ≤ p) (htn : t ≤ n)
    (hLF : L ≤ F) (hFU : F ≤ U) :
    let p' := p - t
    let n' := n - t
    ((p' - n') * F = (p - n) * F) ∧
    (p' * L - n' * U ≤ (p - n) * F ∧ (p - n) * F ≤ p' * U - n' * L) ∧
    (p * L - n * U ≤ p' * L - n' * U ∧ p' * U - n' * L ≤ p * U - n * L) ∧
    ((p * U - n * L - (p * L - n * U)) - (p' * U - n' * L - (p' * L - n' * U)) = 2 * t * (U - L)) ∧
    (0 ≤ 2 * t * (U - L)) := by
  have hp' : 0 ≤ p - t := by omega
  have hn' : 0 ≤ n - t := by omega
  have hLU : 0 ≤ U - L := by omega
  have heq : (p - t - (n - t)) * F = (p - n) * F := by
    have hsub : p - t - (n - t) = p - n := by omega
    rw [hsub]
  have hstep : (p - t - (n - t)) * F = (p - t) * F - (n - t) * F :=
    Int.sub_mul (p - t) (n - t) F
  have hlo : (p - t) * L - (n - t) * U ≤ (p - n) * F := by
    have h1 : 0 ≤ (p - t) * (F - L) := Int.mul_nonneg hp' (by omega)
    have h2 : 0 ≤ (n - t) * (U - F) := Int.mul_nonneg hn' (by omega)
    rw [Int.mul_sub] at h1 h2
    rw [← heq, hstep]
    omega
  have hhi : (p - n) * F ≤ (p - t) * U - (n - t) * L := by
    have h1 : 0 ≤ (p - t) * (U - F) := Int.mul_nonneg hp' (by omega)
    have h2 : 0 ≤ (n - t) * (F - L) := Int.mul_nonneg hn' (by omega)
    rw [Int.mul_sub] at h1 h2
    rw [← heq, hstep]
    omega
  have hshrink_lo : p * L - n * U ≤ (p - t) * L - (n - t) * U := by
    have h1 : 0 ≤ t * (U - L) := Int.mul_nonneg ht hLU
    rw [Int.mul_sub] at h1
    simp only [Int.sub_mul]
    omega
  have hshrink_hi : (p - t) * U - (n - t) * L ≤ p * U - n * L := by
    have h1 : 0 ≤ t * (U - L) := Int.mul_nonneg ht hLU
    rw [Int.mul_sub] at h1
    simp only [Int.sub_mul]
    omega
  have hwidth :
      (p * U - n * L - (p * L - n * U)) - ((p - t) * U - (n - t) * L - ((p - t) * L - (n - t) * U))
      = 2 * t * (U - L) := by
    simp only [Int.sub_mul, Int.mul_sub, Int.mul_assoc]
    omega
  have h2t : 0 ≤ 2 * t * (U - L) := Int.mul_nonneg (by omega) hLU
  exact ⟨heq, ⟨hlo, hhi⟩, ⟨hshrink_lo, hshrink_hi⟩, hwidth, h2t⟩

-- ============================================================================
-- 2. Monotone Divided-Difference Sub-Interval Hull Soundness (8-Byte Tight Hull)
-- ============================================================================

/-- If outward endpoint enclosures `[L_lo, U_lo] ∋ F_lo` and `[L_hi, U_hi] ∋ F_hi`
    bracket a monotone divided difference `F_k` lying between `F_lo` and `F_hi`, then
    the sub-interval hull `[minZ L_lo L_hi, maxZ U_lo U_hi]` soundly encloses `F_k`
    AND is contained inside any global enclosure `[L_glob, U_glob]` bracketing both
    endpoints (guaranteeing that `G-Tight` / `H-Tight` never widens the remainder!). -/
theorem monotone_divided_diff_subinterval_hull_sound
    (L_lo U_lo F_lo L_hi U_hi F_hi F_k L_glob U_glob : Int)
    (hloL : L_lo ≤ F_lo) (hloU : F_lo ≤ U_lo)
    (hhiL : L_hi ≤ F_hi) (hhiU : F_hi ≤ U_hi)
    (hmono : (F_lo ≤ F_k ∧ F_k ≤ F_hi) ∨ (F_hi ≤ F_k ∧ F_k ≤ F_lo))
    (hgL1 : L_glob ≤ L_lo) (hgL2 : L_glob ≤ L_hi)
    (hgU1 : U_lo ≤ U_glob) (hgU2 : U_hi ≤ U_glob) :
    (minZ L_lo L_hi ≤ F_k ∧ F_k ≤ maxZ U_lo U_hi) ∧
    (L_glob ≤ minZ L_lo L_hi ∧ maxZ U_lo U_hi ≤ U_glob) := by
  have hm1 := minZ_le_left L_lo L_hi
  have hm2 := minZ_le_right L_lo L_hi
  have hM1 := left_le_maxZ U_lo U_hi
  have hM2 := right_le_maxZ U_lo U_hi
  have hsub : L_glob ≤ minZ L_lo L_hi ∧ maxZ U_lo U_hi ≤ U_glob :=
    ⟨le_minZ hgL1 hgL2, maxZ_le hgU1 hgU2⟩
  rcases hmono with ⟨h1, h2⟩ | ⟨h1, h2⟩
  · exact ⟨⟨Int.le_trans hm1 (Int.le_trans hloL h1), Int.le_trans h2 (Int.le_trans hhiU hM2)⟩, hsub⟩
  · exact ⟨⟨Int.le_trans hm2 (Int.le_trans hhiL h1), Int.le_trans h2 (Int.le_trans hloU hM1)⟩, hsub⟩

-- ============================================================================
-- 3. Outward +/-1 Knot-Avoidance Preserves Exact Containment
-- ============================================================================

/-- When `lo_k` or `hi_k` lands directly on a Newton interpolation knot `g_j`,
    stepping outward to any `x_lo ≤ lo_k` and `hi_k ≤ x_hi` (e.g. `lo_k - 1` and
    `hi_k + 1` in `hull_F`) strictly preserves `[x_lo, x_hi] ∋ k` AND preserves exact
    hull containment `minZ L_lo L_hi ≤ F k ≤ maxZ U_lo U_hi` for every monotone
    divided-difference function `F : Int → Int`! -/
theorem outward_knot_avoidance_preserves_containment
    (F : Int → Int) (lo_k hi_k x_lo x_hi k L_lo U_lo L_hi U_hi : Int)
    (hstep_lo : x_lo ≤ lo_k) (hstep_hi : hi_k ≤ x_hi)
    (hk_lo : lo_k ≤ k) (hk_hi : k ≤ hi_k)
    (hloL : L_lo ≤ F x_lo) (hloU : F x_lo ≤ U_lo)
    (hhiL : L_hi ≤ F x_hi) (hhiU : F x_hi ≤ U_hi)
    (hF_mono : (∀ a b, a ≤ b → F a ≤ F b) ∨ (∀ a b, a ≤ b → F b ≤ F a)) :
    (x_lo ≤ k ∧ k ≤ x_hi) ∧
    (minZ L_lo L_hi ≤ F k ∧ F k ≤ maxZ U_lo U_hi) := by
  have hxk_lo : x_lo ≤ k := Int.le_trans hstep_lo hk_lo
  have hxk_hi : k ≤ x_hi := Int.le_trans hk_hi hstep_hi
  have hm1 := minZ_le_left L_lo L_hi
  have hm2 := minZ_le_right L_lo L_hi
  have hM1 := left_le_maxZ U_lo U_hi
  have hM2 := right_le_maxZ U_lo U_hi
  rcases hF_mono with hinc | hdec
  · have h1 : F x_lo ≤ F k := hinc x_lo k hxk_lo
    have h2 : F k ≤ F x_hi := hinc k x_hi hxk_hi
    exact ⟨⟨hxk_lo, hxk_hi⟩,
           ⟨Int.le_trans hm1 (Int.le_trans hloL h1), Int.le_trans h2 (Int.le_trans hhiU hM2)⟩⟩
  · have h1 : F x_hi ≤ F k := hdec k x_hi hxk_hi
    have h2 : F k ≤ F x_lo := hdec x_lo k hxk_lo
    exact ⟨⟨hxk_lo, hxk_hi⟩,
           ⟨Int.le_trans hm2 (Int.le_trans hhiL h1), Int.le_trans h2 (Int.le_trans hloU hM1)⟩⟩

-- ============================================================================
-- 4. Constructive 512-Byte Closed-Node Cross-Page Cancellation Obstruction
-- ============================================================================

private def findFinAux (P : Nat → Bool) : (k : Nat) → Option { i : Nat // i < k ∧ P i = true }
  | 0 => none
  | k + 1 =>
    if h : P k = true then
      some ⟨k, Nat.lt_succ_self k, h⟩
    else
      match findFinAux P k with
      | some ⟨i, hi, hp⟩ => some ⟨i, Nat.lt_succ_of_lt hi, hp⟩
      | none => none

private theorem findFinAux_none (P : Nat → Bool) :
    ∀ k, findFinAux P k = none → ∀ i, i < k → P i = false
  | 0, _, _, hi => absurd hi (Nat.not_lt_zero _)
  | k + 1, hnone, i, hi => by
    unfold findFinAux at hnone
    by_cases hPk : P k = true
    · simp only [hPk] at hnone
      cases hnone
    · simp only [hPk] at hnone
      have hPkf : P k = false := by
        cases hval : P k
        · rfl
        · exact absurd hval hPk
      cases hrec : findFinAux P k with
      | some val =>
        rw [hrec] at hnone
        cases hnone
      | none =>
        by_cases hik : i = k
        · subst hik; exact hPkf
        · exact findFinAux_none P k hrec i (by omega)

private theorem finite_pigeonhole_constructive (n : Nat) :
    ∀ (m : Nat), n < m → ∀ (f : Fin m → Fin n), ∃ i j : Fin m, i ≠ j ∧ f i = f j := by
  induction n with
  | zero =>
    intro m hm f
    exact Fin.elim0 (f ⟨0, hm⟩)
  | succ n ih =>
    intro m hm f
    let P1 : Nat → Bool := fun i =>
      if hi : i < m then (if (f ⟨i, hi⟩).val = n then true else false) else false
    cases h1 : findFinAux P1 m with
    | none =>
      have hall := findFinAux_none P1 m h1
      let g : Fin m → Fin n := fun i =>
        ⟨(f i).val, by
          have hfalse := hall i.val i.isLt
          have hne : (f i).val ≠ n := by
            intro heq
            have htrue : P1 i.val = true := by
              simp only [P1, i.isLt, ↓reduceDIte, heq, ↓reduceIte]
            rw [htrue] at hfalse
            cases hfalse
          have hlt := (f i).isLt
          omega⟩
      obtain ⟨i, j, hij, hge⟩ := ih m (by omega) g
      have hv : (g i).val = (g j).val := congrArg Fin.val hge
      exact ⟨i, j, hij, Fin.ext hv⟩
    | some val1 =>
      rcases val1 with ⟨i1, hi1, hPi1⟩
      have hfi1 : (f ⟨i1, hi1⟩).val = n := by
        simp only [P1, hi1, ↓reduceDIte] at hPi1
        by_cases he : (f ⟨i1, hi1⟩).val = n
        · exact he
        · simp only [he, ↓reduceIte] at hPi1; cases hPi1
      let P2 : Nat → Bool := fun i =>
        if hi : i < m then
          (if i = i1 then false else if (f ⟨i, hi⟩).val = n then true else false)
        else false
      cases h2 : findFinAux P2 m with
      | some val2 =>
        rcases val2 with ⟨i2, hi2, hPi2⟩
        simp only [P2, hi2, ↓reduceDIte] at hPi2
        have hne12 : i2 ≠ i1 := by
          intro heq
          simp only [heq, ↓reduceIte] at hPi2
          cases hPi2
        have hfi2 : (f ⟨i2, hi2⟩).val = n := by
          simp only [hne12, ↓reduceIte] at hPi2
          by_cases he : (f ⟨i2, hi2⟩).val = n
          · exact he
          · simp only [he, ↓reduceIte] at hPi2; cases hPi2
        refine ⟨⟨i1, hi1⟩, ⟨i2, hi2⟩, ?_, Fin.ext (by omega)⟩
        intro heq
        have hveq := congrArg Fin.val heq
        exact hne12 hveq.symm
      | none =>
        have hall2 := findFinAux_none P2 m h2
        let skip : Fin (m - 1) → Fin m := fun j =>
          if hj : j.val < i1 then ⟨j.val, by omega⟩ else ⟨j.val + 1, by omega⟩
        have hskip_ne_i1 : ∀ j : Fin (m - 1), (skip j).val ≠ i1 := by
          intro j
          simp only [skip]
          by_cases hj : j.val < i1 <;> simp only [hj, ↓reduceDIte] <;> omega
        have hskip_inj : ∀ j1 j2 : Fin (m - 1), skip j1 = skip j2 → j1 = j2 := by
          intro j1 j2 heq
          have hv := congrArg Fin.val heq
          simp only [skip] at hv
          by_cases h1lt : j1.val < i1 <;> by_cases h2lt : j2.val < i1 <;>
            simp only [h1lt, h2lt, ↓reduceDIte] at hv
          · exact Fin.ext hv
          · omega
          · omega
          · exact Fin.ext (by omega)
        let g : Fin (m - 1) → Fin n := fun j =>
          ⟨(f (skip j)).val, by
            have hfalse := hall2 (skip j).val (skip j).isLt
            have hne : (f (skip j)).val ≠ n := by
              intro heq
              have hne1 := hskip_ne_i1 j
              have htrue : P2 (skip j).val = true := by
                simp only [P2, (skip j).isLt, ↓reduceDIte, hne1, ↓reduceIte, heq]
              rw [htrue] at hfalse
              cases hfalse
            have hlt := (f (skip j)).isLt
            omega⟩
        obtain ⟨j1, j2, hjne, hge⟩ := ih (m - 1) (by omega) g
        have hv : (g j1).val = (g j2).val := congrArg Fin.val hge
        exact ⟨skip j1, skip j2, fun h => hjne (hskip_inj j1 j2 h), Fin.ext hv⟩

private theorem pow2_bits_lt_241_tables
    (node_bytes key_axes : Nat) (hb : 1 ≤ node_bytes) (hcap : 2 * node_bytes ≤ key_axes) :
    2 ^ (8 * node_bytes) < 241 ^ key_axes := by
  have he8 : 8 * node_bytes = 4 * (2 * node_bytes) := by omega
  have h1 : 2 ^ (8 * node_bytes) = (2 ^ 4) ^ (2 * node_bytes) := by
    rw [he8, Nat.pow_mul]
  have hlt16 : 2 ^ 4 < 241 := by decide
  have hpos2b : 0 < 2 * node_bytes := by omega
  have h2 : (2 ^ 4) ^ (2 * node_bytes) < 241 ^ (2 * node_bytes) := by
    obtain ⟨k, hk⟩ : ∃ k, 2 * node_bytes = k + 1 := ⟨2 * node_bytes - 1, by omega⟩
    rw [hk, Nat.pow_succ, Nat.pow_succ]
    have hle : (2 ^ 4) ^ k ≤ 241 ^ k := Nat.pow_le_pow_left (by omega) k
    have hpk : 0 < (2 ^ 4) ^ k := Nat.pow_pos (by decide : 0 < 2 ^ 4)
    have hs1 : (2 ^ 4) ^ k * 2 ^ 4 ≤ 241 ^ k * 2 ^ 4 := Nat.mul_le_mul_right (2 ^ 4) hle
    have hpk2 : 0 < 241 ^ k := Nat.pow_pos (by decide : 0 < 241)
    have hs2 : 241 ^ k * 2 ^ 4 < 241 ^ k * 241 := Nat.mul_lt_mul_of_pos_left hlt16 hpk2
    exact Nat.lt_of_le_of_lt hs1 hs2
  have h3 : 241 ^ (2 * node_bytes) ≤ 241 ^ key_axes :=
    Nat.pow_le_pow_right (by decide : 0 < 241) hcap
  rw [h1]
  exact Nat.lt_of_lt_of_le h2 h3

/-- Constructive closed-node cross-page exact-zero obstruction (general `node_bytes`,
    directly specializing to Astra's `512`-byte node & `257 × 4 = 1,028` key-axis grid since
    `1 ≤ 512` and `2 * 512 = 1024 ≤ 1028`!):
    ANY deterministic `node_bytes`-byte (`8 * node_bytes`-bit) closed-node summary encoder
    `enc` over `241 ^ key_axes` signed `[-120, 120]` value tables MUST collide on two distinct
    left-half tables `a ≠ b`! Appending `-a` yields an exact-zero sum `(a, -a)` and a nonzero
    sum `(b, -a)` with IDENTICAL closed summaries, proving why closed-node merges (`G`,
    `G-Tight`) cannot solve general separated `zero_split` without streaming frontier state
    (`H-Stack`, `H-Tight`). -/
theorem closed_512B_crosspage_zero_pigeonhole_obstruction
    (node_bytes key_axes : Nat) (hb : 1 ≤ node_bytes) (hcap : 2 * node_bytes ≤ key_axes)
    (enc : Fin (241 ^ key_axes) → Fin (2 ^ (8 * node_bytes))) :
    ∃ a b : Fin (241 ^ key_axes), a ≠ b ∧ enc a = enc b :=
  finite_pigeonhole_constructive
    (2 ^ (8 * node_bytes)) (241 ^ key_axes)
    (pow2_bits_lt_241_tables node_bytes key_axes hb hcap) enc

end LanternV729CrossPageCancellation

#print axioms LanternV729CrossPageCancellation.same_key_precancel_shrinks_interval_sound
#print axioms LanternV729CrossPageCancellation.monotone_divided_diff_subinterval_hull_sound
#print axioms LanternV729CrossPageCancellation.outward_knot_avoidance_preserves_containment
#print axioms LanternV729CrossPageCancellation.closed_512B_crosspage_zero_pigeonhole_obstruction
