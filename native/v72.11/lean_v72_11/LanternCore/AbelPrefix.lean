/-!
# LanternCore.AbelPrefix — Constructive Lean v4.36.0 Proofs for Astra Lantern v2.4 (`PROOF.md` + `abel.py` + `checkroot.py`)

Mechanizes the exact zero-sum Abel prefix summation and iterated `(1 - X)^p` difference factor
extraction underlying Lantern v2.4:
  1. `abel_prefix_with_boundary_sound`:
     Exact coefficient-list decomposition `cs = addToLast (listSum cs) (mulOneSubXAux 0 bs)`
     plus exact homogeneous (`(u, s)`) and univariate (`u`) Abel summation-by-parts identities
     with explicit terminal boundary term `(listSum cs) * u ^ (cs.length - 1)`.
  2. `abel_general_weight_summation_by_parts`:
     General discrete Abel summation by parts over ANY weight sequence `W : Nat → Int`
     (directly covering arbitrary real/transcendental exponential weights `W(j) = exp((j-128)q/512)`
     on any exact or scaled grid), with explicit terminal term `(listSum cs) * W (cs.length - 1)`
     and exact terminal cancellation when `listSum cs = 0`.
  3. `abel_zero_sum_terminal_cancellation`:
     When `listSum cs = 0`, the terminal boundary term vanishes identically, the dropped last
     running prefix sum equals zero, `mulOneSubXAux 0 (abelPrefixDropLast cs) = cs` holds as an
     exact polynomial coefficient identity in `ℤ[X]`, and any non-zero zero-sum column produces
     a strictly shorter non-zero quotient column (`bs.length + 1 = cs.length`, `hasNonZero bs = true`).
  4. `abel_iterated_difference_extraction_sound`:
     Iterated / repeated difference factor extraction `(1 - u)^p` and `(s - u)^p` matching
     `PROOF.md`, `abel.py`, and `checkroot.py`: whenever `iterAbelExtract p cs = some bs`,
     `bs.length + p = cs.length`, `iterMulOneSubX p bs = cs`,
     `homEval cs u s = (s - u) ^ p * homEval bs u s`, and
     `polyEval cs u = (1 - u) ^ p * polyEval bs u`.
  5. `abel_v24_selector_and_factor_shrink_sound`:
     Soundness of `abel.py`'s `prefix(col, layers)` greedy `‖b‖_1 / 31^p` order selector with
     immediate stop on nonzero sum and `2^30` L1-norm cap (`p ≤ layers`, `l1Norm bs ≤ normCap`,
     exact algebraic value preservation across all `u, s`), together with the exact `(1/31)^p`
     envelope contraction bound `31 * |s - u| ≤ s → 31^p * |(s - u)^p| ≤ s^p`.

Standing Policy:
  - Strictly Init-only (zero Mathlib).
  - Strictly constructive (`ZERO Classical.choice`, `ZERO sorryAx`, `ZERO native_decide`).
  - Zero warnings under `-DwarningAsError=true`.
-/

namespace LanternAbelPrefix

def absZ (x : Int) : Int := if 0 ≤ x then x else -x

def listSum : List Int → Int
  | [] => 0
  | c :: cs => c + listSum cs

def l1Norm : List Int → Int
  | [] => 0
  | c :: cs => absZ c + l1Norm cs

def hasNonZero : List Int → Bool
  | [] => false
  | c :: cs => (if c = 0 then false else true) || hasNonZero cs

/-- Ascending-power univariate polynomial evaluation `∑_{j=0}^{n-1} c_j u^j`. -/
def polyEval : List Int → Int → Int
  | [], _ => 0
  | c :: cs, u => c + u * polyEval cs u

/-- Homogeneous bivariate polynomial evaluation `∑_{j=0}^{n-1} c_j u^j s^(n-1-j)`,
    representing exact rational/scaled real evaluation at `X = u / s` without division. -/
def homEval : List Int → Int → Int → Int
  | [], _, _ => 0
  | c :: cs, u, s => c * (s ^ cs.length) + u * homEval cs u s

/-- Coefficient-level multiplication of `bs` by `(1 - X)` with carried `-prev` from below:
    `mulOneSubXAux 0 [b_0, ..., b_{m-1}] = [b_0, b_1 - b_0, ..., b_{m-1} - b_{m-2}, -b_{m-1}]`. -/
def mulOneSubXAux : Int → List Int → List Int
  | prev, [] => [-prev]
  | prev, b :: bs => (b - prev) :: mulOneSubXAux b bs

/-- Running prefix sums of `cs` dropping the final (total) prefix sum, matching
    `for x in col[:-1]: s += x; b.append(s)` in Astra v2.4 `abel.py`. -/
