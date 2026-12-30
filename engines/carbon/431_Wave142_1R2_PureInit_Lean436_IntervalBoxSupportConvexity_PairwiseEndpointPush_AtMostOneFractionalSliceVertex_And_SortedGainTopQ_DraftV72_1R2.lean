/-
  431_Wave142_1R2_PureInit_Lean436_IntervalBoxSupportConvexity_PairwiseEndpointPush_AtMostOneFractionalSliceVertex_And_SortedGainTopQ_DraftV72_1R2.lean

  Wave 142.1r2 Correction Branch (Gate V72.1r2 Companion Formal Addendum) — Standalone Pure-Init
  Lean 4.36.0 Formalization of Independent Nonnegative Interval-Box Support Convexity
  `h_i(x) = max(l_i * x, u_i * x)` and the Arbitrary-`m` At-Most-One-Fractional-Coordinate
  Fixed-Mean Slice-Majorization Vertex & `O(m log m)` Sorted-Gain Top-`q` Theorems.

  Standing Guardrails & Epistemic Status:
    - Artifacts 397_..425_, #426 (paused/unused), 427_..430_, and Cobalt's work remain untouched.
    - Archived 407_.hpp remains permanently quarantined; Real V72 = HOLD; QPU = false; clay_proof = 0.
    - NR09 Epistemic Status: SOURCE_STATIC_AUDIT_ONLY_AWAITING_COBALT_LEAN436_KERNEL
    - Pure `Init` Prelude only: ZERO `import`, `sorry`, `admit`, `axiom`, `opaque`, `unsafe`,
      `partial`, `native_decide`, `set_option`, `omega`, `decide`, `simp`, `dsimp`, `if_pos`,
      `if_neg`, dot-min, or structure dot-projections (`40 / 40` 1-to-1 `#print axioms`).
-/

namespace QForgeWave142_1R2IntervalVertex

-- Section 1: Constructive Pure-Init Bool, Nat Cancellation & Order Foundations
def natPred : Nat -> Nat | 0 => 0 | n + 1 => n
def natIsZeroProp : Nat -> Prop | 0 => True | _ + 1 => False
def boolIsTrueProp : Bool -> Prop | true => True | false => False
def natSuccNeZero {A : Prop} (k : Nat) (h : k + 1 = 0) : A :=
  False.elim (Eq.mp (congrArg natIsZeroProp (Eq.symm h)) True.intro)
def natZeroNeSucc {A : Prop} (k : Nat) (h : 0 = k + 1) : A :=
  False.elim (Eq.mp (congrArg natIsZeroProp h) True.intro)
def boolTrueNeFalse {A : Prop} (h : true = false) : A :=
  False.elim (Eq.mp (congrArg boolIsTrueProp h) True.intro)
def boolFalseNeTrue {A : Prop} (h : false = true) : A :=
  False.elim (Eq.mp (congrArg boolIsTrueProp (Eq.symm h)) True.intro)
def natBle : Nat -> Nat -> Bool
  | 0, _ => true
  | _ + 1, 0 => false
  | x + 1, y + 1 => natBle x y
def natBeq : Nat -> Nat -> Bool
  | 0, 0 => true
  | 0, _ + 1 => false
  | _ + 1, 0 => false
  | x + 1, y + 1 => natBeq x y
def selectBool (c tVal fVal : Bool) : Bool := match c with | true => tVal | false => fVal
def selectNat (c : Bool) (tVal fVal : Nat) : Nat := match c with | true => tVal | false => fVal
theorem bool_eq_true_or_false_ivl (c : Bool) : c = true \/ c = false := by
  cases c with | false => exact Or.inr rfl | true => exact Or.inl rfl
#print axioms QForgeWave142_1R2IntervalVertex.bool_eq_true_or_false_ivl
theorem nat_zero_add_and_zero_mul_ivl (n : Nat) : 0 + n = n /\ 0 * n = 0 := by
  refine And.intro ?_ ?_
  · induction n with | zero => rfl | succ _ ih => exact congrArg Nat.succ ih
  · induction n with | zero => rfl | succ _ ih => exact ih
#print axioms QForgeWave142_1R2IntervalVertex.nat_zero_add_and_zero_mul_ivl
theorem nat_pos_or_eq_zero_ivl (n : Nat) : n = 0 \/ 0 < n := by
  cases n with | zero => exact Or.inl rfl | succ n' => exact Or.inr (Nat.zero_lt_succ n')
#print axioms QForgeWave142_1R2IntervalVertex.nat_pos_or_eq_zero_ivl
theorem nat_add_eq_zero_ivl (a b : Nat) (h : a + b = 0) : a = 0 /\ b = 0 := by
  cases b with | zero => exact And.intro h rfl | succ b' => exact natSuccNeZero (a + b') h
#print axioms QForgeWave142_1R2IntervalVertex.nat_add_eq_zero_ivl
theorem nat_add_right_cancel_eq_and_le_ivl (a b c : Nat) : (a + c = b + c -> a = b) /\ (a + c <= b + c -> a <= b) := by
  refine And.intro ?_ ?_
  · intro h; induction c with | zero => exact h | succ _ ih => exact ih (congrArg natPred h)
  · intro h; induction c with | zero => exact h | succ _ ih => exact ih (Nat.le_of_succ_le_succ h)
#print axioms QForgeWave142_1R2IntervalVertex.nat_add_right_cancel_eq_and_le_ivl
theorem nat_three_swap_right_ivl (a b c : Nat) : (a + b) + c = (a + c) + b :=
  Eq.trans (Nat.add_assoc a b c) (Eq.trans (congrArg (fun t => a + t) (Nat.add_comm b c)) (Eq.symm (Nat.add_assoc a c b)))
#print axioms QForgeWave142_1R2IntervalVertex.nat_three_swap_right_ivl
theorem nat_four_shuffle_ivl (a b c d : Nat) : (a + b) + (c + d) = (a + d) + (c + b) := by
  have h1 : b + (c + d) = (b + d) + c :=
    Eq.trans (congrArg (fun t => b + t) (Nat.add_comm c d)) (Eq.symm (Nat.add_assoc b d c))
  have h2 : (b + d) + c = d + (c + b) :=
    Eq.trans (congrArg (fun t => t + c) (Nat.add_comm b d)) (Eq.trans (Nat.add_assoc d b c) (congrArg (fun t => d + t) (Nat.add_comm b c)))
  exact Eq.trans (Nat.add_assoc a b (c + d)) (Eq.trans (congrArg (fun t => a + t) (Eq.trans h1 h2)) (Eq.symm (Nat.add_assoc a d (c + b))))
#print axioms QForgeWave142_1R2IntervalVertex.nat_four_shuffle_ivl
theorem nat_four_interchange_ivl (a b c d : Nat) : (a + b) + (c + d) = (a + c) + (b + d) := by
  rw [Nat.add_comm c d, nat_four_shuffle_ivl a b d c, Nat.add_comm d b]
#print axioms QForgeWave142_1R2IntervalVertex.nat_four_interchange_ivl
theorem nat_le_antisymm_ivl (u v : Nat) (huv : u <= v) (hvu : v <= u) : u = v := by
  induction u generalizing v with
  | zero => cases v with | zero => rfl | succ v' => exact False.elim (Nat.not_succ_le_zero v' hvu)
  | succ u ih =>
    cases v with
    | zero => exact False.elim (Nat.not_succ_le_zero u huv)
    | succ v' => exact congrArg Nat.succ (ih v' (Nat.le_of_succ_le_succ huv) (Nat.le_of_succ_le_succ hvu))
#print axioms QForgeWave142_1R2IntervalVertex.nat_le_antisymm_ivl
theorem nat_lt_or_ge_ivl (x y : Nat) : x < y \/ y <= x := by
  induction x generalizing y with
  | zero => cases y with | zero => exact Or.inr (Nat.le_refl 0) | succ y => exact Or.inl (Nat.zero_lt_succ y)
  | succ x ih =>
    cases y with
    | zero => exact Or.inr (Nat.zero_le (x + 1))
    | succ y =>
      cases ih y with
      | inl h => exact Or.inl (Nat.succ_lt_succ h)
      | inr h => exact Or.inr (Nat.succ_le_succ h)
#print axioms QForgeWave142_1R2IntervalVertex.nat_lt_or_ge_ivl
theorem mul_le_and_lt_mul_left_ivl (k a b : Nat) : (a <= b -> k * a <= k * b) /\ (0 < k -> a < b -> k * a < k * b) := by
  refine And.intro ?_ ?_
  · intro h; rw [Nat.mul_comm k a, Nat.mul_comm k b]; exact Nat.mul_le_mul_right k h
  · intro hk hab
    induction k with
    | zero => exact False.elim (Nat.lt_irrefl 0 hk)
    | succ k ih =>
      cases k with
      | zero => rw [Nat.one_mul, Nat.one_mul]; exact hab
      | succ k' => rw [Nat.succ_mul, Nat.succ_mul]; exact Nat.add_lt_add (ih (Nat.zero_lt_succ k')) hab
#print axioms QForgeWave142_1R2IntervalVertex.mul_le_and_lt_mul_left_ivl
theorem nat_le_of_mul_le_mul_left_pos_ivl (k a b : Nat) (hk : 0 < k) (h : k * a <= k * b) : a <= b := by
  cases nat_lt_or_ge_ivl b a with
  | inl hba =>
    match mul_le_and_lt_mul_left_ivl k b a with
    | And.intro _ hLtFn => exact False.elim (Nat.not_lt_of_ge h (hLtFn hk hba))
  | inr hab => exact hab
#print axioms QForgeWave142_1R2IntervalVertex.nat_le_of_mul_le_mul_left_pos_ivl
theorem natBle_sound_ivl (x y : Nat) : (natBle x y = true -> x <= y) /\ (natBle x y = false -> y <= x) := by
  induction x generalizing y with
  | zero => exact And.intro (fun _ => Nat.zero_le y) (fun hF => boolTrueNeFalse hF)
  | succ x ih =>
    cases y with
    | zero => exact And.intro (fun hT => boolFalseNeTrue hT) (fun _ => Nat.zero_le (x + 1))
    | succ y =>
      match ih y with
      | And.intro hT hF =>
        exact And.intro (fun h => Nat.succ_le_succ (hT h)) (fun h => Nat.succ_le_succ (hF h))
#print axioms QForgeWave142_1R2IntervalVertex.natBle_sound_ivl
theorem natBeq_sound_and_refl_ivl (x y : Nat) : natBeq x x = true /\ (natBeq x y = true -> x = y) /\ (natBeq x y = false -> (x = y -> False)) := by
  have hRefl : ∀ (n : Nat), natBeq n n = true := by
    intro n; induction n with | zero => rfl | succ _ ih => exact ih
  refine And.intro (hRefl x) ?_
  induction x generalizing y with
  | zero =>
    cases y with
    | zero => exact And.intro (fun _ => rfl) (fun hF _ => boolTrueNeFalse hF)
    | succ y' => exact And.intro (fun hT => boolFalseNeTrue hT) (fun _ hEq => natZeroNeSucc y' hEq)
  | succ x ih =>
    cases y with
    | zero => exact And.intro (fun hT => boolFalseNeTrue hT) (fun _ hEq => natSuccNeZero x hEq)
    | succ y =>
      match ih y with
      | And.intro hT hF =>
        exact And.intro (fun h => congrArg Nat.succ (hT h)) (fun h hEq => hF h (congrArg natPred hEq))
#print axioms QForgeWave142_1R2IntervalVertex.natBeq_sound_and_refl_ivl

