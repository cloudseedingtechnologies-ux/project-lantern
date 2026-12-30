/-!
# LanternCore.OutwardInterval — Constructive Lean v4.36.0 Proofs for Astra Lantern v2.4 (`PROOF.md` + `poly.py` + `numeric.py`)

Mechanizes outward signed interval arithmetic and the 32-corner delivered-word certification gate,
keeping **real-number / arbitrary-scale containment**, **integer execution bit-width**, and
**sealing soundness** explicitly separated as distinct theorems and distinct hypotheses:

  ### Layer A — Real-Number / Arbitrary-Scale Interval Containment & 32-Corner Gate
  1. `outward_signed_interval_mul_sound`:
     Full 4-endpoint (`min4`/`max4` of `l*dl, l*dh, h*dl, h*dh`) signed interval multiplication
     and outward `divFloor`/`divCeil` division by `Q > 0` soundly enclose `x * y` across ALL signs
     (including zero-straddling intervals) at arbitrary positive real-grid scales `S_x, S_y > 0`.
  2. `delta_pair_fixed_sign_sound_and_straddle_boundary`:
     Proves that `poly.py`'s 2-branch `delta_pair` shortcut computes the exact `outwardMul4`
     `min4`/`max4` enclosure whenever `[dl, dh]` has fixed sign (`0 ≤ dl ∨ dh ≤ 0`, matching
     `PROOF.md`: "Signs are fixed for nonzero q"), AND exhibits an explicit zero-straddling
     boundary witness (`[-10, 10] × [-1, 2]`) proving fixed-sign is a necessary hypothesis.
  3. `signed_linear_comb_enclosure_sound`:
     Outward signed linear combinations (`scale` + `dot` + symmetric allowance `± err` + outward
     `rounded(·, W)`) soundly enclose `val_true` at scale `S * W`.
  4. `box_32corner_delivered_word_rel_err_sound`:
     Exact equivalence `99 * (100 * ||U*N - D*z||_2^2 - ||U*N||_2^2) = ||99*U*N - 100*D*z||_2^2 - ||10*D*z||_2^2`
     plus constructive 1D parabola endpoint convexity + 4D Cauchy-Schwarz Lorentz-cone convexity,
     proving that testing the 2 endpoints of `D` × 2 endpoints of each `N_i` (covering all 32
     vertices of the 5D box in 8 coordinate maxima) certifies `0 < D` and
     `100 * ||z - y||_2^2 ≤ ||y||_2^2` at EVERY interior real/rational-scaled point `(D, N)` in
     the 5D box, and forces `z = 0` whenever `y = 0` lies in the certified box!

  ### Layer B — Explicitly Separated Integer Execution Bit-Width (`< 2^1023` Meter Cap)
  5. `outward_execution_width_1023bit_sound`:
     Pure bit-width theorem (independent of real containment and sealing): verifies `4^18 * 18! < 2^89`,
     shifted Horner slots `< 2^511`, unrounded Q192 × Q128 products `< 2^358 < 2^365`, lifted gate
     residuals `< 2^400`, and 4D squared gate accumulators `< 2^800 < 2^1023`.

  ### Layer C — Explicitly Separated Sealing Soundness & Composition (+ Honest Negative Witness)
  6. `separated_seal_containment_width_composition`:
     Explicitly separates `SealContainmentPremise`, `Gate32Certificate`, and `WidthExecutionPremise`:
     - `SealContainmentPremise` + `Gate32Certificate` ⇒ true relative error `100 * ||z - y||^2 ≤ ||y||^2`;
     - `WidthExecutionPremise` ⇒ all gate accumulators fit `1023` magnitude bits.
  7. `unsound_seal_passes_layout_and_gate_witness`:
     Constructive negative witness proving that `WidthExecutionPremise` + `Gate32Certificate`
     CANNOT substitute for `SealContainmentPremise` (`PROOF.md`: "Checksums and layout checks
     alone cannot prove that assumption").

Standing Policy:
  - Strictly Init-only (zero Mathlib).
  - Strictly constructive (`ZERO Classical.choice`, `ZERO sorryAx`, `ZERO native_decide`).
  - Zero warnings under `-DwarningAsError=true`.
-/

namespace LanternOutwardInterval

def absZ (x : Int) : Int := if 0 ≤ x then x else -x
def minZ (a b : Int) : Int := if a ≤ b then a else b
def maxZ (a b : Int) : Int := if a ≤ b then b else a

def min4 (a b c d : Int) : Int := minZ (minZ a b) (minZ c d)
def max4 (a b c d : Int) : Int := maxZ (maxZ a b) (maxZ c d)

/-- Outward floor division toward `-∞` for `Q > 0` (matching Python `a // Q` and `a >> 128`). -/
def divFloor (a Q : Int) : Int := a / Q

/-- Outward ceiling division toward `+∞` for `Q > 0` (matching Python `-((-b) // Q)`). -/
def divCeil (b Q : Int) : Int := -((-b) / Q)

/-- General 4-corner outward signed interval product rounded outward by `Q > 0`. -/
def outwardMul4 (Q : Int) (v d : Int × Int) : Int × Int :=
  let (l, h) := v
  let (dl, dh) := d
  let lo := min4 (l * dl) (l * dh) (h * dl) (h * dh)
  let hi := max4 (l * dl) (l * dh) (h * dl) (h * dh)
  (divFloor lo Q, divCeil hi Q)

/-- Exact 2-branch `delta_pair` from Astra v2.4 `poly.py` (lines 2–10, generalized from `2^128` to `Q`). -/
def deltaPairFast (Q : Int) (v : Int × Int) (dl dh : Int) : Int × Int :=
  let (l, h) := v
  if 0 ≤ dl then
    let a := if 0 ≤ l then l * dl else l * dh
    let b := if 0 ≤ h then h * dh else h * dl
    (divFloor a Q, divCeil b Q)
  else
    let a := if 0 ≤ h then h * dl else h * dh
    let b := if 0 ≤ l then l * dh else l * dl
    (divFloor a Q, divCeil b Q)

/-- Outward signed scalar-interval lower/upper products `c * [l, h]` (`numeric.py` `scale`). -/
def scaleLo (c l h : Int) : Int := if c < 0 then h * c else l * c
def scaleHi (c l h : Int) : Int := if c < 0 then l * c else h * c

/-- Lower endpoint of a signed linear combination of `(coeff, lo, hi, trueVal)` tuples. -/
def linCombLo : List (Int × Int × Int × Int) → Int
  | [] => 0
  | (c, l, h, _) :: ts => scaleLo c l h + linCombLo ts

/-- Upper endpoint of a signed linear combination of `(coeff, lo, hi, trueVal)` tuples. -/
def linCombHi : List (Int × Int × Int × Int) → Int
  | [] => 0
  | (c, l, h, _) :: ts => scaleHi c l h + linCombHi ts

/-- Exact true signed linear combination `∑ c_i * x_i`. -/
def linCombTrue : List (Int × Int × Int × Int) → Int
  | [] => 0
  | (c, _, _, x) :: ts => c * x + linCombTrue ts

/-- 4D integer vector (e.g., numerators `(N_1, N_2, N_3, N_4)` or lifted BF16 `z_i = 128 * lift(w_i)`). -/
structure Vec4 where
  x1 : Int
  x2 : Int
  x3 : Int
  x4 : Int
  deriving DecidableEq, Repr

/-- 5D true denominator + 4-numerator vector `(D, N_1, N_2, N_3, N_4)`. -/
structure Vec5 where
  d  : Int
  n  : Vec4
  deriving DecidableEq, Repr

/-- 5D enclosure box `[d_lo, d_hi] × ∏_{i=1}^4 [l_i, h_i]`. -/
structure Box5 where
  dLo : Int
  dHi : Int
  n1Lo : Int
  n1Hi : Int
  n2Lo : Int
  n2Hi : Int
  n3Lo : Int
  n3Hi : Int
  n4Lo : Int
  n4Hi : Int
  deriving DecidableEq, Repr

def normSq4 (v : Vec4) : Int :=
  v.x1 * v.x1 + v.x2 * v.x2 + v.x3 * v.x3 + v.x4 * v.x4

def dot4 (u v : Vec4) : Int :=
  u.x1 * v.x1 + u.x2 * v.x2 + u.x3 * v.x3 + u.x4 * v.x4

def relErrSqLHS (U D : Int) (n z : Vec4) : Int :=
  (U * n.x1 - D * z.x1) * (U * n.x1 - D * z.x1) +
  (U * n.x2 - D * z.x2) * (U * n.x2 - D * z.x2) +
  (U * n.x3 - D * z.x3) * (U * n.x3 - D * z.x3) +
  (U * n.x4 - D * z.x4) * (U * n.x4 - D * z.x4)

def relErrSqRHS (U : Int) (n : Vec4) : Int :=
  (U * n.x1) * (U * n.x1) +
  (U * n.x2) * (U * n.x2) +
  (U * n.x3) * (U * n.x3) +
  (U * n.x4) * (U * n.x4)

def coordMaxSq (U d l h zi : Int) : Int :=
  let a := 99 * U * l - 100 * d * zi
  let b := 99 * U * h - 100 * d * zi
  maxZ (a * a) (b * b)

def gateFaceLHS (U d : Int) (box : Box5) (z : Vec4) : Int :=
  coordMaxSq U d box.n1Lo box.n1Hi z.x1 +
  coordMaxSq U d box.n2Lo box.n2Hi z.x2 +
  coordMaxSq U d box.n3Lo box.n3Hi z.x3 +
  coordMaxSq U d box.n4Lo box.n4Hi z.x4

def gateFaceRHS (d : Int) (z : Vec4) : Int :=
  (10 * d * z.x1) * (10 * d * z.x1) +
  (10 * d * z.x2) * (10 * d * z.x2) +
  (10 * d * z.x3) * (10 * d * z.x3) +
  (10 * d * z.x4) * (10 * d * z.x4)

/-- Exact 32-corner gate predicate matching `numeric.py`'s `gate(box)`. -/
def Gate32Certificate (U : Int) (box : Box5) (z : Vec4) : Prop :=
  0 < box.dLo ∧
  gateFaceLHS U box.dLo box z ≤ gateFaceRHS box.dLo z ∧
  gateFaceLHS U box.dHi box z ≤ gateFaceRHS box.dHi z

/-- Explicitly separated Sealing Soundness Premise: `box` encloses true raw-row sums at scale `S > 0`. -/
def SealContainmentPremise (S : Int) (box : Box5) (truth : Vec5) : Prop :=
  0 < S ∧
  S * box.dLo  ≤ truth.d    ∧ truth.d    ≤ S * box.dHi  ∧
  S * box.n1Lo ≤ truth.n.x1 ∧ truth.n.x1 ≤ S * box.n1Hi ∧
  S * box.n2Lo ≤ truth.n.x2 ∧ truth.n.x2 ≤ S * box.n2Hi ∧
  S * box.n3Lo ≤ truth.n.x3 ∧ truth.n.x3 ≤ S * box.n3Hi ∧
  S * box.n4Lo ≤ truth.n.x4 ∧ truth.n.x4 ≤ S * box.n4Hi

/-- Integer magnitude bit-width cap predicate (`|x| < 2^bits`, matching `meter.py` `1023`-bit check). -/
def FitsMagBits (bits : Nat) (x : Int) : Prop :=
  absZ x < (2 : Int) ^ bits

/-- Explicitly separated Integer Execution Width Premise (`PROOF.md` §3: Q192 translated `< 2^237`, lifted BF16 `≤ 2^140`). -/
def WidthExecutionPremise (box : Box5) (z : Vec4) : Prop :=
  absZ box.dLo  < (2 : Int) ^ 237 ∧ absZ box.dHi  < (2 : Int) ^ 237 ∧
  absZ box.n1Lo < (2 : Int) ^ 237 ∧ absZ box.n1Hi < (2 : Int) ^ 237 ∧
  absZ box.n2Lo < (2 : Int) ^ 237 ∧ absZ box.n2Hi < (2 : Int) ^ 237 ∧
  absZ box.n3Lo < (2 : Int) ^ 237 ∧ absZ box.n3Hi < (2 : Int) ^ 237 ∧
  absZ box.n4Lo < (2 : Int) ^ 237 ∧ absZ box.n4Hi < (2 : Int) ^ 237 ∧
  absZ z.x1 ≤ (2 : Int) ^ 140 ∧ absZ z.x2 ≤ (2 : Int) ^ 140 ∧
  absZ z.x3 ≤ (2 : Int) ^ 140 ∧ absZ z.x4 ≤ (2 : Int) ^ 140

/-- Exact `W = 4^18 * 18!` denominator from Astra v2.4 `poly.py` / `PROOF.md`. -/
def factNat : Nat → Nat
  | 0 => 1
  | k + 1 => (k + 1) * factNat k

def W18 : Int := ((4 ^ 18 * factNat 18 : Nat) : Int)

-- ============================================================================
-- Constructive Private Lemmas
-- ============================================================================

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
  by_cases h : a ≤ b <;> simp only [h, ↓reduceIte]
  · exact ha
  · exact hb

private theorem maxZ_le {a b x : Int} (ha : a ≤ x) (hb : b ≤ x) : maxZ a b ≤ x := by
  unfold maxZ
  by_cases h : a ≤ b <;> simp only [h, ↓reduceIte]
  · exact hb
  · exact ha

private theorem sq_nonneg_z (x : Int) : 0 ≤ x * x := by
  by_cases h : 0 ≤ x
  · exact Int.mul_nonneg h h
  · have h2 : 0 ≤ -x := by omega
    rw [← Int.neg_mul_neg]
    exact Int.mul_nonneg h2 h2

private theorem absZ_nonneg (x : Int) : 0 ≤ absZ x := by
  unfold absZ
  by_cases h : 0 ≤ x <;> simp only [h, ↓reduceIte] <;> omega

private theorem absZ_sub_le (a b : Int) : absZ (a - b) ≤ absZ a + absZ b := by
  unfold absZ
  by_cases ha : 0 ≤ a <;> by_cases hb : 0 ≤ b <;> by_cases hab : 0 ≤ a - b <;>
    simp only [ha, hb, hab, ↓reduceIte] <;> omega

private theorem absZ_mul_exact (a b : Int) : absZ (a * b) = absZ a * absZ b := by
  by_cases ha : 0 ≤ a
  · by_cases hb : 0 ≤ b
    · have hab : 0 ≤ a * b := Int.mul_nonneg ha hb
      unfold absZ
      simp only [ha, hb, hab, ↓reduceIte]
    · have hnb : 0 ≤ -b := by omega
      have hprod : 0 ≤ a * (-b) := Int.mul_nonneg ha hnb
      rw [Int.mul_neg] at hprod
      unfold absZ
      simp only [ha, hb, ↓reduceIte]
      by_cases hab : 0 ≤ a * b
      · simp only [hab, ↓reduceIte]
        have hz : a * b = 0 := by omega
        rw [Int.mul_neg, hz]; omega
      · simp only [hab, ↓reduceIte]
        rw [Int.mul_neg]
  · by_cases hb : 0 ≤ b
    · have hna : 0 ≤ -a := by omega
      have hprod : 0 ≤ (-a) * b := Int.mul_nonneg hna hb
      rw [Int.neg_mul] at hprod
      unfold absZ
      simp only [ha, hb, ↓reduceIte]
      by_cases hab : 0 ≤ a * b
      · simp only [hab, ↓reduceIte]
        have hz : a * b = 0 := by omega
        rw [Int.neg_mul, hz]; omega
      · simp only [hab, ↓reduceIte]
        rw [Int.neg_mul]
    · have hna : 0 ≤ -a := by omega
      have hnb : 0 ≤ -b := by omega
      have hprod : 0 ≤ (-a) * (-b) := Int.mul_nonneg hna hnb
      rw [Int.neg_mul_neg] at hprod
      unfold absZ
      simp only [ha, hb, hprod, ↓reduceIte, Int.neg_mul_neg]

private theorem divFloor_mul_le (a Q : Int) (hQ : 0 < Q) : Q * divFloor a Q ≤ a := by
  unfold divFloor
  have h1 := Int.mul_ediv_add_emod a Q
  have h2 := Int.emod_nonneg a (by omega : Q ≠ 0)
  omega

private theorem le_divCeil_mul (b Q : Int) (hQ : 0 < Q) : b ≤ Q * divCeil b Q := by
  have h1 := divFloor_mul_le (-b) Q hQ
  unfold divCeil
  unfold divFloor at h1
  rw [Int.mul_neg]
  omega

private theorem mul_between_endpoints (A B u v : Int) (hA : A ≤ u) (hB : u ≤ B) :
    minZ (A * v) (B * v) ≤ u * v ∧ u * v ≤ maxZ (A * v) (B * v) := by
  by_cases hv : 0 ≤ v
  · have h1 : A * v ≤ u * v := Int.mul_le_mul_of_nonneg_right hA hv
    have h2 : u * v ≤ B * v := Int.mul_le_mul_of_nonneg_right hB hv
    exact ⟨Int.le_trans (minZ_le_left _ _) h1, Int.le_trans h2 (right_le_maxZ _ _)⟩
  · have hnv : 0 ≤ -v := by omega
    have h1 : A * (-v) ≤ u * (-v) := Int.mul_le_mul_of_nonneg_right hA hnv
    have h2 : u * (-v) ≤ B * (-v) := Int.mul_le_mul_of_nonneg_right hB hnv
    rw [Int.mul_neg, Int.mul_neg] at h1 h2
    have h1' : u * v ≤ A * v := by omega
    have h2' : B * v ≤ u * v := by omega
    exact ⟨Int.le_trans (minZ_le_right _ _) h2', Int.le_trans h1' (left_le_maxZ _ _)⟩

private theorem minZ_mul_pos_left (S a b : Int) (hS : 0 < S) :
    S * minZ a b = minZ (S * a) (S * b) := by
  unfold minZ
  by_cases hab : a ≤ b
  · have hSab : S * a ≤ S * b := Int.mul_le_mul_of_nonneg_left hab (by omega)
    simp only [hab, hSab, ↓reduceIte]
  · have hba : b < a := by omega
    have hSba : S * b < S * a := Int.mul_lt_mul_of_pos_left hba hS
    have hnSab : ¬ (S * a ≤ S * b) := by omega
    simp only [hab, hnSab, ↓reduceIte]

private theorem maxZ_mul_pos_left (S a b : Int) (hS : 0 < S) :
    S * maxZ a b = maxZ (S * a) (S * b) := by
  unfold maxZ
  by_cases hab : a ≤ b
  · have hSab : S * a ≤ S * b := Int.mul_le_mul_of_nonneg_left hab (by omega)
    simp only [hab, hSab, ↓reduceIte]
  · have hba : b < a := by omega
    have hSba : S * b < S * a := Int.mul_lt_mul_of_pos_left hba hS
    have hnSab : ¬ (S * a ≤ S * b) := by omega
    simp only [hab, hnSab, ↓reduceIte]

-- ============================================================================
-- Layer A.1: Outward Signed 4-Product Interval Multiplication Soundness
-- ============================================================================

/-- Soundness of outward 4-endpoint signed interval multiplication at arbitrary positive
    real-grid scales `S_x, S_y > 0` and rounding divisor `Q > 0`:
      (1) Unrounded `min4`/`max4` encloses `x * y` across all sign combinations,
      (2) Outward-rounded `outwardMul4 Q (l, h) (dl, dh)` encloses `x * y` at scale `S_x * S_y * Q`,
      (3) Returned endpoints remain ordered (`out_lo ≤ out_hi`). -/
theorem outward_signed_interval_mul_sound
    (S_x S_y Q l h dl dh x y : Int)
    (hSx : 0 < S_x) (hSy : 0 < S_y) (hQ : 0 < Q)
    (hx_lo : S_x * l ≤ x) (hx_hi : x ≤ S_x * h)
    (hy_lo : S_y * dl ≤ y) (hy_hi : y ≤ S_y * dh) :
    let lo4 := min4 (l * dl) (l * dh) (h * dl) (h * dh)
    let hi4 := max4 (l * dl) (l * dh) (h * dl) (h * dh)
    let out := outwardMul4 Q (l, h) (dl, dh)
    ((S_x * S_y) * lo4 ≤ x * y ∧ x * y ≤ (S_x * S_y) * hi4) ∧
    ((S_x * S_y * Q) * out.1 ≤ x * y ∧ x * y ≤ (S_x * S_y * Q) * out.2) ∧
    (out.1 ≤ out.2) := by
  dsimp only
  have hSxy : 0 < S_x * S_y := Int.mul_pos hSx hSy
  have hxy := mul_between_endpoints (S_x * l) (S_x * h) x y hx_lo hx_hi
  have hly :
      (S_x * S_y) * minZ (l * dl) (l * dh) ≤ (S_x * l) * y ∧
      (S_x * l) * y ≤ (S_x * S_y) * maxZ (l * dl) (l * dh) := by
    have hb := mul_between_endpoints (S_y * dl) (S_y * dh) y (S_x * l) hy_lo hy_hi
    have c1 : (S_y * dl) * (S_x * l) = (S_x * S_y) * (l * dl) := by ac_rfl
    have c2 : (S_y * dh) * (S_x * l) = (S_x * S_y) * (l * dh) := by ac_rfl
    have cy : y * (S_x * l) = (S_x * l) * y := Int.mul_comm y (S_x * l)
    rw [c1, c2, cy, ← minZ_mul_pos_left (S_x * S_y) _ _ hSxy,
        ← maxZ_mul_pos_left (S_x * S_y) _ _ hSxy] at hb
    exact hb
  have hhy :
      (S_x * S_y) * minZ (h * dl) (h * dh) ≤ (S_x * h) * y ∧
      (S_x * h) * y ≤ (S_x * S_y) * maxZ (h * dl) (h * dh) := by
    have hb := mul_between_endpoints (S_y * dl) (S_y * dh) y (S_x * h) hy_lo hy_hi
    have c1 : (S_y * dl) * (S_x * h) = (S_x * S_y) * (h * dl) := by ac_rfl
    have c2 : (S_y * dh) * (S_x * h) = (S_x * S_y) * (h * dh) := by ac_rfl
    have cy : y * (S_x * h) = (S_x * h) * y := Int.mul_comm y (S_x * h)
    rw [c1, c2, cy, ← minZ_mul_pos_left (S_x * S_y) _ _ hSxy,
        ← maxZ_mul_pos_left (S_x * S_y) _ _ hSxy] at hb
    exact hb
  have hlo4 : (S_x * S_y) * min4 (l * dl) (l * dh) (h * dl) (h * dh) ≤ x * y := by
    unfold min4
    rw [minZ_mul_pos_left (S_x * S_y) _ _ hSxy]
    have hm := le_minZ
      (Int.le_trans (minZ_le_left _ _) hly.1)
      (Int.le_trans (minZ_le_right _ _) hhy.1)
    exact Int.le_trans hm hxy.1
  have hhi4 : x * y ≤ (S_x * S_y) * max4 (l * dl) (l * dh) (h * dl) (h * dh) := by
    unfold max4
    rw [maxZ_mul_pos_left (S_x * S_y) _ _ hSxy]
    have hM := maxZ_le
      (Int.le_trans hly.2 (left_le_maxZ _ _))
      (Int.le_trans hhy.2 (right_le_maxZ _ _))
    exact Int.le_trans hxy.2 hM
  let lo4 := min4 (l * dl) (l * dh) (h * dl) (h * dh)
  let hi4 := max4 (l * dl) (l * dh) (h * dl) (h * dh)
  have hdf := divFloor_mul_le lo4 Q hQ
  have hdc := le_divCeil_mul hi4 Q hQ
  have hout_lo : (S_x * S_y * Q) * (outwardMul4 Q (l, h) (dl, dh)).1 ≤ x * y := by
    unfold outwardMul4
    have hm : (S_x * S_y) * (Q * divFloor lo4 Q) ≤ (S_x * S_y) * lo4 :=
      Int.mul_le_mul_of_nonneg_left hdf (by omega)
    have hassoc : (S_x * S_y) * (Q * divFloor lo4 Q) = (S_x * S_y * Q) * divFloor lo4 Q := by
      ac_rfl
    rw [← hassoc]
    exact Int.le_trans hm hlo4
  have hout_hi : x * y ≤ (S_x * S_y * Q) * (outwardMul4 Q (l, h) (dl, dh)).2 := by
    unfold outwardMul4
    have hm : (S_x * S_y) * hi4 ≤ (S_x * S_y) * (Q * divCeil hi4 Q) :=
      Int.mul_le_mul_of_nonneg_left hdc (by omega)
    have hassoc : (S_x * S_y) * (Q * divCeil hi4 Q) = (S_x * S_y * Q) * divCeil hi4 Q := by
      ac_rfl
    rw [← hassoc]
    exact Int.le_trans hhi4 hm
  have hSxyQ : 0 < S_x * S_y * Q := Int.mul_pos hSxy hQ
  have hord : (outwardMul4 Q (l, h) (dl, dh)).1 ≤ (outwardMul4 Q (l, h) (dl, dh)).2 := by
    by_cases hle : (outwardMul4 Q (l, h) (dl, dh)).1 ≤ (outwardMul4 Q (l, h) (dl, dh)).2
    · exact hle
    · have hgt : (outwardMul4 Q (l, h) (dl, dh)).2 < (outwardMul4 Q (l, h) (dl, dh)).1 := by omega
      have hbad := Int.mul_lt_mul_of_pos_left hgt hSxyQ
      omega
  exact ⟨⟨hlo4, hhi4⟩, ⟨hout_lo, hout_hi⟩, hord⟩

-- ============================================================================
-- Layer A.2: `poly.py` `delta_pair` Fixed-Sign Equivalence & Zero-Straddle Catch
-- ============================================================================

/-- (A) Whenever `l ≤ h`, `dl ≤ dh`, and `[dl, dh]` has fixed sign (`0 ≤ dl ∨ dh ≤ 0`,
        matching `PROOF.md`: "Signs are fixed for nonzero q"), `poly.py`'s 2-multiply
        `deltaPairFast` equals the full 4-product `outwardMul4` identically!
    (B) Honest boundary witness: when `[dl, dh]` straddles zero (`[-1, 2]`) and `[l, h] = [-10, 10]`,
        `outwardMul4 1 (-10, 10) (-1, 2) = (-20, 20)` contains `(-10) * 2 = -20`, whereas
        `deltaPairFast 1 (-10, 10) (-1, 2) = (-10, 10)` misses `-20`, proving fixed-sign is required! -/
private theorem min4_eq_of_le {m a b c d : Int}
    (hm : m = a ∨ m = b ∨ m = c ∨ m = d)
    (ha : m ≤ a) (hb : m ≤ b) (hc : m ≤ c) (hd : m ≤ d) :
    min4 a b c d = m := by
  have hge : m ≤ min4 a b c d := le_minZ (le_minZ ha hb) (le_minZ hc hd)
  have hle : min4 a b c d ≤ m := by
    unfold min4
    rcases hm with rfl | rfl | rfl | rfl
    · exact Int.le_trans (minZ_le_left _ _) (minZ_le_left _ _)
    · exact Int.le_trans (minZ_le_left _ _) (minZ_le_right _ _)
    · exact Int.le_trans (minZ_le_right _ _) (minZ_le_left _ _)
    · exact Int.le_trans (minZ_le_right _ _) (minZ_le_right _ _)
  omega

private theorem max4_eq_of_ge {M a b c d : Int}
    (hM : M = a ∨ M = b ∨ M = c ∨ M = d)
    (ha : a ≤ M) (hb : b ≤ M) (hc : c ≤ M) (hd : d ≤ M) :
    max4 a b c d = M := by
  have hle : max4 a b c d ≤ M := maxZ_le (maxZ_le ha hb) (maxZ_le hc hd)
  have hge : M ≤ max4 a b c d := by
    unfold max4
    rcases hM with rfl | rfl | rfl | rfl
    · exact Int.le_trans (left_le_maxZ _ _) (left_le_maxZ _ _)
    · exact Int.le_trans (right_le_maxZ _ _) (left_le_maxZ _ _)
    · exact Int.le_trans (left_le_maxZ _ _) (right_le_maxZ _ _)
    · exact Int.le_trans (right_le_maxZ _ _) (right_le_maxZ _ _)
  omega

theorem delta_pair_fixed_sign_sound_and_straddle_boundary
    (Q l h dl dh : Int)
    (hlh : l ≤ h) (hd : dl ≤ dh)
    (hsign : 0 ≤ dl ∨ dh ≤ 0) :
    (deltaPairFast Q (l, h) dl dh = outwardMul4 Q (l, h) (dl, dh)) ∧
    (outwardMul4 1 (-10, 10) (-1, 2) = (-20, 20) ∧
     deltaPairFast 1 (-10, 10) (-1) 2 = (-10, 10)) := by
  refine ⟨?_, by decide⟩
  unfold deltaPairFast outwardMul4
  dsimp only
  rcases hsign with hdl0 | hdh0
  · simp only [hdl0, ↓reduceIte]
    have hdh_nn : 0 ≤ dh := by omega
    by_cases hl0 : 0 ≤ l
    · have hh0 : 0 ≤ h := by omega
      simp only [hl0, hh0, ↓reduceIte]
      have h1 : l * dl ≤ l * dh := Int.mul_le_mul_of_nonneg_left hd hl0
      have h2 : l * dl ≤ h * dl := Int.mul_le_mul_of_nonneg_right hlh hdl0
      have h3 : h * dl ≤ h * dh := Int.mul_le_mul_of_nonneg_left hd hh0
      have h4 : l * dh ≤ h * dh := Int.mul_le_mul_of_nonneg_right hlh hdh_nn
      rw [min4_eq_of_le (Or.inl rfl) (Int.le_refl _) h1 h2 (by omega),
          max4_eq_of_ge (Or.inr (Or.inr (Or.inr rfl))) (by omega) h4 h3 (Int.le_refl _)]
    · simp only [hl0, ↓reduceIte]
      have hnl : 0 ≤ -l := by omega
      have h1 : l * dh ≤ l * dl := by
        have hm := Int.mul_le_mul_of_nonneg_left hd hnl
        rw [Int.neg_mul, Int.neg_mul] at hm; omega
      by_cases hh0 : 0 ≤ h
      · simp only [hh0, ↓reduceIte]
        have h2 : l * dl ≤ 0 := by
          have hm := Int.mul_nonneg hnl hdl0; rw [Int.neg_mul] at hm; omega
        have h3 : 0 ≤ h * dl := Int.mul_nonneg hh0 hdl0
        have h4 : h * dl ≤ h * dh := Int.mul_le_mul_of_nonneg_left hd hh0
        rw [min4_eq_of_le (Or.inr (Or.inl rfl)) h1 (Int.le_refl _) (by omega) (by omega),
            max4_eq_of_ge (Or.inr (Or.inr (Or.inr rfl))) (by omega) (by omega) h4 (Int.le_refl _)]
      · simp only [hh0, ↓reduceIte]
        have hnh : 0 ≤ -h := by omega
        have h2 : h * dh ≤ h * dl := by
          have hm := Int.mul_le_mul_of_nonneg_left hd hnh
          rw [Int.neg_mul, Int.neg_mul] at hm; omega
        have h3 : l * dh ≤ h * dh := Int.mul_le_mul_of_nonneg_right hlh hdh_nn
        have h4 : l * dl ≤ h * dl := Int.mul_le_mul_of_nonneg_right hlh hdl0
        rw [min4_eq_of_le (Or.inr (Or.inl rfl)) h1 (Int.le_refl _) (by omega) h3,
            max4_eq_of_ge (Or.inr (Or.inr (Or.inl rfl))) h4 (by omega) (Int.le_refl _) h2]
  · by_cases hdl0 : 0 ≤ dl
    · have hdl_z : dl = 0 := by omega
      have hdh_z : dh = 0 := by omega
      subst hdl_z; subst hdh_z
      simp only [Int.le_refl, ↓reduceIte, Int.mul_zero]
      by_cases hl0 : 0 ≤ l <;> by_cases hh0 : 0 ≤ h <;>
        simp only [hl0, hh0, ↓reduceIte] <;> rfl
    · simp only [hdl0, ↓reduceIte]
      have hndl : 0 ≤ -dl := by omega
      have hndh : 0 ≤ -dh := by omega
      by_cases hh0 : 0 ≤ h
      · simp only [hh0, ↓reduceIte]
        have h1 : h * dl ≤ h * dh := Int.mul_le_mul_of_nonneg_left hd hh0
        by_cases hl0 : 0 ≤ l
        · simp only [hl0, ↓reduceIte]
          have h2 : l * dl ≤ l * dh := Int.mul_le_mul_of_nonneg_left hd hl0
          have h3 : h * dl ≤ l * dl := by
            have hm := Int.mul_le_mul_of_nonneg_right hlh hndl
            rw [Int.mul_neg, Int.mul_neg] at hm; omega
          have h4 : h * dh ≤ l * dh := by
            have hm := Int.mul_le_mul_of_nonneg_right hlh hndh
            rw [Int.mul_neg, Int.mul_neg] at hm; omega
          rw [min4_eq_of_le (Or.inr (Or.inr (Or.inl rfl))) h3 (by omega) (Int.le_refl _) h1,
              max4_eq_of_ge (Or.inr (Or.inl rfl)) h2 (Int.le_refl _) (by omega) h4]
        · simp only [hl0, ↓reduceIte]
          have hnl : 0 ≤ -l := by omega
          have h2 : l * dh ≤ l * dl := by
            have hm := Int.mul_le_mul_of_nonneg_left hd hnl
            rw [Int.neg_mul, Int.neg_mul] at hm; omega
          have h3 : h * dh ≤ 0 := by
            have hm := Int.mul_nonneg hh0 hndh; rw [Int.mul_neg] at hm; omega
          have h4 : 0 ≤ l * dh := by
            have hm := Int.mul_nonneg hnl hndh; rw [Int.neg_mul_neg] at hm; exact hm
          rw [min4_eq_of_le (Or.inr (Or.inr (Or.inl rfl))) (by omega) (by omega) (Int.le_refl _) h1,
              max4_eq_of_ge (Or.inl rfl) (Int.le_refl _) h2 (by omega) (by omega)]
      · have hnl0 : ¬ (0 ≤ l) := by omega
        simp only [hh0, hnl0, ↓reduceIte]
        have hnl : 0 ≤ -l := by omega
        have hnh : 0 ≤ -h := by omega
        have h1 : l * dh ≤ l * dl := by
          have hm := Int.mul_le_mul_of_nonneg_left hd hnl
          rw [Int.neg_mul, Int.neg_mul] at hm; omega
        have h2 : h * dh ≤ h * dl := by
          have hm := Int.mul_le_mul_of_nonneg_left hd hnh
          rw [Int.neg_mul, Int.neg_mul] at hm; omega
        have h3 : h * dl ≤ l * dl := by
          have hm := Int.mul_le_mul_of_nonneg_right hlh hndl
          rw [Int.mul_neg, Int.mul_neg] at hm; omega
        have h4 : h * dh ≤ l * dh := by
          have hm := Int.mul_le_mul_of_nonneg_right hlh hndh
          rw [Int.mul_neg, Int.mul_neg] at hm; omega
        rw [min4_eq_of_le (Or.inr (Or.inr (Or.inr rfl))) (by omega) h4 h2 (Int.le_refl _),
            max4_eq_of_ge (Or.inl rfl) (Int.le_refl _) h1 h3 (by omega)]

-- ============================================================================
-- Layer A.3: Signed Linear Combination Enclosure Soundness
-- ============================================================================

private theorem scaleLoHi_sound (S c l h x : Int) (h1 : S * l ≤ x) (h2 : x ≤ S * h) :
    S * scaleLo c l h ≤ c * x ∧ c * x ≤ S * scaleHi c l h := by
  unfold scaleLo scaleHi
  by_cases hc : c < 0 <;> simp only [hc, ↓reduceIte]
  · have hnc : 0 ≤ -c := by omega
    have m1 : (S * l) * (-c) ≤ x * (-c) := Int.mul_le_mul_of_nonneg_right h1 hnc
    have m2 : x * (-c) ≤ (S * h) * (-c) := Int.mul_le_mul_of_nonneg_right h2 hnc
    rw [Int.mul_neg, Int.mul_neg] at m1 m2
    have a1 : (S * l) * c = S * (l * c) := by ac_rfl
    have a2 : (S * h) * c = S * (h * c) := by ac_rfl
    have ax : x * c = c * x := Int.mul_comm x c
    rw [a1, ax] at m1; rw [a2, ax] at m2
    exact ⟨by omega, by omega⟩
  · have hpc : 0 ≤ c := by omega
    have m1 : c * (S * l) ≤ c * x := Int.mul_le_mul_of_nonneg_left h1 hpc
    have m2 : c * x ≤ c * (S * h) := Int.mul_le_mul_of_nonneg_left h2 hpc
    have a1 : c * (S * l) = S * (l * c) := by ac_rfl
    have a2 : c * (S * h) = S * (h * c) := by ac_rfl
    rw [a1] at m1; rw [a2] at m2
    exact ⟨m1, m2⟩

private theorem linComb_unrounded_sound (S : Int) :
    ∀ (terms : List (Int × Int × Int × Int)),
      (∀ t, t ∈ terms → S * t.2.1 ≤ t.2.2.2 ∧ t.2.2.2 ≤ S * t.2.2.1) →
      S * linCombLo terms ≤ linCombTrue terms ∧ linCombTrue terms ≤ S * linCombHi terms
  | [], _ => by
    unfold linCombLo linCombHi linCombTrue
    rw [Int.mul_zero]
    exact ⟨Int.le_refl 0, Int.le_refl 0⟩
  | (c, l, h, x) :: ts, hall => by
    unfold linCombLo linCombHi linCombTrue
    have hhead := hall (c, l, h, x) (List.Mem.head ts)
    have hstep := scaleLoHi_sound S c l h x hhead.1 hhead.2
    have htail := linComb_unrounded_sound S ts (fun t ht => hall t (List.Mem.tail _ ht))
    rw [Int.mul_add, Int.mul_add]
    exact ⟨Int.add_le_add hstep.1 htail.1, Int.add_le_add hstep.2 htail.2⟩

private theorem absZ_le_bounds {d B : Int} (h : absZ d ≤ B) : -B ≤ d ∧ d ≤ B := by
  unfold absZ at h
  by_cases hd : 0 ≤ d <;> simp only [hd, ↓reduceIte] at h
  · exact ⟨by omega, h⟩
  · exact ⟨by omega, by omega⟩

/-- Soundness of outward signed linear combination + symmetric allowance `± err` + outward
    floor/ceil division by `W > 0` (`numeric.py` `dot` / `rounded`, `poly.py` Horner + `err`):
    encloses both `∑ c_i * x_i` at scale `S` and `val_true` at scale `S * W`! -/
theorem signed_linear_comb_enclosure_sound
    (S W err val_true : Int)
    (terms : List (Int × Int × Int × Int))
    (hS : 0 < S) (hW : 0 < W)
    (hterms : ∀ t, t ∈ terms → S * t.2.1 ≤ t.2.2.2 ∧ t.2.2.2 ≤ S * t.2.2.1)
    (herr : absZ (val_true - linCombTrue terms) ≤ S * err) :
    let lo := linCombLo terms
    let hi := linCombHi terms
    let out_lo := divFloor (lo - err) W
    let out_hi := divCeil (hi + err) W
    (S * lo ≤ linCombTrue terms ∧ linCombTrue terms ≤ S * hi) ∧
    ((S * W) * out_lo ≤ val_true ∧ val_true ≤ (S * W) * out_hi) := by
  dsimp only
  have hunr := linComb_unrounded_sound S terms hterms
  have hdiff := absZ_le_bounds herr
  have hv_lo : S * (linCombLo terms - err) ≤ val_true := by
    rw [Int.mul_sub]; omega
  have hv_hi : val_true ≤ S * (linCombHi terms + err) := by
    rw [Int.mul_add]; omega
  have hdf := divFloor_mul_le (linCombLo terms - err) W hW
  have hdc := le_divCeil_mul (linCombHi terms + err) W hW
  have hm_lo : (S * W) * divFloor (linCombLo terms - err) W ≤ S * (linCombLo terms - err) := by
    rw [Int.mul_assoc]
    exact Int.mul_le_mul_of_nonneg_left hdf (by omega)
  have hm_hi : S * (linCombHi terms + err) ≤ (S * W) * divCeil (linCombHi terms + err) W := by
    rw [Int.mul_assoc]
    exact Int.mul_le_mul_of_nonneg_left hdc (by omega)
  exact ⟨hunr, ⟨Int.le_trans hm_lo hv_lo, Int.le_trans hv_hi hm_hi⟩⟩

-- ============================================================================
-- Layer A.4: 32-Corner Box Delivered-Word Relative-Error Predicate (`100 ||z - y||^2 ≤ ||y||^2`)
-- ============================================================================

private theorem complete_square_1d (A B : Int) :
    (99 * A - 100 * B) * (99 * A - 100 * B) - (10 * B) * (10 * B) =
    99 * (100 * ((A - B) * (A - B)) - A * A) := by
  rw [Int.sub_mul (99 * A) (100 * B), Int.mul_sub (99 * A), Int.mul_sub (100 * B)]
  rw [Int.sub_mul A B, Int.mul_sub A A B, Int.mul_sub B A B]
  rw [Int.mul_sub 100, Int.mul_sub 100, Int.mul_sub 100]
  rw [Int.mul_sub 99]
  have c1 : 99 * A * (99 * A) = 9801 * (A * A) := by ac_rfl
  have c2 : 99 * A * (100 * B) = 9900 * (A * B) := by ac_rfl
  have c3 : 100 * B * (99 * A) = 9900 * (A * B) := by ac_rfl
  have c4 : 100 * B * (100 * B) = 10000 * (B * B) := by ac_rfl
  have c5 : 10 * B * (10 * B) = 100 * (B * B) := by ac_rfl
  have c6 : B * A = A * B := Int.mul_comm B A
  rw [c1, c2, c3, c4, c5, c6]
  omega

private theorem sq_le_max_endpoints (A B x : Int) (hlo : A ≤ x) (hhi : x ≤ B) :
    x * x ≤ maxZ (A * A) (B * B) := by
  by_cases hx : 0 ≤ x
  · have hB0 : 0 ≤ B := by omega
    have h1 : x * x ≤ B * B := by
      have s1 := Int.mul_le_mul_of_nonneg_left hhi hx
      have s2 := Int.mul_le_mul_of_nonneg_right hhi hB0
      exact Int.le_trans s1 s2
    exact Int.le_trans h1 (right_le_maxZ _ _)
  · have hnx : 0 ≤ -x := by omega
    have hnA : -x ≤ -A := by omega
    have hnA0 : 0 ≤ -A := by omega
    have h1 : (-x) * (-x) ≤ (-A) * (-A) := by
      have s1 := Int.mul_le_mul_of_nonneg_left hnA hnx
      have s2 := Int.mul_le_mul_of_nonneg_right hnA hnA0
      exact Int.le_trans s1 s2
    rw [Int.neg_mul_neg, Int.neg_mul_neg] at h1
    exact Int.le_trans h1 (left_le_maxZ _ _)

private theorem sq_lin_comb_1d (C u B v : Int) :
    (C * u - B * v) * (C * u - B * v) =
    (C * C) * (u * u) - (2 * B * C) * (u * v) + (B * B) * (v * v) := by
  rw [Int.sub_mul, Int.mul_sub, Int.mul_sub]
  have c1 : C * u * (C * u) = (C * C) * (u * u) := by ac_rfl
  have c2 : C * u * (B * v) = (B * C) * (u * v) := by ac_rfl
  have c3 : B * v * (C * u) = (B * C) * (u * v) := by ac_rfl
  have c4 : B * v * (B * v) = (B * B) * (v * v) := by ac_rfl
  have c5 : (2 * B * C) * (u * v) = 2 * ((B * C) * (u * v)) := by ac_rfl
  rw [c1, c2, c3, c4, c5]
  omega

private theorem cauchy_schwarz_4d (u v : Vec4) :
    (dot4 u v) * (dot4 u v) ≤ normSq4 u * normSq4 v := by
  let A := normSq4 u
  let B := dot4 u v
  let C := normSq4 v
  have hv1 := sq_nonneg_z v.x1
  have hv2 := sq_nonneg_z v.x2
  have hv3 := sq_nonneg_z v.x3
  have hv4 := sq_nonneg_z v.x4
  have hC_nn : 0 ≤ C := by dsimp only [C, normSq4]; omega
  by_cases hC0 : C = 0
  · have hz1 : v.x1 = 0 := by
      have hsq0 : v.x1 * v.x1 = 0 := by dsimp only [C, normSq4] at hC0; omega
      by_cases h : v.x1 = 0
      · exact h
      · by_cases hp : 0 < v.x1
        · have := Int.mul_pos hp hp; omega
        · have hn : 0 < -v.x1 := by omega
          have := Int.mul_pos hn hn; rw [Int.neg_mul_neg] at this; omega
    have hz2 : v.x2 = 0 := by
      have hsq0 : v.x2 * v.x2 = 0 := by dsimp only [C, normSq4] at hC0; omega
      by_cases h : v.x2 = 0
      · exact h
      · by_cases hp : 0 < v.x2
        · have := Int.mul_pos hp hp; omega
        · have hn : 0 < -v.x2 := by omega
          have := Int.mul_pos hn hn; rw [Int.neg_mul_neg] at this; omega
    have hz3 : v.x3 = 0 := by
      have hsq0 : v.x3 * v.x3 = 0 := by dsimp only [C, normSq4] at hC0; omega
      by_cases h : v.x3 = 0
      · exact h
      · by_cases hp : 0 < v.x3
        · have := Int.mul_pos hp hp; omega
        · have hn : 0 < -v.x3 := by omega
          have := Int.mul_pos hn hn; rw [Int.neg_mul_neg] at this; omega
    have hz4 : v.x4 = 0 := by
      have hsq0 : v.x4 * v.x4 = 0 := by dsimp only [C, normSq4] at hC0; omega
      by_cases h : v.x4 = 0
      · exact h
      · by_cases hp : 0 < v.x4
        · have := Int.mul_pos hp hp; omega
        · have hn : 0 < -v.x4 := by omega
          have := Int.mul_pos hn hn; rw [Int.neg_mul_neg] at this; omega
    have hB0 : B = 0 := by
      dsimp only [B, dot4]; rw [hz1, hz2, hz3, hz4]; omega
    change B * B ≤ A * C
    rw [hB0, hC0]; omega
  · have hCpos : 0 < C := by omega
    let w1 := C * u.x1 - B * v.x1
    let w2 := C * u.x2 - B * v.x2
    let w3 := C * u.x3 - B * v.x3
    let w4 := C * u.x4 - B * v.x4
    have hw_nn : 0 ≤ w1 * w1 + w2 * w2 + w3 * w3 + w4 * w4 := by
      have s1 := sq_nonneg_z w1
      have s2 := sq_nonneg_z w2
      have s3 := sq_nonneg_z w3
      have s4 := sq_nonneg_z w4
      omega
    have hw_id : w1 * w1 + w2 * w2 + w3 * w3 + w4 * w4 = C * (A * C - B * B) := by
      dsimp only [w1, w2, w3, w4]
      rw [sq_lin_comb_1d C u.x1 B v.x1, sq_lin_comb_1d C u.x2 B v.x2,
          sq_lin_comb_1d C u.x3 B v.x3, sq_lin_comb_1d C u.x4 B v.x4]
      have hA : (C * C) * (u.x1 * u.x1) + (C * C) * (u.x2 * u.x2) +
                (C * C) * (u.x3 * u.x3) + (C * C) * (u.x4 * u.x4) = (C * C) * A := by
        dsimp only [A, normSq4]
        simp only [Int.mul_add]
      have hB : (2 * B * C) * (u.x1 * v.x1) + (2 * B * C) * (u.x2 * v.x2) +
                (2 * B * C) * (u.x3 * v.x3) + (2 * B * C) * (u.x4 * v.x4) = (2 * B * C) * B := by
        dsimp only [B, dot4]
        simp only [Int.mul_add]
      have hCv : (B * B) * (v.x1 * v.x1) + (B * B) * (v.x2 * v.x2) +
                 (B * B) * (v.x3 * v.x3) + (B * B) * (v.x4 * v.x4) = (B * B) * C := by
        dsimp only [C, normSq4]
        simp only [Int.mul_add]
      have hR : C * (A * C - B * B) = (C * C) * A - (2 * B * C) * B + (B * B) * C := by
        rw [Int.mul_sub]
        have r1 : C * (A * C) = (C * C) * A := by ac_rfl
        have r2 : (2 * B * C) * B = 2 * (C * (B * B)) := by ac_rfl
        have r3 : (B * B) * C = C * (B * B) := Int.mul_comm (B * B) C
        rw [r1, r2, r3]
        omega
      omega
    rw [hw_id] at hw_nn
    change B * B ≤ A * C
    by_cases hle : B * B ≤ A * C
    · exact hle
    · have hneg : A * C - B * B < 0 := by omega
      have hbad := Int.mul_neg_of_pos_of_neg hCpos hneg
      omega

private theorem le_of_sq_le_sq_nonneg {P M : Int} (hM : 0 ≤ M) (hsq : P * P ≤ M * M) :
    P ≤ M := by
  by_cases hle : P ≤ M
  · exact hle
  · have hgt : M < P := by omega
    have hPpos : 0 < P := by omega
    have s1 : M * M ≤ M * P := Int.mul_le_mul_of_nonneg_left (by omega) hM
    have s2 : M * P < P * P := Int.mul_lt_mul_of_pos_right hgt hPpos
    omega

private theorem face_eval_sound
    (U S d : Int) (box : Box5) (n z : Vec4)
    (hS : 0 < S)
    (hn1 : S * box.n1Lo ≤ n.x1 ∧ n.x1 ≤ S * box.n1Hi)
    (hn2 : S * box.n2Lo ≤ n.x2 ∧ n.x2 ≤ S * box.n2Hi)
    (hn3 : S * box.n3Lo ≤ n.x3 ∧ n.x3 ≤ S * box.n3Hi)
    (hn4 : S * box.n4Lo ≤ n.x4 ∧ n.x4 ≤ S * box.n4Hi)
    (hU : 0 < U)
    (hface : gateFaceLHS U d box z ≤ gateFaceRHS d z) :
    let a : Vec4 :=
      ⟨99 * U * n.x1 - 100 * (S * d) * z.x1,
       99 * U * n.x2 - 100 * (S * d) * z.x2,
       99 * U * n.x3 - 100 * (S * d) * z.x3,
       99 * U * n.x4 - 100 * (S * d) * z.x4⟩
    normSq4 a ≤ (100 * (S * d) * (S * d)) * normSq4 z := by
  dsimp only
  have h99U : 0 ≤ 99 * U := by omega
  have b1 :
      (99 * U * n.x1 - 100 * (S * d) * z.x1) * (99 * U * n.x1 - 100 * (S * d) * z.x1) ≤
      (S * S) * coordMaxSq U d box.n1Lo box.n1Hi z.x1 := by
    have l1 : S * (99 * U * box.n1Lo - 100 * d * z.x1) ≤ 99 * U * n.x1 - 100 * (S * d) * z.x1 := by
      have m := Int.mul_le_mul_of_nonneg_left hn1.1 h99U
      rw [Int.mul_sub]
      have c1 : 99 * U * (S * box.n1Lo) = S * (99 * U * box.n1Lo) := by ac_rfl
      have c2 : S * (100 * d * z.x1) = 100 * (S * d) * z.x1 := by ac_rfl
      omega
    have u1 : 99 * U * n.x1 - 100 * (S * d) * z.x1 ≤ S * (99 * U * box.n1Hi - 100 * d * z.x1) := by
      have m := Int.mul_le_mul_of_nonneg_left hn1.2 h99U
      rw [Int.mul_sub]
      have c1 : 99 * U * (S * box.n1Hi) = S * (99 * U * box.n1Hi) := by ac_rfl
      have c2 : S * (100 * d * z.x1) = 100 * (S * d) * z.x1 := by ac_rfl
      omega
    have hsq := sq_le_max_endpoints _ _ _ l1 u1
    unfold coordMaxSq
    have hSS : 0 < S * S := Int.mul_pos hS hS
    rw [maxZ_mul_pos_left (S * S) _ _ hSS]
    have e1 : (S * (99 * U * box.n1Lo - 100 * d * z.x1)) * (S * (99 * U * box.n1Lo - 100 * d * z.x1)) =
        (S * S) * ((99 * U * box.n1Lo - 100 * d * z.x1) * (99 * U * box.n1Lo - 100 * d * z.x1)) := by ac_rfl
    have e2 : (S * (99 * U * box.n1Hi - 100 * d * z.x1)) * (S * (99 * U * box.n1Hi - 100 * d * z.x1)) =
        (S * S) * ((99 * U * box.n1Hi - 100 * d * z.x1) * (99 * U * box.n1Hi - 100 * d * z.x1)) := by ac_rfl
    rw [← e1, ← e2]
    exact hsq
  have b2 :
      (99 * U * n.x2 - 100 * (S * d) * z.x2) * (99 * U * n.x2 - 100 * (S * d) * z.x2) ≤
      (S * S) * coordMaxSq U d box.n2Lo box.n2Hi z.x2 := by
    have l1 : S * (99 * U * box.n2Lo - 100 * d * z.x2) ≤ 99 * U * n.x2 - 100 * (S * d) * z.x2 := by
      have m := Int.mul_le_mul_of_nonneg_left hn2.1 h99U
      rw [Int.mul_sub]
      have c1 : 99 * U * (S * box.n2Lo) = S * (99 * U * box.n2Lo) := by ac_rfl
      have c2 : S * (100 * d * z.x2) = 100 * (S * d) * z.x2 := by ac_rfl
      omega
    have u1 : 99 * U * n.x2 - 100 * (S * d) * z.x2 ≤ S * (99 * U * box.n2Hi - 100 * d * z.x2) := by
      have m := Int.mul_le_mul_of_nonneg_left hn2.2 h99U
      rw [Int.mul_sub]
      have c1 : 99 * U * (S * box.n2Hi) = S * (99 * U * box.n2Hi) := by ac_rfl
      have c2 : S * (100 * d * z.x2) = 100 * (S * d) * z.x2 := by ac_rfl
      omega
    have hsq := sq_le_max_endpoints _ _ _ l1 u1
    unfold coordMaxSq
    have hSS : 0 < S * S := Int.mul_pos hS hS
    rw [maxZ_mul_pos_left (S * S) _ _ hSS]
    have e1 : (S * (99 * U * box.n2Lo - 100 * d * z.x2)) * (S * (99 * U * box.n2Lo - 100 * d * z.x2)) =
        (S * S) * ((99 * U * box.n2Lo - 100 * d * z.x2) * (99 * U * box.n2Lo - 100 * d * z.x2)) := by ac_rfl
    have e2 : (S * (99 * U * box.n2Hi - 100 * d * z.x2)) * (S * (99 * U * box.n2Hi - 100 * d * z.x2)) =
        (S * S) * ((99 * U * box.n2Hi - 100 * d * z.x2) * (99 * U * box.n2Hi - 100 * d * z.x2)) := by ac_rfl
    rw [← e1, ← e2]
    exact hsq
  have b3 :
      (99 * U * n.x3 - 100 * (S * d) * z.x3) * (99 * U * n.x3 - 100 * (S * d) * z.x3) ≤
      (S * S) * coordMaxSq U d box.n3Lo box.n3Hi z.x3 := by
    have l1 : S * (99 * U * box.n3Lo - 100 * d * z.x3) ≤ 99 * U * n.x3 - 100 * (S * d) * z.x3 := by
      have m := Int.mul_le_mul_of_nonneg_left hn3.1 h99U
      rw [Int.mul_sub]
      have c1 : 99 * U * (S * box.n3Lo) = S * (99 * U * box.n3Lo) := by ac_rfl
      have c2 : S * (100 * d * z.x3) = 100 * (S * d) * z.x3 := by ac_rfl
      omega
    have u1 : 99 * U * n.x3 - 100 * (S * d) * z.x3 ≤ S * (99 * U * box.n3Hi - 100 * d * z.x3) := by
      have m := Int.mul_le_mul_of_nonneg_left hn3.2 h99U
      rw [Int.mul_sub]
      have c1 : 99 * U * (S * box.n3Hi) = S * (99 * U * box.n3Hi) := by ac_rfl
      have c2 : S * (100 * d * z.x3) = 100 * (S * d) * z.x3 := by ac_rfl
      omega
    have hsq := sq_le_max_endpoints _ _ _ l1 u1
    unfold coordMaxSq
    have hSS : 0 < S * S := Int.mul_pos hS hS
    rw [maxZ_mul_pos_left (S * S) _ _ hSS]
    have e1 : (S * (99 * U * box.n3Lo - 100 * d * z.x3)) * (S * (99 * U * box.n3Lo - 100 * d * z.x3)) =
        (S * S) * ((99 * U * box.n3Lo - 100 * d * z.x3) * (99 * U * box.n3Lo - 100 * d * z.x3)) := by ac_rfl
    have e2 : (S * (99 * U * box.n3Hi - 100 * d * z.x3)) * (S * (99 * U * box.n3Hi - 100 * d * z.x3)) =
        (S * S) * ((99 * U * box.n3Hi - 100 * d * z.x3) * (99 * U * box.n3Hi - 100 * d * z.x3)) := by ac_rfl
    rw [← e1, ← e2]
    exact hsq
  have b4 :
      (99 * U * n.x4 - 100 * (S * d) * z.x4) * (99 * U * n.x4 - 100 * (S * d) * z.x4) ≤
      (S * S) * coordMaxSq U d box.n4Lo box.n4Hi z.x4 := by
    have l1 : S * (99 * U * box.n4Lo - 100 * d * z.x4) ≤ 99 * U * n.x4 - 100 * (S * d) * z.x4 := by
      have m := Int.mul_le_mul_of_nonneg_left hn4.1 h99U
      rw [Int.mul_sub]
      have c1 : 99 * U * (S * box.n4Lo) = S * (99 * U * box.n4Lo) := by ac_rfl
      have c2 : S * (100 * d * z.x4) = 100 * (S * d) * z.x4 := by ac_rfl
      omega
    have u1 : 99 * U * n.x4 - 100 * (S * d) * z.x4 ≤ S * (99 * U * box.n4Hi - 100 * d * z.x4) := by
      have m := Int.mul_le_mul_of_nonneg_left hn4.2 h99U
      rw [Int.mul_sub]
      have c1 : 99 * U * (S * box.n4Hi) = S * (99 * U * box.n4Hi) := by ac_rfl
      have c2 : S * (100 * d * z.x4) = 100 * (S * d) * z.x4 := by ac_rfl
      omega
    have hsq := sq_le_max_endpoints _ _ _ l1 u1
    unfold coordMaxSq
    have hSS : 0 < S * S := Int.mul_pos hS hS
    rw [maxZ_mul_pos_left (S * S) _ _ hSS]
    have e1 : (S * (99 * U * box.n4Lo - 100 * d * z.x4)) * (S * (99 * U * box.n4Lo - 100 * d * z.x4)) =
        (S * S) * ((99 * U * box.n4Lo - 100 * d * z.x4) * (99 * U * box.n4Lo - 100 * d * z.x4)) := by ac_rfl
    have e2 : (S * (99 * U * box.n4Hi - 100 * d * z.x4)) * (S * (99 * U * box.n4Hi - 100 * d * z.x4)) =
        (S * S) * ((99 * U * box.n4Hi - 100 * d * z.x4) * (99 * U * box.n4Hi - 100 * d * z.x4)) := by ac_rfl
    rw [← e1, ← e2]
    exact hsq
  have hsum_lhs :
      normSq4
        ⟨99 * U * n.x1 - 100 * (S * d) * z.x1,
         99 * U * n.x2 - 100 * (S * d) * z.x2,
         99 * U * n.x3 - 100 * (S * d) * z.x3,
         99 * U * n.x4 - 100 * (S * d) * z.x4⟩ ≤
      (S * S) * gateFaceLHS U d box z := by
    unfold normSq4 gateFaceLHS
    simp only [Int.mul_add]
    omega
  have hSS_nn : 0 ≤ S * S := Int.mul_nonneg (by omega) (by omega)
  have hm_face : (S * S) * gateFaceLHS U d box z ≤ (S * S) * gateFaceRHS d z :=
    Int.mul_le_mul_of_nonneg_left hface hSS_nn
  have hrhs_eq : (S * S) * gateFaceRHS d z = (100 * (S * d) * (S * d)) * normSq4 z := by
    unfold gateFaceRHS normSq4
    simp only [Int.mul_add]
    have r1 : (S * S) * ((10 * d * z.x1) * (10 * d * z.x1)) = (100 * (S * d) * (S * d)) * (z.x1 * z.x1) := by ac_rfl
    have r2 : (S * S) * ((10 * d * z.x2) * (10 * d * z.x2)) = (100 * (S * d) * (S * d)) * (z.x2 * z.x2) := by ac_rfl
    have r3 : (S * S) * ((10 * d * z.x3) * (10 * d * z.x3)) = (100 * (S * d) * (S * d)) * (z.x3 * z.x3) := by ac_rfl
    have r4 : (S * S) * ((10 * d * z.x4) * (10 * d * z.x4)) = (100 * (S * d) * (S * d)) * (z.x4 * z.x4) := by ac_rfl
    rw [r1, r2, r3, r4]
  rw [hrhs_eq] at hm_face
  exact Int.le_trans hsum_lhs hm_face

private theorem conic_comb_1d (l1 l2 u1 u2 : Int) :
    (l1 * u1 + l2 * u2) * (l1 * u1 + l2 * u2) =
    (l1 * l1) * (u1 * u1) + (2 * l1 * l2) * (u1 * u2) + (l2 * l2) * (u2 * u2) := by
  rw [Int.add_mul, Int.mul_add, Int.mul_add]
  have c1 : l1 * u1 * (l1 * u1) = (l1 * l1) * (u1 * u1) := by ac_rfl
  have c2 : l1 * u1 * (l2 * u2) = (l1 * l2) * (u1 * u2) := by ac_rfl
  have c3 : l2 * u2 * (l1 * u1) = (l1 * l2) * (u1 * u2) := by ac_rfl
  have c4 : l2 * u2 * (l2 * u2) = (l2 * l2) * (u2 * u2) := by ac_rfl
  have c5 : (2 * l1 * l2) * (u1 * u2) = 2 * ((l1 * l2) * (u1 * u2)) := by ac_rfl
  rw [c1, c2, c3, c4, c5]
  omega

/-- Soundness of the 32-corner / 8-endpoint-maxima delivered-word gate (`PROOF.md` §4 & `numeric.py`):
    For ANY positive lift scale `U > 0` (`2^133`), ANY positive grid scale `S > 0`, ANY 5D box
    `box` passing `Gate32Certificate U box z`, and ANY interior real/rational-scaled point
    `truth = (D, N_1, N_2, N_3, N_4)` in `box`:
      (1) `0 < truth.d` (strictly positive denominator throughout the box),
      (2) `100 * relErrSqLHS U truth.d truth.n z ≤ relErrSqRHS U truth.n`
          (exact cleared-denominator form of `100 * ||z - y||_2^2 ≤ ||y||_2^2`), and
      (3) if `truth.n = ⟨0, 0, 0, 0⟩` (`y = 0`), then `z = ⟨0, 0, 0, 0⟩`! -/
theorem box_32corner_delivered_word_rel_err_sound
    (U S : Int) (box : Box5) (truth : Vec5) (z : Vec4)
    (hU : 0 < U)
    (hcont : SealContainmentPremise S box truth)
    (hgate : Gate32Certificate U box z) :
    (0 < truth.d) ∧
    (100 * relErrSqLHS U truth.d truth.n z ≤ relErrSqRHS U truth.n) ∧
    (truth.n = ⟨0, 0, 0, 0⟩ → z = ⟨0, 0, 0, 0⟩) := by
  rcases hcont with ⟨hS, hd_lo, hd_hi, hn1_lo, hn1_hi, hn2_lo, hn2_hi, hn3_lo, hn3_hi, hn4_lo, hn4_hi⟩
  rcases hgate with ⟨hdLo_pos, hfaceLo, hfaceHi⟩
  have hSdLo_pos : 0 < S * box.dLo := Int.mul_pos hS hdLo_pos
  have hD_pos : 0 < truth.d := by omega
  have hSdHi_pos : 0 < S * box.dHi := by omega
  let aLo : Vec4 :=
    ⟨99 * U * truth.n.x1 - 100 * (S * box.dLo) * z.x1,
     99 * U * truth.n.x2 - 100 * (S * box.dLo) * z.x2,
     99 * U * truth.n.x3 - 100 * (S * box.dLo) * z.x3,
     99 * U * truth.n.x4 - 100 * (S * box.dLo) * z.x4⟩
  let aHi : Vec4 :=
    ⟨99 * U * truth.n.x1 - 100 * (S * box.dHi) * z.x1,
     99 * U * truth.n.x2 - 100 * (S * box.dHi) * z.x2,
     99 * U * truth.n.x3 - 100 * (S * box.dHi) * z.x3,
     99 * U * truth.n.x4 - 100 * (S * box.dHi) * z.x4⟩
  let aMid : Vec4 :=
    ⟨99 * U * truth.n.x1 - 100 * truth.d * z.x1,
     99 * U * truth.n.x2 - 100 * truth.d * z.x2,
     99 * U * truth.n.x3 - 100 * truth.d * z.x3,
     99 * U * truth.n.x4 - 100 * truth.d * z.x4⟩
  have hfLo : normSq4 aLo ≤ (100 * (S * box.dLo) * (S * box.dLo)) * normSq4 z :=
    face_eval_sound U S box.dLo box truth.n z hS
      ⟨hn1_lo, hn1_hi⟩ ⟨hn2_lo, hn2_hi⟩ ⟨hn3_lo, hn3_hi⟩ ⟨hn4_lo, hn4_hi⟩ hU hfaceLo
  have hfHi : normSq4 aHi ≤ (100 * (S * box.dHi) * (S * box.dHi)) * normSq4 z :=
    face_eval_sound U S box.dHi box truth.n z hS
      ⟨hn1_lo, hn1_hi⟩ ⟨hn2_lo, hn2_hi⟩ ⟨hn3_lo, hn3_hi⟩ ⟨hn4_lo, hn4_hi⟩ hU hfaceHi
  have haMid_bound : normSq4 aMid ≤ (100 * truth.d * truth.d) * normSq4 z := by
    by_cases heqD : S * box.dLo = S * box.dHi
    · have hDeq : truth.d = S * box.dLo := by omega
      have haeq : aMid = aLo := by dsimp only [aMid, aLo]; rw [hDeq]
      rw [haeq, hDeq]
      exact hfLo
    · let l1 := S * box.dHi - truth.d
      let l2 := truth.d - S * box.dLo
      let Lam := l1 + l2
      have hl1 : 0 ≤ l1 := by dsimp only [l1]; omega
      have hl2 : 0 ≤ l2 := by dsimp only [l2]; omega
      have hLam_pos : 0 < Lam := by dsimp only [Lam, l1, l2]; omega
      have hLamD : l1 * (S * box.dLo) + l2 * (S * box.dHi) = Lam * truth.d := by
        dsimp only [Lam, l1, l2]
        rw [Int.sub_mul, Int.sub_mul, Int.add_mul, Int.sub_mul, Int.sub_mul]
        have c1 : (S * box.dHi) * (S * box.dLo) = (S * box.dLo) * (S * box.dHi) :=
          Int.mul_comm _ _
        have c2 : truth.d * (S * box.dLo) = (S * box.dLo) * truth.d := Int.mul_comm _ _
        have c3 : truth.d * (S * box.dHi) = (S * box.dHi) * truth.d := Int.mul_comm _ _
        omega
      have hc1 : l1 * aLo.x1 + l2 * aHi.x1 = Lam * aMid.x1 := by
        dsimp only [aLo, aHi, aMid]
        rw [Int.mul_sub, Int.mul_sub, Int.mul_sub]
        have m1 : l1 * (99 * U * truth.n.x1) + l2 * (99 * U * truth.n.x1) =
            Lam * (99 * U * truth.n.x1) := by
          dsimp only [Lam]; rw [Int.add_mul]
        have m2 : l1 * (100 * (S * box.dLo) * z.x1) + l2 * (100 * (S * box.dHi) * z.x1) =
            100 * (l1 * (S * box.dLo) + l2 * (S * box.dHi)) * z.x1 := by
          rw [Int.mul_add, Int.add_mul]
          have p1 : l1 * (100 * (S * box.dLo) * z.x1) = 100 * (l1 * (S * box.dLo)) * z.x1 := by ac_rfl
          have p2 : l2 * (100 * (S * box.dHi) * z.x1) = 100 * (l2 * (S * box.dHi)) * z.x1 := by ac_rfl
          rw [p1, p2]
        have m3 : 100 * (Lam * truth.d) * z.x1 = Lam * (100 * truth.d * z.x1) := by ac_rfl
        rw [hLamD, m3] at m2
        omega
      have hc2 : l1 * aLo.x2 + l2 * aHi.x2 = Lam * aMid.x2 := by
        dsimp only [aLo, aHi, aMid]
        rw [Int.mul_sub, Int.mul_sub, Int.mul_sub]
        have m1 : l1 * (99 * U * truth.n.x2) + l2 * (99 * U * truth.n.x2) =
            Lam * (99 * U * truth.n.x2) := by
          dsimp only [Lam]; rw [Int.add_mul]
        have m2 : l1 * (100 * (S * box.dLo) * z.x2) + l2 * (100 * (S * box.dHi) * z.x2) =
            100 * (l1 * (S * box.dLo) + l2 * (S * box.dHi)) * z.x2 := by
          rw [Int.mul_add, Int.add_mul]
          have p1 : l1 * (100 * (S * box.dLo) * z.x2) = 100 * (l1 * (S * box.dLo)) * z.x2 := by ac_rfl
          have p2 : l2 * (100 * (S * box.dHi) * z.x2) = 100 * (l2 * (S * box.dHi)) * z.x2 := by ac_rfl
          rw [p1, p2]
        have m3 : 100 * (Lam * truth.d) * z.x2 = Lam * (100 * truth.d * z.x2) := by ac_rfl
        rw [hLamD, m3] at m2
        omega
      have hc3 : l1 * aLo.x3 + l2 * aHi.x3 = Lam * aMid.x3 := by
        dsimp only [aLo, aHi, aMid]
        rw [Int.mul_sub, Int.mul_sub, Int.mul_sub]
        have m1 : l1 * (99 * U * truth.n.x3) + l2 * (99 * U * truth.n.x3) =
            Lam * (99 * U * truth.n.x3) := by
          dsimp only [Lam]; rw [Int.add_mul]
        have m2 : l1 * (100 * (S * box.dLo) * z.x3) + l2 * (100 * (S * box.dHi) * z.x3) =
            100 * (l1 * (S * box.dLo) + l2 * (S * box.dHi)) * z.x3 := by
          rw [Int.mul_add, Int.add_mul]
          have p1 : l1 * (100 * (S * box.dLo) * z.x3) = 100 * (l1 * (S * box.dLo)) * z.x3 := by ac_rfl
          have p2 : l2 * (100 * (S * box.dHi) * z.x3) = 100 * (l2 * (S * box.dHi)) * z.x3 := by ac_rfl
          rw [p1, p2]
        have m3 : 100 * (Lam * truth.d) * z.x3 = Lam * (100 * truth.d * z.x3) := by ac_rfl
        rw [hLamD, m3] at m2
        omega
      have hc4 : l1 * aLo.x4 + l2 * aHi.x4 = Lam * aMid.x4 := by
        dsimp only [aLo, aHi, aMid]
        rw [Int.mul_sub, Int.mul_sub, Int.mul_sub]
        have m1 : l1 * (99 * U * truth.n.x4) + l2 * (99 * U * truth.n.x4) =
            Lam * (99 * U * truth.n.x4) := by
          dsimp only [Lam]; rw [Int.add_mul]
        have m2 : l1 * (100 * (S * box.dLo) * z.x4) + l2 * (100 * (S * box.dHi) * z.x4) =
            100 * (l1 * (S * box.dLo) + l2 * (S * box.dHi)) * z.x4 := by
          rw [Int.mul_add, Int.add_mul]
          have p1 : l1 * (100 * (S * box.dLo) * z.x4) = 100 * (l1 * (S * box.dLo)) * z.x4 := by ac_rfl
          have p2 : l2 * (100 * (S * box.dHi) * z.x4) = 100 * (l2 * (S * box.dHi)) * z.x4 := by ac_rfl
          rw [p1, p2]
        have m3 : 100 * (Lam * truth.d) * z.x4 = Lam * (100 * truth.d * z.x4) := by ac_rfl
        rw [hLamD, m3] at m2
        omega
      have hz_nn : 0 ≤ normSq4 z := by
        unfold normSq4
        have z1 := sq_nonneg_z z.x1
        have z2 := sq_nonneg_z z.x2
        have z3 := sq_nonneg_z z.x3
        have z4 := sq_nonneg_z z.x4
        omega
      have haLo_nn : 0 ≤ normSq4 aLo := by
        unfold normSq4
        have s1 := sq_nonneg_z aLo.x1
        have s2 := sq_nonneg_z aLo.x2
        have s3 := sq_nonneg_z aLo.x3
        have s4 := sq_nonneg_z aLo.x4
        omega
      let M := 100 * (S * box.dLo) * (S * box.dHi) * normSq4 z
      have hM_nn : 0 ≤ M := by
        dsimp only [M]
        exact Int.mul_nonneg
          (Int.mul_nonneg (Int.mul_nonneg (by decide) (by omega)) (by omega)) hz_nn
      have hcs := cauchy_schwarz_4d aLo aHi
      have hprod_le : normSq4 aLo * normSq4 aHi ≤ M * M := by
        have p1 : normSq4 aLo * normSq4 aHi ≤
            normSq4 aLo * ((100 * (S * box.dHi) * (S * box.dHi)) * normSq4 z) :=
          Int.mul_le_mul_of_nonneg_left hfHi haLo_nn
        have hb2_nn : 0 ≤ (100 * (S * box.dHi) * (S * box.dHi)) * normSq4 z :=
          Int.mul_nonneg (Int.mul_nonneg (Int.mul_nonneg (by decide) (by omega)) (by omega)) hz_nn
        have p2 : normSq4 aLo * ((100 * (S * box.dHi) * (S * box.dHi)) * normSq4 z) ≤
            ((100 * (S * box.dLo) * (S * box.dLo)) * normSq4 z) *
            ((100 * (S * box.dHi) * (S * box.dHi)) * normSq4 z) :=
          Int.mul_le_mul_of_nonneg_right hfLo hb2_nn
        have p3 :
            ((100 * (S * box.dLo) * (S * box.dLo)) * normSq4 z) *
            ((100 * (S * box.dHi) * (S * box.dHi)) * normSq4 z) = M * M := by
          dsimp only [M]; ac_rfl
        rw [p3] at p2
        exact Int.le_trans p1 p2
      have hdot_le : dot4 aLo aHi ≤ M :=
        le_of_sq_le_sq_nonneg hM_nn (Int.le_trans hcs hprod_le)
      have hexp :
          (Lam * Lam) * normSq4 aMid =
          (l1 * l1) * normSq4 aLo + (2 * l1 * l2) * dot4 aLo aHi + (l2 * l2) * normSq4 aHi := by
        unfold normSq4 dot4
        have q1 : (Lam * Lam) * (aMid.x1 * aMid.x1) = (Lam * aMid.x1) * (Lam * aMid.x1) := by ac_rfl
        have q2 : (Lam * Lam) * (aMid.x2 * aMid.x2) = (Lam * aMid.x2) * (Lam * aMid.x2) := by ac_rfl
        have q3 : (Lam * Lam) * (aMid.x3 * aMid.x3) = (Lam * aMid.x3) * (Lam * aMid.x3) := by ac_rfl
        have q4 : (Lam * Lam) * (aMid.x4 * aMid.x4) = (Lam * aMid.x4) * (Lam * aMid.x4) := by ac_rfl
        simp only [Int.mul_add]
        rw [q1, q2, q3, q4, ← hc1, ← hc2, ← hc3, ← hc4]
        rw [conic_comb_1d l1 l2 aLo.x1 aHi.x1, conic_comb_1d l1 l2 aLo.x2 aHi.x2,
            conic_comb_1d l1 l2 aLo.x3 aHi.x3, conic_comb_1d l1 l2 aLo.x4 aHi.x4]
        omega
      have ht1 : (l1 * l1) * normSq4 aLo ≤
          (l1 * l1) * ((100 * (S * box.dLo) * (S * box.dLo)) * normSq4 z) :=
        Int.mul_le_mul_of_nonneg_left hfLo (sq_nonneg_z l1)
      have ht2 : (2 * l1 * l2) * dot4 aLo aHi ≤ (2 * l1 * l2) * M :=
        Int.mul_le_mul_of_nonneg_left hdot_le
          (Int.mul_nonneg (Int.mul_nonneg (by decide) hl1) hl2)
      have ht3 : (l2 * l2) * normSq4 aHi ≤
          (l2 * l2) * ((100 * (S * box.dHi) * (S * box.dHi)) * normSq4 z) :=
        Int.mul_le_mul_of_nonneg_left hfHi (sq_nonneg_z l2)
      have hrhs_comb :
          (l1 * l1) * ((100 * (S * box.dLo) * (S * box.dLo)) * normSq4 z) +
          (2 * l1 * l2) * M +
          (l2 * l2) * ((100 * (S * box.dHi) * (S * box.dHi)) * normSq4 z) =
          (Lam * Lam) * ((100 * truth.d * truth.d) * normSq4 z) := by
        dsimp only [M]
        have f1 : (l1 * l1) * ((100 * (S * box.dLo) * (S * box.dLo)) * normSq4 z) =
            100 * ((l1 * (S * box.dLo)) * (l1 * (S * box.dLo))) * normSq4 z := by ac_rfl
        have f2 : (2 * l1 * l2) * (100 * (S * box.dLo) * (S * box.dHi) * normSq4 z) =
            100 * ((2 * (l1 * (S * box.dLo))) * (l2 * (S * box.dHi))) * normSq4 z := by ac_rfl
        have f3 : (l2 * l2) * ((100 * (S * box.dHi) * (S * box.dHi)) * normSq4 z) =
            100 * ((l2 * (S * box.dHi)) * (l2 * (S * box.dHi))) * normSq4 z := by ac_rfl
        rw [f1, f2, f3]
        have hsqD :
            (l1 * (S * box.dLo) + l2 * (S * box.dHi)) *
            (l1 * (S * box.dLo) + l2 * (S * box.dHi)) =
            (l1 * (S * box.dLo)) * (l1 * (S * box.dLo)) +
            (2 * (l1 * (S * box.dLo))) * (l2 * (S * box.dHi)) +
            (l2 * (S * box.dHi)) * (l2 * (S * box.dHi)) := by
          rw [Int.add_mul, Int.mul_add, Int.mul_add]
          have g1 : (l2 * (S * box.dHi)) * (l1 * (S * box.dLo)) =
              (l1 * (S * box.dLo)) * (l2 * (S * box.dHi)) := Int.mul_comm _ _
          have g2 : (2 * (l1 * (S * box.dLo))) * (l2 * (S * box.dHi)) =
              2 * ((l1 * (S * box.dLo)) * (l2 * (S * box.dHi))) := by ac_rfl
          rw [g1, g2]
          omega
        rw [hLamD] at hsqD
        have f4 : (Lam * Lam) * ((100 * truth.d * truth.d) * normSq4 z) =
            100 * ((Lam * truth.d) * (Lam * truth.d)) * normSq4 z := by ac_rfl
        rw [f4, hsqD]
        simp only [Int.add_mul, Int.mul_add]
      have hLam_le : (Lam * Lam) * normSq4 aMid ≤ (Lam * Lam) * ((100 * truth.d * truth.d) * normSq4 z) := by
        rw [hexp, ← hrhs_comb]
        omega
      have hLam2_pos : 0 < Lam * Lam := Int.mul_pos hLam_pos hLam_pos
      by_cases hok : normSq4 aMid ≤ (100 * truth.d * truth.d) * normSq4 z
      · exact hok
      · have hgt : (100 * truth.d * truth.d) * normSq4 z < normSq4 aMid := by omega
        have hbad := Int.mul_lt_mul_of_pos_left hgt hLam2_pos
        omega
  have hrel : 100 * relErrSqLHS U truth.d truth.n z ≤ relErrSqRHS U truth.n := by
    have id1 := complete_square_1d (U * truth.n.x1) (truth.d * z.x1)
    have id2 := complete_square_1d (U * truth.n.x2) (truth.d * z.x2)
    have id3 := complete_square_1d (U * truth.n.x3) (truth.d * z.x3)
    have id4 := complete_square_1d (U * truth.n.x4) (truth.d * z.x4)
    have a1 : 99 * (U * truth.n.x1) - 100 * (truth.d * z.x1) = aMid.x1 := by
      dsimp only [aMid]; rw [← Int.mul_assoc, ← Int.mul_assoc]
    have a2 : 99 * (U * truth.n.x2) - 100 * (truth.d * z.x2) = aMid.x2 := by
      dsimp only [aMid]; rw [← Int.mul_assoc, ← Int.mul_assoc]
    have a3 : 99 * (U * truth.n.x3) - 100 * (truth.d * z.x3) = aMid.x3 := by
      dsimp only [aMid]; rw [← Int.mul_assoc, ← Int.mul_assoc]
    have a4 : 99 * (U * truth.n.x4) - 100 * (truth.d * z.x4) = aMid.x4 := by
      dsimp only [aMid]; rw [← Int.mul_assoc, ← Int.mul_assoc]
    rw [a1] at id1
    rw [a2] at id2
    rw [a3] at id3
    rw [a4] at id4
    have h10z :
        (10 * (truth.d * z.x1)) * (10 * (truth.d * z.x1)) +
        (10 * (truth.d * z.x2)) * (10 * (truth.d * z.x2)) +
        (10 * (truth.d * z.x3)) * (10 * (truth.d * z.x3)) +
        (10 * (truth.d * z.x4)) * (10 * (truth.d * z.x4)) =
        (100 * truth.d * truth.d) * normSq4 z := by
      unfold normSq4
      simp only [Int.mul_add]
      have r1 : (10 * (truth.d * z.x1)) * (10 * (truth.d * z.x1)) = (100 * truth.d * truth.d) * (z.x1 * z.x1) := by ac_rfl
      have r2 : (10 * (truth.d * z.x2)) * (10 * (truth.d * z.x2)) = (100 * truth.d * truth.d) * (z.x2 * z.x2) := by ac_rfl
      have r3 : (10 * (truth.d * z.x3)) * (10 * (truth.d * z.x3)) = (100 * truth.d * truth.d) * (z.x3 * z.x3) := by ac_rfl
      have r4 : (10 * (truth.d * z.x4)) * (10 * (truth.d * z.x4)) = (100 * truth.d * truth.d) * (z.x4 * z.x4) := by ac_rfl
      rw [r1, r2, r3, r4]
    have hsum99 :
        99 * (100 * relErrSqLHS U truth.d truth.n z - relErrSqRHS U truth.n) =
        normSq4 aMid - (100 * truth.d * truth.d) * normSq4 z := by
      rw [← h10z]
      unfold relErrSqLHS relErrSqRHS normSq4
      have p1 : 99 * (100 * ((U * truth.n.x1 - truth.d * z.x1) * (U * truth.n.x1 - truth.d * z.x1) +
                             (U * truth.n.x2 - truth.d * z.x2) * (U * truth.n.x2 - truth.d * z.x2) +
                             (U * truth.n.x3 - truth.d * z.x3) * (U * truth.n.x3 - truth.d * z.x3) +
                             (U * truth.n.x4 - truth.d * z.x4) * (U * truth.n.x4 - truth.d * z.x4)) -
                      ((U * truth.n.x1) * (U * truth.n.x1) +
                       (U * truth.n.x2) * (U * truth.n.x2) +
                       (U * truth.n.x3) * (U * truth.n.x3) +
                       (U * truth.n.x4) * (U * truth.n.x4))) =
                99 * (100 * ((U * truth.n.x1 - truth.d * z.x1) * (U * truth.n.x1 - truth.d * z.x1)) - (U * truth.n.x1) * (U * truth.n.x1)) +
                99 * (100 * ((U * truth.n.x2 - truth.d * z.x2) * (U * truth.n.x2 - truth.d * z.x2)) - (U * truth.n.x2) * (U * truth.n.x2)) +
                99 * (100 * ((U * truth.n.x3 - truth.d * z.x3) * (U * truth.n.x3 - truth.d * z.x3)) - (U * truth.n.x3) * (U * truth.n.x3)) +
                99 * (100 * ((U * truth.n.x4 - truth.d * z.x4) * (U * truth.n.x4 - truth.d * z.x4)) - (U * truth.n.x4) * (U * truth.n.x4)) := by
        simp only [Int.mul_sub, Int.mul_add]
        omega
      rw [p1, ← id1, ← id2, ← id3, ← id4]
      omega
    omega
  refine ⟨hD_pos, hrel, ?_⟩
  intro hn0
  rw [hn0] at hrel
  unfold relErrSqLHS relErrSqRHS at hrel
  simp only [Int.mul_zero, Int.zero_sub, Int.neg_mul_neg, Int.add_zero] at hrel
  have s1 := sq_nonneg_z (truth.d * z.x1)
  have s2 := sq_nonneg_z (truth.d * z.x2)
  have s3 := sq_nonneg_z (truth.d * z.x3)
  have s4 := sq_nonneg_z (truth.d * z.x4)
  have hz1 : z.x1 = 0 := by
    have hdz0 : (truth.d * z.x1) * (truth.d * z.x1) = 0 := by omega
    by_cases hz : z.x1 = 0
    · exact hz
    · by_cases hp : 0 < z.x1
      · have hd1 := Int.mul_pos hD_pos hp
        have := Int.mul_pos hd1 hd1; omega
      · have hn : 0 < -z.x1 := by omega
        have hd1 := Int.mul_pos hD_pos hn
        have := Int.mul_pos hd1 hd1
        rw [Int.mul_neg, Int.neg_mul_neg] at this; omega
  have hz2 : z.x2 = 0 := by
    have hdz0 : (truth.d * z.x2) * (truth.d * z.x2) = 0 := by omega
    by_cases hz : z.x2 = 0
    · exact hz
    · by_cases hp : 0 < z.x2
      · have hd1 := Int.mul_pos hD_pos hp
        have := Int.mul_pos hd1 hd1; omega
      · have hn : 0 < -z.x2 := by omega
        have hd1 := Int.mul_pos hD_pos hn
        have := Int.mul_pos hd1 hd1
        rw [Int.mul_neg, Int.neg_mul_neg] at this; omega
  have hz3 : z.x3 = 0 := by
    have hdz0 : (truth.d * z.x3) * (truth.d * z.x3) = 0 := by omega
    by_cases hz : z.x3 = 0
    · exact hz
    · by_cases hp : 0 < z.x3
      · have hd1 := Int.mul_pos hD_pos hp
        have := Int.mul_pos hd1 hd1; omega
      · have hn : 0 < -z.x3 := by omega
        have hd1 := Int.mul_pos hD_pos hn
        have := Int.mul_pos hd1 hd1
        rw [Int.mul_neg, Int.neg_mul_neg] at this; omega
  have hz4 : z.x4 = 0 := by
    have hdz0 : (truth.d * z.x4) * (truth.d * z.x4) = 0 := by omega
    by_cases hz : z.x4 = 0
    · exact hz
    · by_cases hp : 0 < z.x4
      · have hd1 := Int.mul_pos hD_pos hp
        have := Int.mul_pos hd1 hd1; omega
      · have hn : 0 < -z.x4 := by omega
        have hd1 := Int.mul_pos hD_pos hn
        have := Int.mul_pos hd1 hd1
        rw [Int.mul_neg, Int.neg_mul_neg] at this; omega
  cases z
  simp only at hz1 hz2 hz3 hz4
  subst hz1; subst hz2; subst hz3; subst hz4
  rfl

-- ============================================================================
-- Layer B: Explicitly Separated Integer Execution Width Soundness (`< 2^1023`)
-- ============================================================================

private theorem pow2_pos_z : ∀ k : Nat, (1 : Int) ≤ (2 : Int) ^ k
  | 0 => Int.le_refl 1
  | k + 1 => by
    rw [Int.pow_succ]
    have ih := pow2_pos_z k
    omega

private theorem pow2_add_z (a b : Nat) : (2 : Int) ^ (a + b) = (2 : Int) ^ a * (2 : Int) ^ b := by
  induction b with
  | zero =>
    rw [Nat.add_zero]
    have h0 : (2 : Int) ^ (0 : Nat) = 1 := rfl
    rw [h0, Int.mul_one]
  | succ b' ih =>
    rw [Nat.add_succ, Int.pow_succ, Int.pow_succ, ih]
    ac_rfl

private theorem pow2_le_pow2_z {a b : Nat} (h : a ≤ b) : (2 : Int) ^ a ≤ (2 : Int) ^ b := by
  have heq : a + (b - a) = b := by omega
  rw [← heq, pow2_add_z]
  have hp1 : (1 : Int) ≤ (2 : Int) ^ (b - a) := pow2_pos_z (b - a)
  have hp2 : (0 : Int) ≤ (2 : Int) ^ a := by have := pow2_pos_z a; omega
  have hm := Int.mul_le_mul_of_nonneg_left hp1 hp2
  rw [Int.mul_one] at hm
  exact hm

private theorem pow2_lt_pow2_z {a b : Nat} (h : a < b) : (2 : Int) ^ a < (2 : Int) ^ b := by
  have h1 : a + 1 ≤ b := by omega
  have hm := pow2_le_pow2_z h1
  rw [Int.pow_succ] at hm
  have hp : (1 : Int) ≤ (2 : Int) ^ a := pow2_pos_z a
  omega

private theorem gate_coord_width_bound
    (d l h zi : Int)
    (hd : absZ d < (2 : Int) ^ 237)
    (hl : absZ l < (2 : Int) ^ 237)
    (hh : absZ h < (2 : Int) ^ 237)
    (hz : absZ zi ≤ (2 : Int) ^ 140) :
    coordMaxSq ((2 : Int) ^ 133) d l h zi < (2 : Int) ^ 798 ∧
    (10 * d * zi) * (10 * d * zi) < (2 : Int) ^ 798 := by
  have h2_7 : (100 : Int) < (2 : Int) ^ 7 := by decide
  have hU_nn : (0 : Int) ≤ (2 : Int) ^ 133 := by have := pow2_pos_z 133; omega
  have habsU : absZ ((2 : Int) ^ 133) = (2 : Int) ^ 133 := by
    unfold absZ; simp only [hU_nn, ↓reduceIte]
  have lin_bound : ∀ u : Int, absZ u < (2 : Int) ^ 237 →
      absZ (99 * ((2 : Int) ^ 133) * u - 100 * d * zi) < (2 : Int) ^ 399 := by
    intro u hu
    have htri := absZ_sub_le (99 * ((2 : Int) ^ 133) * u) (100 * d * zi)
    rw [absZ_mul_exact, absZ_mul_exact, absZ_mul_exact, absZ_mul_exact] at htri
    have c99 : absZ 99 = 99 := by decide
    have c100 : absZ 100 = 100 := by decide
    rw [c99, c100, habsU] at htri
    have p1a : 99 * (2 : Int) ^ 133 ≤ (2 : Int) ^ 7 * (2 : Int) ^ 133 :=
      Int.mul_le_mul_of_nonneg_right (by omega) hU_nn
    have p1b : (99 * (2 : Int) ^ 133) * absZ u ≤ ((2 : Int) ^ 7 * (2 : Int) ^ 133) * (2 : Int) ^ 237 := by
      have m1 := Int.mul_le_mul_of_nonneg_right p1a (absZ_nonneg u)
      have m2 := Int.mul_le_mul_of_nonneg_left (by omega : absZ u ≤ (2 : Int) ^ 237)
        (Int.mul_nonneg (by decide : (0 : Int) ≤ (2 : Int) ^ 7) hU_nn)
      exact Int.le_trans m1 m2
    have e377 : ((2 : Int) ^ 7 * (2 : Int) ^ 133) * (2 : Int) ^ 237 = (2 : Int) ^ 377 := by
      rw [← pow2_add_z 7 133, ← pow2_add_z (7 + 133) 237]
    rw [e377] at p1b
    have p2a : 100 * absZ d < (2 : Int) ^ 7 * (2 : Int) ^ 237 := by
      have m1 : 100 * absZ d ≤ (2 : Int) ^ 7 * absZ d :=
        Int.mul_le_mul_of_nonneg_right (by omega) (absZ_nonneg d)
      have m2 : (2 : Int) ^ 7 * absZ d < (2 : Int) ^ 7 * (2 : Int) ^ 237 :=
        Int.mul_lt_mul_of_pos_left hd (by decide)
      omega
    have p2b : (100 * absZ d) * absZ zi < ((2 : Int) ^ 7 * (2 : Int) ^ 237) * (2 : Int) ^ 140 := by
      have m1 : (100 * absZ d) * absZ zi ≤ ((2 : Int) ^ 7 * (2 : Int) ^ 237 - 1) * absZ zi :=
        Int.mul_le_mul_of_nonneg_right (by omega) (absZ_nonneg zi)
      have h7_237 : (1 : Int) ≤ (2 : Int) ^ 7 * (2 : Int) ^ 237 := by
        rw [← pow2_add_z 7 237]; exact pow2_pos_z 244
      have m2 : ((2 : Int) ^ 7 * (2 : Int) ^ 237 - 1) * absZ zi ≤
                ((2 : Int) ^ 7 * (2 : Int) ^ 237 - 1) * (2 : Int) ^ 140 :=
        Int.mul_le_mul_of_nonneg_left hz (by omega)
      have h140 : (1 : Int) ≤ (2 : Int) ^ 140 := pow2_pos_z 140
      have m3 : ((2 : Int) ^ 7 * (2 : Int) ^ 237 - 1) * (2 : Int) ^ 140 =
                ((2 : Int) ^ 7 * (2 : Int) ^ 237) * (2 : Int) ^ 140 - (2 : Int) ^ 140 := by
        rw [Int.sub_mul, Int.one_mul]
      omega
    have e384 : ((2 : Int) ^ 7 * (2 : Int) ^ 237) * (2 : Int) ^ 140 = (2 : Int) ^ 384 := by
      rw [← pow2_add_z 7 237, ← pow2_add_z 244 140]
    rw [e384] at p2b
    have h377_384 : (2 : Int) ^ 377 ≤ (2 : Int) ^ 384 := pow2_le_pow2_z (by decide)
    have h385 : (2 : Int) ^ 384 + (2 : Int) ^ 384 = (2 : Int) ^ 385 := by
      rw [Int.pow_succ 2 384]; omega
    have h385_399 : (2 : Int) ^ 385 < (2 : Int) ^ 399 := pow2_lt_pow2_z (by decide)
    omega
  have h1 := lin_bound l hl
  have h2 := lin_bound h hh
  have sq_lt : ∀ x : Int, absZ x < (2 : Int) ^ 399 → x * x < (2 : Int) ^ 798 := by
    intro x hx
    have hxx : x * x = absZ x * absZ x := by
      rw [← absZ_mul_exact]
      have hnn := sq_nonneg_z x
      unfold absZ; simp only [hnn, ↓reduceIte]
    rw [hxx]
    have h399_pos : (0 : Int) < (2 : Int) ^ 399 := by have := pow2_pos_z 399; omega
    have m1 : absZ x * absZ x ≤ absZ x * ((2 : Int) ^ 399 - 1) :=
      Int.mul_le_mul_of_nonneg_left (by omega) (absZ_nonneg x)
    have m2 : absZ x * ((2 : Int) ^ 399 - 1) < (2 : Int) ^ 399 * ((2 : Int) ^ 399 - 1) :=
      Int.mul_lt_mul_of_pos_right hx (by omega)
    have m3 : (2 : Int) ^ 399 * ((2 : Int) ^ 399 - 1) = (2 : Int) ^ 798 - (2 : Int) ^ 399 := by
      rw [Int.mul_sub, Int.mul_one, ← pow2_add_z 399 399]
    omega
  have hs1 := sq_lt _ h1
  have hs2 := sq_lt _ h2
  have hmax_lt : coordMaxSq ((2 : Int) ^ 133) d l h zi < (2 : Int) ^ 798 := by
    unfold coordMaxSq maxZ
    by_cases hc : (99 * (2 : Int) ^ 133 * l - 100 * d * zi) *
                  (99 * (2 : Int) ^ 133 * l - 100 * d * zi) ≤
                  (99 * (2 : Int) ^ 133 * h - 100 * d * zi) *
                  (99 * (2 : Int) ^ 133 * h - 100 * d * zi) <;>
      simp only [hc, ↓reduceIte]
    · exact hs2
    · exact hs1
  have hrhs_abs : absZ (10 * d * zi) < (2 : Int) ^ 399 := by
    rw [absZ_mul_exact, absZ_mul_exact]
    have c10 : absZ 10 = 10 := by decide
    rw [c10]
    have p1 : 10 * absZ d < (2 : Int) ^ 7 * (2 : Int) ^ 237 := by
      have m1 : 10 * absZ d ≤ (2 : Int) ^ 7 * absZ d :=
        Int.mul_le_mul_of_nonneg_right (by omega) (absZ_nonneg d)
      have m2 : (2 : Int) ^ 7 * absZ d < (2 : Int) ^ 7 * (2 : Int) ^ 237 :=
        Int.mul_lt_mul_of_pos_left hd (by decide)
      omega
    have h7_237 : (1 : Int) ≤ (2 : Int) ^ 7 * (2 : Int) ^ 237 := by
      rw [← pow2_add_z 7 237]; exact pow2_pos_z 244
    have p2 : (10 * absZ d) * absZ zi ≤ ((2 : Int) ^ 7 * (2 : Int) ^ 237 - 1) * (2 : Int) ^ 140 := by
      have m1 : (10 * absZ d) * absZ zi ≤ ((2 : Int) ^ 7 * (2 : Int) ^ 237 - 1) * absZ zi :=
        Int.mul_le_mul_of_nonneg_right (by omega) (absZ_nonneg zi)
      have m2 : ((2 : Int) ^ 7 * (2 : Int) ^ 237 - 1) * absZ zi ≤
                ((2 : Int) ^ 7 * (2 : Int) ^ 237 - 1) * (2 : Int) ^ 140 :=
        Int.mul_le_mul_of_nonneg_left hz (by omega)
      exact Int.le_trans m1 m2
    have h140 : (1 : Int) ≤ (2 : Int) ^ 140 := pow2_pos_z 140
    have m3 : ((2 : Int) ^ 7 * (2 : Int) ^ 237 - 1) * (2 : Int) ^ 140 =
              (2 : Int) ^ 384 - (2 : Int) ^ 140 := by
      rw [Int.sub_mul, Int.one_mul, ← pow2_add_z 7 237, ← pow2_add_z 244 140]
    have h384_399 : (2 : Int) ^ 384 < (2 : Int) ^ 399 := pow2_lt_pow2_z (by decide)
    omega
  exact ⟨hmax_lt, sq_lt _ hrhs_abs⟩

/-- Explicitly separated Integer Execution Width Soundness (`PROOF.md` §3, `1023`-bit meter cap):
    Under Astra v2.4's operand bounds (independent of real containment or sealing):
      (1) `W18 = 4^18 * 18! < 2^89`,
      (2) shifted Horner numerator `|(y_err) * 2^s| < 2^511` (`s ≤ 184`, `|y_err| ≤ 56 * 2^38 * W18`),
      (3) unrounded Q192 × Q128 `delta_pair` product `|v_ep * d_ep| < 2^358 < 2^365 < 2^1023`,
      (4) under `WidthExecutionPremise box z`, every 32-corner gate squared accumulator fits `< 2^800`
          and therefore strictly satisfies `FitsMagBits 1023`! -/
theorem outward_execution_width_1023bit_sound
    (y_err v_ep d_ep : Int) (s : Nat)
    (box : Box5) (z : Vec4)
    (hy : absZ y_err ≤ 56 * ((2 : Int) ^ 38) * W18)
    (hs : s ≤ 184)
    (hv : absZ v_ep < (2 : Int) ^ 230)
    (hd : absZ d_ep ≤ (2 : Int) ^ 128)
    (hw : WidthExecutionPremise box z) :
    (W18 < (2 : Int) ^ 89) ∧
    FitsMagBits 511 (y_err * ((2 : Int) ^ s)) ∧
    FitsMagBits 358 (v_ep * d_ep) ∧
    FitsMagBits 1023 (gateFaceLHS ((2 : Int) ^ 133) box.dLo box z) ∧
    FitsMagBits 1023 (gateFaceLHS ((2 : Int) ^ 133) box.dHi box z) ∧
    FitsMagBits 1023 (gateFaceRHS box.dLo z) ∧
    FitsMagBits 1023 (gateFaceRHS box.dHi z) := by
  have hW : W18 < (2 : Int) ^ 89 := by decide
  have hW_nn : 0 ≤ W18 := by unfold W18; omega
  have hhorner : FitsMagBits 511 (y_err * ((2 : Int) ^ s)) := by
    unfold FitsMagBits
    rw [absZ_mul_exact]
    have hs_le : (2 : Int) ^ s ≤ (2 : Int) ^ 184 := pow2_le_pow2_z hs
    have hpow_nn : 0 ≤ (2 : Int) ^ s := by have := pow2_pos_z s; omega
    have habs2s : absZ ((2 : Int) ^ s) = (2 : Int) ^ s := by
      unfold absZ; simp only [hpow_nn, ↓reduceIte]
    rw [habs2s]
    have hy_cap : 56 * ((2 : Int) ^ 38) * W18 < (2 : Int) ^ 133 := by
      have h56 : 56 * (2 : Int) ^ 38 < (2 : Int) ^ 6 * (2 : Int) ^ 38 := by decide
      have m1 : (56 * (2 : Int) ^ 38) * W18 ≤ ((2 : Int) ^ 6 * (2 : Int) ^ 38) * W18 :=
        Int.mul_le_mul_of_nonneg_right (by omega) hW_nn
      have h44_pos : (0 : Int) < (2 : Int) ^ 6 * (2 : Int) ^ 38 := by decide
      have m2 : ((2 : Int) ^ 6 * (2 : Int) ^ 38) * W18 < ((2 : Int) ^ 6 * (2 : Int) ^ 38) * (2 : Int) ^ 89 :=
        Int.mul_lt_mul_of_pos_left hW h44_pos
      have e133 : ((2 : Int) ^ 6 * (2 : Int) ^ 38) * (2 : Int) ^ 89 = (2 : Int) ^ 133 := by
        rw [← pow2_add_z 6 38, ← pow2_add_z 44 89]
      omega
    have m1 : absZ y_err * (2 : Int) ^ s ≤ ((2 : Int) ^ 133 - 1) * (2 : Int) ^ s :=
      Int.mul_le_mul_of_nonneg_right (by omega) hpow_nn
    have h133_pos : (1 : Int) ≤ (2 : Int) ^ 133 := pow2_pos_z 133
    have m2 : ((2 : Int) ^ 133 - 1) * (2 : Int) ^ s ≤ ((2 : Int) ^ 133 - 1) * (2 : Int) ^ 184 :=
      Int.mul_le_mul_of_nonneg_left hs_le (by omega)
    have h184_pos : (1 : Int) ≤ (2 : Int) ^ 184 := pow2_pos_z 184
    have m3 : ((2 : Int) ^ 133 - 1) * (2 : Int) ^ 184 = (2 : Int) ^ 317 - (2 : Int) ^ 184 := by
      rw [Int.sub_mul, Int.one_mul, ← pow2_add_z 133 184]
    have h317_511 : (2 : Int) ^ 317 < (2 : Int) ^ 511 := pow2_lt_pow2_z (by decide)
    omega
  have hprod : FitsMagBits 358 (v_ep * d_ep) := by
    unfold FitsMagBits
    rw [absZ_mul_exact]
    have h230_pos : (1 : Int) ≤ (2 : Int) ^ 230 := pow2_pos_z 230
    have m1 : absZ v_ep * absZ d_ep ≤ ((2 : Int) ^ 230 - 1) * absZ d_ep :=
      Int.mul_le_mul_of_nonneg_right (by omega) (absZ_nonneg d_ep)
    have m2 : ((2 : Int) ^ 230 - 1) * absZ d_ep ≤ ((2 : Int) ^ 230 - 1) * (2 : Int) ^ 128 :=
      Int.mul_le_mul_of_nonneg_left hd (by omega)
    have h128_pos : (1 : Int) ≤ (2 : Int) ^ 128 := pow2_pos_z 128
    have m3 : ((2 : Int) ^ 230 - 1) * (2 : Int) ^ 128 = (2 : Int) ^ 358 - (2 : Int) ^ 128 := by
      rw [Int.sub_mul, Int.one_mul, ← pow2_add_z 230 128]
    omega
  rcases hw with ⟨hdLo, hdHi, hn1Lo, hn1Hi, hn2Lo, hn2Hi, hn3Lo, hn3Hi, hn4Lo, hn4Hi,
                  hz1, hz2, hz3, hz4⟩
  have cLo1 := gate_coord_width_bound box.dLo box.n1Lo box.n1Hi z.x1 hdLo hn1Lo hn1Hi hz1
  have cLo2 := gate_coord_width_bound box.dLo box.n2Lo box.n2Hi z.x2 hdLo hn2Lo hn2Hi hz2
  have cLo3 := gate_coord_width_bound box.dLo box.n3Lo box.n3Hi z.x3 hdLo hn3Lo hn3Hi hz3
  have cLo4 := gate_coord_width_bound box.dLo box.n4Lo box.n4Hi z.x4 hdLo hn4Lo hn4Hi hz4
  have cHi1 := gate_coord_width_bound box.dHi box.n1Lo box.n1Hi z.x1 hdHi hn1Lo hn1Hi hz1
  have cHi2 := gate_coord_width_bound box.dHi box.n2Lo box.n2Hi z.x2 hdHi hn2Lo hn2Hi hz2
  have cHi3 := gate_coord_width_bound box.dHi box.n3Lo box.n3Hi z.x3 hdHi hn3Lo hn3Hi hz3
  have cHi4 := gate_coord_width_bound box.dHi box.n4Lo box.n4Hi z.x4 hdHi hn4Lo hn4Hi hz4
  have h800_1023 : 4 * ((2 : Int) ^ 798) < (2 : Int) ^ 1023 := by
    have h4 : (4 : Int) = (2 : Int) ^ 2 := by decide
    rw [h4, ← pow2_add_z 2 798]
    exact pow2_lt_pow2_z (by decide)
  have nn_cmax : ∀ d l h zi : Int, 0 ≤ coordMaxSq ((2 : Int) ^ 133) d l h zi := by
    intro d l h zi
    unfold coordMaxSq
    exact Int.le_trans (sq_nonneg_z _) (left_le_maxZ _ _)
  have g1 : FitsMagBits 1023 (gateFaceLHS ((2 : Int) ^ 133) box.dLo box z) := by
    unfold FitsMagBits gateFaceLHS
    have hnn : 0 ≤ coordMaxSq ((2 : Int) ^ 133) box.dLo box.n1Lo box.n1Hi z.x1 +
                   coordMaxSq ((2 : Int) ^ 133) box.dLo box.n2Lo box.n2Hi z.x2 +
                   coordMaxSq ((2 : Int) ^ 133) box.dLo box.n3Lo box.n3Hi z.x3 +
                   coordMaxSq ((2 : Int) ^ 133) box.dLo box.n4Lo box.n4Hi z.x4 := by
      have a1 := nn_cmax box.dLo box.n1Lo box.n1Hi z.x1
      have a2 := nn_cmax box.dLo box.n2Lo box.n2Hi z.x2
      have a3 := nn_cmax box.dLo box.n3Lo box.n3Hi z.x3
      have a4 := nn_cmax box.dLo box.n4Lo box.n4Hi z.x4
      omega
    unfold absZ; simp only [hnn, ↓reduceIte]; omega
  have g2 : FitsMagBits 1023 (gateFaceLHS ((2 : Int) ^ 133) box.dHi box z) := by
    unfold FitsMagBits gateFaceLHS
    have hnn : 0 ≤ coordMaxSq ((2 : Int) ^ 133) box.dHi box.n1Lo box.n1Hi z.x1 +
                   coordMaxSq ((2 : Int) ^ 133) box.dHi box.n2Lo box.n2Hi z.x2 +
                   coordMaxSq ((2 : Int) ^ 133) box.dHi box.n3Lo box.n3Hi z.x3 +
                   coordMaxSq ((2 : Int) ^ 133) box.dHi box.n4Lo box.n4Hi z.x4 := by
      have a1 := nn_cmax box.dHi box.n1Lo box.n1Hi z.x1
      have a2 := nn_cmax box.dHi box.n2Lo box.n2Hi z.x2
      have a3 := nn_cmax box.dHi box.n3Lo box.n3Hi z.x3
      have a4 := nn_cmax box.dHi box.n4Lo box.n4Hi z.x4
      omega
    unfold absZ; simp only [hnn, ↓reduceIte]; omega
  have g3 : FitsMagBits 1023 (gateFaceRHS box.dLo z) := by
    unfold FitsMagBits gateFaceRHS
    have a1 := sq_nonneg_z (10 * box.dLo * z.x1)
    have a2 := sq_nonneg_z (10 * box.dLo * z.x2)
    have a3 := sq_nonneg_z (10 * box.dLo * z.x3)
    have a4 := sq_nonneg_z (10 * box.dLo * z.x4)
    have hnn : 0 ≤ (10 * box.dLo * z.x1) * (10 * box.dLo * z.x1) +
                   (10 * box.dLo * z.x2) * (10 * box.dLo * z.x2) +
                   (10 * box.dLo * z.x3) * (10 * box.dLo * z.x3) +
                   (10 * box.dLo * z.x4) * (10 * box.dLo * z.x4) := by omega
    unfold absZ; simp only [hnn, ↓reduceIte]; omega
  have g4 : FitsMagBits 1023 (gateFaceRHS box.dHi z) := by
    unfold FitsMagBits gateFaceRHS
    have a1 := sq_nonneg_z (10 * box.dHi * z.x1)
    have a2 := sq_nonneg_z (10 * box.dHi * z.x2)
    have a3 := sq_nonneg_z (10 * box.dHi * z.x3)
    have a4 := sq_nonneg_z (10 * box.dHi * z.x4)
    have hnn : 0 ≤ (10 * box.dHi * z.x1) * (10 * box.dHi * z.x1) +
                   (10 * box.dHi * z.x2) * (10 * box.dHi * z.x2) +
                   (10 * box.dHi * z.x3) * (10 * box.dHi * z.x3) +
                   (10 * box.dHi * z.x4) * (10 * box.dHi * z.x4) := by omega
    unfold absZ; simp only [hnn, ↓reduceIte]; omega
  exact ⟨hW, hhorner, hprod, g1, g2, g3, g4⟩

-- ============================================================================
-- Layer C: Explicitly Separated Sealing Soundness & Composition (+ Negative Witness)
-- ============================================================================

/-- End-to-end modular composition keeping `SealContainmentPremise`, `Gate32Certificate`,
    and `WidthExecutionPremise` explicitly separated as distinct hypotheses:
      - `SealContainmentPremise` + `Gate32Certificate` imply mathematical relative-error
        soundness `100 * ||z - y_true||_2^2 ≤ ||y_true||_2^2` (at `U = 2^133`), while
      - `WidthExecutionPremise` independently guarantees `FitsMagBits 1023` across all gate sums! -/
theorem separated_seal_containment_width_composition
    (S : Int) (box : Box5) (truth : Vec5) (z : Vec4)
    (hseal : SealContainmentPremise S box truth)
    (hgate : Gate32Certificate ((2 : Int) ^ 133) box z)
    (hwidth : WidthExecutionPremise box z) :
    (0 < truth.d ∧
     100 * relErrSqLHS ((2 : Int) ^ 133) truth.d truth.n z ≤ relErrSqRHS ((2 : Int) ^ 133) truth.n) ∧
    (FitsMagBits 1023 (gateFaceLHS ((2 : Int) ^ 133) box.dLo box z) ∧
     FitsMagBits 1023 (gateFaceLHS ((2 : Int) ^ 133) box.dHi box z) ∧
     FitsMagBits 1023 (gateFaceRHS box.dLo z) ∧
     FitsMagBits 1023 (gateFaceRHS box.dHi z)) := by
  have hmath := box_32corner_delivered_word_rel_err_sound ((2 : Int) ^ 133) S box truth z
    (by decide) hseal hgate
  have hexec := outward_execution_width_1023bit_sound 0 0 0 0 box z
    (by unfold absZ W18 factNat; decide) (Nat.zero_le 184)
    (by unfold absZ; decide) (by unfold absZ; decide) hwidth
  exact ⟨⟨hmath.1, hmath.2.1⟩,
         ⟨hexec.2.2.2.1, hexec.2.2.2.2.1, hexec.2.2.2.2.2.1, hexec.2.2.2.2.2.2⟩⟩

/-- Constructive separation witness (`PROOF.md` §1: "All results assume correctly constructed,
    bound summaries. Checksums and layout checks alone cannot prove that assumption."):
    Exhibits `(box_bad, truth_raw, z_deliv)` satisfying BOTH `WidthExecutionPremise` AND
    `Gate32Certificate (2^133)`, yet violating `SealContainmentPremise` and failing the true
    relative-error guarantee `100 * ||z_deliv - y_true||_2^2 ≤ ||y_true||_2^2`! -/
theorem unsound_seal_passes_layout_and_gate_witness :
    ∃ (box_bad : Box5) (truth_raw : Vec5) (z_deliv : Vec4),
      WidthExecutionPremise box_bad z_deliv ∧
      Gate32Certificate ((2 : Int) ^ 133) box_bad z_deliv ∧
      ¬ SealContainmentPremise 1 box_bad truth_raw ∧
      ¬ (100 * relErrSqLHS ((2 : Int) ^ 133) truth_raw.d truth_raw.n z_deliv ≤
         relErrSqRHS ((2 : Int) ^ 133) truth_raw.n) := by
  let box_bad : Box5 := ⟨1, 1, 128, 128, 0, 0, 0, 0, 0, 0⟩
  let truth_raw : Vec5 := ⟨1, ⟨-128, 0, 0, 0⟩⟩
  let z_deliv : Vec4 := ⟨128 * ((2 : Int) ^ 133), 0, 0, 0⟩
  refine ⟨box_bad, truth_raw, z_deliv, ?_, ?_, ?_, ?_⟩
  · unfold WidthExecutionPremise absZ
    dsimp only [box_bad, z_deliv]
    decide
  · unfold Gate32Certificate gateFaceLHS gateFaceRHS coordMaxSq maxZ
    dsimp only [box_bad, z_deliv]
    decide
  · unfold SealContainmentPremise
    dsimp only [box_bad, truth_raw]
    omega
  · unfold relErrSqLHS relErrSqRHS
    dsimp only [truth_raw, z_deliv]
    decide

end LanternOutwardInterval

#print axioms LanternOutwardInterval.outward_signed_interval_mul_sound
#print axioms LanternOutwardInterval.delta_pair_fixed_sign_sound_and_straddle_boundary
#print axioms LanternOutwardInterval.signed_linear_comb_enclosure_sound
#print axioms LanternOutwardInterval.box_32corner_delivered_word_rel_err_sound
#print axioms LanternOutwardInterval.outward_execution_width_1023bit_sound
#print axioms LanternOutwardInterval.separated_seal_containment_width_composition
#print axioms LanternOutwardInterval.unsound_seal_passes_layout_and_gate_witness
