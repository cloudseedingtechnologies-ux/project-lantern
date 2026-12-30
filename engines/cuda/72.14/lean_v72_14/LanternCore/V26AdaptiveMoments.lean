/-!
# LanternCore.V26AdaptiveMoments — Constructive Lean v4.36.0 Proofs for Astra Lantern v2.6 & Neon v2.7

Mechanizes ten constructive public flagship theorems (`ZERO Classical.choice`, `ZERO sorryAx`,
`ZERO` custom axioms, `Init`-only) proving the complete mathematical spine of Astra Lantern v2.6
(*Adaptive Moment Selection & Signed Refinement*) and Neon's v2.7 *Causal Near-Miss Router*:

  1. `discrete_holder_power_mean_transfer_19`:
     Exact integer discrete Hölder / power-mean transfer over `ℕ` (zero reals, zero division,
     zero `Classical.choice`): for non-negative integer weights and displacements `(w_k, d_k)`
     with `∑ w_k ≤ A` and `1 ≤ p ≤ 19`,
     `∑ w_k d_k^19 ≤ A * R^19 → (∑ w_k d_k^p)^19 ≤ A^(19 - p) * (∑ w_k d_k^19)^p ∧ ∑ w_k d_k^p ≤ A * R^p`.
  2. `power_mean_slack_mass_and_missing_A_counterexample`:
     Proves slack mass `A_slack ≥ A_tight ≥ ∑ w_k` (and explicit zero-displacement padding)
     preserves discrete power-mean transfer across `1 ≤ p ≤ 19`, AND exhibits an explicit minimal
     counterexample (`[(3, 1)]`, `A = 1 < 3`, `R = 2`) where `∑ w_k d_k^19 ≤ A * R^19` (`3 ≤ 524288`)
     holds while `∑ w_k d_k^1 ≤ A * R^1` (`3 ≤ 2`) fails.
  3. `v26_truncation_tail_and_schedule_thresholds_sound`:
     Constructively verifies Astra's exact adaptive degree schedule (`z ≤ 5 → 4`, `z ≤ 107 → 8`,
     `z ≤ 372 → 12`, `z ≤ 557 → 14`, `558+ → 18`, plus `z ≤ 1003` at `m = 18`) satisfies
     `2^38 * (m + 2) * z^(m + 1) ≤ (m - 2) * 512^(m + 1) * (m + 1)!` (exact ceiling `≤ 1`, so
     `E_m ≤ 29`) across all `z ≤ 557`, AND strictly exceeds `1` at every boundary successor
     `z = 6, 108, 373, 558` (and `1004` for `m = 18`).
  4. `v26_compact_relative_10pct_algebraic_equivalence`:
     Exact integer polynomial identity and `↔` equivalence over `ℤ` for arbitrary vector dimension `n`:
     `∑_i (99 N_i - 12800 D z_i)^2 - (1280 D)^2 ∑_i z_i^2 = 99 * (100 ∑_i (N_i - 128 D z_i)^2 - ∑_i N_i^2)`,
     hence `100 ∑_i (N_i - 128 D z_i)^2 ≤ ∑_i N_i^2 ↔ ∑_i (99 N_i - 12800 D z_i)^2 ≤ (1280 D)^2 ∑_i z_i^2`.
  5. `v26_compact_gate_endpoint_convexity_sound`:
     Constructively proves that for `0 < Dmin ≤ D ≤ Dmax` and `L_i ≤ N_i ≤ H_i` across arbitrary
     dimension `n`, if the compact predicate holds at both denominator endpoints `Dmin` and `Dmax`
     using `farCoord D L_i H_i z_i = max(99 H_i - 12800 D z_i, 12800 D z_i - 99 L_i)`, then both the
     compact inequality and `100 ∑_i (N_i - 128 D z_i)^2 ≤ ∑_i N_i^2` hold at EVERY `(D, N)` in the joint box.
  6. `v26_zero_target_and_tiny_bf16_exclusion_sound`:
     Proves exact-zero soundness (`0 < D` and `N = 0` implies ONLY `z = 0` satisfies the 10% gate)
     AND proves Astra's all-axis tiny-target BF16 exclusion (`0 < Dmin ≤ D`, some coordinate interval
     excludes `0`, `∑_i max(-L_i, H_i) ≤ U`, and `11 * 2^126 * U < 10 * Dmin` refutes
     `100 ∑_i (2^126 N_i - D Z_i)^2 ≤ 2^252 ∑_i N_i^2` for EVERY integer BF16 lattice vector `Z ∈ ℤ^n`,
     both `Z = 0` and nonzero `‖z‖_2 ≥ 2^-133`).
  7. `v26_factor_restoration_and_anchor_shift_enclosure`:
     Proves Astra's 2-branch fixed-sign outward interval product `v26Pair` and `e`-step iterated
     `(1 - X)^e` restoration (across both `1 - X ≤ 0` for `q > 0` and `1 - X ≥ 0` for `q < 0`)
     composed with initial outward bit-shift and anchor multiplication `X^h` preserve interval
     ordering and exact cross-multiplied containment.
  8. `v26_hybrid_signed_refinement_box_sound`:
     Proves `hybrid(raw, d, s)` soundness: retaining any valid wider denominator enclosure
     `[D_lo, D_hi]` at scale `u * S_raw` while rescaling a tighter signed numerator enclosure
     `[N'_lo, N'_hi]` from `S_raw` by `u > 0` preserves exact common-scale joint containment and
     certifies true relative error `100 ∑_i (N_true_i - 128 D_true z_i)^2 ≤ ∑_i N_true_i^2`.
  9. `v26_nonpositive_denominator_breaks_gate_witness`:
     Constructive trust-boundary witness demonstrating three failure modes if `0 < Dmin` is omitted:
     false acceptance of nonzero `z ≠ 0` on `N = 0` at `Dmin = Dmax = 0`; interior zero-denominator
     pole `D = 0 ∈ [-1, 1]` despite passing both endpoints `±1`; and loss of sign equivalence
     between the squared compact gate and the unsquared Lorentz cone `‖99N - 12800Dz‖ ≤ 1280D‖z‖`
     when `D < 0`.
  10. `v27_causal_nearmiss_deg18_futility_sound`:
      Formalizes Neon's v2.7 causal near-miss futility theorem: if a degree-`m` box encloses the
      degree-18 box with endpoint tightening bounds `Δ_D ≥ 0` and `Δ_i ≥ 0`, and the optimistic
      tightened residual exceeds the gate RHS (either for a candidate proposal `z` or universally
      via coordinate width gap across all `‖z'‖_2^2 ≤ ZmaxSq`), then no degree-18 retry can certify.

Standing Policy:
  - Strictly `Init`-only (zero Mathlib).
  - Strictly constructive (`ZERO Classical.choice`, `ZERO sorryAx`, `ZERO native_decide`).
  - Zero warnings under `-DwarningAsError=true` and `relaxedAutoImplicit = false`.
-/

namespace LanternV26AdaptiveMoments

-- ============================================================================
-- 0. Basic Constructive Integer & Natural Primitives (`0 Classical.choice`)
-- ============================================================================

def absZ (x : Int) : Int := if 0 ≤ x then x else -x
def maxZ (a b : Int) : Int := if a ≤ b then b else a

/-- Outward floor division toward `-∞` for `Q > 0` (matching Python `a // Q` and `a >> 128`). -/
def divFloor (a Q : Int) : Int := a / Q

/-- Outward ceiling division toward `+∞` for `Q > 0` (matching Python `-((-b) // Q)`). -/
def divCeil (b Q : Int) : Int := -((-b) / Q)

private theorem sq_nonneg_z (x : Int) : 0 ≤ x * x := by
  by_cases h : 0 ≤ x
  · exact Int.mul_nonneg h h
  · have hn : 0 ≤ -x := by omega
    rw [← Int.neg_mul_neg]
    exact Int.mul_nonneg hn hn

private theorem absZ_nonneg (x : Int) : 0 ≤ absZ x := by
  unfold absZ
  by_cases h : 0 ≤ x <;> simp only [h, ↓reduceIte] <;> omega

private theorem absZ_sq (x : Int) : absZ x * absZ x = x * x := by
  unfold absZ
  by_cases h : 0 ≤ x <;> simp only [h, ↓reduceIte]
  exact Int.neg_mul_neg x x

private theorem le_maxZ_left (a b : Int) : a ≤ maxZ a b := by
  unfold maxZ
  by_cases h : a ≤ b <;> simp only [h, ↓reduceIte] <;> omega

private theorem le_maxZ_right (a b : Int) : b ≤ maxZ a b := by
  unfold maxZ
  by_cases h : a ≤ b <;> simp only [h, ↓reduceIte] <;> omega

private theorem sq_mono_nonneg_z {a b : Int} (ha : 0 ≤ a) (hab : a ≤ b) : a * a ≤ b * b := by
  have hb : 0 ≤ b := Int.le_trans ha hab
  have h1 : a * a ≤ a * b := Int.mul_le_mul_of_nonneg_left hab ha
  have h2 : a * b ≤ b * b := Int.mul_le_mul_of_nonneg_right hab hb
  exact Int.le_trans h1 h2

private theorem mul_bound_absZ (d z : Int) (hd : 0 ≤ d) : -(d * absZ z) ≤ d * z ∧ d * z ≤ d * absZ z := by
  unfold absZ
  by_cases hz : 0 ≤ z <;> simp only [hz, ↓reduceIte]
  · have hdz : 0 ≤ d * z := Int.mul_nonneg hd hz
    exact ⟨by omega, Int.le_refl _⟩
  · have hnz : 0 ≤ -z := by omega
    have hdnz : 0 ≤ d * (-z) := Int.mul_nonneg hd hnz
    have heq : d * (-z) = -(d * z) := Int.mul_neg d z
    exact ⟨by omega, by omega⟩

-- ============================================================================
-- 1. Discrete Hölder / Power-Mean Transfer (`1 ≤ p ≤ 19`) over `ℕ`
-- ============================================================================

/-- Sum of nonnegative integer weights `∑ w_k`. -/
def sumWeights : List (Nat × Nat) → Nat
  | [] => 0
  | (w, _) :: tl => w + sumWeights tl

/-- Weighted `p`-th moment `∑ w_k * d_k^p` over `ℕ`. -/
def weightedMoment (p : Nat) : List (Nat × Nat) → Nat
  | [] => 0
  | (w, d) :: tl => w * (d ^ p) + weightedMoment p tl

private theorem weightedMoment_zero_eq_sumWeights (pts : List (Nat × Nat)) :
    weightedMoment 0 pts = sumWeights pts := by
  induction pts with
  | nil => rfl
  | cons hd tl ih =>
    cases hd with
    | mk w d =>
      simp only [weightedMoment, sumWeights, Nat.pow_zero, Nat.mul_one, ih]

private theorem two_mul_le_sq_add_sq_le_nat (a b : Nat) (h : a ≤ b) : 2 * a * b ≤ a * a + b * b := by
  let d := b - a
  have hb : b = a + d := (Nat.add_sub_of_le h).symm
  rw [hb]
  have hL : 2 * a * (a + d) = 2 * (a * a) + 2 * (a * d) := by
    rw [Nat.mul_assoc, Nat.mul_add, Nat.mul_add]
  have hR : (a + d) * (a + d) = a * a + 2 * (a * d) + d * d := by
    rw [Nat.add_mul, Nat.mul_add, Nat.mul_add, Nat.mul_comm d a, Nat.two_mul]
    omega
  rw [hL, hR]
  omega

private theorem two_mul_le_sq_add_sq_nat (a b : Nat) : 2 * a * b ≤ a * a + b * b := by
  cases Nat.le_total a b with
  | inl h => exact two_mul_le_sq_add_sq_le_nat a b h
  | inr h =>
    have hba := two_mul_le_sq_add_sq_le_nat b a h
    have hc : 2 * b * a = 2 * a * b := by ac_rfl
    omega

private theorem moment_cross_bound (d r : Nat) (pts : List (Nat × Nat)) :
    2 * (d ^ (r + 1)) * weightedMoment (r + 1) pts ≤
      (d ^ r) * weightedMoment (r + 2) pts + (d ^ (r + 2)) * weightedMoment r pts := by
  induction pts with
  | nil => simp [weightedMoment]
  | cons hd tl ih =>
    cases hd with
    | mk w' d' =>
      simp only [weightedMoment]
      have hbasic : 2 * d * d' ≤ d' * d' + d * d := by
        have h0 := two_mul_le_sq_add_sq_nat d d'
        omega
      have hterm : 2 * (d ^ (r + 1)) * (w' * (d' ^ (r + 1))) ≤
          (d ^ r) * (w' * (d' ^ (r + 2))) + (d ^ (r + 2)) * (w' * (d' ^ r)) := by
        have hscale := Nat.mul_le_mul_left (w' * (d ^ r) * (d' ^ r)) hbasic
        have hL : w' * (d ^ r) * (d' ^ r) * (2 * d * d') =
            2 * (d ^ (r + 1)) * (w' * (d' ^ (r + 1))) := by
          simp only [Nat.pow_succ]
          ac_rfl
        have hR : w' * (d ^ r) * (d' ^ r) * (d' * d' + d * d) =
            (d ^ r) * (w' * (d' ^ (r + 2))) + (d ^ (r + 2)) * (w' * (d' ^ r)) := by
          rw [Nat.mul_add]
          have hR1 : w' * (d ^ r) * (d' ^ r) * (d' * d') = (d ^ r) * (w' * (d' ^ (r + 2))) := by
            have hp : d' ^ (r + 2) = (d' ^ r) * d' * d' := by
              rw [Nat.pow_add, Nat.pow_two, Nat.mul_assoc]
            rw [hp]
            ac_rfl
          have hR2 : w' * (d ^ r) * (d' ^ r) * (d * d) = (d ^ (r + 2)) * (w' * (d' ^ r)) := by
            have hp : d ^ (r + 2) = (d ^ r) * d * d := by
              rw [Nat.pow_add, Nat.pow_two, Nat.mul_assoc]
            rw [hp]
            ac_rfl
          rw [hR1, hR2]
        rw [← hL, ← hR]
        exact hscale
      rw [Nat.mul_add, Nat.mul_add, Nat.mul_add]
      omega

/-- Adjacent log-convexity of moments `M_{r+1}^2 ≤ M_r * M_{r+2}` over `ℕ`. -/
private theorem moment_cs_step (r : Nat) (pts : List (Nat × Nat)) :
    (weightedMoment (r + 1) pts) ^ 2 ≤ weightedMoment r pts * weightedMoment (r + 2) pts := by
  induction pts with
  | nil => simp [weightedMoment]
  | cons hd tl ih =>
    cases hd with
    | mk w d =>
      simp only [weightedMoment]
      have hcross := Nat.mul_le_mul_left w (moment_cross_bound d r tl)
      have hL : (w * (d ^ (r + 1)) + weightedMoment (r + 1) tl) ^ 2 =
          (w * w) * (d ^ (2 * r + 2)) +
          w * (2 * (d ^ (r + 1)) * weightedMoment (r + 1) tl) +
          (weightedMoment (r + 1) tl) ^ 2 := by
        rw [Nat.pow_two]
        have hd2 : (d ^ (r + 1)) * (d ^ (r + 1)) = d ^ (2 * r + 2) := by
          rw [← Nat.pow_add]
          congr 1
          omega
        rw [Nat.add_mul, Nat.mul_add, Nat.mul_add]
        have h1 : (w * d ^ (r + 1)) * (w * d ^ (r + 1)) = (w * w) * ((d ^ (r + 1)) * (d ^ (r + 1))) := by
          ac_rfl
        have h2 : (w * d ^ (r + 1)) * weightedMoment (r + 1) tl + weightedMoment (r + 1) tl * (w * d ^ (r + 1)) =
            w * (2 * (d ^ (r + 1)) * weightedMoment (r + 1) tl) := by
          rw [Nat.two_mul, Nat.add_mul, Nat.mul_add]
          ac_rfl
        rw [h1, hd2, ← Nat.pow_two (weightedMoment (r + 1) tl)]
        omega
      have hR : (w * (d ^ r) + weightedMoment r tl) * (w * (d ^ (r + 2)) + weightedMoment (r + 2) tl) =
          (w * w) * (d ^ (2 * r + 2)) +
          w * ((d ^ r) * weightedMoment (r + 2) tl + (d ^ (r + 2)) * weightedMoment r tl) +
          weightedMoment r tl * weightedMoment (r + 2) tl := by
        have hd2 : (d ^ r) * (d ^ (r + 2)) = d ^ (2 * r + 2) := by
          rw [← Nat.pow_add]
          congr 1
          omega
        rw [Nat.add_mul, Nat.mul_add, Nat.mul_add]
        have h1 : (w * d ^ r) * (w * d ^ (r + 2)) = (w * w) * ((d ^ r) * (d ^ (r + 2))) := by
          ac_rfl
        have h2 : (w * d ^ r) * weightedMoment (r + 2) tl + weightedMoment r tl * (w * d ^ (r + 2)) =
            w * ((d ^ r) * weightedMoment (r + 2) tl + (d ^ (r + 2)) * weightedMoment r tl) := by
          rw [Nat.mul_add]
          ac_rfl
        rw [h1, hd2]
        omega
      rw [hL, hR]
      omega

private theorem pow_mono_base_nat {a b : Nat} (h : a ≤ b) : ∀ k : Nat, a ^ k ≤ b ^ k
  | 0 => Nat.le_refl 1
  | k + 1 => by
    simp only [Nat.pow_succ]
    exact Nat.mul_le_mul (pow_mono_base_nat h k) h

private theorem pow_strict_mono_nat {a b : Nat} (h : a < b) : ∀ k : Nat, 1 ≤ k → a ^ k < b ^ k
  | 0, hk => absurd hk (by omega)
  | 1, _ => by simpa using h
  | k + 2, _ => by
    have ih := pow_strict_mono_nat h (k + 1) (by omega)
    have hb_pos : 0 < b := Nat.lt_of_le_of_lt (Nat.zero_le a) h
    have h1 : a ^ (k + 1) * a ≤ a ^ (k + 1) * b := Nat.mul_le_mul_left _ (Nat.le_of_lt h)
    have h2 : a ^ (k + 1) * b < b ^ (k + 1) * b := Nat.mul_lt_mul_of_pos_right ih hb_pos
    simpa only [Nat.pow_succ] using Nat.lt_of_le_of_lt h1 h2

private theorem le_of_pow_le_pow_nat {n a b : Nat} (hn : 1 ≤ n) (h : a ^ n ≤ b ^ n) : a ≤ b := by
  cases Nat.lt_or_ge b a with
  | inl hlt =>
    have hpow := pow_strict_mono_nat hlt n hn
    omega
  | inr hge => exact hge

