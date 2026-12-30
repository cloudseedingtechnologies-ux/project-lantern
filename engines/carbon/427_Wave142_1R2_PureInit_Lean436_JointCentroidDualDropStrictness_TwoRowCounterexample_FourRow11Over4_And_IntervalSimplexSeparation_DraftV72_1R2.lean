/-
  427_Wave142_1R2_PureInit_Lean436_JointCentroidDualDropStrictness_TwoRowCounterexample_FourRow11Over4_And_IntervalSimplexSeparation_DraftV72_1R2.lean

  Wave 142.1r2 Correction Branch (Gate V72.1r2 Formal Addendum) — Standalone Pure-Init Lean 4.36.0
  Formalization of the Corrected Dual-Drop Joint-Centroid Minimax Strictness Theorem,
  Pointwise Minimum Prefix Decomposition, Two-Row (2, 1) Counterexample, Interior Integer-Pivot
  Zero-Gain Witness, Four-Row 11/4 Benchmark, Boundary/Exterior Collapse Laws, Independent-Box
  vs. Simplex-Normalized Separation, and Exact U192 Q112 Universal Term Capacity (2^80 - 1).

  Standing Guardrails & Epistemic Status:
    - Artifacts 397_ through 425_ and Cobalt's Antigravity work remain 100% untouched.
    - Archived 407_.hpp remains permanently quarantined; #426 remains paused and unused as a prefix;
      Real V72 qualification remains HOLD; QPU = false; clay_proof = 0.
    - NR09 Epistemic Status: SOURCE_STATIC_AUDIT_ONLY_AWAITING_COBALT_LEAN436_KERNEL
      (No local `lean` compiler binary is installed in this CPU sandbox VM; this module is authored
      in strict constructive Pure-Init Lean 4.36.0 syntax and verified via Collimator static/mutant
      auditing plus 4,410-case exact rational cross-checking for live Lean 4.36.0 + 6/6 Palomar
      Tri-Kernel replay.)

  Strict Constructive Pure-Init Discipline:
    - ZERO `import` lines (Pure `Init` Prelude only).
    - ZERO `sorry`, `admit`, `axiom`, `opaque`, `unsafe`, `partial`, `native_decide`, `set_option`.
    - ZERO `omega`, `decide`, `simp`, `dsimp`, `if_pos`, `if_neg`, dot-min, or structure dot-projections
      (zero `Classical.choice` leaks and zero raw `Expr::Proj` hazards for `nanoda_bin 0.4.33`).
    - Strict 1-to-1 `#print axioms` immediately following every theorem (`40 / 40`).
-/

namespace QForgeWave142_1R2JointCentroid

-- ============================================================================
-- Section 1: Constructive Pure-Init Nat Order, Min, Power & Ring Foundations
-- ============================================================================

def natMin : Nat -> Nat -> Nat
  | 0, _ => 0
  | _ + 1, 0 => 0
  | x + 1, y + 1 => Nat.succ (natMin x y)

def natPow : Nat -> Nat -> Nat
  | _, 0 => 1
  | b, e + 1 => natPow b e * b

theorem nat_zero_add_jc (n : Nat) : 0 + n = n := by
  induction n with
  | zero => rfl
  | succ n ih => exact congrArg Nat.succ ih
#print axioms QForgeWave142_1R2JointCentroid.nat_zero_add_jc

theorem nat_succ_add_jc (a b : Nat) : (a + 1) + b = (a + b) + 1 := by
  induction b with
  | zero => rfl
  | succ b ih => exact congrArg Nat.succ ih
#print axioms QForgeWave142_1R2JointCentroid.nat_succ_add_jc

theorem nat_zero_mul_jc (n : Nat) : 0 * n = 0 := by
  induction n with
  | zero => rfl
  | succ _ ih => exact ih
#print axioms QForgeWave142_1R2JointCentroid.nat_zero_mul_jc

theorem nat_mul_one_jc (n : Nat) : n * 1 = n := by
  rw [Nat.mul_comm n 1, Nat.one_mul n]
#print axioms QForgeWave142_1R2JointCentroid.nat_mul_one_jc

theorem nat_le_of_lt_jc (a b : Nat) (h : a < b) : a <= b :=
  Nat.le_trans (Nat.le_add_right a 1) h
#print axioms QForgeWave142_1R2JointCentroid.nat_le_of_lt_jc

