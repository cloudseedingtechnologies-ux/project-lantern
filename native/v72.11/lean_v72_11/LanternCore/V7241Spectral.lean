/-
  LanternV7241Spectral.lean — Standalone Lean 4 v4.36.0 Formal Proofs for
  Project Lantern V72.4.1 (Astra Block-3 Spectral Operator Norm & Desktop Premise Guards)
  Zero Mathlib, Zero sorryAx, Zero Custom Axioms!

  Mechanizes two new theorems (bringing cumulative Lantern Lean 4 suite to 16/16!):
    1. `pow8_spectral_upper_bound`:
       For any nonnegative integers `lam, M, U` representing an eigenvalue `lam ≥ 0`,
       an 8th-power norm upper bound `M ≥ lam^8` (e.g. `||G^8||_inf`), and any
       candidate upper bound `U ≥ 0` with `M ≤ U^8`, we necessarily have `lam ≤ U`!
    2. `dual_c2_spectral_min_soundness`:
       Combining C2 L1 bound `B_c2`, Frobenius bound `B_frob`, and Astra Block-3
       spectral operator norm bound `B_spec` via `min B_c2 (min B_frob B_spec)`
       preserves exact error containment!
-/

namespace LanternV7241Spectral

def absInt (x : Int) : Int := if 0 ≤ x then x else -x

private theorem mul_lt_mul_nonneg {a b c d : Int}
    (ha : 0 ≤ a) (hc : 0 ≤ c) (hab : a < b) (hcd : c < d) :
    a * c < b * d := by
  have hb : 0 < b := by omega
  have h1 : a * c ≤ b * c := Int.mul_le_mul_of_nonneg_right (Int.le_of_lt hab) hc
  have h2 : b * c < b * d := Int.mul_lt_mul_of_pos_left hcd hb
  exact Int.lt_of_le_of_lt h1 h2

private theorem sq_lt_sq_nonneg {a b : Int} (ha : 0 ≤ a) (hab : a < b) :
    a * a < b * b :=
  mul_lt_mul_nonneg ha ha hab hab

/-- Theorem 1 (Astra Block 3): Exact 8th-power spectral upper bound soundness!
    If `0 ≤ lam`, `0 ≤ U`, `lam^8 ≤ M`, and `M ≤ U^8`, then `lam ≤ U`. -/
theorem pow8_spectral_upper_bound
    (lam M U : Int)
    (_h_lam : 0 ≤ lam) (h_U : 0 ≤ U)
    (h_pow : ((lam * lam) * (lam * lam)) * ((lam * lam) * (lam * lam)) ≤ M)
    (h_ub  : M ≤ ((U * U) * (U * U)) * ((U * U) * (U * U))) :
    lam ≤ U := by
  by_cases hle : lam ≤ U
  · exact hle
  · have hgt : U < lam := by omega
    have h2 : U * U < lam * lam := sq_lt_sq_nonneg h_U hgt
    have hU2 : 0 ≤ U * U := Int.mul_nonneg h_U h_U
    have h4 : (U * U) * (U * U) < (lam * lam) * (lam * lam) := sq_lt_sq_nonneg hU2 h2
    have hU4 : 0 ≤ (U * U) * (U * U) := Int.mul_nonneg hU2 hU2
    have h8 : ((U * U) * (U * U)) * ((U * U) * (U * U)) <
              ((lam * lam) * (lam * lam)) * ((lam * lam) * (lam * lam)) :=
      sq_lt_sq_nonneg hU4 h4
    omega

/-- Theorem 2 (V72.4.1 Dual C2 + Frobenius + Spectral Operator Norm Min Soundness):
    If `|err| ≤ B_c2`, `|err| ≤ B_frob`, and `|err| ≤ B_spec`, then
    `|err| ≤ min B_c2 (min B_frob B_spec)`! -/
theorem dual_c2_spectral_min_soundness
    (err B_c2 B_frob B_spec : Int)
    (h1 : absInt err ≤ B_c2) (h2 : absInt err ≤ B_frob) (h3 : absInt err ≤ B_spec) :
    absInt err ≤ min B_c2 (min B_frob B_spec) := by
  exact Int.le_min.mpr ⟨h1, Int.le_min.mpr ⟨h2, h3⟩⟩

#print axioms pow8_spectral_upper_bound
#print axioms dual_c2_spectral_min_soundness

end LanternV7241Spectral
