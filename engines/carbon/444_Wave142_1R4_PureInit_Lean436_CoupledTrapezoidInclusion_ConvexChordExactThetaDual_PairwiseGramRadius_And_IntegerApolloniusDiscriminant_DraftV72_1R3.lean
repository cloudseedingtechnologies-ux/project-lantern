/-
  444_Wave142_1R4_PureInit_Lean436_CoupledTrapezoidInclusion_ConvexChordExactThetaDual_PairwiseGramRadius_And_IntegerApolloniusDiscriminant_DraftV72_1R3.lean
  Wave 142.1r4 Pure-Init Lean 4.36.0 Formalization (Gate V72.1r3 Companion; Real V72 = HOLD; QPU = false; clay_proof = 0):
  Pillars: (I) Coupled Trapezoid Tube inclusion; (II) Pairwise-Gram & convex-chord Exact-Theta dual; (III) Integer Apollonius discriminant.
  Guardrails: 397_..443_, #426, 438_ untouched; 407_.hpp quarantined; NR09: SOURCE_STATIC_AUDIT_ONLY_AWAITING_COBALT_LEAN436_KERNEL.
-/
namespace QForgeW142_1R4
-- Section 1: Constructive Pure-Init Nat Ring, Square Monotonicity, SInt & Zero-Padded Vectors
def natPred : Nat -> Nat | 0 => 0 | n + 1 => n
def natIsZeroProp : Nat -> Prop | 0 => True | _ + 1 => False
def natSuccNeZero {A : Prop} (k : Nat) (h : k + 1 = 0) : A := False.elim (Eq.mp (congrArg natIsZeroProp (Eq.symm h)) True.intro)
def natMin : Nat -> Nat -> Nat | 0, _ => 0 | _ + 1, 0 => 0 | x + 1, y + 1 => Nat.succ (natMin x y)
def natMax : Nat -> Nat -> Nat | 0, y => y | x + 1, 0 => x + 1 | x + 1, y + 1 => Nat.succ (natMax x y)
theorem nZero_cta (n : Nat) : 0 + n = n /\ 0 * n = 0 /\ n * 1 = n /\ 2 * n = n + n := by
  refine And.intro ?_ (And.intro ?_ (And.intro ?_ ?_))
  · induction n with | zero => rfl | succ _ ih => exact congrArg Nat.succ ih
  · induction n with | zero => rfl | succ _ ih => exact ih
  · rw [Nat.mul_comm n 1, Nat.one_mul n]
  · rw [Nat.succ_mul 1 n, Nat.one_mul n]
#print axioms QForgeW142_1R4.nZero_cta
theorem nShuf_cta (a b c d : Nat) : (a + c = b + c -> a = b) /\ (a + c <= b + c -> a <= b) /\ ((a + b) + c = (a + c) + b) /\ ((a + b) + (c + d) = (a + c) + (b + d)) /\ ((a * b) * (c * d) = (a * c) * (b * d)) := by
  have hSwap : (a + b) + c = (a + c) + b := Eq.trans (Nat.add_assoc a b c) (Eq.trans (congrArg (fun t => a + t) (Nat.add_comm b c)) (Eq.symm (Nat.add_assoc a c b)))
  have hFour : (a + b) + (c + d) = (a + c) + (b + d) := by
    have h1 : b + (c + d) = c + (b + d) := Eq.trans (Eq.symm (Nat.add_assoc b c d)) (Eq.trans (congrArg (fun t => t + d) (Nat.add_comm b c)) (Nat.add_assoc c b d)); exact Eq.trans (Nat.add_assoc a b (c + d)) (Eq.trans (congrArg (fun t => a + t) h1) (Eq.symm (Nat.add_assoc a c (b + d))))
  have hMul4 : (a * b) * (c * d) = (a * c) * (b * d) := by
    have h1 : b * (c * d) = c * (b * d) := Eq.trans (Eq.symm (Nat.mul_assoc b c d)) (Eq.trans (congrArg (fun t => t * d) (Nat.mul_comm b c)) (Nat.mul_assoc c b d)); exact Eq.trans (Nat.mul_assoc a b (c * d)) (Eq.trans (congrArg (fun t => a * t) h1) (Eq.symm (Nat.mul_assoc a c (b * d))))
  refine And.intro ?_ (And.intro ?_ (And.intro hSwap (And.intro hFour hMul4)))
  · intro h; induction c with | zero => exact h | succ _ ih => exact ih (congrArg natPred h)
  · intro h; induction c with | zero => exact h | succ _ ih => exact ih (Nat.le_of_succ_le_succ h)
#print axioms QForgeW142_1R4.nShuf_cta
theorem nOrd_cta (k a b : Nat) : (a <= b -> b <= a -> a = b) /\ (a < b \/ b <= a) /\ (a <= b -> k * a <= k * b) /\ (0 < k -> a < b -> k * a < k * b) /\ (0 < k -> k * a <= k * b -> a <= b) := by
  have hAnti : ∀ (u v : Nat), u <= v -> v <= u -> u = v := by
    intro u; induction u with
    | zero => intro v _ hvu; cases v with | zero => rfl | succ v' => exact False.elim (Nat.not_succ_le_zero v' hvu)
    | succ u ih =>
      intro v huv hvu; cases v with
      | zero => exact False.elim (Nat.not_succ_le_zero u huv)
      | succ v' => exact congrArg Nat.succ (ih v' (Nat.le_of_succ_le_succ huv) (Nat.le_of_succ_le_succ hvu))
  have hTri : ∀ (x y : Nat), x < y \/ y <= x := by
    intro x; induction x with
    | zero => intro y; cases y with | zero => exact Or.inr (Nat.le_refl 0) | succ y' => exact Or.inl (Nat.zero_lt_succ y')
    | succ x ih =>
      intro y; cases y with
      | zero => exact Or.inr (Nat.zero_le (x + 1))
      | succ y' => cases ih y' with | inl h => exact Or.inl (Nat.succ_lt_succ h) | inr h => exact Or.inr (Nat.succ_le_succ h)
  have hMulLe : ∀ (m x y : Nat), x <= y -> m * x <= m * y := by intro m x y hxy; rw [Nat.mul_comm m x, Nat.mul_comm m y]; exact Nat.mul_le_mul_right m hxy
  have hMulLt : ∀ (m x y : Nat), 0 < m -> x < y -> m * x < m * y := by
    intro m x y hm hxy; induction m with
    | zero => exact False.elim (Nat.lt_irrefl 0 hm)
    | succ m ih =>
      cases m with
      | zero => rw [Nat.one_mul x, Nat.one_mul y]; exact hxy
      | succ m' => rw [Nat.succ_mul (m' + 1) x, Nat.succ_mul (m' + 1) y]; exact Nat.add_lt_add (ih (Nat.zero_lt_succ m')) hxy
  refine And.intro (hAnti a b) (And.intro (hTri a b) (And.intro (hMulLe k a b) (And.intro (hMulLt k a b) ?_)))
  intro hk hkle; cases hTri b a with
  | inl hba => exact False.elim (Nat.not_lt_of_ge hkle (hMulLt k b a hk hba))
  | inr hab => exact hab