/-- General constructive discrete Hölder inequality over `ℕ` for all degrees `n ≥ 1` and `1 ≤ p ≤ n`. -/
private theorem discrete_holder_general :
    ∀ (n : Nat), 1 ≤ n → ∀ (pts : List (Nat × Nat)) (p : Nat), 1 ≤ p → p ≤ n →
      (weightedMoment p pts) ^ n ≤ (sumWeights pts) ^ (n - p) * (weightedMoment n pts) ^ p
  | 0, hn, _, _, _, _ => absurd hn (by omega)
  | 1, _, pts, p, hp1, hpn => by
    have hp : p = 1 := by omega
    subst hp
    simp
  | n + 1, _, pts, p, hp1, hpn1 => by
    cases Nat.eq_zero_or_pos n with
    | inl hn0 =>
      subst hn0
      have hp : p = 1 := by omega
      subst hp
      simp
    | inr hnpos =>
      have hn1 : 1 ≤ n := hnpos
      by_cases hpeq : p = n + 1
      · subst hpeq
        simp
      · have hple_n : p ≤ n := by omega
        -- Step A: prove M_n^(n + 1) ≤ M_0 * M_{n + 1}^n
        have htop : (weightedMoment n pts) ^ (n + 1) ≤
            (sumWeights pts) * (weightedMoment (n + 1) pts) ^ n := by
          cases Nat.eq_zero_or_pos (weightedMoment n pts) with
          | inl hMn0 =>
            rw [hMn0]
            simp [Nat.pow_succ]
          | inr hMn_pos =>
            have hcs := moment_cs_step (n - 1) pts
            have hr1 : n - 1 + 1 = n := by omega
            have hr2 : n - 1 + 2 = n + 1 := by omega
            rw [hr1, hr2] at hcs
            have hcs_n := pow_mono_base_nat hcs n
            -- (M_n^2)^n ≤ (M_{n-1} * M_{n+1})^n = M_{n-1}^n * M_{n+1}^n
            have hpow_lhs : ((weightedMoment n pts) ^ 2) ^ n =
                (weightedMoment n pts) ^ (n + 1) * (weightedMoment n pts) ^ (n - 1) := by
              rw [← Nat.pow_mul, ← Nat.pow_add]
              congr 1
              omega
            have hpow_rhs : (weightedMoment (n - 1) pts * weightedMoment (n + 1) pts) ^ n =
                (weightedMoment (n - 1) pts) ^ n * (weightedMoment (n + 1) pts) ^ n :=
              Nat.mul_pow _ _ n
            rw [hpow_lhs, hpow_rhs] at hcs_n
            -- Bound M_{n-1}^n ≤ M_0 * M_n^(n-1) (both n = 1 and n ≥ 2!)
            have hprev : (weightedMoment (n - 1) pts) ^ n ≤
                (sumWeights pts) * (weightedMoment n pts) ^ (n - 1) := by
              by_cases hn_eq1 : n = 1
              · subst hn_eq1
                simp [weightedMoment_zero_eq_sumWeights]
              · have hnm1_ge1 : 1 ≤ n - 1 := by omega
                have hnm1_le : n - 1 ≤ n := by omega
                have ih_prev := discrete_holder_general n hn1 pts (n - 1) hnm1_ge1 hnm1_le
                have hsub : n - (n - 1) = 1 := by omega
                rw [hsub, Nat.pow_one] at ih_prev
                exact ih_prev
            have hchain : (weightedMoment n pts) ^ (n + 1) * (weightedMoment n pts) ^ (n - 1) ≤
                ((sumWeights pts) * (weightedMoment (n + 1) pts) ^ n) *
                  (weightedMoment n pts) ^ (n - 1) := by
              calc (weightedMoment n pts) ^ (n + 1) * (weightedMoment n pts) ^ (n - 1)
                _ ≤ (weightedMoment (n - 1) pts) ^ n * (weightedMoment (n + 1) pts) ^ n := hcs_n
                _ ≤ ((sumWeights pts) * (weightedMoment n pts) ^ (n - 1)) *
                      (weightedMoment (n + 1) pts) ^ n :=
                    Nat.mul_le_mul_right _ hprev
                _ = ((sumWeights pts) * (weightedMoment (n + 1) pts) ^ n) *
                      (weightedMoment n pts) ^ (n - 1) := by ac_rfl
            have hfactor_pos : 0 < (weightedMoment n pts) ^ (n - 1) := by
              have h1 := pow_mono_base_nat (a := 1) (b := weightedMoment n pts) hMn_pos (n - 1)
              rw [Nat.one_pow] at h1
              omega
            exact Nat.le_of_mul_le_mul_right hchain hfactor_pos
        -- Step B: lift IH at p to power (n + 1) and substitute htop^p, then cancel outer power n
        have ih_p := discrete_holder_general n hn1 pts p hp1 hple_n
        have ih_pow := pow_mono_base_nat ih_p (n + 1)
        have htop_pow := pow_mono_base_nat htop p
        have hcombined : ((weightedMoment p pts) ^ (n + 1)) ^ n ≤
            ((sumWeights pts) ^ (n + 1 - p) * (weightedMoment (n + 1) pts) ^ p) ^ n := by
          have hL : ((weightedMoment p pts) ^ n) ^ (n + 1) = ((weightedMoment p pts) ^ (n + 1)) ^ n := by
            rw [← Nat.pow_mul, ← Nat.pow_mul, Nat.mul_comm]
          have hM1 : ((sumWeights pts) ^ (n - p) * (weightedMoment n pts) ^ p) ^ (n + 1) =
              (sumWeights pts) ^ ((n - p) * (n + 1)) * ((weightedMoment n pts) ^ (n + 1)) ^ p := by
            rw [Nat.mul_pow, ← Nat.pow_mul, ← Nat.pow_mul, ← Nat.pow_mul]
            congr 2
            exact Nat.mul_comm p (n + 1)
          have hM2 : (sumWeights pts) ^ ((n - p) * (n + 1)) *
              ((sumWeights pts) * (weightedMoment (n + 1) pts) ^ n) ^ p =
              ((sumWeights pts) ^ (n + 1 - p) * (weightedMoment (n + 1) pts) ^ p) ^ n := by
            rw [Nat.mul_pow, Nat.mul_pow, ← Nat.pow_mul, ← Nat.pow_mul, ← Nat.pow_mul]
            rw [← Nat.mul_assoc, ← Nat.pow_add]
            have hexp1 : (n - p) * (n + 1) + p = (n + 1 - p) * n := by
              have h1 : n - p + 1 = n + 1 - p := by omega
              calc (n - p) * (n + 1) + p
                _ = (n - p) * n + (n - p) + p := by rw [Nat.mul_add, Nat.mul_one]
                _ = (n - p) * n + n := by omega
                _ = (n - p + 1) * n := by rw [Nat.add_mul, Nat.one_mul]
                _ = (n + 1 - p) * n := by rw [h1]
            have hexp2 : n * p = p * n := Nat.mul_comm n p
            rw [hexp1, hexp2]
          rw [← hL]
          calc ((weightedMoment p pts) ^ n) ^ (n + 1)
            _ ≤ ((sumWeights pts) ^ (n - p) * (weightedMoment n pts) ^ p) ^ (n + 1) := ih_pow
            _ = (sumWeights pts) ^ ((n - p) * (n + 1)) * ((weightedMoment n pts) ^ (n + 1)) ^ p := hM1
            _ ≤ (sumWeights pts) ^ ((n - p) * (n + 1)) *
                  ((sumWeights pts) * (weightedMoment (n + 1) pts) ^ n) ^ p :=
                Nat.mul_le_mul_left _ htop_pow
            _ = ((sumWeights pts) ^ (n + 1 - p) * (weightedMoment (n + 1) pts) ^ p) ^ n := hM2
        exact le_of_pow_le_pow_nat hn1 hcombined

/-- **Flagship 1 (`discrete_holder_power_mean_transfer_19`)**:
    Exact constructive integer discrete Hölder and power-mean transfer over `ℕ`:
    for nonnegative weights and displacements `pts` with `sumWeights pts ≤ A`,
    every `1 ≤ p ≤ 19`, and `weightedMoment 19 pts ≤ A * R^19`, both
    `(weightedMoment p pts)^19 ≤ A^(19 - p) * (weightedMoment 19 pts)^p` AND
    `weightedMoment p pts ≤ A * R^p` hold (with zero reals and zero `Classical.choice`). -/
theorem discrete_holder_power_mean_transfer_19
    (pts : List (Nat × Nat)) (A R p : Nat)
    (hA : sumWeights pts ≤ A)
    (hp_lo : 1 ≤ p) (hp_hi : p ≤ 19)
    (h19 : weightedMoment 19 pts ≤ A * R ^ 19) :
    (weightedMoment p pts) ^ 19 ≤ A ^ (19 - p) * (weightedMoment 19 pts) ^ p ∧
    weightedMoment p pts ≤ A * R ^ p := by
  have hholder0 := discrete_holder_general 19 (by omega) pts p hp_lo hp_hi
  have hApow : (sumWeights pts) ^ (19 - p) ≤ A ^ (19 - p) := pow_mono_base_nat hA (19 - p)
  have hholder : (weightedMoment p pts) ^ 19 ≤ A ^ (19 - p) * (weightedMoment 19 pts) ^ p :=
    Nat.le_trans hholder0 (Nat.mul_le_mul_right _ hApow)
  have h19pow : (weightedMoment 19 pts) ^ p ≤ (A * R ^ 19) ^ p := pow_mono_base_nat h19 p
  have hrhs_eq : A ^ (19 - p) * (A * R ^ 19) ^ p = (A * R ^ p) ^ 19 := by
    rw [Nat.mul_pow, Nat.mul_pow, ← Nat.mul_assoc, ← Nat.pow_add, ← Nat.pow_mul, ← Nat.pow_mul]
    have hsum : 19 - p + p = 19 := by omega
    rw [hsum, Nat.mul_comm 19 p]
  have hpow19 : (weightedMoment p pts) ^ 19 ≤ (A * R ^ p) ^ 19 := by
    calc (weightedMoment p pts) ^ 19
      _ ≤ A ^ (19 - p) * (weightedMoment 19 pts) ^ p := hholder
      _ ≤ A ^ (19 - p) * (A * R ^ 19) ^ p := Nat.mul_le_mul_left _ h19pow
      _ = (A * R ^ p) ^ 19 := hrhs_eq
  exact ⟨hholder, le_of_pow_le_pow_nat (n := 19) (by omega) hpow19⟩

/-- **Flagship 2 (`power_mean_slack_mass_and_missing_A_counterexample`)**:
    Proves slack mass `A_tight ≤ A_slack` (including explicit zero-displacement slack mass
    `(A_slack - sumWeights pts, 0)`) preserves exact moment values for `1 ≤ p` and preserves
    the power-mean transfer across `1 ≤ p ≤ 19`, AND exhibits an explicit counterexample
    `[(3, 1)]` with `A = 1 < sumWeights [(3, 1)] = 3` and `R = 2` where the `19`-th moment bound
    holds (`3 ≤ 524288`) while the `1`-st moment transfer fails (`¬ (3 ≤ 2)`). -/
theorem power_mean_slack_mass_and_missing_A_counterexample
    (pts : List (Nat × Nat)) (A_tight A_slack R p : Nat)
    (h_tight : sumWeights pts ≤ A_tight)
    (h_slack : A_tight ≤ A_slack)
    (hp_lo : 1 ≤ p) (hp_hi : p ≤ 19)
    (h19_tight : weightedMoment 19 pts ≤ A_tight * R ^ 19) :
    let slackPt := (A_slack - sumWeights pts, 0)
    sumWeights (slackPt :: pts) = A_slack ∧
    weightedMoment p (slackPt :: pts) = weightedMoment p pts ∧
    weightedMoment p pts ≤ A_slack * R ^ p ∧
    (A_slack > 0 → True) ∧
    (1 < sumWeights [(3, 1)] ∧
     weightedMoment 19 [(3, 1)] ≤ 1 * 2 ^ 19 ∧
     ¬ (weightedMoment 1 [(3, 1)] ≤ 1 * 2 ^ 1)) := by
  have hsum_le : sumWeights pts ≤ A_slack := Nat.le_trans h_tight h_slack
  have hpad_w : sumWeights ((A_slack - sumWeights pts, 0) :: pts) = A_slack := by
    simp only [sumWeights]
    omega
  have hpad_m : weightedMoment p ((A_slack - sumWeights pts, 0) :: pts) = weightedMoment p pts := by
    cases p with
    | zero => omega
    | succ p' =>
      simp [weightedMoment, Nat.pow_succ]
  have h19_slack : weightedMoment 19 pts ≤ A_slack * R ^ 19 :=
    Nat.le_trans h19_tight (Nat.mul_le_mul_right _ h_slack)
  have htrans := (discrete_holder_power_mean_transfer_19 pts A_slack R p hsum_le hp_lo hp_hi h19_slack).2
  refine ⟨hpad_w, hpad_m, htrans, fun _ => trivial, ?_, ?_, ?_⟩
  · decide
  · decide
  · decide

-- ============================================================================
-- 2. Astra v2.6 Truncation-Tail Schedule & Exact Boundary Cutoffs (`z ∈ 1..2048`)
-- ============================================================================

/-- Factorial over `ℕ`. -/
def natFact : Nat → Nat
  | 0 => 1
  | k + 1 => (k + 1) * natFact k

/-- Astra v2.6 adaptive degree policy (`kernel26.py` `narrow`). -/
def v26SelectDegree (z : Nat) : Nat :=
  if z ≤ 5 then 4
  else if z ≤ 107 then 8
  else if z ≤ 372 then 12
  else if z ≤ 557 then 14
  else 18

/-- Cleared-denominator condition for `ceil(2^38 * (m + 2) * z^(m + 1) / ((m - 2) * 512^(m + 1) * (m + 1)!)) ≤ 1`. -/
abbrev tailCeilLeOne (z m : Nat) : Prop :=
  2 ^ 38 * (m + 2) * z ^ (m + 1) ≤ (m - 2) * 512 ^ (m + 1) * natFact (m + 1)

private theorem tailCeilLeOne_mono {z₁ z₂ m : Nat} (hz : z₁ ≤ z₂) (h2 : tailCeilLeOne z₂ m) :
    tailCeilLeOne z₁ m := by
  have hpow : z₁ ^ (m + 1) ≤ z₂ ^ (m + 1) := pow_mono_base_nat hz (m + 1)
  exact Nat.le_trans (Nat.mul_le_mul_left _ hpow) h2

private theorem cutoff_m4_ok : tailCeilLeOne 5 4 := by decide
private theorem cutoff_m8_ok : tailCeilLeOne 107 8 := by decide
private theorem cutoff_m12_ok : tailCeilLeOne 372 12 := by decide
private theorem cutoff_m14_ok : tailCeilLeOne 557 14 := by decide
private theorem cutoff_m18_ok : tailCeilLeOne 1003 18 := by decide

private theorem cutoff_m4_succ_gt :
    (4 - 2) * 512 ^ (4 + 1) * natFact (4 + 1) < 2 ^ 38 * (4 + 2) * 6 ^ (4 + 1) := by decide
private theorem cutoff_m8_succ_gt :
    (8 - 2) * 512 ^ (8 + 1) * natFact (8 + 1) < 2 ^ 38 * (8 + 2) * 108 ^ (8 + 1) := by decide
private theorem cutoff_m12_succ_gt :
    (12 - 2) * 512 ^ (12 + 1) * natFact (12 + 1) < 2 ^ 38 * (12 + 2) * 373 ^ (12 + 1) := by decide
private theorem cutoff_m14_succ_gt :
    (14 - 2) * 512 ^ (14 + 1) * natFact (14 + 1) < 2 ^ 38 * (14 + 2) * 558 ^ (14 + 1) := by decide
private theorem cutoff_m18_succ_gt :
    (18 - 2) * 512 ^ (18 + 1) * natFact (18 + 1) < 2 ^ 38 * (18 + 2) * 1004 ^ (18 + 1) := by decide

/-- **Flagship 3 (`v26_truncation_tail_and_schedule_thresholds_sound`)**:
    Constructively verifies that Astra's adaptive threshold schedule (`z ≤ 5 → 4`, `z ≤ 107 → 8`,
    `z ≤ 372 → 12`, `z ≤ 557 → 14`) selects `m < 18` with exact tail ceiling `≤ 1` (`E_m ≤ 29`)
    for EVERY `z ≤ 557` (plus `z ≤ 1003` at `m = 18`), AND strictly exceeds `1` at every boundary
    successor `z = 6` (`m = 4`), `z = 108` (`m = 8`), `z = 373` (`m = 12`), `z = 558` (`m = 14`),
    and `z = 1004` (`m = 18`). -/
theorem v26_truncation_tail_and_schedule_thresholds_sound (z : Nat) :
    (z ≤ 557 → v26SelectDegree z < 18 ∧ tailCeilLeOne z (v26SelectDegree z)) ∧
    (z ≤ 1003 → tailCeilLeOne z 18) ∧
    (¬ tailCeilLeOne 6 4 ∧
     ¬ tailCeilLeOne 108 8 ∧
     ¬ tailCeilLeOne 373 12 ∧
     ¬ tailCeilLeOne 558 14 ∧
     ¬ tailCeilLeOne 1004 18) := by
  refine ⟨?_, ?_, ?_⟩
  · intro hz557
    unfold v26SelectDegree
    by_cases h5 : z ≤ 5
    · simp only [h5, ↓reduceIte]
      exact ⟨by omega, tailCeilLeOne_mono h5 cutoff_m4_ok⟩
    · simp only [h5, ↓reduceIte]
      by_cases h107 : z ≤ 107
      · simp only [h107, ↓reduceIte]
        exact ⟨by omega, tailCeilLeOne_mono h107 cutoff_m8_ok⟩
      · simp only [h107, ↓reduceIte]
        by_cases h372 : z ≤ 372
        · simp only [h372, ↓reduceIte]
          exact ⟨by omega, tailCeilLeOne_mono h372 cutoff_m12_ok⟩
        · simp only [h372, ↓reduceIte, hz557]
          exact ⟨by omega, tailCeilLeOne_mono hz557 cutoff_m14_ok⟩
  · intro hz1003
    exact tailCeilLeOne_mono hz1003 cutoff_m18_ok
  · refine ⟨?_, ?_, ?_, ?_, ?_⟩
    · have h := cutoff_m4_succ_gt; unfold tailCeilLeOne; omega
    · have h := cutoff_m8_succ_gt; unfold tailCeilLeOne; omega
    · have h := cutoff_m12_succ_gt; unfold tailCeilLeOne; omega
    · have h := cutoff_m14_succ_gt; unfold tailCeilLeOne; omega
    · have h := cutoff_m18_succ_gt; unfold tailCeilLeOne; omega