-- Section 2: Signed Scalar Algebra (`SInt`) & Convexity of `h_i(x) = max(l_i x, u_i x)`
inductive SInt where | mk : Nat -> Nat -> SInt
inductive IntervalBox where | mk : Nat -> Nat -> IntervalBox
def selectSInt (c : Bool) (tVal fVal : SInt) : SInt := match c with | true => tVal | false => fVal
def sZero : SInt := SInt.mk 0 0
def sFromNat (k : Nat) : SInt := SInt.mk k 0
def sAdd : SInt -> SInt -> SInt | SInt.mk p1 n1, SInt.mk p2 n2 => SInt.mk (p1 + p2) (n1 + n2)
def sScale (k : Nat) : SInt -> SInt | SInt.mk p n => SInt.mk (k * p) (k * n)
def sLe : SInt -> SInt -> Prop | SInt.mk p1 n1, SInt.mk p2 n2 => p1 + n2 <= p2 + n1
def sEq : SInt -> SInt -> Prop | SInt.mk p1 n1, SInt.mk p2 n2 => p1 + n2 = p2 + n1
def sLeBool : SInt -> SInt -> Bool | SInt.mk p1 n1, SInt.mk p2 n2 => natBle (p1 + n2) (p2 + n1)
def sMax : SInt -> SInt -> SInt
  | SInt.mk p1 n1, SInt.mk p2 n2 =>
    selectSInt (natBle (p1 + n2) (p2 + n1)) (SInt.mk p2 n2) (SInt.mk p1 n1)
def sDiffNat : SInt -> SInt -> Nat | SInt.mk pa na, SInt.mk pb nb => (pa + nb) - (pb + na)
def hBox (l u : Nat) (x : SInt) : SInt := sMax (sScale l x) (sScale u x)
theorem sEq_to_le_both_ivl (a b : SInt) (h : sEq a b) : sLe a b /\ sLe b a := by
  cases a with | mk pa na => cases b with | mk pb nb =>
    change pa + nb <= pb + na /\ pb + na <= pa + nb
    rw [h]; exact And.intro (Nat.le_refl (pb + na)) (Nat.le_refl (pb + na))
#print axioms QForgeWave142_1R2IntervalVertex.sEq_to_le_both_ivl
theorem sEq_sAdd_congr_ivl (a1 a2 b1 b2 : SInt) (h1 : sEq a1 a2) (h2 : sEq b1 b2) : sEq (sAdd a1 b1) (sAdd a2 b2) := by
  cases a1 with | mk pa1 na1 => cases a2 with | mk pa2 na2 =>
    cases b1 with | mk pb1 nb1 => cases b2 with | mk pb2 nb2 =>
      change (pa1 + pb1) + (na2 + nb2) = (pa2 + pb2) + (na1 + nb1)
      rw [nat_four_interchange_ivl pa1 pb1 na2 nb2, nat_four_interchange_ivl pa2 pb2 na1 nb1, h1, h2]
#print axioms QForgeWave142_1R2IntervalVertex.sEq_sAdd_congr_ivl
theorem sLe_refl_ivl (x : SInt) : sLe x x := by
  cases x with | mk px nx => exact Nat.le_refl (px + nx)
#print axioms QForgeWave142_1R2IntervalVertex.sLe_refl_ivl
theorem sLe_antisymm_ivl (x y : SInt) (hxy : sLe x y) (hyx : sLe y x) : sEq x y := by
  cases x with | mk px nx => cases y with | mk py ny => exact nat_le_antisymm_ivl (px + ny) (py + nx) hxy hyx
#print axioms QForgeWave142_1R2IntervalVertex.sLe_antisymm_ivl
theorem sLe_trans_ivl (x y z : SInt) (hxy : sLe x y) (hyz : sLe y z) : sLe x z := by
  cases x with | mk p1 n1 => cases y with | mk p2 n2 => cases z with | mk p3 n3 =>
    have hSum : (p1 + n2) + (p2 + n3) <= (p2 + n1) + (p3 + n2) := Nat.add_le_add hxy hyz
    have hR : (p2 + n1) + (p3 + n2) = (p3 + n1) + (p2 + n2) :=
      Eq.trans (nat_four_shuffle_ivl p2 n1 p3 n2) (Nat.add_comm (p2 + n2) (p3 + n1))
    rw [nat_four_shuffle_ivl p1 n2 p2 n3, hR] at hSum
    match nat_add_right_cancel_eq_and_le_ivl (p1 + n3) (p3 + n1) (p2 + n2) with
    | And.intro _ hCancelLe => exact hCancelLe hSum
#print axioms QForgeWave142_1R2IntervalVertex.sLe_trans_ivl
theorem sAdd_algebra_ivl (a b c d : SInt) : sAdd a b = sAdd b a /\ sAdd (sAdd a b) c = sAdd a (sAdd b c) /\ sAdd (sAdd a b) (sAdd c d) = sAdd (sAdd a c) (sAdd b d) := by
  cases a with | mk pa na => cases b with | mk pb nb =>
    cases c with | mk pc nc => cases d with | mk pd nd =>
      refine And.intro ?_ (And.intro ?_ ?_)
      · change SInt.mk (pa + pb) (na + nb) = SInt.mk (pb + pa) (nb + na)
        rw [Nat.add_comm pa pb, Nat.add_comm na nb]
      · change SInt.mk ((pa + pb) + pc) ((na + nb) + nc) = SInt.mk (pa + (pb + pc)) (na + (nb + nc))
        rw [Nat.add_assoc pa pb pc, Nat.add_assoc na nb nc]
      · change SInt.mk ((pa + pb) + (pc + pd)) ((na + nb) + (nc + nd)) = SInt.mk ((pa + pc) + (pb + pd)) ((na + nc) + (nb + nd))
        rw [nat_four_interchange_ivl pa pb pc pd, nat_four_interchange_ivl na nb nc nd]
#print axioms QForgeWave142_1R2IntervalVertex.sAdd_algebra_ivl
theorem sAdd_le_sAdd_ivl (a b c d : SInt) (h1 : sLe a b) (h2 : sLe c d) : sLe (sAdd a c) (sAdd b d) := by
  cases a with | mk pa na => cases b with | mk pb nb =>
    cases c with | mk pc nc => cases d with | mk pd nd =>
      change (pa + pc) + (nb + nd) <= (pb + pd) + (na + nc)
      rw [nat_four_interchange_ivl pa pc nb nd, nat_four_interchange_ivl pb pd na nc]
      exact Nat.add_le_add h1 h2
#print axioms QForgeWave142_1R2IntervalVertex.sAdd_le_sAdd_ivl
theorem sScale_dist_and_mul_ivl (j k : Nat) (x y : SInt) : sScale k (sAdd x y) = sAdd (sScale k x) (sScale k y) /\ sScale (j + k) x = sAdd (sScale j x) (sScale k x) /\ sScale (j * k) x = sScale j (sScale k x) := by
  cases x with | mk px nx => cases y with | mk py ny =>
    refine And.intro ?_ (And.intro ?_ ?_)
    · change SInt.mk (k * (px + py)) (k * (nx + ny)) = SInt.mk (k * px + k * py) (k * nx + k * ny)
      rw [Nat.left_distrib k px py, Nat.left_distrib k nx ny]
    · change SInt.mk ((j + k) * px) ((j + k) * nx) = SInt.mk (j * px + k * px) (j * nx + k * nx)
      rw [Nat.right_distrib j k px, Nat.right_distrib j k nx]
    · change SInt.mk ((j * k) * px) ((j * k) * nx) = SInt.mk (j * (k * px)) (j * (k * nx))
      rw [Nat.mul_assoc j k px, Nat.mul_assoc j k nx]
#print axioms QForgeWave142_1R2IntervalVertex.sScale_dist_and_mul_ivl
theorem sScale_le_mono_ivl (k : Nat) (x y : SInt) (h : sLe x y) : sLe (sScale k x) (sScale k y) := by
  cases x with | mk px nx => cases y with | mk py ny =>
    change k * px + k * ny <= k * py + k * nx
    rw [<- Nat.left_distrib k px ny, <- Nat.left_distrib k py nx]
    match mul_le_and_lt_mul_left_ivl k (px + ny) (py + nx) with | And.intro hMulLe _ => exact hMulLe h
#print axioms QForgeWave142_1R2IntervalVertex.sScale_le_mono_ivl
theorem sScale_pos_cancel_le_ivl (k : Nat) (x y : SInt) (hk : 0 < k) (h : sLe (sScale k x) (sScale k y)) : sLe x y := by
  cases x with | mk px nx => cases y with | mk py ny =>
    have hMul : k * (px + ny) <= k * (py + nx) := by
      rw [Nat.left_distrib k px ny, Nat.left_distrib k py nx]; exact h
    exact nat_le_of_mul_le_mul_left_pos_ivl k (px + ny) (py + nx) hk hMul
#print axioms QForgeWave142_1R2IntervalVertex.sScale_pos_cancel_le_ivl
theorem sMax_upper_and_lub_ivl (x y z : SInt) : sLe x (sMax x y) /\ sLe y (sMax x y) /\ (sMax x y = x \/ sMax x y = y) /\ (sLe x z -> sLe y z -> sLe (sMax x y) z) := by
  cases x with | mk p1 n1 => cases y with | mk p2 n2 =>
    have hDef : sMax (SInt.mk p1 n1) (SInt.mk p2 n2) = selectSInt (natBle (p1 + n2) (p2 + n1)) (SInt.mk p2 n2) (SInt.mk p1 n1) := rfl
    rw [hDef]
    match natBle_sound_ivl (p1 + n2) (p2 + n1) with
    | And.intro hT hF =>
      cases bool_eq_true_or_false_ivl (natBle (p1 + n2) (p2 + n1)) with
      | inl hbT =>
        rw [hbT]
        exact And.intro (hT hbT) (And.intro (Nat.le_refl (p2 + n2)) (And.intro (Or.inr rfl) (fun _ hyz => hyz)))
      | inr hbF =>
        rw [hbF]
        exact And.intro (Nat.le_refl (p1 + n1)) (And.intro (hF hbF) (And.intro (Or.inl rfl) (fun hxz _ => hxz)))
#print axioms QForgeWave142_1R2IntervalVertex.sMax_upper_and_lub_ivl
theorem hBox_sign_branches_and_interval_attainment_ivl (l u w p n : Nat) (hlw : l <= w) (hwu : w <= u) : sLe (sScale w (SInt.mk p n)) (hBox l u (SInt.mk p n)) /\ (n <= p -> sEq (hBox l u (SInt.mk p n)) (sScale u (SInt.mk p n))) /\ (p <= n -> sEq (hBox l u (SInt.mk p n)) (sScale l (SInt.mk p n))) := by
  have hlu : l <= u := Nat.le_trans hlw hwu
  have hCross : ∀ (x dx y dy : Nat), x * (y + dy) + (x + dx) * y <= (x + dx) * (y + dy) + x * y := by
    intro x dx y dy
    have hL : x * (y + dy) + (x + dx) * y = ((x * y + x * dy) + x * y) + dx * y := by
      rw [Nat.left_distrib x y dy, Nat.right_distrib x dx y, <- Nat.add_assoc (x * y + x * dy) (x * y) (dx * y)]
    have hR : (x + dx) * (y + dy) + x * y = (((x * y + x * dy) + x * y) + dx * y) + dx * dy := by
      rw [Nat.right_distrib x dx (y + dy), Nat.left_distrib x y dy, Nat.left_distrib dx y dy, nat_three_swap_right_ivl (x * y + x * dy) (dx * y + dx * dy) (x * y), <- Nat.add_assoc ((x * y + x * dy) + x * y) (dx * y) (dx * dy)]
    rw [hL, hR]; exact Nat.le_add_right (((x * y + x * dy) + x * y) + dx * y) (dx * dy)
  have hPosBr : ∀ (a b : Nat), a <= b -> n <= p -> sLe (sScale a (SInt.mk p n)) (sScale b (SInt.mk p n)) := by
    intro a b hab hnp
    have h := hCross a (b - a) n (p - n)
    rw [Nat.add_sub_of_le hnp, Nat.add_sub_of_le hab] at h; exact h
  have hNegBr : ∀ (a b : Nat), a <= b -> p <= n -> sLe (sScale b (SInt.mk p n)) (sScale a (SInt.mk p n)) := by
    intro a b hab hpn
    have h := hCross a (b - a) p (n - p)
    rw [Nat.add_sub_of_le hpn, Nat.add_sub_of_le hab, Nat.add_comm (a * n) (b * p), Nat.add_comm (b * n) (a * p)] at h
    exact h
  let x := SInt.mk p n
  match sMax_upper_and_lub_ivl (sScale l x) (sScale u x) (sScale u x), sMax_upper_and_lub_ivl (sScale l x) (sScale u x) (sScale l x) with
  | And.intro hLMax (And.intro hUMax (And.intro _ hLubU)), And.intro _ (And.intro _ (And.intro _ hLubL)) =>
    refine And.intro ?_ (And.intro ?_ ?_)
    · cases nat_lt_or_ge_ivl p n with
      | inl hlt =>
        exact sLe_trans_ivl (sScale w x) (sScale l x) (hBox l u x) (hNegBr l w hlw (Nat.le_trans (Nat.le_add_right p 1) hlt)) hLMax
      | inr hnp => exact sLe_trans_ivl (sScale w x) (sScale u x) (hBox l u x) (hPosBr w u hwu hnp) hUMax
    · intro hnp
      exact sLe_antisymm_ivl (hBox l u x) (sScale u x) (hLubU (hPosBr l u hlu hnp) (sLe_refl_ivl _)) hUMax
    · intro hpn
      exact sLe_antisymm_ivl (hBox l u x) (sScale l x) (hLubL (sLe_refl_ivl _) (hNegBr l u hlu hpn)) hLMax