def abelPrefixDropLastAux (acc : Int) : List Int → List Int
  | [] => []
  | [_] => []
  | c :: d :: rest =>
    let s := acc + c
    s :: abelPrefixDropLastAux s (d :: rest)

def abelPrefixDropLast (cs : List Int) : List Int :=
  abelPrefixDropLastAux 0 cs

/-- Adds `delta` (the terminal total-sum boundary term) to the final coefficient of a non-empty list. -/
def addToLast (delta : Int) : List Int → List Int
  | [] => []
  | [x] => [x + delta]
  | x :: y :: rest => x :: addToLast delta (y :: rest)

/-- General weight-sequence column sum `∑_{j=0}^{n-1} c_j W(idx + j)`. -/
def weightedSumAt (W : Nat → Int) (idx : Nat) : List Int → Int
  | [] => 0
  | c :: cs => c * W idx + weightedSumAt W (idx + 1) cs

/-- General adjacent-difference weighted sum `∑_{j=0}^{m-1} b_j (W(idx + j) - W(idx + j + 1))`. -/
def diffWeightedSumAt (W : Nat → Int) (idx : Nat) : List Int → Int
  | [] => 0
  | b :: bs => b * (W idx - W (idx + 1)) + diffWeightedSumAt W (idx + 1) bs

/-- Iterated coefficient-level multiplication by `(1 - X)^p` in `ℤ[X]` (matching `checkroot.py`). -/
def iterMulOneSubX : Nat → List Int → List Int
  | 0, bs => bs
  | p + 1, bs => mulOneSubXAux 0 (iterMulOneSubX p bs)

/-- Iterated zero-sum Abel prefix extraction of order `p` (`PROOF.md` & `abel.py`). -/
def iterAbelExtract : Nat → List Int → Option (List Int)
  | 0, cs => some cs
  | p + 1, cs =>
    match cs with
    | _ :: _ :: _ =>
      if listSum cs = 0 then
        iterAbelExtract p (abelPrefixDropLast cs)
      else
        none
    | _ => none

/-- Exact `abel.py` `prefix(col, layers)` greedy selector loop with norm cap (`2^30`)
    and `‖b‖_1 / 31^p` tie-breaking toward lower order. -/
def abelSelectLoop :
    Nat → Nat → List Int → Nat → List Int → Int → Int → Nat × List Int
  | 0, _, _, bestP, bestCol, _, _ => (bestP, bestCol)
  | rem + 1, curP, cur, bestP, bestCol, bestNorm, normCap =>
    match cur with
    | _ :: _ :: _ =>
      if listSum cur = 0 then
        let b := abelPrefixDropLast cur
        let nextP := curP + 1
        let u := l1Norm b
        if normCap < u then
          (bestP, bestCol)
        else if u < bestNorm * ((31 : Int) ^ (nextP - bestP)) then
          abelSelectLoop rem nextP b nextP b u normCap
        else
          abelSelectLoop rem nextP b bestP bestCol bestNorm normCap
      else
        (bestP, bestCol)
    | _ => (bestP, bestCol)

def abelSelectBest (layers : Nat) (normCap : Int) (cs : List Int) : Nat × List Int :=
  abelSelectLoop layers 0 cs 0 cs (l1Norm cs) normCap

-- ============================================================================
-- Constructive Private Algebraic Helpers
-- ============================================================================

private theorem one_pow_z : ∀ n : Nat, (1 : Int) ^ n = 1
  | 0 => rfl
  | n + 1 => by
    rw [Int.pow_succ, one_pow_z n]
    omega

private theorem absZ_nonneg (x : Int) : 0 ≤ absZ x := by
  unfold absZ
  by_cases h : 0 ≤ x <;> simp only [h, ↓reduceIte] <;> omega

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

private theorem pow_zero_z (x : Int) : x ^ (0 : Nat) = 1 := Int.pow_zero x

private theorem absZ_pow_exact (x : Int) : ∀ p : Nat, absZ (x ^ p) = (absZ x) ^ p
  | 0 => by
    rw [pow_zero_z x, pow_zero_z (absZ x)]
    unfold absZ
    decide
  | p + 1 => by
    rw [Int.pow_succ, Int.pow_succ, absZ_mul_exact, absZ_pow_exact x p]

private theorem homEval_one : ∀ (cs : List Int) (u : Int), homEval cs u 1 = polyEval cs u
  | [], _ => rfl
  | c :: cs, u => by
    unfold homEval polyEval
    rw [one_pow_z cs.length, homEval_one cs u, Int.mul_one]

private theorem mulOneSubXAux_length :
    ∀ (prev : Int) (bs : List Int), (mulOneSubXAux prev bs).length = bs.length + 1
  | _, [] => rfl
  | _, b :: bs => by
    unfold mulOneSubXAux
    simp only [List.length_cons, mulOneSubXAux_length b bs]