-- ============================================================================
-- 3. Compact 10% Gate Equivalence & Endpoint Convexity over Arbitrary Dimension
-- ============================================================================

/-- Original cleared-denominator squared residual `∑_i (N_i - 128 * D * z_i)^2` over `(N_i, z_i)` pairs. -/
def origErrSq128 (D : Int) : List (Int × Int) → Int
  | [] => 0
  | (N, z) :: tl => (N - 128 * D * z) * (N - 128 * D * z) + origErrSq128 D tl

/-- Original squared signal `∑_i N_i^2`. -/
def origSigSq : List (Int × Int) → Int
  | [] => 0
  | (N, _) :: tl => N * N + origSigSq tl

/-- Compact completed-square residual `∑_i (99 * N_i - 12800 * D * z_i)^2`. -/
def compactResSq (D : Int) : List (Int × Int) → Int
  | [] => 0
  | (N, z) :: tl => (99 * N - 12800 * D * z) * (99 * N - 12800 * D * z) + compactResSq D tl

/-- Squared Euclidean norm of proposal `∑_i z_i^2`. -/
def vecNormSqSecond : List (Int × Int) → Int
  | [] => 0
  | (_, z) :: tl => z * z + vecNormSqSecond tl

/-- Compact gate RHS `(1280 * D)^2 * ∑_i z_i^2`. -/
def compactRhsSq (D : Int) (coords : List (Int × Int)) : Int :=
  (1280 * D) * (1280 * D) * vecNormSqSecond coords

private theorem single_coord_99_identity (D N z : Int) :
    (99 * N - 12800 * D * z) * (99 * N - 12800 * D * z) - (1280 * D) * (1280 * D) * (z * z) =
      99 * (100 * ((N - 128 * D * z) * (N - 128 * D * z)) - N * N) := by
  let P := D * z
  have h12800 : 12800 * D * z = 12800 * P := by dsimp [P]; ac_rfl
  have h128 : 128 * D * z = 128 * P := by dsimp [P]; ac_rfl
  have h1280 : (1280 * D) * (1280 * D) * (z * z) = 1638400 * (P * P) := by
    have ha : (1280 * D) * (1280 * D) * (z * z) = ((1280 : Int) * 1280) * ((D * z) * (D * z)) := by ac_rfl
    have hb : (1280 : Int) * 1280 = 1638400 := by decide
    dsimp [P]; rw [ha, hb]
  rw [h12800, h128, h1280]
  have hL : (99 * N - 12800 * P) * (99 * N - 12800 * P) =
      9801 * (N * N) - 2534400 * (N * P) + 163840000 * (P * P) := by
    rw [Int.sub_mul, Int.mul_sub, Int.mul_sub]
    have h1 : (99 * N) * (99 * N) = 9801 * (N * N) := by ac_rfl
    have h2 : (99 * N) * (12800 * P) = 1267200 * (N * P) := by ac_rfl
    have h3 : (12800 * P) * (99 * N) = 1267200 * (N * P) := by ac_rfl
    have h4 : (12800 * P) * (12800 * P) = 163840000 * (P * P) := by ac_rfl
    rw [h1, h2, h3, h4]
    omega
  have hR : (N - 128 * P) * (N - 128 * P) = N * N - 256 * (N * P) + 16384 * (P * P) := by
    rw [Int.sub_mul, Int.mul_sub, Int.mul_sub]
    have h1 : N * (128 * P) = 128 * (N * P) := by ac_rfl
    have h2 : (128 * P) * N = 128 * (N * P) := by ac_rfl
    have h3 : (128 * P) * (128 * P) = 16384 * (P * P) := by ac_rfl
    rw [h1, h2, h3]
    omega
  rw [hL, hR]
  omega

/-- **Flagship 4 (`v26_compact_relative_10pct_algebraic_equivalence`)**:
    Exact integer algebraic identity and `↔` equivalence for arbitrary vector dimension `coords.length`:
    `compactResSq D coords - compactRhsSq D coords = 99 * (100 * origErrSq128 D coords - origSigSq coords)`,
    and therefore `100 * origErrSq128 D coords ≤ origSigSq coords ↔ compactResSq D coords ≤ compactRhsSq D coords`. -/
theorem v26_compact_relative_10pct_algebraic_equivalence
    (D : Int) (coords : List (Int × Int)) :
    compactResSq D coords - compactRhsSq D coords =
      99 * (100 * origErrSq128 D coords - origSigSq coords) ∧
    (100 * origErrSq128 D coords ≤ origSigSq coords ↔
      compactResSq D coords ≤ compactRhsSq D coords) := by
  have hid : compactResSq D coords - compactRhsSq D coords =
      99 * (100 * origErrSq128 D coords - origSigSq coords) := by
    induction coords with
    | nil => simp [compactResSq, compactRhsSq, vecNormSqSecond, origErrSq128, origSigSq]
    | cons hd tl ih =>
      cases hd with
      | mk N z =>
        simp only [compactResSq, compactRhsSq, vecNormSqSecond, origErrSq128, origSigSq] at ih ⊢
        have h1 := single_coord_99_identity D N z
        rw [Int.mul_add]
        omega
  refine ⟨hid, ?_⟩
  constructor <;> intro h <;> omega

/-- Coordinate endpoint maximum `far_i(D) = max(99 * H_i - 12800 * D * z_i, 12800 * D * z_i - 99 * L_i)`
    matching `kernel26.py` `compact()` (`max(h - p, p - l)`). -/
def farCoord (D L H z : Int) : Int :=
  maxZ (99 * H - 12800 * D * z) (12800 * D * z - 99 * L)

/-- Sum of squared farthest coordinate residuals over `(L_i, H_i, N_i, z_i)` tuples. -/
def compactEndpointResSq (D : Int) : List (Int × Int × Int × Int) → Int
  | [] => 0
  | (L, H, _, z) :: tl =>
    let t := farCoord D L H z
    t * t + compactEndpointResSq D tl

/-- Extract interior `(N_i, z_i)` pairs from `(L_i, H_i, N_i, z_i)` box coordinates. -/
def boxInteriorCoords : List (Int × Int × Int × Int) → List (Int × Int)
  | [] => []
  | (_, _, N, z) :: tl => (N, z) :: boxInteriorCoords tl

/-- Coordinatewise containment predicate `∀ (L, H, N, _) ∈ boxCoords, L ≤ N ∧ N ≤ H`. -/
def allCoordsInBox : List (Int × Int × Int × Int) → Prop
  | [] => True
  | (L, H, N, _) :: tl => (L ≤ N ∧ N ≤ H) ∧ allCoordsInBox tl

private theorem farCoord_nonneg_and_dominates (D L H N z : Int) (hLN : L ≤ N) (hNH : N ≤ H) :
    0 ≤ farCoord D L H z ∧
    (99 * N - 12800 * D * z) * (99 * N - 12800 * D * z) ≤ farCoord D L H z * farCoord D L H z := by
  have h1 : 99 * N - 12800 * D * z ≤ farCoord D L H z := by
    have ha : 99 * N - 12800 * D * z ≤ 99 * H - 12800 * D * z := by omega
    exact Int.le_trans ha (le_maxZ_left _ _)
  have h2 : -(99 * N - 12800 * D * z) ≤ farCoord D L H z := by
    have hb : -(99 * N - 12800 * D * z) ≤ 12800 * D * z - 99 * L := by omega
    exact Int.le_trans hb (le_maxZ_right _ _)
  have hfar_nonneg : 0 ≤ farCoord D L H z := by omega
  have habs : absZ (99 * N - 12800 * D * z) ≤ farCoord D L H z := by
    unfold absZ
    by_cases hp : 0 ≤ 99 * N - 12800 * D * z <;> simp only [hp, ↓reduceIte]
    · exact h1
    · exact h2
  have hsq := sq_mono_nonneg_z (absZ_nonneg _) habs
  rw [absZ_sq] at hsq
  exact ⟨hfar_nonneg, hsq⟩

private theorem compactResSq_le_endpointResSq (D : Int) :
    ∀ (bcs : List (Int × Int × Int × Int)),
      (∀ t ∈ bcs, t.1 ≤ t.2.1 ∧ t.2.1 ≤ t.2.2.1 → True) →
      allCoordsInBox bcs →
      compactResSq D (boxInteriorCoords bcs) ≤ compactEndpointResSq D bcs
  | [], _, _ => Int.le_refl 0
  | (L, H, N, z) :: tl, _, ⟨⟨hLN, hNH⟩, htl⟩ => by
    simp only [boxInteriorCoords, compactResSq, compactEndpointResSq]
    have hdom := (farCoord_nonneg_and_dominates D L H N z hLN hNH).2
    have ihtl := compactResSq_le_endpointResSq D tl (fun _ _ _ => trivial) htl
    exact Int.add_le_add hdom ihtl

private theorem origSigSq_nonneg : ∀ (coords : List (Int × Int)), 0 ≤ origSigSq coords
  | [] => Int.le_refl 0
  | (N, _) :: tl => Int.add_nonneg (sq_nonneg_z N) (origSigSq_nonneg tl)

private theorem vecNormSqSecond_nonneg : ∀ (coords : List (Int × Int)), 0 ≤ vecNormSqSecond coords
  | [] => Int.le_refl 0
  | (_, z) :: tl => Int.add_nonneg (sq_nonneg_z z) (vecNormSqSecond_nonneg tl)

private theorem variance_two_pt_z (α β u v : Int) :
    (α + β) * (α * (u * u) + β * (v * v)) - (α * u + β * v) * (α * u + β * v) =
      (α * β) * ((u - v) * (u - v)) := by
  have h1 : (α + β) * (α * (u * u) + β * (v * v)) =
      (α * α) * (u * u) + (α * β) * (v * v) + ((α * β) * (u * u) + (β * β) * (v * v)) := by
    rw [Int.add_mul, Int.mul_add, Int.mul_add]
    have a1 : α * (α * (u * u)) = (α * α) * (u * u) := by ac_rfl
    have a2 : α * (β * (v * v)) = (α * β) * (v * v) := by ac_rfl
    have a3 : β * (α * (u * u)) = (α * β) * (u * u) := by ac_rfl
    have a4 : β * (β * (v * v)) = (β * β) * (v * v) := by ac_rfl
    rw [a1, a2, a3, a4]
  have h2 : (α * u + β * v) * (α * u + β * v) =
      (α * α) * (u * u) + (α * β) * (u * v) + ((α * β) * (u * v) + (β * β) * (v * v)) := by
    rw [Int.add_mul, Int.mul_add, Int.mul_add]
    have b1 : (α * u) * (α * u) = (α * α) * (u * u) := by ac_rfl
    have b2 : (α * u) * (β * v) = (α * β) * (u * v) := by ac_rfl
    have b3 : (β * v) * (α * u) = (α * β) * (u * v) := by ac_rfl
    have b4 : (β * v) * (β * v) = (β * β) * (v * v) := by ac_rfl
    rw [b1, b2, b3, b4]
  have h3 : (α * β) * ((u - v) * (u - v)) =
      (α * β) * (u * u) - (α * β) * (u * v) - ((α * β) * (u * v) - (α * β) * (v * v)) := by
    rw [Int.sub_mul u v, Int.mul_sub u, Int.mul_sub v, Int.mul_comm v u,
      Int.mul_sub (α * β), Int.mul_sub (α * β), Int.mul_sub (α * β)]
  rw [h1, h2, h3]
  omega

private theorem convex_comb_128_z (Dmin D Dmax N z : Int) :
    (Dmax - D) * (N - 128 * Dmin * z) + (D - Dmin) * (N - 128 * Dmax * z) =
      (Dmax - Dmin) * (N - 128 * D * z) := by
  let K := 128 * z
  have e1 : 128 * Dmin * z = Dmin * K := by dsimp [K]; ac_rfl
  have e2 : 128 * Dmax * z = Dmax * K := by dsimp [K]; ac_rfl
  have e3 : 128 * D * z = D * K := by dsimp [K]; ac_rfl
  rw [e1, e2, e3]
  rw [Int.mul_sub, Int.mul_sub, Int.mul_sub]
  rw [Int.sub_mul, Int.sub_mul, Int.sub_mul, Int.sub_mul, Int.sub_mul, Int.sub_mul]
  have c1 : Dmax * (Dmin * K) = (Dmin * Dmax) * K := by ac_rfl
  have c2 : D * (Dmin * K) = (Dmin * D) * K := by ac_rfl
  have c3 : D * (Dmax * K) = (D * Dmax) * K := by ac_rfl
  have c4 : Dmin * (Dmax * K) = (Dmin * Dmax) * K := by ac_rfl
  have c5 : Dmax * (D * K) = (D * Dmax) * K := by ac_rfl
  have c6 : Dmin * (D * K) = (Dmin * D) * K := by ac_rfl
  rw [c1, c2, c3, c4, c5, c6]
  omega

/-- Exact 1D parabola secant inequality over `ℤ` for `F(d) = 100 * origErrSq128 d coords - origSigSq coords`. -/
private theorem err128_convex_secant_le (Dmin D Dmax : Int)
    (hlo : Dmin ≤ D) (hhi : D ≤ Dmax) (coords : List (Int × Int)) :
    let α := Dmax - D
    let β := D - Dmin
    let Δ := Dmax - Dmin
    (Δ * Δ) * (100 * origErrSq128 D coords - origSigSq coords) ≤
      Δ * (α * (100 * origErrSq128 Dmin coords - origSigSq coords) +
           β * (100 * origErrSq128 Dmax coords - origSigSq coords)) := by
  induction coords with
  | nil =>
    dsimp only
    simp only [origErrSq128, origSigSq, Int.mul_zero, Int.sub_zero, Int.add_zero]
    exact Int.le_refl 0
  | cons hd tl ih =>
    cases hd with
    | mk N z =>
      dsimp only at ih ⊢
      simp only [origErrSq128, origSigSq]
      let α := Dmax - D
      let β := D - Dmin
      let Δ := Dmax - Dmin
      let u := N - 128 * Dmin * z
      let v := N - 128 * Dmax * z
      let w := N - 128 * D * z
      have hα : 0 ≤ α := by dsimp [α]; omega
      have hβ : 0 ≤ β := by dsimp [β]; omega
      have hsum : α + β = Δ := by dsimp [α, β, Δ]; omega
      have hcomb : α * u + β * v = Δ * w := convex_comb_128_z Dmin D Dmax N z
      have hvar := variance_two_pt_z α β u v
      rw [hsum, hcomb] at hvar
      have hnonneg : 0 ≤ (α * β) * ((u - v) * (u - v)) :=
        Int.mul_nonneg (Int.mul_nonneg hα hβ) (sq_nonneg_z (u - v))
      have hrew_dw : (Δ * w) * (Δ * w) = (Δ * Δ) * (w * w) := by ac_rfl
      have hsq_le : (Δ * Δ) * (w * w) ≤ Δ * (α * (u * u) + β * (v * v)) := by omega
      have h100 := Int.mul_le_mul_of_nonneg_left hsq_le (by decide : (0 : Int) ≤ 100)
      have h100L : 100 * ((Δ * Δ) * (w * w)) = (Δ * Δ) * (100 * (w * w)) := by ac_rfl
      have h100R : 100 * (Δ * (α * (u * u) + β * (v * v))) =
          Δ * (α * (100 * (u * u)) + β * (100 * (v * v))) := by
        rw [Int.mul_add, Int.mul_add, Int.mul_add]
        have p1 : 100 * (Δ * (α * (u * u))) = Δ * (α * (100 * (u * u))) := by ac_rfl
        have p2 : 100 * (Δ * (β * (v * v))) = Δ * (β * (100 * (v * v))) := by ac_rfl
        rw [p1, p2]
      rw [h100L, h100R] at h100
      have hN_id : (Δ * Δ) * (N * N) = Δ * (α * (N * N)) + Δ * (β * (N * N)) := by
        rw [← Int.mul_add Δ, ← Int.add_mul α β (N * N), hsum]
        exact Int.mul_assoc Δ Δ (N * N)
      have hcoord : (Δ * Δ) * (100 * (w * w) - N * N) ≤
          Δ * (α * (100 * (u * u) - N * N) + β * (100 * (v * v) - N * N)) := by
        have hsub := Int.sub_le_sub h100 (Int.le_of_eq hN_id.symm)
        have hL_eq : (Δ * Δ) * (100 * (w * w)) - (Δ * Δ) * (N * N) =
            (Δ * Δ) * (100 * (w * w) - N * N) :=
          (Int.mul_sub (Δ * Δ) (100 * (w * w)) (N * N)).symm
        have hR_eq : Δ * (α * (100 * (u * u)) + β * (100 * (v * v))) -
            (Δ * (α * (N * N)) + Δ * (β * (N * N))) =
            Δ * (α * (100 * (u * u) - N * N) + β * (100 * (v * v) - N * N)) := by
          rw [← Int.mul_add Δ (α * (N * N)) (β * (N * N)),
              ← Int.mul_sub Δ (α * (100 * (u * u)) + β * (100 * (v * v))) (α * (N * N) + β * (N * N))]
          congr 1
          rw [Int.mul_sub α (100 * (u * u)) (N * N), Int.mul_sub β (100 * (v * v)) (N * N)]
          omega
        rw [hL_eq, hR_eq] at hsub
        exact hsub
      -- Combine head coordinate hcoord and tail ih by distributing linear sums
      change (Δ * Δ) * (100 * (w * w + origErrSq128 D tl) - (N * N + origSigSq tl)) ≤
        Δ * (α * (100 * (u * u + origErrSq128 Dmin tl) - (N * N + origSigSq tl)) +
             β * (100 * (v * v + origErrSq128 Dmax tl) - (N * N + origSigSq tl)))
      change (Δ * Δ) * (100 * origErrSq128 D tl - origSigSq tl) ≤
        Δ * (α * (100 * origErrSq128 Dmin tl - origSigSq tl) +
             β * (100 * origErrSq128 Dmax tl - origSigSq tl)) at ih
      have hL_split : (Δ * Δ) * (100 * (w * w + origErrSq128 D tl) - (N * N + origSigSq tl)) =
          (Δ * Δ) * (100 * (w * w) - N * N) + (Δ * Δ) * (100 * origErrSq128 D tl - origSigSq tl) := by
        rw [← Int.mul_add (Δ * Δ)]
        congr 1; omega
      have hR_split : Δ * (α * (100 * (u * u + origErrSq128 Dmin tl) - (N * N + origSigSq tl)) +
                           β * (100 * (v * v + origErrSq128 Dmax tl) - (N * N + origSigSq tl))) =
          Δ * (α * (100 * (u * u) - N * N) + β * (100 * (v * v) - N * N)) +
          Δ * (α * (100 * origErrSq128 Dmin tl - origSigSq tl) +
               β * (100 * origErrSq128 Dmax tl - origSigSq tl)) := by
        rw [← Int.mul_add Δ]
        congr 1
        have s1 : α * (100 * (u * u + origErrSq128 Dmin tl) - (N * N + origSigSq tl)) =
            α * (100 * (u * u) - N * N) + α * (100 * origErrSq128 Dmin tl - origSigSq tl) := by
          rw [← Int.mul_add α]; congr 1; omega
        have s2 : β * (100 * (v * v + origErrSq128 Dmax tl) - (N * N + origSigSq tl)) =
            β * (100 * (v * v) - N * N) + β * (100 * origErrSq128 Dmax tl - origSigSq tl) := by
          rw [← Int.mul_add β]; congr 1; omega
        rw [s1, s2]; omega
      rw [hL_split, hR_split]
      exact Int.add_le_add hcoord ih

