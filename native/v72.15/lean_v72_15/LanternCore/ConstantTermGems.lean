/-!
# LanternCore.ConstantTermGems — Constructive Apache-2.0 Gems Extracted from `constantterm/gln`

Provenance & Attribution:
  Adapted under Apache License 2.0 from `constantterm/gln`
  (commit `9924a353b78b2920c20fdf585ae0e302d6206451`, 2026-12-29):
    - `ForMathlib/Entropy/MethodOfTypes.lean`
    - `ForMathlib/Analysis/TensorPowerTrick.lean`
    - `GaussianModel/Foundations/PlanarCrossing/Defs.lean`
    - `GaussianModel/Foundations/CostComplexityMeasures/Defs.lean`
    - `ForMathlib/Probability/SmallCarry.lean`
    - `ForMathlib/Circuit/WitnessCounting.lean`

All 8 public flagship theorems below are strictly **Init-only** (zero Mathlib),
strictly **constructive** (ZERO `Classical.choice`, ZERO `sorry`, ZERO custom axioms,
ZERO `native_decide`, ZERO `opaque`/`unsafe`), and directly strengthen Project Lantern,
Q-Forge, and our Constellation Evidence Engine:
  1. `gln_method_of_types_perm_invariance`
  2. `gln_method_of_types_multinomial_bound`
  3. `gln_tensor_power_nat_elimination`
  4. `gln_crossing_tensor_square_capacity_bound`
  5. `gln_monotone_complexity_block_subadd`
  6. `gln_small_carry_hom_and_prod_subadd`
  7. `gln_witness_counting_injective_bijection`
  8. `gln_gems_constructive_witness` (ZERO axioms `[]`)
-/

namespace LanternConstantTermGems

-- ============================================================================
-- Section 1: Finite Sums, Products, Counts & Exact Bijection Invariance
--   (Pure Init constructive core for Method of Types & Witness Counting)
-- ============================================================================

def sumFinInt : (n : Nat) → (Fin n → Int) → Int
  | 0, _ => 0
  | n + 1, f => sumFinInt n (fun i => f i.castSucc) + f (Fin.last n)

def sumFinNat : (n : Nat) → (Fin n → Nat) → Nat
  | 0, _ => 0
  | n + 1, f => sumFinNat n (fun i => f i.castSucc) + f (Fin.last n)

def prodFinNat : (n : Nat) → (Fin n → Nat) → Nat
  | 0, _ => 1
  | n + 1, f => prodFinNat n (fun i => f i.castSucc) * f (Fin.last n)

def countFin : (n : Nat) → (Fin n → Bool) → Nat
  | 0, _ => 0
  | n + 1, p => countFin n (fun i => p i.castSucc) + (if p (Fin.last n) then 1 else 0)

def swapAt {n : Nat} (a b : Fin n) (i : Fin n) : Fin n :=
  if i = a then b else if i = b then a else i

private theorem swapAt_involutive {n : Nat} (a b i : Fin n) :
    swapAt a b (swapAt a b i) = i := by
  unfold swapAt
  by_cases h1 : i = a <;> by_cases h2 : i = b <;> by_cases h3 : a = b <;> simp_all

private theorem sumFinInt_congr {n : Nat} {f g : Fin n → Int}
    (h : ∀ i, f i = g i) : sumFinInt n f = sumFinInt n g := by
  induction n with
  | zero => rfl
  | succ n ih =>
    simp only [sumFinInt]
    rw [ih (fun i => h i.castSucc), h (Fin.last n)]

private theorem sumFinNat_congr {n : Nat} {f g : Fin n → Nat}
    (h : ∀ i, f i = g i) : sumFinNat n f = sumFinNat n g := by
  induction n with
  | zero => rfl
  | succ n ih =>
    simp only [sumFinNat]
    rw [ih (fun i => h i.castSucc), h (Fin.last n)]

private theorem prodFinNat_congr {n : Nat} {f g : Fin n → Nat}
    (h : ∀ i, f i = g i) : prodFinNat n f = prodFinNat n g := by
  induction n with
  | zero => rfl
  | succ n ih =>
    simp only [prodFinNat]
    rw [ih (fun i => h i.castSucc), h (Fin.last n)]

private theorem countFin_congr {n : Nat} {p q : Fin n → Bool}
    (h : ∀ i, p i = q i) : countFin n p = countFin n q := by
  induction n with
  | zero => rfl
  | succ n ih =>
    simp only [countFin]
    rw [ih (fun i => h i.castSucc), h (Fin.last n)]

private theorem countFin_eq_sumFinNat {n : Nat} (p : Fin n → Bool) :
    countFin n p = sumFinNat n (fun i => if p i then 1 else 0) := by
  induction n with
  | zero => rfl
  | succ n ih =>
    simp only [countFin, sumFinNat, ih]