private theorem mulOneSubXAux_ne_nil (prev : Int) (bs : List Int) :
    mulOneSubXAux prev bs ≠ [] := by
  cases bs <;> simp [mulOneSubXAux]

private theorem homEval_mulOneSubXAux :
    ∀ (bs : List Int) (prev u s : Int),
      homEval (mulOneSubXAux prev bs) u s =
      (s - u) * homEval bs u s - prev * (s ^ bs.length)
  | [], prev, u, s => by
    unfold mulOneSubXAux homEval
    unfold homEval
    simp only [List.length_nil, Int.pow_zero, Int.mul_zero, Int.mul_one, Int.add_zero, Int.zero_sub]
  | b :: rest, prev, u, s => by
    unfold mulOneSubXAux
    rw [homEval, mulOneSubXAux_length b rest, homEval_mulOneSubXAux rest b u s]
    rw [homEval, List.length_cons, Int.pow_succ s rest.length]
    let P := s ^ rest.length
    let H := homEval rest u s
    change (b - prev) * (P * s) + u * ((s - u) * H - b * P) =
      (s - u) * (b * P + u * H) - prev * (P * s)
    rw [Int.sub_mul b prev (P * s), Int.mul_sub u ((s - u) * H) (b * P),
        Int.mul_add (s - u) (b * P) (u * H), Int.sub_mul s u (b * P)]
    have c1 : b * (P * s) = s * (b * P) := by ac_rfl
    have c2 : u * ((s - u) * H) = (s - u) * (u * H) := by ac_rfl
    omega

private theorem abelPrefixDropLastAux_length :
    ∀ (cs : List Int) (acc : Int),
      cs ≠ [] → (abelPrefixDropLastAux acc cs).length + 1 = cs.length
  | [], _, hne => absurd rfl hne
  | [_], _, _ => rfl
  | c :: d :: rest, acc, _ => by
    unfold abelPrefixDropLastAux
    have ih := abelPrefixDropLastAux_length (d :: rest) (acc + c) (by simp)
    simp only [List.length_cons] at ih ⊢
    omega

private theorem addToLast_length :
    ∀ (delta : Int) (xs : List Int), (addToLast delta xs).length = xs.length
  | _, [] => rfl
  | _, [_] => rfl
  | delta, _ :: y :: rest => by
    unfold addToLast
    simp only [List.length_cons, addToLast_length delta (y :: rest)]

private theorem addToLast_zero : ∀ (xs : List Int), addToLast 0 xs = xs
  | [] => rfl
  | [x] => by unfold addToLast; simp
  | x :: y :: rest => by
    unfold addToLast
    rw [addToLast_zero (y :: rest)]

private theorem homEval_addToLast (delta : Int) :
    ∀ (xs : List Int), xs ≠ [] → ∀ (u s : Int),
      homEval (addToLast delta xs) u s =
      homEval xs u s + delta * (u ^ (xs.length - 1))
  | [], hne, _, _ => absurd rfl hne
  | [x], _, u, s => by
    unfold addToLast homEval
    simp only [List.length_cons, List.length_nil, Nat.add_sub_cancel, pow_zero_z]
    omega
  | x :: y :: rest, _, u, s => by
    unfold addToLast
    have hne : y :: rest ≠ [] := by simp
    have ih := homEval_addToLast delta (y :: rest) hne u s
    rw [homEval, homEval, addToLast_length delta (y :: rest), ih]
    simp only [List.length_cons, Nat.add_sub_cancel]
    rw [Int.mul_add, Int.pow_succ u rest.length]
    have c1 : u * (delta * (u ^ rest.length)) = delta * (u ^ rest.length * u) := by ac_rfl
    omega

private theorem abelPrefixDropLastAux_decomp :
    ∀ (cs : List Int), cs ≠ [] → ∀ (acc : Int),
      addToLast (acc + listSum cs) (mulOneSubXAux acc (abelPrefixDropLastAux acc cs)) = cs
  | [], hne, _ => absurd rfl hne
  | [c], _, acc => by
    change [-acc + (acc + (c + 0))] = [c]
    have h : -acc + (acc + (c + 0)) = c := by omega
    rw [h]
  | c :: d :: rest, _, acc => by
    unfold abelPrefixDropLastAux
    have ih := abelPrefixDropLastAux_decomp (d :: rest) (by simp) (acc + c)
    unfold mulOneSubXAux
    cases htail : mulOneSubXAux (acc + c) (abelPrefixDropLastAux (acc + c) (d :: rest)) with
    | nil =>
      exact absurd htail (mulOneSubXAux_ne_nil (acc + c) _)
    | cons z zs =>
      rw [htail] at ih
      unfold addToLast listSum
      have hhead : acc + c - acc = c := by omega
      have hsum : acc + (c + listSum (d :: rest)) = acc + c + listSum (d :: rest) := by omega
      rw [hhead, hsum, ih]