private theorem allCoordsInBox_of_mem_fn :
    ∀ (bcs : List (Int × Int × Int × Int)),
      (∀ i : Nat, (h : i < bcs.length) → (bcs[i]).1 ≤ (bcs[i]).2.2.1 ∧ (bcs[i]).2.2.1 ≤ (bcs[i]).2.1) →
      allCoordsInBox bcs
  | [], _ => trivial
  | (L, H, N, z) :: tl, hfn => by
    have h0 := hfn 0 (Nat.zero_lt_succ tl.length)
    simp only [List.getElem_cons_zero] at h0
    refine ⟨h0, allCoordsInBox_of_mem_fn tl ?_⟩
    intro i hi
    have hi1 := hfn (i + 1) (Nat.succ_lt_succ hi)
    simp only [List.getElem_cons_succ] at hi1
    exact hi1

/-- **Flagship 5 (`v26_compact_gate_endpoint_convexity_sound`)**:
    Constructively proves joint-box endpoint convexity across arbitrary vector dimension:
    for `0 < Dmin ≤ D ≤ Dmax` and `L_i ≤ N_i ≤ H_i` for every coordinate in `boxCoords`,
    if the compact endpoint predicate `compactEndpointResSq d boxCoords ≤ compactRhsSq d (boxInteriorCoords boxCoords)`
    holds at both denominator endpoints `d = Dmin` and `d = Dmax`, then BOTH
    `compactResSq D (boxInteriorCoords boxCoords) ≤ compactRhsSq D (boxInteriorCoords boxCoords)` AND
    `100 * origErrSq128 D (boxInteriorCoords boxCoords) ≤ origSigSq (boxInteriorCoords boxCoords)`
    hold at `(D, N)` (with `0 < D`). -/
theorem v26_compact_gate_endpoint_convexity_sound
    (Dmin D Dmax : Int)
    (boxCoords : List (Int × Int × Int × Int))
    (hDmin_pos : 0 < Dmin)
    (hD_lo : Dmin ≤ D)
    (hD_hi : D ≤ Dmax)
    (hBox : ∀ i : Nat, (hi : i < boxCoords.length) →
      (boxCoords[i]).1 ≤ (boxCoords[i]).2.2.1 ∧ (boxCoords[i]).2.2.1 ≤ (boxCoords[i]).2.1)
    (hEndMin : compactEndpointResSq Dmin boxCoords ≤ compactRhsSq Dmin (boxInteriorCoords boxCoords))
    (hEndMax : compactEndpointResSq Dmax boxCoords ≤ compactRhsSq Dmax (boxInteriorCoords boxCoords)) :
    0 < D ∧
    compactResSq D (boxInteriorCoords boxCoords) ≤ compactRhsSq D (boxInteriorCoords boxCoords) ∧
    100 * origErrSq128 D (boxInteriorCoords boxCoords) ≤ origSigSq (boxInteriorCoords boxCoords) := by
  have hD_pos : 0 < D := Int.lt_of_lt_of_le hDmin_pos hD_lo
  have hall : allCoordsInBox boxCoords := allCoordsInBox_of_mem_fn boxCoords hBox
  let coords := boxInteriorCoords boxCoords
  have hmin_pt : compactResSq Dmin coords ≤ compactRhsSq Dmin coords :=
    Int.le_trans (compactResSq_le_endpointResSq Dmin boxCoords (fun _ _ _ => trivial) hall) hEndMin
  have hmax_pt : compactResSq Dmax coords ≤ compactRhsSq Dmax coords :=
    Int.le_trans (compactResSq_le_endpointResSq Dmax boxCoords (fun _ _ _ => trivial) hall) hEndMax
  have horig_min : 100 * origErrSq128 Dmin coords ≤ origSigSq coords :=
    (v26_compact_relative_10pct_algebraic_equivalence Dmin coords).2.mpr hmin_pt
  have horig_max : 100 * origErrSq128 Dmax coords ≤ origSigSq coords :=
    (v26_compact_relative_10pct_algebraic_equivalence Dmax coords).2.mpr hmax_pt
  by_cases hEq : Dmin = Dmax
  · have hDeq : D = Dmin := by omega
    subst hDeq
    exact ⟨hD_pos, hmin_pt, horig_min⟩
  · have hΔ_pos : 0 < Dmax - Dmin := by omega
    have hα_nonneg : 0 ≤ Dmax - D := by omega
    have hβ_nonneg : 0 ≤ D - Dmin := by omega
    have hsec := err128_convex_secant_le Dmin D Dmax hD_lo hD_hi coords
    dsimp at hsec
    have hterm1 : (Dmax - D) * (100 * origErrSq128 Dmin coords - origSigSq coords) ≤ 0 :=
      Int.mul_nonpos_of_nonneg_of_nonpos hα_nonneg (by omega)
    have hterm2 : (D - Dmin) * (100 * origErrSq128 Dmax coords - origSigSq coords) ≤ 0 :=
      Int.mul_nonpos_of_nonneg_of_nonpos hβ_nonneg (by omega)
    have hrhs_nonpos : (Dmax - Dmin) *
        ((Dmax - D) * (100 * origErrSq128 Dmin coords - origSigSq coords) +
         (D - Dmin) * (100 * origErrSq128 Dmax coords - origSigSq coords)) ≤ 0 :=
      Int.mul_nonpos_of_nonneg_of_nonpos (Int.le_of_lt hΔ_pos) (by omega)
    have hΔ2_pos : 0 < (Dmax - Dmin) * (Dmax - Dmin) := Int.mul_pos hΔ_pos hΔ_pos
    have hprod_nonpos : ((Dmax - Dmin) * (Dmax - Dmin)) *
        (100 * origErrSq128 D coords - origSigSq coords) ≤ 0 :=
      Int.le_trans hsec hrhs_nonpos
    have horig_D : 100 * origErrSq128 D coords ≤ origSigSq coords := by
      by_cases hbad : 0 < 100 * origErrSq128 D coords - origSigSq coords
      · have hp := Int.mul_pos hΔ2_pos hbad
        omega
      · omega
    have hcomp_D : compactResSq D coords ≤ compactRhsSq D coords :=
      (v26_compact_relative_10pct_algebraic_equivalence D coords).2.mp horig_D
    exact ⟨hD_pos, hcomp_D, horig_D⟩

-- ============================================================================
-- 4. Exact-Zero Soundness & All-Axis Tiny-Target BF16 Exclusion (`2^-133` Lattice)
-- ============================================================================

/-- Squared BF16-lattice residual `∑_i (2^126 * N_i - D * Z_i)^2` where `Z_i ∈ ℤ` is in units `2^-133`. -/
def bf16LatticeErrSq (D : Int) : List (Int × Int × Int × Int) → Int
  | [] => 0
  | (_, _, N, Z) :: tl => (2 ^ 126 * N - D * Z) * (2 ^ 126 * N - D * Z) + bf16LatticeErrSq D tl

/-- `L_1` upper envelope `U_box = ∑_i max(-L_i, H_i)` matching `kernel26.py` `tiny()`. -/
def boxMaxAbsSum : List (Int × Int × Int × Int) → Int
  | [] => 0
  | (L, H, _, _) :: tl => maxZ (-L) H + boxMaxAbsSum tl

private def dot_list_z : List (Int × Int) → Int
  | [] => 0
  | (x, y) :: tl => x * y + dot_list_z tl

private theorem cs_cross_diff_nonneg (x y : Int) :
    ∀ (tl : List (Int × Int)),
      2 * ((x * y) * dot_list_z tl) ≤
        (x * x) * vecNormSqSecond tl + (y * y) * origSigSq tl
  | [] => by
    simp only [dot_list_z, vecNormSqSecond, origSigSq, Int.mul_zero, Int.add_zero]
    exact Int.le_refl 0
  | (xj, yj) :: rest => by
    simp only [dot_list_z, vecNormSqSecond, origSigSq]
    have ih := cs_cross_diff_nonneg x y rest
    have hsq : 0 ≤ (x * yj - y * xj) * (x * yj - y * xj) := sq_nonneg_z _
    have hexp : (x * yj - y * xj) * (x * yj - y * xj) =
        (x * x) * (yj * yj) + (y * y) * (xj * xj) - 2 * ((x * y) * (xj * yj)) := by
      rw [Int.sub_mul, Int.mul_sub, Int.mul_sub]
      have h1 : (x * yj) * (x * yj) = (x * x) * (yj * yj) := by ac_rfl
      have h2 : (y * xj) * (y * xj) = (y * y) * (xj * xj) := by ac_rfl
      have h3 : (x * yj) * (y * xj) = (x * y) * (xj * yj) := by ac_rfl
      have h4 : (y * xj) * (x * yj) = (x * y) * (xj * yj) := by ac_rfl
      rw [h1, h2, h3, h4]
      omega
    rw [Int.mul_add (x * y), Int.mul_add 2, Int.mul_add (x * x), Int.mul_add (y * y)]
    omega

/-- Constructive Cauchy-Schwarz `(∑ x_i y_i)^2 ≤ (∑ x_i^2) * (∑ y_i^2)` over `ℤ`. -/
private theorem cauchy_schwarz_list_z :
    ∀ (pairs : List (Int × Int)),
      dot_list_z pairs * dot_list_z pairs ≤ origSigSq pairs * vecNormSqSecond pairs
  | [] => by
    simp only [dot_list_z, origSigSq, vecNormSqSecond, Int.mul_zero]
    exact Int.le_refl 0
  | (x, y) :: tl => by
    simp only [dot_list_z, origSigSq, vecNormSqSecond]
    have ih := cauchy_schwarz_list_z tl
    have hcross := cs_cross_diff_nonneg x y tl
    have hL : (x * y + dot_list_z tl) * (x * y + dot_list_z tl) =
        (x * x) * (y * y) + 2 * ((x * y) * dot_list_z tl) + dot_list_z tl * dot_list_z tl := by
      rw [Int.add_mul, Int.mul_add, Int.mul_add]
      have h1 : (x * y) * (x * y) = (x * x) * (y * y) := by ac_rfl
      have hc : dot_list_z tl * (x * y) = (x * y) * dot_list_z tl := Int.mul_comm _ _
      rw [h1, hc]
      omega
    have hR : (x * x + origSigSq tl) * (y * y + vecNormSqSecond tl) =
        (x * x) * (y * y) + ((x * x) * vecNormSqSecond tl + (y * y) * origSigSq tl) +
        origSigSq tl * vecNormSqSecond tl := by
      rw [Int.add_mul, Int.mul_add, Int.mul_add]
      have hc : origSigSq tl * (y * y) = (y * y) * origSigSq tl := Int.mul_comm _ _
      rw [hc]
      omega
    rw [hL, hR]
    omega

private theorem sigSq_le_boxMaxAbsSum_sq :
    ∀ (bcs : List (Int × Int × Int × Int)),
      allCoordsInBox bcs →
      0 ≤ boxMaxAbsSum bcs ∧
      origSigSq (boxInteriorCoords bcs) ≤ boxMaxAbsSum bcs * boxMaxAbsSum bcs
  | [], _ => ⟨Int.le_refl 0, Int.le_refl 0⟩
  | (L, H, N, z) :: tl, ⟨⟨hLN, hNH⟩, htl⟩ => by
    simp only [boxMaxAbsSum, boxInteriorCoords, origSigSq]
    have ⟨htl_nonneg, ih⟩ := sigSq_le_boxMaxAbsSum_sq tl htl
    have h1 : N ≤ maxZ (-L) H := Int.le_trans hNH (le_maxZ_right _ _)
    have h2 : -N ≤ maxZ (-L) H := Int.le_trans (by omega : -N ≤ -L) (le_maxZ_left _ _)
    have hm_nonneg : 0 ≤ maxZ (-L) H := by omega
    have habs : absZ N ≤ maxZ (-L) H := by
      unfold absZ
      by_cases hp : 0 ≤ N <;> simp only [hp, ↓reduceIte]
      · exact h1
      · exact h2
    have hNsq : N * N ≤ maxZ (-L) H * maxZ (-L) H := by
      have hs := sq_mono_nonneg_z (absZ_nonneg N) habs
      rwa [absZ_sq] at hs
    refine ⟨Int.add_nonneg hm_nonneg htl_nonneg, ?_⟩
    have hcross : 0 ≤ maxZ (-L) H * boxMaxAbsSum tl := Int.mul_nonneg hm_nonneg htl_nonneg
    rw [Int.add_mul, Int.mul_add, Int.mul_add]
    have hc : boxMaxAbsSum tl * maxZ (-L) H = maxZ (-L) H * boxMaxAbsSum tl := Int.mul_comm _ _
    rw [hc]
    omega

private theorem sigSq_pos_of_excludes_zero :
    ∀ (bcs : List (Int × Int × Int × Int)) (idx : Nat) (hidx : idx < bcs.length),
      allCoordsInBox bcs →
      (0 < (bcs[idx]).1 ∨ (bcs[idx]).2.1 < 0) →
      0 < origSigSq (boxInteriorCoords bcs)
  | [], _, hidx, _, _ => absurd hidx (Nat.not_lt_zero _)
  | (L, H, N, z) :: tl, 0, _, ⟨⟨hLN, hNH⟩, _⟩, hex => by
    simp only [List.getElem_cons_zero] at hex
    simp only [boxInteriorCoords, origSigSq]
    have htail_nn := origSigSq_nonneg (boxInteriorCoords tl)
    cases hex with
    | inl hLpos =>
      have hNpos : 0 < N := Int.lt_of_lt_of_le hLpos hLN
      have hN2 : 0 < N * N := Int.mul_pos hNpos hNpos
      omega
    | inr hHneg =>
      have hNneg : 0 < -N := by omega
      have hN2 : 0 < N * N := by
        rw [← Int.neg_mul_neg]
        exact Int.mul_pos hNneg hNneg
      omega
  | (L, H, N, z) :: tl, idx + 1, hidx, ⟨_, htl⟩, hex => by
    simp only [boxInteriorCoords, origSigSq]
    have hidx' : idx < tl.length := Nat.lt_of_succ_lt_succ hidx
    have hex' : 0 < (tl[idx]).1 ∨ (tl[idx]).2.1 < 0 := by
      simpa only [List.getElem_cons_succ] using hex
    have ih := sigSq_pos_of_excludes_zero tl idx hidx' htl hex'
    have hN2 := sq_nonneg_z N
    omega

private theorem bf16LatticeErrSq_decomp (D : Int) :
    ∀ (bcs : List (Int × Int × Int × Int)),
      bf16LatticeErrSq D bcs =
        (2 ^ 252) * origSigSq (boxInteriorCoords bcs) -
        2 * ((2 ^ 126) * D * dot_list_z (boxInteriorCoords bcs)) +
        (D * D) * vecNormSqSecond (boxInteriorCoords bcs)
  | [] => by
    simp only [bf16LatticeErrSq, boxInteriorCoords, origSigSq, dot_list_z, vecNormSqSecond,
      Int.mul_zero, Int.sub_zero, Int.add_zero]
  | (L, H, N, Z) :: tl => by
    simp only [bf16LatticeErrSq, boxInteriorCoords, origSigSq, dot_list_z, vecNormSqSecond]
    have ih := bf16LatticeErrSq_decomp D tl
    have hexp : (2 ^ 126 * N - D * Z) * (2 ^ 126 * N - D * Z) =
        (2 ^ 252) * (N * N) - 2 * (((2 : Int) ^ 126 * D) * (N * Z)) + (D * D) * (Z * Z) := by
      rw [Int.sub_mul, Int.mul_sub, Int.mul_sub]
      have h252 : (2 : Int) ^ 126 * 2 ^ 126 = 2 ^ 252 := by decide
      have h1 : (2 ^ 126 * N) * (2 ^ 126 * N) = ((2 : Int) ^ 126 * 2 ^ 126) * (N * N) := by ac_rfl
      have h2 : (2 ^ 126 * N) * (D * Z) = ((2 : Int) ^ 126 * D) * (N * Z) := by ac_rfl
      have h3 : (D * Z) * (2 ^ 126 * N) = ((2 : Int) ^ 126 * D) * (N * Z) := by ac_rfl
      have h4 : (D * Z) * (D * Z) = (D * D) * (Z * Z) := by ac_rfl
      rw [h1, h252, h2, h3, h4]
      omega
    rw [ih, hexp, Int.mul_add ((2 : Int) ^ 252), Int.mul_add ((2 : Int) ^ 126 * D),
      Int.mul_add 2, Int.mul_add (D * D)]
    omega

private theorem origErrSq128_nonneg (D : Int) : ∀ (cs : List (Int × Int)), 0 ≤ origErrSq128 D cs
  | [] => Int.le_refl 0
  | (N, z) :: tl => Int.add_nonneg (sq_nonneg_z (N - 128 * D * z)) (origErrSq128_nonneg D tl)