#print axioms QForgeWave142_1R2IntervalVertex.hBox_sign_branches_and_interval_attainment_ivl
theorem hBox_monotone_and_gain_exact_ivl (l u : Nat) (b a : SInt) (hba : sLe b a) : sLe (hBox l u b) (hBox l u a) /\ sEq (hBox l u a) (sAdd (hBox l u b) (sFromNat (sDiffNat (hBox l u a) (hBox l u b)))) := by
  match sMax_upper_and_lub_ivl (sScale l a) (sScale u a) (hBox l u a), sMax_upper_and_lub_ivl (sScale l b) (sScale u b) (hBox l u a) with
  | And.intro hLa (And.intro hUa _), And.intro _ (And.intro _ (And.intro _ hLubB)) =>
    have hMono : sLe (hBox l u b) (hBox l u a) :=
      hLubB (sLe_trans_ivl (sScale l b) (sScale l a) (hBox l u a) (sScale_le_mono_ivl l b a hba) hLa)
            (sLe_trans_ivl (sScale u b) (sScale u a) (hBox l u a) (sScale_le_mono_ivl u b a hba) hUa)
    revert hMono
    cases hBox l u b with
    | mk pb nb =>
      cases hBox l u a with
      | mk pa na =>
        intro hMono
        refine And.intro hMono ?_
        change pa + nb = (pb + ((pa + nb) - (pb + na))) + na
        exact Eq.symm (Eq.trans (nat_three_swap_right_ivl pb ((pa + nb) - (pb + na)) na) (Nat.add_sub_of_le hMono))
#print axioms QForgeWave142_1R2IntervalVertex.hBox_monotone_and_gain_exact_ivl
theorem hBox_subadditive_and_pos_homog_ivl (l u alpha : Nat) (x y : SInt) : sLe (hBox l u (sAdd x y)) (sAdd (hBox l u x) (hBox l u y)) /\ sEq (hBox l u (sScale alpha x)) (sScale alpha (hBox l u x)) := by
  refine And.intro ?_ ?_
  · match sScale_dist_and_mul_ivl 0 l x y, sScale_dist_and_mul_ivl 0 u x y, sMax_upper_and_lub_ivl (sScale l x) (sScale u x) (hBox l u x), sMax_upper_and_lub_ivl (sScale l y) (sScale u y) (hBox l u y), sMax_upper_and_lub_ivl (sScale l (sAdd x y)) (sScale u (sAdd x y)) (sAdd (hBox l u x) (hBox l u y)) with
    | And.intro hDL _, And.intro hDU _, And.intro hLx (And.intro hUx _), And.intro hLy (And.intro hUy _), And.intro _ (And.intro _ (And.intro _ hLub)) =>
      have hL : sLe (sScale l (sAdd x y)) (sAdd (hBox l u x) (hBox l u y)) := by
        rw [hDL]; exact sAdd_le_sAdd_ivl (sScale l x) (hBox l u x) (sScale l y) (hBox l u y) hLx hLy
      have hU : sLe (sScale u (sAdd x y)) (sAdd (hBox l u x) (hBox l u y)) := by
        rw [hDU]; exact sAdd_le_sAdd_ivl (sScale u x) (hBox l u x) (sScale u y) (hBox l u y) hUx hUy
      exact hLub hL hU
  · have hComm : ∀ (w : Nat), sScale w (sScale alpha x) = sScale alpha (sScale w x) := by
      intro w
      match sScale_dist_and_mul_ivl w alpha x x, sScale_dist_and_mul_ivl alpha w x x with
      | And.intro _ (And.intro _ hA1), And.intro _ (And.intro _ hA2) => rw [<- hA1, <- hA2, Nat.mul_comm w alpha]
    match sMax_upper_and_lub_ivl (sScale l x) (sScale u x) (hBox l u x), sMax_upper_and_lub_ivl (sScale l (sScale alpha x)) (sScale u (sScale alpha x))
            (sScale alpha (hBox l u x)) with
    | And.intro hLx (And.intro hUx (And.intro hChoice _)), And.intro hLa (And.intro hUa (And.intro _ hLubA)) =>
      have hLUp : sLe (sScale l (sScale alpha x)) (sScale alpha (hBox l u x)) := by
        rw [hComm l]; exact sScale_le_mono_ivl alpha (sScale l x) (hBox l u x) hLx
      have hUUp : sLe (sScale u (sScale alpha x)) (sScale alpha (hBox l u x)) := by
        rw [hComm u]; exact sScale_le_mono_ivl alpha (sScale u x) (hBox l u x) hUx
      have hLe2 : sLe (sScale alpha (hBox l u x)) (hBox l u (sScale alpha x)) := by
        change sLe (sScale alpha (sMax (sScale l x) (sScale u x))) (hBox l u (sScale alpha x))
        cases hChoice with
        | inl hEqL => rw [hEqL, <- hComm l]; exact hLa
        | inr hEqU => rw [hEqU, <- hComm u]; exact hUa
      exact sLe_antisymm_ivl (hBox l u (sScale alpha x)) (sScale alpha (hBox l u x)) (hLubA hLUp hUUp) hLe2
#print axioms QForgeWave142_1R2IntervalVertex.hBox_subadditive_and_pos_homog_ivl
theorem hBox_convex_combination_ivl (l u alpha beta : Nat) (x y : SInt) : sLe (hBox l u (sAdd (sScale alpha x) (sScale beta y))) (sAdd (sScale alpha (hBox l u x)) (sScale beta (hBox l u y))) := by
  match hBox_subadditive_and_pos_homog_ivl l u alpha (sScale alpha x) (sScale beta y), hBox_subadditive_and_pos_homog_ivl l u alpha x y, hBox_subadditive_and_pos_homog_ivl l u beta y x with
  | And.intro hSub _, And.intro _ hHomA, And.intro _ hHomB =>
    match sEq_to_le_both_ivl (hBox l u (sScale alpha x)) (sScale alpha (hBox l u x)) hHomA, sEq_to_le_both_ivl (hBox l u (sScale beta y)) (sScale beta (hBox l u y)) hHomB with
    | And.intro hLeA _, And.intro hLeB _ =>
      exact sLe_trans_ivl _ _ _ hSub (sAdd_le_sAdd_ivl (hBox l u (sScale alpha x)) (sScale alpha (hBox l u x))
                          (hBox l u (sScale beta y)) (sScale beta (hBox l u y)) hLeA hLeB)
#print axioms QForgeWave142_1R2IntervalVertex.hBox_convex_combination_ivl
def SameLenSInt : List IntervalBox -> List SInt -> Prop
  | [], [] => True | _ :: bs, _ :: xs => SameLenSInt bs xs | _, _ => False
def sumHBoxVec : List IntervalBox -> List SInt -> SInt
  | [], _ => sZero | _, [] => sZero
  | IntervalBox.mk l u :: bs, x :: xs => sAdd (hBox l u x) (sumHBoxVec bs xs)
def linCombVec (alpha : Nat) : List SInt -> Nat -> List SInt -> List SInt
  | [], _, _ => [] | _, _, [] => []
  | x :: xs, beta, y :: ys => sAdd (sScale alpha x) (sScale beta y) :: linCombVec alpha xs beta ys
def weightedDotVec : List Nat -> List SInt -> SInt
  | [], _ => sZero | _, [] => sZero | w :: ws, x :: xs => sAdd (sScale w x) (weightedDotVec ws xs)
def WeightsInBoxes : List Nat -> List IntervalBox -> Prop
  | [], [] => True | w :: ws, IntervalBox.mk l u :: bs => (l <= w /\ w <= u) /\ WeightsInBoxes ws bs
  | _, _ => False
def BoxesOrdered : List IntervalBox -> Prop
  | [] => True | IntervalBox.mk l u :: bs => l <= u /\ BoxesOrdered bs
def AllCornerWeights : List Nat -> List IntervalBox -> Prop
  | [], [] => True | w :: ws, IntervalBox.mk l u :: bs => (w = l \/ w = u) /\ AllCornerWeights ws bs
  | _, _ => False
def optimalCornerWeights : List IntervalBox -> List SInt -> List Nat
  | [], _ => []
  | IntervalBox.mk l _ :: bs, [] => l :: optimalCornerWeights bs []
  | IntervalBox.mk l u :: bs, SInt.mk p n :: xs => selectNat (natBle n p) u l :: optimalCornerWeights bs xs
theorem sumHBoxVec_convex_combination_ivl (boxes : List IntervalBox) (alpha beta : Nat) (xs ys : List SInt) (hLx : SameLenSInt boxes xs) (hLy : SameLenSInt boxes ys) : sLe (sumHBoxVec boxes (linCombVec alpha xs beta ys)) (sAdd (sScale alpha (sumHBoxVec boxes xs)) (sScale beta (sumHBoxVec boxes ys))) := by
  induction boxes generalizing xs ys with
  | nil => exact Nat.le_refl 0
  | cons box restB ih =>
    cases box with | mk l u =>
      cases xs with
      | nil => exact False.elim hLx
      | cons x restX =>
        cases ys with
        | nil => exact False.elim hLy
        | cons y restY =>
          have hComb := sAdd_le_sAdd_ivl
            (hBox l u (sAdd (sScale alpha x) (sScale beta y)))
            (sAdd (sScale alpha (hBox l u x)) (sScale beta (hBox l u y)))
            (sumHBoxVec restB (linCombVec alpha restX beta restY))
            (sAdd (sScale alpha (sumHBoxVec restB restX)) (sScale beta (sumHBoxVec restB restY)))
            (hBox_convex_combination_ivl l u alpha beta x y) (ih restX restY hLx hLy)
          match sScale_dist_and_mul_ivl 0 alpha (hBox l u x) (sumHBoxVec restB restX), sScale_dist_and_mul_ivl 0 beta (hBox l u y) (sumHBoxVec restB restY), sAdd_algebra_ivl (sScale alpha (hBox l u x)) (sScale beta (hBox l u y))
                  (sScale alpha (sumHBoxVec restB restX)) (sScale beta (sumHBoxVec restB restY)) with
          | And.intro hDA _, And.intro hDB _, And.intro _ (And.intro _ hInter) =>
            change sLe (sAdd (hBox l u (sAdd (sScale alpha x) (sScale beta y))) (sumHBoxVec restB (linCombVec alpha restX beta restY)))
                       (sAdd (sScale alpha (sAdd (hBox l u x) (sumHBoxVec restB restX)))
                             (sScale beta (sAdd (hBox l u y) (sumHBoxVec restB restY))))
            rw [hDA, hDB, <- hInter]; exact hComb