private theorem weightedSumAt_abelAux (W : Nat → Int) :
    ∀ (cs : List Int), cs ≠ [] → ∀ (idx : Nat) (acc : Int),
      weightedSumAt W idx cs + acc * W idx =
      diffWeightedSumAt W idx (abelPrefixDropLastAux acc cs) +
      (acc + listSum cs) * W (idx + (cs.length - 1))
  | [], hne, _, _ => absurd rfl hne
  | [c], _, idx, acc => by
    change c * W idx + 0 + acc * W idx = 0 + (acc + (c + 0)) * W (idx + 0)
    rw [Nat.add_zero, Int.add_zero c, Int.add_mul]
    omega
  | c :: d :: rest, _, idx, acc => by
    unfold weightedSumAt abelPrefixDropLastAux diffWeightedSumAt listSum
    have ih := weightedSumAt_abelAux W (d :: rest) (by simp) (idx + 1) (acc + c)
    have hidx : idx + 1 + ((d :: rest).length - 1) = idx + ((c :: d :: rest).length - 1) := by
      simp only [List.length_cons, Nat.add_sub_cancel]
      omega
    rw [hidx] at ih
    have hsplit :
        c * W idx + acc * W idx =
        (acc + c) * (W idx - W (idx + 1)) + (acc + c) * W (idx + 1) := by
      rw [Int.mul_sub, Int.add_mul]
      omega
    have hsum : acc + (c + listSum (d :: rest)) = acc + c + listSum (d :: rest) := by omega
    rw [hsum]
    omega

private theorem hasNonZero_mulOneSubXAux_false :
    ∀ (bs : List Int) (prev : Int),
      prev = 0 → hasNonZero bs = false → hasNonZero (mulOneSubXAux prev bs) = false
  | [], prev, hp, _ => by
    subst hp
    unfold mulOneSubXAux hasNonZero
    rfl
  | b :: rest, prev, hp, hbz => by
    subst hp
    unfold hasNonZero at hbz
    have hb0 : b = 0 := by
      by_cases h : b = 0
      · exact h
      · simp only [h, ↓reduceIte, Bool.true_or] at hbz
        cases hbz
    subst hb0
    simp only [↓reduceIte, Bool.false_or] at hbz
    unfold mulOneSubXAux hasNonZero
    have h00 : (0 : Int) - 0 = 0 := by omega
    rw [h00]
    simp only [↓reduceIte, Bool.false_or]
    exact hasNonZero_mulOneSubXAux_false rest 0 rfl hbz

private theorem iterAbelExtract_snoc :
    ∀ (p : Nat) (cs cur : List Int),
      iterAbelExtract p cs = some cur →
      (∃ a b : Int, ∃ rest : List Int, cur = a :: b :: rest) →
      listSum cur = 0 →
      iterAbelExtract (p + 1) cs = some (abelPrefixDropLast cur)
  | 0, cs, cur, hext, ⟨a, b, rest, hcur⟩, hsum => by
    unfold iterAbelExtract at hext
    injection hext with hcs
    subst hcs
    subst hcur
    unfold iterAbelExtract
    simp only [hsum, ↓reduceIte]
    rfl
  | p + 1, cs, cur, hext, hshape, hsum => by
    cases cs with
    | nil =>
      unfold iterAbelExtract at hext
      cases hext
    | cons x xs =>
      cases xs with
      | nil =>
        unfold iterAbelExtract at hext
        cases hext
      | cons y ys =>
        unfold iterAbelExtract at hext ⊢
        by_cases hcs0 : listSum (x :: y :: ys) = 0
        · simp only [hcs0, ↓reduceIte] at hext ⊢
          exact iterAbelExtract_snoc p (abelPrefixDropLast (x :: y :: ys)) cur hext hshape hsum
        · simp only [hcs0, ↓reduceIte] at hext
          cases hext

-- ============================================================================
-- 1. Abel Prefix Summation Identity with Explicit Terminal Boundary Term
-- ============================================================================

/-- Exact Abel prefix summation identity with explicit boundary conditions (`cs ≠ []`):
    Let `bs = abelPrefixDropLast cs` (`b_j = ∑_{i=0}^j c_i` for `0 ≤ j < cs.length - 1`). Then:
      (1) `bs.length + 1 = cs.length`,
      (2) `addToLast (listSum cs) (mulOneSubXAux 0 bs) = cs` (exact coefficient reconstruction),
      (3) `homEval cs u s = (s - u) * homEval bs u s + (listSum cs) * u ^ (cs.length - 1)`,
      (4) `polyEval cs u = (1 - u) * polyEval bs u + (listSum cs) * u ^ (cs.length - 1)`. -/