private theorem zero_err_implies_all_z_zero (D : Int) (hD : 0 < D) :
    ∀ (coords : List (Int × Int)),
      origSigSq coords = 0 →
      100 * origErrSq128 D coords ≤ 0 →
      vecNormSqSecond coords = 0
  | [], _, _ => rfl
  | (N, z) :: tl, hsig, herr => by
    simp only [origSigSq] at hsig
    have hN2_nn := sq_nonneg_z N
    have htl_nn := origSigSq_nonneg tl
    have hN2_0 : N * N = 0 := by omega
    have hN0 : N = 0 := by
      by_cases hp : 0 < N
      · have := Int.mul_pos hp hp; omega
      · by_cases hn : N < 0
        · have hnp : 0 < -N := by omega
          have := Int.mul_pos hnp hnp
          rw [Int.neg_mul_neg] at this; omega
        · omega
    subst hN0
    simp only [origErrSq128, Int.zero_sub, Int.neg_mul_neg] at herr
    have hterm_nn := sq_nonneg_z (128 * D * z)
    have hrest_nn : 0 ≤ origErrSq128 D tl := origErrSq128_nonneg D tl
    have hterm0 : (128 * D * z) * (128 * D * z) = 0 := by omega
    have hz0 : z = 0 := by
      have h128D : 0 < 128 * D := by omega
      by_cases hp : 0 < z
      · have h1 := Int.mul_pos h128D hp
        have h2 := Int.mul_pos h1 h1; omega
      · by_cases hn : z < 0
        · have hnp : 0 < -z := by omega
          have h1 := Int.mul_pos h128D hnp
          have h2 := Int.mul_pos h1 h1
          have heq : (128 * D * (-z)) * (128 * D * (-z)) = (128 * D * z) * (128 * D * z) := by
            rw [Int.mul_neg, Int.neg_mul_neg]
          omega
        · omega
    subst hz0
    simp only [vecNormSqSecond]
    have ihtl := zero_err_implies_all_z_zero D hD tl (by omega) (by omega)
    omega

/-- **Flagship 6 (`v26_zero_target_and_tiny_bf16_exclusion_sound`)**:
    Proves BOTH:
    (1) **Exact-zero soundness**: when `0 < D` and `origSigSq zeroCoords = 0` (`N = 0`),
        `100 * origErrSq128 D zeroCoords ≤ origSigSq zeroCoords` forces `vecNormSqSecond zeroCoords = 0`
        (`z = 0` identically — zero false nonzero accepts); AND
    (2) **All-axis tiny-target BF16 exclusion (`tiny()` soundness)**: when `0 < Dmin ≤ D`,
        every coordinate satisfies `L_i ≤ N_i ≤ H_i`, at least one coordinate interval `idx`
        excludes zero (`0 < L_idx ∨ H_idx < 0`), `boxMaxAbsSum boxCoords ≤ U`, and
        `11 * 2^126 * U < 10 * Dmin`, NO integer BF16 lattice vector `Z ∈ ℤ^n` (neither `Z = 0`
        nor any nonzero BF16 vector with `‖z‖_2 ≥ 2^-133`, i.e., `1 ≤ ∑ Z_i^2`) can satisfy
        `100 * bf16LatticeErrSq D boxCoords ≤ 2^252 * origSigSq (boxInteriorCoords boxCoords)`. -/
theorem v26_zero_target_and_tiny_bf16_exclusion_sound
    (Dmin D U : Int)
    (zeroCoords : List (Int × Int))
    (boxCoords : List (Int × Int × Int × Int))
    (idx : Nat) (hidx : idx < boxCoords.length)
    (hDmin_pos : 0 < Dmin)
    (hD_ge : Dmin ≤ D)
    (hBox : ∀ i : Nat, (hi : i < boxCoords.length) →
      (boxCoords[i]).1 ≤ (boxCoords[i]).2.2.1 ∧ (boxCoords[i]).2.2.1 ≤ (boxCoords[i]).2.1)
    (hNonzeroAxis : 0 < (boxCoords[idx]).1 ∨ (boxCoords[idx]).2.1 < 0)
    (hU : boxMaxAbsSum boxCoords ≤ U)
    (hTiny : 11 * (2 ^ 126) * U < 10 * Dmin) :
    (origSigSq zeroCoords = 0 →
      100 * origErrSq128 D zeroCoords ≤ origSigSq zeroCoords →
      vecNormSqSecond zeroCoords = 0) ∧
    ¬ (100 * bf16LatticeErrSq D boxCoords ≤
        (2 ^ 252) * origSigSq (boxInteriorCoords boxCoords)) := by
  have hD_pos : 0 < D := Int.lt_of_lt_of_le hDmin_pos hD_ge
  refine ⟨fun hsig herr => zero_err_implies_all_z_zero D hD_pos zeroCoords hsig (by omega), ?_⟩
  have hall : allCoordsInBox boxCoords := allCoordsInBox_of_mem_fn boxCoords hBox
  let coords := boxInteriorCoords boxCoords
  have hSig_pos : 0 < origSigSq coords := sigSq_pos_of_excludes_zero boxCoords idx hidx hall hNonzeroAxis
  have ⟨hMax_nn, hSig_le_Max2⟩ := sigSq_le_boxMaxAbsSum_sq boxCoords hall
  have hU_nn : 0 ≤ U := Int.le_trans hMax_nn hU
  have hSig_le_U2 : origSigSq coords ≤ U * U :=
    Int.le_trans hSig_le_Max2 (sq_mono_nonneg_z hMax_nn hU)
  let A := (2 ^ 252) * origSigSq coords
  let B := (D * D) * vecNormSqSecond coords
  let C := (2 ^ 126) * D * dot_list_z coords
  have hA_pos : 0 < A := by
    dsimp [A]
    have h252_pos : (0 : Int) < 2 ^ 252 := by decide
    exact Int.mul_pos h252_pos hSig_pos
  have hdecomp := bf16LatticeErrSq_decomp D boxCoords
  change bf16LatticeErrSq D boxCoords = A - 2 * C + B at hdecomp
  have hZ2_nn : 0 ≤ vecNormSqSecond coords := vecNormSqSecond_nonneg coords
  by_cases hZ0 : vecNormSqSecond coords = 0
  · -- Case 1: Z = 0 -> B = 0 and C = 0 (by Cauchy-Schwarz C^2 ≤ A * B = 0)
    have hB0 : B = 0 := by dsimp [B]; rw [hZ0, Int.mul_zero]
    have hcs := cauchy_schwarz_list_z coords
    rw [hZ0, Int.mul_zero] at hcs
    have hdot2_nn := sq_nonneg_z (dot_list_z coords)
    have hdot0 : dot_list_z coords = 0 := by
      by_cases hp : 0 < dot_list_z coords
      · have := Int.mul_pos hp hp; omega
      · by_cases hn : dot_list_z coords < 0
        · have hnp : 0 < -dot_list_z coords := by omega
          have := Int.mul_pos hnp hnp
          rw [Int.neg_mul_neg] at this; omega
        · omega
    have hC0 : C = 0 := by dsimp [C]; rw [hdot0, Int.mul_zero]
    change ¬ (100 * bf16LatticeErrSq D boxCoords ≤ A)
    rw [hdecomp, hB0, hC0]
    omega
  · -- Case 2: Nonzero BF16 vector -> 1 ≤ ∑ Z_i^2, so D^2 ≤ B and 121 * A < 100 * B!
    have hZ2_ge1 : 1 ≤ vecNormSqSecond coords := by omega
    have hD2_le_B : D * D ≤ B := by
      dsimp [B]
      have hDD_nn : 0 ≤ D * D := sq_nonneg_z D
      have h1 := Int.mul_le_mul_of_nonneg_left hZ2_ge1 hDD_nn
      rw [Int.mul_one] at h1
      exact h1
    have h121A_lt_100B : 121 * A < 100 * B := by
      have h121A_le : 121 * A ≤ (11 * (2 ^ 126) * U) * (11 * (2 ^ 126) * U) := by
        have hpos : (0 : Int) ≤ 121 * 2 ^ 252 := by decide
        have h2 := Int.mul_le_mul_of_nonneg_left hSig_le_U2 hpos
        have hL_eq : (121 * (2 : Int) ^ 252) * origSigSq coords = 121 * A := by
          dsimp [A]; ac_rfl
        have hR_eq : (121 * (2 : Int) ^ 252) * (U * U) =
            (11 * (2 : Int) ^ 126 * U) * (11 * 2 ^ 126 * U) := by
          have h252 : (121 * (2 : Int) ^ 252) = (11 * 2 ^ 126) * (11 * 2 ^ 126) := by decide
          rw [h252]; ac_rfl
        rw [hL_eq, hR_eq] at h2
        exact h2
      have hlt_sq : (11 * (2 ^ 126) * U) * (11 * (2 ^ 126) * U) < (10 * Dmin) * (10 * Dmin) := by
        have hL_nn : 0 ≤ 11 * (2 : Int) ^ 126 * U := by
          have hp : (0 : Int) ≤ 11 * 2 ^ 126 := by decide
          exact Int.mul_nonneg hp hU_nn
        have hR_pos : 0 < 10 * Dmin := by omega
        have h1 : (11 * (2 ^ 126) * U) * (11 * (2 ^ 126) * U) ≤ (11 * (2 ^ 126) * U) * (10 * Dmin) :=
          Int.mul_le_mul_of_nonneg_left (Int.le_of_lt hTiny) hL_nn
        have h2 : (11 * (2 ^ 126) * U) * (10 * Dmin) < (10 * Dmin) * (10 * Dmin) :=
          Int.mul_lt_mul_of_pos_right hTiny hR_pos
        exact Int.lt_of_le_of_lt h1 h2
      have hDmin_le_D : (10 * Dmin) * (10 * Dmin) ≤ 100 * (D * D) := by
        have h10 : 10 * Dmin ≤ 10 * D := by omega
        have hs := sq_mono_nonneg_z (by omega : 0 ≤ 10 * Dmin) h10
        have heq : (10 * D) * (10 * D) = 100 * (D * D) := by ac_rfl
        omega
      have h100B : 100 * (D * D) ≤ 100 * B :=
        Int.mul_le_mul_of_nonneg_left hD2_le_B (by decide : (0 : Int) ≤ 100)
      omega
    -- Exact polynomial factorization: (99*A + 100*B)^2 - 40000*A*B = (100*B - 121*A) * (100*B - 81*A) > 0
    have hC2_le_AB : C * C ≤ A * B := by
      dsimp [A, B, C]
      have hcs := cauchy_schwarz_list_z coords
      have h252 : (2 : Int) ^ 126 * 2 ^ 126 = 2 ^ 252 := by decide
      have hscale : (0 : Int) ≤ (2 ^ 252) * (D * D) :=
        Int.mul_nonneg (by decide : (0 : Int) ≤ 2 ^ 252) (sq_nonneg_z D)
      have hmul := Int.mul_le_mul_of_nonneg_left hcs hscale
      have hL : (2 ^ 252 * (D * D)) * (dot_list_z coords * dot_list_z coords) =
          (2 ^ 126 * D * dot_list_z coords) * (2 ^ 126 * D * dot_list_z coords) := by
        rw [← h252]
        ac_rfl
      have hR : (2 ^ 252 * (D * D)) * (origSigSq coords * vecNormSqSecond coords) =
          (2 ^ 252 * origSigSq coords) * ((D * D) * vecNormSqSecond coords) := by
        ac_rfl
      rw [hL, hR] at hmul
      exact hmul
    have hpoly : (99 * A + 100 * B) * (99 * A + 100 * B) - 40000 * (A * B) =
        (100 * B - 121 * A) * (100 * B - 81 * A) := by
      rw [Int.add_mul, Int.mul_add, Int.mul_add]
      rw [Int.sub_mul (100 * B) (121 * A), Int.mul_sub, Int.mul_sub]
      have h1 : (99 * A) * (99 * A) = 9801 * (A * A) := by ac_rfl
      have h2 : (99 * A) * (100 * B) = 9900 * (A * B) := by ac_rfl
      have h3 : (100 * B) * (99 * A) = 9900 * (A * B) := by ac_rfl
      have h4 : (100 * B) * (100 * B) = 10000 * (B * B) := by ac_rfl
      have h5 : (100 * B) * (81 * A) = 8100 * (A * B) := by ac_rfl
      have h6 : (121 * A) * (100 * B) = 12100 * (A * B) := by ac_rfl
      have h7 : (121 * A) * (81 * A) = 9801 * (A * A) := by ac_rfl
      rw [h1, h2, h3, h4, h5, h6, h7]
      omega
    have hprod_pos : 0 < (100 * B - 121 * A) * (100 * B - 81 * A) :=
      Int.mul_pos (by omega) (by omega)
    have hsq_gt : (200 * C) * (200 * C) < (99 * A + 100 * B) * (99 * A + 100 * B) := by
      have h40000 : (200 * C) * (200 * C) ≤ 40000 * (A * B) := by
        have heq : (200 * C) * (200 * C) = 40000 * (C * C) := by ac_rfl
        rw [heq]
        exact Int.mul_le_mul_of_nonneg_left hC2_le_AB (by decide : (0 : Int) ≤ 40000)
      omega
    have hB_pos : 0 < B := by omega
    have h200C_lt : 200 * C < 99 * A + 100 * B := by
      by_cases hge : 99 * A + 100 * B ≤ 200 * C
      · have hnn : 0 ≤ 99 * A + 100 * B := by omega
        have hle := sq_mono_nonneg_z hnn hge
        omega
      · omega
    change ¬ (100 * bf16LatticeErrSq D boxCoords ≤ A)
    rw [hdecomp, Int.mul_add 100, Int.mul_sub 100]
    have h200 : 100 * (2 * C) = 200 * C := by ac_rfl
    rw [h200]
    omega

-- ============================================================================
-- 5. Factor Restoration `(1 - X)^e`, Anchor `X^h`, & Hybrid Signed Refinement
-- ============================================================================

/-- Astra's exact 2-branch fixed-sign outward interval product `pair(iv, dl, dh)`
    (`kernel25.py` lines 4–12, generalized from `2^128` to arbitrary scale `Q > 0`). -/
def v26Pair (Q : Int) (iv : Int × Int) (dl dh : Int) : Int × Int :=
  let (a, b) := iv
  if 0 ≤ dl then
    let x := if 0 ≤ a then a * dl else a * dh
    let y := if 0 ≤ b then b * dh else b * dl
    (divFloor x Q, divCeil y Q)
  else
    let x := if 0 ≤ b then b * dl else b * dh
    let y := if 0 ≤ a then a * dh else a * dl
    (divFloor x Q, divCeil y Q)

/-- `e`-step iterated restoration of `(1 - X)^e` via `v26Pair`. -/
def iteratedFactorRestore (Q : Int) : Nat → (Int × Int) → Int → Int → (Int × Int)
  | 0, iv, _, _ => iv
  | k + 1, iv, dl, dh => iteratedFactorRestore Q k (v26Pair Q iv dl dh) dl dh

private theorem divFloor_mul_le (x Q : Int) (hQ : 0 < Q) : divFloor x Q * Q ≤ x := by
  unfold divFloor
  have hdiv := Int.mul_ediv_add_emod x Q
  have hmod : 0 ≤ x % Q := Int.emod_nonneg x (by omega : Q ≠ 0)
  rw [Int.mul_comm (x / Q) Q]
  omega

private theorem le_divCeil_mul (y Q : Int) (hQ : 0 < Q) : y ≤ divCeil y Q * Q := by
  have h1 := divFloor_mul_le (-y) Q hQ
  unfold divCeil
  unfold divFloor at h1
  rw [Int.neg_mul]
  omega

private theorem divFloor_le_divCeil {x y Q : Int} (hQ : 0 < Q) (hxy : x ≤ y) :
    divFloor x Q ≤ divCeil y Q := by
  have hx := divFloor_mul_le x Q hQ
  have hy := le_divCeil_mul y Q hQ
  have hmul : divFloor x Q * Q ≤ divCeil y Q * Q := Int.le_trans hx (Int.le_trans hxy hy)
  by_cases hgt : divCeil y Q < divFloor x Q
  · have hpos := Int.mul_pos (by omega : 0 < divFloor x Q - divCeil y Q) hQ
    rw [Int.sub_mul] at hpos
    omega
  · omega

private theorem neg_left_assoc_4 (p q r s : Int) :
    (-p * r) * (q * s) = -((p * q) * (r * s)) := by
  rw [Int.neg_mul, Int.neg_mul]
  congr 1; ac_rfl

private theorem neg_right_assoc_4 (p q r s : Int) :
    (p * r) * (-q * s) = -((p * q) * (r * s)) := by
  rw [Int.neg_mul, Int.mul_neg]
  congr 1; ac_rfl

private theorem neg_both_assoc_4 (p q r s : Int) :
    (-p * r) * (-q * s) = (p * q) * (r * s) := by
  rw [Int.neg_mul p r, Int.neg_mul q s, Int.neg_mul_neg]
  ac_rfl