#print axioms QForgeWave142_1R2IntervalVertex.sumHBoxVec_convex_combination_ivl
theorem sumHBoxVec_upper_envelope_and_corner_attainment_ivl (boxes : List IntervalBox) (xs : List SInt) (ws : List Nat) (hLx : SameLenSInt boxes xs) : (WeightsInBoxes ws boxes -> sLe (weightedDotVec ws xs) (sumHBoxVec boxes xs)) /\ (BoxesOrdered boxes -> WeightsInBoxes (optimalCornerWeights boxes xs) boxes /\ AllCornerWeights (optimalCornerWeights boxes xs) boxes /\ sEq (sumHBoxVec boxes xs) (weightedDotVec (optimalCornerWeights boxes xs) xs)) := by
  refine And.intro ?_ ?_
  · intro hW
    induction boxes generalizing xs ws with
    | nil => cases ws with | nil => exact Nat.le_refl 0 | cons _ _ => exact False.elim hW
    | cons box restB ih =>
      cases box with | mk l u =>
        cases xs with
        | nil => exact False.elim hLx
        | cons x restX =>
          cases ws with
          | nil => exact False.elim hW
          | cons w restW =>
            match hW with
            | And.intro (And.intro hlw hwu) hwRest =>
              cases x with | mk p n =>
                match hBox_sign_branches_and_interval_attainment_ivl l u w p n hlw hwu with
                | And.intro hHead _ =>
                  exact sAdd_le_sAdd_ivl _ _ _ _ hHead (ih restX restW hLx hwRest)
  · intro hOrd
    induction boxes generalizing xs with
    | nil => exact And.intro True.intro (And.intro True.intro rfl)
    | cons box restB ih =>
      cases box with | mk l u =>
        cases xs with
        | nil => exact False.elim hLx
        | cons x restX =>
          match hOrd with
          | And.intro hlu hOrdRest =>
            match ih restX hLx hOrdRest with
            | And.intro hWRest (And.intro hCRest hEqRest) =>
              cases x with | mk p n =>
                have hOptDef : optimalCornerWeights (IntervalBox.mk l u :: restB) (SInt.mk p n :: restX) = selectNat (natBle n p) u l :: optimalCornerWeights restB restX := rfl
                rw [hOptDef]
                match natBle_sound_ivl n p with
                | And.intro hBleT hBleF =>
                  cases bool_eq_true_or_false_ivl (natBle n p) with
                  | inl hbT =>
                    rw [hbT]
                    match hBox_sign_branches_and_interval_attainment_ivl l u u p n hlu (Nat.le_refl u) with
                    | And.intro _ (And.intro hPos _) =>
                      exact And.intro (And.intro (And.intro hlu (Nat.le_refl u)) hWRest) (And.intro (And.intro (Or.inr rfl) hCRest)
                          (sEq_sAdd_congr_ivl _ _ _ _ (hPos (hBleT hbT)) hEqRest))
                  | inr hbF =>
                    rw [hbF]
                    match hBox_sign_branches_and_interval_attainment_ivl l u l p n (Nat.le_refl l) hlu with
                    | And.intro _ (And.intro _ hNeg) =>
                      exact And.intro (And.intro (And.intro (Nat.le_refl l) hlu) hWRest) (And.intro (And.intro (Or.inl rfl) hCRest)
                          (sEq_sAdd_congr_ivl _ _ _ _ (hNeg (hBleF hbF)) hEqRest))
#print axioms QForgeWave142_1R2IntervalVertex.sumHBoxVec_upper_envelope_and_corner_attainment_ivl

-- Section 3: Pairwise Convex Endpoint Push & At-Most-One-Fractional Slice Vertex
inductive NatPair where | mk : Nat -> Nat -> NatPair
def pairFst : NatPair -> Nat | NatPair.mk a _ => a
def pairSnd : NatPair -> Nat | NatPair.mk _ b => b
def selectPair (c : Bool) (tVal fVal : NatPair) : NatPair := match c with | true => tVal | false => fVal
inductive HeadTailPair where | mk : Nat -> List Nat -> HeadTailPair
def htHead : HeadTailPair -> Nat | HeadTailPair.mk h _ => h
def htTail : HeadTailPair -> List Nat | HeadTailPair.mk _ t => t
def selectHT (c : Bool) (tVal fVal : HeadTailPair) : HeadTailPair := match c with | true => tVal | false => fVal
def sliceCoord (b : SInt) (e : Nat) : SInt := sAdd b (sFromNat e)
def sliceCoords (b : SInt) : List Nat -> List SInt | [] => [] | e :: es => sliceCoord b e :: sliceCoords b es
def hBoxExcess (box : IntervalBox) (b : SInt) (e : Nat) : SInt :=
  match box with | IntervalBox.mk l u => hBox l u (sliceCoord b e)
def sumHBoxExcess : List IntervalBox -> SInt -> List Nat -> SInt
  | [], _, _ => sZero | _, _, [] => sZero
  | box :: bs, b, e :: es => sAdd (hBoxExcess box b e) (sumHBoxExcess bs b es)
def SameLen : List IntervalBox -> List Nat -> Prop
  | [], [] => True | _ :: bs, _ :: es => SameLen bs es | _, _ => False
def listSum : List Nat -> Nat | [] => 0 | e :: es => e + listSum es
def AllLe (Delta : Nat) : List Nat -> Prop | [] => True | e :: es => e <= Delta /\ AllLe Delta es
def IsEndpoint (Delta e : Nat) : Prop := e = 0 \/ e = Delta
def isEndpointBool (Delta e : Nat) : Bool := selectBool (natBeq e 0) true (natBeq e Delta)
def AllEndpoints (Delta : Nat) : List Nat -> Prop | [] => True | e :: es => IsEndpoint Delta e /\ AllEndpoints Delta es
def AtMostOneFractional (Delta : Nat) : List Nat -> Prop
  | [] => True
  | e :: es => AllEndpoints Delta es \/ (IsEndpoint Delta e /\ AtMostOneFractional Delta es)
theorem convex_two_way_selector_le_ivl (a1 a2 : Nat) (Horig candA candB : SInt) (hZeroEq : a1 + a2 = 0 -> Horig = candB /\ Horig = candA) (hConv : sLe (sScale (a1 + a2) Horig) (sAdd (sScale a1 candA) (sScale a2 candB))) : (sLeBool candA candB = true -> sLe Horig candB) /\ (sLeBool candA candB = false -> sLe Horig candA) := by
  have hsLeSound : (sLeBool candA candB = true -> sLe candA candB) /\ (sLeBool candA candB = false -> sLe candB candA) := by
    cases candA with | mk pA nA => cases candB with | mk pB nB => exact natBle_sound_ivl (pA + nB) (pB + nA)
  match hsLeSound with
  | And.intro hAB hBA =>
    refine And.intro ?_ ?_
    · intro hT
      cases nat_pos_or_eq_zero_ivl (a1 + a2) with
      | inl hZ => match hZeroEq hZ with | And.intro hEqB _ => rw [hEqB]; exact sLe_refl_ivl candB
      | inr hPos =>
        match sScale_dist_and_mul_ivl a1 a2 candB sZero with
        | And.intro _ (And.intro hAddSc _) =>
          have hStep : sLe (sAdd (sScale a1 candA) (sScale a2 candB)) (sScale (a1 + a2) candB) := by
            rw [hAddSc]
            exact sAdd_le_sAdd_ivl _ _ _ _ (sScale_le_mono_ivl a1 candA candB (hAB hT)) (sLe_refl_ivl _)
          exact sScale_pos_cancel_le_ivl (a1 + a2) Horig candB hPos (sLe_trans_ivl _ _ _ hConv hStep)
    · intro hF
      cases nat_pos_or_eq_zero_ivl (a1 + a2) with
      | inl hZ => match hZeroEq hZ with | And.intro _ hEqA => rw [hEqA]; exact sLe_refl_ivl candA
      | inr hPos =>
        match sScale_dist_and_mul_ivl a1 a2 candA sZero with
        | And.intro _ (And.intro hAddSc _) =>
          have hStep : sLe (sAdd (sScale a1 candA) (sScale a2 candB)) (sScale (a1 + a2) candA) := by
            rw [hAddSc]
            exact sAdd_le_sAdd_ivl _ _ _ _ (sLe_refl_ivl _) (sScale_le_mono_ivl a2 candB candA (hBA hF))
          exact sScale_pos_cancel_le_ivl (a1 + a2) Horig candA hPos (sLe_trans_ivl _ _ _ hConv hStep)
#print axioms QForgeWave142_1R2IntervalVertex.convex_two_way_selector_le_ivl
def pushPair (Delta : Nat) (b : SInt) (box1 box2 : IntervalBox) (e1 e2 : Nat) : NatPair :=
  let S := e1 + e2
  let R := S - Delta
  let lowCand0S := sAdd (hBoxExcess box1 b 0) (hBoxExcess box2 b S)
  let lowCandS0 := sAdd (hBoxExcess box1 b S) (hBoxExcess box2 b 0)
  let lowChoice := selectPair (sLeBool lowCandS0 lowCand0S) (NatPair.mk 0 S) (NatPair.mk S 0)
  let hiCandRD := sAdd (hBoxExcess box1 b R) (hBoxExcess box2 b Delta)
  let hiCandDR := sAdd (hBoxExcess box1 b Delta) (hBoxExcess box2 b R)
  let hiChoice := selectPair (sLeBool hiCandDR hiCandRD) (NatPair.mk R Delta) (NatPair.mk Delta R)
  selectPair (natBle S Delta) lowChoice hiChoice