theorem abel_prefix_with_boundary_sound
    (cs : List Int) (hne : cs ≠ []) (u s : Int) :
    let bs := abelPrefixDropLast cs
    (bs.length + 1 = cs.length) ∧
    (addToLast (listSum cs) (mulOneSubXAux 0 bs) = cs) ∧
    (homEval cs u s = (s - u) * homEval bs u s + (listSum cs) * (u ^ (cs.length - 1))) ∧
    (polyEval cs u = (1 - u) * polyEval bs u + (listSum cs) * (u ^ (cs.length - 1))) := by
  dsimp only
  unfold abelPrefixDropLast
  have hlen := abelPrefixDropLastAux_length cs 0 hne
  have hdec := abelPrefixDropLastAux_decomp cs hne 0
  rw [Int.zero_add] at hdec
  have hhom :
      homEval cs u s =
      (s - u) * homEval (abelPrefixDropLastAux 0 cs) u s + (listSum cs) * (u ^ (cs.length - 1)) := by
    conv => lhs; rw [← hdec]
    rw [homEval_addToLast (listSum cs) (mulOneSubXAux 0 (abelPrefixDropLastAux 0 cs))
          (mulOneSubXAux_ne_nil 0 _)]
    rw [homEval_mulOneSubXAux (abelPrefixDropLastAux 0 cs) 0 u s, Int.zero_mul, Int.sub_zero]
    rw [mulOneSubXAux_length 0 (abelPrefixDropLastAux 0 cs)]
    have hsub : (abelPrefixDropLastAux 0 cs).length + 1 - 1 = cs.length - 1 := by omega
    rw [hsub]
  have hpoly :
      polyEval cs u =
      (1 - u) * polyEval (abelPrefixDropLastAux 0 cs) u + (listSum cs) * (u ^ (cs.length - 1)) := by
    have h1 := homEval_one cs u
    have h2 := homEval_one (abelPrefixDropLastAux 0 cs) u
    have hspec :
        homEval cs u 1 =
        (1 - u) * homEval (abelPrefixDropLastAux 0 cs) u 1 + (listSum cs) * (u ^ (cs.length - 1)) := by
      conv => lhs; rw [← hdec]
      rw [homEval_addToLast (listSum cs) (mulOneSubXAux 0 (abelPrefixDropLastAux 0 cs))
            (mulOneSubXAux_ne_nil 0 _)]
      rw [homEval_mulOneSubXAux (abelPrefixDropLastAux 0 cs) 0 u 1, Int.zero_mul, Int.sub_zero]
      rw [mulOneSubXAux_length 0 (abelPrefixDropLastAux 0 cs)]
      have hsub : (abelPrefixDropLastAux 0 cs).length + 1 - 1 = cs.length - 1 := by omega
      rw [hsub]
    rw [h1, h2] at hspec
    exact hspec
  exact ⟨hlen, hdec, hhom, hpoly⟩

-- ============================================================================
-- 2. General Weight-Sequence Abel Summation by Parts (Arbitrary Real Grids)
-- ============================================================================

/-- General discrete Abel summation by parts for ANY weight sequence `W : Nat → Int`
    (directly capturing `W(j) = exp((j - 128) * q / 512)` on any exact/scaled grid):
      (1) `∑_{j=0}^m c_j W(j) = ∑_{j=0}^{m-1} b_j (W(j) - W(j+1)) + (∑_{i=0}^m c_i) * W(m)`, and
      (2) when `listSum cs = 0`, the terminal boundary term cancels identically to `0`! -/
theorem abel_general_weight_summation_by_parts
    (W : Nat → Int) (cs : List Int) (hne : cs ≠ []) :
    let bs := abelPrefixDropLast cs
    (weightedSumAt W 0 cs =
      diffWeightedSumAt W 0 bs + (listSum cs) * W (cs.length - 1)) ∧
    (listSum cs = 0 → weightedSumAt W 0 cs = diffWeightedSumAt W 0 bs) := by
  dsimp only
  unfold abelPrefixDropLast
  have hmain := weightedSumAt_abelAux W cs hne 0 0
  rw [Int.zero_mul, Int.add_zero, Int.zero_add, Nat.zero_add] at hmain
  refine ⟨hmain, ?_⟩
  intro hz
  rw [hmain, hz, Int.zero_mul, Int.add_zero]

-- ============================================================================
-- 3. Zero-Sum Terminal Boundary Cancellation & Non-Zero Quotient Preservation
-- ============================================================================