private theorem v26Pair_encloses_fixed_sign
    (Q S Gv Gf : Int) (a b v f dl dh : Int)
    (hQ : 0 < Q) (_hS : 0 < S) (hGv : 0 < Gv) (hGf : 0 < Gf)
    (_hab : a ≤ b)
    (hv_lo : a * Gv ≤ v * S) (hv_hi : v * S ≤ b * Gv)
    (hsign : (0 ≤ dl ∧ dl ≤ dh) ∨ (dl ≤ dh ∧ dh ≤ 0))
    (hf_lo : dl * Gf ≤ f * Q) (hf_hi : f * Q ≤ dh * Gf) :
    let out := v26Pair Q (a, b) dl dh
    out.1 ≤ out.2 ∧
    out.1 * (Gv * Gf) ≤ (v * f) * S ∧
    (v * f) * S ≤ out.2 * (Gv * Gf) := by
  cases hsign with
  | inl hpos =>
    have ⟨hdl0, hdldh⟩ := hpos
    have hdh0 : 0 ≤ dh := Int.le_trans hdl0 hdldh
    have hfQ_nn : 0 ≤ f * Q := Int.le_trans (Int.mul_nonneg hdl0 (Int.le_of_lt hGf)) hf_lo
    unfold v26Pair
    simp only [hdl0, ↓reduceIte]
    let x := if 0 ≤ a then a * dl else a * dh
    let y := if 0 ≤ b then b * dh else b * dl
    change divFloor x Q ≤ divCeil y Q ∧
      divFloor x Q * (Gv * Gf) ≤ (v * f) * S ∧
      (v * f) * S ≤ divCeil y Q * (Gv * Gf)
    have hx_bound : x * (Gv * Gf) ≤ (v * S) * (f * Q) := by
      dsimp [x]
      by_cases ha : 0 ≤ a <;> simp only [ha, ↓reduceIte]
      · have haGv : 0 ≤ a * Gv := Int.mul_nonneg ha (Int.le_of_lt hGv)
        have h1 : (a * Gv) * (dl * Gf) ≤ (v * S) * (dl * Gf) :=
          Int.mul_le_mul_of_nonneg_right hv_lo (Int.mul_nonneg hdl0 (Int.le_of_lt hGf))
        have h2 : (v * S) * (dl * Gf) ≤ (v * S) * (f * Q) :=
          Int.mul_le_mul_of_nonneg_left hf_lo (Int.le_trans haGv hv_lo)
        have heq : (a * dl) * (Gv * Gf) = (a * Gv) * (dl * Gf) := by ac_rfl
        rw [heq]; exact Int.le_trans h1 h2
      · have hna : 0 ≤ -a := by omega
        have h1 : (-a * Gv) * (f * Q) ≤ (-a * Gv) * (dh * Gf) :=
          Int.mul_le_mul_of_nonneg_left hf_hi (Int.mul_nonneg hna (Int.le_of_lt hGv))
        have h2 : (a * Gv) * (f * Q) ≤ (v * S) * (f * Q) :=
          Int.mul_le_mul_of_nonneg_right hv_lo hfQ_nn
        have heq1 := neg_left_assoc_4 a dh Gv Gf
        have heq2 : (-a * Gv) * (f * Q) = -((a * Gv) * (f * Q)) := by
          rw [Int.neg_mul, Int.neg_mul]
        omega
    have hy_bound : (v * S) * (f * Q) ≤ y * (Gv * Gf) := by
      dsimp [y]
      by_cases hb : 0 ≤ b <;> simp only [hb, ↓reduceIte]
      · have h1 : (v * S) * (f * Q) ≤ (b * Gv) * (f * Q) :=
          Int.mul_le_mul_of_nonneg_right hv_hi hfQ_nn
        have h2 : (b * Gv) * (f * Q) ≤ (b * Gv) * (dh * Gf) :=
          Int.mul_le_mul_of_nonneg_left hf_hi (Int.mul_nonneg hb (Int.le_of_lt hGv))
        have heq : (b * dh) * (Gv * Gf) = (b * Gv) * (dh * Gf) := by ac_rfl
        rw [heq]; exact Int.le_trans h1 h2
      · have hnb : 0 ≤ -b := by omega
        have hnvS : 0 ≤ -(v * S) := by
          have hbGv : b * Gv ≤ 0 := by
            have := Int.mul_nonneg hnb (Int.le_of_lt hGv)
            rw [Int.neg_mul] at this; omega
          omega
        have h1 : (-(v * S)) * (dl * Gf) ≤ (-(v * S)) * (f * Q) :=
          Int.mul_le_mul_of_nonneg_left hf_lo hnvS
        have h2 : (-b * Gv) * (dl * Gf) ≤ (-(v * S)) * (dl * Gf) :=
          Int.mul_le_mul_of_nonneg_right (by rw [Int.neg_mul]; omega)
            (Int.mul_nonneg hdl0 (Int.le_of_lt hGf))
        have heq1 := neg_left_assoc_4 b dl Gv Gf
        have heq2 : (-(v * S)) * (f * Q) = -((v * S) * (f * Q)) := Int.neg_mul _ _
        omega
    have hxy_scaled : x * (Gv * Gf) ≤ y * (Gv * Gf) := Int.le_trans hx_bound hy_bound
    have hGprod : 0 < Gv * Gf := Int.mul_pos hGv hGf
    have hxy : x ≤ y := by
      by_cases hgt : y < x
      · have hp := Int.mul_pos (by omega : 0 < x - y) hGprod
        rw [Int.sub_mul] at hp; omega
      · omega
    refine ⟨divFloor_le_divCeil hQ hxy, ?_, ?_⟩
    · have hfl := Int.mul_le_mul_of_nonneg_right (divFloor_mul_le x Q hQ) (Int.le_of_lt hGprod)
      have hchain : (divFloor x Q * (Gv * Gf)) * Q ≤ ((v * f) * S) * Q := by
        have hL : (divFloor x Q * Q) * (Gv * Gf) = (divFloor x Q * (Gv * Gf)) * Q := by ac_rfl
        have hR : (v * S) * (f * Q) = ((v * f) * S) * Q := by ac_rfl
        omega
      by_cases hgt : (v * f) * S < divFloor x Q * (Gv * Gf)
      · have hp := Int.mul_pos (by omega : 0 < divFloor x Q * (Gv * Gf) - (v * f) * S) hQ
        rw [Int.sub_mul] at hp; omega
      · omega
    · have hcl := Int.mul_le_mul_of_nonneg_right (le_divCeil_mul y Q hQ) (Int.le_of_lt hGprod)
      have hchain : ((v * f) * S) * Q ≤ (divCeil y Q * (Gv * Gf)) * Q := by
        have hL : (v * S) * (f * Q) = ((v * f) * S) * Q := by ac_rfl
        have hR : (divCeil y Q * Q) * (Gv * Gf) = (divCeil y Q * (Gv * Gf)) * Q := by ac_rfl
        omega
      by_cases hgt : divCeil y Q * (Gv * Gf) < (v * f) * S
      · have hp := Int.mul_pos (by omega : 0 < (v * f) * S - divCeil y Q * (Gv * Gf)) hQ
        rw [Int.sub_mul] at hp; omega
      · omega
  | inr hneg =>
    have ⟨hdldh, hdh0⟩ := hneg
    by_cases hdl_nonneg : 0 ≤ dl
    · have hdl0 : dl = 0 := by omega
      have hdh_eq0 : dh = 0 := by omega
      subst hdl0; subst hdh_eq0
      have hfQ0 : f * Q = 0 := by omega
      have hf0 : f = 0 := by
        by_cases hp : 0 < f
        · have := Int.mul_pos hp hQ; omega
        · by_cases hn : f < 0
          · have := Int.mul_pos (by omega : 0 < -f) hQ
            rw [Int.neg_mul] at this; omega
          · omega
      subst hf0
      unfold v26Pair
      have hz0 : (0 : Int) ≤ 0 := Int.le_refl 0
      simp only [hz0, ↓reduceIte]
      by_cases ha0 : 0 ≤ a <;> by_cases hb0 : 0 ≤ b <;>
        simp only [ha0, hb0, ↓reduceIte, Int.mul_zero] <;>
        unfold divFloor divCeil <;>
        simp only [Int.zero_ediv, Int.neg_zero, Int.zero_mul, Int.le_refl, and_self]
    · unfold v26Pair
      simp only [hdl_nonneg, ↓reduceIte]
      have hndl : 0 ≤ -dl := by omega
      have hndh : 0 ≤ -dh := by omega
      have hnfQ : 0 ≤ -(f * Q) := by
        have := Int.mul_nonneg hndh (Int.le_of_lt hGf)
        rw [Int.neg_mul] at this; omega
      let x := if 0 ≤ b then b * dl else b * dh
      let y := if 0 ≤ a then a * dh else a * dl
      change divFloor x Q ≤ divCeil y Q ∧
        divFloor x Q * (Gv * Gf) ≤ (v * f) * S ∧
        (v * f) * S ≤ divCeil y Q * (Gv * Gf)
      have hx_bound : x * (Gv * Gf) ≤ (v * S) * (f * Q) := by
        dsimp [x]
        by_cases hb : 0 ≤ b <;> simp only [hb, ↓reduceIte]
        · have h1 : (v * S) * (-(f * Q)) ≤ (b * Gv) * (-(f * Q)) :=
            Int.mul_le_mul_of_nonneg_right hv_hi hnfQ
          have h2 : (b * Gv) * (-(f * Q)) ≤ (b * Gv) * (-dl * Gf) :=
            Int.mul_le_mul_of_nonneg_left (by rw [Int.neg_mul]; omega)
              (Int.mul_nonneg hb (Int.le_of_lt hGv))
          have heq1 := neg_right_assoc_4 b dl Gv Gf
          have heq2 : (v * S) * (-(f * Q)) = -((v * S) * (f * Q)) := Int.mul_neg _ _
          omega
        · have hnb : 0 ≤ -b := by omega
          have hnvS : 0 ≤ -(v * S) := by
            have := Int.mul_nonneg hnb (Int.le_of_lt hGv)
            rw [Int.neg_mul] at this; omega
          have h1 : (-b * Gv) * (-dh * Gf) ≤ (-(v * S)) * (-dh * Gf) :=
            Int.mul_le_mul_of_nonneg_right (by rw [Int.neg_mul]; omega)
              (Int.mul_nonneg hndh (Int.le_of_lt hGf))
          have h2 : (-(v * S)) * (-dh * Gf) ≤ (-(v * S)) * (-(f * Q)) :=
            Int.mul_le_mul_of_nonneg_left (by rw [Int.neg_mul]; omega) hnvS
          have heq1 := neg_both_assoc_4 b dh Gv Gf
          have heq2 : (-(v * S)) * (-(f * Q)) = (v * S) * (f * Q) := Int.neg_mul_neg _ _
          omega
      have hy_bound : (v * S) * (f * Q) ≤ y * (Gv * Gf) := by
        dsimp [y]
        by_cases ha : 0 ≤ a <;> simp only [ha, ↓reduceIte]
        · have haGv : 0 ≤ a * Gv := Int.mul_nonneg ha (Int.le_of_lt hGv)
          have h1 : (a * Gv) * (-dh * Gf) ≤ (a * Gv) * (-(f * Q)) :=
            Int.mul_le_mul_of_nonneg_left (by rw [Int.neg_mul]; omega) haGv
          have h2 : (a * Gv) * (-(f * Q)) ≤ (v * S) * (-(f * Q)) :=
            Int.mul_le_mul_of_nonneg_right hv_lo hnfQ
          have heq1 := neg_right_assoc_4 a dh Gv Gf
          have heq2 : (v * S) * (-(f * Q)) = -((v * S) * (f * Q)) := Int.mul_neg _ _
          omega
        · have hna : 0 ≤ -a := by omega
          have h1 : (-(v * S)) * (-(f * Q)) ≤ (-a * Gv) * (-(f * Q)) :=
            Int.mul_le_mul_of_nonneg_right (by rw [Int.neg_mul]; omega) hnfQ
          have h2 : (-a * Gv) * (-(f * Q)) ≤ (-a * Gv) * (-dl * Gf) :=
            Int.mul_le_mul_of_nonneg_left (by rw [Int.neg_mul]; omega)
              (Int.mul_nonneg hna (Int.le_of_lt hGv))
          have heq1 := neg_both_assoc_4 a dl Gv Gf
          have heq2 : (-(v * S)) * (-(f * Q)) = (v * S) * (f * Q) := Int.neg_mul_neg _ _
          omega
      have hxy_scaled : x * (Gv * Gf) ≤ y * (Gv * Gf) := Int.le_trans hx_bound hy_bound
      have hGprod : 0 < Gv * Gf := Int.mul_pos hGv hGf
      have hxy : x ≤ y := by
        by_cases hgt : y < x
        · have hp := Int.mul_pos (by omega : 0 < x - y) hGprod
          rw [Int.sub_mul] at hp; omega
        · omega
      refine ⟨divFloor_le_divCeil hQ hxy, ?_, ?_⟩
      · have hfl := Int.mul_le_mul_of_nonneg_right (divFloor_mul_le x Q hQ) (Int.le_of_lt hGprod)
        have hchain : (divFloor x Q * (Gv * Gf)) * Q ≤ ((v * f) * S) * Q := by
          have hL : (divFloor x Q * Q) * (Gv * Gf) = (divFloor x Q * (Gv * Gf)) * Q := by ac_rfl
          have hR : (v * S) * (f * Q) = ((v * f) * S) * Q := by ac_rfl
          omega
        by_cases hgt : (v * f) * S < divFloor x Q * (Gv * Gf)
        · have hp := Int.mul_pos (by omega : 0 < divFloor x Q * (Gv * Gf) - (v * f) * S) hQ
          rw [Int.sub_mul] at hp; omega
        · omega
      · have hcl := Int.mul_le_mul_of_nonneg_right (le_divCeil_mul y Q hQ) (Int.le_of_lt hGprod)
        have hchain : ((v * f) * S) * Q ≤ (divCeil y Q * (Gv * Gf)) * Q := by
          have hL : (v * S) * (f * Q) = ((v * f) * S) * Q := by ac_rfl
          have hR : (divCeil y Q * Q) * (Gv * Gf) = (divCeil y Q * (Gv * Gf)) * Q := by ac_rfl
          omega
        by_cases hgt : divCeil y Q * (Gv * Gf) < (v * f) * S
        · have hp := Int.mul_pos (by omega : 0 < (v * f) * S - divCeil y Q * (Gv * Gf)) hQ
          rw [Int.sub_mul] at hp; omega
        · omega

private theorem iteratedFactorRestore_sound
    (Q S Gf dl dh f : Int)
    (hQ : 0 < Q) (hS : 0 < S) (hGf : 0 < Gf)
    (hsign : (0 ≤ dl ∧ dl ≤ dh) ∨ (dl ≤ dh ∧ dh ≤ 0))
    (hf_lo : dl * Gf ≤ f * Q) (hf_hi : f * Q ≤ dh * Gf) :
    ∀ (e : Nat) (iv : Int × Int) (Gv v : Int),
      0 < Gv →
      iv.1 ≤ iv.2 →
      iv.1 * Gv ≤ v * S →
      v * S ≤ iv.2 * Gv →
      let out := iteratedFactorRestore Q e iv dl dh
      0 < Gv * (Gf ^ e) ∧
      out.1 ≤ out.2 ∧
      out.1 * (Gv * (Gf ^ e)) ≤ (v * (f ^ e)) * S ∧
      (v * (f ^ e)) * S ≤ out.2 * (Gv * (Gf ^ e))
  | 0, iv, Gv, v, hGv, hiv, hlo, hhi => by
    simp only [iteratedFactorRestore, Int.pow_zero, Int.mul_one]
    exact ⟨hGv, hiv, hlo, hhi⟩
  | e + 1, iv, Gv, v, hGv, hiv, hlo, hhi => by
    simp only [iteratedFactorRestore]
    have ⟨hp_ord, hp_lo, hp_hi⟩ :=
      v26Pair_encloses_fixed_sign Q S Gv Gf iv.1 iv.2 v f dl dh
        hQ hS hGv hGf hiv hlo hhi hsign hf_lo hf_hi
    have ih := iteratedFactorRestore_sound Q S Gf dl dh f hQ hS hGf hsign hf_lo hf_hi
      e (v26Pair Q iv dl dh) (Gv * Gf) (v * f) (Int.mul_pos hGv hGf) hp_ord hp_lo hp_hi
    have hGeq : (Gv * Gf) * (Gf ^ e) = Gv * (Gf ^ (e + 1)) := by
      rw [Int.pow_succ]
      ac_rfl
    have hveq : (v * f) * (f ^ e) = v * (f ^ (e + 1)) := by
      rw [Int.pow_succ]
      ac_rfl
    rw [hGeq, hveq] at ih
    exact ih

/-- **Flagship 7 (`v26_factor_restoration_and_anchor_shift_enclosure`)**:
    Proves end-to-end enclosure of `kernel26.py` `shared()` column restoration:
    starting from Horner value `y` with symmetric error allowance `err ≥ 0` shifted by `2^s`
    (`v0 = ((y - err) * 2^s, (y + err) * 2^s)` enclosing `v_true`), restoring `e` factors of
    `(1 - X)` via `iteratedFactorRestore Q e v0 dl dh` (across BOTH `1 - X ≥ 0` for `q < 0`
    and `1 - X ≤ 0` for `q > 0`) and multiplying by positive anchor `X^h` enclosure `[al, ah]`
    (`0 ≤ al ≤ ah`) via `v26Pair Q · al ah` preserves valid interval ordering `out.1 ≤ out.2`
    and exact cross-multiplied containment of `v_true * f_1mX^e * f_Xh`. -/
private theorem pow2_nonneg_z : ∀ (s : Nat), (0 : Int) ≤ (2 : Int) ^ s
  | 0 => by decide
  | k + 1 => by
    rw [Int.pow_succ]
    exact Int.mul_nonneg (pow2_nonneg_z k) (by decide : (0 : Int) ≤ 2)

theorem v26_factor_restoration_and_anchor_shift_enclosure
    (Q S G0 Gf Ga : Int)
    (y err v_true f_1mX f_Xh dl dh al ah : Int)
    (s e : Nat)
    (hQ : 0 < Q) (hS : 0 < S) (hG0 : 0 < G0) (hGf : 0 < Gf) (hGa : 0 < Ga)
    (herr : 0 ≤ err)
    (hv_lo : ((y - err) * (2 : Int) ^ s) * G0 ≤ v_true * S)
    (hv_hi : v_true * S ≤ ((y + err) * (2 : Int) ^ s) * G0)
    (hsign_1mX : (0 ≤ dl ∧ dl ≤ dh) ∨ (dl ≤ dh ∧ dh ≤ 0))
    (hf_lo : dl * Gf ≤ f_1mX * Q) (hf_hi : f_1mX * Q ≤ dh * Gf)
    (hsign_Xh : 0 ≤ al ∧ al ≤ ah)
    (ha_lo : al * Ga ≤ f_Xh * Q) (ha_hi : f_Xh * Q ≤ ah * Ga) :
    let v0 := ((y - err) * (2 : Int) ^ s, (y + err) * (2 : Int) ^ s)
    let ve := iteratedFactorRestore Q e v0 dl dh
    let out := v26Pair Q ve al ah
    let G_tot := (G0 * (Gf ^ e)) * Ga
    ve.1 ≤ ve.2 ∧
    out.1 ≤ out.2 ∧
    out.1 * G_tot ≤ ((v_true * (f_1mX ^ e)) * f_Xh) * S ∧
    ((v_true * (f_1mX ^ e)) * f_Xh) * S ≤ out.2 * G_tot := by
  have h2s_pos : (0 : Int) ≤ (2 : Int) ^ s := pow2_nonneg_z s
  have hv0_ord : (y - err) * (2 : Int) ^ s ≤ (y + err) * (2 : Int) ^ s :=
    Int.mul_le_mul_of_nonneg_right (by omega) h2s_pos
  have ⟨hGe_pos, hve_ord, hve_lo, hve_hi⟩ :=
    iteratedFactorRestore_sound Q S Gf dl dh f_1mX hQ hS hGf hsign_1mX hf_lo hf_hi
      e ((y - err) * (2 : Int) ^ s, (y + err) * (2 : Int) ^ s) G0 v_true hG0 hv0_ord hv_lo hv_hi
  have ⟨hout_ord, hout_lo, hout_hi⟩ :=
    v26Pair_encloses_fixed_sign Q S (G0 * (Gf ^ e)) Ga
      (iteratedFactorRestore Q e ((y - err) * (2 : Int) ^ s, (y + err) * (2 : Int) ^ s) dl dh).1
      (iteratedFactorRestore Q e ((y - err) * (2 : Int) ^ s, (y + err) * (2 : Int) ^ s) dl dh).2
      (v_true * (f_1mX ^ e)) f_Xh al ah
      hQ hS hGe_pos hGa hve_ord hve_lo hve_hi (Or.inl hsign_Xh) ha_lo ha_hi
  exact ⟨hve_ord, hout_ord, hout_lo, hout_hi⟩