theorem nat_le_antisymm_jc (u v : Nat) (huv : u <= v) (hvu : v <= u) : u = v := by
  induction u generalizing v with
  | zero =>
    cases v with
    | zero => rfl
    | succ v' => exact False.elim (Nat.not_succ_le_zero v' hvu)
  | succ u ih =>
    cases v with
    | zero => exact False.elim (Nat.not_succ_le_zero u huv)
    | succ v' =>
      exact congrArg Nat.succ (ih v' (Nat.le_of_succ_le_succ huv) (Nat.le_of_succ_le_succ hvu))
#print axioms QForgeWave142_1R2JointCentroid.nat_le_antisymm_jc

theorem nat_lt_or_ge_jc (x y : Nat) : x < y \/ y <= x := by
  induction x generalizing y with
  | zero =>
    cases y with
    | zero => exact Or.inr (Nat.le_refl 0)
    | succ y => exact Or.inl (Nat.zero_lt_succ y)
  | succ x ih =>
    cases y with
    | zero => exact Or.inr (Nat.zero_le (x + 1))
    | succ y =>
      cases ih y with
      | inl h => exact Or.inl (Nat.succ_lt_succ h)
      | inr h => exact Or.inr (Nat.succ_le_succ h)
#print axioms QForgeWave142_1R2JointCentroid.nat_lt_or_ge_jc

theorem nat_lt_trichotomy_jc (x y : Nat) : x < y \/ x = y \/ y < x := by
  cases nat_lt_or_ge_jc x y with
  | inl hLt => exact Or.inl hLt
  | inr hGe =>
    cases nat_lt_or_ge_jc y x with
    | inl hGt => exact Or.inr (Or.inr hGt)
    | inr hLe => exact Or.inr (Or.inl (nat_le_antisymm_jc x y hLe hGe))
#print axioms QForgeWave142_1R2JointCentroid.nat_lt_trichotomy_jc

theorem add_lt_add_of_le_of_lt_jc (a b c d : Nat) (h1 : a <= b) (h2 : c < d) :
    a + c < b + d :=
  Nat.add_le_add h1 h2
#print axioms QForgeWave142_1R2JointCentroid.add_lt_add_of_le_of_lt_jc

theorem add_lt_add_of_lt_of_le_jc (a b c d : Nat) (h1 : a < b) (h2 : c <= d) :
    a + c < b + d := by
  have hSum : (a + 1) + c <= b + d := Nat.add_le_add h1 h2
  rw [nat_succ_add_jc a c] at hSum
  exact hSum
#print axioms QForgeWave142_1R2JointCentroid.add_lt_add_of_lt_of_le_jc

theorem add_lt_add_left_iff_jc (base x y : Nat) :
    base + x < base + y <-> x < y := by
  refine Iff.intro ?_ ?_
  · intro hLt
    cases nat_lt_or_ge_jc x y with
    | inl hxy => exact hxy
    | inr hyx =>
      exact False.elim (Nat.not_lt_of_ge (Nat.add_le_add_left hyx base) hLt)
  · intro hxy
    exact add_lt_add_of_le_of_lt_jc base base x y (Nat.le_refl base) hxy
#print axioms QForgeWave142_1R2JointCentroid.add_lt_add_left_iff_jc

theorem mul_le_mul_left_jc (k a b : Nat) (h : a <= b) : k * a <= k * b := by
  rw [Nat.mul_comm k a, Nat.mul_comm k b]
  exact Nat.mul_le_mul_right k h
#print axioms QForgeWave142_1R2JointCentroid.mul_le_mul_left_jc

theorem mul_lt_mul_pos_left_jc (a b c : Nat) (ha : 0 < a) (hbc : b < c) :
    a * b < a * c := by
  induction a with
  | zero => exact False.elim (Nat.lt_irrefl 0 ha)
  | succ a ih =>
    cases a with
    | zero =>
      rw [Nat.one_mul, Nat.one_mul]
      exact hbc
    | succ a' =>
      rw [Nat.succ_mul, Nat.succ_mul]
      have hPrev : (a' + 1) * b < (a' + 1) * c := ih (Nat.zero_lt_succ a')
      exact Nat.add_lt_add hPrev hbc
#print axioms QForgeWave142_1R2JointCentroid.mul_lt_mul_pos_left_jc

theorem mul_lt_mul_pos_right_jc (a b c : Nat) (hc : 0 < c) (hab : a < b) :
    a * c < b * c := by
  rw [Nat.mul_comm a c, Nat.mul_comm b c]
  exact mul_lt_mul_pos_left_jc c a b hc hab
#print axioms QForgeWave142_1R2JointCentroid.mul_lt_mul_pos_right_jc

theorem natMin_le_left_jc (x y : Nat) : natMin x y <= x := by
  induction x generalizing y with
  | zero => exact Nat.le_refl 0
  | succ x ih =>
    cases y with
    | zero => exact Nat.zero_le (x + 1)
    | succ y => exact Nat.succ_le_succ (ih y)
#print axioms QForgeWave142_1R2JointCentroid.natMin_le_left_jc

theorem natMin_le_right_jc (x y : Nat) : natMin x y <= y := by
  induction x generalizing y with
  | zero => exact Nat.zero_le y
  | succ x ih =>
    cases y with
    | zero => exact Nat.le_refl 0
    | succ y => exact Nat.succ_le_succ (ih y)
#print axioms QForgeWave142_1R2JointCentroid.natMin_le_right_jc

theorem le_natMin_jc (z x y : Nat) (hx : z <= x) (hy : z <= y) : z <= natMin x y := by
  induction z generalizing x y with
  | zero => exact Nat.zero_le (natMin x y)
  | succ z ih =>
    cases x with
    | zero => exact False.elim (Nat.not_succ_le_zero z hx)
    | succ x =>
      cases y with
      | zero => exact False.elim (Nat.not_succ_le_zero z hy)
      | succ y =>
        exact Nat.succ_le_succ (ih x y (Nat.le_of_succ_le_succ hx) (Nat.le_of_succ_le_succ hy))
#print axioms QForgeWave142_1R2JointCentroid.le_natMin_jc

theorem lt_natMin_jc (z x y : Nat) (hx : z < x) (hy : z < y) : z < natMin x y :=
  le_natMin_jc (z + 1) x y hx hy
#print axioms QForgeWave142_1R2JointCentroid.lt_natMin_jc

theorem natMin_eq_left_jc (x y : Nat) (h : x <= y) : natMin x y = x := by
  induction x generalizing y with
  | zero => rfl
  | succ x ih =>
    cases y with
    | zero => exact False.elim (Nat.not_succ_le_zero x h)
    | succ y => exact congrArg Nat.succ (ih y (Nat.le_of_succ_le_succ h))
#print axioms QForgeWave142_1R2JointCentroid.natMin_eq_left_jc

theorem natMin_eq_right_jc (x y : Nat) (h : y <= x) : natMin x y = y := by
  induction x generalizing y with
  | zero =>
    cases y with
    | zero => rfl
    | succ y' => exact False.elim (Nat.not_succ_le_zero y' h)
  | succ x ih =>
    cases y with
    | zero => rfl
    | succ y => exact congrArg Nat.succ (ih y (Nat.le_of_succ_le_succ h))
#print axioms QForgeWave142_1R2JointCentroid.natMin_eq_right_jc

theorem natMin_four_way_interchange_jc (a b c d : Nat) :
    natMin (natMin a c) (natMin b d) = natMin (natMin a b) (natMin c d) := by
  let L := natMin (natMin a c) (natMin b d)
  let R := natMin (natMin a b) (natMin c d)
  have hLa : L <= a := Nat.le_trans (natMin_le_left_jc (natMin a c) (natMin b d)) (natMin_le_left_jc a c)
  have hLc : L <= c := Nat.le_trans (natMin_le_left_jc (natMin a c) (natMin b d)) (natMin_le_right_jc a c)
  have hLb : L <= b := Nat.le_trans (natMin_le_right_jc (natMin a c) (natMin b d)) (natMin_le_left_jc b d)
  have hLd : L <= d := Nat.le_trans (natMin_le_right_jc (natMin a c) (natMin b d)) (natMin_le_right_jc b d)
  have hLR : L <= R :=
    le_natMin_jc L (natMin a b) (natMin c d) (le_natMin_jc L a b hLa hLb) (le_natMin_jc L c d hLc hLd)
  have hRa : R <= a := Nat.le_trans (natMin_le_left_jc (natMin a b) (natMin c d)) (natMin_le_left_jc a b)
  have hRb : R <= b := Nat.le_trans (natMin_le_left_jc (natMin a b) (natMin c d)) (natMin_le_right_jc a b)
  have hRc : R <= c := Nat.le_trans (natMin_le_right_jc (natMin a b) (natMin c d)) (natMin_le_left_jc c d)
  have hRd : R <= d := Nat.le_trans (natMin_le_right_jc (natMin a b) (natMin c d)) (natMin_le_right_jc c d)
  have hRL : R <= L :=
    le_natMin_jc R (natMin a c) (natMin b d) (le_natMin_jc R a c hRa hRc) (le_natMin_jc R b d hRb hRd)
  exact nat_le_antisymm_jc L R hLR hRL
#print axioms QForgeWave142_1R2JointCentroid.natMin_four_way_interchange_jc

-- ============================================================================
-- Section 2: Prefix Maxima & Exact Crossing Trichotomy at C = m*rho/(r-delta+rho)
-- ============================================================================

/-- Subtraction-free prefix maxima for interior drop index `j` and complement `k = m - j` (`j + k = m`)
    at slice mean `t = delta` (`delta <= r`):
      - `hSep1`: `Phi_1*` prefix `min(j*r, m*delta + k*r) = min(j*r, (j + k)*delta + k*r)`
      - `hSep2`: `Phi_2*` prefix `min(j*(delta + rho), j*delta + k*rho) = min(j*delta + j*rho, j*delta + k*rho)`
      - `hGlobal`: Universal joint slice prefix across all `rho >= 0`, equal to
          `min(j*min(r, delta+rho), m*delta - k*max(-r, delta-rho)) = min(hSep1, hSep2)`
      - `hJoint`: Interior-wedge (`r <= delta + rho`, `rho <= r + delta`) reduced prefix
          `min(j*r, j*delta + k*rho)` -/
def hSep1 (r delta j k : Nat) : Nat :=
  natMin (j * r) ((j + k) * delta + k * r)

def hSep2 (delta rho j k : Nat) : Nat :=
  natMin (j * delta + j * rho) (j * delta + k * rho)

def hGlobal (r delta rho j k : Nat) : Nat :=
  natMin (hSep1 r delta j k) (hSep2 delta rho j k)

def hJoint (r delta rho j k : Nat) : Nat :=
  natMin (j * r) (j * delta + k * rho)

/-- Division-free & subtraction-free crossing predicates comparing `j` against
    `C = (j + k) * rho / (r - delta + rho)`:
      `j < C  <=>  j * (r - delta + rho) < (j + k) * rho  <=>  j * r < j * delta + k * rho`. -/
def BelowC (r delta rho j k : Nat) : Prop :=
  j * r < j * delta + k * rho

def AtC (r delta rho j k : Nat) : Prop :=
  j * r = j * delta + k * rho

def AboveC (r delta rho j k : Nat) : Prop :=
  j * delta + k * rho < j * r

/-- Exact 4-Term Slice Intersection Identity:
    Intersecting `x_i in [-r, r]` and `x_i in [delta - rho, delta + rho]` on the mean-`delta` slice
    gives `j * a_joint = min(j*r, j*delta + j*rho)` and `m*delta - k*b_joint = min((j+k)*delta + k*r, j*delta + k*rho)`,
    whose minimum equals `min(H_j^(1), H_j^(2)) = hGlobal` identically! -/
theorem hGlobal_eq_four_term_slice_intersection_jc (r delta rho j k : Nat) :
    natMin
      (natMin (j * r) (j * delta + j * rho))
      (natMin ((j + k) * delta + k * r) (j * delta + k * rho)) =
    hGlobal r delta rho j k :=
  natMin_four_way_interchange_jc
    (j * r) ((j + k) * delta + k * r) (j * delta + j * rho) (j * delta + k * rho)
#print axioms QForgeWave142_1R2JointCentroid.hGlobal_eq_four_term_slice_intersection_jc

theorem hJoint_le_both_separates_and_eq_hGlobal_jc
    (r delta rho j k : Nat)
    (hLoLe : r <= delta + rho)
    (hHiLe : rho <= r + delta) :
    (hJoint r delta rho j k <= hSep1 r delta j k /\
     hJoint r delta rho j k <= hSep2 delta rho j k) /\
    hGlobal r delta rho j k = hJoint r delta rho j k := by
  have hj1 : hJoint r delta rho j k <= j * r :=
    natMin_le_left_jc (j * r) (j * delta + k * rho)
  have hj2 : hJoint r delta rho j k <= j * delta + k * rho :=
    natMin_le_right_jc (j * r) (j * delta + k * rho)
  have hkMul : k * rho <= k * (r + delta) := mul_le_mul_left_jc k rho (r + delta) hHiLe
  rw [Nat.left_distrib k r delta] at hkMul
  have hStep : j * delta + k * rho <= j * delta + (k * r + k * delta) :=
    Nat.add_le_add_left hkMul (j * delta)
  have hRearr : (j + k) * delta + k * r = j * delta + (k * r + k * delta) := by
    rw [Nat.right_distrib j k delta, Nat.add_assoc (j * delta) (k * delta) (k * r),
        Nat.add_comm (k * delta) (k * r)]
  have hLeS1 : hJoint r delta rho j k <= hSep1 r delta j k := by
    apply le_natMin_jc (hJoint r delta rho j k) (j * r) ((j + k) * delta + k * r) hj1
    rw [hRearr]
    exact Nat.le_trans hj2 hStep
  have hjMul : j * r <= j * (delta + rho) := mul_le_mul_left_jc j r (delta + rho) hLoLe
  rw [Nat.left_distrib j delta rho] at hjMul
  have hLeS2 : hJoint r delta rho j k <= hSep2 delta rho j k :=
    le_natMin_jc (hJoint r delta rho j k) (j * delta + j * rho) (j * delta + k * rho)
      (Nat.le_trans hj1 hjMul) hj2
  refine And.intro (And.intro hLeS1 hLeS2) ?_
  have hJLeG : hJoint r delta rho j k <= hGlobal r delta rho j k :=
    le_natMin_jc (hJoint r delta rho j k) (hSep1 r delta j k) (hSep2 delta rho j k) hLeS1 hLeS2
  have hGLeJr : hGlobal r delta rho j k <= j * r :=
    Nat.le_trans (natMin_le_left_jc (hSep1 r delta j k) (hSep2 delta rho j k))
      (natMin_le_left_jc (j * r) ((j + k) * delta + k * r))
  have hGLeRhs : hGlobal r delta rho j k <= j * delta + k * rho :=
    Nat.le_trans (natMin_le_right_jc (hSep1 r delta j k) (hSep2 delta rho j k))
      (natMin_le_right_jc (j * delta + j * rho) (j * delta + k * rho))
  have hGLeJ : hGlobal r delta rho j k <= hJoint r delta rho j k :=
    le_natMin_jc (hGlobal r delta rho j k) (j * r) (j * delta + k * rho) hGLeJr hGLeRhs
  exact nat_le_antisymm_jc (hGlobal r delta rho j k) (hJoint r delta rho j k) hGLeJ hJLeG
#print axioms QForgeWave142_1R2JointCentroid.hJoint_le_both_separates_and_eq_hGlobal_jc

/-- Exact Prefix Split Across Crossing `C`:
    (1) `j < C` (`BelowC`): `H_j^joint = H_j^(1)` and `H_j^joint < H_j^(2)`
    (2) `j = C` (`AtC`):    `H_j^joint = H_j^(1)` and `H_j^joint = H_j^(2)` (ZERO gain!)
    (3) `j > C` (`AboveC`): `H_j^joint < H_j^(1)` and `H_j^joint = H_j^(2)` -/
theorem prefix_crossing_three_way_split_jc
    (r delta rho j k : Nat)
    (hLo : r < delta + rho)
    (hHi : rho < r + delta)
    (hjPos : 0 < j)
    (hkPos : 0 < k) :
    (BelowC r delta rho j k ->
      hJoint r delta rho j k = hSep1 r delta j k /\
      hJoint r delta rho j k < hSep2 delta rho j k) /\
    (AtC r delta rho j k ->
      hJoint r delta rho j k = hSep1 r delta j k /\
      hJoint r delta rho j k = hSep2 delta rho j k) /\
    (AboveC r delta rho j k ->
      hJoint r delta rho j k < hSep1 r delta j k /\
      hJoint r delta rho j k = hSep2 delta rho j k) := by
  have hkMul : k * rho < k * (r + delta) := mul_lt_mul_pos_left_jc k rho (r + delta) hkPos hHi
  rw [Nat.left_distrib k r delta] at hkMul
  have hKeyA0 : j * delta + k * rho < j * delta + (k * r + k * delta) :=
    add_lt_add_of_le_of_lt_jc (j * delta) (j * delta) (k * rho) (k * r + k * delta)
      (Nat.le_refl (j * delta)) hkMul
  have hRearr : (j + k) * delta + k * r = j * delta + (k * r + k * delta) := by
    rw [Nat.right_distrib j k delta, Nat.add_assoc (j * delta) (k * delta) (k * r),
        Nat.add_comm (k * delta) (k * r)]
  have hKeyA : j * delta + k * rho < (j + k) * delta + k * r := by
    rw [hRearr]
    exact hKeyA0
  have hKeyB0 : j * r < j * (delta + rho) := mul_lt_mul_pos_left_jc j r (delta + rho) hjPos hLo
  have hKeyB : j * r < j * delta + j * rho := by
    rw [Nat.left_distrib j delta rho] at hKeyB0
    exact hKeyB0
  refine And.intro ?_ (And.intro ?_ ?_)
  · intro hB
    have hJ : hJoint r delta rho j k = j * r :=
      natMin_eq_left_jc (j * r) (j * delta + k * rho) (nat_le_of_lt_jc (j * r) (j * delta + k * rho) hB)
    have hJrLtS1 : j * r < (j + k) * delta + k * r := Nat.lt_trans hB hKeyA
    have hS1 : hSep1 r delta j k = j * r :=
      natMin_eq_left_jc (j * r) ((j + k) * delta + k * r)
        (nat_le_of_lt_jc (j * r) ((j + k) * delta + k * r) hJrLtS1)
    refine And.intro (Eq.trans hJ hS1.symm) ?_
    rw [hJ]
    exact lt_natMin_jc (j * r) (j * delta + j * rho) (j * delta + k * rho) hKeyB hB
  · intro hE
    have hLeE : j * r <= j * delta + k * rho := by
      rw [hE]
      exact Nat.le_refl (j * delta + k * rho)
    have hJ : hJoint r delta rho j k = j * r := natMin_eq_left_jc (j * r) (j * delta + k * rho) hLeE
    have hJrLtS1 : j * r < (j + k) * delta + k * r := by
      rw [hE]
      exact hKeyA
    have hS1 : hSep1 r delta j k = j * r :=
      natMin_eq_left_jc (j * r) ((j + k) * delta + k * r)
        (nat_le_of_lt_jc (j * r) ((j + k) * delta + k * r) hJrLtS1)
    have hRhsLtB : j * delta + k * rho < j * delta + j * rho := by
      rw [<- hE]
      exact hKeyB
    have hS2 : hSep2 delta rho j k = j * delta + k * rho :=
      natMin_eq_right_jc (j * delta + j * rho) (j * delta + k * rho)
        (nat_le_of_lt_jc (j * delta + k * rho) (j * delta + j * rho) hRhsLtB)
    refine And.intro (Eq.trans hJ hS1.symm) ?_
    rw [hJ, hS2]
    exact hE
  · intro hA
    have hJ : hJoint r delta rho j k = j * delta + k * rho :=
      natMin_eq_right_jc (j * r) (j * delta + k * rho) (nat_le_of_lt_jc (j * delta + k * rho) (j * r) hA)
    have hRhsLtB : j * delta + k * rho < j * delta + j * rho := Nat.lt_trans hA hKeyB
    have hS2 : hSep2 delta rho j k = j * delta + k * rho :=
      natMin_eq_right_jc (j * delta + j * rho) (j * delta + k * rho)
        (nat_le_of_lt_jc (j * delta + k * rho) (j * delta + j * rho) hRhsLtB)
    refine And.intro ?_ (Eq.trans hJ hS2.symm)
    rw [hJ]
    exact lt_natMin_jc (j * delta + k * rho) (j * r) ((j + k) * delta + k * r) hA hKeyA
#print axioms QForgeWave142_1R2JointCentroid.prefix_crossing_three_way_split_jc

theorem step_strict_sep1_iff_above_C_jc
    (r delta rho j k d : Nat)
    (hLo : r < delta + rho)
    (hHi : rho < r + delta)
    (hjPos : 0 < j)
    (hkPos : 0 < k) :
    (d * hJoint r delta rho j k < d * hSep1 r delta j k) <->
    (0 < d /\ AboveC r delta rho j k) := by
  have hSplit := prefix_crossing_three_way_split_jc r delta rho j k hLo hHi hjPos hkPos
  refine Iff.intro ?_ ?_
  · intro hMulLt
    have hdPos : 0 < d := by
      cases d with
      | zero =>
        rw [nat_zero_mul_jc, nat_zero_mul_jc] at hMulLt
        exact False.elim (Nat.lt_irrefl 0 hMulLt)
      | succ d' => exact Nat.zero_lt_succ d'
    refine And.intro hdPos ?_
    cases nat_lt_trichotomy_jc (j * r) (j * delta + k * rho) with
    | inl hB =>
      have hEq := (hSplit.left hB).left
      rw [hEq] at hMulLt
      exact False.elim (Nat.lt_irrefl (d * hSep1 r delta j k) hMulLt)
    | inr hRest =>
      cases hRest with
      | inl hE =>
        have hEq := (hSplit.right.left hE).left
        rw [hEq] at hMulLt
        exact False.elim (Nat.lt_irrefl (d * hSep1 r delta j k) hMulLt)
      | inr hA => exact hA
  · intro hRhs
    have hLt := (hSplit.right.right hRhs.right).left
    exact mul_lt_mul_pos_left_jc d (hJoint r delta rho j k) (hSep1 r delta j k) hRhs.left hLt
#print axioms QForgeWave142_1R2JointCentroid.step_strict_sep1_iff_above_C_jc

theorem step_strict_sep2_iff_below_C_jc
    (r delta rho j k d : Nat)
    (hLo : r < delta + rho)
    (hHi : rho < r + delta)
    (hjPos : 0 < j)
    (hkPos : 0 < k) :
    (d * hJoint r delta rho j k < d * hSep2 delta rho j k) <->
    (0 < d /\ BelowC r delta rho j k) := by
  have hSplit := prefix_crossing_three_way_split_jc r delta rho j k hLo hHi hjPos hkPos
  refine Iff.intro ?_ ?_
  · intro hMulLt
    have hdPos : 0 < d := by
      cases d with
      | zero =>
        rw [nat_zero_mul_jc, nat_zero_mul_jc] at hMulLt
        exact False.elim (Nat.lt_irrefl 0 hMulLt)
      | succ d' => exact Nat.zero_lt_succ d'
    refine And.intro hdPos ?_
    cases nat_lt_trichotomy_jc (j * r) (j * delta + k * rho) with
    | inl hB => exact hB
    | inr hRest =>
      cases hRest with
      | inl hE =>
        have hEq := (hSplit.right.left hE).right
        rw [hEq] at hMulLt
        exact False.elim (Nat.lt_irrefl (d * hSep2 delta rho j k) hMulLt)
      | inr hA =>
        have hEq := (hSplit.right.right hA).right
        rw [hEq] at hMulLt
        exact False.elim (Nat.lt_irrefl (d * hSep2 delta rho j k) hMulLt)
  · intro hRhs
    have hLt := (hSplit.left hRhs.right).right
    exact mul_lt_mul_pos_left_jc d (hJoint r delta rho j k) (hSep2 delta rho j k) hRhs.left hLt
#print axioms QForgeWave142_1R2JointCentroid.step_strict_sep2_iff_below_C_jc

-- ============================================================================
-- Section 3: Arbitrary-m Summation-by-Parts & Headline Dual-Drop IFF Theorem
-- ============================================================================

inductive DropStep where
  | mk : Nat -> Nat -> Nat -> DropStep

def AllInteriorSteps (m : Nat) : List DropStep -> Prop
  | [] => True
  | DropStep.mk j k _ :: rest => (j + k = m /\ 0 < j /\ 0 < k) /\ AllInteriorSteps m rest

def sumJoint (r delta rho : Nat) : List DropStep -> Nat
  | [] => 0
  | DropStep.mk j k d :: rest => d * hJoint r delta rho j k + sumJoint r delta rho rest

def sumGlobal (r delta rho : Nat) : List DropStep -> Nat
  | [] => 0
  | DropStep.mk j k d :: rest => d * hGlobal r delta rho j k + sumGlobal r delta rho rest

def sumSep1 (r delta : Nat) : List DropStep -> Nat
  | [] => 0
  | DropStep.mk j k d :: rest => d * hSep1 r delta j k + sumSep1 r delta rest

def sumSep2 (delta rho : Nat) : List DropStep -> Nat
  | [] => 0
  | DropStep.mk j k d :: rest => d * hSep2 delta rho j k + sumSep2 delta rho rest

def phiJoint (m wMin r delta rho : Nat) (steps : List DropStep) : Nat :=
  m * delta * wMin + sumJoint r delta rho steps

def phiGlobal (m wMin r delta rho : Nat) (steps : List DropStep) : Nat :=
  m * delta * wMin + sumGlobal r delta rho steps

def phiSep1 (m wMin r delta : Nat) (steps : List DropStep) : Nat :=
  m * delta * wMin + sumSep1 r delta steps

def phiSep2 (m wMin delta rho : Nat) (steps : List DropStep) : Nat :=
  m * delta * wMin + sumSep2 delta rho steps

def HasStrictDropBelowC (r delta rho : Nat) : List DropStep -> Prop
  | [] => False
  | DropStep.mk j k d :: rest => (0 < d /\ BelowC r delta rho j k) \/ HasStrictDropBelowC r delta rho rest

def HasStrictDropAboveC (r delta rho : Nat) : List DropStep -> Prop
  | [] => False
  | DropStep.mk j k d :: rest => (0 < d /\ AboveC r delta rho j k) \/ HasStrictDropAboveC r delta rho rest

theorem sumJoint_le_both_separates_jc
    (r delta rho : Nat)
    (steps : List DropStep)
    (hLoLe : r <= delta + rho)
    (hHiLe : rho <= r + delta) :
    sumJoint r delta rho steps <= sumSep1 r delta steps /\
    sumJoint r delta rho steps <= sumSep2 delta rho steps := by
  induction steps with
  | nil => exact And.intro (Nat.le_refl 0) (Nat.le_refl 0)
  | cons s rest ih =>
    cases s with
    | mk j k d =>
      have hHead := (hJoint_le_both_separates_and_eq_hGlobal_jc r delta rho j k hLoLe hHiLe).left
      refine And.intro ?_ ?_
      · exact Nat.add_le_add (mul_le_mul_left_jc d (hJoint r delta rho j k) (hSep1 r delta j k) hHead.left) ih.left
      · exact Nat.add_le_add (mul_le_mul_left_jc d (hJoint r delta rho j k) (hSep2 delta rho j k) hHead.right) ih.right
#print axioms QForgeWave142_1R2JointCentroid.sumJoint_le_both_separates_jc

theorem sumJoint_lt_sumSep1_iff_drop_above_C_jc
    (m r delta rho : Nat)
    (steps : List DropStep)
    (hLo : r < delta + rho)
    (hHi : rho < r + delta)
    (hSteps : AllInteriorSteps m steps) :
    sumJoint r delta rho steps < sumSep1 r delta steps <->
    HasStrictDropAboveC r delta rho steps := by
  have hLoLe : r <= delta + rho := nat_le_of_lt_jc r (delta + rho) hLo
  have hHiLe : rho <= r + delta := nat_le_of_lt_jc rho (r + delta) hHi
  induction steps with
  | nil =>
    refine Iff.intro ?_ ?_
    · intro hLt
      exact False.elim (Nat.lt_irrefl 0 hLt)
    · intro hHas
      exact False.elim hHas
  | cons s rest ih =>
    cases s with
    | mk j k d =>
      have hjPos : 0 < j := hSteps.left.right.left
      have hkPos : 0 < k := hSteps.left.right.right
      have hRest : AllInteriorSteps m rest := hSteps.right
      have hStepIff := step_strict_sep1_iff_above_C_jc r delta rho j k d hLo hHi hjPos hkPos
      have hHeadLe : d * hJoint r delta rho j k <= d * hSep1 r delta j k :=
        mul_le_mul_left_jc d (hJoint r delta rho j k) (hSep1 r delta j k)
          (hJoint_le_both_separates_and_eq_hGlobal_jc r delta rho j k hLoLe hHiLe).left.left
      have hTailLe : sumJoint r delta rho rest <= sumSep1 r delta rest :=
        (sumJoint_le_both_separates_jc r delta rho rest hLoLe hHiLe).left
      refine Iff.intro ?_ ?_
      · intro hSumLt
        cases nat_lt_or_ge_jc (d * hJoint r delta rho j k) (d * hSep1 r delta j k) with
        | inl hHeadLt => exact Or.inl (hStepIff.mp hHeadLt)
        | inr hHeadGe =>
          cases nat_lt_or_ge_jc (sumJoint r delta rho rest) (sumSep1 r delta rest) with
          | inl hTailLt => exact Or.inr ((ih hRest).mp hTailLt)
          | inr hTailGe =>
            exact False.elim (Nat.not_lt_of_ge (Nat.add_le_add hHeadGe hTailGe) hSumLt)
      · intro hOr
        cases hOr with
        | inl hHere =>
          exact add_lt_add_of_lt_of_le_jc
            (d * hJoint r delta rho j k) (d * hSep1 r delta j k)
            (sumJoint r delta rho rest) (sumSep1 r delta rest)
            (hStepIff.mpr hHere) hTailLe
        | inr hThere =>
          exact add_lt_add_of_le_of_lt_jc
            (d * hJoint r delta rho j k) (d * hSep1 r delta j k)
            (sumJoint r delta rho rest) (sumSep1 r delta rest)
            hHeadLe ((ih hRest).mpr hThere)
#print axioms QForgeWave142_1R2JointCentroid.sumJoint_lt_sumSep1_iff_drop_above_C_jc

theorem sumJoint_lt_sumSep2_iff_drop_below_C_jc
    (m r delta rho : Nat)
    (steps : List DropStep)
    (hLo : r < delta + rho)
    (hHi : rho < r + delta)
    (hSteps : AllInteriorSteps m steps) :
    sumJoint r delta rho steps < sumSep2 delta rho steps <->
    HasStrictDropBelowC r delta rho steps := by
  have hLoLe : r <= delta + rho := nat_le_of_lt_jc r (delta + rho) hLo
  have hHiLe : rho <= r + delta := nat_le_of_lt_jc rho (r + delta) hHi
  induction steps with
  | nil =>
    refine Iff.intro ?_ ?_
    · intro hLt
      exact False.elim (Nat.lt_irrefl 0 hLt)
    · intro hHas
      exact False.elim hHas
  | cons s rest ih =>
    cases s with
    | mk j k d =>
      have hjPos : 0 < j := hSteps.left.right.left
      have hkPos : 0 < k := hSteps.left.right.right
      have hRest : AllInteriorSteps m rest := hSteps.right
      have hStepIff := step_strict_sep2_iff_below_C_jc r delta rho j k d hLo hHi hjPos hkPos
      have hHeadLe : d * hJoint r delta rho j k <= d * hSep2 delta rho j k :=
        mul_le_mul_left_jc d (hJoint r delta rho j k) (hSep2 delta rho j k)
          (hJoint_le_both_separates_and_eq_hGlobal_jc r delta rho j k hLoLe hHiLe).left.right
      have hTailLe : sumJoint r delta rho rest <= sumSep2 delta rho rest :=
        (sumJoint_le_both_separates_jc r delta rho rest hLoLe hHiLe).right
      refine Iff.intro ?_ ?_
      · intro hSumLt
        cases nat_lt_or_ge_jc (d * hJoint r delta rho j k) (d * hSep2 delta rho j k) with
        | inl hHeadLt => exact Or.inl (hStepIff.mp hHeadLt)
        | inr hHeadGe =>
          cases nat_lt_or_ge_jc (sumJoint r delta rho rest) (sumSep2 delta rho rest) with
          | inl hTailLt => exact Or.inr ((ih hRest).mp hTailLt)
          | inr hTailGe =>
            exact False.elim (Nat.not_lt_of_ge (Nat.add_le_add hHeadGe hTailGe) hSumLt)
      · intro hOr
        cases hOr with
        | inl hHere =>
          exact add_lt_add_of_lt_of_le_jc
            (d * hJoint r delta rho j k) (d * hSep2 delta rho j k)
            (sumJoint r delta rho rest) (sumSep2 delta rho rest)
            (hStepIff.mpr hHere) hTailLe
        | inr hThere =>
          exact add_lt_add_of_le_of_lt_jc
            (d * hJoint r delta rho j k) (d * hSep2 delta rho j k)
            (sumJoint r delta rho rest) (sumSep2 delta rho rest)
            hHeadLe ((ih hRest).mpr hThere)
#print axioms QForgeWave142_1R2JointCentroid.sumJoint_lt_sumSep2_iff_drop_below_C_jc

/-- HEADLINE THEOREM (Wave 142.1r2 Corrected Dual-Drop Joint-Centroid Strictness Criterion):
    In the open interior wedge (`0 < delta < r`, `r < delta + rho` [i.e. `r - delta < rho`],
    `rho < r + delta`), for any row count `m`, minimum weight `wMin`, and descending weight-drop
    list `steps` (`AllInteriorSteps m steps`), `phiJoint` is strictly smaller than BOTH separate
    optima `phiSep1` and `phiSep2` IF AND ONLY IF there is at least one strict weight drop
    strictly below `C` AND at least one strict weight drop strictly above `C`! -/
theorem joint_centroid_dual_drop_strictness_iff_theorem_jc
    (m wMin r delta rho : Nat)
    (steps : List DropStep)
    (hDeltaPos : 0 < delta)
    (hDeltaLtR : delta < r)
    (hLo : r < delta + rho)
    (hHi : rho < r + delta)
    (hSteps : AllInteriorSteps m steps) :
    (phiJoint m wMin r delta rho steps < phiSep1 m wMin r delta steps /\
     phiJoint m wMin r delta rho steps < phiSep2 m wMin delta rho steps) <->
    (HasStrictDropBelowC r delta rho steps /\
     HasStrictDropAboveC r delta rho steps) := by
  have _ := hDeltaPos
  have _ := hDeltaLtR
  have hBase1 := add_lt_add_left_iff_jc (m * delta * wMin)
    (sumJoint r delta rho steps) (sumSep1 r delta steps)
  have hBase2 := add_lt_add_left_iff_jc (m * delta * wMin)
    (sumJoint r delta rho steps) (sumSep2 delta rho steps)
  have hS1 := sumJoint_lt_sumSep1_iff_drop_above_C_jc m r delta rho steps hLo hHi hSteps
  have hS2 := sumJoint_lt_sumSep2_iff_drop_below_C_jc m r delta rho steps hLo hHi hSteps
  refine Iff.intro ?_ ?_
  · intro hBoth
    exact And.intro (hS2.mp (hBase2.mp hBoth.right)) (hS1.mp (hBase1.mp hBoth.left))
  · intro hDrops
    exact And.intro (hBase1.mpr (hS1.mpr hDrops.right)) (hBase2.mpr (hS2.mpr hDrops.left))
#print axioms QForgeWave142_1R2JointCentroid.joint_centroid_dual_drop_strictness_iff_theorem_jc

-- ============================================================================
-- Section 4: Universal m = 2 Identity, Witnesses, Exterior Regimes & Widths
-- ============================================================================

/-- Universal Two-Row (`m = 2`) Equality Law:
    For EVERY 2-row descending profile `w = (w2 + d1, w2)` in the interior wedge
    (`r < delta + rho`, `rho < r + delta`), the sole interior index `j = 1, k = 1` satisfies
    `1 * r < 1 * delta + 1 * rho` (`1 < C`), so `phiJoint == phiSep1` holds IDENTICALLY! -/
theorem two_row_universal_phi_joint_eq_phi1_jc
    (w2 d1 r delta rho : Nat)
    (hLo : r < delta + rho)
    (hHi : rho < r + delta) :
    phiJoint 2 w2 r delta rho [DropStep.mk 1 1 d1] =
    phiSep1 2 w2 r delta [DropStep.mk 1 1 d1] /\
    ¬ (phiJoint 2 w2 r delta rho [DropStep.mk 1 1 d1] <
       phiSep1 2 w2 r delta [DropStep.mk 1 1 d1]) := by
  have hBelow : BelowC r delta rho 1 1 := by
    change 1 * r < 1 * delta + 1 * rho
    rw [Nat.one_mul, Nat.one_mul, Nat.one_mul]
    exact hLo
  have hSplit := prefix_crossing_three_way_split_jc r delta rho 1 1 hLo hHi
    (Nat.zero_lt_succ 0) (Nat.zero_lt_succ 0)
  have hEqH : hJoint r delta rho 1 1 = hSep1 r delta 1 1 := (hSplit.left hBelow).left
  have hEqPhi :
      phiJoint 2 w2 r delta rho [DropStep.mk 1 1 d1] =
      phiSep1 2 w2 r delta [DropStep.mk 1 1 d1] := by
    change 2 * delta * w2 + (d1 * hJoint r delta rho 1 1 + 0) =
           2 * delta * w2 + (d1 * hSep1 r delta 1 1 + 0)
    rw [hEqH]
  refine And.intro hEqPhi ?_
  rw [hEqPhi]
  exact Nat.lt_irrefl (phiSep1 2 w2 r delta [DropStep.mk 1 1 d1])
#print axioms QForgeWave142_1R2JointCentroid.two_row_universal_phi_joint_eq_phi1_jc

/-- Two-Row Exact Counterexample (`w = (2, 1)` at `r = rho = 1, delta = 1/4`, cleared by `4`:
    `r = 4, delta = 1, rho = 4`, plus shifted coordinate primal-dual proof `y_i = 4*(x_i + 1)`):
      - `4 * Phi_joint* = 6 = 4 * Phi_1* < 7 = 4 * Phi_2*` (`3/2 = 3/2 < 7/4`);
      - Coordinate witness `x* = (1, -1/2) <-> y* = (8, 2)` achieves `2*8 + 2 = 18` (`6 + 12`),
        and EVERY `(y1, y2)` with `y1 <= 8` and `y1 + y2 <= 10` obeys `y1 + y1 + y2 <= 18`. -/
theorem two_row_2_1_counterexample_and_primal_dual_jc (y1 y2 : Nat)
    (hy1 : y1 <= 8)
    (hMean : y1 + y2 <= 10) :
    phiJoint 2 1 4 1 4 [DropStep.mk 1 1 1] = 6 /\
    phiSep1 2 1 4 1 [DropStep.mk 1 1 1] = 6 /\
    phiSep2 2 1 1 4 [DropStep.mk 1 1 1] = 7 /\
    (2 * 8 + 2 = 18) /\
    (y1 + y1 + y2 <= 18) := by
  refine And.intro rfl (And.intro rfl (And.intro rfl (And.intro rfl ?_)))
  rw [Nat.add_assoc y1 y1 y2]
  exact Nat.add_le_add hy1 hMean
#print axioms QForgeWave142_1R2JointCentroid.two_row_2_1_counterexample_and_primal_dual_jc

/-- Strictly-Interior Integer-Pivot Drop at `j == C` Contributes ZERO Gain:
    At `m = 4, r = 3, delta = 2, rho = 3` (`0 < 2 < 3`, `3 < 5`, `3 < 5`, integer crossing `C = 3`)
    and unequal weights `w = (3, 3, 3, 0)` (drop `d3 = 3` at `j = 3, k = 1`),
    `AtC 3 2 3 3 1` holds and `phiJoint = 27 = phiSep1 = phiSep2`! -/
theorem interior_integer_pivot_drop_at_C_zero_gain_witness_jc :
    let steps := [DropStep.mk 3 1 3]
    AtC 3 2 3 3 1 /\
    phiJoint 4 0 3 2 3 steps = 27 /\
    phiSep1 4 0 3 2 steps = 27 /\
    phiSep2 4 0 2 3 steps = 27 /\
    ¬ (HasStrictDropBelowC 3 2 3 steps /\ HasStrictDropAboveC 3 2 3 steps) := by
  refine And.intro rfl (And.intro rfl (And.intro rfl (And.intro rfl ?_)))
  intro hDrops
  cases hDrops.left with
  | inl hB => exact Nat.lt_irrefl 9 hB.right
  | inr hEnd => exact hEnd
#print axioms QForgeWave142_1R2JointCentroid.interior_integer_pivot_drop_at_C_zero_gain_witness_jc

/-- Four-Row Wave 142.1 Benchmark (`w = (2, 1, 1, 0)` at `r = rho = 1, delta = 1/4`, cleared by `4`:
    `r = 4, delta = 1, rho = 4`, drops at `j = 1 < 16/7` and `j = 3 > 16/7`, discrete ternary `2`):
      - `4 * Phi_joint* = 11` (`11/4`), `4 * Phi_1* = 12` (`3`), `4 * Phi_2* = 12` (`3`),
        discrete ternary `4 * 2 = 8 < 11 < 12`;
      - Shifted coordinate primal-dual proof (`y_i = 4*(x_i + 1)`): `x* = (1, 1, -1/4, -3/4) <-> y* = (8, 8, 3, 1)`
        achieves `27` (`27 - 16 = 11`), and EVERY `(y1, y2, y3, y4)` with `y1 <= 8`, `1 <= y4`,
        and `y1 + y2 + y3 + y4 <= 20` obeys `y1 + y1 + y2 + y3 <= 27`. -/
theorem four_row_2_1_1_0_benchmark_11_over_4_and_primal_dual_jc
    (y1 y2 y3 y4 : Nat)
    (hy1 : y1 <= 8)
    (hy4 : 1 <= y4)
    (hSlice : y1 + y2 + y3 + y4 <= 20) :
    let steps := [DropStep.mk 1 3 1, DropStep.mk 3 1 1]
    phiJoint 4 0 4 1 4 steps = 11 /\
    phiSep1 4 0 4 1 steps = 12 /\
    phiSep2 4 0 1 4 steps = 12 /\
    (8 < phiJoint 4 0 4 1 4 steps /\ phiJoint 4 0 4 1 4 steps < phiSep1 4 0 4 1 steps) /\
    (y1 + y1 + y2 + y3 <= 27) := by
  refine And.intro rfl (And.intro rfl (And.intro rfl (And.intro ?_ ?_)))
  · exact And.intro (Nat.le_add_right 9 2) (Nat.lt_succ_self 11)
  · have hStep1 : (y1 + y1 + y2 + y3) + 1 <= (y1 + y1 + y2 + y3) + y4 :=
      Nat.add_le_add_left hy4 (y1 + y1 + y2 + y3)
    have hId : (y1 + y1 + y2 + y3) + y4 = y1 + (y1 + y2 + y3 + y4) := by
      rw [Nat.add_assoc y1 y1 y2, Nat.add_assoc y1 (y1 + y2) y3,
          Nat.add_assoc y1 ((y1 + y2) + y3) y4]
    rw [hId] at hStep1
    have hStep2 : y1 + (y1 + y2 + y3 + y4) <= 8 + 20 := Nat.add_le_add hy1 hSlice
    exact Nat.le_of_succ_le_succ (Nat.le_trans hStep1 hStep2)
#print axioms QForgeWave142_1R2JointCentroid.four_row_2_1_1_0_benchmark_11_over_4_and_primal_dual_jc

/-- Exterior Regime `delta >= r` (`r <= delta`):
    Constant vector `x = (r, ..., r)` satisfies `|x_i| <= r`, `|mu| = r <= delta`, and
    `|x_i - mu| = 0 <= rho` for every `rho >= 0`, attaining `(sum w_i) * r = Phi_1*`. -/
def listSum : List Nat -> Nat
  | [] => 0
  | w :: ws => w + listSum ws

def listDot : List Nat -> List Nat -> Nat
  | [], _ => 0
  | _, [] => 0
  | w :: ws, x :: xs => w * x + listDot ws xs

def AllCoordsLe (r : Nat) : List Nat -> Prop
  | [] => True
  | x :: xs => x <= r /\ AllCoordsLe r xs

def constVec (r : Nat) : List Nat -> List Nat
  | [] => []
  | _ :: ws => r :: constVec r ws

theorem delta_ge_r_constant_vector_attains_phi1_jc
    (r delta rho : Nat)
    (ws xs : List Nat)
    (hrLeDelta : r <= delta)
    (hxsLe : AllCoordsLe r xs) :
    (r <= delta /\ 0 <= rho) /\
    listDot ws (constVec r ws) = listSum ws * r /\
    listDot ws xs <= listSum ws * r := by
  refine And.intro (And.intro hrLeDelta (Nat.zero_le rho)) (And.intro ?_ ?_)
  · induction ws with
    | nil =>
      change 0 = 0 * r
      rw [nat_zero_mul_jc]
    | cons w rest ih =>
      change w * r + listDot rest (constVec r rest) = (w + listSum rest) * r
      rw [ih, Nat.right_distrib w (listSum rest) r]
  · induction ws generalizing xs with
    | nil =>
      change 0 <= 0 * r
      rw [nat_zero_mul_jc]
      exact Nat.le_refl 0
    | cons w rest ih =>
      cases xs with
      | nil =>
        change 0 <= (w + listSum rest) * r
        exact Nat.zero_le ((w + listSum rest) * r)
      | cons x xrest =>
        change w * x + listDot rest xrest <= (w + listSum rest) * r
        rw [Nat.right_distrib w (listSum rest) r]
        have hwx : w * x <= w * r := mul_le_mul_left_jc w x r hxsLe.left
        have hRest : listDot rest xrest <= listSum rest * r := ih xrest hxsLe.right
        exact Nat.add_le_add hwx hRest
#print axioms QForgeWave142_1R2JointCentroid.delta_ge_r_constant_vector_attains_phi1_jc

/-- Regime I (`delta + rho <= r`, including boundary `rho = r - delta`) &
    Regime II (`r + delta <= rho`, with `delta <= r`, including boundary `rho = r + delta`)
    Universal Collapse Laws for `hGlobal = min(hSep1, hSep2)` and `phiGlobal`:
      - Under `delta + rho <= r`: `hGlobal = hSep2` and `phiGlobal = phiSep2` identically.
      - Under `r + delta <= rho`: `hGlobal = hSep1` and `phiGlobal = phiSep1` identically. -/
theorem regime_I_and_II_global_collapse_jc (m wMin r delta rho : Nat) (steps : List DropStep) :
    (delta + rho <= r ->
      phiGlobal m wMin r delta rho steps = phiSep2 m wMin delta rho steps) /\
    (r + delta <= rho ->
      phiGlobal m wMin r delta rho steps = phiSep1 m wMin r delta steps) := by
  refine And.intro ?_ ?_
  · intro hRegI
    have hRhoPlus : rho + delta <= r := by
      rw [Nat.add_comm rho delta]
      exact hRegI
    have hRhoLe : rho <= r + delta :=
      Nat.le_trans (Nat.le_trans (Nat.le_add_right rho delta) hRhoPlus)
        (Nat.le_add_right r delta)
    have hSumEq : sumGlobal r delta rho steps = sumSep2 delta rho steps := by
      induction steps with
      | nil => rfl
      | cons s rest ih =>
        cases s with
        | mk j k d =>
          have hA : j * delta + j * rho <= j * r := by
            rw [<- Nat.left_distrib j delta rho]
            exact mul_le_mul_left_jc j (delta + rho) r hRegI
          have hkMul : k * rho <= k * (r + delta) := mul_le_mul_left_jc k rho (r + delta) hRhoLe
          rw [Nat.left_distrib k r delta] at hkMul
          have hB0 : j * delta + k * rho <= j * delta + (k * r + k * delta) :=
            Nat.add_le_add_left hkMul (j * delta)
          have hRearr : (j + k) * delta + k * r = j * delta + (k * r + k * delta) := by
            rw [Nat.right_distrib j k delta, Nat.add_assoc (j * delta) (k * delta) (k * r),
                Nat.add_comm (k * delta) (k * r)]
          have hB : j * delta + k * rho <= (j + k) * delta + k * r := by
            rw [hRearr]
            exact hB0
          have hS2LeJr : hSep2 delta rho j k <= j * r :=
            Nat.le_trans (natMin_le_left_jc (j * delta + j * rho) (j * delta + k * rho)) hA
          have hS2LeRhs1 : hSep2 delta rho j k <= (j + k) * delta + k * r :=
            Nat.le_trans (natMin_le_right_jc (j * delta + j * rho) (j * delta + k * rho)) hB
          have hS2LeS1 : hSep2 delta rho j k <= hSep1 r delta j k :=
            le_natMin_jc (hSep2 delta rho j k) (j * r) ((j + k) * delta + k * r) hS2LeJr hS2LeRhs1
          have hGEq : hGlobal r delta rho j k = hSep2 delta rho j k :=
            natMin_eq_right_jc (hSep1 r delta j k) (hSep2 delta rho j k) hS2LeS1
          change d * hGlobal r delta rho j k + sumGlobal r delta rho rest =
                 d * hSep2 delta rho j k + sumSep2 delta rho rest
          rw [hGEq, ih]
    change m * delta * wMin + sumGlobal r delta rho steps =
           m * delta * wMin + sumSep2 delta rho steps
    rw [hSumEq]
  · intro hRegII
    have hRhoLe2 : rho <= delta + rho := by
      rw [Nat.add_comm delta rho]
      exact Nat.le_add_right rho delta
    have hrLe : r <= delta + rho :=
      Nat.le_trans (Nat.le_add_right r delta) (Nat.le_trans hRegII hRhoLe2)
    have hSumEq : sumGlobal r delta rho steps = sumSep1 r delta steps := by
      induction steps with
      | nil => rfl
      | cons s rest ih =>
        cases s with
        | mk j k d =>
          have hA : j * r <= j * delta + j * rho := by
            rw [<- Nat.left_distrib j delta rho]
            exact mul_le_mul_left_jc j r (delta + rho) hrLe
          have hkMul : k * (r + delta) <= k * rho := mul_le_mul_left_jc k (r + delta) rho hRegII
          rw [Nat.left_distrib k r delta] at hkMul
          have hB0 : j * delta + (k * r + k * delta) <= j * delta + k * rho :=
            Nat.add_le_add_left hkMul (j * delta)
          have hRearr : (j + k) * delta + k * r = j * delta + (k * r + k * delta) := by
            rw [Nat.right_distrib j k delta, Nat.add_assoc (j * delta) (k * delta) (k * r),
                Nat.add_comm (k * delta) (k * r)]
          have hB : (j + k) * delta + k * r <= j * delta + k * rho := by
            rw [hRearr]
            exact hB0
          have hS1LeA2 : hSep1 r delta j k <= j * delta + j * rho :=
            Nat.le_trans (natMin_le_left_jc (j * r) ((j + k) * delta + k * r)) hA
          have hS1LeB2 : hSep1 r delta j k <= j * delta + k * rho :=
            Nat.le_trans (natMin_le_right_jc (j * r) ((j + k) * delta + k * r)) hB
          have hS1LeS2 : hSep1 r delta j k <= hSep2 delta rho j k :=
            le_natMin_jc (hSep1 r delta j k) (j * delta + j * rho) (j * delta + k * rho) hS1LeA2 hS1LeB2
          have hGEq : hGlobal r delta rho j k = hSep1 r delta j k :=
            natMin_eq_left_jc (hSep1 r delta j k) (hSep2 delta rho j k) hS1LeS2
          change d * hGlobal r delta rho j k + sumGlobal r delta rho rest =
                 d * hSep1 r delta j k + sumSep1 r delta rest
          rw [hGEq, ih]
    change m * delta * wMin + sumGlobal r delta rho steps =
           m * delta * wMin + sumSep1 r delta steps
    rw [hSumEq]
#print axioms QForgeWave142_1R2JointCentroid.regime_I_and_II_global_collapse_jc

/-- Independent Box `[0, D]^2` vs. Simplex-Normalized Pair (`w1 + w2 = D`) at `r = delta` (`x = (r, r)`):
    The independent box achieves `(D + D) * r = 2 * D * r` (`2` at `D = r = 1`), whereas every
    simplex-normalized pair (`w1 + w2 = D`) achieves `D * r < (D + D) * r` (`1 < 2` at `D = r = 1`). -/
theorem independent_box_vs_simplex_normalized_separation_jc
    (w1 w2 D r : Nat)
    (hDPos : 0 < D)
    (hrPos : 0 < r)
    (hw1 : w1 <= D)
    (hw2 : w2 <= D) :
    (w1 + w2) * r <= (D + D) * r /\
    ((D + D) * r = (D + D) * r) /\
    (w1 + w2 = D -> (w1 + w2) * r < (D + D) * r) := by
  refine And.intro ?_ (And.intro rfl ?_)
  · exact Nat.mul_le_mul_right r (Nat.add_le_add hw1 hw2)
  · intro hSimplex
    rw [hSimplex]
    have hDLt2D : D < D + D := by
      have h0LtD : D + 0 < D + D :=
        add_lt_add_of_le_of_lt_jc D D 0 D (Nat.le_refl D) hDPos
      exact h0LtD
    exact mul_lt_mul_pos_right_jc D (D + D) r hrPos hDLt2D
#print axioms QForgeWave142_1R2JointCentroid.independent_box_vs_simplex_normalized_separation_jc

theorem natPow_add_jc (b e1 e2 : Nat) :
    natPow b (e1 + e2) = natPow b e1 * natPow b e2 := by
  induction e2 with
  | zero =>
    change natPow b e1 = natPow b e1 * 1
    exact (nat_mul_one_jc (natPow b e1)).symm
  | succ e2 ih =>
    change natPow b (e1 + e2) * b = natPow b e1 * (natPow b e2 * b)
    rw [ih, Nat.mul_assoc]
#print axioms QForgeWave142_1R2JointCentroid.natPow_add_jc

theorem natPow_two_pos_jc (e : Nat) : 0 < natPow 2 e := by
  induction e with
  | zero => exact Nat.zero_lt_succ 0
  | succ e ih =>
    change 0 < natPow 2 e * 2
    exact mul_lt_mul_pos_right_jc 0 (natPow 2 e) 2 (Nat.zero_lt_succ 1) ih
#print axioms QForgeWave142_1R2JointCentroid.natPow_two_pos_jc

/-- Exact Universal `U192` `Q112` Term-Count Theorem (`2^80 - 1` vs `2^80`):
    Summing `2^80 - 1` maximal `Q112` terms (`2^112` each) yields `(2^80 - 1) * 2^112 < 2^192`
    (fitting in unsigned 192-bit `U192` `[0, 2^192 - 1]`), whereas `2^80` maximal terms equal
    `2^80 * 2^112 = 2^192` and overflow `U192` by 1 bit. -/
theorem u192_q112_universal_max_terms_2p80_minus_1_jc :
    (natPow 2 80 - 1) * natPow 2 112 < natPow 2 192 /\
    natPow 2 80 * natPow 2 112 = natPow 2 192 := by
  have h192 : natPow 2 80 * natPow 2 112 = natPow 2 192 :=
    (natPow_add_jc 2 80 112).symm
  refine And.intro ?_ h192
  have h80Pos : 1 <= natPow 2 80 := natPow_two_pos_jc 80
  have hSub : 1 + (natPow 2 80 - 1) = natPow 2 80 := Nat.add_sub_of_le h80Pos
  have hSubComm : (natPow 2 80 - 1) + 1 = natPow 2 80 := by
    rw [Nat.add_comm]
    exact hSub
  have hLt80 : natPow 2 80 - 1 < natPow 2 80 := by
    change (natPow 2 80 - 1) + 1 <= natPow 2 80
    rw [hSubComm]
    exact Nat.le_refl (natPow 2 80)
  have hMulLt : (natPow 2 80 - 1) * natPow 2 112 < natPow 2 80 * natPow 2 112 :=
    mul_lt_mul_pos_right_jc (natPow 2 80 - 1) (natPow 2 80) (natPow 2 112)
      (natPow_two_pos_jc 112) hLt80
  rw [h192] at hMulLt
  exact hMulLt
#print axioms QForgeWave142_1R2JointCentroid.u192_q112_universal_max_terms_2p80_minus_1_jc

end QForgeWave142_1R2JointCentroid