theorem pushPair_preserves_slice_creates_endpoint_and_improves_ivl (Delta e1 e2 : Nat) (b : SInt) (box1 box2 : IntervalBox) (he1 : e1 <= Delta) (he2 : e2 <= Delta) : pairFst (pushPair Delta b box1 box2 e1 e2) + pairSnd (pushPair Delta b box1 box2 e1 e2) = e1 + e2 /\ (pairFst (pushPair Delta b box1 box2 e1 e2) <= Delta /\ pairSnd (pushPair Delta b box1 box2 e1 e2) <= Delta) /\ (IsEndpoint Delta (pairFst (pushPair Delta b box1 box2 e1 e2)) \/ IsEndpoint Delta (pairSnd (pushPair Delta b box1 box2 e1 e2))) /\ sLe (sAdd (hBoxExcess box1 b e1) (hBoxExcess box2 b e2)) (sAdd (hBoxExcess box1 b (pairFst (pushPair Delta b box1 box2 e1 e2))) (hBoxExcess box2 b (pairSnd (pushPair Delta b box1 box2 e1 e2)))) := by
  have hLow : ∀ (u1 u2 : Nat) (b0 : SInt), sScale (u1 + u2) (sliceCoord b0 u1) = sAdd (sScale u1 (sliceCoord b0 (u1 + u2))) (sScale u2 (sliceCoord b0 0)) /\ sScale (u1 + u2) (sliceCoord b0 u2) = sAdd (sScale u1 (sliceCoord b0 0)) (sScale u2 (sliceCoord b0 (u1 + u2))) := by
    intro u1 u2 b0; cases b0 with | mk pb nb =>
      have hN : (u1 + u2) * nb = u1 * nb + u2 * nb := Nat.right_distrib u1 u2 nb
      refine And.intro ?_ ?_
      · change SInt.mk ((u1 + u2) * (pb + u1)) ((u1 + u2) * nb) = SInt.mk (u1 * (pb + (u1 + u2)) + u2 * pb) (u1 * nb + u2 * nb)
        have hP1 : (u1 + u2) * (pb + u1) = u1 * (pb + (u1 + u2)) + u2 * pb := by
          rw [Nat.left_distrib (u1 + u2) pb u1, Nat.right_distrib u1 u2 pb, Nat.mul_comm (u1 + u2) u1, nat_three_swap_right_ivl (u1 * pb) (u2 * pb) (u1 * (u1 + u2)), <- Nat.left_distrib u1 pb (u1 + u2)]
        rw [hP1, hN]
      · change SInt.mk ((u1 + u2) * (pb + u2)) ((u1 + u2) * nb) = SInt.mk (u1 * pb + u2 * (pb + (u1 + u2))) (u1 * nb + u2 * nb)
        have hP2 : (u1 + u2) * (pb + u2) = u1 * pb + u2 * (pb + (u1 + u2)) := by
          rw [Nat.left_distrib (u1 + u2) pb u2, Nat.right_distrib u1 u2 pb, Nat.mul_comm (u1 + u2) u2, Nat.add_assoc (u1 * pb) (u2 * pb) (u2 * (u1 + u2)), <- Nat.left_distrib u2 pb (u1 + u2)]
        rw [hP2, hN]
  have hScaledConv : ∀ (a1 a2 uA uB vA vB : Nat), sScale (a1 + a2) (sliceCoord b e1) = sAdd (sScale a1 (sliceCoord b uA)) (sScale a2 (sliceCoord b uB)) ->
      sScale (a1 + a2) (sliceCoord b e2) = sAdd (sScale a1 (sliceCoord b vA)) (sScale a2 (sliceCoord b vB)) ->
      sLe (sScale (a1 + a2) (sAdd (hBoxExcess box1 b e1) (hBoxExcess box2 b e2)))
          (sAdd (sScale a1 (sAdd (hBoxExcess box1 b uA) (hBoxExcess box2 b vA)))
                (sScale a2 (sAdd (hBoxExcess box1 b uB) (hBoxExcess box2 b vB)))) := by
    intro a1 a2 uA uB vA vB hEq1 hEq2
    cases box1 with | mk l1 u1 => cases box2 with | mk l2 u2 =>
      match hBox_subadditive_and_pos_homog_ivl l1 u1 (a1 + a2) (sliceCoord b e1) sZero, hBox_subadditive_and_pos_homog_ivl l2 u2 (a1 + a2) (sliceCoord b e2) sZero with
      | And.intro _ hHom1, And.intro _ hHom2 =>
        match sEq_to_le_both_ivl _ _ hHom1, sEq_to_le_both_ivl _ _ hHom2 with
        | And.intro _ hLeHom1, And.intro _ hLeHom2 =>
          have hStep1 : sLe (hBox l1 u1 (sScale (a1 + a2) (sliceCoord b e1)))
                            (sAdd (sScale a1 (hBox l1 u1 (sliceCoord b uA)))
                                  (sScale a2 (hBox l1 u1 (sliceCoord b uB)))) := by
            rw [hEq1]; exact hBox_convex_combination_ivl l1 u1 a1 a2 (sliceCoord b uA) (sliceCoord b uB)
          have hStep2 : sLe (hBox l2 u2 (sScale (a1 + a2) (sliceCoord b e2)))
                            (sAdd (sScale a1 (hBox l2 u2 (sliceCoord b vA)))
                                  (sScale a2 (hBox l2 u2 (sliceCoord b vB)))) := by
            rw [hEq2]; exact hBox_convex_combination_ivl l2 u2 a1 a2 (sliceCoord b vA) (sliceCoord b vB)
          have hSumC := sAdd_le_sAdd_ivl _ _ _ _ (sLe_trans_ivl _ _ _ hLeHom1 hStep1) (sLe_trans_ivl _ _ _ hLeHom2 hStep2)
          match sScale_dist_and_mul_ivl 0 (a1 + a2) (hBox l1 u1 (sliceCoord b e1)) (hBox l2 u2 (sliceCoord b e2)), sScale_dist_and_mul_ivl 0 a1 (hBox l1 u1 (sliceCoord b uA)) (hBox l2 u2 (sliceCoord b vA)), sScale_dist_and_mul_ivl 0 a2 (hBox l1 u1 (sliceCoord b uB)) (hBox l2 u2 (sliceCoord b vB)), sAdd_algebra_ivl (sScale a1 (hBox l1 u1 (sliceCoord b uA))) (sScale a2 (hBox l1 u1 (sliceCoord b uB)))
                  (sScale a1 (hBox l2 u2 (sliceCoord b vA))) (sScale a2 (hBox l2 u2 (sliceCoord b vB))) with
          | And.intro hDL _, And.intro hDR1 _, And.intro hDR2 _, And.intro _ (And.intro _ hIntR) =>
            change sLe (sScale (a1 + a2) (sAdd (hBox l1 u1 (sliceCoord b e1)) (hBox l2 u2 (sliceCoord b e2))))
                       (sAdd (sScale a1 (sAdd (hBox l1 u1 (sliceCoord b uA)) (hBox l2 u2 (sliceCoord b vA))))
                             (sScale a2 (sAdd (hBox l1 u1 (sliceCoord b uB)) (hBox l2 u2 (sliceCoord b vB)))))
            rw [hDL, hDR1, hDR2, <- hIntR]; exact hSumC
  let Horig := sAdd (hBoxExcess box1 b e1) (hBoxExcess box2 b e2)
  match natBle_sound_ivl (e1 + e2) Delta with
  | And.intro hBleSD_T hBleSD_F =>
    cases bool_eq_true_or_false_ivl (natBle (e1 + e2) Delta) with
    | inl hLowB =>
      have hSLe : e1 + e2 <= Delta := hBleSD_T hLowB
      match hLow e1 e2 b, nat_zero_add_and_zero_mul_ivl (e1 + e2) with
      | And.intro hL1 hL2, And.intro hZAdd _ =>
        let c0S := sAdd (hBoxExcess box1 b 0) (hBoxExcess box2 b (e1 + e2))
        let cS0 := sAdd (hBoxExcess box1 b (e1 + e2)) (hBoxExcess box2 b 0)
        have hZeroLow : e1 + e2 = 0 -> Horig = c0S /\ Horig = cS0 := by
          intro hZ; match nat_add_eq_zero_ivl e1 e2 hZ with | And.intro he10 he20 =>
            change sAdd (hBoxExcess box1 b e1) (hBoxExcess box2 b e2) = sAdd (hBoxExcess box1 b 0) (hBoxExcess box2 b (e1 + e2)) /\ sAdd (hBoxExcess box1 b e1) (hBoxExcess box2 b e2) = sAdd (hBoxExcess box1 b (e1 + e2)) (hBoxExcess box2 b 0)
            rw [hZ, he10, he20]; exact And.intro rfl rfl
        match convex_two_way_selector_le_ivl e1 e2 Horig cS0 c0S hZeroLow (hScaledConv e1 e2 (e1 + e2) 0 0 (e1 + e2) hL1 hL2) with
        | And.intro hSelT hSelF =>
          cases bool_eq_true_or_false_ivl (sLeBool cS0 c0S) with
          | inl hPick0S =>
            have hpEq : pushPair Delta b box1 box2 e1 e2 = NatPair.mk 0 (e1 + e2) := by
              change selectPair (natBle (e1 + e2) Delta) (selectPair (sLeBool cS0 c0S) (NatPair.mk 0 (e1 + e2)) (NatPair.mk (e1 + e2) 0)) _ = _
              rw [hLowB, hPick0S]; rfl
            rw [hpEq]
            exact And.intro hZAdd (And.intro (And.intro (Nat.zero_le Delta) hSLe) (And.intro (Or.inl (Or.inl rfl)) (hSelT hPick0S)))
          | inr hPickS0 =>
            have hpEq : pushPair Delta b box1 box2 e1 e2 = NatPair.mk (e1 + e2) 0 := by
              change selectPair (natBle (e1 + e2) Delta) (selectPair (sLeBool cS0 c0S) (NatPair.mk 0 (e1 + e2)) (NatPair.mk (e1 + e2) 0)) _ = _
              rw [hLowB, hPickS0]; rfl
            rw [hpEq]
            exact And.intro rfl (And.intro (And.intro hSLe (Nat.zero_le Delta)) (And.intro (Or.inr (Or.inl rfl)) (hSelF hPickS0)))
    | inr hHiB =>
      have hGe : Delta <= e1 + e2 := hBleSD_F hHiB
      have hd1 : e1 + (Delta - e1) = Delta := Nat.add_sub_of_le he1
      have hd2 : e2 + (Delta - e2) = Delta := Nat.add_sub_of_le he2
      have hDR : Delta + ((e1 + e2) - Delta) = e1 + e2 := Nat.add_sub_of_le hGe
      have hRd2 : ((e1 + e2) - Delta) + (Delta - e2) = e1 := by
        match nat_add_right_cancel_eq_and_le_ivl (((e1 + e2) - Delta) + (Delta - e2)) e1 Delta with
        | And.intro hCanc _ =>
          apply hCanc
          rw [Nat.add_comm (((e1 + e2) - Delta) + (Delta - e2)) Delta, <- Nat.add_assoc Delta ((e1 + e2) - Delta) (Delta - e2), hDR, Nat.add_assoc e1 e2 (Delta - e2), hd2]
      have hRd1 : ((e1 + e2) - Delta) + (Delta - e1) = e2 := by
        match nat_add_right_cancel_eq_and_le_ivl (((e1 + e2) - Delta) + (Delta - e1)) e2 Delta with
        | And.intro hCanc _ =>
          apply hCanc
          rw [Nat.add_comm (((e1 + e2) - Delta) + (Delta - e1)) Delta, <- Nat.add_assoc Delta ((e1 + e2) - Delta) (Delta - e1), hDR, nat_three_swap_right_ivl e1 e2 (Delta - e1), hd1, Nat.add_comm Delta e2]
      have hRD : ((e1 + e2) - Delta) + ((Delta - e2) + (Delta - e1)) = Delta := by
        rw [<- Nat.add_assoc ((e1 + e2) - Delta) (Delta - e2) (Delta - e1), hRd2, hd1]
      have hRLe : (e1 + e2) - Delta <= Delta := by
        rw [<- hRD]; exact Nat.le_add_right ((e1 + e2) - Delta) ((Delta - e2) + (Delta - e1))
      have hShift : ∀ (u : Nat), sliceCoord (sliceCoord b ((e1 + e2) - Delta)) u = sliceCoord b (((e1 + e2) - Delta) + u) := by
        intro u; cases b with | mk pb nb =>
          change SInt.mk ((pb + ((e1 + e2) - Delta)) + u) nb = SInt.mk (pb + (((e1 + e2) - Delta) + u)) nb
          rw [Nat.add_assoc pb ((e1 + e2) - Delta) u]
      have hShift0 : sliceCoord (sliceCoord b ((e1 + e2) - Delta)) 0 = sliceCoord b ((e1 + e2) - Delta) := by
        cases b with | mk _ _ => rfl
      match hLow (Delta - e2) (Delta - e1) (sliceCoord b ((e1 + e2) - Delta)) with
      | And.intro hU1 hU2 =>
        rw [hShift (Delta - e2), hShift ((Delta - e2) + (Delta - e1)), hShift0, hRd2, hRD] at hU1
        rw [hShift (Delta - e1), hShift0, hShift ((Delta - e2) + (Delta - e1)), hRd1, hRD] at hU2
        let R := (e1 + e2) - Delta
        let cRD := sAdd (hBoxExcess box1 b R) (hBoxExcess box2 b Delta)
        let cDR := sAdd (hBoxExcess box1 b Delta) (hBoxExcess box2 b R)
        have hZeroHi : (Delta - e2) + (Delta - e1) = 0 -> Horig = cRD /\ Horig = cDR := by
          intro hZ; match nat_add_eq_zero_ivl (Delta - e2) (Delta - e1) hZ with | And.intro hd20 hd10 =>
            have hRe1 : R = e1 := Eq.trans (congrArg (fun t => R + t) (Eq.symm hd20)) hRd2
            have hRe2 : R = e2 := Eq.trans (congrArg (fun t => R + t) (Eq.symm hd10)) hRd1
            have hRDelta : R = Delta := Eq.trans (congrArg (fun t => R + t) (Eq.symm hZ)) hRD
            change sAdd (hBoxExcess box1 b e1) (hBoxExcess box2 b e2) = cRD /\ sAdd (hBoxExcess box1 b e1) (hBoxExcess box2 b e2) = cDR
            rw [<- hRe1, <- hRe2, <- hRDelta]; exact And.intro rfl rfl
        match convex_two_way_selector_le_ivl (Delta - e2) (Delta - e1) Horig cDR cRD hZeroHi (hScaledConv (Delta - e2) (Delta - e1) Delta R R Delta hU1 hU2) with
        | And.intro hSelT hSelF =>
          cases bool_eq_true_or_false_ivl (sLeBool cDR cRD) with
          | inl hPickRD =>
            have hpEq : pushPair Delta b box1 box2 e1 e2 = NatPair.mk R Delta := by
              change selectPair (natBle (e1 + e2) Delta) _ (selectPair (sLeBool cDR cRD) (NatPair.mk R Delta) (NatPair.mk Delta R)) = _
              rw [hHiB, hPickRD]; rfl
            rw [hpEq]
            have hRDsum : R + Delta = e1 + e2 := Eq.trans (Nat.add_comm R Delta) hDR
            exact And.intro hRDsum (And.intro (And.intro hRLe (Nat.le_refl Delta)) (And.intro (Or.inr (Or.inr rfl)) (hSelT hPickRD)))
          | inr hPickDR =>
            have hpEq : pushPair Delta b box1 box2 e1 e2 = NatPair.mk Delta R := by
              change selectPair (natBle (e1 + e2) Delta) _ (selectPair (sLeBool cDR cRD) (NatPair.mk R Delta) (NatPair.mk Delta R)) = _
              rw [hHiB, hPickDR]; rfl
            rw [hpEq]
            exact And.intro hDR (And.intro (And.intro (Nat.le_refl Delta) hRLe) (And.intro (Or.inl (Or.inr rfl)) (hSelF hPickDR)))