#print axioms QForgeW142_1R4.nOrd_cta
theorem nMinMax_cta (x y z : Nat) : (natMin x y <= x /\ natMin x y <= y /\ (z <= x -> z <= y -> z <= natMin x y)) /\ (x <= natMax x y /\ y <= natMax x y /\ (x <= z -> y <= z -> natMax x y <= z)) := by
  have hMin : ∀ (a b c : Nat), natMin a b <= a /\ natMin a b <= b /\ (c <= a -> c <= b -> c <= natMin a b) := by
    intro a; induction a with
    | zero => intro b c; exact And.intro (Nat.le_refl 0) (And.intro (Nat.zero_le b) (fun hca _ => hca))
    | succ a ih =>
      intro b c; cases b with
      | zero => exact And.intro (Nat.zero_le (a + 1)) (And.intro (Nat.le_refl 0) (fun _ hcb => hcb))
      | succ b' =>
        refine And.intro (Nat.succ_le_succ (ih b' 0).1) (And.intro (Nat.succ_le_succ (ih b' 0).2.1) ?_)
        intro hca hcb; cases c with
        | zero => exact Nat.zero_le (Nat.succ (natMin a b'))
        | succ c' => exact Nat.succ_le_succ ((ih b' c').2.2 (Nat.le_of_succ_le_succ hca) (Nat.le_of_succ_le_succ hcb))
  have hMax : ∀ (a b c : Nat), a <= natMax a b /\ b <= natMax a b /\ (a <= c -> b <= c -> natMax a b <= c) := by
    intro a; induction a with
    | zero => intro b c; exact And.intro (Nat.zero_le b) (And.intro (Nat.le_refl b) (fun _ hbc => hbc))
    | succ a ih =>
      intro b c; cases b with
      | zero => exact And.intro (Nat.le_refl (a + 1)) (And.intro (Nat.zero_le (a + 1)) (fun hac _ => hac))
      | succ b' =>
        refine And.intro (Nat.succ_le_succ (ih b' 0).1) (And.intro (Nat.succ_le_succ (ih b' 0).2.1) ?_)
        intro hac hbc; cases c with
        | zero => exact False.elim (Nat.not_succ_le_zero a hac)
        | succ c' => exact Nat.succ_le_succ ((ih b' c').2.2 (Nat.le_of_succ_le_succ hac) (Nat.le_of_succ_le_succ hbc))
  exact And.intro (hMin x y z) (hMax x y z)
#print axioms QForgeW142_1R4.nMinMax_cta
theorem nSqAmgm_cta (a b : Nat) : (a + b) * (a + b) = (a * a + b * b) + 2 * (a * b) /\ 4 * (a * b) <= (a + b) * (a + b) := by
  have hExp : ∀ (u v : Nat), (u + v) * (u + v) = (u * u + v * v) + 2 * (u * v) := by intro u v; rw [Nat.right_distrib u v (u + v), Nat.left_distrib u u v, Nat.left_distrib v u v, Nat.mul_comm v u, (nShuf_cta (u * u) (u * v) (v * v) (u * v)).2.2.2.1, <- (nZero_cta (u * v)).2.2.2]
  refine And.intro (hExp a b) ?_
  have hOrd : ∀ (x d : Nat), 4 * (x * (x + d)) <= (x + (x + d)) * (x + (x + d)) := by
    intro x d
    have hSum : x + (x + d) = 2 * x + d := by rw [<- Nat.add_assoc x x d, <- (nZero_cta x).2.2.2]
    rw [hSum, hExp (2 * x) d, (nShuf_cta 2 x 2 x).2.2.2.2, Nat.mul_assoc 2 x d, <- Nat.mul_assoc 2 2 (x * d), (nShuf_cta (4 * (x * x)) (d * d) (4 * (x * d)) 0).2.2.1, Nat.left_distrib x x d, Nat.left_distrib 4 (x * x) (x * d)]; exact Nat.le_add_right (4 * (x * x) + 4 * (x * d)) (d * d)
  cases (nOrd_cta 1 a b).2.1 with
  | inl hab => have h := hOrd a (b - a); rw [Nat.add_sub_of_le (Nat.le_trans (Nat.le_add_right a 1) hab)] at h; exact h
  | inr hba => have h := hOrd b (a - b); rw [Nat.add_sub_of_le hba, Nat.mul_comm b a, Nat.add_comm b a] at h; exact h
#print axioms QForgeW142_1R4.nSqAmgm_cta
theorem nSqMono_cta (a b : Nat) : (a <= b <-> a * a <= b * b) /\ (a < b <-> a * a < b * b) := by
  have hLeImp : ∀ (u v : Nat), u <= v -> u * u <= v * v := fun u v huv => Nat.le_trans ((nOrd_cta u u v).2.2.1 huv) (Nat.mul_le_mul_right v huv)
  have hLtImp : ∀ (u v : Nat), u < v -> u * u < v * v := by
    intro u v huv; have hvPos : 0 < v := Nat.le_trans (Nat.zero_lt_succ u) huv; have h1 : u * u <= u * v := (nOrd_cta u u v).2.2.1 (Nat.le_trans (Nat.le_add_right u 1) huv)
    have h2 : u * v < v * v := by rw [Nat.mul_comm u v]; exact (nOrd_cta v u v).2.2.2.1 hvPos huv
    exact Nat.le_trans (Nat.succ_le_succ h1) h2
  refine And.intro (Iff.intro (hLeImp a b) ?_) (Iff.intro (hLtImp a b) ?_)
  · intro hSq
  cases (nOrd_cta 1 b a).2.1 with
    | inl hba => exact False.elim (Nat.not_lt_of_ge hSq (hLtImp b a hba)) | inr hab => exact hab
  · intro hSqLt
  cases (nOrd_cta 1 a b).2.1 with
    | inl hab => exact hab | inr hba => exact False.elim (Nat.not_lt_of_ge (hLeImp b a hba) hSqLt)
#print axioms QForgeW142_1R4.nSqMono_cta
inductive SInt where | mk : Nat -> Nat -> SInt
def sZero : SInt := SInt.mk 0 0
def sFromNat (k : Nat) : SInt := SInt.mk k 0
def sPosPart : SInt -> Nat | SInt.mk p _ => p
def sNegPart : SInt -> Nat | SInt.mk _ n => n
def sNeg : SInt -> SInt | SInt.mk p n => SInt.mk n p
def sAdd : SInt -> SInt -> SInt | SInt.mk p1 n1, SInt.mk p2 n2 => SInt.mk (p1 + p2) (n1 + n2)
def sSub (x y : SInt) : SInt := sAdd x (sNeg y)
def sScale (k : Nat) : SInt -> SInt | SInt.mk p n => SInt.mk (k * p) (k * n)
def sMul : SInt -> SInt -> SInt | SInt.mk p1 n1, SInt.mk p2 n2 => SInt.mk (p1 * p2 + n1 * n2) (p1 * n2 + n1 * p2)
def sEq : SInt -> SInt -> Prop | SInt.mk p1 n1, SInt.mk p2 n2 => p1 + n2 = p2 + n1
def sLe : SInt -> SInt -> Prop | SInt.mk p1 n1, SInt.mk p2 n2 => p1 + n2 <= p2 + n1
def sAbs : SInt -> Nat | SInt.mk 0 n => n | SInt.mk (p + 1) 0 => p + 1 | SInt.mk (p + 1) (n + 1) => sAbs (SInt.mk p n)
theorem sEq_ops_cta (k : Nat) (a b c d : SInt) : sEq a a /\ (sEq a b -> sEq b a) /\ (sEq a b -> sEq b c -> sEq a c) /\ (sEq a b -> sEq c d -> sEq (sAdd a c) (sAdd b d)) /\ sScale k (sAdd a b) = sAdd (sScale k a) (sScale k b) /\ (sEq (sAdd a b) c -> sEq a (sSub c b)) /\ sMul a b = sMul b a /\ sMul (sMul a b) c = sMul a (sMul b c) /\ sMul a (sAdd b c) = sAdd (sMul a b) (sMul a c) := by
  refine And.intro ?_ (And.intro ?_ (And.intro ?_ (And.intro ?_ (And.intro ?_ (And.intro ?_ (And.intro ?_ (And.intro ?_ ?_)))))))
  · cases a with | mk _ _ => rfl
  · cases a with | mk _ _ => cases b with | mk _ _ => intro h; exact Eq.symm h
  · cases a with | mk pa na => cases b with | mk pb nb => cases c with | mk pc nc =>
      intro hab hbc; change pa + nb = pb + na at hab; change pb + nc = pc + nb at hbc; change pa + nc = pc + na; apply (nShuf_cta (pa + nc) (pc + na) (pb + nb) 0).1
      have hSum : (pa + nb) + (pb + nc) = (pb + na) + (pc + nb) := by rw [hab, hbc]
      rw [(nShuf_cta pa nb pb nc).2.2.2.1, Nat.add_comm nb nc, (nShuf_cta pb na pc nb).2.2.2.1, Nat.add_comm pb pc, Nat.add_comm na nb] at hSum; exact hSum
  · cases a with | mk pa na => cases b with | mk pb nb => cases c with | mk pc nc => cases d with | mk pd nd =>
      intro hab hcd; change pa + nb = pb + na at hab; change pc + nd = pd + nc at hcd; change (pa + pc) + (nb + nd) = (pb + pd) + (na + nc); rw [(nShuf_cta pa pc nb nd).2.2.2.1, hab, hcd, <- (nShuf_cta pb pd na nc).2.2.2.1]
  · cases a with | mk pa na => cases b with | mk pb nb =>
      change SInt.mk (k * (pa + pb)) (k * (na + nb)) = SInt.mk (k * pa + k * pb) (k * na + k * nb); rw [Nat.left_distrib k pa pb, Nat.left_distrib k na nb]
  · cases a with | mk pa na => cases b with | mk pb nb => cases c with | mk pc nc =>
      intro h; change (pa + pb) + nc = pc + (na + nb) at h; change pa + (nc + pb) = (pc + nb) + na; rw [Nat.add_comm nc pb, <- Nat.add_assoc pa pb nc, h, (nShuf_cta pc na nb 0).2.2.1]
  · cases a with | mk pa na => cases b with | mk pb nb =>
      change SInt.mk (pa * pb + na * nb) (pa * nb + na * pb) = SInt.mk (pb * pa + nb * na) (pb * na + nb * pa); rw [Nat.mul_comm pa pb, Nat.mul_comm na nb, Nat.mul_comm pa nb, Nat.mul_comm na pb, Nat.add_comm (nb * pa) (pb * na)]
  · cases a with | mk pa na => cases b with | mk pb nb => cases c with | mk pc nc =>
      have h3 : ∀ (x1 x2 y1 y2 z1 z2 : Nat), (x1 * y1 + x2 * y2) * z1 + (x1 * y2 + x2 * y1) * z2 = x1 * (y1 * z1 + y2 * z2) + x2 * (y1 * z2 + y2 * z1) := by
        intro x1 x2 y1 y2 z1 z2
        rw [Nat.right_distrib (x1 * y1) (x2 * y2) z1, Nat.right_distrib (x1 * y2) (x2 * y1) z2, Nat.mul_assoc x1 y1 z1, Nat.mul_assoc x2 y2 z1, Nat.mul_assoc x1 y2 z2, Nat.mul_assoc x2 y1 z2, (nShuf_cta (x1 * (y1 * z1)) (x2 * (y2 * z1)) (x1 * (y2 * z2)) (x2 * (y1 * z2))).2.2.2.1, Nat.add_comm (x2 * (y2 * z1)) (x2 * (y1 * z2)),
            <- Nat.left_distrib x1 (y1 * z1) (y2 * z2), <- Nat.left_distrib x2 (y1 * z2) (y2 * z1)]
      change SInt.mk ((pa * pb + na * nb) * pc + (pa * nb + na * pb) * nc) ((pa * pb + na * nb) * nc + (pa * nb + na * pb) * pc) = SInt.mk (pa * (pb * pc + nb * nc) + na * (pb * nc + nb * pc)) (pa * (pb * nc + nb * pc) + na * (pb * pc + nb * nc))
      rw [h3 pa na pb nb pc nc, h3 pa na pb nb nc pc]
  · cases a with | mk pa na => cases b with | mk pb nb => cases c with | mk pc nc =>
      change SInt.mk (pa * (pb + pc) + na * (nb + nc)) (pa * (nb + nc) + na * (pb + pc)) = SInt.mk ((pa * pb + na * nb) + (pa * pc + na * nc)) ((pa * nb + na * pb) + (pa * nc + na * pc))
      rw [Nat.left_distrib pa pb pc, Nat.left_distrib na nb nc, Nat.left_distrib pa nb nc, Nat.left_distrib na pb pc, (nShuf_cta (pa * pb) (pa * pc) (na * nb) (na * nc)).2.2.2.1, (nShuf_cta (pa * nb) (pa * nc) (na * pb) (na * pc)).2.2.2.1]
#print axioms QForgeW142_1R4.sEq_ops_cta
theorem sAbs_pin_cta (x y : SInt) : (∀ (p n : Nat), (n + sAbs (SInt.mk p n) = p) \/ (p + sAbs (SInt.mk p n) = n)) /\ (∀ (u v d : Nat), (v + d = u -> sAbs (SInt.mk u v) = d) /\ (u + d = v -> sAbs (SInt.mk u v) = d)) /\ sAbs (sNeg x) = sAbs x /\ (sEq x y -> sAbs x = sAbs y) /\ sLe x (sFromNat (sAbs x)) := by
  have hDich : ∀ (p n : Nat), (n + sAbs (SInt.mk p n) = p) \/ (p + sAbs (SInt.mk p n) = n) := by
    intro p; induction p with
    | zero => intro n; exact Or.inr (nZero_cta n).1
    | succ p ih =>
      intro n; cases n with
      | zero => exact Or.inl (nZero_cta (p + 1)).1
      | succ n' =>
        cases ih n' with
        | inl h1 => exact Or.inl (by rw [Nat.add_comm n' 1, Nat.add_assoc 1 n' (sAbs (SInt.mk p n')), h1, Nat.add_comm 1 p])
        | inr h2 => exact Or.inr (by rw [Nat.add_comm p 1, Nat.add_assoc 1 p (sAbs (SInt.mk p n')), h2, Nat.add_comm 1 n'])
  have hPosPin : ∀ (v u d : Nat), v + d = u -> sAbs (SInt.mk u v) = d := by
    intro v; induction v with
    | zero => intro u d h; rw [(nZero_cta d).1] at h; rw [<- h]; cases d with | zero => rfl | succ _ => rfl
    | succ v ih =>
      intro u d h; rw [Nat.add_comm v 1, Nat.add_assoc 1 v d, Nat.add_comm 1 (v + d)] at h
      cases u with | zero => exact natSuccNeZero (v + d) h | succ u' => exact ih u' d (congrArg natPred h)
  have hNegPin : ∀ (u v d : Nat), u + d = v -> sAbs (SInt.mk u v) = d := by
    intro u; induction u with
    | zero => intro v d h; rw [(nZero_cta d).1] at h; rw [<- h]; rfl
    | succ u ih =>
      intro v d h; rw [Nat.add_comm u 1, Nat.add_assoc 1 u d, Nat.add_comm 1 (u + d)] at h
      cases v with | zero => exact natSuccNeZero (u + d) h | succ v' => exact ih v' d (congrArg natPred h)
  have hPin : ∀ (u v d : Nat), (v + d = u -> sAbs (SInt.mk u v) = d) /\ (u + d = v -> sAbs (SInt.mk u v) = d) := fun u v d => And.intro (hPosPin v u d) (hNegPin u v d)
  have hNegAbs : sAbs (sNeg x) = sAbs x := by
    cases x with | mk p n =>
      cases hDich p n with | inl h1 => exact hNegPin n p _ h1 | inr h2 => exact hPosPin n p _ h2
  have hCongr : sEq x y -> sAbs x = sAbs y := by
    cases x with | mk p1 n1 => cases y with | mk p2 n2 =>
      intro hEq; change p1 + n2 = p2 + n1 at hEq
      cases hDich p1 n1 with
      | inl h1 => rw [<- h1, (nShuf_cta n1 (sAbs (SInt.mk p1 n1)) n2 0).2.2.1, Nat.add_comm n1 n2, <- Nat.add_assoc n2 (sAbs (SInt.mk p1 n1)) n1] at hEq; exact Eq.symm (hPosPin n2 p2 _ ((nShuf_cta (n2 + sAbs (SInt.mk p1 n1)) p2 n1 0).1 hEq))
      | inr h2 =>
        have hEq2 : p2 + n1 = p1 + n2 := Eq.symm hEq; rw [<- h2, <- Nat.add_assoc p2 p1 (sAbs (SInt.mk p1 n1)), Nat.add_comm p2 p1, Nat.add_assoc p1 p2 (sAbs (SInt.mk p1 n1)), Nat.add_comm p1 (p2 + sAbs (SInt.mk p1 n1)), Nat.add_comm p1 n2] at hEq2
        exact Eq.symm (hNegPin p2 n2 _ ((nShuf_cta (p2 + sAbs (SInt.mk p1 n1)) n2 p1 0).1 hEq2))
  have hLeAbs : sLe x (sFromNat (sAbs x)) := by
    cases x with | mk p n =>
      change p + 0 <= sAbs (SInt.mk p n) + n
      cases hDich p n with
      | inl h1 => rw [Nat.add_comm (sAbs (SInt.mk p n)) n, h1]; exact Nat.le_refl p
      | inr h2 =>
        have hpn : p <= n := by rw [<- h2]; exact Nat.le_add_right p (sAbs (SInt.mk p n))
        exact Nat.le_trans hpn (by rw [Nat.add_comm]; exact Nat.le_add_right n (sAbs (SInt.mk p n)))
  exact And.intro hDich (And.intro hPin (And.intro hNegAbs (And.intro hCongr hLeAbs)))
#print axioms QForgeW142_1R4.sAbs_pin_cta
theorem sAbs_ops_cta (k : Nat) (x y : SInt) : sAbs (sAdd x y) <= sAbs x + sAbs y /\ sAbs (sSub x y) <= sAbs x + sAbs y /\ sAbs (sScale k x) = k * sAbs x /\ sAbs (sMul x y) = sAbs x * sAbs y := by
  have hDich := (sAbs_pin_cta x y).1; have hPin := (sAbs_pin_cta x y).2.1
  have hAddTri : ∀ (u v : SInt), sAbs (sAdd u v) <= sAbs u + sAbs v := by
    intro u v
    cases u with | mk p1 n1 => cases v with | mk p2 n2 =>
      let d := sAbs (SInt.mk (p1 + p2) (n1 + n2))
      cases hDich (p1 + p2) (n1 + n2) with
      | inl hPos =>
        have h1 : p1 <= n1 + sAbs (SInt.mk p1 n1) := by
          cases hDich p1 n1 with | inl ha => rw [ha]; exact Nat.le_refl p1
          | inr hb => exact Nat.le_trans (by rw [<- hb]; exact Nat.le_add_right p1 _) (Nat.le_add_right n1 _)
        have h2 : p2 <= n2 + sAbs (SInt.mk p2 n2) := by
          cases hDich p2 n2 with | inl ha => rw [ha]; exact Nat.le_refl p2
          | inr hb => exact Nat.le_trans (by rw [<- hb]; exact Nat.le_add_right p2 _) (Nat.le_add_right n2 _)
        have hSum : (n1 + n2) + d <= (n1 + sAbs (SInt.mk p1 n1)) + (n2 + sAbs (SInt.mk p2 n2)) := by rw [hPos]; exact Nat.add_le_add h1 h2
        rw [(nShuf_cta n1 (sAbs (SInt.mk p1 n1)) n2 (sAbs (SInt.mk p2 n2))).2.2.2.1, Nat.add_comm (n1 + n2) d, Nat.add_comm (n1 + n2) _] at hSum; exact (nShuf_cta d (sAbs (SInt.mk p1 n1) + sAbs (SInt.mk p2 n2)) (n1 + n2) 0).2.1 hSum
      | inr hNeg =>
        have h1 : n1 <= p1 + sAbs (SInt.mk p1 n1) := by
          cases hDich p1 n1 with | inr hb => rw [hb]; exact Nat.le_refl n1
          | inl ha => exact Nat.le_trans (by rw [<- ha]; exact Nat.le_add_right n1 _) (Nat.le_add_right p1 _)
        have h2 : n2 <= p2 + sAbs (SInt.mk p2 n2) := by
          cases hDich p2 n2 with | inr hb => rw [hb]; exact Nat.le_refl n2
          | inl ha => exact Nat.le_trans (by rw [<- ha]; exact Nat.le_add_right n2 _) (Nat.le_add_right p2 _)
        have hSum : (p1 + p2) + d <= (p1 + sAbs (SInt.mk p1 n1)) + (p2 + sAbs (SInt.mk p2 n2)) := by rw [hNeg]; exact Nat.add_le_add h1 h2
        rw [(nShuf_cta p1 (sAbs (SInt.mk p1 n1)) p2 (sAbs (SInt.mk p2 n2))).2.2.2.1, Nat.add_comm (p1 + p2) d, Nat.add_comm (p1 + p2) _] at hSum; exact (nShuf_cta d (sAbs (SInt.mk p1 n1) + sAbs (SInt.mk p2 n2)) (p1 + p2) 0).2.1 hSum
  have hSubTri : sAbs (sSub x y) <= sAbs x + sAbs y := by have h := hAddTri x (sNeg y); rw [(sAbs_pin_cta y y).2.2.1] at h; exact h
  have hSc : sAbs (sScale k x) = k * sAbs x := by
    cases x with | mk p n =>
      cases hDich p n with
      | inl h1 => exact (hPin (k * p) (k * n) (k * sAbs (SInt.mk p n))).1 (by rw [<- Nat.left_distrib k n _, h1])
      | inr h2 => exact (hPin (k * p) (k * n) (k * sAbs (SInt.mk p n))).2 (by rw [<- Nat.left_distrib k p _, h2])
  have hMul : sAbs (sMul x y) = sAbs x * sAbs y := by
    have hQuad : ∀ (a dx b dy : Nat), ((a + dx) * b + a * (b + dy)) + dx * dy = (a + dx) * (b + dy) + a * b := by
      intro a dx b dy
      rw [Nat.right_distrib a dx b, Nat.left_distrib a b dy, Nat.right_distrib a dx (b + dy), Nat.left_distrib a b dy, Nat.left_distrib dx b dy, Nat.add_comm (a * b + dx * b) (a * b + a * dy), Nat.add_assoc (a * b + a * dy) (a * b) (dx * b), Nat.add_comm (a * b) (dx * b), <- Nat.add_assoc (a * b + a * dy) (dx * b) (a * b),
          (nShuf_cta (a * b + a * dy) (dx * b) (a * b) (dx * dy)).2.2.1, Nat.add_assoc (a * b + a * dy) (dx * b) (dx * dy)]
    cases x with | mk p1 n1 => cases y with | mk p2 n2 =>
      let ax := sAbs (SInt.mk p1 n1)
      let ay := sAbs (SInt.mk p2 n2)
      cases hDich p1 n1 with
      | inl hx1 =>
        cases hDich p2 n2 with
        | inl hy1 => exact (hPin _ _ (ax * ay)).1 (by rw [<- hx1, <- hy1]; exact hQuad n1 ax n2 ay)
        | inr hy2 => apply (hPin _ _ (ax * ay)).2; rw [<- hx1, <- hy2, Nat.add_comm ((n1 + ax) * p2) (n1 * (p2 + ay)), Nat.add_comm ((n1 + ax) * (p2 + ay)) (n1 * p2)]; have hq := hQuad n1 ax p2 ay; rw [Nat.add_comm ((n1 + ax) * p2) (n1 * (p2 + ay)), Nat.add_comm ((n1 + ax) * (p2 + ay)) (n1 * p2)] at hq; exact hq
      | inr hx2 =>
        cases hDich p2 n2 with
        | inl hy1 => exact (hPin _ _ (ax * ay)).2 (by rw [<- hx2, <- hy1]; exact hQuad p1 ax n2 ay)
        | inr hy2 => apply (hPin _ _ (ax * ay)).1; rw [<- hx2, <- hy2, Nat.add_comm (p1 * (p2 + ay)) ((p1 + ax) * p2), Nat.add_comm (p1 * p2) ((p1 + ax) * (p2 + ay))]; exact hQuad p1 ax p2 ay
  exact And.intro (hAddTri x y) (And.intro hSubTri (And.intro hSc hMul))
#print axioms QForgeW142_1R4.sAbs_ops_cta
theorem sAbs_sq_cta (u v : Nat) (x y : SInt) : sAbs (SInt.mk u v) * sAbs (SInt.mk u v) + 2 * (u * v) = u * u + v * v /\ sEq (sFromNat (sAbs (sAdd x y) * sAbs (sAdd x y))) (sAdd (sFromNat (sAbs x * sAbs x + sAbs y * sAbs y)) (sScale 2 (sMul x y))) := by
  have hPair : ∀ (a b : Nat), sAbs (SInt.mk a b) * sAbs (SInt.mk a b) + 2 * (a * b) = a * a + b * b := by
    intro a b
    let d := sAbs (SInt.mk a b)
    cases (sAbs_pin_cta sZero sZero).1 a b with
    | inl h1 =>
      rw [<- h1, (nSqAmgm_cta b d).1, Nat.left_distrib b b d, Nat.left_distrib 2 (b * b) (b * d), Nat.mul_comm (b + d) b, (nZero_cta (b * b)).2.2.2, <- Nat.add_assoc (d * d) (b * b + b * b) (2 * (b * d)), Nat.add_comm (d * d) (b * b + b * b), Nat.add_assoc (b * b) (b * b) (d * d), (nShuf_cta (b * b) (d * d) (2 * (b * d)) (b * b)).2.2.1, <- Nat.add_assoc (b * b + d * d) (2 * (b * d)) (b * b)]
    | inr h2 =>
      rw [<- h2, (nSqAmgm_cta a d).1, Nat.left_distrib a a d, Nat.left_distrib 2 (a * a) (a * d), (nZero_cta (a * a)).2.2.2, <- Nat.add_assoc (d * d) (a * a + a * a) (2 * (a * d)), Nat.add_comm (d * d) (a * a + a * a), Nat.add_assoc (a * a) (a * a) (d * d), <- Nat.add_assoc (a * a) (a * a + d * d) (2 * (a * d))]
  refine And.intro (hPair u v) ?_
  cases x with | mk p1 n1 => cases y with | mk p2 n2 =>
    have h1 := hPair (p1 + p2) (n1 + n2); have h2 := hPair p1 n1; have h3 := hPair p2 n2
    change sAbs (SInt.mk (p1 + p2) (n1 + n2)) * sAbs (SInt.mk (p1 + p2) (n1 + n2)) + (0 + 2 * (p1 * n2 + n1 * p2)) = ((sAbs (SInt.mk p1 n1) * sAbs (SInt.mk p1 n1) + sAbs (SInt.mk p2 n2) * sAbs (SInt.mk p2 n2)) + 2 * (p1 * p2 + n1 * n2)) + 0; apply (nShuf_cta _ _ (2 * (p1 * n1) + 2 * (p2 * n2)) 0).1
    rw [(nZero_cta (2 * (p1 * n2 + n1 * p2))).1]
    have hMid : 2 * (p1 * n2 + n1 * p2) + (2 * (p1 * n1) + 2 * (p2 * n2)) = 2 * ((p1 + p2) * (n1 + n2)) := by
      rw [<- Nat.left_distrib 2 (p1 * n1) (p2 * n2), <- Nat.left_distrib 2 (p1 * n2 + n1 * p2) (p1 * n1 + p2 * n2), Nat.right_distrib p1 p2 (n1 + n2), Nat.left_distrib p1 n1 n2, Nat.left_distrib p2 n1 n2, (nShuf_cta (p1 * n2) (n1 * p2) (p1 * n1) (p2 * n2)).2.2.2.1, Nat.add_comm (p1 * n2) (p1 * n1), Nat.mul_comm p2 n1]
    rw [Nat.add_assoc _ (2 * (p1 * n2 + n1 * p2)) _, hMid, h1, (nShuf_cta (sAbs (SInt.mk p1 n1) * sAbs (SInt.mk p1 n1) + sAbs (SInt.mk p2 n2) * sAbs (SInt.mk p2 n2)) (2 * (p1 * p2 + n1 * n2)) (2 * (p1 * n1) + 2 * (p2 * n2)) 0).2.2.1, (nShuf_cta (sAbs (SInt.mk p1 n1) * sAbs (SInt.mk p1 n1)) (sAbs (SInt.mk p2 n2) * sAbs (SInt.mk p2 n2)) (2 * (p1 * n1)) (2 * (p2 * n2))).2.2.2.1,
        h2, h3, (nSqAmgm_cta p1 p2).1, (nSqAmgm_cta n1 n2).1,
        (nShuf_cta (p1 * p1 + p2 * p2) (2 * (p1 * p2)) (n1 * n1 + n2 * n2) (2 * (n1 * n2))).2.2.2.1,
        Nat.left_distrib 2 (p1 * p2) (n1 * n2), (nShuf_cta (p1 * p1) (p2 * p2) (n1 * n1) (n2 * n2)).2.2.2.1]
#print axioms QForgeW142_1R4.sAbs_sq_cta
def vecGet : List SInt -> Nat -> SInt | [], _ => sZero | x :: _, 0 => x | _ :: xs, i + 1 => vecGet xs i
def vecNeg : List SInt -> List SInt | [] => [] | x :: xs => sNeg x :: vecNeg xs
def vScNat (k : Nat) : List SInt -> List SInt | [] => [] | x :: xs => sScale k x :: vScNat k xs
def vScSInt (s : SInt) : List SInt -> List SInt | [] => [] | x :: xs => sMul s x :: vScSInt s xs
def vecAdd : List SInt -> List SInt -> List SInt
  | [], ys => ys | x :: xs, [] => x :: xs | x :: xs, y :: ys => sAdd x y :: vecAdd xs ys
def vecSub (u v : List SInt) : List SInt := vecAdd u (vecNeg v)
def vecDot : List SInt -> List SInt -> SInt
  | [], _ => sZero | _ :: _, [] => sZero | x :: xs, y :: ys => sAdd (sMul x y) (vecDot xs ys)
def vNormSq : List SInt -> Nat | [] => 0 | x :: xs => sAbs x * sAbs x + vNormSq xs
def VecEq (u v : List SInt) : Prop := ∀ (i : Nat), sEq (vecGet u i) (vecGet v i)
theorem vec_ops_cta (k : Nat) (s : SInt) (u v : List SInt) (idx : Nat) : vecGet (vecNeg u) idx = sNeg (vecGet u idx) /\ vecGet (vScNat k u) idx = sScale k (vecGet u idx) /\ vecGet (vScSInt s u) idx = sMul s (vecGet u idx) /\ sEq (vecGet (vecAdd u v) idx) (sAdd (vecGet u idx) (vecGet v idx)) /\ (VecEq u v -> vNormSq u = vNormSq v) /\ vNormSq (vecNeg u) = vNormSq u /\
    vNormSq (vScNat k u) = (k * k) * vNormSq u /\
    vNormSq (vScSInt s u) = (sAbs s * sAbs s) * vNormSq u /\
    sEq (sFromNat (vNormSq (vecAdd u v))) (sAdd (sFromNat (vNormSq u + vNormSq v)) (sScale 2 (vecDot u v))) /\
    vNormSq (vecAdd u v) <= (vNormSq u + vNormSq v) + 2 * sAbs (vecDot u v) := by
  have hGNeg : ∀ (w : List SInt) (i : Nat), vecGet (vecNeg w) i = sNeg (vecGet w i) := by
    intro w; induction w with | nil => intro _; rfl | cons _ _ ih => intro i; cases i with | zero => rfl | succ i' => exact ih i'
  have hGScN : ∀ (w : List SInt) (i : Nat), vecGet (vScNat k w) i = sScale k (vecGet w i) := by
    intro w; induction w with | nil => intro _; rfl | cons _ _ ih => intro i; cases i with | zero => rfl | succ i' => exact ih i'
  have hGScS : ∀ (w : List SInt) (i : Nat), vecGet (vScSInt s w) i = sMul s (vecGet w i) := by
    intro w; induction w with
    | nil => intro _; cases s with | mk _ _ => rfl
    | cons _ _ ih => intro i; cases i with | zero => rfl | succ i' => exact ih i'
  have hGAdd : ∀ (a b : List SInt) (i : Nat), sEq (vecGet (vecAdd a b) i) (sAdd (vecGet a i) (vecGet b i)) := by
    intro a; induction a with
    | nil =>
      intro b i
      cases vecGet b i with | mk pb nb =>
        change pb + (0 + nb) = (0 + pb) + nb; rw [(nZero_cta nb).1, (nZero_cta pb).1]
    | cons x xs ih =>
      intro b i; cases b with
      | nil => cases vecGet (x :: xs) i with | mk _ _ => rfl
      | cons y ys => cases i with | zero => exact (sEq_ops_cta 1 (sAdd x y) sZero sZero sZero).1 | succ i' => exact ih ys i'
  have hCongr : ∀ (a b : List SInt), VecEq a b -> vNormSq a = vNormSq b := by
    intro a; induction a with
    | nil =>
      intro b hb; induction b with
      | nil => rfl
      | cons y ys ihy => have h0 : sAbs y = 0 := Eq.symm ((sAbs_pin_cta sZero y).2.2.2.1 (hb 0)); have hT : 0 = vNormSq ys := ihy (fun j => hb (j + 1)); change 0 = sAbs y * sAbs y + vNormSq ys; rw [h0, <- hT]; rfl
    | cons x xs ih =>
      intro b hb; cases b with
      | nil => have h0 : sAbs x = 0 := (sAbs_pin_cta x sZero).2.2.2.1 (hb 0); have hT : vNormSq xs = 0 := ih [] (fun j => hb (j + 1)); change sAbs x * sAbs x + vNormSq xs = 0; rw [h0, hT]; rfl
      | cons y ys => have h0 : sAbs x = sAbs y := (sAbs_pin_cta x y).2.2.2.1 (hb 0); change sAbs x * sAbs x + vNormSq xs = sAbs y * sAbs y + vNormSq ys; rw [h0, ih ys (fun j => hb (j + 1))]
  have hNegV : ∀ (w : List SInt), vNormSq (vecNeg w) = vNormSq w := by
    intro w; induction w with
    | nil => rfl
    | cons x xs ih => change sAbs (sNeg x) * sAbs (sNeg x) + vNormSq (vecNeg xs) = sAbs x * sAbs x + vNormSq xs; rw [(sAbs_pin_cta x x).2.2.1, ih]
  have hScN : ∀ (w : List SInt), vNormSq (vScNat k w) = (k * k) * vNormSq w := by
    intro w; induction w with
    | nil => rfl
    | cons x xs ih => change sAbs (sScale k x) * sAbs (sScale k x) + vNormSq (vScNat k xs) = (k * k) * (sAbs x * sAbs x + vNormSq xs); rw [(sAbs_ops_cta k x x).2.2.1, (nShuf_cta k (sAbs x) k (sAbs x)).2.2.2.2, ih, Nat.left_distrib (k * k) (sAbs x * sAbs x) (vNormSq xs)]
  have hScS : ∀ (w : List SInt), vNormSq (vScSInt s w) = (sAbs s * sAbs s) * vNormSq w := by
    intro w; induction w with
    | nil => rfl
    | cons x xs ih => change sAbs (sMul s x) * sAbs (sMul s x) + vNormSq (vScSInt s xs) = (sAbs s * sAbs s) * (sAbs x * sAbs x + vNormSq xs); rw [(sAbs_ops_cta 1 s x).2.2.2, (nShuf_cta (sAbs s) (sAbs x) (sAbs s) (sAbs x)).2.2.2.2, ih, Nat.left_distrib (sAbs s * sAbs s) (sAbs x * sAbs x) (vNormSq xs)]
  have hAddEq : ∀ (a b : List SInt), sEq (sFromNat (vNormSq (vecAdd a b))) (sAdd (sFromNat (vNormSq a + vNormSq b)) (sScale 2 (vecDot a b))) := by
    intro a; induction a with
    | nil => intro b; change vNormSq b + (0 + 2 * 0) = ((0 + vNormSq b) + 2 * 0) + 0; rw [(nZero_cta (vNormSq b)).1]
    | cons x xs ih =>
      intro b; cases b with
      | nil => rfl
      | cons y ys =>
        have hComb := (sEq_ops_cta 2 _ _ _ _).2.2.2.1 (sAbs_sq_cta 0 0 x y).2 (ih ys)
        have hRhs : sAdd (sAdd (sFromNat (sAbs x * sAbs x + sAbs y * sAbs y)) (sScale 2 (sMul x y))) (sAdd (sFromNat (vNormSq xs + vNormSq ys)) (sScale 2 (vecDot xs ys))) = sAdd (sFromNat ((sAbs x * sAbs x + vNormSq xs) + (sAbs y * sAbs y + vNormSq ys))) (sScale 2 (sAdd (sMul x y) (vecDot xs ys))) := by
          rw [(sEq_ops_cta 2 (sMul x y) (vecDot xs ys) sZero sZero).2.2.2.2.1]
          cases sScale 2 (sMul x y) with | mk sp1 sn1 => cases sScale 2 (vecDot xs ys) with | mk sp2 sn2 =>
            change SInt.mk (((sAbs x * sAbs x + sAbs y * sAbs y) + sp1) + ((vNormSq xs + vNormSq ys) + sp2)) ((0 + sn1) + (0 + sn2)) = SInt.mk (((sAbs x * sAbs x + vNormSq xs) + (sAbs y * sAbs y + vNormSq ys)) + (sp1 + sp2)) (0 + (sn1 + sn2))
            rw [(nShuf_cta (sAbs x * sAbs x + sAbs y * sAbs y) sp1 (vNormSq xs + vNormSq ys) sp2).2.2.2.1, (nShuf_cta (sAbs x * sAbs x) (sAbs y * sAbs y) (vNormSq xs) (vNormSq ys)).2.2.2.1, (nZero_cta sn1).1, (nZero_cta sn2).1, (nZero_cta (sn1 + sn2)).1]
        have hLhs : sAdd (sFromNat (sAbs (sAdd x y) * sAbs (sAdd x y))) (sFromNat (vNormSq (vecAdd xs ys))) = sFromNat (vNormSq (vecAdd (x :: xs) (y :: ys))) := rfl; rw [hLhs, hRhs] at hComb; exact hComb
  have hUpper : vNormSq (vecAdd u v) <= (vNormSq u + vNormSq v) + 2 * sAbs (vecDot u v) := by
    have hEq := hAddEq u v; have hSc2 := (sAbs_ops_cta 2 (vecDot u v) sZero).2.2.1
    cases hD : sScale 2 (vecDot u v) with
    | mk dp dn =>
      rw [hD] at hEq hSc2; change vNormSq (vecAdd u v) + (0 + dn) = ((vNormSq u + vNormSq v) + dp) + 0 at hEq; have hLe2 : dp + 0 <= sAbs (SInt.mk dp dn) + dn := (sAbs_pin_cta (SInt.mk dp dn) sZero).2.2.2.2; rw [hSc2] at hLe2
      apply (nShuf_cta (vNormSq (vecAdd u v)) ((vNormSq u + vNormSq v) + 2 * sAbs (vecDot u v)) dn 0).2.1; rw [<- (nZero_cta dn).1, hEq]; have hAddLe := Nat.add_le_add_left hLe2 (vNormSq u + vNormSq v); rw [Nat.add_assoc (vNormSq u + vNormSq v) (2 * sAbs (vecDot u v)) dn] at hAddLe; exact hAddLe
  exact And.intro (hGNeg u idx) (And.intro (hGScN u idx) (And.intro (hGScS u idx) (And.intro (hGAdd u v idx) (And.intro (hCongr u v) (And.intro (hNegV u) (And.intro (hScN u) (And.intro (hScS u) (And.intro (hAddEq u v) hUpper))))))))
#print axioms QForgeW142_1R4.vec_ops_cta
theorem vec_cs_tri_cta (wu wv : Nat) (u v : List SInt) : sAbs (vecDot u v) * sAbs (vecDot u v) <= vNormSq u * vNormSq v /\ (vNormSq u <= wu * wu -> vNormSq v <= wv * wv -> vNormSq (vecAdd u v) <= (wu + wv) * (wu + wv)) := by
  have hCS : ∀ (a b : List SInt), sAbs (vecDot a b) * sAbs (vecDot a b) <= vNormSq a * vNormSq b := by
    intro a; induction a with
    | nil => intro b; exact Nat.zero_le (0 * vNormSq b)
    | cons x xs ih =>
      intro b; cases b with
      | nil => exact Nat.zero_le (vNormSq (x :: xs) * 0)
      | cons y ys =>
        let ax := sAbs x
        let ay := sAbs y
        let D := sAbs (vecDot xs ys)
        let X := vNormSq xs
        let Y := vNormSq ys
        have hTri : sAbs (vecDot (x :: xs) (y :: ys)) <= ax * ay + D := by change sAbs (sAdd (sMul x y) (vecDot xs ys)) <= ax * ay + D; rw [<- (sAbs_ops_cta 1 x y).2.2.2]; exact (sAbs_ops_cta 1 (sMul x y) (vecDot xs ys)).1
        have hSq1 := (nSqMono_cta (sAbs (vecDot (x :: xs) (y :: ys))) (ax * ay + D)).1.mp hTri
        have hCross : 2 * ((ax * ay) * D) <= (ax * ax) * Y + X * (ay * ay) := by
          let L := 2 * ((ax * ay) * D)
          let U := (ax * ax) * Y
          let V := X * (ay * ay)
          have hLSq : L * L = 4 * (((ax * ay) * (ax * ay)) * (D * D)) := by change (2 * ((ax * ay) * D)) * (2 * ((ax * ay) * D)) = 4 * (((ax * ay) * (ax * ay)) * (D * D)); rw [(nShuf_cta 2 ((ax * ay) * D) 2 ((ax * ay) * D)).2.2.2.2, (nShuf_cta (ax * ay) D (ax * ay) D).2.2.2.2]
          have hUV : ((ax * ay) * (ax * ay)) * (X * Y) = U * V := Eq.trans (congrArg (fun t => t * (X * Y)) (nShuf_cta ax ay ax ay).2.2.2.2) (Eq.trans (congrArg (fun t => ((ax * ax) * (ay * ay)) * t) (Nat.mul_comm X Y)) (Eq.trans (nShuf_cta (ax * ax) (ay * ay) Y X).2.2.2.2 (congrArg (fun t => U * t) (Nat.mul_comm (ay * ay) X))))
          have hStep1 : L * L <= 4 * (U * V) := by rw [hLSq, <- hUV]; exact (nOrd_cta 4 _ _).2.2.1 ((nOrd_cta _ _ _).2.2.1 (ih ys))
          exact (nSqMono_cta L (U + V)).1.mpr (Nat.le_trans hStep1 (nSqAmgm_cta U V).2)
        have hMid : ((ax * ay) * (ax * ay) + D * D) + 2 * ((ax * ay) * D) <= ((ax * ay) * (ax * ay) + X * Y) + ((ax * ax) * Y + X * (ay * ay)) := Nat.add_le_add (Nat.add_le_add_left (ih ys) ((ax * ay) * (ax * ay))) hCross
        have hRhsEq : ((ax * ay) * (ax * ay) + X * Y) + ((ax * ax) * Y + X * (ay * ay)) = (ax * ax + X) * (ay * ay + Y) := by
          rw [(nShuf_cta ax ay ax ay).2.2.2.2, Nat.right_distrib (ax * ax) X (ay * ay + Y), Nat.left_distrib (ax * ax) (ay * ay) Y, Nat.left_distrib X (ay * ay) Y, (nShuf_cta ((ax * ax) * (ay * ay)) (X * Y) ((ax * ax) * Y) (X * (ay * ay))).2.2.2.1, Nat.add_comm (X * Y) (X * (ay * ay))]
        rw [(nSqAmgm_cta (ax * ay) D).1] at hSq1; rw [hRhsEq] at hMid; exact Nat.le_trans hSq1 hMid
  refine And.intro (hCS u v) ?_
  intro hu hv
  have hProd : vNormSq u * vNormSq v <= (wu * wv) * (wu * wv) := by rw [<- (nShuf_cta wu wu wv wv).2.2.2.2]; exact Nat.le_trans (Nat.mul_le_mul_right (vNormSq v) hu) ((nOrd_cta (wu * wu) (vNormSq v) (wv * wv)).2.2.1 hv)
  have hDotLe : sAbs (vecDot u v) <= wu * wv := (nSqMono_cta _ (wu * wv)).1.mpr (Nat.le_trans (hCS u v) hProd)
  rw [(nSqAmgm_cta wu wv).1]
  exact Nat.le_trans (vec_ops_cta 1 sZero u v 0).2.2.2.2.2.2.2.2.2 (Nat.add_le_add (Nat.add_le_add hu hv) ((nOrd_cta 2 _ _).2.2.1 hDotLe))
#print axioms QForgeW142_1R4.vec_cs_tri_cta
-- Section 2 (Pillar I): Coupled Trapezoid Tube Inclusion (U_G^trap)
inductive BucketPage where | mk : SInt -> Nat -> Nat -> List SInt -> BucketPage
def sPosSlack (delta : SInt) (h : Nat) : Nat := sAbs (sSub (sFromNat h) delta)
def ValidBucket : List BucketPage -> Prop
  | [] => True | BucketPage.mk delta h w dVec :: rest => sAbs delta <= h /\ vNormSq dVec <= w * w /\ ValidBucket rest
def negateBucket : List BucketPage -> List BucketPage
  | [] => [] | BucketPage.mk delta h w dVec :: rest => BucketPage.mk (sNeg delta) h w dVec :: negateBucket rest
def bucketH : List BucketPage -> Nat | [] => 0 | BucketPage.mk _ h _ _ :: rest => h + bucketH rest
def bucketR : List BucketPage -> Nat | [] => 0 | BucketPage.mk _ h w _ :: rest => h * w + bucketR rest
def bucketM : List BucketPage -> Nat | [] => 0 | BucketPage.mk _ _ w _ :: rest => natMax w (bucketM rest)
def bShift : List BucketPage -> SInt | [] => sZero | BucketPage.mk delta _ _ _ :: rest => sAdd delta (bShift rest)
def bEndVec : List BucketPage -> List SInt
  | [] => [] | BucketPage.mk _ h _ dVec :: rest => vecAdd (vScNat h dVec) (bEndVec rest)
def bDrift : List BucketPage -> List SInt
  | [] => [] | BucketPage.mk delta _ _ dVec :: rest => vecAdd (vScSInt delta dVec) (bDrift rest)
def bSlackSum : List BucketPage -> Nat
  | [] => 0 | BucketPage.mk delta h _ _ :: rest => sPosSlack delta h + bSlackSum rest
def bSlackVec : List BucketPage -> List SInt
  | [] => [] | BucketPage.mk delta h _ dVec :: rest => vecAdd (vScNat (sPosSlack delta h) dVec) (bSlackVec rest)
def trapRadius (R epsEnd H sAbsVal M : Nat) : Nat := natMin R (epsEnd + (H - sAbsVal) * M)
theorem sPosSlack_nonneg_and_endpoint_identity_cta (delta : SInt) (h : Nat) (dVec : List SInt) (hDelta : sAbs delta <= h) : sEq (sAdd delta (sFromNat (sPosSlack delta h))) (sFromNat h) /\ VecEq (vecAdd (vScSInt delta dVec) (vScNat (sPosSlack delta h) dVec)) (vScNat h dVec) := by
  have hScalar : sEq (sAdd delta (sFromNat (sPosSlack delta h))) (sFromNat h) := by
    cases delta with | mk p n =>
      have hDich := (sAbs_pin_cta sZero sZero).1; have hPin := (sAbs_pin_cta sZero sZero).2.1
      cases hDich p n with
      | inl hPos =>
        have hPinVal : sPosSlack (SInt.mk p n) h = h - sAbs (SInt.mk p n) := by apply (hPin (h + n) (0 + p) (h - sAbs (SInt.mk p n))).1; rw [(nZero_cta p).1, <- hPos, Nat.add_assoc n (sAbs (SInt.mk p n)) (h - sAbs (SInt.mk p n)), Nat.add_sub_of_le hDelta, Nat.add_comm n h]
        change (p + sPosSlack (SInt.mk p n) h) + 0 = h + n; rw [hPinVal, <- hPos, Nat.add_assoc n (sAbs (SInt.mk p n)) (h - sAbs (SInt.mk p n)), Nat.add_sub_of_le hDelta, Nat.add_comm n h]
      | inr hNeg =>
        have hPinVal : sPosSlack (SInt.mk p n) h = h + sAbs (SInt.mk p n) := by apply (hPin (h + n) (0 + p) (h + sAbs (SInt.mk p n))).1; rw [(nZero_cta p).1, <- hNeg, <- Nat.add_assoc p h (sAbs (SInt.mk p n)), Nat.add_comm p h, Nat.add_assoc h p (sAbs (SInt.mk p n))]
        change (p + sPosSlack (SInt.mk p n) h) + 0 = h + n; rw [hPinVal, <- hNeg, <- Nat.add_assoc p h (sAbs (SInt.mk p n)), Nat.add_comm p h, Nat.add_assoc h p (sAbs (SInt.mk p n))]
  refine And.intro hScalar ?_
  intro i; have hGAdd := (vec_ops_cta 1 sZero (vScSInt delta dVec) (vScNat (sPosSlack delta h) dVec) i).2.2.2.1; rw [(vec_ops_cta 1 delta dVec [] i).2.2.1, (vec_ops_cta (sPosSlack delta h) sZero dVec [] i).2.1] at hGAdd; apply (sEq_ops_cta 1 _ _ _ sZero).2.2.1 hGAdd; rw [(vec_ops_cta h sZero dVec [] i).2.1]
  cases delta with | mk p n => cases vecGet dVec i with | mk px nx =>
    change (p + sPosSlack (SInt.mk p n) h) + 0 = h + n at hScalar
    let u := sPosSlack (SInt.mk p n) h
    have hpx : p * px + u * px = h * px + n * px := by rw [<- Nat.right_distrib p u px, <- Nat.right_distrib h n px, <- hScalar]
    have hnx : p * nx + u * nx = h * nx + n * nx := by rw [<- Nat.right_distrib p u nx, <- Nat.right_distrib h n nx, <- hScalar]
    change ((p * px + n * nx) + u * px) + h * nx = h * px + ((p * nx + n * px) + u * nx)
    rw [(nShuf_cta (p * px) (n * nx) (u * px) (h * nx)).2.2.2.1, hpx, (nShuf_cta (p * nx) (n * px) (u * nx) 0).2.2.1, hnx, (nShuf_cta (h * px) (n * px) (n * nx) (h * nx)).2.2.2.1, Nat.add_comm (n * nx) (h * nx), <- Nat.add_assoc (h * px) (h * nx + n * nx) (n * px)]
#print axioms QForgeW142_1R4.sPosSlack_nonneg_and_endpoint_identity_cta
theorem bucket_scalar_shift_and_cartesian_drift_bounds_cta (pages : List BucketPage) (hValid : ValidBucket pages) : sAbs (bShift pages) <= bucketH pages /\ vNormSq (bDrift pages) <= bucketR pages * bucketR pages := by
  induction pages with
  | nil => exact And.intro (Nat.le_refl 0) (Nat.le_refl 0)
  | cons pg rest ih =>
    cases pg with | mk delta h w dVec =>
      refine And.intro (Nat.le_trans (sAbs_ops_cta 1 delta (bShift rest)).1 (Nat.add_le_add hValid.1 (ih hValid.2.2).1)) ((vec_cs_tri_cta (h * w) (bucketR rest) (vScSInt delta dVec) (bDrift rest)).2 ?_ (ih hValid.2.2).2)
      rw [(vec_ops_cta 1 delta dVec [] 0).2.2.2.2.2.2.2.1, <- (nShuf_cta h h w w).2.2.2.2]
      exact Nat.le_trans (Nat.mul_le_mul_right (vNormSq dVec) ((nSqMono_cta (sAbs delta) h).1.mp hValid.1)) ((nOrd_cta (h * h) (vNormSq dVec) (w * w)).2.2.1 hValid.2.1)
#print axioms QForgeW142_1R4.bucket_scalar_shift_and_cartesian_drift_bounds_cta
theorem bucket_nonneg_shift_endpoint_drift_bound_cta (pages : List BucketPage) (epsEnd : Nat) (hValid : ValidBucket pages) (hEnd : vNormSq (bEndVec pages) <= epsEnd * epsEnd) (hNonneg : sNegPart (bShift pages) <= sPosPart (bShift pages)) :
    vNormSq (bDrift pages) <= (epsEnd + (bucketH pages - sAbs (bShift pages)) * bucketM pages) * (epsEnd + (bucketH pages - sAbs (bShift pages)) * bucketM pages) := by
  have hDecomp : ∀ (ps : List BucketPage), ValidBucket ps -> sEq (sAdd (bShift ps) (sFromNat (bSlackSum ps))) (sFromNat (bucketH ps)) /\ (∀ (i : Nat), sEq (sAdd (vecGet (bDrift ps) i) (vecGet (bSlackVec ps) i)) (vecGet (bEndVec ps) i)) := by
    intro ps; induction ps with
    | nil => intro _; exact And.intro rfl (fun _ => rfl)
    | cons pg rest ih =>
      cases pg with | mk delta h w dVec =>
        intro hv; have h1 := sPosSlack_nonneg_and_endpoint_identity_cta delta h dVec hv.1; have ihR := ih hv.2.2
        refine And.intro ?_ ?_
        · have hc := (sEq_ops_cta 1 _ _ _ _).2.2.2.1 h1.1 ihR.1
          cases delta with | mk dp dn => cases bShift rest with | mk sp sn =>
            change ((dp + sPosSlack (SInt.mk dp dn) h) + (sp + bSlackSum rest)) + 0 = (h + bucketH rest) + ((dn + 0) + (sn + 0)) at hc; change ((dp + sp) + (sPosSlack (SInt.mk dp dn) h + bSlackSum rest)) + 0 = (h + bucketH rest) + ((dn + sn) + 0)
            rw [<- (nShuf_cta dp (sPosSlack (SInt.mk dp dn) h) sp (bSlackSum rest)).2.2.2.1]; exact hc
        · intro i
          have hGD := (vec_ops_cta 1 sZero (vScSInt delta dVec) (bDrift rest) i).2.2.2.1
          have hGP := (vec_ops_cta 1 sZero (vScNat (sPosSlack delta h) dVec) (bSlackVec rest) i).2.2.2.1
          have hGE := (vec_ops_cta 1 sZero (vScNat h dVec) (bEndVec rest) i).2.2.2.1
          have hHeadI := (sEq_ops_cta 1 _ _ _ sZero).2.2.1 ((sEq_ops_cta 1 _ _ sZero sZero).2.1 (vec_ops_cta 1 sZero (vScSInt delta dVec) (vScNat (sPosSlack delta h) dVec) i).2.2.2.1) (h1.2 i)
          have hLhs := (sEq_ops_cta 1 _ _ _ _).2.2.2.1 hGD hGP
          have hMid : sAdd (sAdd (vecGet (vScSInt delta dVec) i) (vecGet (bDrift rest) i)) (sAdd (vecGet (vScNat (sPosSlack delta h) dVec) i) (vecGet (bSlackVec rest) i)) = sAdd (sAdd (vecGet (vScSInt delta dVec) i) (vecGet (vScNat (sPosSlack delta h) dVec) i)) (sAdd (vecGet (bDrift rest) i) (vecGet (bSlackVec rest) i)) := by
            cases vecGet (vScSInt delta dVec) i with | mk p1 n1 =>
            cases vecGet (bDrift rest) i with | mk p2 n2 =>
            cases vecGet (vScNat (sPosSlack delta h) dVec) i with | mk p3 n3 =>
            cases vecGet (bSlackVec rest) i with | mk p4 n4 =>
              change SInt.mk ((p1 + p2) + (p3 + p4)) ((n1 + n2) + (n3 + n4)) = SInt.mk ((p1 + p3) + (p2 + p4)) ((n1 + n3) + (n2 + n4)); rw [(nShuf_cta p1 p2 p3 p4).2.2.2.1, (nShuf_cta n1 n2 n3 n4).2.2.2.1]
          rw [hMid] at hLhs; have hComb := (sEq_ops_cta 1 _ _ _ sZero).2.2.1 hLhs ((sEq_ops_cta 1 _ _ _ _).2.2.2.1 hHeadI (ihR.2 i)); exact (sEq_ops_cta 1 _ _ _ sZero).2.2.1 hComb ((sEq_ops_cta 1 _ _ sZero sZero).2.1 hGE)
  have hSlackNorm : ∀ (M : Nat) (ps : List BucketPage), ValidBucket ps -> bucketM ps <= M -> vNormSq (bSlackVec ps) <= (bSlackSum ps * M) * (bSlackSum ps * M) := by
    intro M ps; induction ps with
    | nil => intro _ _; exact Nat.zero_le _
    | cons pg rest ih =>
      cases pg with | mk delta h w dVec =>
        intro hv hM
        let u := sPosSlack delta h
        have hwM : w <= M := Nat.le_trans (nMinMax_cta w (bucketM rest) M).2.1 hM; have hrM : bucketM rest <= M := Nat.le_trans (nMinMax_cta w (bucketM rest) M).2.2.1 hM
        have hHeadLe : vNormSq (vScNat u dVec) <= (u * M) * (u * M) := by rw [(vec_ops_cta u sZero dVec [] 0).2.2.2.2.2.2.1, <- (nShuf_cta u u M M).2.2.2.2]; exact (nOrd_cta (u * u) (vNormSq dVec) (M * M)).2.2.1 (Nat.le_trans hv.2.1 ((nSqMono_cta w M).1.mp hwM))
        have hSumLe := (vec_cs_tri_cta (u * M) (bSlackSum rest * M) (vScNat u dVec) (bSlackVec rest)).2 hHeadLe (ih hv.2.2 hrM); rw [<- Nat.right_distrib u (bSlackSum rest) M] at hSumLe; exact hSumLe
  have hDec := hDecomp pages hValid; have hScEq := hDec.1
  have hSlackVal : bSlackSum pages = bucketH pages - sAbs (bShift pages) := by
    cases hShift : bShift pages with | mk sp sn =>
      rw [hShift] at hNonneg hScEq; change sn <= sp at hNonneg; change (sp + bSlackSum pages) + 0 = bucketH pages + sn at hScEq; have hSpEq : sn + (sp - sn) = sp := Nat.add_sub_of_le hNonneg; have hAbsEq : sAbs (SInt.mk sp sn) = sp - sn := ((sAbs_pin_cta sZero sZero).2.1 sp sn (sp - sn)).1 hSpEq
      rw [<- hSpEq, Nat.add_assoc sn (sp - sn) (bSlackSum pages), Nat.add_comm sn ((sp - sn) + bSlackSum pages)] at hScEq; have hEq2 : (sp - sn) + bSlackSum pages = bucketH pages := (nShuf_cta _ (bucketH pages) sn 0).1 hScEq
      have hLe2 : sp - sn <= bucketH pages := by rw [<- hEq2]; exact Nat.le_add_right (sp - sn) _
      have hEq3 : (bucketH pages - (sp - sn)) + (sp - sn) = bSlackSum pages + (sp - sn) := by rw [Nat.add_comm (bucketH pages - (sp - sn)) (sp - sn), Nat.add_sub_of_le hLe2, <- hEq2, Nat.add_comm (sp - sn) _]
      rw [hAbsEq]; exact Eq.symm ((nShuf_cta (bucketH pages - (sp - sn)) (bSlackSum pages) (sp - sn) 0).1 hEq3)
  have hVecSub : VecEq (bDrift pages) (vecAdd (bEndVec pages) (vecNeg (bSlackVec pages))) := by
    intro i; have hSubI := (sEq_ops_cta 1 _ _ _ sZero).2.2.2.2.2.1 (hDec.2 i); have hRhsI := (vec_ops_cta 1 sZero (bEndVec pages) (vecNeg (bSlackVec pages)) i).2.2.2.1; rw [(vec_ops_cta 1 sZero (bSlackVec pages) [] i).1] at hRhsI; exact (sEq_ops_cta 1 _ _ _ sZero).2.2.1 hSubI ((sEq_ops_cta 1 _ _ sZero sZero).2.1 hRhsI)
  rw [(vec_ops_cta 1 sZero (bDrift pages) _ 0).2.2.2.2.1 hVecSub]
  have hNegBound : vNormSq (vecNeg (bSlackVec pages)) <= ((bucketH pages - sAbs (bShift pages)) * bucketM pages) * ((bucketH pages - sAbs (bShift pages)) * bucketM pages) := by
    rw [(vec_ops_cta 1 sZero (bSlackVec pages) [] 0).2.2.2.2.2.1, <- hSlackVal]; exact hSlackNorm (bucketM pages) pages hValid (Nat.le_refl (bucketM pages))
  exact (vec_cs_tri_cta epsEnd ((bucketH pages - sAbs (bShift pages)) * bucketM pages) (bEndVec pages) (vecNeg (bSlackVec pages))).2 hEnd hNegBound
#print axioms QForgeW142_1R4.bucket_nonneg_shift_endpoint_drift_bound_cta
theorem coupled_trapezoid_tube_inclusion_theorem_cta (pages : List BucketPage) (epsEnd : Nat) (hValid : ValidBucket pages) (hEnd : vNormSq (bEndVec pages) <= epsEnd * epsEnd) :
    let rho := trapRadius (bucketR pages) epsEnd (bucketH pages) (sAbs (bShift pages)) (bucketM pages);
    vNormSq (bDrift pages) <= rho * rho := by
  have hCart := (bucket_scalar_shift_and_cartesian_drift_bounds_cta pages hValid).2
  have hEndBranch : vNormSq (bDrift pages) <= (epsEnd + (bucketH pages - sAbs (bShift pages)) * bucketM pages) * (epsEnd + (bucketH pages - sAbs (bShift pages)) * bucketM pages) := by
    cases (nOrd_cta 1 (sPosPart (bShift pages)) (sNegPart (bShift pages))).2.1 with
    | inr hGe => exact bucket_nonneg_shift_endpoint_drift_bound_cta pages epsEnd hValid hEnd hGe
    | inl hLt =>
      have hLePN : sPosPart (bShift pages) <= sNegPart (bShift pages) := Nat.le_trans (Nat.le_add_right _ 1) hLt
      have hNegProps : ∀ (ps : List BucketPage), ValidBucket ps -> ValidBucket (negateBucket ps) /\ bucketH (negateBucket ps) = bucketH ps /\ bucketM (negateBucket ps) = bucketM ps /\ bEndVec (negateBucket ps) = bEndVec ps /\ bShift (negateBucket ps) = sNeg (bShift ps) /\ bDrift (negateBucket ps) = vecNeg (bDrift ps) := by
        intro ps; induction ps with
        | nil => intro _; exact And.intro True.intro (And.intro rfl (And.intro rfl (And.intro rfl (And.intro rfl rfl))))
        | cons pg rest ih =>
          cases pg with | mk delta h w dVec =>
            intro hv; have ihR := ih hv.2.2
            refine And.intro (And.intro (by rw [(sAbs_pin_cta delta sZero).2.2.1]
            exact hv.1) (And.intro hv.2.1 ihR.1)) (And.intro (congrArg (fun t => h + t) ihR.2.1) (And.intro (congrArg (fun t => natMax w t) ihR.2.2.1) (And.intro (congrArg (fun t => vecAdd (vScNat h dVec) t) ihR.2.2.2.1) (And.intro ?_ ?_))))
            · change sAdd (sNeg delta) (bShift (negateBucket rest)) = sNeg (sAdd delta (bShift rest))
              rw [ihR.2.2.2.2.1]; cases delta with | mk _ _ => cases bShift rest with | mk _ _ => rfl
            · change vecAdd (vScSInt (sNeg delta) dVec) (bDrift (negateBucket rest)) = vecNeg (vecAdd (vScSInt delta dVec) (bDrift rest))
              rw [ihR.2.2.2.2.2]
              have hScNeg : ∀ (v : List SInt), vScSInt (sNeg delta) v = vecNeg (vScSInt delta v) := by
                intro v
                induction v with | nil => rfl | cons x xs ihv =>
                  have hMx : sMul (sNeg delta) x = sNeg (sMul delta x) := by
                    cases delta with | mk dp dn => cases x with | mk xp xn =>
                      change SInt.mk (dn * xp + dp * xn) (dn * xn + dp * xp) = SInt.mk (dp * xn + dn * xp) (dp * xp + dn * xn); rw [Nat.add_comm (dn * xp) (dp * xn), Nat.add_comm (dn * xn) (dp * xp)]
                  change sMul (sNeg delta) x :: vScSInt (sNeg delta) xs = sNeg (sMul delta x) :: vecNeg (vScSInt delta xs); rw [hMx, ihv]
              have hAddNeg : ∀ (a b : List SInt), vecAdd (vecNeg a) (vecNeg b) = vecNeg (vecAdd a b) := by
                intro a
                induction a with | nil => intro _
                rfl | cons x xs iha =>
                  intro b
                  cases b with | nil => rfl | cons y ys =>
                    have hH : sAdd (sNeg x) (sNeg y) = sNeg (sAdd x y) := by cases x with | mk _ _ => cases y with | mk _ _ => rfl
                    change sAdd (sNeg x) (sNeg y) :: vecAdd (vecNeg xs) (vecNeg ys) = sNeg (sAdd x y) :: vecNeg (vecAdd xs ys); rw [hH, iha ys]
              rw [hScNeg dVec, hAddNeg]
      have hNP := hNegProps pages hValid
      have hEndN : vNormSq (bEndVec (negateBucket pages)) <= epsEnd * epsEnd := by rw [hNP.2.2.2.1]; exact hEnd
      have hNonnegN : sNegPart (bShift (negateBucket pages)) <= sPosPart (bShift (negateBucket pages)) := by
        rw [hNP.2.2.2.2.1]; cases hShift : bShift pages with | mk sp sn => rw [hShift] at hLePN; exact hLePN
      have hRes := bucket_nonneg_shift_endpoint_drift_bound_cta (negateBucket pages) epsEnd hNP.1 hEndN hNonnegN; rw [hNP.2.2.2.2.2, (vec_ops_cta 1 sZero (bDrift pages) [] 0).2.2.2.2.2.1, hNP.2.1, hNP.2.2.1, hNP.2.2.2.2.1, (sAbs_pin_cta (bShift pages) sZero).2.2.1] at hRes; exact hRes
  let E := epsEnd + (bucketH pages - sAbs (bShift pages)) * bucketM pages
  cases (nOrd_cta 1 (bucketR pages) E).2.1 with
  | inl hLtRE =>
    have hEqR : natMin (bucketR pages) E = bucketR pages := (nOrd_cta 1 (natMin (bucketR pages) E) (bucketR pages)).1 (nMinMax_cta (bucketR pages) E _).1.1 ((nMinMax_cta (bucketR pages) E (bucketR pages)).1.2.2 (Nat.le_refl _) (Nat.le_trans (Nat.le_add_right _ 1) hLtRE))
    change vNormSq (bDrift pages) <= natMin (bucketR pages) E * natMin (bucketR pages) E; rw [hEqR]; exact hCart
  | inr hLeER =>
    have hEqE : natMin (bucketR pages) E = E := (nOrd_cta 1 (natMin (bucketR pages) E) E).1 (nMinMax_cta (bucketR pages) E E).1.2.1 ((nMinMax_cta (bucketR pages) E E).1.2.2 hLeER (Nat.le_refl E))
    change vNormSq (bDrift pages) <= natMin (bucketR pages) E * natMin (bucketR pages) E; rw [hEqE]; exact hEndBranch
#print axioms QForgeW142_1R4.coupled_trapezoid_tube_inclusion_theorem_cta
inductive TrapGroupSpec where | mk : List BucketPage -> Nat -> TrapGroupSpec
def ValidTrapGroups : List TrapGroupSpec -> Prop
  | [] => True | TrapGroupSpec.mk pages epsEnd :: rest =>
      ValidBucket pages /\ vNormSq (bEndVec pages) <= epsEnd * epsEnd /\ ValidTrapGroups rest
def mgDriftVec : List TrapGroupSpec -> List SInt
  | [] => [] | TrapGroupSpec.mk pages _ :: rest => vecAdd (bDrift pages) (mgDriftVec rest)
def mgTrapRadSum : List TrapGroupSpec -> Nat
  | [] => 0 | TrapGroupSpec.mk pages epsEnd :: rest =>
      trapRadius (bucketR pages) epsEnd (bucketH pages) (sAbs (bShift pages)) (bucketM pages) +
      mgTrapRadSum rest
theorem multigroup_coupled_trapezoid_total_drift_bound_cta (groups : List TrapGroupSpec) (hValid : ValidTrapGroups groups) : vNormSq (mgDriftVec groups) <= mgTrapRadSum groups * mgTrapRadSum groups := by
  induction groups with
  | nil => exact Nat.le_refl 0
  | cons grp rest ih =>
    cases grp with | mk pages epsEnd =>
      exact (vec_cs_tri_cta _ (mgTrapRadSum rest) (bDrift pages) (mgDriftVec rest)).2 (coupled_trapezoid_tube_inclusion_theorem_cta pages epsEnd hValid.1 hValid.2.1) (ih hValid.2.2)
#print axioms QForgeW142_1R4.multigroup_coupled_trapezoid_total_drift_bound_cta
theorem coupled_trapezoid_strictly_excludes_cartesian_corners_cta (R epsEnd H M : Nat) (hEpsLtR : epsEnd < R) : trapRadius R epsEnd H H M = epsEnd /\ trapRadius R epsEnd H H M * trapRadius R epsEnd H H M < R * R := by
  have hSubSelf : H - H = 0 := by
    have hEq : (H - H) + H = 0 + H := by rw [Nat.add_comm (H - H) H, Nat.add_sub_of_le (Nat.le_refl H), (nZero_cta H).1]
    exact (nShuf_cta (H - H) 0 H 0).1 hEq
  have hMinEq : trapRadius R epsEnd H H M = epsEnd := by
    change natMin R (epsEnd + (H - H) * M) = epsEnd
    rw [hSubSelf, (nZero_cta M).2.1]
    exact (nOrd_cta 1 (natMin R epsEnd) epsEnd).1 (nMinMax_cta R epsEnd epsEnd).1.2.1 ((nMinMax_cta R epsEnd epsEnd).1.2.2 (Nat.le_trans (Nat.le_add_right epsEnd 1) hEpsLtR) (Nat.le_refl epsEnd))
  refine And.intro hMinEq ?_; rw [hMinEq]; exact (nSqMono_cta epsEnd R).2.mp hEpsLtR
#print axioms QForgeW142_1R4.coupled_trapezoid_strictly_excludes_cartesian_corners_cta
theorem coupled_trapezoid_outward_parameter_monotonicity_cta (R1 R2 eps1 eps2 H sAbsVal M1 M2 : Nat) (hR : R1 <= R2) (hEps : eps1 <= eps2) (hM : M1 <= M2) : trapRadius R1 eps1 H sAbsVal M1 <= trapRadius R2 eps2 H sAbsVal M2 /\ trapRadius R1 eps1 H sAbsVal M1 <= R1 := by
  let E1 := eps1 + (H - sAbsVal) * M1
  let E2 := eps2 + (H - sAbsVal) * M2
  have hE : E1 <= E2 := Nat.add_le_add hEps ((nOrd_cta (H - sAbsVal) M1 M2).2.2.1 hM)
  exact And.intro ((nMinMax_cta R2 E2 (natMin R1 E1)).1.2.2 (Nat.le_trans (nMinMax_cta R1 E1 0).1.1 hR) (Nat.le_trans (nMinMax_cta R1 E1 0).1.2.1 hE)) (nMinMax_cta R1 E1 0).1.1
#print axioms QForgeW142_1R4.coupled_trapezoid_outward_parameter_monotonicity_cta
theorem sheet2_block1_g1_coupled_trapezoid_resolution_cta :
    let bucket := [BucketPage.mk (sFromNat 4) 4 3 [SInt.mk 0 3], BucketPage.mk (sFromNat 4) 4 3 [SInt.mk 3 0]];
    ValidBucket bucket /\ bEndVec bucket = [SInt.mk 12 12] /\ vNormSq (bEndVec bucket) = 0 /\
    bucketH bucket = 8 /\ bucketR bucket = 24 /\
    trapRadius (bucketR bucket) 0 (bucketH bucket) 8 (bucketM bucket) = 0 /\
    1 * (24 - 8) * 10 < 10 * 24 /\ 10 * 2 < 1 * (24 - 2) := by
  refine And.intro ?_ (And.intro rfl (And.intro rfl (And.intro rfl (And.intro rfl (And.intro rfl (And.intro ?_ ?_))))))
  · exact And.intro (Nat.le_refl 4) (And.intro (Nat.le_refl 9) (And.intro (Nat.le_refl 4) (And.intro (Nat.le_refl 9) True.intro)))
  · exact Nat.succ_le_succ (Nat.le_add_right 160 79)
  · exact Nat.succ_le_succ (Nat.le_add_right 20 1)
#print axioms QForgeW142_1R4.sheet2_block1_g1_coupled_trapezoid_resolution_cta
-- Section 3 (Pillar II): Pairwise-Gram Orthogonal Radius & Convex-Chord Exact-Theta Dual
inductive OrthGroup where | mk : SInt -> Nat -> Nat -> List SInt -> OrthGroup
def ValidOrthGroups : List OrthGroup -> Prop
  | [] => True | OrthGroup.mk s H w v :: rest => sAbs s <= H /\ vNormSq v <= w * w /\ ValidOrthGroups rest
def orthSum : List OrthGroup -> List SInt
  | [] => [] | OrthGroup.mk s _ _ v :: rest => vecAdd (vScSInt s v) (orthSum rest)
def orthTriRad : List OrthGroup -> Nat | [] => 0 | OrthGroup.mk _ H w _ :: rest => H * w + orthTriRad rest
def orthCross (H1 : Nat) (v1 : List SInt) : List OrthGroup -> Nat
  | [] => 0 | OrthGroup.mk _ Hh _ vh :: rest => (H1 * Hh) * sAbs (vecDot v1 vh) + orthCross H1 v1 rest
def orthGramSq : List OrthGroup -> Nat
  | [] => 0 | OrthGroup.mk _ H1 _ v1 :: rest =>
      ((H1 * H1) * vNormSq v1 + orthGramSq rest) + 2 * orthCross H1 v1 rest
theorem orth_dot_and_cross_upper_bounds_cta (s1 : SInt) (H1 w1 : Nat) (v1 : List SInt) (groups : List OrthGroup) (hS1 : sAbs s1 <= H1) (hW1 : vNormSq v1 <= w1 * w1) (hValid : ValidOrthGroups groups) : sAbs (vecDot (vScSInt s1 v1) (orthSum groups)) <= orthCross H1 v1 groups /\ orthCross H1 v1 groups <= (H1 * w1) * orthTriRad groups := by
  have hDotAdd : ∀ (u a b : List SInt), sEq (vecDot u (vecAdd a b)) (sAdd (vecDot u a) (vecDot u b)) := by
    intro u; induction u with
    | nil => intro _ _; rfl
    | cons x xs ih =>
      intro a b; cases a with
      | nil =>
        cases vecDot (x :: xs) b with | mk dp dn =>
          change dp + (0 + dn) = (0 + dp) + dn; rw [(nZero_cta dn).1, (nZero_cta dp).1]
      | cons y ys =>
        cases b with
        | nil => cases vecDot (x :: xs) (y :: ys) with | mk _ _ => rfl
        | cons z zs =>
          have hEq1 : sEq (sMul x (sAdd y z)) (sAdd (sMul x y) (sMul x z)) := by
            rw [(sEq_ops_cta 1 x y z sZero).2.2.2.2.2.2.2.2]; cases sAdd (sMul x y) (sMul x z) with | mk _ _ => rfl
          have hc := (sEq_ops_cta 1 _ _ _ _).2.2.2.1 hEq1 (ih ys zs)
          have hRearr : sAdd (sAdd (sMul x y) (sMul x z)) (sAdd (vecDot xs ys) (vecDot xs zs)) = sAdd (sAdd (sMul x y) (vecDot xs ys)) (sAdd (sMul x z) (vecDot xs zs)) := by
            cases sMul x y with | mk p1 n1 => cases sMul x z with | mk p2 n2 =>
            cases vecDot xs ys with | mk p3 n3 => cases vecDot xs zs with | mk p4 n4 =>
              change SInt.mk ((p1 + p2) + (p3 + p4)) ((n1 + n2) + (n3 + n4)) = SInt.mk ((p1 + p3) + (p2 + p4)) ((n1 + n3) + (n2 + n4)); rw [(nShuf_cta p1 p2 p3 p4).2.2.2.1, (nShuf_cta n1 n2 n3 n4).2.2.2.1]
          rw [hRearr] at hc; exact hc
  have hDotBilin : ∀ (sa sb : SInt) (a b : List SInt), sEq (vecDot (vScSInt sa a) (vScSInt sb b)) (sMul (sMul sa sb) (vecDot a b)) := by
    intro sa sb a; induction a with
    | nil => intro _; cases sMul sa sb with | mk _ _ => rfl
    | cons x xs ih =>
      intro b; cases b with
      | nil => cases sMul sa sb with | mk _ _ => rfl
      | cons y ys =>
        have hTerm : sMul (sMul sa x) (sMul sb y) = sMul (sMul sa sb) (sMul x y) := by
          rw [(sEq_ops_cta 1 sa x (sMul sb y) sZero).2.2.2.2.2.2.2.1, <- (sEq_ops_cta 1 x sb y sZero).2.2.2.2.2.2.2.1, (sEq_ops_cta 1 x sb sZero sZero).2.2.2.2.2.2.1, (sEq_ops_cta 1 sb x y sZero).2.2.2.2.2.2.2.1, <- (sEq_ops_cta 1 sa sb (sMul x y) sZero).2.2.2.2.2.2.2.1]
        have h1 : sEq (sMul (sMul sa x) (sMul sb y)) (sMul (sMul sa sb) (sMul x y)) := by
          rw [hTerm]; cases sMul (sMul sa sb) (sMul x y) with | mk _ _ => rfl
        have hc := (sEq_ops_cta 1 _ _ _ _).2.2.2.1 h1 (ih ys); rw [<- (sEq_ops_cta 1 (sMul sa sb) (sMul x y) (vecDot xs ys) sZero).2.2.2.2.2.2.2.2] at hc; exact hc
  induction groups with
  | nil =>
    have h0 : sAbs (vecDot (vScSInt s1 v1) []) = 0 := by cases vScSInt s1 v1 with | nil => rfl | cons _ _ => rfl
    rw [h0]; exact And.intro (Nat.le_refl 0) (Nat.zero_le _)
  | cons gh rest ih =>
    cases gh with | mk sh Hh wh vh =>
      have ihR := ih hValid.2.2
      refine And.intro ?_ ?_
      · change sAbs (vecDot (vScSInt s1 v1) (vecAdd (vScSInt sh vh) (orthSum rest))) <= (H1 * Hh) * sAbs (vecDot v1 vh) + orthCross H1 v1 rest
        rw [(sAbs_pin_cta _ _).2.2.2.1 (hDotAdd (vScSInt s1 v1) (vScSInt sh vh) (orthSum rest))]
        have hHead : sAbs (vecDot (vScSInt s1 v1) (vScSInt sh vh)) <= (H1 * Hh) * sAbs (vecDot v1 vh) := by
          rw [(sAbs_pin_cta _ _).2.2.2.1 (hDotBilin s1 sh v1 vh), (sAbs_ops_cta 1 (sMul s1 sh) (vecDot v1 vh)).2.2.2, (sAbs_ops_cta 1 s1 sh).2.2.2]
          exact Nat.mul_le_mul_right (sAbs (vecDot v1 vh)) (Nat.le_trans (Nat.mul_le_mul_right (sAbs sh) hS1) ((nOrd_cta H1 (sAbs sh) Hh).2.2.1 hValid.1))
        exact Nat.le_trans (sAbs_ops_cta 1 _ _).1 (Nat.add_le_add hHead ihR.1)
      · have hProdW : vNormSq v1 * vNormSq vh <= (w1 * wh) * (w1 * wh) := by
          rw [<- (nShuf_cta w1 w1 wh wh).2.2.2.2]; exact Nat.le_trans (Nat.mul_le_mul_right (vNormSq vh) hW1) ((nOrd_cta (w1 * w1) (vNormSq vh) (wh * wh)).2.2.1 hValid.2.1)
        have hDotW : sAbs (vecDot v1 vh) <= w1 * wh := (nSqMono_cta _ (w1 * wh)).1.mpr (Nat.le_trans (vec_cs_tri_cta w1 wh v1 vh).1 hProdW)
        have hTermLe : (H1 * Hh) * sAbs (vecDot v1 vh) <= (H1 * w1) * (Hh * wh) := by rw [<- (nShuf_cta H1 Hh w1 wh).2.2.2.2]; exact (nOrd_cta (H1 * Hh) _ (w1 * wh)).2.2.1 hDotW
        change (H1 * Hh) * sAbs (vecDot v1 vh) + orthCross H1 v1 rest <= (H1 * w1) * (Hh * wh + orthTriRad rest); rw [Nat.left_distrib (H1 * w1) (Hh * wh) (orthTriRad rest)]; exact Nat.add_le_add hTermLe ihR.2
#print axioms QForgeW142_1R4.orth_dot_and_cross_upper_bounds_cta
theorem pairwise_gram_orthogonal_radius_bound_cta (groups : List OrthGroup) (hValid : ValidOrthGroups groups) : vNormSq (orthSum groups) <= orthGramSq groups /\ orthGramSq groups <= orthTriRad groups * orthTriRad groups := by
  induction groups with
  | nil => exact And.intro (Nat.le_refl 0) (Nat.le_refl 0)
  | cons g1 rest ih =>
    cases g1 with | mk s1 H1 w1 v1 =>
      have ihR := ih hValid.2.2; have hCr := orth_dot_and_cross_upper_bounds_cta s1 H1 w1 v1 rest hValid.1 hValid.2.1 hValid.2.2
      refine And.intro ?_ ?_
      · have h1 : vNormSq (vScSInt s1 v1) <= (H1 * H1) * vNormSq v1 := by
          rw [(vec_ops_cta 1 s1 v1 [] 0).2.2.2.2.2.2.2.1]; exact Nat.mul_le_mul_right (vNormSq v1) ((nSqMono_cta (sAbs s1) H1).1.mp hValid.1)
        exact Nat.le_trans (vec_ops_cta 1 s1 (vScSInt s1 v1) (orthSum rest) 0).2.2.2.2.2.2.2.2.2 (Nat.add_le_add (Nat.add_le_add h1 ihR.1) ((nOrd_cta 2 _ _).2.2.1 hCr.1))
      · have hDiag : (H1 * H1) * vNormSq v1 <= (H1 * w1) * (H1 * w1) := by
          rw [<- (nShuf_cta H1 H1 w1 w1).2.2.2.2]; exact (nOrd_cta (H1 * H1) _ (w1 * w1)).2.2.1 hValid.2.1
        change ((H1 * H1) * vNormSq v1 + orthGramSq rest) + 2 * orthCross H1 v1 rest <= (H1 * w1 + orthTriRad rest) * (H1 * w1 + orthTriRad rest); rw [(nSqAmgm_cta (H1 * w1) (orthTriRad rest)).1]; exact Nat.add_le_add (Nat.add_le_add hDiag ihR.2) ((nOrd_cta 2 _ _).2.2.1 hCr.2)
#print axioms QForgeW142_1R4.pairwise_gram_orthogonal_radius_bound_cta
theorem pairwise_gram_strict_orthogonal_separation_cta :
    let gs := [OrthGroup.mk (sFromNat 1) 1 1 [sFromNat 1, sZero], OrthGroup.mk (sFromNat 1) 1 1 [sZero, sFromNat 1]];
    ValidOrthGroups gs /\ orthGramSq gs = 2 /\ orthTriRad gs * orthTriRad gs = 4 /\
    orthGramSq gs < orthTriRad gs * orthTriRad gs := by
  refine And.intro ?_ (And.intro rfl (And.intro rfl (Nat.succ_le_succ (Nat.succ_le_succ (Nat.zero_le 1)))))
  exact And.intro (Nat.le_refl 1) (And.intro (Nat.le_refl 1) (And.intro (Nat.le_refl 1) (And.intro (Nat.le_refl 1) True.intro)))
#print axioms QForgeW142_1R4.pairwise_gram_strict_orthogonal_separation_cta
inductive DualGroupSpec where | mk : Nat -> Nat -> SInt -> SInt -> Nat -> Nat -> DualGroupSpec
def psiHomog (W : Nat) (T : SInt) : DualGroupSpec -> Nat
  | DualGroupSpec.mk H k a tau cEnd cR =>
      let lin := sAbs (sSub (sMul T a) (sScale W tau))
      natMax (H * lin + W * cEnd) (k * lin + W * cR)
def phiHomog (W : Nat) (T : SInt) : List DualGroupSpec -> Nat
  | [] => 0 | grp :: rest => psiHomog W T grp + phiHomog W T rest
theorem coupled_trapezoid_psi_barycentric_convexity_cta (alpha beta : Nat) (tL tR : SInt) (grp : DualGroupSpec) : psiHomog (alpha + beta) (sAdd (sScale alpha tL) (sScale beta tR)) grp <= alpha * psiHomog 1 tL grp + beta * psiHomog 1 tR grp := by
  cases grp with | mk H k a tau cEnd cR =>
    let T := sAdd (sScale alpha tL) (sScale beta tR)
    let linL := sAbs (sSub (sMul tL a) (sScale 1 tau))
    let linR := sAbs (sSub (sMul tR a) (sScale 1 tau))
    have hAffine : sEq (sSub (sMul T a) (sScale (alpha + beta) tau)) (sAdd (sScale alpha (sSub (sMul tL a) (sScale 1 tau))) (sScale beta (sSub (sMul tR a) (sScale 1 tau)))) := by
      cases tL with | mk pL nL => cases tR with | mk pR nR => cases a with | mk pa na => cases tau with | mk pt nt =>
        change (((alpha * pL + beta * pR) * pa + (alpha * nL + beta * nR) * na) + (alpha + beta) * nt) + ((alpha * ((pL * na + nL * pa) + 1 * pt)) + (beta * ((pR * na + nR * pa) + 1 * pt))) = ((alpha * ((pL * pa + nL * na) + 1 * nt)) + (beta * ((pR * pa + nR * na) + 1 * nt))) + (((alpha * pL + beta * pR) * na + (alpha * nL + beta * nR) * pa) + (alpha + beta) * pt)
        rw [Nat.one_mul pt, Nat.one_mul nt, Nat.right_distrib (alpha * pL) (beta * pR) pa, Nat.right_distrib (alpha * nL) (beta * nR) na, Nat.right_distrib (alpha * pL) (beta * pR) na, Nat.right_distrib (alpha * nL) (beta * nR) pa, Nat.right_distrib alpha beta nt, Nat.right_distrib alpha beta pt,
            Nat.mul_assoc alpha pL pa, Nat.mul_assoc beta pR pa, Nat.mul_assoc alpha nL na, Nat.mul_assoc beta nR na,
            Nat.mul_assoc alpha pL na, Nat.mul_assoc beta pR na, Nat.mul_assoc alpha nL pa, Nat.mul_assoc beta nR pa,
            Nat.left_distrib alpha (pL * na + nL * pa) pt, Nat.left_distrib alpha (pL * na) (nL * pa),
            Nat.left_distrib beta (pR * na + nR * pa) pt, Nat.left_distrib beta (pR * na) (nR * pa),
            Nat.left_distrib alpha (pL * pa + nL * na) nt, Nat.left_distrib alpha (pL * pa) (nL * na),
            Nat.left_distrib beta (pR * pa + nR * na) nt, Nat.left_distrib beta (pR * pa) (nR * na),
            (nShuf_cta (alpha * (pL * pa)) (beta * (pR * pa)) (alpha * (nL * na)) (beta * (nR * na))).2.2.2.1,
            (nShuf_cta (alpha * (pL * pa) + alpha * (nL * na)) (beta * (pR * pa) + beta * (nR * na)) (alpha * nt) (beta * nt)).2.2.2.1,
            (nShuf_cta (alpha * (pL * na)) (beta * (pR * na)) (alpha * (nL * pa)) (beta * (nR * pa))).2.2.2.1,
            (nShuf_cta (alpha * (pL * na) + alpha * (nL * pa)) (beta * (pR * na) + beta * (nR * pa)) (alpha * pt) (beta * pt)).2.2.2.1]
    have hLinLe : sAbs (sSub (sMul T a) (sScale (alpha + beta) tau)) <= alpha * linL + beta * linR := by rw [(sAbs_pin_cta _ _).2.2.2.1 hAffine, <- (sAbs_ops_cta alpha (sSub (sMul tL a) (sScale 1 tau)) sZero).2.2.1, <- (sAbs_ops_cta beta (sSub (sMul tR a) (sScale 1 tau)) sZero).2.2.1]; exact (sAbs_ops_cta 1 _ _).1
    have hBranch : ∀ (coef cst : Nat), coef * sAbs (sSub (sMul T a) (sScale (alpha + beta) tau)) + (alpha + beta) * cst <= alpha * (coef * linL + 1 * cst) + beta * (coef * linR + 1 * cst) := by
      intro coef cst; have h1 := Nat.add_le_add ((nOrd_cta coef _ _).2.2.1 hLinLe) (Nat.le_refl ((alpha + beta) * cst))
      rw [Nat.left_distrib coef (alpha * linL) (beta * linR), <- Nat.mul_assoc coef alpha linL, Nat.mul_comm coef alpha, Nat.mul_assoc alpha coef linL, <- Nat.mul_assoc coef beta linR, Nat.mul_comm coef beta, Nat.mul_assoc beta coef linR, Nat.right_distrib alpha beta cst, (nShuf_cta (alpha * (coef * linL)) (beta * (coef * linR)) (alpha * cst) (beta * cst)).2.2.2.1,
          <- Nat.left_distrib alpha (coef * linL) cst, <- Nat.left_distrib beta (coef * linR) cst] at h1
      rw [Nat.one_mul cst]; exact h1
    let psiL := psiHomog 1 tL (DualGroupSpec.mk H k a tau cEnd cR)
    let psiR := psiHomog 1 tR (DualGroupSpec.mk H k a tau cEnd cR)
    exact (nMinMax_cta _ _ (alpha * psiL + beta * psiR)).2.2.2 (Nat.le_trans (hBranch H cEnd) (Nat.add_le_add ((nOrd_cta alpha _ psiL).2.2.1 (nMinMax_cta (H * linL + 1 * cEnd) (k * linL + 1 * cR) 0).2.1) ((nOrd_cta beta _ psiR).2.2.1 (nMinMax_cta (H * linR + 1 * cEnd) (k * linR + 1 * cR) 0).2.1)))
      (Nat.le_trans (hBranch k cR) (Nat.add_le_add ((nOrd_cta alpha _ psiL).2.2.1 (nMinMax_cta (H * linL + 1 * cEnd) (k * linL + 1 * cR) 0).2.2.1) ((nOrd_cta beta _ psiR).2.2.1 (nMinMax_cta (H * linR + 1 * cEnd) (k * linR + 1 * cR) 0).2.2.1)))
#print axioms QForgeW142_1R4.coupled_trapezoid_psi_barycentric_convexity_cta
theorem multigroup_exact_theta_convex_chord_upper_bound_cta (alpha beta phiLHi phiRHi : Nat) (tL tR : SInt) (groups : List DualGroupSpec) (hLHi : phiHomog 1 tL groups <= phiLHi) (hRHi : phiHomog 1 tR groups <= phiRHi) : phiHomog (alpha + beta) (sAdd (sScale alpha tL) (sScale beta tR)) groups <= alpha * phiLHi + beta * phiRHi := by
  have hExact : ∀ (gs : List DualGroupSpec), phiHomog (alpha + beta) (sAdd (sScale alpha tL) (sScale beta tR)) gs <= alpha * phiHomog 1 tL gs + beta * phiHomog 1 tR gs := by
    intro gs; induction gs with
    | nil => exact Nat.zero_le _
    | cons grp rest ih =>
      have hSum := Nat.add_le_add (coupled_trapezoid_psi_barycentric_convexity_cta alpha beta tL tR grp) ih
      rw [(nShuf_cta (alpha * psiHomog 1 tL grp) (beta * psiHomog 1 tR grp) (alpha * phiHomog 1 tL rest) (beta * phiHomog 1 tR rest)).2.2.2.1, <- Nat.left_distrib alpha (psiHomog 1 tL grp) (phiHomog 1 tL rest), <- Nat.left_distrib beta (psiHomog 1 tR grp) (phiHomog 1 tR rest)] at hSum; exact hSum
  exact Nat.le_trans (hExact groups) (Nat.add_le_add ((nOrd_cta alpha _ phiLHi).2.2.1 hLHi) ((nOrd_cta beta _ phiRHi).2.2.1 hRHi))
#print axioms QForgeW142_1R4.multigroup_exact_theta_convex_chord_upper_bound_cta
theorem stationary_chord_plus_circle_2d_cauchy_bound_cta (m : SInt) (rPerp S : Nat) (theta1 theta2 : SInt) (hCircle : sAbs theta1 * sAbs theta1 + sAbs theta2 * sAbs theta2 <= S * S) :
    let val := sAdd (sMul m theta1) (sMul (sFromNat rPerp) theta2);
    sAbs val * sAbs val <= (sAbs m * sAbs m + rPerp * rPerp) * (S * S) := by
  let u := [m, sFromNat rPerp]
  let v := [theta1, theta2]
  have hCS := (vec_cs_tri_cta 0 0 u v).1
  have hAbsR : sAbs (sFromNat rPerp) = rPerp := by cases rPerp with | zero => rfl | succ _ => rfl
  have hU : vNormSq u = sAbs m * sAbs m + rPerp * rPerp := by change sAbs m * sAbs m + (sAbs (sFromNat rPerp) * sAbs (sFromNat rPerp) + 0) = sAbs m * sAbs m + rPerp * rPerp; rw [hAbsR]
  have hDotEq : sEq (vecDot u v) (sAdd (sMul m theta1) (sMul (sFromNat rPerp) theta2)) := by
    cases sAdd (sMul m theta1) (sMul (sFromNat rPerp) theta2) with | mk _ _ => rfl
  rw [(sAbs_pin_cta _ _).2.2.2.1 hDotEq, hU] at hCS; exact Nat.le_trans hCS ((nOrd_cta (sAbs m * sAbs m + rPerp * rPerp) (vNormSq v) (S * S)).2.2.1 hCircle)
#print axioms QForgeW142_1R4.stationary_chord_plus_circle_2d_cauchy_bound_cta
theorem clamped_monotone_chord_endpoint_bound_cta (alpha beta yL yR : Nat) : alpha * yL + beta * yR <= (alpha + beta) * natMax yL yR := by
  rw [Nat.right_distrib alpha beta (natMax yL yR)]
  exact Nat.add_le_add ((nOrd_cta alpha yL _).2.2.1 (nMinMax_cta yL yR 0).2.1) ((nOrd_cta beta yR _).2.2.1 (nMinMax_cta yL yR 0).2.2.1)
#print axioms QForgeW142_1R4.clamped_monotone_chord_endpoint_bound_cta
theorem exact_theta_interior_knot_beats_global_secant_cta (S : Nat) (theta1 theta2 : SInt) (hCircle : sAbs theta1 * sAbs theta1 + sAbs theta2 * sAbs theta2 <= S * S) :
    let val := sAdd (sMul (sFromNat 12) theta1) (sMul (sFromNat 9) theta2);
    sAbs val <= 15 * S /\ 15 <= 20 /\ 20 < 12 + 9 := by
  have hSq := stationary_chord_plus_circle_2d_cauchy_bound_cta (sFromNat 12) 9 S theta1 theta2 hCircle
  have h225 : sAbs (sFromNat 12) * sAbs (sFromNat 12) + 9 * 9 = 15 * 15 := rfl
  rw [h225, (nShuf_cta 15 15 S S).2.2.2.2] at hSq
  exact And.intro ((nSqMono_cta _ (15 * S)).1.mpr hSq) (And.intro (Nat.le_add_right 15 5) (Nat.succ_le_succ (Nat.le_refl 20)))
#print axioms QForgeW142_1R4.exact_theta_interior_knot_beats_global_secant_cta
-- Section 4 (Pillar III): Integer Apollonius Discriminant Identity, Scale Invariance & Soundness
def apolloniusDiscriminant (X Y W : Nat) : Prop := X + Y <= W /\ 4 * (X * Y) <= (W - (X + Y)) * (W - (X + Y))
theorem apollonius_four_term_scalar_completion_identity_cta (p q kappa : Nat) (n w : SInt) (hPyth : kappa + p * p = q * q) :
    let qq := q * q; let pp := p * p;
    sAbs (sSub (sScale kappa n) (sScale qq w)) * sAbs (sSub (sScale kappa n) (sScale qq w)) + (kappa * pp) * (sAbs n * sAbs n) =
    (kappa * qq) * (sAbs (sSub n w) * sAbs (sSub n w)) + (pp * qq) * (sAbs w * sAbs w) := by
  have hDiffLaw : ∀ (u v : SInt), sAbs (sSub u v) * sAbs (sSub u v) + 2 * sPosPart (sMul u v) = (sAbs u * sAbs u + sAbs v * sAbs v) + 2 * sNegPart (sMul u v) := by
    intro u v; have hEq := (sAbs_sq_cta 0 0 u (sNeg v)).2; have hNegV := (sAbs_pin_cta v sZero).2.2.1
    cases u with | mk pu nu => cases v with | mk pv nv =>
      change sAbs (sSub (SInt.mk pu nu) (SInt.mk pv nv)) * sAbs (sSub (SInt.mk pu nu) (SInt.mk pv nv)) + (0 + 2 * (pu * pv + nu * nv)) = ((sAbs (SInt.mk pu nu) * sAbs (SInt.mk pu nu) + sAbs (sNeg (SInt.mk pv nv)) * sAbs (sNeg (SInt.mk pv nv))) + 2 * (pu * nv + nu * pv)) + 0 at hEq
      rw [(nZero_cta (2 * (pu * pv + nu * nv))).1, hNegV] at hEq; exact hEq
  let qq := q * q
  let pp := p * p
  let P := sPosPart (sMul n w)
  let M := sNegPart (sMul n w)
  let A := sAbs n * sAbs n
  let B := sAbs w * sAbs w
  let D1 := sAbs (sSub n w) * sAbs (sSub n w)
  let D2 := sAbs (sSub (sScale kappa n) (sScale qq w)) * sAbs (sSub (sScale kappa n) (sScale qq w))
  have hScaleMul : sPosPart (sMul (sScale kappa n) (sScale qq w)) = (kappa * qq) * P /\ sNegPart (sMul (sScale kappa n) (sScale qq w)) = (kappa * qq) * M := by
    cases n with | mk pn nn => cases w with | mk pw nw =>
      have hF : ∀ (x1 x2 y1 y2 : Nat), (kappa * x1) * (qq * y1) + (kappa * x2) * (qq * y2) = (kappa * qq) * (x1 * y1 + x2 * y2) := by intro x1 x2 y1 y2; rw [(nShuf_cta kappa x1 qq y1).2.2.2.2, (nShuf_cta kappa x2 qq y2).2.2.2.2, <- Nat.left_distrib (kappa * qq) (x1 * y1) (x2 * y2)]
      exact And.intro (hF pn nn pw nw) (hF pn nn nw pw)
  have h2 : D2 + 2 * ((kappa * qq) * P) = ((kappa * kappa) * A + (qq * qq) * B) + 2 * ((kappa * qq) * M) := by
    have hd := hDiffLaw (sScale kappa n) (sScale qq w); rw [hScaleMul.1, hScaleMul.2, (sAbs_ops_cta kappa n sZero).2.2.1, (sAbs_ops_cta qq w sZero).2.2.1, (nShuf_cta kappa (sAbs n) kappa (sAbs n)).2.2.2.2, (nShuf_cta qq (sAbs w) qq (sAbs w)).2.2.2.2] at hd; exact hd
  have h1Scaled : (kappa * qq) * D1 + 2 * ((kappa * qq) * P) = ((kappa * qq) * A + (kappa * qq) * B) + 2 * ((kappa * qq) * M) := by
    have hm := congrArg (fun t => (kappa * qq) * t) (hDiffLaw n w)
    have hTwo : ∀ (z : Nat), (kappa * qq) * (2 * z) = 2 * ((kappa * qq) * z) := by intro z; rw [<- Nat.mul_assoc (kappa * qq) 2 z, Nat.mul_comm (kappa * qq) 2, Nat.mul_assoc 2 (kappa * qq) z]
    rw [Nat.left_distrib (kappa * qq) D1 (2 * P), Nat.left_distrib (kappa * qq) (A + B) (2 * M), Nat.left_distrib (kappa * qq) A B, hTwo P, hTwo M] at hm; exact hm
  apply (nShuf_cta (D2 + (kappa * pp) * A) ((kappa * qq) * D1 + (pp * qq) * B) (2 * ((kappa * qq) * P)) 0).1
  rw [(nShuf_cta D2 ((kappa * pp) * A) (2 * ((kappa * qq) * P)) 0).2.2.1, h2, (nShuf_cta ((kappa * qq) * D1) ((pp * qq) * B) (2 * ((kappa * qq) * P)) 0).2.2.1, h1Scaled, (nShuf_cta ((kappa * kappa) * A + (qq * qq) * B) (2 * ((kappa * qq) * M)) ((kappa * pp) * A) 0).2.2.1, (nShuf_cta ((kappa * qq) * A + (kappa * qq) * B) (2 * ((kappa * qq) * M)) ((pp * qq) * B) 0).2.2.1,
      (nShuf_cta ((kappa * kappa) * A) ((qq * qq) * B) ((kappa * pp) * A) 0).2.2.1,
      <- Nat.right_distrib (kappa * kappa) (kappa * pp) A, <- Nat.left_distrib kappa kappa pp, hPyth,
      Nat.add_assoc ((kappa * qq) * A) ((kappa * qq) * B) ((pp * qq) * B),
      <- Nat.right_distrib (kappa * qq) (pp * qq) B, <- Nat.right_distrib kappa pp qq, hPyth]
#print axioms QForgeW142_1R4.apollonius_four_term_scalar_completion_identity_cta
theorem apollonius_vector_norm_identity_and_iff_cta (p q kappa D : Nat) (N z : List SInt) (hPyth : kappa + p * p = q * q) :
    let qq := q * q; let pp := p * p; let Dz := vScNat D z;
    vNormSq (vecSub (vScNat kappa N) (vScNat qq Dz)) + (kappa * pp) * vNormSq N = (kappa * qq) * vNormSq (vecSub N Dz) + (pp * qq) * vNormSq Dz /\
    (0 < kappa -> (qq * vNormSq (vecSub N Dz) <= pp * vNormSq N <-> vNormSq (vecSub (vScNat kappa N) (vScNat qq Dz)) <= ((p * q * D) * (p * q * D)) * vNormSq z)) := by
  let qq := q * q
  let pp := p * p
  have hVecId : ∀ (u v : List SInt), vNormSq (vecSub (vScNat kappa u) (vScNat qq v)) + (kappa * pp) * vNormSq u = (kappa * qq) * vNormSq (vecSub u v) + (pp * qq) * vNormSq v := by
    intro u; induction u with
    | nil =>
      intro v; change vNormSq (vecNeg (vScNat qq v)) + (kappa * pp) * 0 = (kappa * qq) * vNormSq (vecNeg v) + (pp * qq) * vNormSq v
      rw [(vec_ops_cta 1 sZero (vScNat qq v) [] 0).2.2.2.2.2.1, (vec_ops_cta qq sZero v [] 0).2.2.2.2.2.2.1, (vec_ops_cta 1 sZero v [] 0).2.2.2.2.2.1, <- Nat.right_distrib (kappa * qq) (pp * qq) (vNormSq v), <- Nat.right_distrib kappa pp qq, hPyth]
    | cons x xs ih =>
      intro v; cases v with
      | nil =>
        have hSubNil : ∀ (w : List SInt), vecSub w [] = w := by intro w; cases w with | nil => rfl | cons _ _ => rfl
        change vNormSq (vecSub (vScNat kappa (x :: xs)) []) + (kappa * pp) * vNormSq (x :: xs) = (kappa * qq) * vNormSq (vecSub (x :: xs) []) + (pp * qq) * 0
        rw [hSubNil (vScNat kappa (x :: xs)), hSubNil (x :: xs), (vec_ops_cta kappa sZero (x :: xs) [] 0).2.2.2.2.2.2.1, <- Nat.right_distrib (kappa * kappa) (kappa * pp) (vNormSq (x :: xs)), <- Nat.left_distrib kappa kappa pp, hPyth]
      | cons y ys =>
        change (sAbs (sSub (sScale kappa x) (sScale qq y)) * sAbs (sSub (sScale kappa x) (sScale qq y)) + vNormSq (vecSub (vScNat kappa xs) (vScNat qq ys))) + (kappa * pp) * (sAbs x * sAbs x + vNormSq xs) = (kappa * qq) * (sAbs (sSub x y) * sAbs (sSub x y) + vNormSq (vecSub xs ys)) + (pp * qq) * (sAbs y * sAbs y + vNormSq ys)
        rw [Nat.left_distrib (kappa * pp) (sAbs x * sAbs x) (vNormSq xs), Nat.left_distrib (kappa * qq) (sAbs (sSub x y) * sAbs (sSub x y)) (vNormSq (vecSub xs ys)), Nat.left_distrib (pp * qq) (sAbs y * sAbs y) (vNormSq ys), (nShuf_cta _ _ ((kappa * pp) * (sAbs x * sAbs x)) ((kappa * pp) * vNormSq xs)).2.2.2.1, apollonius_four_term_scalar_completion_identity_cta p q kappa x y hPyth, ih ys,
            (nShuf_cta _ _ ((pp * qq) * (sAbs y * sAbs y)) ((pp * qq) * vNormSq ys)).2.2.2.1]
  let Dz := vScNat D z
  have hId := hVecId N Dz
  refine And.intro hId ?_; intro hKPos
  have hDzNorm : (pp * qq) * vNormSq Dz = ((p * q * D) * (p * q * D)) * vNormSq z := by rw [(vec_ops_cta D sZero z [] 0).2.2.2.2.2.2.1, <- Nat.mul_assoc (pp * qq) (D * D) (vNormSq z), (nShuf_cta p p q q).2.2.2.2, (nShuf_cta (p * q) (p * q) D D).2.2.2.2]
  refine Iff.intro ?_ ?_
  · intro hLe
    have hm := (nOrd_cta kappa (qq * vNormSq (vecSub N Dz)) (pp * vNormSq N)).2.2.1 hLe; rw [<- Nat.mul_assoc kappa qq _, <- Nat.mul_assoc kappa pp _] at hm; have h2 := Nat.add_le_add hm (Nat.le_refl ((pp * qq) * vNormSq Dz)); rw [<- hId, Nat.add_comm ((kappa * pp) * vNormSq N) ((pp * qq) * vNormSq Dz)] at h2
    rw [<- hDzNorm]; exact (nShuf_cta _ ((pp * qq) * vNormSq Dz) ((kappa * pp) * vNormSq N) 0).2.1 h2
  · intro hLe
  rw [<- hDzNorm] at hLe
    have h1 := Nat.add_le_add hLe (Nat.le_refl ((kappa * pp) * vNormSq N)); rw [hId, Nat.add_comm ((pp * qq) * vNormSq Dz) ((kappa * pp) * vNormSq N)] at h1; have h2 := (nShuf_cta _ _ ((pp * qq) * vNormSq Dz) 0).2.1 h1; rw [Nat.mul_assoc kappa qq _, Nat.mul_assoc kappa pp _] at h2
    exact (nOrd_cta kappa _ _).2.2.2.2 hKPos h2
#print axioms QForgeW142_1R4.apollonius_vector_norm_identity_and_iff_cta
theorem apollonius_one_tenth_100_99_10_iff_cta (D : Nat) (N z : List SInt) : 100 * vNormSq (vecSub N (vScNat D z)) <= vNormSq N <-> vNormSq (vecSub (vScNat 99 N) (vScNat 100 (vScNat D z))) <= ((10 * D) * (10 * D)) * vNormSq z := by
  have hMain := (apollonius_vector_norm_identity_and_iff_cta 1 10 99 D N z rfl).2 (Nat.zero_lt_succ 98); have h100 : 10 * 10 = 100 := rfl; rw [h100, Nat.one_mul (vNormSq N), Nat.one_mul 10] at hMain; exact hMain
#print axioms QForgeW142_1R4.apollonius_one_tenth_100_99_10_iff_cta
theorem apollonius_discriminant_surd_iff_cta (x y w : Nat) : x + y <= w <-> apolloniusDiscriminant (x * x) (y * y) (w * w) := by
  have hFourSq : (2 * (x * y)) * (2 * (x * y)) = 4 * ((x * x) * (y * y)) := by rw [(nShuf_cta 2 (x * y) 2 (x * y)).2.2.2.2, (nShuf_cta x y x y).2.2.2.2]
  refine Iff.intro ?_ ?_
  · intro hLe
    have h1 : (x * x + y * y) + 2 * (x * y) <= w * w := by rw [<- (nSqAmgm_cta x y).1]; exact (nSqMono_cta (x + y) w).1.mp hLe
    have hXYLe : x * x + y * y <= w * w := Nat.le_trans (Nat.le_add_right _ (2 * (x * y))) h1
    have hSubLe : 2 * (x * y) <= w * w - (x * x + y * y) := by apply (nShuf_cta (2 * (x * y)) (w * w - (x * x + y * y)) (x * x + y * y) 0).2.1; rw [Nat.add_comm (2 * (x * y)) (x * x + y * y), Nat.add_comm (w * w - (x * x + y * y)) (x * x + y * y), Nat.add_sub_of_le hXYLe]; exact h1
    have hDisc := (nSqMono_cta (2 * (x * y)) (w * w - (x * x + y * y))).1.mp hSubLe; rw [hFourSq] at hDisc; exact And.intro hXYLe hDisc
  · intro hAp
  have hDisc := hAp.2
  rw [<- hFourSq] at hDisc
    have hSubLe := (nSqMono_cta (2 * (x * y)) (w * w - (x * x + y * y))).1.mpr hDisc
    have hSumLe : (x + y) * (x + y) <= w * w := by rw [(nSqAmgm_cta x y).1]; have h2 := Nat.add_le_add_left hSubLe (x * x + y * y); rw [Nat.add_sub_of_le hAp.1] at h2; exact h2
    exact (nSqMono_cta (x + y) w).1.mpr hSumLe
#print axioms QForgeW142_1R4.apollonius_discriminant_surd_iff_cta
theorem apollonius_discriminant_outward_monotone_cta (X XHi Y YHi WLo W : Nat) (hX : X <= XHi) (hY : Y <= YHi) (hW : WLo <= W) (hCert : apolloniusDiscriminant XHi YHi WLo) : apolloniusDiscriminant X Y W := by
  have hXY : X + Y <= XHi + YHi := Nat.add_le_add hX hY; have hSum : X + Y <= W := Nat.le_trans hXY (Nat.le_trans hCert.1 hW)
  have hGapLe : WLo - (XHi + YHi) <= W - (X + Y) := by
    apply (nShuf_cta (WLo - (XHi + YHi)) (W - (X + Y)) (X + Y) 0).2.1; have h1 := Nat.add_le_add_left hXY (WLo - (XHi + YHi)); rw [Nat.add_comm (WLo - (XHi + YHi)) (XHi + YHi), Nat.add_sub_of_le hCert.1] at h1; rw [Nat.add_comm (W - (X + Y)) (X + Y), Nat.add_sub_of_le hSum, Nat.add_comm (WLo - (XHi + YHi)) (X + Y)]
    exact Nat.le_trans h1 hW
  have hProdLe : 4 * (X * Y) <= 4 * (XHi * YHi) := (nOrd_cta 4 (X * Y) (XHi * YHi)).2.2.1 (Nat.le_trans (Nat.mul_le_mul_right Y hX) ((nOrd_cta XHi Y YHi).2.2.1 hY))
  exact And.intro hSum (Nat.le_trans hProdLe (Nat.le_trans hCert.2 ((nSqMono_cta _ _).1.mp hGapLe)))
#print axioms QForgeW142_1R4.apollonius_discriminant_outward_monotone_cta
theorem apollonius_discriminant_general_ball_soundness_cta (p q kappa D r XHi YHi WLo : Nat) (m f z : List SInt) (hPyth : kappa + p * p = q * q) (hKPos : 0 < kappa) (hBall : vNormSq f <= r * r) (hXHi : vNormSq (vecSub (vScNat kappa m) (vScNat (q * q) (vScNat D z))) <= XHi) (hYHi : (kappa * r) * (kappa * r) <= YHi) (hWLo : WLo <= ((p * q * D) * (p * q * D)) * vNormSq z)
    (hCert : apolloniusDiscriminant XHi YHi WLo) :
    (q * q) * vNormSq (vecSub (vecAdd m f) (vScNat D z)) <= (p * p) * vNormSq (vecAdd m f) := by
  let qq := q * q
  let Dz := vScNat D z
  let u := vecSub (vScNat kappa m) (vScNat qq Dz)
  let v := vScNat kappa f
  let X := vNormSq u
  let Y := vNormSq v
  let W := ((p * q * D) * (p * q * D)) * vNormSq z
  have hYBound : Y <= YHi := by
    have h1 : Y <= (kappa * r) * (kappa * r) := by change vNormSq (vScNat kappa f) <= (kappa * r) * (kappa * r); rw [(vec_ops_cta kappa sZero f [] 0).2.2.2.2.2.2.1, <- (nShuf_cta kappa kappa r r).2.2.2.2]; exact (nOrd_cta (kappa * kappa) (vNormSq f) (r * r)).2.2.1 hBall
    exact Nat.le_trans h1 hYHi
  have hApExact := apollonius_discriminant_outward_monotone_cta X XHi Y YHi WLo W hXHi hYBound hWLo hCert
  have hFourDot : (2 * sAbs (vecDot u v)) * (2 * sAbs (vecDot u v)) <= 4 * (X * Y) := by rw [(nShuf_cta 2 (sAbs (vecDot u v)) 2 (sAbs (vecDot u v))).2.2.2.2]; exact (nOrd_cta 4 _ (X * Y)).2.2.1 (vec_cs_tri_cta 0 0 u v).1
  have hTwoDot : 2 * sAbs (vecDot u v) <= W - (X + Y) := (nSqMono_cta (2 * sAbs (vecDot u v)) (W - (X + Y))).1.mpr (Nat.le_trans hFourDot hApExact.2)
  have hUVNorm : vNormSq (vecAdd u v) <= W := by have h1 := Nat.le_trans (vec_ops_cta 1 sZero u v 0).2.2.2.2.2.2.2.2.2 (Nat.add_le_add_left hTwoDot (X + Y)); rw [Nat.add_sub_of_le hApExact.1] at h1; exact h1
  have hSplitVec : VecEq (vecSub (vScNat kappa (vecAdd m f)) (vScNat qq Dz)) (vecAdd u v) := by
    intro i
    have hL1 := (vec_ops_cta 1 sZero (vScNat kappa (vecAdd m f)) (vecNeg (vScNat qq Dz)) i).2.2.2.1
    rw [(vec_ops_cta kappa sZero (vecAdd m f) [] i).2.1, (vec_ops_cta 1 sZero (vScNat qq Dz) [] i).1, (vec_ops_cta qq sZero Dz [] i).2.1] at hL1
    have hScaleCongr : sEq (sScale kappa (vecGet (vecAdd m f) i)) (sAdd (sScale kappa (vecGet m i)) (sScale kappa (vecGet f i))) := by
      have hm := (vec_ops_cta 1 sZero m f i).2.2.2.1; rw [<- (sEq_ops_cta kappa (vecGet m i) (vecGet f i) sZero sZero).2.2.2.2.1]
      cases vecGet (vecAdd m f) i with | mk p1 n1 => cases sAdd (vecGet m i) (vecGet f i) with | mk p2 n2 =>
        change p1 + n2 = p2 + n1 at hm; change kappa * p1 + kappa * n2 = kappa * p2 + kappa * n1; rw [<- Nat.left_distrib kappa p1 n2, hm, Nat.left_distrib kappa p2 n1]
    have hL2 := (sEq_ops_cta 1 _ _ _ sZero).2.2.1 hL1 ((sEq_ops_cta 1 _ _ _ _).2.2.2.1 hScaleCongr ((sEq_ops_cta 1 (sNeg (sScale qq (vecGet Dz i))) sZero sZero sZero).1))
    have hR1 := (vec_ops_cta 1 sZero u v i).2.2.2.1; have hR2 := (vec_ops_cta 1 sZero (vScNat kappa m) (vecNeg (vScNat qq Dz)) i).2.2.2.1; rw [(vec_ops_cta kappa sZero m [] i).2.1, (vec_ops_cta 1 sZero (vScNat qq Dz) [] i).1, (vec_ops_cta qq sZero Dz [] i).2.1] at hR2; rw [(vec_ops_cta kappa sZero f [] i).2.1] at hR1
    have hR3 := (sEq_ops_cta 1 _ _ _ sZero).2.2.1 hR1 ((sEq_ops_cta 1 _ _ _ _).2.2.2.1 hR2 ((sEq_ops_cta 1 (sScale kappa (vecGet f i)) sZero sZero sZero).1))
    have hMid : sAdd (sAdd (sScale kappa (vecGet m i)) (sScale kappa (vecGet f i))) (sNeg (sScale qq (vecGet Dz i))) = sAdd (sAdd (sScale kappa (vecGet m i)) (sNeg (sScale qq (vecGet Dz i)))) (sScale kappa (vecGet f i)) := by
      cases sScale kappa (vecGet m i) with | mk p1 n1 => cases sScale kappa (vecGet f i) with | mk p2 n2 =>
      cases sNeg (sScale qq (vecGet Dz i)) with | mk p3 n3 =>
        change SInt.mk ((p1 + p2) + p3) ((n1 + n2) + n3) = SInt.mk ((p1 + p3) + p2) ((n1 + n3) + n2); rw [(nShuf_cta p1 p2 p3 0).2.2.1, (nShuf_cta n1 n2 n3 0).2.2.1]
    rw [hMid] at hL2; exact (sEq_ops_cta 1 _ _ _ sZero).2.2.1 hL2 ((sEq_ops_cta 1 _ _ sZero sZero).2.1 hR3)
  have hTarget : vNormSq (vecSub (vScNat kappa (vecAdd m f)) (vScNat qq Dz)) <= W := by rw [(vec_ops_cta 1 sZero _ (vecAdd u v) 0).2.2.2.2.1 hSplitVec]; exact hUVNorm
  exact ((apollonius_vector_norm_identity_and_iff_cta p q kappa D (vecAdd m f) z hPyth).2 hKPos).mpr hTarget
#print axioms QForgeW142_1R4.apollonius_discriminant_general_ball_soundness_cta
theorem apollonius_dynamic_bilinear_scale_invariance_cta (sD sV X Y W : Nat) (hsD : 0 < sD) (hsV : 0 < sV) :
    let s := sD * sV; let s2 := s * s;
    apolloniusDiscriminant (s2 * X) (s2 * Y) (s2 * W) <-> apolloniusDiscriminant X Y W := by
  let s := sD * sV
  let s2 := s * s
  have hsPos : 0 < s := (nOrd_cta sD 0 sV).2.2.2.1 hsD hsV; have hs2Pos : 0 < s2 := (nOrd_cta s 0 s).2.2.2.1 hsPos hsPos; have hs4Pos : 0 < s2 * s2 := (nOrd_cta s2 0 s2).2.2.2.1 hs2Pos hs2Pos
  have hSubDist : ∀ (a b : Nat), b <= a -> s2 * a - s2 * b = s2 * (a - b) := by
    intro a b hba
    have hEq : (s2 * a - s2 * b) + s2 * b = s2 * (a - b) + s2 * b := by rw [Nat.add_comm (s2 * a - s2 * b) (s2 * b), Nat.add_sub_of_le ((nOrd_cta s2 b a).2.2.1 hba), Nat.add_comm (s2 * (a - b)) (s2 * b), <- Nat.left_distrib s2 b (a - b), Nat.add_sub_of_le hba]
    exact (nShuf_cta (s2 * a - s2 * b) (s2 * (a - b)) (s2 * b) 0).1 hEq
  have hFourFactor : 4 * ((s2 * X) * (s2 * Y)) = (s2 * s2) * (4 * (X * Y)) := by rw [(nShuf_cta s2 X s2 Y).2.2.2.2, <- Nat.mul_assoc 4 (s2 * s2) (X * Y), Nat.mul_comm 4 (s2 * s2), Nat.mul_assoc (s2 * s2) 4 (X * Y)]
  refine Iff.intro ?_ ?_
  · intro hScaled
  have hSumS := hScaled.1
  have hDiscS := hScaled.2
    rw [<- Nat.left_distrib s2 X Y] at hSumS hDiscS; have hSum : X + Y <= W := (nOrd_cta s2 (X + Y) W).2.2.2.2 hs2Pos hSumS; rw [hSubDist W (X + Y) hSum, hFourFactor, (nShuf_cta s2 (W - (X + Y)) s2 (W - (X + Y))).2.2.2.2] at hDiscS; exact And.intro hSum ((nOrd_cta (s2 * s2) _ _).2.2.2.2 hs4Pos hDiscS)
  · intro hUn
    have hSumS : s2 * X + s2 * Y <= s2 * W := by rw [<- Nat.left_distrib s2 X Y]; exact (nOrd_cta s2 (X + Y) W).2.2.1 hUn.1
    have hDiscS : 4 * ((s2 * X) * (s2 * Y)) <= (s2 * W - (s2 * X + s2 * Y)) * (s2 * W - (s2 * X + s2 * Y)) := by rw [<- Nat.left_distrib s2 X Y, hSubDist W (X + Y) hUn.1, hFourFactor, (nShuf_cta s2 (W - (X + Y)) s2 (W - (X + Y))).2.2.2.2]; exact (nOrd_cta (s2 * s2) _ _).2.2.1 hUn.2
    exact And.intro hSumS hDiscS
#print axioms QForgeW142_1R4.apollonius_dynamic_bilinear_scale_invariance_cta
def bucketVectorSum : List (List SInt) -> List SInt | [] => [] | v :: vs => vecAdd v (bucketVectorSum vs)
def bucketNormSqSum : List (List SInt) -> Nat | [] => 0 | v :: vs => vNormSq v + bucketNormSqSum vs
theorem apollonius_pure_ball_z_star_rescue_and_bucket_variance_cta (f : List SInt) (vecs : List (List SInt)) :
    let m := [sFromNat 100, sZero]; let z0 := [sFromNat 100, sZero];
    let zStar := [sFromNat 99, sZero]; let fBad := [SInt.mk 0 10, sZero];
    (vNormSq fBad <= 10 * 10 /\ vNormSq (vecAdd m fBad) < 100 * vNormSq (vecSub (vecAdd m fBad) (vScNat 1 z0))) /\
    (vNormSq f <= 10 * 10 -> 100 * vNormSq (vecSub (vecAdd m f) (vScNat 1 zStar)) <= vNormSq (vecAdd m f)) /\
    vNormSq (bucketVectorSum vecs) <= vecs.length * bucketNormSqSum vecs := by
  refine And.intro ?_ (And.intro ?_ ?_)
  · refine And.intro (Nat.le_refl 100) ?_
    change (90 * 90) + 1 <= 100 * 100; exact Nat.succ_le_succ (Nat.le_add_right (90 * 90) (19 * 100 - 1))
  · intro hBall
    have hCert : apolloniusDiscriminant 0 ((99 * 10) * (99 * 10)) (((1 * 10 * 1) * (1 * 10 * 1)) * (99 * 99 + 0)) := And.intro (Nat.le_refl ((99 * 10) * (99 * 10))) (Nat.zero_le _)
    have hSound := apollonius_discriminant_general_ball_soundness_cta 1 10 99 1 10 0 ((99 * 10) * (99 * 10)) (((1 * 10 * 1) * (1 * 10 * 1)) * (99 * 99 + 0)) [sFromNat 100, sZero] f [sFromNat 99, sZero] rfl (Nat.zero_lt_succ 98) hBall (Nat.le_refl 0) (Nat.le_refl _) (Nat.le_refl _) hCert
    rw [Nat.one_mul (vNormSq (vecAdd [sFromNat 100, sZero] f))] at hSound; exact hSound
  · induction vecs with
    | nil => exact Nat.le_refl 0
    | cons v vs ih =>
      let k := vs.length
      let A := bucketVectorSum vs
      let C := bucketNormSqSum vs
      let V := vNormSq v
      have hTwoDot : 2 * sAbs (vecDot v A) <= k * V + C := by
        let L := 2 * sAbs (vecDot v A)
        have hLSq : L * L = 4 * (sAbs (vecDot v A) * sAbs (vecDot v A)) := (nShuf_cta 2 (sAbs (vecDot v A)) 2 (sAbs (vecDot v A))).2.2.2.2
        have hRearr : V * (k * C) = (k * V) * C := by rw [<- Nat.mul_assoc V k C, Nat.mul_comm V k]
        have h1 : L * L <= 4 * ((k * V) * C) := by rw [hLSq, <- hRearr]; exact (nOrd_cta 4 _ _).2.2.1 (Nat.le_trans (vec_cs_tri_cta 0 0 v A).1 ((nOrd_cta V (vNormSq A) (k * C)).2.2.1 ih))
        exact (nSqMono_cta L (k * V + C)).1.mpr (Nat.le_trans h1 (nSqAmgm_cta (k * V) C).2)
      have hMid : (V + vNormSq A) + 2 * sAbs (vecDot v A) <= (V + k * C) + (k * V + C) := Nat.add_le_add (Nat.add_le_add_left ih V) hTwoDot
      have hRhs : (V + k * C) + (k * V + C) = (k + 1) * (V + C) := by rw [Nat.add_comm k 1, Nat.right_distrib 1 k (V + C), Nat.one_mul (V + C), Nat.left_distrib k V C, (nShuf_cta V (k * C) (k * V) C).2.2.2.1, Nat.add_comm (k * C) C, (nShuf_cta V C (k * V) (k * C)).2.2.2.1]
      change vNormSq (vecAdd v A) <= (k + 1) * (V + C); rw [<- hRhs]; exact Nat.le_trans (vec_ops_cta 1 sZero v A 0).2.2.2.2.2.2.2.2.2 hMid
#print axioms QForgeW142_1R4.apollonius_pure_ball_z_star_rescue_and_bucket_variance_cta
end QForgeW142_1R4