/-- Rescale raw Q128 signed numerator coordinate tuples `(N'_lo_i, N'_hi_i, N_true_i, z_i)`
    to root scale `u * S_raw` and multiply endpoints by grid `G` for exact integer comparison. -/
def hybridBoxCoords (u : Int) : List (Int × Int × Int × Int) → List (Int × Int × Int × Int)
  | [] => []
  | (Nl, Nh, Nt, z) :: tl => (u * Nl, u * Nh, Nt, z) :: hybridBoxCoords u tl

private def scaleBoxByGrid (G S_root : Int) :
    List (Int × Int × Int × Int) → List (Int × Int × Int × Int)
  | [] => []
  | (L, H, Nt, z) :: tl => (G * L, G * H, Nt * S_root, z) :: scaleBoxByGrid G S_root tl

private theorem farCoord_scale_pos (G D L H z : Int) (hG : 0 ≤ G) :
    farCoord (G * D) (G * L) (G * H) z = G * farCoord D L H z := by
  unfold farCoord maxZ
  have h1 : 99 * (G * H) - 12800 * (G * D) * z = G * (99 * H - 12800 * D * z) := by
    rw [Int.mul_sub]; congr 1 <;> ac_rfl
  have h2 : 12800 * (G * D) * z - 99 * (G * L) = G * (12800 * D * z - 99 * L) := by
    rw [Int.mul_sub]; congr 1 <;> ac_rfl
  rw [h1, h2]
  by_cases hab : 99 * H - 12800 * D * z ≤ 12800 * D * z - 99 * L
  · have hGab : G * (99 * H - 12800 * D * z) ≤ G * (12800 * D * z - 99 * L) :=
      Int.mul_le_mul_of_nonneg_left hab hG
    simp only [hab, hGab, ↓reduceIte]
  · simp only [hab, ↓reduceIte]
    by_cases hGab : G * (99 * H - 12800 * D * z) ≤ G * (12800 * D * z - 99 * L)
    · simp only [hGab, ↓reduceIte]
      have hG0 : G = 0 := by
        by_cases hGp : 0 < G
        · have := Int.mul_lt_mul_of_pos_left (by omega : 12800 * D * z - 99 * L < 99 * H - 12800 * D * z) hGp
          omega
        · omega
      subst hG0
      simp only [Int.zero_mul]
    · simp only [hGab, ↓reduceIte]

private theorem compactEndpointResSq_scale (G S_root D : Int) (hG : 0 ≤ G) :
    ∀ (bcs : List (Int × Int × Int × Int)),
      compactEndpointResSq (G * D) (scaleBoxByGrid G S_root bcs) =
        (G * G) * compactEndpointResSq D bcs
  | [] => by simp only [scaleBoxByGrid, compactEndpointResSq, Int.mul_zero]
  | (L, H, Nt, z) :: tl => by
    simp only [scaleBoxByGrid, compactEndpointResSq]
    rw [farCoord_scale_pos G D L H z hG, compactEndpointResSq_scale G S_root D hG tl, Int.mul_add]
    have h1 : (G * farCoord D L H z) * (G * farCoord D L H z) =
        (G * G) * (farCoord D L H z * farCoord D L H z) := by ac_rfl
    rw [h1]

private theorem vecNormSqSecond_scaleGrid (G S_root : Int) :
    ∀ (bcs : List (Int × Int × Int × Int)),
      vecNormSqSecond (boxInteriorCoords (scaleBoxByGrid G S_root bcs)) =
        vecNormSqSecond (boxInteriorCoords bcs)
  | [] => rfl
  | (_, _, _, z) :: tl => by
    simp only [scaleBoxByGrid, boxInteriorCoords, vecNormSqSecond,
      vecNormSqSecond_scaleGrid G S_root tl]

private theorem origErr_and_Sig_scale (S_root D_true : Int) :
    ∀ (bcs : List (Int × Int × Int × Int)) (G : Int),
      origErrSq128 (D_true * S_root) (boxInteriorCoords (scaleBoxByGrid G S_root bcs)) =
        (S_root * S_root) * origErrSq128 D_true (boxInteriorCoords bcs) ∧
      origSigSq (boxInteriorCoords (scaleBoxByGrid G S_root bcs)) =
        (S_root * S_root) * origSigSq (boxInteriorCoords bcs)
  | [], _ => by simp only [scaleBoxByGrid, boxInteriorCoords, origErrSq128, origSigSq, Int.mul_zero, and_self]
  | (L, H, Nt, z) :: tl, G => by
    simp only [scaleBoxByGrid, boxInteriorCoords, origErrSq128, origSigSq]
    have ⟨ih1, ih2⟩ := origErr_and_Sig_scale S_root D_true tl G
    rw [ih1, ih2, Int.mul_add, Int.mul_add]
    have h1 : (Nt * S_root - 128 * (D_true * S_root) * z) * (Nt * S_root - 128 * (D_true * S_root) * z) =
        (S_root * S_root) * ((Nt - 128 * D_true * z) * (Nt - 128 * D_true * z)) := by
      have hd : Nt * S_root - 128 * (D_true * S_root) * z = S_root * (Nt - 128 * D_true * z) := by
        rw [Int.mul_sub]; congr 1 <;> ac_rfl
      rw [hd]; ac_rfl
    have h2 : (Nt * S_root) * (Nt * S_root) = (S_root * S_root) * (Nt * Nt) := by ac_rfl
    rw [h1, h2]
    exact ⟨rfl, rfl⟩

private theorem hybridBoxCoords_interior (u : Int) :
    ∀ (rawCoords : List (Int × Int × Int × Int)),
      boxInteriorCoords (hybridBoxCoords u rawCoords) = boxInteriorCoords rawCoords
  | [] => rfl
  | (_, _, Nt, z) :: tl => by
    simp only [hybridBoxCoords, boxInteriorCoords, hybridBoxCoords_interior u tl]

private theorem allCoordsInBox_scaled_hybrid (G u S_raw : Int) (hu : 0 < u) :
    ∀ (rawCoords : List (Int × Int × Int × Int)),
      (∀ i : Nat, (hi : i < rawCoords.length) →
        (rawCoords[i]).1 * G ≤ (rawCoords[i]).2.2.1 * S_raw ∧
        (rawCoords[i]).2.2.1 * S_raw ≤ (rawCoords[i]).2.1 * G) →
      allCoordsInBox (scaleBoxByGrid G (u * S_raw) (hybridBoxCoords u rawCoords))
  | [], _ => trivial
  | (Nl, Nh, Nt, z) :: tl, hfn => by
    simp only [hybridBoxCoords, scaleBoxByGrid, allCoordsInBox]
    have ⟨hlo0, hhi0⟩ := hfn 0 (Nat.zero_lt_succ tl.length)
    simp only [List.getElem_cons_zero] at hlo0 hhi0
    have hlo : G * (u * Nl) ≤ Nt * (u * S_raw) := by
      have h1 := Int.mul_le_mul_of_nonneg_left hlo0 (Int.le_of_lt hu)
      have hL : u * (Nl * G) = G * (u * Nl) := by ac_rfl
      have hR : u * (Nt * S_raw) = Nt * (u * S_raw) := by ac_rfl
      omega
    have hhi : Nt * (u * S_raw) ≤ G * (u * Nh) := by
      have h1 := Int.mul_le_mul_of_nonneg_left hhi0 (Int.le_of_lt hu)
      have hL : u * (Nt * S_raw) = Nt * (u * S_raw) := by ac_rfl
      have hR : u * (Nh * G) = G * (u * Nh) := by ac_rfl
      omega
    refine ⟨⟨hlo, hhi⟩, allCoordsInBox_scaled_hybrid G u S_raw hu tl ?_⟩
    intro i hi
    have hi1 := hfn (i + 1) (Nat.succ_lt_succ hi)
    simp only [List.getElem_cons_succ] at hi1
    exact hi1

private theorem allCoordsInBox_to_index :
    ∀ (bcs : List (Int × Int × Int × Int)),
      allCoordsInBox bcs →
      ∀ i : Nat, (hi : i < bcs.length) → (bcs[i]).1 ≤ (bcs[i]).2.2.1 ∧ (bcs[i]).2.2.1 ≤ (bcs[i]).2.1
  | [], _, _, hi => absurd hi (Nat.not_lt_zero _)
  | (L, H, N, z) :: _, ⟨h0, _⟩, 0, _ => by
    simp only [List.getElem_cons_zero]
    exact h0
  | _ :: tl, ⟨_, htl⟩, i + 1, hi => by
    simp only [List.getElem_cons_succ]
    exact allCoordsInBox_to_index tl htl i (Nat.lt_of_succ_lt_succ hi)

/-- **Flagship 8 (`v26_hybrid_signed_refinement_box_sound`)**:
    Proves `kernel26.py` `hybrid(raw, d, s)` (`mixed` stage) soundness:
    retaining any valid wider denominator enclosure `[D_lo, D_hi]` at root scale `u * S_raw`
    (`D_lo * G ≤ D_true * (u * S_raw) ≤ D_hi * G`, `0 < D_lo`) while rescaling a tighter signed
    numerator enclosure `(N'_lo_i, N'_hi_i)` from `S_raw` (`N'_lo_i * G ≤ N_true_i * S_raw ≤ N'_hi_i * G`)
    by `u > 0` (`u = W * 2^64`) preserves exact common-scale containment AND guarantees that if the
    compact endpoint check passes on the hybrid box, then `0 < D_true` and
    `100 * origErrSq128 D_true (boxInteriorCoords rawCoords) ≤ origSigSq (boxInteriorCoords rawCoords)`! -/
theorem v26_hybrid_signed_refinement_box_sound
    (u S_raw G D_lo D_hi D_true : Int)
    (rawCoords : List (Int × Int × Int × Int))
    (hu : 0 < u) (hSraw : 0 < S_raw) (hG : 0 < G)
    (hDlo_pos : 0 < D_lo)
    (hD_lo : D_lo * G ≤ D_true * (u * S_raw))
    (hD_hi : D_true * (u * S_raw) ≤ D_hi * G)
    (hRaw : ∀ i : Nat, (hi : i < rawCoords.length) →
      (rawCoords[i]).1 * G ≤ (rawCoords[i]).2.2.1 * S_raw ∧
      (rawCoords[i]).2.2.1 * S_raw ≤ (rawCoords[i]).2.1 * G)
    (hEndLo : compactEndpointResSq D_lo (hybridBoxCoords u rawCoords) ≤
      compactRhsSq D_lo (boxInteriorCoords (hybridBoxCoords u rawCoords)))
    (hEndHi : compactEndpointResSq D_hi (hybridBoxCoords u rawCoords) ≤
      compactRhsSq D_hi (boxInteriorCoords (hybridBoxCoords u rawCoords))) :
    0 < D_true ∧
    100 * origErrSq128 D_true (boxInteriorCoords rawCoords) ≤
      origSigSq (boxInteriorCoords rawCoords) := by
  let S_root := u * S_raw
  have hSroot : 0 < S_root := Int.mul_pos hu hSraw
  have hDtrue_pos : 0 < D_true := by
    have h1 : 0 < D_lo * G := Int.mul_pos hDlo_pos hG
    have h2 : 0 < D_true * S_root := Int.lt_of_lt_of_le h1 hD_lo
    by_cases hle : D_true ≤ 0
    · have := Int.mul_nonpos_of_nonpos_of_nonneg hle (Int.le_of_lt hSroot); omega
    · omega
  let hbox := hybridBoxCoords u rawCoords
  let sbox := scaleBoxByGrid G S_root hbox
  have hall_sbox := allCoordsInBox_scaled_hybrid G u S_raw hu rawCoords hRaw
  have hGDlo_pos : 0 < G * D_lo := Int.mul_pos hG hDlo_pos
  have hGD_lo : G * D_lo ≤ D_true * S_root := by rw [Int.mul_comm G D_lo]; exact hD_lo
  have hGD_hi : D_true * S_root ≤ G * D_hi := by rw [Int.mul_comm G D_hi]; exact hD_hi
  have hRhs_scale : ∀ d : Int,
      compactRhsSq (G * d) (boxInteriorCoords sbox) =
        (G * G) * compactRhsSq d (boxInteriorCoords hbox) := by
    intro d
    unfold compactRhsSq
    rw [vecNormSqSecond_scaleGrid G S_root hbox]
    ac_rfl
  have hEndLo_s : compactEndpointResSq (G * D_lo) sbox ≤
      compactRhsSq (G * D_lo) (boxInteriorCoords sbox) := by
    rw [compactEndpointResSq_scale G S_root D_lo (Int.le_of_lt hG) hbox, hRhs_scale D_lo]
    exact Int.mul_le_mul_of_nonneg_left hEndLo (sq_nonneg_z G)
  have hEndHi_s : compactEndpointResSq (G * D_hi) sbox ≤
      compactRhsSq (G * D_hi) (boxInteriorCoords sbox) := by
    rw [compactEndpointResSq_scale G S_root D_hi (Int.le_of_lt hG) hbox, hRhs_scale D_hi]
    exact Int.mul_le_mul_of_nonneg_left hEndHi (sq_nonneg_z G)
  have hconv := (v26_compact_gate_endpoint_convexity_sound
    (G * D_lo) (D_true * S_root) (G * D_hi) sbox hGDlo_pos hGD_lo hGD_hi
    (allCoordsInBox_to_index sbox hall_sbox) hEndLo_s hEndHi_s).2.2
  have ⟨hErr_s, hSig_s⟩ := origErr_and_Sig_scale S_root D_true hbox G
  rw [hErr_s, hSig_s, hybridBoxCoords_interior u rawCoords] at hconv
  have hS2_pos : 0 < S_root * S_root := Int.mul_pos hSroot hSroot
  have hL : 100 * ((S_root * S_root) * origErrSq128 D_true (boxInteriorCoords rawCoords)) =
      (S_root * S_root) * (100 * origErrSq128 D_true (boxInteriorCoords rawCoords)) := by ac_rfl
  rw [hL] at hconv
  refine ⟨hDtrue_pos, ?_⟩
  by_cases hgt : origSigSq (boxInteriorCoords rawCoords) <
      100 * origErrSq128 D_true (boxInteriorCoords rawCoords)
  · have hp := Int.mul_pos hS2_pos
      (by omega : 0 < 100 * origErrSq128 D_true (boxInteriorCoords rawCoords) -
                      origSigSq (boxInteriorCoords rawCoords))
    rw [Int.mul_sub] at hp; omega
  · omega

-- ============================================================================
-- 6. Nonpositive-Denominator Trust-Boundary Witness & Neon v2.7 Causal Router
-- ============================================================================

/-- **Flagship 9 (`v26_nonpositive_denominator_breaks_gate_witness`)**:
    Constructive trust-boundary witness proving `0 < Dmin` is indispensable:
    (1) At `Dmin = Dmax = 0 ≤ 0` with exact-zero numerator `boxZero = [(0, 0, 0, 1)]` and nonzero
        proposal `z_1 = 1 ≠ 0`, both denominator endpoints pass `compactEndpointResSq ≤ compactRhsSq`
        (`0 ≤ 0`), falsely accepting a nonzero vector on an exact-zero signal;
    (2) At `[Dmin, Dmax] = [-1, 1]` (`Dmin ≤ 0`) with `boxPole = [(0, 0, 0, 0)]`, both endpoints
        `±1` pass `compactEndpointResSq ≤ compactRhsSq`, yet interior point `D_pole = 0 ∈ [-1, 1]`
        has vanishing denominator `128 * D_pole = 0`;
    (3) At `D_neg = -1 < 0, N_1 = -128, z_1 = 1`, the squared compact inequality holds
        (`128^2 ≤ (-1280)^2`), whereas the unsquared Lorentz-cone inequality
        `|99 * N_1 - 12800 * D_neg * z_1| ≤ 1280 * D_neg * |z_1|` is false (`¬ (128 ≤ -1280)`). -/
theorem v26_nonpositive_denominator_breaks_gate_witness :
    let boxZero : List (Int × Int × Int × Int) := [(0, 0, 0, 1)]
    let boxPole : List (Int × Int × Int × Int) := [(0, 0, 0, 0)]
    (compactEndpointResSq 0 boxZero ≤ compactRhsSq 0 (boxInteriorCoords boxZero) ∧
     origSigSq (boxInteriorCoords boxZero) = 0 ∧
     vecNormSqSecond (boxInteriorCoords boxZero) ≠ 0) ∧
    (compactEndpointResSq (-1) boxPole ≤ compactRhsSq (-1) (boxInteriorCoords boxPole) ∧
     compactEndpointResSq 1 boxPole ≤ compactRhsSq 1 (boxInteriorCoords boxPole) ∧
     (-1 : Int) ≤ 0 ∧ (0 : Int) ≤ 1 ∧ 128 * (0 : Int) = 0) ∧
    ((99 * (-128 : Int) - 12800 * (-1) * 1) * (99 * (-128) - 12800 * (-1) * 1) ≤
        (1280 * (-1 : Int)) * (1280 * (-1)) * (1 * 1) ∧
     ¬ (absZ (99 * (-128 : Int) - 12800 * (-1) * 1) ≤ 1280 * (-1) * absZ 1)) := by
  refine ⟨⟨by decide, by decide, by decide⟩, ⟨by decide, by decide, by decide, by decide, by decide⟩, ⟨by decide, by decide⟩⟩

/-- Optimistic tightened coordinate residual lower bound for Neon's v2.7 causal near-miss router:
    given degree-`m` interval `[L_i, H_i]` enclosing degree-18 interval `[L'_i, H'_i]` with
    inward tightening at most `Δ_i ≥ 0` and denominator shift at most `Δ_D ≥ 0` from `D_ref`,
    `optFarCoord D_ref Δ_D L_i H_i Δ_i z_i = max(0, farCoord D_ref L_i H_i z_i - 99 * Δ_i - 12800 * Δ_D * |z_i|)`. -/