#print axioms QForgeWave142_1R2IntervalVertex.pushPair_preserves_slice_creates_endpoint_and_improves_ivl
def pushHeadAgainstVertex (Delta : Nat) (b : SInt) (box1 : IntervalBox) (e1 : Nat) :
    List IntervalBox -> List Nat -> HeadTailPair
  | [], _ => HeadTailPair.mk e1 [] | _, [] => HeadTailPair.mk e1 []
  | box2 :: tailB, e2 :: tailV =>
    let recHT := pushHeadAgainstVertex Delta b box1 e1 tailB tailV
    let pairP := pushPair Delta b box1 box2 e1 e2
    selectHT (isEndpointBool Delta e2)
      (HeadTailPair.mk (htHead recHT) (e2 :: htTail recHT))
      (HeadTailPair.mk (pairFst pairP) (pairSnd pairP :: tailV))
def pushListToVertex (Delta : Nat) (b : SInt) : List IntervalBox -> List Nat -> List Nat
  | [], _ => [] | _, [] => []
  | box1 :: restB, e1 :: restE =>
    let vRest := pushListToVertex Delta b restB restE
    let ht := pushHeadAgainstVertex Delta b box1 e1 restB vRest
    htHead ht :: htTail ht
theorem pushHeadAgainstVertex_preserves_invariants_and_improves_ivl (Delta e1 : Nat) (b : SInt) (box1 : IntervalBox) (restB : List IntervalBox) (vRest : List Nat) (hLen : SameLen restB vRest) (he1 : e1 <= Delta) (hvLe : AllLe Delta vRest) (hvVert : AtMostOneFractional Delta vRest) : SameLen restB (htTail (pushHeadAgainstVertex Delta b box1 e1 restB vRest)) /\ htHead (pushHeadAgainstVertex Delta b box1 e1 restB vRest) + listSum (htTail (pushHeadAgainstVertex Delta b box1 e1 restB vRest)) = e1 + listSum vRest /\ (htHead (pushHeadAgainstVertex Delta b box1 e1 restB vRest) <= Delta /\ AllLe Delta (htTail (pushHeadAgainstVertex Delta b box1 e1 restB vRest))) /\ AtMostOneFractional Delta (htHead (pushHeadAgainstVertex Delta b box1 e1 restB vRest) :: htTail (pushHeadAgainstVertex Delta b box1 e1 restB vRest)) /\ sLe (sAdd (hBoxExcess box1 b e1) (sumHBoxExcess restB b vRest)) (sAdd (hBoxExcess box1 b (htHead (pushHeadAgainstVertex Delta b box1 e1 restB vRest))) (sumHBoxExcess restB b (htTail (pushHeadAgainstVertex Delta b box1 e1 restB vRest)))) := by
  have hEndSound : ∀ (e : Nat), (isEndpointBool Delta e = true -> IsEndpoint Delta e) /\ (isEndpointBool Delta e = false -> (IsEndpoint Delta e -> False)) := by
    intro e
    match natBeq_sound_and_refl_ivl e 0, natBeq_sound_and_refl_ivl e Delta with
    | And.intro _ (And.intro hT0 hF0), And.intro _ (And.intro hTD hFD) =>
      refine And.intro ?_ ?_
      · intro hB
        cases bool_eq_true_or_false_ivl (natBeq e 0) with
        | inl h0T => exact Or.inl (hT0 h0T)
        | inr h0F => change selectBool (natBeq e 0) true (natBeq e Delta) = true at hB; rw [h0F] at hB; exact Or.inr (hTD hB)
      · intro hB hEnd
        cases bool_eq_true_or_false_ivl (natBeq e 0) with
        | inl h0T => change selectBool (natBeq e 0) true (natBeq e Delta) = false at hB; rw [h0T] at hB; exact boolTrueNeFalse hB
        | inr h0F =>
          change selectBool (natBeq e 0) true (natBeq e Delta) = false at hB; rw [h0F] at hB
          cases hEnd with | inl he0 => exact hF0 h0F he0 | inr heD => exact hFD hB heD
  induction restB generalizing vRest with
  | nil =>
    cases vRest with
    | nil =>
      exact And.intro True.intro (And.intro rfl (And.intro (And.intro he1 True.intro) (And.intro (Or.inl True.intro) (sLe_refl_ivl _))))
    | cons _ _ => exact False.elim hLen
  | cons box2 tailB ih =>
    cases vRest with
    | nil => exact False.elim hLen
    | cons e2 tailV =>
      match hvLe, hEndSound e2 with
      | And.intro he2 hTailLe, And.intro hEndT hEndF =>
        cases bool_eq_true_or_false_ivl (isEndpointBool Delta e2) with
        | inl hIsEndB =>
          have he2End : IsEndpoint Delta e2 := hEndT hIsEndB
          have hTailVert : AtMostOneFractional Delta tailV := by
            cases hvVert with
            | inl hAllT =>
              cases tailV with
              | nil => exact True.intro
              | cons _ _ => match hAllT with | And.intro _ hXs => exact Or.inl hXs
            | inr hPair => match hPair with | And.intro _ hTV => exact hTV
          let recHT := pushHeadAgainstVertex Delta b box1 e1 tailB tailV
          have hEqHT : pushHeadAgainstVertex Delta b box1 e1 (box2 :: tailB) (e2 :: tailV) = HeadTailPair.mk (htHead recHT) (e2 :: htTail recHT) := by
            change selectHT (isEndpointBool Delta e2) (HeadTailPair.mk (htHead recHT) (e2 :: htTail recHT)) _ = _
            rw [hIsEndB]; rfl
          rw [hEqHT]
          match ih tailV hLen hTailLe hTailVert with
          | And.intro ihLen (And.intro ihSum (And.intro (And.intro ihHeadLe ihTailLe) (And.intro ihVert ihObj))) =>
            have hNewSum : htHead recHT + (e2 + listSum (htTail recHT)) = e1 + (e2 + listSum tailV) := by
              rw [<- Nat.add_assoc (htHead recHT) e2 (listSum (htTail recHT)), Nat.add_comm (htHead recHT) e2, Nat.add_assoc e2 (htHead recHT) (listSum (htTail recHT)), ihSum, <- Nat.add_assoc e2 e1 (listSum tailV), Nat.add_comm e2 e1, Nat.add_assoc e1 e2 (listSum tailV)]
            have hNewVert : AtMostOneFractional Delta (htHead recHT :: e2 :: htTail recHT) := by
              cases ihVert with
              | inl hAllRec => exact Or.inl (And.intro he2End hAllRec)
              | inr hHeadRec =>
                match hHeadRec with | And.intro hHdEnd hTlVert => exact Or.inr (And.intro hHdEnd (Or.inr (And.intro he2End hTlVert)))
            have hSwap : ∀ (u v w : SInt), sAdd u (sAdd v w) = sAdd v (sAdd u w) := by
              intro u v w
              match sAdd_algebra_ivl u v w sZero, sAdd_algebra_ivl v u w sZero with
              | And.intro hCommUV (And.intro hAss1 _), And.intro _ (And.intro hAss2 _) => rw [<- hAss1, hCommUV, hAss2]
            have hNewObj : sLe (sAdd (hBoxExcess box1 b e1) (sAdd (hBoxExcess box2 b e2) (sumHBoxExcess tailB b tailV)))
                               (sAdd (hBoxExcess box1 b (htHead recHT))
                                     (sAdd (hBoxExcess box2 b e2) (sumHBoxExcess tailB b (htTail recHT)))) := by
              rw [hSwap (hBoxExcess box1 b e1) (hBoxExcess box2 b e2) (sumHBoxExcess tailB b tailV), hSwap (hBoxExcess box1 b (htHead recHT)) (hBoxExcess box2 b e2) (sumHBoxExcess tailB b (htTail recHT))]
              exact sAdd_le_sAdd_ivl _ _ _ _ (sLe_refl_ivl _) ihObj
            exact And.intro ihLen (And.intro hNewSum (And.intro (And.intro ihHeadLe (And.intro he2 ihTailLe)) (And.intro hNewVert hNewObj)))
        | inr hNotEndB =>
          have hAllTail : AllEndpoints Delta tailV := by
            cases hvVert with
            | inl hAllT => exact hAllT
            | inr hPair => match hPair with | And.intro he2E _ => exact False.elim (hEndF hNotEndB he2E)
          let pairP := pushPair Delta b box1 box2 e1 e2
          have hEqHT : pushHeadAgainstVertex Delta b box1 e1 (box2 :: tailB) (e2 :: tailV) = HeadTailPair.mk (pairFst pairP) (pairSnd pairP :: tailV) := by
            change selectHT (isEndpointBool Delta e2) _ (HeadTailPair.mk (pairFst pairP) (pairSnd pairP :: tailV)) = _
            rw [hNotEndB]; rfl
          rw [hEqHT]
          match pushPair_preserves_slice_creates_endpoint_and_improves_ivl Delta e1 e2 b box1 box2 he1 he2 with
          | And.intro hpSum (And.intro (And.intro hpLe1 hpLe2) (And.intro hpEnd hpObj)) =>
            have hNewSum : pairFst pairP + (pairSnd pairP + listSum tailV) = e1 + (e2 + listSum tailV) := by
              rw [<- Nat.add_assoc (pairFst pairP) (pairSnd pairP) (listSum tailV), hpSum, Nat.add_assoc e1 e2 (listSum tailV)]
            have hNewVert : AtMostOneFractional Delta (pairFst pairP :: pairSnd pairP :: tailV) := by
              cases hpEnd with
              | inl hEnd1 => exact Or.inr (And.intro hEnd1 (Or.inl hAllTail))
              | inr hEnd2 => exact Or.inl (And.intro hEnd2 hAllTail)
            have hNewObj : sLe (sAdd (hBoxExcess box1 b e1) (sAdd (hBoxExcess box2 b e2) (sumHBoxExcess tailB b tailV)))
                               (sAdd (hBoxExcess box1 b (pairFst pairP))
                                     (sAdd (hBoxExcess box2 b (pairSnd pairP)) (sumHBoxExcess tailB b tailV))) := by
              match sAdd_algebra_ivl (hBoxExcess box1 b e1) (hBoxExcess box2 b e2) (sumHBoxExcess tailB b tailV) sZero, sAdd_algebra_ivl (hBoxExcess box1 b (pairFst pairP)) (hBoxExcess box2 b (pairSnd pairP))
                      (sumHBoxExcess tailB b tailV) sZero with
              | And.intro _ (And.intro hAssL _), And.intro _ (And.intro hAssR _) =>
                rw [<- hAssL, <- hAssR]; exact sAdd_le_sAdd_ivl _ _ _ _ hpObj (sLe_refl_ivl _)
            exact And.intro hLen (And.intro hNewSum (And.intro (And.intro hpLe1 (And.intro hpLe2 hTailLe)) (And.intro hNewVert hNewObj)))