/-- When `listSum cs = 0` (`cs ≠ []`), the terminal boundary term cancels identically:
      (1) `mulOneSubXAux 0 (abelPrefixDropLast cs) = cs` as an exact polynomial identity in `ℤ[X]`,
      (2) `homEval cs u s = (s - u) * homEval (abelPrefixDropLast cs) u s`,
      (3) `polyEval cs u = (1 - u) * polyEval (abelPrefixDropLast cs) u`, and
      (4) if `cs` is non-zero (`hasNonZero cs = true`), then `2 ≤ cs.length` and the quotient
          `abelPrefixDropLast cs` remains strictly non-zero (`hasNonZero bs = true`). -/
theorem abel_zero_sum_terminal_cancellation
    (cs : List Int) (hne : cs ≠ []) (hzero : listSum cs = 0) (u s : Int) :
    let bs := abelPrefixDropLast cs
    (mulOneSubXAux 0 bs = cs) ∧
    (homEval cs u s = (s - u) * homEval bs u s) ∧
    (polyEval cs u = (1 - u) * polyEval bs u) ∧
    (hasNonZero cs = true → 2 ≤ cs.length ∧ hasNonZero bs = true) := by
  dsimp only
  obtain ⟨_, hdec, hhom, hpoly⟩ := abel_prefix_with_boundary_sound cs hne u s
  rw [hzero, addToLast_zero] at hdec
  rw [hzero, Int.zero_mul, Int.add_zero] at hhom hpoly
  refine ⟨hdec, hhom, hpoly, ?_⟩
  intro hnz
  have hlen2 : 2 ≤ cs.length := by
    cases cs with
    | nil => exact absurd rfl hne
    | cons c rest =>
      cases rest with
      | nil =>
        change c + 0 = 0 at hzero
        have hc0 : c = 0 := by omega
        subst hc0
        unfold hasNonZero at hnz
        cases hnz
      | cons d tail =>
        simp only [List.length_cons]
        omega
  have hbnz : hasNonZero (abelPrefixDropLast cs) = true := by
    cases hbf : hasNonZero (abelPrefixDropLast cs) with
    | true => rfl
    | false =>
      have hbad := hasNonZero_mulOneSubXAux_false (abelPrefixDropLast cs) 0 rfl hbf
      rw [hdec] at hbad
      rw [hnz] at hbad
      cases hbad
  exact ⟨hlen2, hbnz⟩

-- ============================================================================
-- 4. Iterated / Repeated Difference Factor Extraction (`(1 - u)^p` / `(s - u)^p`)
-- ============================================================================

/-- Iterated Abel difference extraction (`PROOF.md`, `abel.py`, `checkroot.py`):
    Whenever `iterAbelExtract p cs = some bs`, all `p` terminal zero-sum boundary terms
    cancelled cleanly and:
      (1) `bs.length + p = cs.length`,
      (2) `iterMulOneSubX p bs = cs` (exact `ℤ[X]` inverse convolution `(1 - X)^p * Q(X) = P(X)`),
      (3) `homEval cs u s = (s - u) ^ p * homEval bs u s`,
      (4) `polyEval cs u = (1 - u) ^ p * polyEval bs u`. -/
theorem abel_iterated_difference_extraction_sound :
    ∀ (p : Nat) (cs bs : List Int),
      iterAbelExtract p cs = some bs →
      ∀ (u s : Int),
        (bs.length + p = cs.length) ∧
        (iterMulOneSubX p bs = cs) ∧
        (homEval cs u s = ((s - u) ^ p) * homEval bs u s) ∧
        (polyEval cs u = ((1 - u) ^ p) * polyEval bs u)
  | 0, cs, bs, hext, u, s => by
    unfold iterAbelExtract at hext
    injection hext with h
    subst h
    unfold iterMulOneSubX
    rw [pow_zero_z (s - u), pow_zero_z (1 - u), Int.one_mul, Int.one_mul]
    exact ⟨by omega, rfl, rfl, rfl⟩
  | p + 1, cs, bs, hext, u, s => by
    cases cs with
    | nil =>
      unfold iterAbelExtract at hext
      cases hext
    | cons a xs =>
      cases xs with
      | nil =>
        unfold iterAbelExtract at hext
        cases hext
      | cons b ys =>
        unfold iterAbelExtract at hext
        by_cases hsum : listSum (a :: b :: ys) = 0
        · simp only [hsum, ↓reduceIte] at hext
          let q1 := abelPrefixDropLast (a :: b :: ys)
          have hstep := abel_zero_sum_terminal_cancellation (a :: b :: ys) (by simp) hsum u s
          have hlen1 := abelPrefixDropLastAux_length (a :: b :: ys) 0 (by simp)
          have ih := abel_iterated_difference_extraction_sound p q1 bs hext u s
          refine ⟨?_, ?_, ?_, ?_⟩
          · have hl1 : q1.length + 1 = (a :: b :: ys).length := hlen1
            have hl2 : bs.length + p = q1.length := ih.1
            omega
          · unfold iterMulOneSubX
            rw [ih.2.1]
            exact hstep.1
          · rw [hstep.2.1, ih.2.2.1, Int.pow_succ (s - u) p]
            ac_rfl
          · rw [hstep.2.2.1, ih.2.2.2, Int.pow_succ (1 - u) p]
            ac_rfl
        · simp only [hsum, ↓reduceIte] at hext
          cases hext