def optFarCoord (D_ref Δ_D L H Δ_N z : Int) : Int :=
  maxZ 0 (farCoord D_ref L H z - 99 * Δ_N - 12800 * Δ_D * absZ z)

/-- Sum of squared optimistic tightened coordinate residuals over `(L_i, H_i, L'_i, H'_i, Δ_i, z_i)` tuples. -/
def v27OptResSq (D_ref Δ_D : Int) : List (Int × Int × Int × Int × Int × Int) → Int
  | [] => 0
  | (L, H, _, _, Δ_N, z) :: tl =>
    let t := optFarCoord D_ref Δ_D L H Δ_N z
    t * t + v27OptResSq D_ref Δ_D tl

/-- Extract degree-18 box coordinates `(L'_i, H'_i, L'_i, z_i)` for `compactEndpointResSq` / `compactRhsSq`. -/
def v27Deg18Box (zs : List Int) : List (Int × Int × Int × Int × Int × Int) → List (Int × Int × Int × Int)
  | [] => []
  | (_, _, L', H', _, z) :: tl =>
    match zs with
    | [] => (L', H', L', z) :: v27Deg18Box [] tl
    | z' :: ztl => (L', H', L', z') :: v27Deg18Box ztl tl

/-- Proposal-independent tightened width-gap sum `∑_i (99 * max(0, H_i - L_i - 2 * Δ_i))^2`
    bounding `4 * compactEndpointResSq D' deg18Box` from below for EVERY proposal `z'`! -/
def v27UniversalWidthSq : List (Int × Int × Int × Int × Int × Int) → Int
  | [] => 0
  | (L, H, _, _, Δ_N, _) :: tl =>
    let w := 99 * maxZ 0 (H - L - 2 * Δ_N)
    w * w + v27UniversalWidthSq tl

private theorem prod_two_absZ_bound (u z U : Int) (hu : absZ u ≤ U) :
    -(12800 * U * absZ z) ≤ 12800 * u * z ∧ 12800 * u * z ≤ 12800 * U * absZ z := by
  have h12800 : (0 : Int) ≤ 12800 := by decide
  unfold absZ at hu
  by_cases h0 : 0 ≤ u
  · simp only [h0, ↓reduceIte] at hu
    have h12800u : 0 ≤ 12800 * u := Int.mul_nonneg h12800 h0
    have ⟨hlo1, hhi1⟩ := mul_bound_absZ (12800 * u) z h12800u
    have hmul : (12800 * u) * absZ z ≤ (12800 * U) * absZ z :=
      Int.mul_le_mul_of_nonneg_right (Int.mul_le_mul_of_nonneg_left hu h12800) (absZ_nonneg z)
    exact ⟨Int.le_trans (Int.neg_le_neg hmul) hlo1, Int.le_trans hhi1 hmul⟩
  · simp only [h0, ↓reduceIte] at hu
    have hnu : 0 ≤ -u := by omega
    have h12800nu : 0 ≤ 12800 * (-u) := Int.mul_nonneg h12800 hnu
    have ⟨hlo2, hhi2⟩ := mul_bound_absZ (12800 * (-u)) z h12800nu
    have hmul : (12800 * (-u)) * absZ z ≤ (12800 * U) * absZ z :=
      Int.mul_le_mul_of_nonneg_right (Int.mul_le_mul_of_nonneg_left hu h12800) (absZ_nonneg z)
    have heq : (12800 * (-u)) * z = -(12800 * u * z) := by
      rw [Int.mul_neg, Int.neg_mul]
    rw [heq] at hlo2 hhi2
    have hleft : -(12800 * U * absZ z) ≤ 12800 * u * z := by
      have hn := Int.neg_le_neg (Int.le_trans hhi2 hmul)
      rwa [Int.neg_neg] at hn
    have hright : 12800 * u * z ≤ 12800 * U * absZ z := by
      have hn := Int.neg_le_neg (Int.le_trans (Int.neg_le_neg hmul) hlo2)
      rw [Int.neg_neg, Int.neg_neg] at hn
      exact hn
    exact ⟨hleft, hright⟩

private theorem optFarCoord_le_deg18_farCoord
    (D_ref D' Δ_D L H L' H' Δ_N z : Int)
    (hD_diff : absZ (D' - D_ref) ≤ Δ_D)
    (_hΔD : 0 ≤ Δ_D)
    (hL_tight : L' ≤ L + Δ_N)
    (hH_tight : H - Δ_N ≤ H')
    (hord' : L' ≤ H') :
    optFarCoord D_ref Δ_D L H Δ_N z ≤ farCoord D' L' H' z := by
  have hfar'_nn : 0 ≤ farCoord D' L' H' z :=
    (farCoord_nonneg_and_dominates D' L' H' L' z (Int.le_refl L') hord').1
  have ⟨hsh_lo, hsh_hi⟩ := prod_two_absZ_bound (D' - D_ref) z Δ_D hD_diff
  have hb1 : (99 * H - 12800 * D_ref * z) - 99 * Δ_N - 12800 * Δ_D * absZ z ≤
      99 * H' - 12800 * D' * z := by
    have hD_decomp : 12800 * D' * z = 12800 * D_ref * z + 12800 * (D' - D_ref) * z := by
      rw [Int.mul_sub, Int.sub_mul]; omega
    omega
  have hb2 : (12800 * D_ref * z - 99 * L) - 99 * Δ_N - 12800 * Δ_D * absZ z ≤
      12800 * D' * z - 99 * L' := by
    have hD_decomp : 12800 * D' * z = 12800 * D_ref * z + 12800 * (D' - D_ref) * z := by
      rw [Int.mul_sub, Int.sub_mul]; omega
    omega
  unfold optFarCoord maxZ
  have hsub_le : farCoord D_ref L H z - 99 * Δ_N - 12800 * Δ_D * absZ z ≤ farCoord D' L' H' z := by
    unfold farCoord maxZ
    by_cases hc1 : 99 * H - 12800 * D_ref * z ≤ 12800 * D_ref * z - 99 * L <;>
      simp only [hc1, ↓reduceIte]
    · exact Int.le_trans hb2 (le_maxZ_right _ _)
    · exact Int.le_trans hb1 (le_maxZ_left _ _)
  by_cases h0 : 0 ≤ farCoord D_ref L H z - 99 * Δ_N - 12800 * Δ_D * absZ z <;>
    simp only [h0, ↓reduceIte]
  · exact hsub_le
  · exact hfar'_nn

private theorem v27OptResSq_le_deg18 (D_ref D' Δ_D : Int)
    (hD_diff : absZ (D' - D_ref) ≤ Δ_D) (hΔD : 0 ≤ Δ_D) :
    ∀ (specs : List (Int × Int × Int × Int × Int × Int)),
      (∀ i : Nat, (hi : i < specs.length) →
        let s := specs[i]
        s.2.2.1 ≤ s.1 + s.2.2.2.2.1 ∧
        s.2.1 - s.2.2.2.2.1 ≤ s.2.2.2.1 ∧
        s.2.2.1 ≤ s.2.2.2.1) →
      v27OptResSq D_ref Δ_D specs ≤ compactEndpointResSq D' (v27Deg18Box [] specs)
  | [], _ => Int.le_refl 0
  | (L, H, L', H', Δ_N, z) :: tl, hfn => by
    simp only [v27OptResSq, v27Deg18Box, compactEndpointResSq]
    have ⟨hLt, hHt, hord⟩ := hfn 0 (Nat.zero_lt_succ tl.length)
    simp only [List.getElem_cons_zero] at hLt hHt hord
    have hle := optFarCoord_le_deg18_farCoord D_ref D' Δ_D L H L' H' Δ_N z hD_diff hΔD hLt hHt hord
    have hopt_nn : 0 ≤ optFarCoord D_ref Δ_D L H Δ_N z := le_maxZ_left 0 _
    have hsq := sq_mono_nonneg_z hopt_nn hle
    have ihtl := v27OptResSq_le_deg18 D_ref D' Δ_D hD_diff hΔD tl
      (fun i hi => by
        have h1 := hfn (i + 1) (Nat.succ_lt_succ hi)
        simp only [List.getElem_cons_succ] at h1
        exact h1)
    exact Int.add_le_add hsq ihtl

private theorem v27UniversalWidthSq_le_four_deg18 (D' : Int) :
    ∀ (specs : List (Int × Int × Int × Int × Int × Int)) (zs : List Int),
      (∀ i : Nat, (hi : i < specs.length) →
        let s := specs[i]
        s.2.2.1 ≤ s.1 + s.2.2.2.2.1 ∧
        s.2.1 - s.2.2.2.2.1 ≤ s.2.2.2.1 ∧
        s.2.2.1 ≤ s.2.2.2.1) →
      v27UniversalWidthSq specs ≤ 4 * compactEndpointResSq D' (v27Deg18Box zs specs)
  | [], _, _ => Int.le_refl 0
  | (L, H, L', H', Δ_N, z) :: tl, zs, hfn => by
    have ⟨hLt, hHt, hord⟩ := hfn 0 (Nat.zero_lt_succ tl.length)
    simp only [List.getElem_cons_zero] at hLt hHt hord
    have hwidth : maxZ 0 (H - L - 2 * Δ_N) ≤ H' - L' := by
      unfold maxZ
      by_cases h0 : 0 ≤ H - L - 2 * Δ_N <;> simp only [h0, ↓reduceIte] <;> omega
    let z_use := match zs with | [] => z | z' :: _ => z'
    let z_tl := match zs with | [] => [] | _ :: ztl => ztl
    have hbox_eq : v27Deg18Box zs ((L, H, L', H', Δ_N, z) :: tl) =
        (L', H', L', z_use) :: v27Deg18Box z_tl tl := by
      cases zs <;> rfl
    rw [hbox_eq]
    simp only [v27UniversalWidthSq, compactEndpointResSq]
    have hfar_twice : 99 * maxZ 0 (H - L - 2 * Δ_N) ≤ 2 * farCoord D' L' H' z_use := by
      unfold farCoord
      have ha := le_maxZ_left (99 * H' - 12800 * D' * z_use) (12800 * D' * z_use - 99 * L')
      have hb := le_maxZ_right (99 * H' - 12800 * D' * z_use) (12800 * D' * z_use - 99 * L')
      omega
    have hw_nn : 0 ≤ 99 * maxZ 0 (H - L - 2 * Δ_N) :=
      Int.mul_nonneg (by decide : (0 : Int) ≤ 99) (le_maxZ_left 0 _)
    have hsq := sq_mono_nonneg_z hw_nn hfar_twice
    have h4 : (2 * farCoord D' L' H' z_use) * (2 * farCoord D' L' H' z_use) =
        4 * (farCoord D' L' H' z_use * farCoord D' L' H' z_use) := by
      have ha : (2 * farCoord D' L' H' z_use) * (2 * farCoord D' L' H' z_use) =
          ((2 : Int) * 2) * (farCoord D' L' H' z_use * farCoord D' L' H' z_use) := by ac_rfl
      have hb : (2 : Int) * 2 = 4 := by decide
      rw [ha, hb]
    rw [h4] at hsq
    have ihtl := v27UniversalWidthSq_le_four_deg18 D' tl z_tl
      (fun i hi => by
        have h1 := hfn (i + 1) (Nat.succ_lt_succ hi)
        simp only [List.getElem_cons_succ] at h1
        exact h1)
    rw [Int.mul_add]
    exact Int.add_le_add hsq ihtl

/-- **Flagship 10 (`v27_causal_nearmiss_deg18_futility_sound`)**:
    Formalizes the mathematical backbone of Neon's v2.7 causal near-miss router:
    if a degree-`m` enclosure `[D_lo, D_hi] × ∏ [L_i, H_i]` encloses the degree-18 enclosure
    `[D'_lo, D'_hi] × ∏ [L'_i, H'_i]` (`0 < D_lo ≤ D'_lo ≤ D'_hi ≤ D_hi`) with inward endpoint
    tightening bounded by `Δ_D ≥ 0` (`D'_lo ≤ D_lo + Δ_D`, `D_hi - Δ_D ≤ D'_hi`) and `Δ_i ≥ 0`
    (`L'_i ≤ L_i + Δ_i`, `H_i - Δ_i ≤ H'_i`, `L'_i ≤ H'_i`):
    (1) **Per-proposal futility (lower or upper `D` endpoint)**: if either
        `(1280 * (D_lo + Δ_D))^2 * ‖z‖_2^2 < v27OptResSq D_lo Δ_D specs` OR
        `(1280 * D_hi)^2 * ‖z‖_2^2 < v27OptResSq D_hi Δ_D specs`, then the degree-18 2-endpoint
        compact gate CANNOT certify `z`; AND
    (2) **Proposal-independent universal width futility**: if
        `4 * (1280 * (D_lo + Δ_D))^2 * ZmaxSq < v27UniversalWidthSq specs`, then NO proposal
        `zs` whatsoever with `‖zs‖_2^2 ≤ ZmaxSq` (even if degree-18 midpoint rounding shifts `zs`!)
        can pass the degree-18 compact gate — proving routing directly to signed refinement loses
        ZERO degree-18 root rescues! -/
theorem v27_causal_nearmiss_deg18_futility_sound
    (D_lo D_hi D'_lo D'_hi Δ_D ZmaxSq : Int)
    (specs : List (Int × Int × Int × Int × Int × Int))
    (zs_any : List Int)
    (hDlo_pos : 0 < D_lo)
    (hD_nest : D_lo ≤ D'_lo ∧ D'_lo ≤ D'_hi ∧ D'_hi ≤ D_hi)
    (hΔD_nn : 0 ≤ Δ_D)
    (hD_tight : D'_lo ≤ D_lo + Δ_D ∧ D_hi - Δ_D ≤ D'_hi)
    (hSpecs : ∀ i : Nat, (hi : i < specs.length) →
      let s := specs[i]
      s.2.2.1 ≤ s.1 + s.2.2.2.2.1 ∧
      s.2.1 - s.2.2.2.2.1 ≤ s.2.2.2.1 ∧
      s.2.2.1 ≤ s.2.2.2.1) :
    let box18 := v27Deg18Box [] specs
    let box18_any := v27Deg18Box zs_any specs
    (((1280 * (D_lo + Δ_D)) * (1280 * (D_lo + Δ_D)) * vecNormSqSecond (boxInteriorCoords box18) <
        v27OptResSq D_lo Δ_D specs ∨
      (1280 * D_hi) * (1280 * D_hi) * vecNormSqSecond (boxInteriorCoords box18) <
        v27OptResSq D_hi Δ_D specs) →
      ¬ (compactEndpointResSq D'_lo box18 ≤ compactRhsSq D'_lo (boxInteriorCoords box18) ∧
         compactEndpointResSq D'_hi box18 ≤ compactRhsSq D'_hi (boxInteriorCoords box18))) ∧
    (vecNormSqSecond (boxInteriorCoords box18_any) ≤ ZmaxSq →
      4 * ((1280 * (D_lo + Δ_D)) * (1280 * (D_lo + Δ_D)) * ZmaxSq) < v27UniversalWidthSq specs →
      ¬ (compactEndpointResSq D'_lo box18_any ≤ compactRhsSq D'_lo (boxInteriorCoords box18_any))) := by
  have hD'lo_pos : 0 < D'_lo := Int.lt_of_lt_of_le hDlo_pos hD_nest.1
  have hD'lo_sq : (1280 * D'_lo) * (1280 * D'_lo) ≤ (1280 * (D_lo + Δ_D)) * (1280 * (D_lo + Δ_D)) :=
    sq_mono_nonneg_z (by omega) (by omega)
  refine ⟨?_, ?_⟩
  · intro hfut ⟨hpass_lo, hpass_hi⟩
    cases hfut with
    | inl hlo_fut =>
      have habs_lo : absZ (D'_lo - D_lo) ≤ Δ_D := by
        unfold absZ
        have h1 : 0 ≤ D'_lo - D_lo := by omega
        simp only [h1, ↓reduceIte]; omega
      have hopt_le := v27OptResSq_le_deg18 D_lo D'_lo Δ_D habs_lo hΔD_nn specs hSpecs
      have hrhs_le : compactRhsSq D'_lo (boxInteriorCoords (v27Deg18Box [] specs)) ≤
          (1280 * (D_lo + Δ_D)) * (1280 * (D_lo + Δ_D)) *
            vecNormSqSecond (boxInteriorCoords (v27Deg18Box [] specs)) := by
        unfold compactRhsSq
        exact Int.mul_le_mul_of_nonneg_right hD'lo_sq (vecNormSqSecond_nonneg _)
      omega
    | inr hhi_fut =>
      have habs_hi : absZ (D'_hi - D_hi) ≤ Δ_D := by
        unfold absZ
        by_cases h1 : 0 ≤ D'_hi - D_hi <;> simp only [h1, ↓reduceIte] <;> omega
      have hopt_le := v27OptResSq_le_deg18 D_hi D'_hi Δ_D habs_hi hΔD_nn specs hSpecs
      have hD'hi_sq : (1280 * D'_hi) * (1280 * D'_hi) ≤ (1280 * D_hi) * (1280 * D_hi) :=
        sq_mono_nonneg_z (by omega) (by omega)
      have hrhs_le : compactRhsSq D'_hi (boxInteriorCoords (v27Deg18Box [] specs)) ≤
          (1280 * D_hi) * (1280 * D_hi) *
            vecNormSqSecond (boxInteriorCoords (v27Deg18Box [] specs)) := by
        unfold compactRhsSq
        exact Int.mul_le_mul_of_nonneg_right hD'hi_sq (vecNormSqSecond_nonneg _)
      omega
  · intro hZmax hwidth_fut hpass_lo
    have huniv := v27UniversalWidthSq_le_four_deg18 D'_lo specs zs_any hSpecs
    have hrhs1 : compactRhsSq D'_lo (boxInteriorCoords (v27Deg18Box zs_any specs)) ≤
        (1280 * (D_lo + Δ_D)) * (1280 * (D_lo + Δ_D)) *
          vecNormSqSecond (boxInteriorCoords (v27Deg18Box zs_any specs)) := by
      unfold compactRhsSq
      exact Int.mul_le_mul_of_nonneg_right hD'lo_sq (vecNormSqSecond_nonneg _)
    have hrhs2 : (1280 * (D_lo + Δ_D)) * (1280 * (D_lo + Δ_D)) *
          vecNormSqSecond (boxInteriorCoords (v27Deg18Box zs_any specs)) ≤
        (1280 * (D_lo + Δ_D)) * (1280 * (D_lo + Δ_D)) * ZmaxSq :=
      Int.mul_le_mul_of_nonneg_left hZmax (sq_nonneg_z _)
    omega

end LanternV26AdaptiveMoments