#print axioms QForgeWave142_1R2IntervalVertex.pushHeadAgainstVertex_preserves_invariants_and_improves_ivl
/-- Headline Theorem: Arbitrary-`m` Independent Interval-Box Fixed-Mean Slice-Majorization Vertex Theorem. -/
theorem interval_box_slice_majorization_at_most_one_fractional_vertex_theorem_ivl (Delta : Nat) (b : SInt) (boxes : List IntervalBox) (ws es : List Nat) (hOrd : BoxesOrdered boxes) (hW : WeightsInBoxes ws boxes) (hLen : SameLen boxes es) (hLe : AllLe Delta es) : SameLen boxes (pushListToVertex Delta b boxes es) /\ listSum (pushListToVertex Delta b boxes es) = listSum es /\ AllLe Delta (pushListToVertex Delta b boxes es) /\ AtMostOneFractional Delta (pushListToVertex Delta b boxes es) /\ WeightsInBoxes (optimalCornerWeights boxes (sliceCoords b (pushListToVertex Delta b boxes es))) boxes /\ AllCornerWeights (optimalCornerWeights boxes (sliceCoords b (pushListToVertex Delta b boxes es))) boxes /\ sLe (weightedDotVec ws (sliceCoords b es)) (sumHBoxExcess boxes b (pushListToVertex Delta b boxes es)) /\ sEq (sumHBoxExcess boxes b (pushListToVertex Delta b boxes es)) (weightedDotVec (optimalCornerWeights boxes (sliceCoords b (pushListToVertex Delta b boxes es))) (sliceCoords b (pushListToVertex Delta b boxes es))) := by
  have hPush : ∀ (bs : List IntervalBox) (xs : List Nat), SameLen bs xs -> AllLe Delta xs ->
      SameLen bs (pushListToVertex Delta b bs xs) /\ listSum (pushListToVertex Delta b bs xs) = listSum xs /\ AllLe Delta (pushListToVertex Delta b bs xs) /\ AtMostOneFractional Delta (pushListToVertex Delta b bs xs) /\ sLe (sumHBoxExcess bs b xs) (sumHBoxExcess bs b (pushListToVertex Delta b bs xs)) := by
    intro bs xs hL hA
    induction bs generalizing xs with
    | nil =>
      cases xs with
      | nil => exact And.intro True.intro (And.intro rfl (And.intro True.intro (And.intro True.intro (Nat.le_refl 0))))
      | cons _ _ => exact False.elim hL
    | cons box1 restB ih =>
      cases xs with
      | nil => exact False.elim hL
      | cons e1 restE =>
        match hA with
        | And.intro he1 hRestLe =>
          match ih restE hL hRestLe with
          | And.intro ihLen (And.intro ihSum (And.intro ihLe (And.intro ihVert ihObj))) =>
            let vRest := pushListToVertex Delta b restB restE
            match pushHeadAgainstVertex_preserves_invariants_and_improves_ivl
                    Delta e1 b box1 restB vRest ihLen he1 ihLe ihVert with
            | And.intro hTLen (And.intro hTSum (And.intro (And.intro hHdLe hTlLe) (And.intro hTVert hTObj))) =>
              have hTotSum : htHead (pushHeadAgainstVertex Delta b box1 e1 restB vRest) +
                             listSum (htTail (pushHeadAgainstVertex Delta b box1 e1 restB vRest)) = e1 + listSum restE := by rw [hTSum, ihSum]
              have hStep1 : sLe (sAdd (hBoxExcess box1 b e1) (sumHBoxExcess restB b restE))
                                (sAdd (hBoxExcess box1 b e1) (sumHBoxExcess restB b vRest)) :=
                sAdd_le_sAdd_ivl _ _ _ _ (sLe_refl_ivl _) ihObj
              exact And.intro hTLen (And.intro hTotSum (And.intro (And.intro hHdLe hTlLe) (And.intro hTVert (sLe_trans_ivl _ _ _ hStep1 hTObj))))
  have hBridge : ∀ (bs : List IntervalBox) (xs : List Nat), SameLen bs xs ->
      SameLenSInt bs (sliceCoords b xs) /\ sumHBoxVec bs (sliceCoords b xs) = sumHBoxExcess bs b xs := by
    intro bs xs hL; induction bs generalizing xs with
    | nil => cases xs with | nil => exact And.intro True.intro rfl | cons _ _ => exact False.elim hL
    | cons box1 restB ih =>
      cases xs with
      | nil => exact False.elim hL
      | cons e1 restE =>
        match ih restE hL with
        | And.intro ihSL ihEq =>
          refine And.intro ihSL ?_
          cases box1 with | mk l1 u1 =>
            change sAdd (hBox l1 u1 (sliceCoord b e1)) (sumHBoxVec restB (sliceCoords b restE)) = sAdd (hBox l1 u1 (sliceCoord b e1)) (sumHBoxExcess restB b restE)
            rw [ihEq]
  match hPush boxes es hLen hLe with
  | And.intro hvLen (And.intro hvSum (And.intro hvLe (And.intro hvVert hvImprove))) =>
    let v := pushListToVertex Delta b boxes es
    match hBridge boxes es hLen, hBridge boxes v hvLen with
    | And.intro hSLe hVecEqEs, And.intro hSLv hVecEqV =>
      match sumHBoxVec_upper_envelope_and_corner_attainment_ivl boxes (sliceCoords b es) ws hSLe, sumHBoxVec_upper_envelope_and_corner_attainment_ivl boxes (sliceCoords b v) ws hSLv with
      | And.intro hUpperEnv _, And.intro _ hCornerFn =>
        have hDotLeEs : sLe (weightedDotVec ws (sliceCoords b es)) (sumHBoxExcess boxes b es) := by
          have hRaw := hUpperEnv hW; rw [hVecEqEs] at hRaw; exact hRaw
        match hCornerFn hOrd with
        | And.intro hwStarIn (And.intro hwStarCorners hAttainVec) =>
          rw [hVecEqV] at hAttainVec
          exact And.intro hvLen (And.intro hvSum (And.intro hvLe (And.intro hvVert (And.intro hwStarIn (And.intro hwStarCorners
              (And.intro (sLe_trans_ivl _ _ _ hDotLeEs hvImprove) hAttainVec))))))
#print axioms QForgeWave142_1R2IntervalVertex.interval_box_slice_majorization_at_most_one_fractional_vertex_theorem_ivl
def IsStrictlyFractional (Delta e : Nat) : Prop := 0 < e /\ e < Delta
def HasOneFractional (Delta : Nat) : List Nat -> Prop
  | [] => False | e :: es => IsStrictlyFractional Delta e \/ HasOneFractional Delta es
def HasTwoFractional (Delta : Nat) : List Nat -> Prop
  | [] => False
  | e :: es => (IsStrictlyFractional Delta e /\ HasOneFractional Delta es) \/ HasTwoFractional Delta es
theorem no_two_strictly_fractional_coords_at_vertex_ivl (Delta : Nat) (v : List Nat) (hVert : AtMostOneFractional Delta v) : HasTwoFractional Delta v -> False := by
  have hEndNotFrac : ∀ (e : Nat), IsEndpoint Delta e -> IsStrictlyFractional Delta e -> False := by
    intro e hEnd hFrac; match hFrac with | And.intro hPos hLtD =>
      cases hEnd with
      | inl he0 => rw [he0] at hPos; exact Nat.lt_irrefl 0 hPos
      | inr heD => rw [heD] at hLtD; exact Nat.lt_irrefl Delta hLtD
  have hAllNoOne : ∀ (es : List Nat), AllEndpoints Delta es -> HasOneFractional Delta es -> False := by
    intro es hAll hOne; induction es with
    | nil => exact hOne
    | cons x xs ih =>
      match hAll with | And.intro hxEnd hXsAll =>
        cases hOne with | inl hxFrac => exact hEndNotFrac x hxEnd hxFrac | inr hXsOne => exact ih hXsAll hXsOne
  induction v with
  | nil => intro hTwo; exact hTwo
  | cons e es ih =>
    intro hTwo
    cases hVert with
    | inl hAllEs =>
      cases hTwo with
      | inl hHT => match hHT with | And.intro _ hOneEs => exact hAllNoOne es hAllEs hOneEs
      | inr hTwoEs =>
        cases es with
        | nil => exact hTwoEs
        | cons _ _ => match hAllEs with | And.intro _ hTailAll => exact ih (Or.inl hTailAll) hTwoEs
    | inr hPair =>
      match hPair with | And.intro heEnd hVertEs =>
        cases hTwo with
        | inl hHT => match hHT with | And.intro heFrac _ => exact hEndNotFrac e heEnd heFrac
        | inr hTwoEs => exact ih hVertEs hTwoEs
#print axioms QForgeWave142_1R2IntervalVertex.no_two_strictly_fractional_coords_at_vertex_ivl

-- Section 4: Euclidean Quotient-Remainder Uniqueness & `O(m log m)` Sorted Gains
def countUpper (Delta : Nat) : List Nat -> Nat
  | [] => 0 | e :: es => selectNat (natBeq e Delta) (countUpper Delta es + 1) (countUpper Delta es)
def remSum (Delta : Nat) : List Nat -> Nat
  | [] => 0 | e :: es => selectNat (natBeq e Delta) (remSum Delta es) (e + remSum Delta es)