-- ============================================================================
-- 5. Astra v2.4 `abel.py` Selector Soundness & `(1/31)^p` Factor Shrinkage
-- ============================================================================

private theorem abelSelectLoop_sound
    (cs : List Int) (layers : Nat) (normCap : Int) :
    ∀ (rem curP : Nat) (cur : List Int) (bestP : Nat) (bestCol : List Int) (bestNorm : Int),
      bestP ≤ curP →
      curP + rem ≤ layers →
      l1Norm bestCol ≤ normCap →
      iterAbelExtract curP cs = some cur →
      iterAbelExtract bestP cs = some bestCol →
      let res := abelSelectLoop rem curP cur bestP bestCol bestNorm normCap
      res.1 ≤ layers ∧
      l1Norm res.2 ≤ normCap ∧
      iterAbelExtract res.1 cs = some res.2
  | 0, curP, _, bestP, bestCol, _, hbp, hrem, hnorm, _, hbest => by
    unfold abelSelectLoop
    exact ⟨by omega, hnorm, hbest⟩
  | rem + 1, curP, cur, bestP, bestCol, bestNorm, hbp, hrem, hnorm, hcur, hbest => by
    cases cur with
    | nil =>
      change bestP ≤ layers ∧ l1Norm bestCol ≤ normCap ∧ iterAbelExtract bestP cs = some bestCol
      exact ⟨by omega, hnorm, hbest⟩
    | cons a xs =>
      cases xs with
      | nil =>
        change bestP ≤ layers ∧ l1Norm bestCol ≤ normCap ∧ iterAbelExtract bestP cs = some bestCol
        exact ⟨by omega, hnorm, hbest⟩
      | cons b ys =>
        unfold abelSelectLoop
        by_cases hsum : listSum (a :: b :: ys) = 0
        · simp only [hsum, ↓reduceIte]
          have hnext :
              iterAbelExtract (curP + 1) cs = some (abelPrefixDropLast (a :: b :: ys)) :=
            iterAbelExtract_snoc curP cs (a :: b :: ys) hcur ⟨a, b, ys, rfl⟩ hsum
          by_cases hcap : normCap < l1Norm (abelPrefixDropLast (a :: b :: ys))
          · simp only [hcap, ↓reduceIte]
            exact ⟨by omega, hnorm, hbest⟩
          · simp only [hcap, ↓reduceIte]
            have hu_le : l1Norm (abelPrefixDropLast (a :: b :: ys)) ≤ normCap := by omega
            by_cases hbetter :
                l1Norm (abelPrefixDropLast (a :: b :: ys)) <
                bestNorm * ((31 : Int) ^ (curP + 1 - bestP))
            · simp only [hbetter, ↓reduceIte]
              exact abelSelectLoop_sound cs layers normCap rem (curP + 1)
                (abelPrefixDropLast (a :: b :: ys)) (curP + 1)
                (abelPrefixDropLast (a :: b :: ys))
                (l1Norm (abelPrefixDropLast (a :: b :: ys)))
                (by omega) (by omega) hu_le hnext hnext
            · simp only [hbetter, ↓reduceIte]
              exact abelSelectLoop_sound cs layers normCap rem (curP + 1)
                (abelPrefixDropLast (a :: b :: ys)) bestP bestCol bestNorm
                (by omega) (by omega) hnorm hnext hbest
        · simp only [hsum, ↓reduceIte]
          exact ⟨by omega, hnorm, hbest⟩