private theorem sumFinInt_update {n : Nat} (f : Fin n → Int) (k : Fin n) (v : Int) :
    sumFinInt n (fun i => if i = k then v else f i) + f k = sumFinInt n f + v := by
  induction n with
  | zero => exact Fin.elim0 k
  | succ n ih =>
    simp only [sumFinInt]
    by_cases hk : k = Fin.last n
    · subst hk
      have hsub :
          sumFinInt n (fun i : Fin n => if i.castSucc = Fin.last n then v else f i.castSucc) =
          sumFinInt n (fun i : Fin n => f i.castSucc) := by
        apply sumFinInt_congr
        intro i
        have hne : i.castSucc ≠ Fin.last n := by
          intro heq
          have hv := congrArg Fin.val heq
          simp [Fin.castSucc, Fin.last] at hv
          omega
        simp [hne]
      rw [hsub]
      simp only [↓reduceIte]
      omega
    · have hklt : k.val < n := by
        have hlt := k.isLt
        have hne : k.val ≠ n := by
          intro hv
          apply hk
          exact Fin.ext hv
        omega
      let k' : Fin n := ⟨k.val, hklt⟩
      have hk_eq : k'.castSucc = k := Fin.ext rfl
      have hne_last : Fin.last n ≠ k := fun h => hk h.symm
      simp only [hne_last, ↓reduceIte]
      have hsub :
          sumFinInt n (fun i : Fin n => if i.castSucc = k then v else f i.castSucc) =
          sumFinInt n (fun i : Fin n => if i = k' then v else f i.castSucc) := by
        apply sumFinInt_congr
        intro i
        by_cases hi : i = k'
        · subst hi; simp [hk_eq]
        · have hne2 : i.castSucc ≠ k := by
            intro h2
            apply hi
            exact Fin.ext (by simpa [k'] using congrArg Fin.val h2)
          simp [hi, hne2]
      rw [hsub]
      have hrec := ih (fun i => f i.castSucc) k'
      have hfk : f k'.castSucc = f k := by rw [hk_eq]
      rw [hfk] at hrec
      omega

private theorem sumFinNat_update {n : Nat} (f : Fin n → Nat) (k : Fin n) (v : Nat) :
    sumFinNat n (fun i => if i = k then v else f i) + f k = sumFinNat n f + v := by
  induction n with
  | zero => exact Fin.elim0 k
  | succ n ih =>
    simp only [sumFinNat]
    by_cases hk : k = Fin.last n
    · subst hk
      have hsub :
          sumFinNat n (fun i : Fin n => if i.castSucc = Fin.last n then v else f i.castSucc) =
          sumFinNat n (fun i : Fin n => f i.castSucc) := by
        apply sumFinNat_congr
        intro i
        have hne : i.castSucc ≠ Fin.last n := by
          intro heq
          have hv := congrArg Fin.val heq
          simp [Fin.castSucc, Fin.last] at hv
          omega
        simp [hne]
      rw [hsub]
      simp only [↓reduceIte]
      omega
    · have hklt : k.val < n := by
        have hlt := k.isLt
        have hne : k.val ≠ n := by
          intro hv
          apply hk
          exact Fin.ext hv
        omega
      let k' : Fin n := ⟨k.val, hklt⟩
      have hk_eq : k'.castSucc = k := Fin.ext rfl
      have hne_last : Fin.last n ≠ k := fun h => hk h.symm
      simp only [hne_last, ↓reduceIte]
      have hsub :
          sumFinNat n (fun i : Fin n => if i.castSucc = k then v else f i.castSucc) =
          sumFinNat n (fun i : Fin n => if i = k' then v else f i.castSucc) := by
        apply sumFinNat_congr
        intro i
        by_cases hi : i = k'
        · subst hi; simp [hk_eq]
        · have hne2 : i.castSucc ≠ k := by
            intro h2
            apply hi
            exact Fin.ext (by simpa [k'] using congrArg Fin.val h2)
          simp [hi, hne2]
      rw [hsub]
      have hrec := ih (fun i => f i.castSucc) k'
      have hfk : f k'.castSucc = f k := by rw [hk_eq]
      rw [hfk] at hrec
      omega

private theorem prodFinNat_update_mul {n : Nat} (f : Fin n → Nat) (k : Fin n) (v : Nat) :
    prodFinNat n (fun i => if i = k then v else f i) * f k = prodFinNat n f * v := by
  induction n with
  | zero => exact Fin.elim0 k
  | succ n ih =>
    simp only [prodFinNat]
    by_cases hk : k = Fin.last n
    · subst hk
      have hsub :
          prodFinNat n (fun i : Fin n => if i.castSucc = Fin.last n then v else f i.castSucc) =
          prodFinNat n (fun i : Fin n => f i.castSucc) := by
        apply prodFinNat_congr
        intro i
        have hne : i.castSucc ≠ Fin.last n := by
          intro heq
          have hv := congrArg Fin.val heq
          simp [Fin.castSucc, Fin.last] at hv
          omega
        simp [hne]
      rw [hsub]
      simp only [↓reduceIte]
      rw [Nat.mul_assoc, Nat.mul_comm v (f (Fin.last n)), ← Nat.mul_assoc]
    · have hklt : k.val < n := by
        have hlt := k.isLt
        have hne : k.val ≠ n := by
          intro hv
          apply hk
          exact Fin.ext hv
        omega
      let k' : Fin n := ⟨k.val, hklt⟩
      have hk_eq : k'.castSucc = k := Fin.ext rfl
      have hne_last : Fin.last n ≠ k := fun h => hk h.symm
      simp only [hne_last, ↓reduceIte]
      have hsub :
          prodFinNat n (fun i : Fin n => if i.castSucc = k then v else f i.castSucc) =
          prodFinNat n (fun i : Fin n => if i = k' then v else f i.castSucc) := by
        apply prodFinNat_congr
        intro i
        by_cases hi : i = k'
        · subst hi; simp [hk_eq]
        · have hne2 : i.castSucc ≠ k := by
            intro h2
            apply hi
            exact Fin.ext (by simpa [k'] using congrArg Fin.val h2)
          simp [hi, hne2]
      rw [hsub]
      have hrec := ih (fun i => f i.castSucc) k'
      have hfk : f k'.castSucc = f k := by rw [hk_eq]
      rw [hfk] at hrec
      calc
        prodFinNat n (fun i => if i = k' then v else f i.castSucc) * f (Fin.last n) * f k
            = (prodFinNat n (fun i => if i = k' then v else f i.castSucc) * f k) * f (Fin.last n) := by
              rw [Nat.mul_assoc, Nat.mul_comm (f (Fin.last n)) (f k), ← Nat.mul_assoc]
        _ = (prodFinNat n (fun i => f i.castSucc) * v) * f (Fin.last n) := by rw [hrec]
        _ = prodFinNat n (fun i => f i.castSucc) * f (Fin.last n) * v := by
              rw [Nat.mul_assoc, Nat.mul_comm v (f (Fin.last n)), ← Nat.mul_assoc]

private theorem sumFinInt_swapLast {n : Nat} (f : Fin (n + 1) → Int) (a : Fin (n + 1)) :
    sumFinInt (n + 1) (fun i => f (swapAt a (Fin.last n) i)) = sumFinInt (n + 1) f := by
  by_cases ha : a = Fin.last n
  · subst ha
    apply sumFinInt_congr
    intro i
    unfold swapAt
    by_cases h : i = Fin.last n <;> simp [h]
  · have halt : a.val < n := by
      have hlt := a.isLt
      have hne : a.val ≠ n := fun hv => ha (Fin.ext hv)
      omega
    let a' : Fin n := ⟨a.val, halt⟩
    have ha_eq : a'.castSucc = a := Fin.ext rfl
    simp only [sumFinInt]
    have hlast : swapAt a (Fin.last n) (Fin.last n) = a := by
      unfold swapAt
      have hne : Fin.last n ≠ a := fun h => ha h.symm
      simp [hne]
    rw [hlast]
    have hsub :
        sumFinInt n (fun i : Fin n => f (swapAt a (Fin.last n) i.castSucc)) =
        sumFinInt n (fun i : Fin n => if i = a' then f (Fin.last n) else f i.castSucc) := by
      apply sumFinInt_congr
      intro i
      unfold swapAt
      have hne_last : i.castSucc ≠ Fin.last n := by
        intro heq
        have hv := congrArg Fin.val heq
        simp [Fin.castSucc, Fin.last] at hv
        omega
      by_cases hi : i = a'
      · subst hi; simp [ha_eq]
      · have hne_a : i.castSucc ≠ a := by
          intro h2
          apply hi
          exact Fin.ext (by simpa [a'] using congrArg Fin.val h2)
        simp [hi, hne_a, hne_last]
    rw [hsub]
    have hupd := sumFinInt_update (fun i : Fin n => f i.castSucc) a' (f (Fin.last n))
    have hfa : f a'.castSucc = f a := by rw [ha_eq]
    rw [hfa] at hupd
    exact hupd

private theorem sumFinNat_swapLast {n : Nat} (f : Fin (n + 1) → Nat) (a : Fin (n + 1)) :
    sumFinNat (n + 1) (fun i => f (swapAt a (Fin.last n) i)) = sumFinNat (n + 1) f := by
  by_cases ha : a = Fin.last n
  · subst ha
    apply sumFinNat_congr
    intro i
    unfold swapAt
    by_cases h : i = Fin.last n <;> simp [h]
  · have halt : a.val < n := by
      have hlt := a.isLt
      have hne : a.val ≠ n := fun hv => ha (Fin.ext hv)
      omega
    let a' : Fin n := ⟨a.val, halt⟩
    have ha_eq : a'.castSucc = a := Fin.ext rfl
    simp only [sumFinNat]
    have hlast : swapAt a (Fin.last n) (Fin.last n) = a := by
      unfold swapAt
      have hne : Fin.last n ≠ a := fun h => ha h.symm
      simp [hne]
    rw [hlast]
    have hsub :
        sumFinNat n (fun i : Fin n => f (swapAt a (Fin.last n) i.castSucc)) =
        sumFinNat n (fun i : Fin n => if i = a' then f (Fin.last n) else f i.castSucc) := by
      apply sumFinNat_congr
      intro i
      unfold swapAt
      have hne_last : i.castSucc ≠ Fin.last n := by
        intro heq
        have hv := congrArg Fin.val heq
        simp [Fin.castSucc, Fin.last] at hv
        omega
      by_cases hi : i = a'
      · subst hi; simp [ha_eq]
      · have hne_a : i.castSucc ≠ a := by
          intro h2
          apply hi
          exact Fin.ext (by simpa [a'] using congrArg Fin.val h2)
        simp [hi, hne_a, hne_last]
    rw [hsub]
    have hupd := sumFinNat_update (fun i : Fin n => f i.castSucc) a' (f (Fin.last n))
    have hfa : f a'.castSucc = f a := by rw [ha_eq]
    rw [hfa] at hupd
    exact hupd

private theorem prodFinNat_swapLast {n : Nat} (f : Fin (n + 1) → Nat) (a : Fin (n + 1)) :
    prodFinNat (n + 1) (fun i => f (swapAt a (Fin.last n) i)) = prodFinNat (n + 1) f := by
  by_cases ha : a = Fin.last n
  · subst ha
    apply prodFinNat_congr
    intro i
    unfold swapAt
    by_cases h : i = Fin.last n <;> simp [h]
  · have halt : a.val < n := by
      have hlt := a.isLt
      have hne : a.val ≠ n := fun hv => ha (Fin.ext hv)
      omega
    let a' : Fin n := ⟨a.val, halt⟩
    have ha_eq : a'.castSucc = a := Fin.ext rfl
    simp only [prodFinNat]
    have hlast : swapAt a (Fin.last n) (Fin.last n) = a := by
      unfold swapAt
      have hne : Fin.last n ≠ a := fun h => ha h.symm
      simp [hne]
    rw [hlast]
    have hsub :
        prodFinNat n (fun i : Fin n => f (swapAt a (Fin.last n) i.castSucc)) =
        prodFinNat n (fun i : Fin n => if i = a' then f (Fin.last n) else f i.castSucc) := by
      apply prodFinNat_congr
      intro i
      unfold swapAt
      have hne_last : i.castSucc ≠ Fin.last n := by
        intro heq
        have hv := congrArg Fin.val heq
        simp [Fin.castSucc, Fin.last] at hv
        omega
      by_cases hi : i = a'
      · subst hi; simp [ha_eq]
      · have hne_a : i.castSucc ≠ a := by
          intro h2
          apply hi
          exact Fin.ext (by simpa [a'] using congrArg Fin.val h2)
        simp [hi, hne_a, hne_last]
    rw [hsub]
    have hupd := prodFinNat_update_mul (fun i : Fin n => f i.castSucc) a' (f (Fin.last n))
    have hfa : f a'.castSucc = f a := by rw [ha_eq]
    rw [hfa] at hupd
    exact hupd

private def restrictFixingLast {n : Nat} (g : Fin (n + 1) → Fin (n + 1))
    (gInv : Fin (n + 1) → Fin (n + 1))
    (hL : ∀ i, gInv (g i) = i) (_hR : ∀ i, g (gInv i) = i)
    (hFix : g (Fin.last n) = Fin.last n) : Fin n → Fin n :=
  fun i =>
    let y := g i.castSucc
    have hlt : y.val < n := by
      have hy : y.val < n + 1 := y.isLt
      have hne : y.val ≠ n := by
        intro hv
        have hy_eq : g i.castSucc = Fin.last n := Fin.ext hv
        have h1 : i.castSucc = Fin.last n := by
          have := hL i.castSucc
          rw [hy_eq] at this
          have h2 : gInv (Fin.last n) = Fin.last n := by
            calc gInv (Fin.last n) = gInv (g (Fin.last n)) := by rw [hFix]
              _ = Fin.last n := hL (Fin.last n)
          rw [h2] at this
          exact this.symm
        have hv2 := congrArg Fin.val h1
        simp [Fin.castSucc, Fin.last] at hv2
        omega
      omega
    ⟨y.val, hlt⟩

private theorem sumFinInt_bijection {n : Nat} (f : Fin n → Int)
    (σ σInv : Fin n → Fin n) (hL : ∀ i, σInv (σ i) = i) (hR : ∀ i, σ (σInv i) = i) :
    sumFinInt n (fun i => f (σ i)) = sumFinInt n f := by
  induction n with
  | zero => rfl
  | succ n ih =>
    let a := σ (Fin.last n)
    let g := fun i => swapAt a (Fin.last n) (σ i)
    let gInv := fun j => σInv (swapAt a (Fin.last n) j)
    have hgL : ∀ i, gInv (g i) = i := by
      intro i; simp [g, gInv, swapAt_involutive, hL]
    have hgR : ∀ j, g (gInv j) = j := by
      intro j; simp [g, gInv, hR, swapAt_involutive]
    have hgFix : g (Fin.last n) = Fin.last n := by
      simp [g, a, swapAt]
    have hgInvFix : gInv (Fin.last n) = Fin.last n := by
      calc gInv (Fin.last n) = gInv (g (Fin.last n)) := by rw [hgFix]
        _ = Fin.last n := hgL (Fin.last n)
    let f' := fun j => f (swapAt a (Fin.last n) j)
    have hstep1 : sumFinInt (n + 1) (fun i => f (σ i)) = sumFinInt (n + 1) (fun i => f' (g i)) := by
      apply sumFinInt_congr
      intro i
      simp [f', g, swapAt_involutive]
    rw [hstep1]
    simp only [sumFinInt, hgFix]
    let τ := restrictFixingLast g gInv hgL hgR hgFix
    let τInv := restrictFixingLast gInv g hgR hgL hgInvFix
    have hτL : ∀ i, τInv (τ i) = i := by
      intro i
      apply Fin.ext
      have hcast : (τ i).castSucc = g i.castSucc := Fin.ext rfl
      show (gInv (τ i).castSucc).val = i.val
      rw [hcast, hgL]
      rfl
    have hτR : ∀ j, τ (τInv j) = j := by
      intro j
      apply Fin.ext
      have hcast : (τInv j).castSucc = gInv j.castSucc := Fin.ext rfl
      show (g (τInv j).castSucc).val = j.val
      rw [hcast, hgR]
      rfl
    have hsub : sumFinInt n (fun i => f' (g i.castSucc)) = sumFinInt n (fun i => f' (τ i).castSucc) := by
      apply sumFinInt_congr
      intro i
      have hcast : (τ i).castSucc = g i.castSucc := Fin.ext rfl
      rw [hcast]
    rw [hsub, ih (fun i => f' i.castSucc) τ τInv hτL hτR]
    exact sumFinInt_swapLast f a

private theorem sumFinNat_bijection {n : Nat} (f : Fin n → Nat)
    (σ σInv : Fin n → Fin n) (hL : ∀ i, σInv (σ i) = i) (hR : ∀ i, σ (σInv i) = i) :
    sumFinNat n (fun i => f (σ i)) = sumFinNat n f := by
  induction n with
  | zero => rfl
  | succ n ih =>
    let a := σ (Fin.last n)
    let g := fun i => swapAt a (Fin.last n) (σ i)
    let gInv := fun j => σInv (swapAt a (Fin.last n) j)
    have hgL : ∀ i, gInv (g i) = i := by
      intro i; simp [g, gInv, swapAt_involutive, hL]
    have hgR : ∀ j, g (gInv j) = j := by
      intro j; simp [g, gInv, hR, swapAt_involutive]
    have hgFix : g (Fin.last n) = Fin.last n := by
      simp [g, a, swapAt]
    have hgInvFix : gInv (Fin.last n) = Fin.last n := by
      calc gInv (Fin.last n) = gInv (g (Fin.last n)) := by rw [hgFix]
        _ = Fin.last n := hgL (Fin.last n)
    let f' := fun j => f (swapAt a (Fin.last n) j)
    have hstep1 : sumFinNat (n + 1) (fun i => f (σ i)) = sumFinNat (n + 1) (fun i => f' (g i)) := by
      apply sumFinNat_congr
      intro i
      simp [f', g, swapAt_involutive]
    rw [hstep1]
    simp only [sumFinNat, hgFix]
    let τ := restrictFixingLast g gInv hgL hgR hgFix
    let τInv := restrictFixingLast gInv g hgR hgL hgInvFix
    have hτL : ∀ i, τInv (τ i) = i := by
      intro i
      apply Fin.ext
      have hcast : (τ i).castSucc = g i.castSucc := Fin.ext rfl
      show (gInv (τ i).castSucc).val = i.val
      rw [hcast, hgL]
      rfl
    have hτR : ∀ j, τ (τInv j) = j := by
      intro j
      apply Fin.ext
      have hcast : (τInv j).castSucc = gInv j.castSucc := Fin.ext rfl
      show (g (τInv j).castSucc).val = j.val
      rw [hcast, hgR]
      rfl
    have hsub : sumFinNat n (fun i => f' (g i.castSucc)) = sumFinNat n (fun i => f' (τ i).castSucc) := by
      apply sumFinNat_congr
      intro i
      have hcast : (τ i).castSucc = g i.castSucc := Fin.ext rfl
      rw [hcast]
    rw [hsub, ih (fun i => f' i.castSucc) τ τInv hτL hτR]
    exact sumFinNat_swapLast f a

private theorem prodFinNat_bijection {n : Nat} (f : Fin n → Nat)
    (σ σInv : Fin n → Fin n) (hL : ∀ i, σInv (σ i) = i) (hR : ∀ i, σ (σInv i) = i) :
    prodFinNat n (fun i => f (σ i)) = prodFinNat n f := by
  induction n with
  | zero => rfl
  | succ n ih =>
    let a := σ (Fin.last n)
    let g := fun i => swapAt a (Fin.last n) (σ i)
    let gInv := fun j => σInv (swapAt a (Fin.last n) j)
    have hgL : ∀ i, gInv (g i) = i := by
      intro i; simp [g, gInv, swapAt_involutive, hL]
    have hgR : ∀ j, g (gInv j) = j := by
      intro j; simp [g, gInv, hR, swapAt_involutive]
    have hgFix : g (Fin.last n) = Fin.last n := by
      simp [g, a, swapAt]
    have hgInvFix : gInv (Fin.last n) = Fin.last n := by
      calc gInv (Fin.last n) = gInv (g (Fin.last n)) := by rw [hgFix]
        _ = Fin.last n := hgL (Fin.last n)
    let f' := fun j => f (swapAt a (Fin.last n) j)
    have hstep1 : prodFinNat (n + 1) (fun i => f (σ i)) = prodFinNat (n + 1) (fun i => f' (g i)) := by
      apply prodFinNat_congr
      intro i
      simp [f', g, swapAt_involutive]
    rw [hstep1]
    simp only [prodFinNat, hgFix]
    let τ := restrictFixingLast g gInv hgL hgR hgFix
    let τInv := restrictFixingLast gInv g hgR hgL hgInvFix
    have hτL : ∀ i, τInv (τ i) = i := by
      intro i
      apply Fin.ext
      have hcast : (τ i).castSucc = g i.castSucc := Fin.ext rfl
      show (gInv (τ i).castSucc).val = i.val
      rw [hcast, hgL]
      rfl
    have hτR : ∀ j, τ (τInv j) = j := by
      intro j
      apply Fin.ext
      have hcast : (τInv j).castSucc = gInv j.castSucc := Fin.ext rfl
      show (g (τInv j).castSucc).val = j.val
      rw [hcast, hgR]
      rfl
    have hsub : prodFinNat n (fun i => f' (g i.castSucc)) = prodFinNat n (fun i => f' (τ i).castSucc) := by
      apply prodFinNat_congr
      intro i
      have hcast : (τ i).castSucc = g i.castSucc := Fin.ext rfl
      rw [hcast]
    rw [hsub, ih (fun i => f' i.castSucc) τ τInv hτL hτR]
    exact prodFinNat_swapLast f a

-- ============================================================================
-- Flagship 1: Method of Types Permutation Invariance
--   (Adapted from `ForMathlib/Entropy/MethodOfTypes.lean`:
--    `letterCount_comp_perm` + `Rearrangement.prod_comp` + additive sum invariance)
-- ============================================================================

def letterCountFin {A n : Nat} (w : Fin n → Fin A) (a : Fin A) : Nat :=
  countFin n (fun i => decide (w i = a))

theorem gln_method_of_types_perm_invariance {A n : Nat}
    (w : Fin n → Fin A) (σ σInv : Fin n → Fin n)
    (hL : ∀ i, σInv (σ i) = i) (hR : ∀ i, σ (σInv i) = i)
    (valInt : Fin A → Int) (valNat : Fin A → Nat) :
    (∀ a : Fin A, letterCountFin (fun i => w (σ i)) a = letterCountFin w a) ∧
    sumFinInt n (fun i => valInt (w (σ i))) = sumFinInt n (fun i => valInt (w i)) ∧
    prodFinNat n (fun i => valNat (w (σ i))) = prodFinNat n (fun i => valNat (w i)) := by
  refine ⟨?_, ?_, ?_⟩
  · intro a
    unfold letterCountFin
    rw [countFin_eq_sumFinNat, countFin_eq_sumFinNat]
    exact sumFinNat_bijection (fun i => if decide (w i = a) then 1 else 0) σ σInv hL hR
  · exact sumFinInt_bijection (fun i => valInt (w i)) σ σInv hL hR
  · exact prodFinNat_bijection (fun i => valNat (w i)) σ σInv hL hR

-- ============================================================================
-- Flagship 2: Method of Types Multinomial Bound (`card(type) * prod ≤ (∑ a)^n`)
--   (Adapted from `ForMathlib/Entropy/MethodOfTypes.lean`: `card_mul_prod_le`)
-- ============================================================================

def wordListProd {A : Nat} (a : Fin A → Nat) : List (Fin A) → Nat
  | [] => 1
  | c :: cs => a c * wordListProd a cs

def wordListCount {A : Nat} (c : Fin A) : List (Fin A) → Nat
  | [] => 0
  | x :: xs => (if x = c then 1 else 0) + wordListCount c xs

def finList : (A : Nat) → List (Fin A)
  | 0 => []
  | A + 1 => Fin.last A :: (finList A).map Fin.castSucc

def wordsOfLen (A : Nat) : Nat → List (List (Fin A))
  | 0 => [[]]
  | n + 1 => (finList A).flatMap (fun c => (wordsOfLen A n).map (fun w => c :: w))

def listSumNat (f : α → Nat) : List α → Nat
  | [] => 0
  | x :: xs => f x + listSumNat f xs

private theorem listSumNat_append {α : Type} (f : α → Nat) (xs ys : List α) :
    listSumNat f (xs ++ ys) = listSumNat f xs + listSumNat f ys := by
  induction xs with
  | nil => simp [listSumNat]
  | cons x xs ih => simp [listSumNat, ih, Nat.add_assoc]

private theorem listSumNat_map {α β : Type} (g : α → β) (f : β → Nat) (xs : List α) :
    listSumNat f (xs.map g) = listSumNat (fun x => f (g x)) xs := by
  induction xs with
  | nil => rfl
  | cons x xs ih => simp [listSumNat, ih]

private theorem listSumNat_flatMap {α β : Type} (g : α → List β) (f : β → Nat) (xs : List α) :
    listSumNat f (xs.flatMap g) = listSumNat (fun x => listSumNat f (g x)) xs := by
  induction xs with
  | nil => rfl
  | cons x xs ih =>
    simp only [List.flatMap_cons, listSumNat_append, listSumNat, ih]

private theorem listSumNat_mul_left {α : Type} (c : Nat) (f : α → Nat) (xs : List α) :
    listSumNat (fun x => c * f x) xs = c * listSumNat f xs := by
  induction xs with
  | nil => simp [listSumNat]
  | cons x xs ih => simp [listSumNat, ih, Nat.mul_add]

private theorem listSumNat_mul_right {α : Type} (f : α → Nat) (c : Nat) (xs : List α) :
    listSumNat (fun x => f x * c) xs = listSumNat f xs * c := by
  induction xs with
  | nil => simp [listSumNat]
  | cons x xs ih => simp [listSumNat, ih, Nat.add_mul]

private theorem listSumNat_finList {A : Nat} (a : Fin A → Nat) :
    listSumNat a (finList A) = sumFinNat A a := by
  induction A with
  | zero => rfl
  | succ A ih =>
    simp only [finList, listSumNat, sumFinNat, listSumNat_map, ih]
    omega

private theorem listSumNat_wordsOfLen_prod (A n : Nat) (a : Fin A → Nat) :
    listSumNat (wordListProd a) (wordsOfLen A n) = (sumFinNat A a) ^ n := by
  induction n with
  | zero => simp [wordsOfLen, listSumNat, wordListProd]
  | succ n ih =>
    simp only [wordsOfLen, listSumNat_flatMap, listSumNat_map, wordListProd]
    have hinner :
        listSumNat (fun c => listSumNat (fun w => a c * wordListProd a w) (wordsOfLen A n)) (finList A) =
        listSumNat (fun c => a c * (sumFinNat A a) ^ n) (finList A) := by
      have hcongr : ∀ xs : List (Fin A),
          listSumNat (fun c => listSumNat (fun w => a c * wordListProd a w) (wordsOfLen A n)) xs =
          listSumNat (fun c => a c * (sumFinNat A a) ^ n) xs := by
        intro xs
        induction xs with
        | nil => rfl
        | cons x xs' ihx =>
          dsimp only [listSumNat]
          rw [listSumNat_mul_left, ih, ihx]
      exact hcongr (finList A)
    rw [hinner, listSumNat_mul_right, listSumNat_finList, Nat.pow_succ, Nat.mul_comm]

private theorem wordListProd_eq_prod_pow {A : Nat} (a : Fin A → Nat) (w : List (Fin A)) :
    wordListProd a w = prodFinNat A (fun c => (a c) ^ (wordListCount c w)) := by
  induction w with
  | nil =>
    simp only [wordListProd, wordListCount, Nat.pow_zero]
    have hone : ∀ k : Nat, prodFinNat k (fun _ => 1) = 1 := by
      intro k
      induction k with
      | zero => rfl
      | succ k ihk => simp [prodFinNat, ihk]
    exact (hone A).symm
  | cons x xs ih =>
    simp only [wordListProd, wordListCount, ih]
    have hupd := prodFinNat_update_mul (fun c : Fin A => a c ^ wordListCount c xs) x
      (a x * a x ^ wordListCount x xs)
    have hstep :
        prodFinNat A (fun c : Fin A => a c ^ ((if x = c then 1 else 0) + wordListCount c xs)) =
        prodFinNat A (fun c : Fin A => if c = x then a x * a x ^ wordListCount x xs else a c ^ wordListCount c xs) := by
      apply prodFinNat_congr
      intro c
      by_cases hcx : c = x
      · subst hcx
        simp only [↓reduceIte]
        rw [Nat.add_comm, Nat.pow_succ, Nat.mul_comm]
      · have hxc : x ≠ c := fun h => hcx h.symm
        simp [hcx, hxc]
    rw [hstep]
    have hpow : a x * a x ^ wordListCount x xs = a x ^ wordListCount x xs * a x := Nat.mul_comm _ _
    have hdiv : ∀ k : Nat, ∀ f : Fin k → Nat, ∀ m : Fin k, ∀ u : Nat,
        prodFinNat k (fun c => if c = m then u * f m else f c) = u * prodFinNat k f := by
      intro k
      induction k with
      | zero => intro _ m; exact Fin.elim0 m
      | succ k ihk =>
        intro f m u
        simp only [prodFinNat]
        by_cases hm : m = Fin.last k
        · subst hm
          have hsub :
              prodFinNat k (fun c : Fin k => if c.castSucc = Fin.last k then u * f (Fin.last k) else f c.castSucc) =
              prodFinNat k (fun c : Fin k => f c.castSucc) := by
            apply prodFinNat_congr
            intro c
            have hne : c.castSucc ≠ Fin.last k := by
              intro h; have hv := congrArg Fin.val h; simp [Fin.castSucc, Fin.last] at hv; omega
            simp [hne]
          rw [hsub]
          simp only [↓reduceIte]
          rw [← Nat.mul_assoc, Nat.mul_comm (prodFinNat k (fun c => f c.castSucc)) u, Nat.mul_assoc]
        · have hmlt : m.val < k := by
            have := m.isLt
            have hne : m.val ≠ k := fun hv => hm (Fin.ext hv)
            omega
          let m' : Fin k := ⟨m.val, hmlt⟩
          have hm_eq : m'.castSucc = m := Fin.ext rfl
          have hne_last : Fin.last k ≠ m := fun h => hm h.symm
          simp only [hne_last, ↓reduceIte]
          have hsub :
              prodFinNat k (fun c : Fin k => if c.castSucc = m then u * f m else f c.castSucc) =
              prodFinNat k (fun c : Fin k => if c = m' then u * f m'.castSucc else f c.castSucc) := by
            apply prodFinNat_congr
            intro c
            by_cases hc : c = m'
            · subst hc; simp [hm_eq]
            · have hne2 : c.castSucc ≠ m := by
                intro h2; apply hc; exact Fin.ext (by simpa [m'] using congrArg Fin.val h2)
              simp [hc, hne2]
          rw [hsub, ihk (fun c => f c.castSucc) m' u, Nat.mul_assoc]
    exact (hdiv A (fun c => a c ^ wordListCount c xs) x (a x)).symm

def sameTypeBool {A : Nat} (w0 w : List (Fin A)) : Bool :=
  (finList A).all (fun c => decide (wordListCount c w = wordListCount c w0))

private theorem mem_finList {A : Nat} (c : Fin A) : c ∈ finList A := by
  induction A with
  | zero => exact Fin.elim0 c
  | succ A ih =>
    simp only [finList, List.mem_cons, List.mem_map]
    by_cases h : c = Fin.last A
    · exact Or.inl h
    · have hlt : c.val < A := by
        have := c.isLt
        have hne : c.val ≠ A := fun hv => h (Fin.ext hv)
        omega
      exact Or.inr ⟨⟨c.val, hlt⟩, ih ⟨c.val, hlt⟩, Fin.ext rfl⟩

private theorem wordListProd_eq_of_sameType {A : Nat} (a : Fin A → Nat) {w0 w : List (Fin A)}
    (h : sameTypeBool w0 w = true) : wordListProd a w = wordListProd a w0 := by
  rw [wordListProd_eq_prod_pow, wordListProd_eq_prod_pow]
  apply prodFinNat_congr
  intro c
  unfold sameTypeBool at h
  have hall := List.all_eq_true.mp h c (mem_finList c)
  have heq : wordListCount c w = wordListCount c w0 := of_decide_eq_true hall
  rw [heq]

def typeClassCard (A n : Nat) (w0 : List (Fin A)) : Nat :=
  listSumNat (fun w => if sameTypeBool w0 w then 1 else 0) (wordsOfLen A n)

private theorem listSumNat_le_of_pointwise {α : Type} (f g : α → Nat) (xs : List α)
    (h : ∀ x ∈ xs, f x ≤ g x) : listSumNat f xs ≤ listSumNat g xs := by
  induction xs with
  | nil => exact Nat.le_refl 0
  | cons x xs ih =>
    simp only [listSumNat]
    have hx := h x (List.mem_cons_self ..)
    have hxs := ih (fun y hy => h y (List.mem_cons_of_mem x hy))
    omega

theorem gln_method_of_types_multinomial_bound (A n : Nat)
    (a : Fin A → Nat) (w0 : List (Fin A)) :
    typeClassCard A n w0 * wordListProd a w0 ≤ (sumFinNat A a) ^ n := by
  rw [← listSumNat_wordsOfLen_prod A n a]
  unfold typeClassCard
  rw [← listSumNat_mul_right]
  apply listSumNat_le_of_pointwise
  intro w _
  by_cases hs : sameTypeBool w0 w = true
  · simp only [hs, ↓reduceIte, Nat.one_mul]
    rw [wordListProd_eq_of_sameType a hs]
    exact Nat.le_refl _
  · simp [hs]

-- ============================================================================
-- Flagship 3: Exact Constructive Tensor Power Trick (Additive + Multiplicative)
--   (Adapted from `ForMathlib/Analysis/TensorPowerTrick.lean`:
--    `le_of_forall_nat_mul_le_add` & `le_of_forall_pow_le_pow_mul_exp`)
-- ============================================================================

private theorem bernoulli_nat_scaled (b k : Nat) :
    (b + k) * b ^ k ≤ b * (b + 1) ^ k := by
  induction k with
  | zero => simp
  | succ k ih =>
    have h1 : (b + (k + 1)) * b ^ (k + 1) ≤ (b + 1) * ((b + k) * b ^ k) := by
      have hexp :
          (b + 1) * ((b + k) * b ^ k) =
          (b + (k + 1)) * b ^ (k + 1) + k * b ^ k := by
        rw [Nat.pow_succ]
        have hstep :
            (b + 1) * (b + k) = (b + (k + 1)) * b + k := by
          rw [Nat.add_mul, Nat.mul_add, Nat.one_mul, Nat.add_mul, Nat.add_mul, Nat.one_mul,
              Nat.mul_comm k b]
          omega
        calc
          (b + 1) * ((b + k) * b ^ k) = ((b + 1) * (b + k)) * b ^ k := (Nat.mul_assoc ..).symm
          _ = ((b + (k + 1)) * b + k) * b ^ k := by rw [hstep]
          _ = (b + (k + 1)) * b * b ^ k + k * b ^ k := Nat.add_mul ..
          _ = (b + (k + 1)) * (b ^ k * b) + k * b ^ k := by
            rw [Nat.mul_assoc, Nat.mul_comm b (b ^ k)]
      omega
    have h2 : (b + 1) * ((b + k) * b ^ k) ≤ (b + 1) * (b * (b + 1) ^ k) :=
      Nat.mul_le_mul_left (b + 1) ih
    have h3 : (b + 1) * (b * (b + 1) ^ k) = b * (b + 1) ^ (k + 1) := by
      rw [Nat.pow_succ, ← Nat.mul_assoc, Nat.mul_comm (b + 1) b, Nat.mul_assoc,
          Nat.mul_comm ((b + 1) ^ k) (b + 1)]
    omega

theorem gln_tensor_power_nat_elimination (a b c C : Nat) :
    ((∀ n : Nat, n * a ≤ n * b + c) → a ≤ b) ∧
    (0 < C → (∀ n : Nat, a ^ n ≤ C * b ^ n) → a ≤ b) := by
  constructor
  · intro hadd
    by_cases hab : a ≤ b
    · exact hab
    · have hgt : b + 1 ≤ a := by omega
      have h1 := hadd (c + 1)
      have h2 : (c + 1) * (b + 1) ≤ (c + 1) * a := Nat.mul_le_mul_left (c + 1) hgt
      have h3 : (c + 1) * (b + 1) = (c + 1) * b + (c + 1) := Nat.mul_succ (c + 1) b
      omega
  · intro hC hmul
    by_cases hb0 : b = 0
    · subst hb0
      have h1 := hmul 1
      simp at h1
      omega
    · have hbpos : 0 < b := by omega
      by_cases hab : a ≤ b
      · exact hab
      · have hgt : b + 1 ≤ a := by omega
        let k := C * b
        have hpow_mono : (b + 1) ^ k ≤ a ^ k := Nat.pow_le_pow_left hgt k
        have hbern := bernoulli_nat_scaled b k
        have hup := hmul k
        have hbn_pos : 0 < b ^ k := Nat.pow_pos hbpos
        have h1 : (b + C * b) * b ^ k ≤ b * a ^ k :=
          Nat.le_trans hbern (Nat.mul_le_mul_left b hpow_mono)
        have h2 : b * a ^ k ≤ b * (C * b ^ k) := Nat.mul_le_mul_left b hup
        have h3 : (b + C * b) * b ^ k = b * (C * b ^ k) + b * b ^ k := by
          rw [Nat.add_mul, Nat.mul_comm C b, Nat.mul_assoc, Nat.add_comm]
        have hpos_term : 0 < b * b ^ k := Nat.mul_pos hbpos hbn_pos
        omega

-- ============================================================================
-- Flagship 4: 4-Party Planar Crossing Tensor & Boolean Tensor-Network Capacity
--   (Adapted from `GaussianModel/Foundations/PlanarCrossing/Defs.lean`:
--    `crossing`, `IsSquare`, `IsThin` cut-capacity & ac=bd=1 decoupling)
-- ============================================================================

def crossingTensor (N : Nat) (x0 x1 x2 x3 : Fin N) : Int :=
  if x0 = x2 ∧ x1 = x3 then 1 else 0

structure SquareTensorNet (N ab bc cd da ac bd : Nat) where
  A : Fin N → Fin da → Fin ab → Fin ac → Bool
  B : Fin N → Fin ab → Fin bc → Fin bd → Bool
  C : Fin N → Fin bc → Fin cd → Fin ac → Bool
  D : Fin N → Fin cd → Fin da → Fin bd → Bool

def squareEval {N ab bc cd da ac bd : Nat}
    (net : SquareTensorNet N ab bc cd da ac bd)
    (x0 x1 x2 x3 : Fin N) : Nat :=
  sumFinNat ab fun i =>
    sumFinNat bc fun j =>
      sumFinNat cd fun k =>
        sumFinNat da fun l =>
          sumFinNat ac fun p =>
            sumFinNat bd fun q =>
              if net.A x0 l i p && net.B x1 i j q && net.C x2 j k p && net.D x3 k l q
              then 1 else 0

private theorem sumFinNat_le_mul_const {m : Nat} (f : Fin m → Nat) (M : Nat)
    (h : ∀ i, f i ≤ M) : sumFinNat m f ≤ m * M := by
  induction m with
  | zero => simp [sumFinNat]
  | succ m ih =>
    simp only [sumFinNat]
    have hrec := ih (fun i => f i.castSucc) (fun i => h i.castSucc)
    have hlast := h (Fin.last m)
    have hstep : (m + 1) * M = m * M + M := Nat.succ_mul m M
    omega

private theorem sumFinNat_const_mul {m : Nat} (c : Nat) (f : Fin m → Nat) :
    sumFinNat m (fun i => c * f i) = c * sumFinNat m f := by
  induction m with
  | zero => simp [sumFinNat]
  | succ m ih => simp [sumFinNat, ih, Nat.mul_add]

private theorem sumFinNat_mul_const {m : Nat} (f : Fin m → Nat) (c : Nat) :
    sumFinNat m (fun i => f i * c) = sumFinNat m f * c := by
  induction m with
  | zero => simp [sumFinNat]
  | succ m ih => simp [sumFinNat, ih, Nat.add_mul]

private theorem sumFinNat_swap {m k : Nat} (f : Fin m → Fin k → Nat) :
    sumFinNat m (fun i => sumFinNat k (fun j => f i j)) =
    sumFinNat k (fun j => sumFinNat m (fun i => f i j)) := by
  induction m with
  | zero =>
    simp only [sumFinNat]
    have hz : ∀ r : Nat, sumFinNat r (fun _ => 0) = 0 := by
      intro r
      induction r with
      | zero => rfl
      | succ r ihr => simp [sumFinNat, ihr]
    exact (hz k).symm
  | succ m ih =>
    simp only [sumFinNat, ih]
    have hadd : ∀ r : Nat, ∀ g h : Fin r → Nat,
        sumFinNat r (fun j => g j + h j) = sumFinNat r g + sumFinNat r h := by
      intro r
      induction r with
      | zero => intros; rfl
      | succ r ihr =>
        intro g h
        simp only [sumFinNat, ihr]
        omega
    exact (hadd k (fun j => sumFinNat m (fun i => f i.castSucc j)) (fun j => f (Fin.last m) j)).symm

private theorem bool_and_indicator (b1 b2 : Bool) :
    (if b1 && b2 then 1 else 0) = (if b1 then 1 else 0) * (if b2 then 1 else 0) := by
  cases b1 <;> cases b2 <;> rfl

theorem gln_crossing_tensor_square_capacity_bound
    {N ab bc cd da ac bd : Nat}
    (net : SquareTensorNet N ab bc cd da ac bd)
    (x0 x1 x2 x3 : Fin N) :
    squareEval net x0 x1 x2 x3 ≤ ab * (bc * (cd * (da * (ac * bd)))) ∧
    crossingTensor N x0 x1 x0 x1 = 1 ∧
    (∀ (net0 : SquareTensorNet N ab bc cd da 1 1),
      squareEval net0 x0 x1 x2 x3 =
        sumFinNat bc fun j =>
          sumFinNat da fun l =>
            (sumFinNat ab fun i =>
              if net0.A x0 l i ⟨0, Nat.zero_lt_one⟩ && net0.B x1 i j ⟨0, Nat.zero_lt_one⟩
              then 1 else 0) *
            (sumFinNat cd fun k =>
              if net0.C x2 j k ⟨0, Nat.zero_lt_one⟩ && net0.D x3 k l ⟨0, Nat.zero_lt_one⟩
              then 1 else 0)) := by
  refine ⟨?_, ?_, ?_⟩
  · unfold squareEval
    apply sumFinNat_le_mul_const; intro i
    apply sumFinNat_le_mul_const; intro j
    apply sumFinNat_le_mul_const; intro k
    apply sumFinNat_le_mul_const; intro l
    apply sumFinNat_le_mul_const; intro p
    have hq : sumFinNat bd (fun q =>
        if net.A x0 l i p && net.B x1 i j q && net.C x2 j k p && net.D x3 k l q then 1 else 0)
        ≤ bd * 1 := by
      apply sumFinNat_le_mul_const; intro q
      split <;> omega
    simpa using hq
  · simp [crossingTensor]
  · intro net0
    unfold squareEval
    let z0 : Fin 1 := ⟨0, Nat.zero_lt_one⟩
    have h1 : ∀ i j k l,
        (sumFinNat 1 fun p => sumFinNat 1 fun q =>
          if net0.A x0 l i p && net0.B x1 i j q && net0.C x2 j k p && net0.D x3 k l q then 1 else 0) =
        (if net0.A x0 l i z0 && net0.B x1 i j z0 then 1 else 0) *
        (if net0.C x2 j k z0 && net0.D x3 k l z0 then 1 else 0) := by
      intro i j k l
      simp only [sumFinNat, Nat.zero_add]
      have hlast0 : Fin.last 0 = z0 := rfl
      rw [hlast0]
      cases net0.A x0 l i z0 <;> cases net0.B x1 i j z0 <;>
        cases net0.C x2 j k z0 <;> cases net0.D x3 k l z0 <;> rfl
    -- Reorder sums: i, j, k, l -> j, l, i, k and factor out!
    have hstep1 :
        (sumFinNat ab fun i => sumFinNat bc fun j => sumFinNat cd fun k => sumFinNat da fun l =>
          sumFinNat 1 fun p => sumFinNat 1 fun q =>
            if net0.A x0 l i p && net0.B x1 i j q && net0.C x2 j k p && net0.D x3 k l q then 1 else 0) =
        (sumFinNat ab fun i => sumFinNat bc fun j => sumFinNat cd fun k => sumFinNat da fun l =>
          (if net0.A x0 l i z0 && net0.B x1 i j z0 then 1 else 0) *
          (if net0.C x2 j k z0 && net0.D x3 k l z0 then 1 else 0)) := by
      apply sumFinNat_congr; intro i
      apply sumFinNat_congr; intro j
      apply sumFinNat_congr; intro k
      apply sumFinNat_congr; intro l
      exact h1 i j k l
    rw [hstep1]
    rw [sumFinNat_swap]
    apply sumFinNat_congr; intro j
    have hkl :
        (sumFinNat ab fun i => sumFinNat cd fun k => sumFinNat da fun l =>
          (if net0.A x0 l i z0 && net0.B x1 i j z0 then 1 else 0) *
          (if net0.C x2 j k z0 && net0.D x3 k l z0 then 1 else 0)) =
        (sumFinNat ab fun i => sumFinNat da fun l => sumFinNat cd fun k =>
          (if net0.A x0 l i z0 && net0.B x1 i j z0 then 1 else 0) *
          (if net0.C x2 j k z0 && net0.D x3 k l z0 then 1 else 0)) := by
      apply sumFinNat_congr; intro i
      exact sumFinNat_swap _
    rw [hkl, sumFinNat_swap]
    apply sumFinNat_congr; intro l
    have hfact :
        (sumFinNat ab fun i => sumFinNat cd fun k =>
          (if net0.A x0 l i z0 && net0.B x1 i j z0 then 1 else 0) *
          (if net0.C x2 j k z0 && net0.D x3 k l z0 then 1 else 0)) =
        (sumFinNat ab fun i =>
          (if net0.A x0 l i z0 && net0.B x1 i j z0 then 1 else 0) *
          (sumFinNat cd fun k => if net0.C x2 j k z0 && net0.D x3 k l z0 then 1 else 0)) := by
      apply sumFinNat_congr; intro i
      exact sumFinNat_const_mul _ _
    rw [hfact, sumFinNat_mul_const]

-- ============================================================================
-- Flagship 5: Monotone Subadditive Matrix Complexity Contraction & Inflation
--   (Adapted from `GaussianModel/Foundations/CostComplexityMeasures/Defs.lean`:
--    `IsComplexityMeasure`)
-- ============================================================================

def blockDiagList {M : Type} (diag : M → M → M) (zeroMat : M) : List M → M
  | [] => zeroMat
  | [m] => m
  | m :: ms => diag m (blockDiagList diag zeroMat ms)

def iterUnitDiag {M : Type} (diag : M → M → M) (oneMat : M) : Nat → M → M
  | 0, z => z
  | k + 1, z => diag oneMat (iterUnitDiag diag oneMat k z)

theorem gln_monotone_complexity_block_subadd {M : Type}
    (c : M → Nat) (diag : M → M → M) (tri : M → M → M → M)
    (zeroMat oneMat : M)
    (hZero : c zeroMat = 0)
    (hTri : ∀ a x b, c (diag a b) ≤ c (tri a x b))
    (hAdd : ∀ a b, c (diag a b) ≤ c a + c b)
    (hUnit : ∀ z, 0 < c z → 1 + c z ≤ c (diag oneMat z))
    (ms : List M) (z : M) (hz : 0 < c z) (k : Nat) :
    (∀ a x b, c (diag a b) ≤ c (tri a x b)) ∧
    c (blockDiagList diag zeroMat ms) ≤ listSumNat c ms ∧
    k + c z ≤ c (iterUnitDiag diag oneMat k z) := by
  refine ⟨hTri, ?_, ?_⟩
  · induction ms with
    | nil => simp [blockDiagList, listSumNat, hZero]
    | cons m rest ih =>
      cases rest with
      | nil => simp [blockDiagList, listSumNat]
      | cons m2 rest2 =>
        simp only [blockDiagList, listSumNat]
        have h1 := hAdd m (blockDiagList diag zeroMat (m2 :: rest2))
        simp only [listSumNat] at ih
        omega
  · induction k with
    | zero => simp [iterUnitDiag]
    | succ k ih =>
      simp only [iterUnitDiag]
      have hpos : 0 < c (iterUnitDiag diag oneMat k z) := by omega
      have hstep := hUnit (iterUnitDiag diag oneMat k z) hpos
      omega

-- ============================================================================
-- Flagship 6: Small-Carry Homomorphism, Composition & Product-Channel Subadditivity
--   (Adapted from `ForMathlib/Probability/SmallCarry.lean`:
--    `HasSmallCarry.addMonoidHom`, `comp`, `prod`, plus exact mod-q limb carry ∈ {0,1})
-- ============================================================================

def HasSmallCarryBudget {Ω Γ G Δ : Type}
    (cost : (Ω → G) → Nat) (addΓ : Γ → Γ → Γ) (addG : G → G → G) (subG : G → G → G)
    (bound : Nat) (φ : Γ → G) (ψ : Δ → Γ) (t : Δ → G) : Prop :=
  ∀ (E : Ω → Γ) (D : Ω → Δ),
    cost (fun ω => subG (φ (addΓ (E ω) (ψ (D ω)))) (addG (φ (E ω)) (t (D ω)))) ≤ bound

theorem gln_small_carry_hom_and_prod_subadd
    {Ω Γ Γ' G G' G'' Δ : Type}
    (costG : (Ω → G) → Nat) (costG' : (Ω → G') → Nat)
    (costG'' : (Ω → G'') → Nat) (costProd : (Ω → G × G') → Nat)
    (addΓ : Γ → Γ → Γ) (addΓ' : Γ' → Γ' → Γ')
    (addG : G → G → G) (subG : G → G → G) (zeroG : G)
    (addG' : G' → G' → G') (subG' : G' → G' → G')
    (addG'' : G'' → G'' → G'') (subG'' : G'' → G'' → G'')
    (hZeroCost : costG (fun _ => zeroG) = 0)
    (hSubSelf : ∀ x, subG x x = zeroG)
    (hCompCost : ∀ (T : G → G'') (f : Ω → G), costG'' (fun ω => T (f ω)) ≤ costG f)
    (hPairCost : ∀ (f : Ω → G) (g : Ω → G'),
      costProd (fun ω => (f ω, g ω)) ≤ costG f + costG' g)
    (χ : Γ → G) (hχ : ∀ x y, χ (addΓ x y) = addG (χ x) (χ y))
    (e e' : Nat) (φ : Γ → G) (ψ : Δ → Γ) (t : Δ → G)
    (φ' : Γ' → G') (ψ' : Δ → Γ') (t' : Δ → G')
    (T : G → G'') (hTadd : ∀ x y, T (addG x y) = addG'' (T x) (T y))
    (hTsub : ∀ x y, T (subG x y) = subG'' (T x) (T y))
    (h1 : HasSmallCarryBudget costG addΓ addG subG e φ ψ t)
    (h2 : HasSmallCarryBudget costG' addΓ' addG' subG' e' φ' ψ' t')
    (x y q : Nat) (hq : 0 < q) :
    HasSmallCarryBudget costG addΓ addG subG 0 χ ψ (fun d => χ (ψ d)) ∧
    HasSmallCarryBudget costG'' addΓ addG'' subG'' e (fun g => T (φ g)) ψ (fun d => T (t d)) ∧
    HasSmallCarryBudget costProd
      (fun p1 p2 => (addΓ p1.1 p2.1, addΓ' p1.2 p2.2))
      (fun p1 p2 => (addG p1.1 p2.1, addG' p1.2 p2.2))
      (fun p1 p2 => (subG p1.1 p2.1, subG' p1.2 p2.2))
      (e + e') (fun p => (φ p.1, φ' p.2)) (fun d => (ψ d, ψ' d)) (fun d => (t d, t' d)) ∧
    ((x + y) / q = x / q + y / q ∨ (x + y) / q = x / q + y / q + 1) := by
  refine ⟨?_, ?_, ?_, ?_⟩
  · intro E D
    have hfun :
        (fun ω => subG (χ (addΓ (E ω) (ψ (D ω)))) (addG (χ (E ω)) (χ (ψ (D ω))))) =
        (fun _ => zeroG) := by
      funext ω
      rw [hχ, hSubSelf]
    rw [hfun, hZeroCost]
    exact Nat.le_refl 0
  · intro E D
    have hfun :
        (fun ω => subG'' (T (φ (addΓ (E ω) (ψ (D ω))))) (addG'' (T (φ (E ω))) (T (t (D ω))))) =
        (fun ω => T (subG (φ (addΓ (E ω) (ψ (D ω)))) (addG (φ (E ω)) (t (D ω))))) := by
      funext ω
      rw [← hTadd, ← hTsub]
    rw [hfun]
    exact Nat.le_trans (hCompCost T _) (h1 E D)
  · intro E D
    have hA := h1 (fun ω => (E ω).1) D
    have hB := h2 (fun ω => (E ω).2) D
    have hP := hPairCost
      (fun ω => subG (φ (addΓ (E ω).1 (ψ (D ω)))) (addG (φ (E ω).1) (t (D ω))))
      (fun ω => subG' (φ' (addΓ' (E ω).2 (ψ' (D ω)))) (addG' (φ' (E ω).2) (t' (D ω))))
    exact Nat.le_trans hP (Nat.add_le_add hA hB)
  · have hx := Nat.div_add_mod x q
    have hy := Nat.div_add_mod y q
    have hxy := Nat.div_add_mod (x + y) q
    have hxm := Nat.mod_lt x hq
    have hym := Nat.mod_lt y hq
    have hxym := Nat.mod_lt (x + y) hq
    by_cases hcarry : x % q + y % q < q
    · left
      have hmul : q * ((x + y) / q) + (x + y) % q = q * (x / q + y / q) + (x % q + y % q) := by
        rw [Nat.mul_add]; omega
      have hle1 : (x + y) / q ≤ x / q + y / q := by
        by_cases hgt : (x + y) / q ≤ x / q + y / q
        · exact hgt
        · have hge : x / q + y / q + 1 ≤ (x + y) / q := by omega
          have hqm : q * (x / q + y / q + 1) ≤ q * ((x + y) / q) := Nat.mul_le_mul_left q hge
          rw [Nat.mul_succ] at hqm
          omega
      have hle2 : x / q + y / q ≤ (x + y) / q := by
        by_cases hgt : x / q + y / q ≤ (x + y) / q
        · exact hgt
        · have hge : (x + y) / q + 1 ≤ x / q + y / q := by omega
          have hqm : q * ((x + y) / q + 1) ≤ q * (x / q + y / q) := Nat.mul_le_mul_left q hge
          rw [Nat.mul_succ] at hqm
          omega
      omega
    · right
      have hmul :
          q * ((x + y) / q) + (x + y) % q =
          q * (x / q + y / q + 1) + (x % q + y % q - q) := by
        rw [Nat.mul_succ, Nat.mul_add]; omega
      have hrem_lt : x % q + y % q - q < q := by omega
      have hle1 : (x + y) / q ≤ x / q + y / q + 1 := by
        by_cases hgt : (x + y) / q ≤ x / q + y / q + 1
        · exact hgt
        · have hge : x / q + y / q + 2 ≤ (x + y) / q := by omega
          have hqm : q * (x / q + y / q + 2) ≤ q * ((x + y) / q) := Nat.mul_le_mul_left q hge
          rw [Nat.mul_succ] at hqm
          omega
      have hle2 : x / q + y / q + 1 ≤ (x + y) / q := by
        by_cases hgt : x / q + y / q + 1 ≤ (x + y) / q
        · exact hgt
        · have hge : (x + y) / q + 1 ≤ x / q + y / q + 1 := by omega
          have hqm : q * ((x + y) / q + 1) ≤ q * (x / q + y / q + 1) := Nat.mul_le_mul_left q hge
          rw [Nat.mul_succ] at hqm
          omega
      omega

-- ============================================================================
-- Flagship 7: Injective Witness-Counting Conservation Theorem
--   (Adapted from `ForMathlib/Circuit/WitnessCounting.lean`:
--    `HasCircuitOfLevel.exists_solutionCount_eq` finitary conservation law)
-- ============================================================================

private theorem countFin_point_indicator {k : Nat} (target : Fin k) :
    countFin k (fun z => decide (z = target)) = 1 := by
  induction k with
  | zero => exact Fin.elim0 target
  | succ k ih =>
    simp only [countFin]
    by_cases ht : target = Fin.last k
    · subst ht
      have hzero : countFin k (fun z : Fin k => decide (z.castSucc = Fin.last k)) = 0 := by
        have hz : ∀ n : Nat, countFin n (fun _ => false) = 0 := by
          intro n; induction n with | zero => rfl | succ n ihn => simp [countFin, ihn]
        rw [← hz k]
        apply countFin_congr
        intro z
        have hne : z.castSucc ≠ Fin.last k := by
          intro h; have hv := congrArg Fin.val h; simp [Fin.castSucc, Fin.last] at hv; omega
        simp [hne]
      rw [hzero]
      simp
    · have htlt : target.val < k := by
        have := target.isLt
        have hne : target.val ≠ k := fun hv => ht (Fin.ext hv)
        omega
      let t' : Fin k := ⟨target.val, htlt⟩
      have ht_eq : t'.castSucc = target := Fin.ext rfl
      have hne_last : Fin.last k ≠ target := fun h => ht h.symm
      have hsub : countFin k (fun z : Fin k => decide (z.castSucc = target)) =
          countFin k (fun z : Fin k => decide (z = t')) := by
        apply countFin_congr
        intro z
        by_cases hz : z = t'
        · subst hz; simp [ht_eq]
        · have hne2 : z.castSucc ≠ target := by
            intro h2; apply hz; exact Fin.ext (by simpa [t'] using congrArg Fin.val h2)
          simp [hz, hne2]
      rw [hsub, ih t']
      simp [hne_last]

private theorem countFin_eq_sumFinNat_zero {k : Nat} (f : Fin k → Nat)
    (h : ∀ z, f z = 0) : sumFinNat k f = 0 := by
  induction k with
  | zero => rfl
  | succ k ih => simp [sumFinNat, ih (fun i => f i.castSucc) (fun i => h i.castSucc), h (Fin.last k)]

theorem gln_witness_counting_injective_bijection {m k : Nat}
    (run : Fin m → Fin k)
    (hInj : ∀ ω1 ω2, run ω1 = run ω2 → ω1 = ω2)
    (Solves : Fin k → Bool) (p : Fin m → Bool)
    (hMatch : ∀ ω, Solves (run ω) = p ω)
    (hOnto : ∀ z, Solves z = true → ∃ ω, run ω = z) :
    countFin k Solves = countFin m p := by
  rw [countFin_eq_sumFinNat, countFin_eq_sumFinNat]
  -- Double-count the indicator matrix `M z ω := if run ω = z ∧ p ω then 1 else 0`!
  have hRow : ∀ z : Fin k,
      (if Solves z then 1 else 0) =
      sumFinNat m (fun ω => if run ω = z ∧ p ω = true then 1 else 0) := by
    intro z
    by_cases hz : Solves z = true
    · obtain ⟨ω0, hω0⟩ := hOnto z hz
      have hp0 : p ω0 = true := by rw [← hMatch ω0, hω0, hz]
      simp only [hz, ↓reduceIte]
      have huniq :
          sumFinNat m (fun ω => if run ω = z ∧ p ω = true then 1 else 0) =
          countFin m (fun ω => decide (ω = ω0)) := by
        rw [countFin_eq_sumFinNat]
        apply sumFinNat_congr
        intro ω
        by_cases hω : ω = ω0
        · subst hω; simp [hω0, hp0]
        · have hne : run ω ≠ z := by
            intro hr
            apply hω
            exact hInj ω ω0 (hr.trans hω0.symm)
          simp [hω, hne]
      rw [huniq, countFin_point_indicator ω0]
    · simp only [hz, Bool.false_eq_true, ↓reduceIte]
      symm
      apply countFin_eq_sumFinNat_zero
      intro ω
      by_cases h1 : run ω = z ∧ p ω = true
      · have hcontra : Solves z = true := by rw [← h1.1, hMatch ω, h1.2]
        exact False.elim (hz hcontra)
      · simp [h1]
  have hCol : ∀ ω : Fin m,
      sumFinNat k (fun z => if run ω = z ∧ p ω = true then 1 else 0) =
      (if p ω then 1 else 0) := by
    intro ω
    by_cases hp : p ω = true
    · simp only [hp, and_true, ↓reduceIte]
      have hpt :
          sumFinNat k (fun z => if run ω = z then 1 else 0) =
          countFin k (fun z => decide (z = run ω)) := by
        rw [countFin_eq_sumFinNat]
        apply sumFinNat_congr
        intro z
        by_cases hzr : z = run ω
        · subst hzr; simp
        · have hne : run ω ≠ z := fun h => hzr h.symm
          simp [hzr, hne]
      rw [hpt, countFin_point_indicator (run ω)]
    · simp only [hp, Bool.false_eq_true, and_false, ↓reduceIte]
      exact countFin_eq_sumFinNat_zero _ (fun _ => rfl)
  calc
    sumFinNat k (fun z => if Solves z then 1 else 0)
        = sumFinNat k (fun z => sumFinNat m (fun ω => if run ω = z ∧ p ω = true then 1 else 0)) := by
          apply sumFinNat_congr; exact hRow
    _ = sumFinNat m (fun ω => sumFinNat k (fun z => if run ω = z ∧ p ω = true then 1 else 0)) :=
          sumFinNat_swap _
    _ = sumFinNat m (fun ω => if p ω then 1 else 0) := by
          apply sumFinNat_congr; exact hCol

-- ============================================================================
-- Flagship 8: Zero-Axiom Concrete Executable Witness (`[]` axioms!)
-- ============================================================================

def fin2_0 : Fin 2 := ⟨0, Nat.zero_lt_succ 1⟩
def fin2_1 : Fin 2 := ⟨1, Nat.succ_lt_succ (Nat.zero_lt_succ 0)⟩
def fin3_0 : Fin 3 := ⟨0, Nat.zero_lt_succ 2⟩
def fin3_1 : Fin 3 := ⟨1, Nat.succ_lt_succ (Nat.zero_lt_succ 1)⟩
def fin3_2 : Fin 3 := ⟨2, Nat.succ_lt_succ (Nat.succ_lt_succ (Nat.zero_lt_succ 0))⟩
def fin4_0 : Fin 4 := ⟨0, Nat.zero_lt_succ 3⟩
def fin4_1 : Fin 4 := ⟨1, Nat.succ_lt_succ (Nat.zero_lt_succ 2)⟩
def fin4_2 : Fin 4 := ⟨2, Nat.succ_lt_succ (Nat.succ_lt_succ (Nat.zero_lt_succ 1))⟩
def fin4_3 : Fin 4 := ⟨3, Nat.succ_lt_succ (Nat.succ_lt_succ (Nat.succ_lt_succ (Nat.zero_lt_succ 0)))⟩

def witnessWord4 : Fin 4 → Fin 3
  | ⟨0, _⟩ => fin3_0
  | ⟨1, _⟩ => fin3_1
  | ⟨2, _⟩ => fin3_0
  | ⟨3, _⟩ => fin3_2

def witnessCycle4 : Fin 4 → Fin 4
  | ⟨0, _⟩ => fin4_1
  | ⟨1, _⟩ => fin4_2
  | ⟨2, _⟩ => fin4_3
  | ⟨3, _⟩ => fin4_0

def witnessThinNet2 : SquareTensorNet 2 2 2 2 2 1 1 where
  A := fun x0 l i _ => decide (x0.val = i.val && l.val = 0)
  B := fun x1 i j _ => decide (x1.val = j.val && i.val = 0)
  C := fun x2 j k _ => decide (x2.val = j.val && k.val = 0)
  D := fun x3 k l _ => decide (x3.val = l.val && k.val = 0)

private theorem nat_one_le_sixteen : 1 ≤ 2 * (2 * (2 * (2 * (1 * 1)))) := by
  exact Nat.le.step (Nat.le.step (Nat.le.step (Nat.le.step (Nat.le.step
    (Nat.le.step (Nat.le.step (Nat.le.step (Nat.le.step (Nat.le.step
    (Nat.le.step (Nat.le.step (Nat.le.step (Nat.le.step (Nat.le.step Nat.le.refl))))))))))))))

theorem gln_gems_constructive_witness :
    crossingTensor 2 fin2_0 fin2_1 fin2_0 fin2_1 = 1 ∧
    crossingTensor 2 fin2_0 fin2_1 fin2_1 fin2_0 = 0 ∧
    letterCountFin (fun i => witnessWord4 (witnessCycle4 i)) fin3_0 =
      letterCountFin witnessWord4 fin3_0 ∧
    squareEval witnessThinNet2 fin2_0 fin2_1 fin2_1 fin2_0 = 1 ∧
    squareEval witnessThinNet2 fin2_0 fin2_1 fin2_1 fin2_0 ≤
      2 * (2 * (2 * (2 * (1 * 1)))) :=
  ⟨rfl, rfl, rfl, rfl, nat_one_le_sixteen⟩

#print axioms gln_method_of_types_perm_invariance
#print axioms gln_method_of_types_multinomial_bound
#print axioms gln_tensor_power_nat_elimination
#print axioms gln_crossing_tensor_square_capacity_bound
#print axioms gln_monotone_complexity_block_subadd
#print axioms gln_small_carry_hom_and_prod_subadd
#print axioms gln_witness_counting_injective_bijection
#print axioms gln_gems_constructive_witness

end LanternConstantTermGems