theorem euclidean_quot_rem_unique_and_vertex_count_pinned_ivl (Delta q1 r1 q2 r2 : Nat) (v : List Nat) (hDeltaPos : 0 < Delta) : (r1 < Delta -> r2 < Delta -> q1 * Delta + r1 = q2 * Delta + r2 -> q1 = q2 /\ r1 = r2) /\ (AllLe Delta v -> AtMostOneFractional Delta v -> countUpper Delta v * Delta + remSum Delta v = listSum v /\ remSum Delta v < Delta) := by
  match nat_zero_add_and_zero_mul_ivl Delta with
  | And.intro _ hZMulD =>
    refine And.intro ?_ ?_
    · intro hr1 hr2 hEq
      induction q1 generalizing q2 with
      | zero =>
        match nat_zero_add_and_zero_mul_ivl r1 with
        | And.intro hZAddR1 _ =>
          rw [hZMulD, hZAddR1] at hEq
          cases q2 with
          | zero =>
            match nat_zero_add_and_zero_mul_ivl r2 with
            | And.intro hZAddR2 _ => rw [hZMulD, hZAddR2] at hEq; exact And.intro rfl hEq
          | succ q2' =>
            rw [Nat.succ_mul q2' Delta] at hEq
            have hDLe : Delta <= r1 := by
              rw [hEq, Nat.add_assoc (q2' * Delta) Delta r2, Nat.add_comm (q2' * Delta) (Delta + r2), <- Nat.add_assoc Delta r2 (q2' * Delta)]
              exact Nat.le_add_right Delta (r2 + q2' * Delta)
            exact False.elim (Nat.not_lt_of_ge hDLe hr1)
      | succ q1' ih =>
        cases q2 with
        | zero =>
          match nat_zero_add_and_zero_mul_ivl r2 with
          | And.intro hZAddR2 _ =>
            rw [hZMulD, hZAddR2, Nat.succ_mul q1' Delta] at hEq
            have hDLe : Delta <= r2 := by
              rw [<- hEq, Nat.add_assoc (q1' * Delta) Delta r1, Nat.add_comm (q1' * Delta) (Delta + r1), <- Nat.add_assoc Delta r1 (q1' * Delta)]
              exact Nat.le_add_right Delta (r1 + q1' * Delta)
            exact False.elim (Nat.not_lt_of_ge hDLe hr2)
        | succ q2' =>
          rw [Nat.succ_mul q1' Delta, Nat.succ_mul q2' Delta, nat_three_swap_right_ivl (q1' * Delta) Delta r1, nat_three_swap_right_ivl (q2' * Delta) Delta r2] at hEq
          match nat_add_right_cancel_eq_and_le_ivl (q1' * Delta + r1) (q2' * Delta + r2) Delta with
          | And.intro hCanc _ =>
            match ih q2' (hCanc hEq) with | And.intro hQa hRb => exact And.intro (congrArg Nat.succ hQa) hRb
    · intro hvLe hvVert
      have hDecomp : ∀ (xs : List Nat), countUpper Delta xs * Delta + remSum Delta xs = listSum xs := by
        intro xs; induction xs with
        | nil => change 0 * Delta + 0 = 0; rw [hZMulD]
        | cons e es ih =>
          match natBeq_sound_and_refl_ivl e Delta with
          | And.intro _ (And.intro hTD _) =>
            change selectNat (natBeq e Delta) (countUpper Delta es + 1) (countUpper Delta es) * Delta +
                   selectNat (natBeq e Delta) (remSum Delta es) (e + remSum Delta es) = e + listSum es
            cases bool_eq_true_or_false_ivl (natBeq e Delta) with
            | inl hbT =>
              rw [hbT]; change (countUpper Delta es + 1) * Delta + remSum Delta es = e + listSum es
              rw [Nat.succ_mul (countUpper Delta es) Delta, hTD hbT, <- ih, Nat.add_comm (countUpper Delta es * Delta) Delta]
              exact Nat.add_assoc Delta (countUpper Delta es * Delta) (remSum Delta es)
            | inr hbF =>
              rw [hbF]; change countUpper Delta es * Delta + (e + remSum Delta es) = e + listSum es
              rw [<- ih, <- Nat.add_assoc (countUpper Delta es * Delta) e (remSum Delta es), Nat.add_comm (countUpper Delta es * Delta) e]
              exact Nat.add_assoc e (countUpper Delta es * Delta) (remSum Delta es)
      have hRemZero : ∀ (xs : List Nat), AllEndpoints Delta xs -> remSum Delta xs = 0 := by
        intro xs hAll; induction xs with
        | nil => rfl
        | cons e es ih =>
          match hAll, nat_zero_add_and_zero_mul_ivl (remSum Delta es) with
          | And.intro heEnd hEsAll, And.intro hZAddRem _ =>
            change selectNat (natBeq e Delta) (remSum Delta es) (e + remSum Delta es) = 0
            cases heEnd with
            | inl he0 =>
              rw [he0]
              cases bool_eq_true_or_false_ivl (natBeq 0 Delta) with
              | inl hT => rw [hT]; exact ih hEsAll
              | inr hF => rw [hF, hZAddRem]; exact ih hEsAll
            | inr heD =>
              rw [heD]; match natBeq_sound_and_refl_ivl Delta Delta with | And.intro hReflD _ => rw [hReflD]; exact ih hEsAll
      have hRemLt : ∀ (xs : List Nat), AllLe Delta xs -> AtMostOneFractional Delta xs -> remSum Delta xs < Delta := by
        intro xs hAL hAV; induction xs with
        | nil => exact hDeltaPos
        | cons e es ih =>
          match hAL, nat_zero_add_and_zero_mul_ivl (remSum Delta es) with
          | And.intro heLe hEsLe, And.intro hZAddRem _ =>
            change selectNat (natBeq e Delta) (remSum Delta es) (e + remSum Delta es) < Delta
            cases hAV with
            | inl hAllEs =>
              cases bool_eq_true_or_false_ivl (natBeq e Delta) with
              | inl hbT => rw [hbT, hRemZero es hAllEs]; exact hDeltaPos
              | inr hbF =>
                rw [hbF, hRemZero es hAllEs]
                match natBeq_sound_and_refl_ivl e Delta with
                | And.intro _ (And.intro _ hFD) =>
                  cases nat_lt_or_ge_ivl e Delta with
                  | inl hLt => exact hLt
                  | inr hGe => exact False.elim (hFD hbF (nat_le_antisymm_ivl e Delta heLe hGe))
            | inr hHT =>
              match hHT with
              | And.intro heEnd hEsVert =>
                cases heEnd with
                | inl he0 =>
                  rw [he0]
                  cases bool_eq_true_or_false_ivl (natBeq 0 Delta) with
                  | inl hT => rw [hT]; exact ih hEsLe hEsVert
                  | inr hF => rw [hF, hZAddRem]; exact ih hEsLe hEsVert
                | inr heD =>
                  rw [heD]
                  match natBeq_sound_and_refl_ivl Delta Delta with
                  | And.intro hReflD _ => rw [hReflD]; exact ih hEsLe hEsVert
      exact And.intro (hDecomp v) (hRemLt v hvLe hvVert)
#print axioms QForgeWave142_1R2IntervalVertex.euclidean_quot_rem_unique_and_vertex_count_pinned_ivl
def listLen : List Nat -> Nat | [] => 0 | _ :: xs => listLen xs + 1
def takeSum : Nat -> List Nat -> Nat | 0, _ => 0 | _ + 1, [] => 0 | q + 1, g :: gs => g + takeSum q gs
def countTrue : List Bool -> Nat | [] => 0 | b :: bs => selectNat b (countTrue bs + 1) (countTrue bs)
def maskedSum : List Bool -> List Nat -> Nat
  | [], _ => 0 | _, [] => 0 | b :: bs, g :: gs => selectNat b (g + maskedSum bs gs) (maskedSum bs gs)
def AllLeHead (h : Nat) : List Nat -> Prop | [] => True | x :: xs => x <= h /\ AllLeHead h xs
def IsDescending : List Nat -> Prop | [] => True | x :: xs => AllLeHead x xs /\ IsDescending xs
def removeIdx : Nat -> List Nat -> List Nat | _, [] => [] | 0, _ :: gs => gs | s + 1, g :: gs => g :: removeIdx s gs
def nthZero : Nat -> List Nat -> Nat | _, [] => 0 | 0, g :: _ => g | s + 1, _ :: gs => nthZero s gs
theorem descending_subset_sum_le_takeSum_ivl (gs : List Nat) (mask : List Bool) (hDesc : IsDescending gs) : maskedSum mask gs <= takeSum (countTrue mask) gs := by
  have hTailLe : ∀ (q h : Nat) (xs : List Nat), AllLeHead h xs -> IsDescending xs -> takeSum q xs <= takeSum q (h :: xs) := by
    intro q; induction q with
    | zero => intro _ _ _ _; exact Nat.le_refl 0
    | succ q' ihQ =>
      intro h xs hAll hD
      cases xs with
      | nil => exact Nat.zero_le (h + 0)
      | cons x rest =>
        match hAll, hD with
        | And.intro hxh _, And.intro hxRest hRestD => exact Nat.add_le_add hxh (ihQ x rest hxRest hRestD)
  induction gs generalizing mask with
  | nil => exact Nat.zero_le (takeSum (countTrue mask) [])
  | cons g rest ih =>
    match hDesc with
    | And.intro hAllG hRestDesc =>
      cases mask with
      | nil => exact Nat.le_refl 0
      | cons b mRest =>
        cases b with
        | false =>
          change maskedSum mRest rest <= takeSum (countTrue mRest) (g :: rest)
          exact Nat.le_trans (ih mRest hRestDesc) (hTailLe (countTrue mRest) g rest hAllG hRestDesc)
        | true =>
          change g + maskedSum mRest rest <= g + takeSum (countTrue mRest) rest
          exact Nat.add_le_add_left (ih mRest hRestDesc) g
#print axioms QForgeWave142_1R2IntervalVertex.descending_subset_sum_le_takeSum_ivl
theorem sorted_gains_top_q_excluding_slot_substitution_ivl (q s : Nat) (gs : List Nat) : (q <= s -> takeSum q (removeIdx s gs) = takeSum q gs) /\ (s < q -> s < listLen gs -> takeSum q (removeIdx s gs) + nthZero s gs = takeSum (q + 1) gs) := by
  refine And.intro ?_ ?_
  · intro hqs; induction gs generalizing q s with
    | nil => rfl
    | cons g rest ih =>
      cases q with
      | zero => rfl
      | succ q' =>
        cases s with
        | zero => exact False.elim (Nat.not_succ_le_zero q' hqs)
        | succ s' =>
          change g + takeSum q' (removeIdx s' rest) = g + takeSum q' rest
          rw [ih q' s' (Nat.le_of_succ_le_succ hqs)]
  · intro hsq hsLen; induction gs generalizing q s with
    | nil => exact False.elim (Nat.not_succ_le_zero s hsLen)
    | cons g rest ih =>
      cases q with
      | zero => exact False.elim (Nat.not_succ_le_zero s hsq)
      | succ q' =>
        cases s with
        | zero =>
          change takeSum (q' + 1) rest + g = g + takeSum (q' + 1) rest
          exact Nat.add_comm (takeSum (q' + 1) rest) g
        | succ s' =>
          change (g + takeSum q' (removeIdx s' rest)) + nthZero s' rest = g + takeSum (q' + 1) rest
          rw [Nat.add_assoc g (takeSum q' (removeIdx s' rest)) (nthZero s' rest), ih q' s' (Nat.le_of_succ_le_succ hsq) (Nat.le_of_succ_le_succ hsLen)]
#print axioms QForgeWave142_1R2IntervalVertex.sorted_gains_top_q_excluding_slot_substitution_ivl

-- Section 5: Concrete Verified Witnesses (Control 16 Trap & Control 25 `100/147`)
theorem all_upper_interval_trap_and_three_row_100_over_147_witnesses_ivl :
    let bTrap := SInt.mk 0 1; let boxesTrap := [IntervalBox.mk 0 1, IntervalBox.mk 0 1]
    let xTrap := sliceCoords bTrap [2, 0]; let b147 := SInt.mk 0 1
    let boxes147 := [IntervalBox.mk 3 9, IntervalBox.mk 7 14, IntervalBox.mk 6 15]
    let v147 := pushListToVertex 6 b147 boxes147 [2, 3, 4]
    sEq (weightedDotVec [1, 1] xTrap) sZero /\ sEq (sumHBoxExcess boxesTrap bTrap [2, 0]) (sFromNat 1) /\
    v147 = [0, 3, 6] /\ optimalCornerWeights boxes147 (sliceCoords b147 v147) = [3, 14, 15] /\
    sEq (sumHBoxExcess boxes147 b147 [2, 3, 4]) (sFromNat 82) /\ sEq (sumHBoxExcess boxes147 b147 v147) (sFromNat 100) :=
  And.intro rfl (And.intro rfl (And.intro rfl (And.intro rfl (And.intro rfl rfl))))
#print axioms QForgeWave142_1R2IntervalVertex.all_upper_interval_trap_and_three_row_100_over_147_witnesses_ivl

end QForgeWave142_1R2IntervalVertex