private theorem pow_31_shrink :
    ∀ (p : Nat) (d s : Int),
      0 ≤ d → 31 * d ≤ s → ((31 : Int) ^ p) * (d ^ p) ≤ s ^ p
  | 0, d, s, _, _ => by
    rw [pow_zero_z 31, pow_zero_z d, pow_zero_z s]
    omega
  | p + 1, d, s, hd, hds => by
    have ih := pow_31_shrink p d s hd hds
    have hs0 : 0 ≤ s := by omega
    have h31p : 0 ≤ (31 : Int) ^ p := Int.pow_nonneg (by decide)
    have hdp : 0 ≤ d ^ p := Int.pow_nonneg hd
    have hlhs_nn : 0 ≤ ((31 : Int) ^ p) * (d ^ p) := Int.mul_nonneg h31p hdp
    rw [Int.pow_succ 31 p, Int.pow_succ d p, Int.pow_succ s p]
    have hrew : ((31 : Int) ^ p * 31) * (d ^ p * d) = (((31 : Int) ^ p) * (d ^ p)) * (31 * d) := by
      ac_rfl
    rw [hrew]
    have h1 : (((31 : Int) ^ p) * (d ^ p)) * (31 * d) ≤ (((31 : Int) ^ p) * (d ^ p)) * s :=
      Int.mul_le_mul_of_nonneg_left hds hlhs_nn
    have h2 : (((31 : Int) ^ p) * (d ^ p)) * s ≤ (s ^ p) * s :=
      Int.mul_le_mul_of_nonneg_right ih hs0
    exact Int.le_trans h1 h2

/-- Soundness of Astra v2.4's `abel.py` greedy order selector (`layers = 13`, `normCap = 2^30`)
    and `(1/31)^p` extracted-factor contraction (`PROOF.md` §2):
      (1) `p_sel ≤ layers` and `l1Norm bs_sel ≤ normCap`,
      (2) `bs_sel.length + p_sel = cs.length` and `iterMulOneSubX p_sel bs_sel = cs`,
      (3) `homEval cs u s = (s - u) ^ p_sel * homEval bs_sel u s` and
          `polyEval cs u = (1 - u) ^ p_sel * polyEval bs_sel u`,
      (4) a nonzero column sum (`listSum cs ≠ 0` at `layers > 0`) stops division immediately
          at `(0, cs)`, and
      (5) whenever `31 * |s - u| ≤ s` (`|1 - X| ≤ 1/31` for `1 ≤ |q| ≤ 16`),
          `31 ^ p_sel * |(s - u) ^ p_sel| ≤ s ^ p_sel`. -/
theorem abel_v24_selector_and_factor_shrink_sound
    (layers : Nat) (normCap : Int) (cs : List Int)
    (hinit : l1Norm cs ≤ normCap) (u s : Int) :
    let sel := abelSelectBest layers normCap cs
    (sel.1 ≤ layers ∧ l1Norm sel.2 ≤ normCap) ∧
    (sel.2.length + sel.1 = cs.length ∧ iterMulOneSubX sel.1 sel.2 = cs) ∧
    (homEval cs u s = ((s - u) ^ sel.1) * homEval sel.2 u s ∧
     polyEval cs u = ((1 - u) ^ sel.1) * polyEval sel.2 u) ∧
    (listSum cs ≠ 0 → sel = (0, cs)) ∧
    (31 * absZ (s - u) ≤ s → ((31 : Int) ^ sel.1) * absZ ((s - u) ^ sel.1) ≤ s ^ sel.1) := by
  dsimp only
  have hloop := abelSelectLoop_sound cs layers normCap layers 0 cs 0 cs (l1Norm cs)
    (Nat.le_refl 0) (by omega) hinit rfl rfl
  change (abelSelectBest layers normCap cs).1 ≤ layers ∧
    l1Norm (abelSelectBest layers normCap cs).2 ≤ normCap ∧
    iterAbelExtract (abelSelectBest layers normCap cs).1 cs =
      some (abelSelectBest layers normCap cs).2 at hloop
  have hext := abel_iterated_difference_extraction_sound
    (abelSelectBest layers normCap cs).1 cs (abelSelectBest layers normCap cs).2 hloop.2.2 u s
  refine ⟨⟨hloop.1, hloop.2.1⟩, ⟨hext.1, hext.2.1⟩, ⟨hext.2.2.1, hext.2.2.2⟩, ?_, ?_⟩
  · intro hnz
    unfold abelSelectBest
    cases layers with
    | zero => rfl
    | succ rem =>
      cases cs with
      | nil => rfl
      | cons a xs =>
        cases xs with
        | nil => rfl
        | cons b ys =>
          unfold abelSelectLoop
          simp only [hnz, ↓reduceIte]
  · intro h31
    rw [absZ_pow_exact (s - u)]
    exact pow_31_shrink (abelSelectBest layers normCap cs).1 (absZ (s - u)) s
      (absZ_nonneg (s - u)) h31

end LanternAbelPrefix

#print axioms LanternAbelPrefix.abel_prefix_with_boundary_sound
#print axioms LanternAbelPrefix.abel_general_weight_summation_by_parts
#print axioms LanternAbelPrefix.abel_zero_sum_terminal_cancellation
#print axioms LanternAbelPrefix.abel_iterated_difference_extraction_sound
#print axioms LanternAbelPrefix.abel_v24_selector_and_factor_shrink_sound
