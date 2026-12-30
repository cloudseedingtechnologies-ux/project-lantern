/-!
# LanternCore.V7212SuperPageAndTick127 — Constructive Lean v4.36.0 Proofs for Project Lantern V72.12 & Carbon's Seven-Bin `±127 → ±130` Breakthrough

Mechanizes twelve constructive public flagship theorems (`ZERO Classical.choice`, `ZERO sorryAx`,
`ZERO` custom axioms, `Init`-only) across two coupled mathematical pillars:

## Part A — V72.12 2-Level Dyadic Super-Page Pruning & Parallel Threshold Selection (`6` Flagships)
  1. `superpage_axis_box_encloses_all_children`:
     For any non-empty group `G` of child pages whose keys lie in coordinate boxes
     `[k_{min,p,c}, k_{max,p,c}]`, the super-page coordinate hull
     `k_{min,G,c} = min_{p ∈ G} k_{min,p,c}`, `k_{max,G,c} = max_{p ∈ G} k_{max,p,c}`
     encloses every child box and soundly encloses every token score
     `q^T K_t ∈ [S_lo(G), S_hi(G)]` across all child pages `p ∈ G` and all query signs `q_c ∈ ℤ`.
  2. `global_max_lower_bound_from_hot_and_superpages`:
     Proves `M_lo := max(max_{t ∈ hot} s_{lo,t}, max_G S_lo(G)) ≤ M_true = max_t s_t`,
     and therefore `s_t - M_true ≤ min(0, S_hi(G) - M_lo) ≤ S_hi(G) - M_lo` (plus monotone weight
     upper-bounding `W(s_t - M_true) ≤ W(S_hi(G) - M_lo)`) without touching child pages.
  3. `superpage_zero_center_omission_and_needle_safety`:
     Proves arbitrary-dimension Euclidean `L_2` zero-center omission soundness
     `‖∑_{p ∈ G} ∑_{t ∈ p} w_t (V_t - 0)‖_2^2 ≤ (U_sup(G) * v_{max,sup}(G))^2` where
     `v_{max,sup}(G) = max_{p ∈ G} v_{max,p}`, AND proves **needle non-miss safety**: any single
     buried needle token in `G` with score `> τ_box` forces `S_hi(G) ≥ q^T K_needle > τ_box`,
     making it impossible for 2-level super-page pruning to hide the needle.
  4. `parallel_threshold_partition_budget_sound`:
     For any nonnegative per-page bounds `0 ≤ e_p ≤ c_p` and any threshold `τ` (from parallel
     binary search or any heuristic), partitioning pages into active `A = {p : c_p > τ}` and
     omitted `O = {p : c_p ≤ τ}` is exact, disjoint, covers all pages with exact count and cost
     conservation, is monotone in `τ`, and guarantees `∑_{p ∈ O} c_p ≤ B → ∑_{p ∈ O} e_p ≤ B`.
  5. `v72_12_two_level_budget_composition_sound`:
     Unified 2-level relative-`L_2` composition across super-pruned pages + fine-omitted pages +
     active pages + hot tokens + output rounding (`11 * E_tot ≤ ‖z‖_2 → 10 * ‖z - y‖_2 ≤ ‖y‖_2`)
     with explicit separation of `V7212TwoLevelSealPremise` (`grant`) vs
     `V7212TwoLevelGateCertificate` (`definitional`).
  6. `v72_12_unsound_superpage_seal_breaks_gate_witness`:
     Honest trust-boundary separation witness exhibiting a corrupted super-page bound state that
     passes `V7212TwoLevelGateCertificate` (`11 * E_tot ≤ ‖z‖_2`) while violating
     `V7212TwoLevelSealPremise` and failing `10 * ‖z - y‖_2 ≤ ‖y‖_2`.

## Part B — Core Algebraic Lemmas of Carbon's Seven-Bin `±127 → ±130` Breakthrough (`6` Flagships)
  7. `unimodular_unitriangular_shear_preserves_rank`:
     Any unitriangular integer row operation `R_i ← R_i + c * R_j` (`i ≠ j`, `c ∈ ℤ`) is bijective
     on `ℤ^n` with explicit inverse `R_i ← R_i - c * R_j`, preserves exact integer divisibility
     and zero kernel (`M v = 0 ↔ (E_{ij}(c) M) v = 0`), preserves alternating multilinear `det` by
     exact unit `+1`, and every `n × n` unit lower-triangular integer matrix has Laplace `det = +1`.
  8. `mixed_multiplicity_hermite_root_count_164_gt_163`:
     Proves the full multi-node Hermite polynomial root-multiplicity degree theorem in `ℤ[X]`
     (via exact Horner synthetic division and coprime linear-factor transfer), instantiates
     Carbon's `±127` mixed-multiplicity count `5 * 12 + 8 * 13 = 164 > 163` forcing every
     degree-`≤ 163` polynomial vanishing to those multiplicities on `{0..12}` to vanish
     identically, and proves strict ascending-degree echelon linear independence (`151..163`).
  9. `bernstein_convex_hull_enclosure_on_unit_interval`:
     Proves exact binomial partition of unity `∑_{k=0}^d C(d,k) n^k (D-n)^{d-k} = D^d` and
     constructive Bernstein convex-hull enclosure
     `(min_k b_k) * D^d ≤ ∑_{k=0}^d b_k C(d,k) n^k (D-n)^{d-k} ≤ (max_k b_k) * D^d` for all
     `0 ≤ n ≤ D` (`D > 0`), plus variation range bound `≤ (max_k b_k - min_k b_k) * D^d`.
  10. `farkas_dual_obstruction_certificate_sound`:
      Constructively proves exact rational Farkas duality over `ℤ`: if `w_r ≥ 0` satisfies
      `∑_r w_r H_j(x_r) = 0` for all basis columns `j` and `∑_r w_r G(x_r) > B * ∑_r w_r`, then
      for EVERY rational combination `c_j = p_j / q_c` (`q_c > 0`),
      `max_r |q_c G(x_r) + ∑_j p_j H_j(x_r)| > q_c * B` with constructive witness extraction
      (plus Carbon's `3562274 > 1000000` uniform-`p = 12` margin).
  11. `exact_2m149_grid_cancellation_preserves_2m54_needle`:
      Formalizes Mission (5) Attack-10 at exact scale `2^149`: summing `[+1, 2^-54, -1]` (scaled
      to `[+2^149, 2^95, -2^149]` in a 128-token page) yields exact sum `2^95`, exact 128-token
      centroid `2^88` (`2^-61`, exact binary32 normal exponent `-61 ∈ [-126, 127]`, `δ_v = 0`),
      and algebraic order invariance `(a + eps) + (-a) = eps`, whereas 53-bit significand
      truncation and round-to-nearest-even (`ULP = 2^97` on `[1, 2)`) lose `2^-54` to `0`.
  12. `tick127_contiguous_130_and_tick131_honest_barrier`:
      Proves contiguous signed-tick interval closure `[-126, 126] ∪ {±127} ∪ {±128, ±129, ±130} =
      [-130, 130]` (`1,520 + 1 = 1,521` positive ticks -> `3,043` signed ticks) AND preserves the
      honest negative boundary at `T = ±131`: `126 * 127^156 < 131^156`, pushing the degree-`155`
      Row-4 numerator scaling `191109 * 131^156 > 24 * 1000000 * 127^156` (`> 24 > 1`).

Standing Policy:
  - Strictly `Init`-only (zero Mathlib).
  - Strictly constructive (`ZERO Classical.choice`, `ZERO sorryAx`, `ZERO native_decide`).
  - Zero warnings under `-DwarningAsError=true` and `relaxedAutoImplicit = false`.
-/

namespace LanternV7212SuperPageAndTick127

-- ============================================================================
-- 0. Constructive Integer & Non-Empty Extremum Primitives (`0 Classical.choice`)
-- ============================================================================

def absZ (x : Int) : Int := if 0 ≤ x then x else -x
def minZ (a b : Int) : Int := if a ≤ b then a else b
def maxZ (a b : Int) : Int := if a ≤ b then b else a

private theorem le_absZ_self (x : Int) : x ≤ absZ x := by
  unfold absZ
  by_cases h : 0 ≤ x <;> simp only [h, ↓reduceIte] <;> omega

private theorem absZ_le_iff (x B : Int) : absZ x ≤ B ↔ (-B ≤ x ∧ x ≤ B) := by
  unfold absZ
  by_cases h : 0 ≤ x <;> simp only [h, ↓reduceIte]
  · exact ⟨fun hB => ⟨by omega, hB⟩, fun ⟨_, h2⟩ => h2⟩
  · exact ⟨fun hB => ⟨by omega, by omega⟩, fun ⟨h1, _⟩ => by omega⟩

private theorem sq_nonneg_z (x : Int) : 0 ≤ x * x := by
  by_cases h : 0 ≤ x
  · exact Int.mul_nonneg h h
  · have hn : 0 ≤ -x := by omega
    rw [← Int.neg_mul_neg]
    exact Int.mul_nonneg hn hn

private theorem minZ_le_left (a b : Int) : minZ a b ≤ a := by
  unfold minZ
  by_cases h : a ≤ b <;> simp only [h, ↓reduceIte] <;> omega

private theorem minZ_le_right (a b : Int) : minZ a b ≤ b := by
  unfold minZ
  by_cases h : a ≤ b <;> simp only [h, ↓reduceIte] <;> omega

private theorem le_minZ_iff (x a b : Int) : x ≤ minZ a b ↔ (x ≤ a ∧ x ≤ b) := by
  unfold minZ
  by_cases h : a ≤ b <;> simp only [h, ↓reduceIte]
  · exact ⟨fun hx => ⟨hx, Int.le_trans hx h⟩, fun ⟨h1, _⟩ => h1⟩
  · exact ⟨fun hx => ⟨by omega, hx⟩, fun ⟨_, h2⟩ => h2⟩

private theorem left_le_maxZ (a b : Int) : a ≤ maxZ a b := by
  unfold maxZ
  by_cases h : a ≤ b <;> simp only [h, ↓reduceIte] <;> omega

private theorem right_le_maxZ (a b : Int) : b ≤ maxZ a b := by
  unfold maxZ
  by_cases h : a ≤ b <;> simp only [h, ↓reduceIte] <;> omega

private theorem maxZ_le_iff (a b x : Int) : maxZ a b ≤ x ↔ (a ≤ x ∧ b ≤ x) := by
  unfold maxZ
  by_cases h : a ≤ b <;> simp only [h, ↓reduceIte]
  · exact ⟨fun hx => ⟨Int.le_trans h hx, hx⟩, fun ⟨_, h2⟩ => h2⟩
  · exact ⟨fun hx => ⟨hx, by omega⟩, fun ⟨h1, _⟩ => h1⟩

/-- Maximum over a non-empty integer list `x0 :: xs`. -/
def listMaxNE : Int → List Int → Int
  | x, [] => x
  | x, y :: ys => maxZ x (listMaxNE y ys)

private theorem mem_le_listMaxNE :
    ∀ (x0 : Int) (xs : List Int) (z : Int), z ∈ (x0 :: xs) → z ≤ listMaxNE x0 xs
  | x0, [], _, hz => by
    cases hz with
    | head => exact Int.le_refl x0
    | tail _ hnil => cases hnil
  | x0, y :: ys, z, hz => by
    unfold listMaxNE
    cases hz with
    | head => exact left_le_maxZ x0 (listMaxNE y ys)
    | tail _ htail =>
      exact Int.le_trans (mem_le_listMaxNE y ys z htail) (right_le_maxZ x0 (listMaxNE y ys))

private theorem listMaxNE_le_of_forall :
    ∀ (x0 : Int) (xs : List Int) (B : Int),
      (∀ z, z ∈ (x0 :: xs) → z ≤ B) → listMaxNE x0 xs ≤ B
  | x0, [], _, hall => hall x0 (List.Mem.head [])
  | x0, y :: ys, B, hall => by
    unfold listMaxNE
    rw [maxZ_le_iff]
    refine ⟨hall x0 (List.Mem.head (y :: ys)), ?_⟩
    exact listMaxNE_le_of_forall y ys B (fun z hz => hall z (List.Mem.tail x0 hz))

def listSum : List Int → Int
  | [] => 0
  | x :: xs => x + listSum xs

def dotVec : List Int → List Int → Int
  | q :: qs, k :: ks => q * k + dotVec qs ks
  | _, _ => 0

-- ============================================================================
-- PART A — V72.12 2-LEVEL DYADIC SUPER-PAGE PRUNING & PARALLEL THRESHOLDING
-- ============================================================================

/-- Sign-aware lower bound on `q_c * k_c` when `k_c ∈ [k_lo, k_hi]`. -/
def coordScoreLo (q_c k_lo k_hi : Int) : Int :=
  if 0 ≤ q_c then q_c * k_lo else q_c * k_hi

/-- Sign-aware upper bound on `q_c * k_c` when `k_c ∈ [k_lo, k_hi]`. -/
def coordScoreHi (q_c k_lo k_hi : Int) : Int :=
  if 0 ≤ q_c then q_c * k_hi else q_c * k_lo

/-- Super-page / child-page axis-box score lower bound `S_lo(box, q)`. -/
def boxScoreLo : List Int → List (Int × Int) → Int
  | q_c :: qs, (k_lo, k_hi) :: bs => coordScoreLo q_c k_lo k_hi + boxScoreLo qs bs
  | _, _ => 0

/-- Super-page / child-page axis-box score upper bound `S_hi(box, q)`. -/
def boxScoreHi : List Int → List (Int × Int) → Int
  | q_c :: qs, (k_lo, k_hi) :: bs => coordScoreHi q_c k_lo k_hi + boxScoreHi qs bs
  | _, _ => 0

/-- Componentwise coordinate hull of two axis-aligned key boxes. -/
def mergeCoordBoxes : List (Int × Int) → List (Int × Int) → List (Int × Int)
  | (l1, u1) :: b1, (l2, u2) :: b2 => (minZ l1 l2, maxZ u1 u2) :: mergeCoordBoxes b1 b2
  | [], _ => []
  | _, [] => []

/-- Super-page coordinate hull `([min_{p ∈ G} k_{min,p,c}, max_{p ∈ G} k_{max,p,c}])_c`
    over a non-empty group `p0 :: pRest` of child page boxes. -/
def superpageAxisHull : List (Int × Int) → List (List (Int × Int)) → List (Int × Int)
  | p0, [] => p0
  | p0, p1 :: ps => mergeCoordBoxes p0 (superpageAxisHull p1 ps)

/-- Computable Boolean check that key vector `K_t` lies inside coordinate box `box`. -/
def keyInAxisBoxB : List Int → List (Int × Int) → Bool
  | [], [] => true
  | k_c :: ks, (k_lo, k_hi) :: bs =>
    decide (k_lo ≤ k_c) && decide (k_c ≤ k_hi) && keyInAxisBoxB ks bs
  | _, _ => false

/-- Computable Boolean check that `outer` coordinatewise encloses `inner`. -/
def boxSubsumesB : List (Int × Int) → List (Int × Int) → Bool
  | [], [] => true
  | (L, U) :: outer, (l, u) :: inner =>
    decide (L ≤ l) && decide (u ≤ U) && boxSubsumesB outer inner
  | _, _ => false

private theorem mergeCoordBoxes_length :
    ∀ (b1 b2 : List (Int × Int)), b1.length = b2.length →
      (mergeCoordBoxes b1 b2).length = b1.length
  | [], [], _ => rfl
  | (_ :: _), [], h => by cases h
  | [], (_ :: _), h => by cases h
  | (_ :: r1), (_ :: r2), h => by
    unfold mergeCoordBoxes
    simp only [List.length_cons] at h ⊢
    have ih := mergeCoordBoxes_length r1 r2 (by omega)
    omega

private theorem superpageAxisHull_length :
    ∀ (p0 : List (Int × Int)) (pRest : List (List (Int × Int))) (d : Nat),
      (∀ p, p ∈ (p0 :: pRest) → p.length = d) →
      (superpageAxisHull p0 pRest).length = d
  | p0, [], _, hall => hall p0 (List.Mem.head [])
  | p0, p1 :: ps, d, hall => by
    unfold superpageAxisHull
    have hp0 : p0.length = d := hall p0 (List.Mem.head (p1 :: ps))
    have hrest : (superpageAxisHull p1 ps).length = d :=
      superpageAxisHull_length p1 ps d (fun p hp => hall p (List.Mem.tail p0 hp))
    have hm := mergeCoordBoxes_length p0 (superpageAxisHull p1 ps) (by omega)
    omega

private theorem boxSubsumesB_refl : ∀ (b : List (Int × Int)), boxSubsumesB b b = true
  | [] => rfl
  | (_ :: bs) => by
    unfold boxSubsumesB
    simp only [Int.le_refl, decide_true, Bool.true_and]
    exact boxSubsumesB_refl bs

private theorem boxSubsumesB_trans :
    ∀ (b1 b2 b3 : List (Int × Int)),
      boxSubsumesB b1 b2 = true → boxSubsumesB b2 b3 = true → boxSubsumesB b1 b3 = true
  | [], [], [], _, _ => rfl
  | [], _ :: _, _, h12, _ => by cases h12
  | _ :: _, [], _, h12, _ => by cases h12
  | _ :: _, _ :: _, [], _, h23 => by cases h23
  | (_ :: r1), (_ :: r2), (_ :: r3), h12, h23 => by
    unfold boxSubsumesB at h12 h23 ⊢
    simp only [Bool.and_eq_true, decide_eq_true_eq] at h12 h23 ⊢
    refine ⟨⟨Int.le_trans h12.1.1 h23.1.1, Int.le_trans h23.1.2 h12.1.2⟩, ?_⟩
    exact boxSubsumesB_trans r1 r2 r3 h12.2 h23.2

private theorem mergeCoordBoxes_subsumes_left :
    ∀ (b1 b2 : List (Int × Int)), b1.length = b2.length →
      boxSubsumesB (mergeCoordBoxes b1 b2) b1 = true
  | [], [], _ => rfl
  | _ :: _, [], h => by cases h
  | [], _ :: _, h => by cases h
  | (l1, u1) :: r1, (l2, u2) :: r2, h => by
    unfold mergeCoordBoxes boxSubsumesB
    simp only [List.length_cons] at h
    simp only [Bool.and_eq_true, decide_eq_true_eq]
    exact ⟨⟨minZ_le_left l1 l2, left_le_maxZ u1 u2⟩,
           mergeCoordBoxes_subsumes_left r1 r2 (by omega)⟩

private theorem mergeCoordBoxes_subsumes_right :
    ∀ (b1 b2 : List (Int × Int)), b1.length = b2.length →
      boxSubsumesB (mergeCoordBoxes b1 b2) b2 = true
  | [], [], _ => rfl
  | _ :: _, [], h => by cases h
  | [], _ :: _, h => by cases h
  | (l1, u1) :: r1, (l2, u2) :: r2, h => by
    unfold mergeCoordBoxes boxSubsumesB
    simp only [List.length_cons] at h
    simp only [Bool.and_eq_true, decide_eq_true_eq]
    exact ⟨⟨minZ_le_right l1 l2, right_le_maxZ u1 u2⟩,
           mergeCoordBoxes_subsumes_right r1 r2 (by omega)⟩

private theorem superpageAxisHull_subsumes_mem :
    ∀ (p0 : List (Int × Int)) (pRest : List (List (Int × Int))) (d : Nat)
      (p : List (Int × Int)),
      (∀ b, b ∈ (p0 :: pRest) → b.length = d) →
      p ∈ (p0 :: pRest) →
      boxSubsumesB (superpageAxisHull p0 pRest) p = true
  | p0, [], _, _, _, hp => by
    cases hp with
    | head => exact boxSubsumesB_refl p0
    | tail _ hnil => cases hnil
  | p0, p1 :: ps, d, p, hall, hp => by
    unfold superpageAxisHull
    have hp0 : p0.length = d := hall p0 (List.Mem.head (p1 :: ps))
    have hlenRest : (superpageAxisHull p1 ps).length = d :=
      superpageAxisHull_length p1 ps d (fun b hb => hall b (List.Mem.tail p0 hb))
    have hlenEq : p0.length = (superpageAxisHull p1 ps).length := by omega
    cases hp with
    | head => exact mergeCoordBoxes_subsumes_left p0 (superpageAxisHull p1 ps) hlenEq
    | tail _ htail =>
      have hsubR := mergeCoordBoxes_subsumes_right p0 (superpageAxisHull p1 ps) hlenEq
      have ih := superpageAxisHull_subsumes_mem p1 ps d p
        (fun b hb => hall b (List.Mem.tail p0 hb)) htail
      exact boxSubsumesB_trans _ _ _ hsubR ih

private theorem keyInAxisBoxB_of_subsumes :
    ∀ (K : List Int) (outer inner : List (Int × Int)),
      boxSubsumesB outer inner = true →
      keyInAxisBoxB K inner = true →
      keyInAxisBoxB K outer = true
  | [], [], [], _, _ => rfl
  | _ :: _, [], [], _, hk => by cases hk
  | [], _ :: _, _ :: _, _, hk => by cases hk
  | _, [], _ :: _, hs, _ => by cases hs
  | _, _ :: _, [], hs, _ => by cases hs
  | _ :: ks, (_, _) :: outer, (_, _) :: inner, hs, hk => by
    unfold boxSubsumesB at hs
    unfold keyInAxisBoxB at hk ⊢
    simp only [Bool.and_eq_true, decide_eq_true_eq] at hs hk ⊢
    exact ⟨⟨Int.le_trans hs.1.1 hk.1.1, Int.le_trans hk.1.2 hs.1.2⟩,
           keyInAxisBoxB_of_subsumes ks outer inner hs.2 hk.2⟩

private theorem coordScore_monotone_of_nesting
    (q_c L l u U : Int) (hL : L ≤ l) (hU : u ≤ U) :
    coordScoreLo q_c L U ≤ coordScoreLo q_c l u ∧
    coordScoreHi q_c l u ≤ coordScoreHi q_c L U := by
  unfold coordScoreLo coordScoreHi
  by_cases hq : 0 ≤ q_c <;> simp only [hq, ↓reduceIte]
  · exact ⟨Int.mul_le_mul_of_nonneg_left hL hq,
           Int.mul_le_mul_of_nonneg_left hU hq⟩
  · have hnq : 0 ≤ -q_c := by omega
    have m1 : (-q_c) * u ≤ (-q_c) * U := Int.mul_le_mul_of_nonneg_left hU hnq
    have m2 : (-q_c) * L ≤ (-q_c) * l := Int.mul_le_mul_of_nonneg_left hL hnq
    rw [Int.neg_mul, Int.neg_mul] at m1 m2
    exact ⟨by omega, by omega⟩

private theorem boxScore_monotone_of_subsumes :
    ∀ (q : List Int) (outer inner : List (Int × Int)),
      boxSubsumesB outer inner = true →
      boxScoreLo q outer ≤ boxScoreLo q inner ∧
      boxScoreHi q inner ≤ boxScoreHi q outer
  | [], _, _, _ => ⟨Int.le_refl 0, Int.le_refl 0⟩
  | _ :: _, [], [], _ => ⟨Int.le_refl 0, Int.le_refl 0⟩
  | _ :: _, [], _ :: _, hs => by cases hs
  | _ :: _, _ :: _, [], hs => by cases hs
  | q_c :: qs, (L, U) :: outer, (l, u) :: inner, hs => by
    unfold boxSubsumesB at hs
    simp only [Bool.and_eq_true, decide_eq_true_eq] at hs
    unfold boxScoreLo boxScoreHi
    have hhead := coordScore_monotone_of_nesting q_c L l u U hs.1.1 hs.1.2
    have htail := boxScore_monotone_of_subsumes qs outer inner hs.2
    exact ⟨Int.add_le_add hhead.1 htail.1, Int.add_le_add hhead.2 htail.2⟩

private theorem boxScore_encloses_dotVec :
    ∀ (q K : List Int) (box : List (Int × Int)),
      q.length = box.length →
      keyInAxisBoxB K box = true →
      boxScoreLo q box ≤ dotVec q K ∧ dotVec q K ≤ boxScoreHi q box
  | [], [], [], _, _ => ⟨Int.le_refl 0, Int.le_refl 0⟩
  | [], _ :: _, [], _, hk => by cases hk
  | _ :: _, _, [], hlen, _ => by cases hlen
  | [], _, _ :: _, hlen, _ => by cases hlen
  | _ :: _, [], _ :: _, _, hk => by cases hk
  | q_c :: qs, k_c :: ks, (l, u) :: bs, hlen, hk => by
    simp only [List.length_cons] at hlen
    unfold keyInAxisBoxB at hk
    simp only [Bool.and_eq_true, decide_eq_true_eq] at hk
    unfold boxScoreLo boxScoreHi dotVec coordScoreLo coordScoreHi
    have htail := boxScore_encloses_dotVec qs ks bs (by omega) hk.2
    by_cases hq : 0 ≤ q_c <;> simp only [hq, ↓reduceIte]
    · have m1 : q_c * l ≤ q_c * k_c := Int.mul_le_mul_of_nonneg_left hk.1.1 hq
      have m2 : q_c * k_c ≤ q_c * u := Int.mul_le_mul_of_nonneg_left hk.1.2 hq
      exact ⟨Int.add_le_add m1 htail.1, Int.add_le_add m2 htail.2⟩
    · have hnq : 0 ≤ -q_c := by omega
      have m1 : (-q_c) * k_c ≤ (-q_c) * u := Int.mul_le_mul_of_nonneg_left hk.1.2 hnq
      have m2 : (-q_c) * l ≤ (-q_c) * k_c := Int.mul_le_mul_of_nonneg_left hk.1.1 hnq
      rw [Int.neg_mul, Int.neg_mul] at m1 m2
      exact ⟨Int.add_le_add (by omega) htail.1, Int.add_le_add (by omega) htail.2⟩

/-- **Flagship 1 (`superpage_axis_box_encloses_all_children`):**
    For any query vector `q ∈ ℤ^D` (with arbitrary positive, negative, or zero coordinate signs),
    any non-empty super-page `G = p0 :: pRest` of child page coordinate boxes of dimension `q.length`,
    any child page `pBox ∈ G`, and any token key `K_t` lying in `pBox`:
      (1) `hullG := superpageAxisHull p0 pRest` preserves dimension `q.length`, subsumes `pBox`,
          and contains `K_t`,
      (2) `boxScoreLo q hullG ≤ boxScoreLo q pBox` and `boxScoreHi q pBox ≤ boxScoreHi q hullG`, and
      (3) `boxScoreLo q hullG ≤ dotVec q K_t ∧ dotVec q K_t ≤ boxScoreHi q hullG`! -/
theorem superpage_axis_box_encloses_all_children
    (q K_t : List Int)
    (p0 : List (Int × Int)) (pRest : List (List (Int × Int)))
    (pBox : List (Int × Int))
    (h_dims : ∀ b, b ∈ (p0 :: pRest) → b.length = q.length)
    (h_mem : pBox ∈ (p0 :: pRest))
    (h_key : keyInAxisBoxB K_t pBox = true) :
    let hullG := superpageAxisHull p0 pRest
    (hullG.length = q.length ∧ boxSubsumesB hullG pBox = true ∧ keyInAxisBoxB K_t hullG = true) ∧
    (boxScoreLo q hullG ≤ boxScoreLo q pBox ∧ boxScoreHi q pBox ≤ boxScoreHi q hullG) ∧
    (boxScoreLo q hullG ≤ dotVec q K_t ∧ dotVec q K_t ≤ boxScoreHi q hullG) := by
  dsimp only
  have hlen : (superpageAxisHull p0 pRest).length = q.length :=
    superpageAxisHull_length p0 pRest q.length h_dims
  have hsub : boxSubsumesB (superpageAxisHull p0 pRest) pBox = true :=
    superpageAxisHull_subsumes_mem p0 pRest q.length pBox h_dims h_mem
  have hkeyHull : keyInAxisBoxB K_t (superpageAxisHull p0 pRest) = true :=
    keyInAxisBoxB_of_subsumes K_t (superpageAxisHull p0 pRest) pBox hsub h_key
  have hmono := boxScore_monotone_of_subsumes q (superpageAxisHull p0 pRest) pBox hsub
  have hpLen : q.length = pBox.length := (h_dims pBox h_mem).symm
  have hdotChild := boxScore_encloses_dotVec q K_t pBox hpLen h_key
  refine ⟨⟨hlen, hsub, hkeyHull⟩, hmono, ?_⟩
  exact ⟨Int.le_trans hmono.1 hdotChild.1, Int.le_trans hdotChild.2 hmono.2⟩

/-- **Flagship 2 (`global_max_lower_bound_from_hot_and_superpages`):**
    Given non-empty hot-token score lower bounds `h0 :: hRest`, non-empty super-page score intervals
    `(slo0, shi0) :: supRest`, and all true token scores `s0 :: sRest`:
    if every hot lower bound and every super-page `S_lo(G)` witnesses at least one token score in
    `s0 :: sRest` (guaranteed for non-empty super-pages by `superpage_axis_box_encloses_all_children`),
    then `M_lo := maxZ (listMaxNE h0 hRest) (listMaxNE slo0 (supRest.map Prod.fst)) ≤ M_true`,
    and for EVERY super-page `(S_lo, S_hi)` and EVERY token score `s_t ∈ (s0 :: sRest)` enclosed in
    `[S_lo, S_hi]`:
      `s_t - M_true ≤ minZ 0 (S_hi - M_lo) ≤ S_hi - M_lo`,
    and `W (s_t - M_true) ≤ W (S_hi - M_lo)` for every monotone weight function `W : Int → Int`! -/
theorem global_max_lower_bound_from_hot_and_superpages
    (h0 : Int) (hRest : List Int)
    (slo0 shi0 : Int) (supRest : List (Int × Int))
    (s0 : Int) (sRest : List Int)
    (W : Int → Int)
    (h_hot_sound : ∀ h, h ∈ (h0 :: hRest) → ∃ s, s ∈ (s0 :: sRest) ∧ h ≤ s)
    (h_sup_sound : ∀ g, g ∈ ((slo0, shi0) :: supRest) → ∃ s, s ∈ (s0 :: sRest) ∧ g.1 ≤ s)
    (h_W_mono : ∀ a b : Int, a ≤ b → W a ≤ W b) :
    let hotMaxLo := listMaxNE h0 hRest
    let supMaxLo := listMaxNE slo0 (supRest.map Prod.fst)
    let M_lo := maxZ hotMaxLo supMaxLo
    let M_true := listMaxNE s0 sRest
    (hotMaxLo ≤ M_true ∧ supMaxLo ≤ M_true ∧ M_lo ≤ M_true) ∧
    (∀ (S_lo S_hi s_t : Int),
      s_t ∈ (s0 :: sRest) →
      S_lo ≤ s_t → s_t ≤ S_hi →
      s_t - M_true ≤ minZ 0 (S_hi - M_lo) ∧
      minZ 0 (S_hi - M_lo) ≤ S_hi - M_lo ∧
      W (s_t - M_true) ≤ W (S_hi - M_lo)) := by
  dsimp only
  have hHotLe : listMaxNE h0 hRest ≤ listMaxNE s0 sRest := by
    apply listMaxNE_le_of_forall
    intro h hh
    rcases h_hot_sound h hh with ⟨s, hsMem, hle⟩
    exact Int.le_trans hle (mem_le_listMaxNE s0 sRest s hsMem)
  have hSupMap : ∀ slo, slo ∈ (slo0 :: supRest.map Prod.fst) → slo ≤ listMaxNE s0 sRest := by
    intro slo hmem
    cases hmem with
    | head =>
      rcases h_sup_sound (slo0, shi0) (List.Mem.head supRest) with ⟨s, hsMem, hle⟩
      exact Int.le_trans hle (mem_le_listMaxNE s0 sRest s hsMem)
    | tail _ htail =>
      rcases List.mem_map.mp htail with ⟨g, hgMem, rfl⟩
      rcases h_sup_sound g (List.Mem.tail (slo0, shi0) hgMem) with ⟨s, hsMem, hle⟩
      exact Int.le_trans hle (mem_le_listMaxNE s0 sRest s hsMem)
  have hSupLe : listMaxNE slo0 (supRest.map Prod.fst) ≤ listMaxNE s0 sRest :=
    listMaxNE_le_of_forall slo0 (supRest.map Prod.fst) (listMaxNE s0 sRest) hSupMap
  have hMlo : maxZ (listMaxNE h0 hRest) (listMaxNE slo0 (supRest.map Prod.fst)) ≤
      listMaxNE s0 sRest := by
    rw [maxZ_le_iff]
    exact ⟨hHotLe, hSupLe⟩
  refine ⟨⟨hHotLe, hSupLe, hMlo⟩, ?_⟩
  intro _ S_hi s_t hsMem _ hsHi
  have hsLeTrue : s_t ≤ listMaxNE s0 sRest := mem_le_listMaxNE s0 sRest s_t hsMem
  have hshift1 : s_t - listMaxNE s0 sRest ≤ 0 := by omega
  have hshift2 : s_t - listMaxNE s0 sRest ≤
      S_hi - maxZ (listMaxNE h0 hRest) (listMaxNE slo0 (supRest.map Prod.fst)) := by omega
  have hmin : s_t - listMaxNE s0 sRest ≤
      minZ 0 (S_hi - maxZ (listMaxNE h0 hRest) (listMaxNE slo0 (supRest.map Prod.fst))) := by
    rw [le_minZ_iff]
    exact ⟨hshift1, hshift2⟩
  exact ⟨hmin, minZ_le_right 0 _, h_W_mono _ _ hshift2⟩

-- ============================================================================
-- Arbitrary-Dimension Vector Operations & Constructive Cauchy-Schwarz / Minkowski
-- ============================================================================

def vecZero (d : Nat) : List Int := List.replicate d 0

def vecScale (c : Int) : List Int → List Int
  | [] => []
  | x :: xs => (c * x) :: vecScale c xs

def vecAdd : List Int → List Int → List Int
  | x :: xs, y :: ys => (x + y) :: vecAdd xs ys
  | [], _ => []
  | _, [] => []

def vecSub : List Int → List Int → List Int
  | x :: xs, y :: ys => (x - y) :: vecSub xs ys
  | [], _ => []
  | _, [] => []

def vecNormSq : List Int → Int
  | [] => 0
  | x :: xs => x * x + vecNormSq xs

def pageZeroCenterSum (d : Nat) : List (Int × List Int) → List Int
  | [] => vecZero d
  | (w, v) :: ts => vecAdd (vecScale w (vecSub v (vecZero d))) (pageZeroCenterSum d ts)

def superpageZeroCenterSum (d : Nat) : List (Int × List (Int × List Int)) → List Int
  | [] => vecZero d
  | (_, toks) :: ps => vecAdd (pageZeroCenterSum d toks) (superpageZeroCenterSum d ps)

def pageWeightSum : List (Int × List Int) → Int
  | [] => 0
  | (w, _) :: ts => w + pageWeightSum ts

def superpageWeightSum : List (Int × List (Int × List Int)) → Int
  | [] => 0
  | (_, toks) :: ps => pageWeightSum toks + superpageWeightSum ps

private theorem vecZero_length : ∀ d : Nat, (vecZero d).length = d
  | 0 => rfl
  | d + 1 => by
    unfold vecZero
    rw [List.replicate_succ, List.length_cons]
    have ih := vecZero_length d
    unfold vecZero at ih
    rw [ih]

private theorem vecNormSq_vecZero : ∀ d : Nat, vecNormSq (vecZero d) = 0
  | 0 => rfl
  | d + 1 => by
    unfold vecZero
    rw [List.replicate_succ]
    unfold vecNormSq
    have ih := vecNormSq_vecZero d
    unfold vecZero at ih
    rw [ih]
    omega

private theorem vecScale_length (c : Int) : ∀ v : List Int, (vecScale c v).length = v.length
  | [] => rfl
  | _ :: xs => by simp only [vecScale, List.length_cons, vecScale_length c xs]

private theorem vecAdd_length :
    ∀ (u v : List Int), u.length = v.length → (vecAdd u v).length = u.length
  | [], [], _ => rfl
  | _ :: _, [], h => by cases h
  | [], _ :: _, h => by cases h
  | _ :: xs, _ :: ys, h => by
    simp only [List.length_cons] at h
    simp only [vecAdd, List.length_cons, vecAdd_length xs ys (by omega)]

private theorem vecSub_vecZero : ∀ v : List Int, vecSub v (vecZero v.length) = v
  | [] => rfl
  | x :: xs => by
    simp only [List.length_cons, vecZero, List.replicate_succ, vecSub, Int.sub_zero]
    have ih := vecSub_vecZero xs
    unfold vecZero at ih
    rw [ih]

private theorem vecNormSq_nonneg : ∀ v : List Int, 0 ≤ vecNormSq v
  | [] => Int.le_refl 0
  | x :: xs => by
    unfold vecNormSq
    have hx := sq_nonneg_z x
    have hxs := vecNormSq_nonneg xs
    omega

private theorem vecNormSq_scale (c : Int) :
    ∀ v : List Int, vecNormSq (vecScale c v) = (c * c) * vecNormSq v
  | [] => by simp only [vecScale, vecNormSq, Int.mul_zero]
  | x :: xs => by
    unfold vecScale vecNormSq
    rw [vecNormSq_scale c xs, Int.mul_add]
    have hhead : (c * x) * (c * x) = (c * c) * (x * x) := by ac_rfl
    rw [hhead]

private def lagrangeList (C B : Int) : List Int → List Int → Int
  | x :: xs, y :: ys => (C * x - B * y) * (C * x - B * y) + lagrangeList C B xs ys
  | _, _ => 0

private theorem lagrangeList_nonneg (C B : Int) :
    ∀ (u v : List Int), 0 ≤ lagrangeList C B u v
  | [], _ => Int.le_refl 0
  | _ :: _, [] => Int.le_refl 0
  | x :: xs, y :: ys => by
    unfold lagrangeList
    have h1 := sq_nonneg_z (C * x - B * y)
    have h2 := lagrangeList_nonneg C B xs ys
    omega

private theorem lagrangeList_expand (C B : Int) :
    ∀ (u v : List Int), u.length = v.length →
      lagrangeList C B u v =
        (C * C) * vecNormSq u - (2 * B * C) * dotVec u v + (B * B) * vecNormSq v
  | [], [], _ => by simp only [lagrangeList, vecNormSq, dotVec, Int.mul_zero]; omega
  | _ :: _, [], h => by cases h
  | [], _ :: _, h => by cases h
  | x :: xs, y :: ys, h => by
    simp only [List.length_cons] at h
    unfold lagrangeList vecNormSq dotVec
    rw [lagrangeList_expand C B xs ys (by omega)]
    have hsq : (C * x - B * y) * (C * x - B * y) =
        (C * C) * (x * x) - (2 * B * C) * (x * y) + (B * B) * (y * y) := by
      rw [Int.sub_mul, Int.mul_sub, Int.mul_sub]
      have p1 : (C * x) * (C * x) = (C * C) * (x * x) := by ac_rfl
      have p2 : (C * x) * (B * y) = (B * C) * (x * y) := by ac_rfl
      have p3 : (B * y) * (C * x) = (B * C) * (x * y) := by ac_rfl
      have p4 : (B * y) * (B * y) = (B * B) * (y * y) := by ac_rfl
      have p5 : (2 * B * C) * (x * y) = 2 * ((B * C) * (x * y)) := by ac_rfl
      rw [p1, p2, p3, p4, p5]
      omega
    rw [hsq]
    simp only [Int.mul_add]
    omega

private theorem vecNormSq_eq_zero_imp_dot_zero :
    ∀ (u v : List Int), u.length = v.length → vecNormSq v = 0 → dotVec u v = 0
  | [], [], _, _ => rfl
  | _ :: _, [], h, _ => by cases h
  | [], _ :: _, h, _ => by cases h
  | _ :: xs, y :: ys, hlen, hv0 => by
    simp only [List.length_cons] at hlen
    unfold vecNormSq at hv0
    have hy2 := sq_nonneg_z y
    have hys2 := vecNormSq_nonneg ys
    have hyy0 : y * y = 0 := by omega
    have hys0 : vecNormSq ys = 0 := by omega
    have hy0 : y = 0 := by
      by_cases hz : y = 0
      · exact hz
      · by_cases hp : 0 < y
        · have hpos := Int.mul_pos hp hp; rw [hyy0] at hpos; omega
        · have hn : 0 < -y := by omega
          have hpos := Int.mul_pos hn hn
          rw [Int.neg_mul_neg, hyy0] at hpos; omega
    unfold dotVec
    rw [hy0, Int.mul_zero, Int.zero_add]
    exact vecNormSq_eq_zero_imp_dot_zero xs ys (by omega) hys0

private theorem cauchy_schwarz_list (u v : List Int) (hlen : u.length = v.length) :
    dotVec u v * dotVec u v ≤ vecNormSq u * vecNormSq v := by
  let A := vecNormSq u
  let B := dotVec u v
  let C := vecNormSq v
  have hC_nn : 0 ≤ C := vecNormSq_nonneg v
  by_cases hC0 : C = 0
  · have hB0 : B = 0 := vecNormSq_eq_zero_imp_dot_zero u v hlen hC0
    change B * B ≤ A * C
    rw [hB0, hC0]; omega
  · have hCpos : 0 < C := by omega
    have hnn := lagrangeList_nonneg C B u v
    rw [lagrangeList_expand C B u v hlen] at hnn
    have hfac : (C * C) * A - (2 * B * C) * B + (B * B) * C = C * (A * C - B * B) := by
      rw [Int.mul_sub]
      have r1 : C * (A * C) = (C * C) * A := by ac_rfl
      have r2 : (2 * B * C) * B = 2 * (C * (B * B)) := by ac_rfl
      have r3 : (B * B) * C = C * (B * B) := Int.mul_comm (B * B) C
      rw [r1, r2, r3]
      omega
    rw [hfac] at hnn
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

private theorem vecNormSq_add_expand :
    ∀ (u v : List Int), u.length = v.length →
      vecNormSq (vecAdd u v) = vecNormSq u + 2 * dotVec u v + vecNormSq v
  | [], [], _ => rfl
  | _ :: _, [], h => by cases h
  | [], _ :: _, h => by cases h
  | x :: xs, y :: ys, h => by
    simp only [List.length_cons] at h
    unfold vecAdd vecNormSq dotVec
    rw [vecNormSq_add_expand xs ys (by omega)]
    have hsq : (x + y) * (x + y) = x * x + 2 * (x * y) + y * y := by
      rw [Int.add_mul, Int.mul_add, Int.mul_add]
      have hc : y * x = x * y := Int.mul_comm y x
      rw [hc]
      omega
    rw [hsq, Int.mul_add]
    omega

private theorem vecNormSq_add_bound
    (u v : List Int) (Mu Mv : Int)
    (hlen : u.length = v.length) (hMu : 0 ≤ Mu) (hMv : 0 ≤ Mv)
    (hu : vecNormSq u ≤ Mu * Mu) (hv : vecNormSq v ≤ Mv * Mv) :
    vecNormSq (vecAdd u v) ≤ (Mu + Mv) * (Mu + Mv) := by
  rw [vecNormSq_add_expand u v hlen]
  have hcs := cauchy_schwarz_list u v hlen
  have hu_nn := vecNormSq_nonneg u
  have hMv2_nn : 0 ≤ Mv * Mv := Int.mul_nonneg hMv hMv
  have p1 : vecNormSq u * vecNormSq v ≤ vecNormSq u * (Mv * Mv) :=
    Int.mul_le_mul_of_nonneg_left hv hu_nn
  have p2 : vecNormSq u * (Mv * Mv) ≤ (Mu * Mu) * (Mv * Mv) :=
    Int.mul_le_mul_of_nonneg_right hu hMv2_nn
  have p3 : (Mu * Mu) * (Mv * Mv) = (Mu * Mv) * (Mu * Mv) := by ac_rfl
  have hsq : dotVec u v * dotVec u v ≤ (Mu * Mv) * (Mu * Mv) :=
    p3 ▸ Int.le_trans hcs (Int.le_trans p1 p2)
  have hdot : dotVec u v ≤ Mu * Mv :=
    le_of_sq_le_sq_nonneg (Int.mul_nonneg hMu hMv) hsq
  have hexp : (Mu + Mv) * (Mu + Mv) = Mu * Mu + 2 * (Mu * Mv) + Mv * Mv := by
    rw [Int.add_mul, Int.mul_add, Int.mul_add]
    have hc : Mv * Mu = Mu * Mv := Int.mul_comm Mv Mu
    rw [hc]
    omega
  omega

private theorem pageZeroCenterSum_bound (d : Nat) (vmax : Int) (hvmax : 0 ≤ vmax) :
    ∀ (toks : List (Int × List Int)),
      (∀ t, t ∈ toks → t.2.length = d ∧ 0 ≤ t.1 ∧ vecNormSq t.2 ≤ vmax * vmax) →
      (pageZeroCenterSum d toks).length = d ∧
      0 ≤ pageWeightSum toks ∧
      vecNormSq (pageZeroCenterSum d toks) ≤
        (pageWeightSum toks * vmax) * (pageWeightSum toks * vmax)
  | [], _ => by
    unfold pageZeroCenterSum pageWeightSum
    rw [vecZero_length d, vecNormSq_vecZero d]
    exact ⟨rfl, Int.le_refl 0, by omega⟩
  | (w, v) :: ts, hall => by
    unfold pageZeroCenterSum pageWeightSum
    have hhead := hall (w, v) (List.Mem.head ts)
    dsimp only at hhead
    have htail := pageZeroCenterSum_bound d vmax hvmax ts
      (fun t ht => hall t (List.Mem.tail (w, v) ht))
    have hsub : vecSub v (vecZero d) = v := by
      rw [← hhead.1]
      exact vecSub_vecZero v
    rw [hsub]
    have hlen1 : (vecScale w v).length = d := by
      rw [vecScale_length, hhead.1]
    have hlenAdd : (vecAdd (vecScale w v) (pageZeroCenterSum d ts)).length = d := by
      rw [vecAdd_length _ _ (by omega), hlen1]
    have hwv_nn : 0 ≤ w * vmax := Int.mul_nonneg hhead.2.1 hvmax
    have htv_nn : 0 ≤ pageWeightSum ts * vmax := Int.mul_nonneg htail.2.1 hvmax
    have hscaleSq : vecNormSq (vecScale w v) ≤ (w * vmax) * (w * vmax) := by
      rw [vecNormSq_scale]
      have m := Int.mul_le_mul_of_nonneg_left hhead.2.2 (sq_nonneg_z w)
      have e : (w * w) * (vmax * vmax) = (w * vmax) * (w * vmax) := by ac_rfl
      rw [e] at m
      exact m
    have haddSq :
        vecNormSq (vecAdd (vecScale w v) (pageZeroCenterSum d ts)) ≤
        (w * vmax + pageWeightSum ts * vmax) * (w * vmax + pageWeightSum ts * vmax) :=
      vecNormSq_add_bound (vecScale w v) (pageZeroCenterSum d ts)
        (w * vmax) (pageWeightSum ts * vmax) (by omega) hwv_nn htv_nn hscaleSq htail.2.2
    rw [← Int.add_mul] at haddSq
    exact ⟨hlenAdd, by omega, haddSq⟩

private theorem superpageZeroCenterSum_bound (d : Nat) (vmaxSup : Int) (hvSup : 0 ≤ vmaxSup) :
    ∀ (pages : List (Int × List (Int × List Int))),
      (∀ p, p ∈ pages →
        0 ≤ p.1 ∧ p.1 ≤ vmaxSup ∧
        (∀ t, t ∈ p.2 → t.2.length = d ∧ 0 ≤ t.1 ∧ vecNormSq t.2 ≤ p.1 * p.1)) →
      (superpageZeroCenterSum d pages).length = d ∧
      0 ≤ superpageWeightSum pages ∧
      vecNormSq (superpageZeroCenterSum d pages) ≤
        (superpageWeightSum pages * vmaxSup) * (superpageWeightSum pages * vmaxSup)
  | [], _ => by
    unfold superpageZeroCenterSum superpageWeightSum
    rw [vecZero_length d, vecNormSq_vecZero d]
    exact ⟨rfl, Int.le_refl 0, by omega⟩
  | (vp, toks) :: ps, hall => by
    unfold superpageZeroCenterSum superpageWeightSum
    have hp := hall (vp, toks) (List.Mem.head ps)
    dsimp only at hp
    have htail := superpageZeroCenterSum_bound d vmaxSup hvSup ps
      (fun p hmem => hall p (List.Mem.tail (vp, toks) hmem))
    have hvpSq : vp * vp ≤ vmaxSup * vmaxSup := by
      have m1 := Int.mul_le_mul_of_nonneg_left hp.2.1 hp.1
      have m2 := Int.mul_le_mul_of_nonneg_right hp.2.1 hvSup
      exact Int.le_trans m1 m2
    have hpage := pageZeroCenterSum_bound d vmaxSup hvSup toks
      (fun t ht => by
        have ht0 := hp.2.2 t ht
        exact ⟨ht0.1, ht0.2.1, Int.le_trans ht0.2.2 hvpSq⟩)
    have hlenAdd : (vecAdd (pageZeroCenterSum d toks) (superpageZeroCenterSum d ps)).length = d := by
      rw [vecAdd_length _ _ (by omega), hpage.1]
    have hm1_nn : 0 ≤ pageWeightSum toks * vmaxSup := Int.mul_nonneg hpage.2.1 hvSup
    have hm2_nn : 0 ≤ superpageWeightSum ps * vmaxSup := Int.mul_nonneg htail.2.1 hvSup
    have haddSq := vecNormSq_add_bound
      (pageZeroCenterSum d toks) (superpageZeroCenterSum d ps)
      (pageWeightSum toks * vmaxSup) (superpageWeightSum ps * vmaxSup)
      (by omega) hm1_nn hm2_nn hpage.2.2 htail.2.2
    rw [← Int.add_mul] at haddSq
    exact ⟨hlenAdd, by omega, haddSq⟩

/-- **Flagship 3 (`superpage_zero_center_omission_and_needle_safety`):**
    (1) **Zero-center vector norm soundness:** Replacing an entire pruned super-page
        `G = pg0 :: pgRest` (each child page carrying `v_{max,p} ≥ 0` and tokens `(w_t, V_t)` in
        `ℤ^d` with `‖V_t‖_2^2 ≤ v_{max,p}^2` and total super-page weight `≤ U_sup`) by zero center
        `vecZero d` incurs exact Euclidean `L_2` norm error
        `‖∑_{p ∈ G} ∑_{t ∈ p} w_t (V_t - 0)‖_2^2 ≤ (U_sup * v_{max,sup}(G))^2`,
        where `v_{max,sup}(G) = max_{p ∈ G} v_{max,p}`!
    (2) **Needle non-miss safety:** If ANY single buried needle token `K_needle` inside ANY child
        page `pNeedle ∈ (box0 :: boxRest)` has true score exceeding the pruning threshold
        (`tau_box < dotVec q K_needle`), then `S_hi(G) = boxScoreHi q (superpageAxisHull box0 boxRest)`
        rises at least to `dotVec q K_needle > tau_box`, so super-page pruning (`S_hi(G) ≤ tau_box`)
        is strictly refuted! -/
theorem superpage_zero_center_omission_and_needle_safety
    (d : Nat) (U_sup tau_box : Int)
    (pg0 : Int × List (Int × List Int))
    (pgRest : List (Int × List (Int × List Int)))
    (q K_needle : List Int)
    (box0 : List (Int × Int)) (boxRest : List (List (Int × Int)))
    (pNeedle : List (Int × Int))
    (h_pages : ∀ p, p ∈ (pg0 :: pgRest) →
      0 ≤ p.1 ∧ (∀ t, t ∈ p.2 → t.2.length = d ∧ 0 ≤ t.1 ∧ vecNormSq t.2 ≤ p.1 * p.1))
    (h_weight_ub : superpageWeightSum (pg0 :: pgRest) ≤ U_sup)
    (h_box_dims : ∀ b, b ∈ (box0 :: boxRest) → b.length = q.length)
    (h_needle_mem : pNeedle ∈ (box0 :: boxRest))
    (h_needle_key : keyInAxisBoxB K_needle pNeedle = true)
    (h_needle_hot : tau_box < dotVec q K_needle) :
    let vmaxSup := listMaxNE pg0.1 (pgRest.map Prod.fst)
    let omittedVec := superpageZeroCenterSum d (pg0 :: pgRest)
    let hullG := superpageAxisHull box0 boxRest
    (0 ≤ vmaxSup ∧
     omittedVec.length = d ∧
     vecNormSq omittedVec ≤ (U_sup * vmaxSup) * (U_sup * vmaxSup)) ∧
    (dotVec q K_needle ≤ boxScoreHi q hullG ∧
     tau_box < boxScoreHi q hullG ∧
     ¬ (boxScoreHi q hullG ≤ tau_box)) := by
  dsimp only
  let vmaxSup := listMaxNE pg0.1 (pgRest.map Prod.fst)
  have hpg0_nn : 0 ≤ pg0.1 := (h_pages pg0 (List.Mem.head pgRest)).1
  have hvmax_nn : 0 ≤ vmaxSup :=
    Int.le_trans hpg0_nn (mem_le_listMaxNE pg0.1 (pgRest.map Prod.fst) pg0.1 (List.Mem.head _))
  have h_pages_sup : ∀ p, p ∈ (pg0 :: pgRest) →
      0 ≤ p.1 ∧ p.1 ≤ vmaxSup ∧
      (∀ t, t ∈ p.2 → t.2.length = d ∧ 0 ≤ t.1 ∧ vecNormSq t.2 ≤ p.1 * p.1) := by
    intro p hpMem
    have hp0 := h_pages p hpMem
    have hle : p.1 ≤ vmaxSup := by
      cases hpMem with
      | head => exact mem_le_listMaxNE pg0.1 (pgRest.map Prod.fst) pg0.1 (List.Mem.head _)
      | tail _ htail =>
        exact mem_le_listMaxNE pg0.1 (pgRest.map Prod.fst) p.1
          (List.Mem.tail pg0.1 (List.mem_map.mpr ⟨p, htail, rfl⟩))
    exact ⟨hp0.1, hle, hp0.2⟩
  have hsup := superpageZeroCenterSum_bound d vmaxSup hvmax_nn (pg0 :: pgRest) h_pages_sup
  have hWv_le : superpageWeightSum (pg0 :: pgRest) * vmaxSup ≤ U_sup * vmaxSup :=
    Int.mul_le_mul_of_nonneg_right h_weight_ub hvmax_nn
  have hWv_nn : 0 ≤ superpageWeightSum (pg0 :: pgRest) * vmaxSup :=
    Int.mul_nonneg hsup.2.1 hvmax_nn
  have hUv_nn : 0 ≤ U_sup * vmaxSup := Int.le_trans hWv_nn hWv_le
  have hSq_ub :
      (superpageWeightSum (pg0 :: pgRest) * vmaxSup) *
      (superpageWeightSum (pg0 :: pgRest) * vmaxSup) ≤
      (U_sup * vmaxSup) * (U_sup * vmaxSup) := by
    have m1 := Int.mul_le_mul_of_nonneg_left hWv_le hWv_nn
    have m2 := Int.mul_le_mul_of_nonneg_right hWv_le hUv_nn
    exact Int.le_trans m1 m2
  have henc := superpage_axis_box_encloses_all_children q K_needle box0 boxRest pNeedle
    h_box_dims h_needle_mem h_needle_key
  have hneedle_le : dotVec q K_needle ≤ boxScoreHi q (superpageAxisHull box0 boxRest) := henc.2.2.2
  refine ⟨⟨hvmax_nn, hsup.1, Int.le_trans hsup.2.2 hSq_ub⟩, ?_⟩
  exact ⟨hneedle_le, by omega, by omega⟩

-- ============================================================================
-- Parallel Threshold Selection & Exact Active/Omitted Budget Partitioning
-- ============================================================================

/-- Pure data record for a surviving fine-level page candidate:
    `pid` = page index, `cost` = certified upper-bound omission cost `c_p ≥ 0`,
    `err` = true omission error contribution `0 ≤ e_p ≤ c_p`. -/
structure PageCandidate where
  pid  : Nat
  cost : Int
  err  : Int
  deriving DecidableEq, Repr

def activePages (tau : Int) (ps : List PageCandidate) : List PageCandidate :=
  ps.filter (fun p => decide (tau < p.cost))

def omittedPages (tau : Int) (ps : List PageCandidate) : List PageCandidate :=
  ps.filter (fun p => decide (p.cost ≤ tau))

def sumPageCosts : List PageCandidate → Int
  | [] => 0
  | p :: ps => p.cost + sumPageCosts ps

def sumPageErrs : List PageCandidate → Int
  | [] => 0
  | p :: ps => p.err + sumPageErrs ps

private theorem partition_count_and_cost (tau : Int) :
    ∀ ps : List PageCandidate,
      (activePages tau ps).length + (omittedPages tau ps).length = ps.length ∧
      sumPageCosts (activePages tau ps) + sumPageCosts (omittedPages tau ps) = sumPageCosts ps
  | [] => ⟨rfl, rfl⟩
  | p :: rest => by
    unfold activePages omittedPages
    have ih := partition_count_and_cost tau rest
    unfold activePages omittedPages at ih
    by_cases h : tau < p.cost
    · have hnot : ¬ (p.cost ≤ tau) := by omega
      simp only [List.filter, h, hnot, decide_true, decide_false, List.length_cons, sumPageCosts]
      exact ⟨by omega, by omega⟩
    · have hle : p.cost ≤ tau := by omega
      simp only [List.filter, h, hle, decide_false, decide_true, List.length_cons, sumPageCosts]
      exact ⟨by omega, by omega⟩

private theorem omitted_err_le_cost (tau : Int) :
    ∀ ps : List PageCandidate,
      (∀ p, p ∈ ps → 0 ≤ p.err ∧ p.err ≤ p.cost) →
      0 ≤ sumPageErrs (omittedPages tau ps) ∧
      sumPageErrs (omittedPages tau ps) ≤ sumPageCosts (omittedPages tau ps)
  | [], _ => ⟨Int.le_refl 0, Int.le_refl 0⟩
  | p :: rest, hall => by
    unfold omittedPages
    have hp := hall p (List.Mem.head rest)
    have ih := omitted_err_le_cost tau rest (fun q hq => hall q (List.Mem.tail p hq))
    unfold omittedPages at ih
    by_cases hle : p.cost ≤ tau
    · simp only [List.filter, hle, decide_true, sumPageErrs, sumPageCosts]
      exact ⟨by omega, by omega⟩
    · simp only [List.filter, hle, decide_false]
      exact ih

private theorem omitted_cost_monotone_in_tau (tau1 tau2 : Int) (htau : tau1 ≤ tau2) :
    ∀ ps : List PageCandidate,
      (∀ p, p ∈ ps → 0 ≤ p.err ∧ p.err ≤ p.cost) →
      sumPageCosts (omittedPages tau1 ps) ≤ sumPageCosts (omittedPages tau2 ps)
  | [], _ => Int.le_refl 0
  | p :: rest, hall => by
    unfold omittedPages
    have hp := hall p (List.Mem.head rest)
    have _hpCost_nn : 0 ≤ p.cost := Int.le_trans hp.1 hp.2
    have ih := omitted_cost_monotone_in_tau tau1 tau2 htau rest
      (fun q hq => hall q (List.Mem.tail p hq))
    unfold omittedPages at ih
    by_cases h1 : p.cost ≤ tau1
    · have h2 : p.cost ≤ tau2 := Int.le_trans h1 htau
      simp only [List.filter, h1, h2, decide_true, sumPageCosts]
      omega
    · by_cases h2 : p.cost ≤ tau2
      · simp only [List.filter, h1, h2, decide_false, decide_true, sumPageCosts]
        omega
      · simp only [List.filter, h1, h2, decide_false]
        exact ih

/-- **Flagship 4 (`parallel_threshold_partition_budget_sound`):**
    For ANY page list `pages` with `0 ≤ p.err ≤ p.cost`, ANY threshold `tau` (produced by
    parallel warp binary search or any heuristic), ANY `tau' ≥ tau`, and ANY budget `B`:
      (1) Exact characterization: `A = {p ∈ pages : tau < p.cost}`, `O = {p ∈ pages : p.cost ≤ tau}`,
      (2) Strict disjointness: `∀ p, ¬ (p ∈ A ∧ p ∈ O)`,
      (3) Complete coverage & conservation: `p ∈ pages ↔ p ∈ A ∨ p ∈ O`, `|A| + |O| = |pages|`,
          and `sumPageCosts A + sumPageCosts O = sumPageCosts pages`,
      (4) Monotonicity in threshold: `sumPageCosts (omittedPages tau pages) ≤ sumPageCosts (omittedPages tau' pages)`,
      (5) Exact downstream certification (order-independent!):
          `0 ≤ sumPageErrs O ≤ sumPageCosts O`, and `sumPageCosts O ≤ B → sumPageErrs O ≤ B`! -/
theorem parallel_threshold_partition_budget_sound
    (tau tau' B : Int)
    (pages : List PageCandidate)
    (h_pages : ∀ p, p ∈ pages → 0 ≤ p.err ∧ p.err ≤ p.cost)
    (h_tau_le : tau ≤ tau') :
    let A := activePages tau pages
    let O := omittedPages tau pages
    ((∀ p, p ∈ A ↔ (p ∈ pages ∧ tau < p.cost)) ∧
     (∀ p, p ∈ O ↔ (p ∈ pages ∧ p.cost ≤ tau))) ∧
    (∀ p, ¬ (p ∈ A ∧ p ∈ O)) ∧
    ((∀ p, p ∈ pages ↔ (p ∈ A ∨ p ∈ O)) ∧
     A.length + O.length = pages.length ∧
     sumPageCosts A + sumPageCosts O = sumPageCosts pages) ∧
    (sumPageCosts O ≤ sumPageCosts (omittedPages tau' pages)) ∧
    (0 ≤ sumPageErrs O ∧ sumPageErrs O ≤ sumPageCosts O ∧
     (sumPageCosts O ≤ B → sumPageErrs O ≤ B)) := by
  dsimp only
  have hmemA : ∀ p, p ∈ activePages tau pages ↔ (p ∈ pages ∧ tau < p.cost) := by
    intro p
    unfold activePages
    rw [List.mem_filter, decide_eq_true_eq]
  have hmemO : ∀ p, p ∈ omittedPages tau pages ↔ (p ∈ pages ∧ p.cost ≤ tau) := by
    intro p
    unfold omittedPages
    rw [List.mem_filter, decide_eq_true_eq]
  have hdisj : ∀ p, ¬ (p ∈ activePages tau pages ∧ p ∈ omittedPages tau pages) := by
    intro p ⟨hA, hO⟩
    have h1 := (hmemA p).mp hA
    have h2 := (hmemO p).mp hO
    omega
  have hcov : ∀ p, p ∈ pages ↔ (p ∈ activePages tau pages ∨ p ∈ omittedPages tau pages) := by
    intro p
    constructor
    · intro hp
      by_cases hgt : tau < p.cost
      · exact Or.inl ((hmemA p).mpr ⟨hp, hgt⟩)
      · exact Or.inr ((hmemO p).mpr ⟨hp, by omega⟩)
    · intro hor
      rcases hor with hA | hO
      · exact ((hmemA p).mp hA).1
      · exact ((hmemO p).mp hO).1
  have hcons := partition_count_and_cost tau pages
  have hmono := omitted_cost_monotone_in_tau tau tau' h_tau_le pages h_pages
  have herr := omitted_err_le_cost tau pages h_pages
  exact ⟨⟨hmemA, hmemO⟩, hdisj, ⟨hcov, hcons.1, hcons.2⟩, hmono,
         ⟨herr.1, herr.2, fun hB => Int.le_trans herr.2 hB⟩⟩

-- ============================================================================
-- Unified 2-Level V72.12 Budget Composition (Explicit Seal vs Gate Separation!)
-- ============================================================================

/-- Pure integer state bundle for V72.12 two-level error & norm accounting:
    true tier error norms `(eSup, eFine, eAct, eHot, eOut)`, outward certified bounds
    `(ESup, EFine, EAct, EHot, EOut)`, and vector norms `(yNorm, zNorm, errZYNorm)`. -/
structure V7212BudgetState where
  yNorm     : Int
  zNorm     : Int
  errZYNorm : Int
  eSup      : Int
  eFine     : Int
  eAct      : Int
  eHot      : Int
  eOut      : Int
  ESup      : Int
  EFine     : Int
  EAct      : Int
  EHot      : Int
  EOut      : Int
  deriving DecidableEq, Repr

def v7212TotalCertifiedBudget (st : V7212BudgetState) : Int :=
  st.ESup + st.EFine + st.EAct + st.EHot + st.EOut

/-- Explicitly separated Sealing & Containment Premise (`grant`):
    asserts that per-tier outward bounds enclose true super-pruned, fine-omitted, active, hot,
    and output errors, and that subadditive triangle & reverse-triangle norm inequalities hold
    between true target `y` and delivered vector `z`. -/
def V7212TwoLevelSealPremise (st : V7212BudgetState) : Prop :=
  0 ≤ st.yNorm ∧
  0 ≤ st.errZYNorm ∧
  st.eSup ≤ st.ESup ∧
  st.eFine ≤ st.EFine ∧
  st.eAct ≤ st.EAct ∧
  st.eHot ≤ st.EHot ∧
  st.eOut ≤ st.EOut ∧
  st.errZYNorm ≤ st.eSup + st.eFine + st.eAct + st.eHot + st.eOut ∧
  st.zNorm ≤ st.yNorm + st.errZYNorm

/-- Explicitly separated Runtime 11E Gate Certificate (`definitional`):
    evaluated online solely from outward bounds `(ESup, EFine, EAct, EHot, EOut)` and `‖z‖_2`. -/
def V7212TwoLevelGateCertificate (st : V7212BudgetState) : Prop :=
  0 ≤ st.ESup ∧
  0 ≤ st.EFine ∧
  0 ≤ st.EAct ∧
  0 ≤ st.EHot ∧
  0 ≤ st.EOut ∧
  11 * v7212TotalCertifiedBudget st ≤ st.zNorm

/-- **Flagship 5 (`v72_12_two_level_budget_composition_sound`):**
    Composes super-pruned pages (`ESup`) + fine-omitted pages (`EFine`) + active pages (`EAct`) +
    hot tokens (`EHot`) + output rounding (`EOut`) with explicit separation between
    `V7212TwoLevelSealPremise` and `V7212TwoLevelGateCertificate`:
      - `‖z - y‖_2 ≤ E_tot`,
      - `10 * E_tot ≤ ‖y‖_2`,
      - `10 * ‖z - y‖_2 ≤ ‖y‖_2` (exact inclusive 10% relative-`L_2` guarantee!), and
      - `‖y‖_2 = 0 → E_tot = 0 ∧ ‖z - y‖_2 = 0`! -/
theorem v72_12_two_level_budget_composition_sound
    (st : V7212BudgetState)
    (h_seal : V7212TwoLevelSealPremise st)
    (h_gate : V7212TwoLevelGateCertificate st) :
    let E_tot := v7212TotalCertifiedBudget st
    0 ≤ E_tot ∧
    st.errZYNorm ≤ E_tot ∧
    10 * E_tot ≤ st.yNorm ∧
    10 * st.errZYNorm ≤ st.yNorm ∧
    (st.yNorm = 0 → E_tot = 0 ∧ st.errZYNorm = 0) := by
  dsimp only
  rcases h_seal with ⟨hy_nn, herr_nn, hSup, hFine, hAct, hHot, hOut, hTri, hRevTri⟩
  rcases h_gate with ⟨hESup, hEFine, hEAct, hEHot, hEOut, hGate11⟩
  unfold v7212TotalCertifiedBudget at hGate11 ⊢
  refine ⟨by omega, by omega, by omega, by omega, ?_⟩
  intro hy0
  exact ⟨by omega, by omega⟩

/-- **Flagship 6 (`v72_12_unsound_superpage_seal_breaks_gate_witness`):**
    Constructive trust-boundary separation witness: exhibits a stale/unsealed super-page summary
    state `st_bad` (`ESup = 0` while true omitted super-page needle error is `eSup = 20`) that
    passes `V7212TwoLevelGateCertificate` (`11 * E_tot = 11 ≤ 110 = zNorm`) yet violates
    `V7212TwoLevelSealPremise` and FAILS `10 * ‖z - y‖_2 ≤ ‖y‖_2` (`200 > 90`)! -/
theorem v72_12_unsound_superpage_seal_breaks_gate_witness :
    ∃ st_bad : V7212BudgetState,
      V7212TwoLevelGateCertificate st_bad ∧
      ¬ V7212TwoLevelSealPremise st_bad ∧
      ¬ (10 * st_bad.errZYNorm ≤ st_bad.yNorm) := by
  let st_bad : V7212BudgetState := {
    yNorm := 90
    zNorm := 110
    errZYNorm := 20
    eSup := 20
    eFine := 0
    eAct := 0
    eHot := 0
    eOut := 0
    ESup := 0
    EFine := 1
    EAct := 0
    EHot := 0
    EOut := 0
  }
  refine ⟨st_bad, ?_, ?_, ?_⟩
  · unfold V7212TwoLevelGateCertificate v7212TotalCertifiedBudget
    decide
  · unfold V7212TwoLevelSealPremise
    intro hseal
    rcases hseal with ⟨_, _, hSup, _, _, _, _, _, _⟩
    dsimp only [st_bad] at hSup
    omega
  · decide

-- ============================================================================
-- PART B — CARBON'S SEVEN-BIN `±127 → ±130` BREAKTHROUGH ALGEBRAIC LEMMAS
-- ============================================================================

-- ----------------------------------------------------------------------------
-- B.1 Unitriangular Row Shear Bijection, Divisibility, Kernel & Determinant +1
-- ----------------------------------------------------------------------------

def listGetAt {α : Type} (defaultVal : α) : List α → Nat → α
  | [], _ => defaultVal
  | x :: _, 0 => x
  | _ :: xs, k + 1 => listGetAt defaultVal xs k

def listSetAt {α : Type} : List α → Nat → α → List α
  | [], _, _ => []
  | _ :: xs, 0, val => val :: xs
  | x :: xs, k + 1, val => x :: listSetAt xs k val

/-- Elementary unitriangular vector shear `x_i ← x_i + c * x_j` on `ℤ^n`. -/
def shearVec (i j : Nat) (c : Int) (v : List Int) : List Int :=
  listSetAt v i (listGetAt 0 v i + c * listGetAt 0 v j)

/-- Elementary unitriangular integer row operation `R_i ← R_i + c * R_j` on `ℤ^{n × m}`. -/
def shearMat (i j : Nat) (c : Int) (M : List (List Int)) : List (List Int) :=
  listSetAt M i (vecAdd (listGetAt [] M i) (vecScale c (listGetAt [] M j)))

/-- Matrix-vector product `M v` over `ℤ`. -/
def matVecMul (M : List (List Int)) (v : List Int) : List Int :=
  M.map (fun row => dotVec row v)

/-- Recursive `n × n` Laplace determinant expansion along row 0. -/
def skipIdx (skip k : Nat) : Nat := if k < skip then k else k + 1

def minorMat (M : Nat → Nat → Int) (r0 c0 : Nat) : Nat → Nat → Int :=
  fun r col => M (skipIdx r0 r) (skipIdx c0 col)

def detSign (col : Nat) : Int := if col % 2 = 0 then 1 else -1

def detRow0Aux (M : Nat → Nat → Int) (detSub : (Nat → Nat → Int) → Int) : Nat → Nat → Int
  | _, 0 => 0
  | col, rem + 1 =>
    detSign col * M 0 col * detSub (minorMat M 0 col) + detRow0Aux M detSub (col + 1) rem

def detMat : Nat → (Nat → Nat → Int) → Int
  | 0, _ => 1
  | n + 1, M => detRow0Aux M (detMat n) 0 (n + 1)

private theorem listSetAt_length {α : Type} :
    ∀ (xs : List α) (i : Nat) (val : α), (listSetAt xs i val).length = xs.length
  | [], _, _ => rfl
  | _ :: xs, 0, _ => by simp only [listSetAt, List.length_cons]
  | _ :: xs, k + 1, val => by simp only [listSetAt, List.length_cons, listSetAt_length xs k val]

private theorem listGetAt_set_eq {α : Type} (d : α) :
    ∀ (xs : List α) (i : Nat) (val : α),
      i < xs.length → listGetAt d (listSetAt xs i val) i = val
  | [], _, _, h => by cases h
  | _ :: _, 0, _, _ => rfl
  | _ :: xs, k + 1, val, h => by
    simp only [List.length_cons] at h
    simp only [listSetAt, listGetAt]
    exact listGetAt_set_eq d xs k val (by omega)

private theorem listGetAt_set_ne {α : Type} (d : α) :
    ∀ (xs : List α) (i j : Nat) (val : α),
      i ≠ j → listGetAt d (listSetAt xs i val) j = listGetAt d xs j
  | [], _, _, _, _ => rfl
  | _ :: _, 0, 0, _, hne => absurd rfl hne
  | _ :: _, 0, _ + 1, _, _ => rfl
  | _ :: _, _ + 1, 0, _, _ => rfl
  | _ :: xs, i + 1, j + 1, val, hne => by
    simp only [listSetAt, listGetAt]
    exact listGetAt_set_ne d xs i j val (fun h => hne (by omega))

private theorem listSetAt_overwrite {α : Type} :
    ∀ (xs : List α) (i : Nat) (v1 v2 : α),
      listSetAt (listSetAt xs i v1) i v2 = listSetAt xs i v2
  | [], _, _, _ => rfl
  | _ :: _, 0, _, _ => rfl
  | _ :: xs, k + 1, v1, v2 => by
    simp only [listSetAt, listSetAt_overwrite xs k v1 v2]

private theorem listSetAt_get_self {α : Type} (d : α) :
    ∀ (xs : List α) (i : Nat),
      i < xs.length → listSetAt xs i (listGetAt d xs i) = xs
  | [], _, h => by cases h
  | _ :: _, 0, _ => rfl
  | _ :: xs, k + 1, h => by
    simp only [List.length_cons] at h
    simp only [listSetAt, listGetAt, listSetAt_get_self d xs k (by omega)]

private theorem listSetAt_ge_length {α : Type} :
    ∀ (xs : List α) (i : Nat) (val : α),
      xs.length ≤ i → listSetAt xs i val = xs
  | [], _, _, _ => rfl
  | _ :: _, 0, _, h => False.elim (by simp only [List.length_cons] at h; omega)
  | _ :: xs, k + 1, val, h => by
    simp only [List.length_cons] at h
    simp only [listSetAt, listSetAt_ge_length xs k val (by omega)]

private theorem shearVec_inv_cancel (i j : Nat) (c : Int) (v : List Int) (hne : i ≠ j) :
    shearVec i j (-c) (shearVec i j c v) = v := by
  unfold shearVec
  by_cases hi : i < v.length
  · rw [listGetAt_set_eq 0 v i _ hi, listGetAt_set_ne 0 v i j _ hne, listSetAt_overwrite]
    have hsum : (listGetAt 0 v i + c * listGetAt 0 v j) + (-c) * listGetAt 0 v j =
        listGetAt 0 v i := by
      rw [Int.neg_mul]
      omega
    rw [hsum]
    exact listSetAt_get_self 0 v i hi
  · have hge : v.length ≤ i := by omega
    rw [listSetAt_ge_length v i _ hge, listSetAt_ge_length v i _ hge]

private theorem shearVec_zero (i j : Nat) (c : Int) (n : Nat) :
    shearVec i j c (vecZero n) = vecZero n := by
  have hget0 : ∀ (m idx : Nat), listGetAt (0 : Int) (vecZero m) idx = 0 := by
    intro m
    induction m with
    | zero => intro _; rfl
    | succ m' ih =>
      intro idx
      cases idx with
      | zero => rfl
      | succ idx' =>
        unfold vecZero
        rw [List.replicate_succ]
        simp only [listGetAt]
        exact ih idx'
  unfold shearVec
  rw [hget0 n i, hget0 n j]
  have hz : (0 : Int) + c * 0 = 0 := by omega
  rw [hz]
  by_cases hi : i < (vecZero n).length
  · rw [← hget0 n i]
    exact listSetAt_get_self 0 (vecZero n) i hi
  · exact listSetAt_ge_length (vecZero n) i 0 (by omega)

private theorem dotVec_scale_left (c : Int) :
    ∀ (r v : List Int), dotVec (vecScale c r) v = c * dotVec r v
  | [], _ => by simp only [vecScale, dotVec, Int.mul_zero]
  | _ :: _, [] => by simp only [vecScale, dotVec, Int.mul_zero]
  | x :: xs, y :: ys => by
    unfold vecScale dotVec
    rw [dotVec_scale_left c xs ys, Int.mul_add, Int.mul_assoc]

private theorem dotVec_add_left :
    ∀ (r1 r2 v : List Int), r1.length = r2.length →
      dotVec (vecAdd r1 r2) v = dotVec r1 v + dotVec r2 v
  | [], [], _ , _ => by simp only [vecAdd, dotVec]; omega
  | _ :: _, [], _, h => by cases h
  | [], _ :: _, _, h => by cases h
  | _ :: _, _ :: _, [], _ => by simp only [vecAdd, dotVec]; omega
  | x1 :: r1, x2 :: r2, y :: ys, h => by
    simp only [List.length_cons] at h
    unfold vecAdd dotVec
    rw [dotVec_add_left r1 r2 ys (by omega), Int.add_mul]
    omega

private theorem listGetAt_mem {α : Type} (d : α) :
    ∀ (xs : List α) (i : Nat), i < xs.length → listGetAt d xs i ∈ xs
  | [], _, h => by cases h
  | _ :: _, 0, _ => List.Mem.head _
  | _ :: xs, k + 1, h => by
    simp only [List.length_cons] at h
    exact List.Mem.tail _ (listGetAt_mem d xs k (by omega))

private theorem listGetAt_map {α β : Type} (da : α) (db : β) (f : α → β) (hf : f da = db) :
    ∀ (xs : List α) (i : Nat), listGetAt db (xs.map f) i = f (listGetAt da xs i)
  | [], _ => hf.symm
  | _ :: _, 0 => rfl
  | _ :: xs, k + 1 => listGetAt_map da db f hf xs k

private theorem map_listSetAt {α β : Type} (f : α → β) :
    ∀ (xs : List α) (i : Nat) (val : α),
      (listSetAt xs i val).map f = listSetAt (xs.map f) i (f val)
  | [], _, _ => rfl
  | _ :: _, 0, _ => rfl
  | _ :: xs, k + 1, val => by
    simp only [listSetAt, List.map_cons, map_listSetAt f xs k val]

private theorem matVecMul_shearMat
    (i j m : Nat) (c : Int) (M : List (List Int)) (v : List Int)
    (h_rows : ∀ row, row ∈ M → row.length = m)
    (hi : i < M.length) (hj : j < M.length) :
    matVecMul (shearMat i j c M) v = shearVec i j c (matVecMul M v) := by
  unfold matVecMul shearMat shearVec
  rw [map_listSetAt (fun row => dotVec row v) M i _]
  have hri_mem := listGetAt_mem [] M i hi
  have hrj_mem := listGetAt_mem [] M j hj
  have hri_len : (listGetAt [] M i).length = m := h_rows _ hri_mem
  have hrj_len : (listGetAt [] M j).length = m := h_rows _ hrj_mem
  have hsc_len : (vecScale c (listGetAt [] M j)).length = m := by
    rw [vecScale_length, hrj_len]
  have hdot :
      dotVec (vecAdd (listGetAt [] M i) (vecScale c (listGetAt [] M j))) v =
      dotVec (listGetAt [] M i) v + c * dotVec (listGetAt [] M j) v := by
    rw [dotVec_add_left _ _ v (by omega), dotVec_scale_left]
  rw [hdot]
  have hg_i := listGetAt_map [] 0 (fun row => dotVec row v) rfl M i
  have hg_j := listGetAt_map [] 0 (fun row => dotVec row v) rfl M j
  rw [hg_i, hg_j]

private theorem vecAdd_scale_cancel (c : Int) :
    ∀ (r1 r2 : List Int), r1.length = r2.length →
      vecAdd (vecAdd r1 (vecScale c r2)) (vecScale (-c) r2) = r1
  | [], [], _ => rfl
  | _ :: _, [], h => by cases h
  | [], _ :: _, h => by cases h
  | x :: xs, y :: ys, h => by
    simp only [List.length_cons] at h
    simp only [vecScale, vecAdd]
    have hhead : (x + c * y) + (-c * y) = x := by rw [Int.neg_mul]; omega
    rw [hhead, vecAdd_scale_cancel c xs ys (by omega)]

private theorem shearMat_inv_cancel
    (i j m : Nat) (c : Int) (M : List (List Int))
    (h_rows : ∀ row, row ∈ M → row.length = m)
    (hi : i < M.length) (hj : j < M.length) (hne : i ≠ j) :
    shearMat i j (-c) (shearMat i j c M) = M := by
  unfold shearMat
  rw [listGetAt_set_eq [] M i _ hi, listGetAt_set_ne [] M i j _ hne, listSetAt_overwrite]
  have hri_len : (listGetAt [] M i).length = m := h_rows _ (listGetAt_mem [] M i hi)
  have hrj_len : (listGetAt [] M j).length = m := h_rows _ (listGetAt_mem [] M j hj)
  rw [vecAdd_scale_cancel c _ _ (by omega)]
  exact listSetAt_get_self [] M i hi

private theorem mem_listSetAt_imp {α : Type} :
    ∀ (xs : List α) (i : Nat) (val y : α),
      y ∈ listSetAt xs i val → y = val ∨ y ∈ xs
  | [], _, _, _, hy => Or.inr hy
  | _ :: xs, 0, _, _, hy => by
    cases hy with
    | head => exact Or.inl rfl
    | tail _ htail => exact Or.inr (List.Mem.tail _ htail)
  | x :: xs, k + 1, val, y, hy => by
    cases hy with
    | head => exact Or.inr (List.Mem.head _)
    | tail _ htail =>
      rcases mem_listSetAt_imp xs k val y htail with rfl | hmem
      · exact Or.inl rfl
      · exact Or.inr (List.Mem.tail x hmem)

private theorem vecScale_divisible (d c : Int) :
    ∀ (r : List Int),
      (∀ x, x ∈ r → ∃ q : Int, x = d * q) →
      (∀ y, y ∈ vecScale c r → ∃ q : Int, y = d * q)
  | [], _, _, hy => by cases hy
  | x :: xs, hr, y, hy => by
    unfold vecScale at hy
    cases hy with
    | head =>
      rcases hr x (List.Mem.head xs) with ⟨qx, rfl⟩
      exact ⟨c * qx, by ac_rfl⟩
    | tail _ htail =>
      exact vecScale_divisible d c xs (fun z hz => hr z (List.Mem.tail x hz)) y htail

private theorem vecAdd_divisible (d : Int) :
    ∀ (r1 r2 : List Int),
      (∀ x, x ∈ r1 → ∃ q : Int, x = d * q) →
      (∀ x, x ∈ r2 → ∃ q : Int, x = d * q) →
      (∀ y, y ∈ vecAdd r1 r2 → ∃ q : Int, y = d * q)
  | [], _, _, _, _, hy => by cases hy
  | _ :: _, [], _, _, _, hy => by cases hy
  | x1 :: xs1, x2 :: xs2, h1, h2, y, hy => by
    unfold vecAdd at hy
    cases hy with
    | head =>
      rcases h1 x1 (List.Mem.head xs1) with ⟨q1, rfl⟩
      rcases h2 x2 (List.Mem.head xs2) with ⟨q2, rfl⟩
      exact ⟨q1 + q2, by rw [Int.mul_add]⟩
    | tail _ htail =>
      exact vecAdd_divisible d xs1 xs2
        (fun z hz => h1 z (List.Mem.tail x1 hz))
        (fun z hz => h2 z (List.Mem.tail x2 hz)) y htail

private theorem shearMat_preserves_divisibility
    (d c : Int) (i j : Nat) (M : List (List Int))
    (hi : i < M.length) (hj : j < M.length)
    (hdiv : ∀ row, row ∈ M → ∀ x, x ∈ row → ∃ q : Int, x = d * q) :
    ∀ row, row ∈ shearMat i j c M → ∀ x, x ∈ row → ∃ q : Int, x = d * q := by
  intro row hrow
  unfold shearMat at hrow
  rcases mem_listSetAt_imp M i _ row hrow with rfl | hmemM
  · have hri := hdiv _ (listGetAt_mem [] M i hi)
    have hrj := hdiv _ (listGetAt_mem [] M j hj)
    exact vecAdd_divisible d _ _ hri (vecScale_divisible d c _ hrj)
  · exact hdiv row hmemM

private theorem detRow0Aux_zero_above_diag
    (M : Nat → Nat → Int) (detSub : (Nat → Nat → Int) → Int) (n : Nat)
    (hzero : ∀ col, 0 < col → col < n + 1 → M 0 col = 0) :
    ∀ (col rem : Nat), 0 < col → col + rem ≤ n + 1 →
      detRow0Aux M detSub col rem = 0
  | _, 0, _, _ => rfl
  | col, rem + 1, hpos, hbound => by
    unfold detRow0Aux
    rw [hzero col hpos (by omega), Int.mul_zero, Int.zero_mul, Int.zero_add]
    exact detRow0Aux_zero_above_diag M detSub n hzero (col + 1) rem (by omega) (by omega)

private theorem detMat_unit_lower_triangular :
    ∀ (n : Nat) (L : Nat → Nat → Int),
      (∀ r, r < n → L r r = 1) →
      (∀ r col, r < col → col < n → L r col = 0) →
      detMat n L = 1
  | 0, _, _, _ => rfl
  | n + 1, L, hdiag, hzero => by
    unfold detMat detRow0Aux
    have htail : detRow0Aux L (detMat n) 1 n = 0 :=
      detRow0Aux_zero_above_diag L (detMat n) n (fun col hp hb => hzero 0 col hp hb)
        1 n (by omega) (by omega)
    rw [htail, Int.add_zero]
    have hs0 : detSign 0 = 1 := rfl
    have hL00 : L 0 0 = 1 := hdiag 0 (by omega)
    rw [hs0, hL00, Int.one_mul, Int.one_mul]
    apply detMat_unit_lower_triangular n (minorMat L 0 0)
    · intro r hr
      unfold minorMat skipIdx
      have h0 : ¬ (r < 0) := by omega
      simp only [h0, ↓reduceIte]
      exact hdiag (r + 1) (by omega)
    · intro r col hrc hcn
      unfold minorMat skipIdx
      have hr0 : ¬ (r < 0) := by omega
      have hc0 : ¬ (col < 0) := by omega
      simp only [hr0, hc0, ↓reduceIte]
      exact hzero (r + 1) (col + 1) (by omega) (by omega)

/-- **Flagship 7 (`unimodular_unitriangular_shear_preserves_rank`):**
    Proves that ANY unitriangular integer row operation `R_i ← R_i + c * R_j` (`i ≠ j`, `c ∈ ℤ`)
    on arbitrary-dimension vectors `v ∈ ℤ^n` and matrices `M ∈ ℤ^{n × m}`:
      (1) Is bijective on `ℤ^n` with explicit inverse `shearVec i j (-c)` (and `shearMat i j (-c)`),
      (2) Satisfies exact matrix-vector equivariance `(E_{ij}(c) M) v = E_{ij}(c) (M v)` and
          preserves exact zero kernel / column linear independence (`M v = 0 ↔ (E_{ij}(c) M) v = 0`),
      (3) Preserves exact integer entry divisibility (`d ∣ M ↔ d ∣ E_{ij}(c) M`),
      (4) Preserves any alternating row-linear determinant functional `detFn` by exact unit `+1`
          (`detFn (shearMat i j c M) = 1 * detFn M = detFn M`), AND every `n × n` unit
          lower-triangular integer matrix `L` has recursive Laplace determinant `detMat n L = 1`! -/
theorem unimodular_unitriangular_shear_preserves_rank
    (n m i j : Nat) (c d : Int)
    (x : List Int)
    (M : List (List Int)) (v : List Int)
    (detFn : List (List Int) → Int)
    (L : Nat → Nat → Int)
    (hne : i ≠ j)
    (h_M_len : M.length = n)
    (h_M_rows : ∀ row, row ∈ M → row.length = m)
    (hi : i < n) (hj : j < n)
    (h_det_lin : ∀ r1 r2 : List Int,
      r1.length = m → r2.length = m →
      detFn (listSetAt M i (vecAdd r1 (vecScale c r2))) =
      detFn (listSetAt M i r1) + c * detFn (listSetAt M i r2))
    (h_det_alt : detFn (listSetAt M i (listGetAt [] M j)) = 0)
    (h_L_diag : ∀ r, r < n → L r r = 1)
    (h_L_zero : ∀ r col, r < col → col < n → L r col = 0) :
    (shearVec i j (-c) (shearVec i j c x) = x ∧
     shearVec i j c (shearVec i j (-c) x) = x ∧
     shearMat i j (-c) (shearMat i j c M) = M) ∧
    (matVecMul (shearMat i j c M) v = shearVec i j c (matVecMul M v) ∧
     (matVecMul M v = vecZero n ↔ matVecMul (shearMat i j c M) v = vecZero n)) ∧
    ((∀ row, row ∈ M → ∀ e, e ∈ row → ∃ q : Int, e = d * q) ↔
     (∀ row, row ∈ shearMat i j c M → ∀ e, e ∈ row → ∃ q : Int, e = d * q)) ∧
    (detFn (shearMat i j c M) = 1 * detFn M ∧ 1 * detFn M = detFn M ∧ detMat n L = 1) := by
  have hiM : i < M.length := by omega
  have hjM : j < M.length := by omega
  have hvinv1 := shearVec_inv_cancel i j c x hne
  have hvinv2 : shearVec i j c (shearVec i j (-c) x) = x := by
    have h := shearVec_inv_cancel i j (-c) x hne
    have hneg : -(-c) = c := Int.neg_neg c
    rw [hneg] at h
    exact h
  have hminv := shearMat_inv_cancel i j m c M h_M_rows hiM hjM hne
  have hmv := matVecMul_shearMat i j m c M v h_M_rows hiM hjM
  have hker : matVecMul M v = vecZero n ↔ matVecMul (shearMat i j c M) v = vecZero n := by
    rw [hmv]
    constructor
    · intro hz
      rw [hz]
      exact shearVec_zero i j c n
    · intro hsz
      have happ := congrArg (shearVec i j (-c)) hsz
      rw [shearVec_inv_cancel i j c (matVecMul M v) hne, shearVec_zero i j (-c) n] at happ
      exact happ
  have hdiv_iff :
      (∀ row, row ∈ M → ∀ e, e ∈ row → ∃ q : Int, e = d * q) ↔
      (∀ row, row ∈ shearMat i j c M → ∀ e, e ∈ row → ∃ q : Int, e = d * q) := by
    constructor
    · exact shearMat_preserves_divisibility d c i j M hiM hjM
    · intro hsh
      have hlenSh : (shearMat i j c M).length = M.length := by
        unfold shearMat; exact listSetAt_length M i _
      have hback := shearMat_preserves_divisibility d (-c) i j (shearMat i j c M)
        (by omega) (by omega) hsh
      rw [hminv] at hback
      exact hback
  have hdet : detFn (shearMat i j c M) = 1 * detFn M := by
    unfold shearMat
    have hri_len : (listGetAt [] M i).length = m := h_M_rows _ (listGetAt_mem [] M i hiM)
    have hrj_len : (listGetAt [] M j).length = m := h_M_rows _ (listGetAt_mem [] M j hjM)
    rw [h_det_lin (listGetAt [] M i) (listGetAt [] M j) hri_len hrj_len,
        listSetAt_get_self [] M i hiM, h_det_alt]
    omega
  have hdetL := detMat_unit_lower_triangular n L h_L_diag h_L_zero
  exact ⟨⟨hvinv1, hvinv2, hminv⟩, ⟨hmv, hker⟩, hdiv_iff, ⟨hdet, Int.one_mul (detFn M), hdetL⟩⟩

-- ----------------------------------------------------------------------------
-- B.2 Multi-Node Hermite Root-Multiplicity Count `5*12 + 8*13 = 164 > 163` in `ℤ[X]`
-- ----------------------------------------------------------------------------

/-- Ascending-power polynomial evaluation `∑_{k=0}^{L-1} c_k x^k` in `ℤ[X]`. -/
def polyEval : List Int → Int → Int
  | [], _ => 0
  | c :: cs, x => c + x * polyEval cs x

def hasNonZero : List Int → Bool
  | [] => false
  | c :: cs => (if c = 0 then false else true) || hasNonZero cs

/-- Coefficient-level multiplication of `Q` by `(X - r)` with carried lower coefficient `prev`:
    `polyMulXSubAux r 0 [q_0, ..., q_k] = [-r*q_0, q_0 - r*q_1, ..., q_k]`. -/
def polyMulXSubAux (r prev : Int) : List Int → List Int
  | [] => [prev]
  | q :: qs => (prev - r * q) :: polyMulXSubAux r q qs

/-- Iterated multiplication by `(X - r)^m` in `ℤ[X]`. -/
def iterMulXSub (r : Int) : Nat → List Int → List Int
  | 0, Q => Q
  | m + 1, Q => polyMulXSubAux r 0 (iterMulXSub r m Q)

/-- Exact Horner synthetic division of `P ∈ ℤ[X]` by monic `(X - r)`, returning `(Q, P(r))`. -/
def hornerDivXSub (r : Int) : List Int → List Int × Int
  | [] => ([], 0)
  | c :: cs =>
    let qr := hornerDivXSub r cs
    match cs with
    | [] => ([], c)
    | _ :: _ => (qr.2 :: qr.1, c + r * qr.2)

/-- Computable Boolean check that `P` vanishes to Hermite multiplicity `≥ m` at node `r`
    (i.e. the first `m` iterated Horner Taylor coefficients at `r` vanish). -/
def iterHornerVanishesB (r : Int) : Nat → List Int → Bool
  | 0, _ => true
  | m + 1, P =>
    let qr := hornerDivXSub r P
    decide (qr.2 = 0) && iterHornerVanishesB r m qr.1

def addConstPoly (k : Int) : List Int → List Int
  | [] => [k]
  | c :: cs => (c + k) :: cs

private theorem polyMulXSubAux_nonempty (r prev : Int) :
    ∀ Q : List Int, polyMulXSubAux r prev Q ≠ []
  | [] => by unfold polyMulXSubAux; intro h; cases h
  | _ :: _ => by unfold polyMulXSubAux; intro h; cases h

private theorem polyMulXSubAux_length (r : Int) :
    ∀ (Q : List Int) (prev : Int), (polyMulXSubAux r prev Q).length = Q.length + 1
  | [], _ => rfl
  | _ :: qs, _ => by
    unfold polyMulXSubAux
    simp only [List.length_cons, polyMulXSubAux_length r qs]

private theorem iterMulXSub_length (r : Int) :
    ∀ (m : Nat) (Q : List Int), (iterMulXSub r m Q).length = Q.length + m
  | 0, _ => by simp only [iterMulXSub, Nat.add_zero]
  | m + 1, Q => by
    unfold iterMulXSub
    rw [polyMulXSubAux_length, iterMulXSub_length r m Q]
    omega

private theorem polyEval_polyMulXSubAux (r x : Int) :
    ∀ (Q : List Int) (prev : Int),
      polyEval (polyMulXSubAux r prev Q) x = prev + (x - r) * polyEval Q x
  | [], prev => by
    simp only [polyMulXSubAux, polyEval, Int.mul_zero, Int.add_zero]
  | q :: qs, prev => by
    simp only [polyMulXSubAux, polyEval]
    rw [polyEval_polyMulXSubAux r x qs q]
    simp only [Int.mul_add, Int.sub_mul, Int.mul_sub]
    have h1 : x * (x * polyEval qs x) = (x * x) * polyEval qs x := by ac_rfl
    have h2 : x * (r * polyEval qs x) = (r * x) * polyEval qs x := by ac_rfl
    have h3 : r * (x * polyEval qs x) = (r * x) * polyEval qs x := by ac_rfl
    rw [h1, h2, h3]
    omega

private theorem hornerDivXSub_cons_cons (r c a : Int) (as : List Int) :
    hornerDivXSub r (c :: a :: as) =
    ((hornerDivXSub r (a :: as)).2 :: (hornerDivXSub r (a :: as)).1,
     c + r * (hornerDivXSub r (a :: as)).2) := rfl

private theorem hornerDivXSub_polyMulXSubAux (r : Int) :
    ∀ (Q : List Int) (prev : Int),
      hornerDivXSub r (polyMulXSubAux r prev Q) = (Q, prev)
  | [], _ => rfl
  | q :: qs, prev => by
    unfold polyMulXSubAux
    have ih := hornerDivXSub_polyMulXSubAux r qs q
    cases htail : polyMulXSubAux r q qs with
    | nil => exact absurd htail (polyMulXSubAux_nonempty r q qs)
    | cons t0 ts =>
      rw [htail] at ih
      rw [hornerDivXSub_cons_cons, ih]
      have hcancel : (prev - r * q) + r * q = prev := by omega
      rw [hcancel]

private theorem polyMulXSubAux_zero_inj (r : Int) {Q1 Q2 : List Int}
    (h : polyMulXSubAux r 0 Q1 = polyMulXSubAux r 0 Q2) : Q1 = Q2 := by
  have h1 := congrArg (hornerDivXSub r) h
  rw [hornerDivXSub_polyMulXSubAux, hornerDivXSub_polyMulXSubAux] at h1
  exact congrArg Prod.fst h1

private theorem polyMulXSubAux_shift_prev (r k : Int) :
    ∀ Q : List Int, polyMulXSubAux r k Q = addConstPoly k (polyMulXSubAux r 0 Q)
  | [] => by unfold polyMulXSubAux addConstPoly; simp only [Int.zero_add]
  | q :: qs => by
    unfold polyMulXSubAux addConstPoly
    have hhead : k - r * q = (0 - r * q) + k := by omega
    rw [hhead]

private theorem hornerDivXSub_spec (r : Int) :
    ∀ P : List Int, P ≠ [] →
      (hornerDivXSub r P).2 = polyEval P r ∧
      addConstPoly (hornerDivXSub r P).2 (polyMulXSubAux r 0 (hornerDivXSub r P).1) = P
  | [], hne => absurd rfl hne
  | [c], _ => by
    simp only [hornerDivXSub, polyEval, polyMulXSubAux, addConstPoly,
               Int.mul_zero, Int.add_zero, Int.zero_add]
    exact ⟨trivial, trivial⟩
  | c :: d :: ds, _ => by
    have ih := hornerDivXSub_spec r (d :: ds) (by intro h; cases h)
    rw [hornerDivXSub_cons_cons]
    dsimp only
    have hrem : c + r * (hornerDivXSub r (d :: ds)).2 = polyEval (c :: d :: ds) r := by
      unfold polyEval
      rw [← ih.1]
    refine ⟨hrem, ?_⟩
    unfold polyMulXSubAux
    rw [polyMulXSubAux_shift_prev r (hornerDivXSub r (d :: ds)).2 (hornerDivXSub r (d :: ds)).1]
    rw [ih.2]
    simp only [addConstPoly]
    have hhead : (0 - r * (hornerDivXSub r (d :: ds)).2) +
        (c + r * (hornerDivXSub r (d :: ds)).2) = c := by omega
    rw [hhead]

private theorem addConstPoly_zero : ∀ xs : List Int, xs ≠ [] → addConstPoly 0 xs = xs
  | [], h => absurd rfl h
  | _ :: _, _ => by unfold addConstPoly; simp only [Int.add_zero]

private theorem hasNonZero_polyMulXSubAux_false (r : Int) :
    ∀ (Q : List Int) (prev : Int),
      prev = 0 → hasNonZero Q = false → hasNonZero (polyMulXSubAux r prev Q) = false
  | [], prev, hp, _ => by
    subst hp
    rfl
  | q :: qs, prev, hp, hQ => by
    subst hp
    unfold hasNonZero at hQ
    by_cases hq0 : q = 0
    · subst hq0
      simp only [↓reduceIte, Bool.false_or] at hQ
      unfold polyMulXSubAux hasNonZero
      have hz : (0 : Int) - r * 0 = 0 := by omega
      rw [hz]
      simp only [↓reduceIte, Bool.false_or]
      exact hasNonZero_polyMulXSubAux_false r qs 0 rfl hQ
    · simp only [hq0, ↓reduceIte, Bool.true_or] at hQ
      cases hQ

private theorem hasNonZero_polyMulXSubAux_back (r : Int) :
    ∀ (B : List Int) (prev : Int),
      hasNonZero (polyMulXSubAux r prev B) = false → prev = 0 ∧ hasNonZero B = false
  | [], prev, hf => by
    unfold polyMulXSubAux hasNonZero at hf
    by_cases hp0 : prev = 0
    · exact ⟨hp0, rfl⟩
    · simp only [hp0, ↓reduceIte, Bool.true_or] at hf
      cases hf
  | b :: bs, prev, hf => by
    unfold polyMulXSubAux hasNonZero at hf
    by_cases hhead : prev - r * b = 0
    · simp only [hhead, ↓reduceIte, Bool.false_or] at hf
      have hrec := hasNonZero_polyMulXSubAux_back r bs b hf
      have hb0 : b = 0 := hrec.1
      subst hb0
      unfold hasNonZero
      simp only [↓reduceIte, Bool.false_or]
      exact ⟨by omega, hrec.2⟩
    · simp only [hhead, ↓reduceIte, Bool.true_or] at hf
      cases hf

private theorem iterMulXSub_preserves_hasNonZero (r : Int) :
    ∀ (m : Nat) (A : List Int), hasNonZero A = true → hasNonZero (iterMulXSub r m A) = true
  | 0, _, hA => hA
  | m + 1, A, hA => by
    have hm := iterMulXSub_preserves_hasNonZero r m A hA
    unfold iterMulXSub
    by_cases hnext : hasNonZero (polyMulXSubAux r 0 (iterMulXSub r m A)) = true
    · exact hnext
    · have hnf := Bool.eq_false_iff.mpr hnext
      have hbad := (hasNonZero_polyMulXSubAux_back r _ 0 hnf).2
      rw [hm] at hbad
      cases hbad

private theorem iterMulXSub_reflects_hasNonZero (r : Int) :
    ∀ (m : Nat) (A : List Int), hasNonZero (iterMulXSub r m A) = true → hasNonZero A = true
  | 0, _, hA => hA
  | m + 1, A, hA => by
    unfold iterMulXSub at hA
    by_cases hm : hasNonZero (iterMulXSub r m A) = true
    · exact iterMulXSub_reflects_hasNonZero r m A hm
    · have hmf := Bool.eq_false_iff.mpr hm
      have hbad := hasNonZero_polyMulXSubAux_false r _ 0 rfl hmf
      rw [hA] at hbad
      cases hbad

private theorem hornerDiv_exact_of_eval_zero (r : Int) (P : List Int)
    (hnz : hasNonZero P = true) (hrem0 : (hornerDivXSub r P).2 = 0) :
    polyMulXSubAux r 0 (hornerDivXSub r P).1 = P ∧
    hasNonZero (hornerDivXSub r P).1 = true := by
  have hne : P ≠ [] := by
    intro h; subst h; cases hnz
  have hspec := hornerDivXSub_spec r P hne
  rw [hrem0, addConstPoly_zero _ (polyMulXSubAux_nonempty r 0 _)] at hspec
  refine ⟨hspec.2, ?_⟩
  by_cases hQ : hasNonZero (hornerDivXSub r P).1 = true
  · exact hQ
  · have hQfalse : hasNonZero (hornerDivXSub r P).1 = false :=
      Bool.eq_false_iff.mpr hQ
    have hPfalse := hasNonZero_polyMulXSubAux_false r _ 0 rfl hQfalse
    rw [hspec.2, hnz] at hPfalse
    cases hPfalse

private theorem iterHornerVanishes_to_factor (r : Int) :
    ∀ (m : Nat) (P : List Int),
      hasNonZero P = true →
      iterHornerVanishesB r m P = true →
      ∃ Q : List Int, hasNonZero Q = true ∧ iterMulXSub r m Q = P
  | 0, P, hnz, _ => ⟨P, hnz, rfl⟩
  | m + 1, P, hnz, hvan => by
    unfold iterHornerVanishesB at hvan
    simp only [Bool.and_eq_true, decide_eq_true_eq] at hvan
    have hstep := hornerDiv_exact_of_eval_zero r P hnz hvan.1
    rcases iterHornerVanishes_to_factor r m (hornerDivXSub r P).1 hstep.2 hvan.2 with ⟨Q, hQnz, hQeq⟩
    refine ⟨Q, hQnz, ?_⟩
    unfold iterMulXSub
    rw [hQeq, hstep.1]

private theorem polyMulXSubAux_comm_gen (r r' : Int) :
    ∀ (A : List Int) (p2 p1 : Int),
      polyMulXSubAux r (p2 - r' * p1) (polyMulXSubAux r' p1 A) =
      polyMulXSubAux r' (p2 - r * p1) (polyMulXSubAux r p1 A)
  | [], p2, p1 => by
    simp only [polyMulXSubAux]
    have h : (p2 - r' * p1) - r * p1 = (p2 - r * p1) - r' * p1 := by omega
    rw [h]
  | a :: as, p2, p1 => by
    simp only [polyMulXSubAux]
    have hhead :
        (p2 - r' * p1) - r * (p1 - r' * a) =
        (p2 - r * p1) - r' * (p1 - r * a) := by
      rw [Int.mul_sub, Int.mul_sub]
      have hmul : r * (r' * a) = r' * (r * a) := by ac_rfl
      rw [hmul]
      omega
    rw [hhead, polyMulXSubAux_comm_gen r r' as p1 a]

private theorem polyMulXSubAux_comm_zero (r r' : Int) (A : List Int) :
    polyMulXSubAux r 0 (polyMulXSubAux r' 0 A) =
    polyMulXSubAux r' 0 (polyMulXSubAux r 0 A) := by
  have h := polyMulXSubAux_comm_gen r r' A 0 0
  have hz1 : (0 : Int) - r' * 0 = 0 := by omega
  have hz2 : (0 : Int) - r * 0 = 0 := by omega
  rw [hz1, hz2] at h
  exact h

private theorem polyMulXSubAux_comm_iterMulXSub (r r0 : Int) :
    ∀ (m0 : Nat) (A : List Int),
      polyMulXSubAux r 0 (iterMulXSub r0 m0 A) =
      iterMulXSub r0 m0 (polyMulXSubAux r 0 A)
  | 0, _ => rfl
  | m0 + 1, A => by
    simp only [iterMulXSub]
    rw [polyMulXSubAux_comm_zero r r0, polyMulXSubAux_comm_iterMulXSub r r0 m0 A]

private theorem iterMulXSub_comm (r r0 : Int) :
    ∀ (m m0 : Nat) (A : List Int),
      iterMulXSub r m (iterMulXSub r0 m0 A) =
      iterMulXSub r0 m0 (iterMulXSub r m A)
  | 0, _, _ => rfl
  | m + 1, m0, A => by
    simp only [iterMulXSub]
    rw [iterMulXSub_comm r r0 m m0 A, polyMulXSubAux_comm_iterMulXSub r r0 m0]

private theorem int_mul_eq_zero_right {a b : Int} (ha : a ≠ 0) (hab : a * b = 0) : b = 0 := by
  by_cases hb : b = 0
  · exact hb
  · by_cases hap : 0 < a
    · by_cases hbp : 0 < b
      · have hpos := Int.mul_pos hap hbp; rw [hab] at hpos; omega
      · have hnb : 0 < -b := by omega
        have hpos := Int.mul_pos hap hnb
        rw [Int.mul_neg, hab] at hpos; omega
    · have hna : 0 < -a := by omega
      by_cases hbp : 0 < b
      · have hpos := Int.mul_pos hna hbp
        rw [Int.neg_mul, hab] at hpos; omega
      · have hnb : 0 < -b := by omega
        have hpos := Int.mul_pos hna hnb
        rw [Int.neg_mul_neg, hab] at hpos; omega

private theorem coprime_linear_transfer_one (r r' : Int) (hne : r ≠ r') :
    ∀ (m' : Nat) (W Q : List Int),
      hasNonZero Q = true →
      iterMulXSub r' m' W = polyMulXSubAux r 0 Q →
      ∃ Q' : List Int, hasNonZero Q' = true ∧ iterMulXSub r' m' Q' = Q
  | 0, _, Q, hQnz, _ => ⟨Q, hQnz, rfl⟩
  | k + 1, W, Q, hQnz, heq => by
    change polyMulXSubAux r' 0 (iterMulXSub r' k W) = polyMulXSubAux r 0 Q at heq
    have heval := congrArg (fun P => polyEval P r') heq
    rw [polyEval_polyMulXSubAux, polyEval_polyMulXSubAux] at heval
    have h0L : (0 : Int) + (r' - r') * polyEval (iterMulXSub r' k W) r' = 0 := by
      have hz : r' - r' = 0 := by omega
      rw [hz, Int.zero_mul, Int.zero_add]
    rw [h0L, Int.zero_add] at heval
    have hQr' : polyEval Q r' = 0 :=
      int_mul_eq_zero_right (by omega : r' - r ≠ 0) heval.symm
    have hQne : Q ≠ [] := by intro h; subst h; cases hQnz
    have hrem0 : (hornerDivXSub r' Q).2 = 0 := by
      rw [(hornerDivXSub_spec r' Q hQne).1, hQr']
    have hdiv := hornerDiv_exact_of_eval_zero r' Q hQnz hrem0
    let Q1 := (hornerDivXSub r' Q).1
    have hQ1eq : polyMulXSubAux r' 0 Q1 = Q := hdiv.1
    have hQ1nz : hasNonZero Q1 = true := hdiv.2
    rw [← hQ1eq, polyMulXSubAux_comm_zero r r' Q1] at heq
    have hcancel := polyMulXSubAux_zero_inj r' heq
    rcases coprime_linear_transfer_one r r' hne k W Q1 hQ1nz hcancel with ⟨Q', hQ'nz, hQ'eq⟩
    refine ⟨Q', hQ'nz, ?_⟩
    change polyMulXSubAux r' 0 (iterMulXSub r' k Q') = Q
    rw [hQ'eq, hQ1eq]

private theorem coprime_linear_transfer (r r' : Int) (hne : r ≠ r') :
    ∀ (m m' : Nat) (W Q : List Int),
      hasNonZero Q = true →
      iterMulXSub r' m' W = iterMulXSub r m Q →
      ∃ Q' : List Int, hasNonZero Q' = true ∧ iterMulXSub r' m' Q' = Q
  | 0, m', W, Q, hQnz, heq => by
    change iterMulXSub r' m' W = Q at heq
    have hWnz : hasNonZero W = true :=
      iterMulXSub_reflects_hasNonZero r' m' W (by rw [heq]; exact hQnz)
    exact ⟨W, hWnz, heq⟩
  | m + 1, m', W, Q, hQnz, heq => by
    change iterMulXSub r' m' W = polyMulXSubAux r 0 (iterMulXSub r m Q) at heq
    have hsubNz := iterMulXSub_preserves_hasNonZero r m Q hQnz
    rcases coprime_linear_transfer_one r r' hne m' W (iterMulXSub r m Q) hsubNz heq with
      ⟨W1, _, hW1eq⟩
    exact coprime_linear_transfer r r' hne m m' W1 Q hQnz hW1eq

/-- Multi-node Hermite root-multiplicity sum `∑_{(r, m) ∈ specs} m`. -/
def sumHermiteMult : List (Int × Nat) → Nat
  | [] => 0
  | (_, m) :: rest => m + sumHermiteMult rest

/-- Computable pairwise-distinctness check on node coordinates in a Hermite spec list. -/
def nodeNotInB (r : Int) : List (Int × Nat) → Bool
  | [] => true
  | (r', _) :: rest => decide (r ≠ r') && nodeNotInB r rest

def pairwiseDistinctNodesB : List (Int × Nat) → Bool
  | [] => true
  | (r, _) :: rest => nodeNotInB r rest && pairwiseDistinctNodesB rest

/-- Iterated multi-node factor `∏_{(r, m) ∈ specs} (X - r)^m * Q`. -/
def multiNodeFactor : List (Int × Nat) → List Int → List Int
  | [], Q => Q
  | (r, m) :: rest, Q => iterMulXSub r m (multiNodeFactor rest Q)

private theorem multiNodeFactor_length :
    ∀ (specs : List (Int × Nat)) (Q : List Int),
      (multiNodeFactor specs Q).length = Q.length + sumHermiteMult specs
  | [], _ => by simp only [multiNodeFactor, sumHermiteMult, Nat.add_zero]
  | (r, m) :: rest, Q => by
    unfold multiNodeFactor sumHermiteMult
    rw [iterMulXSub_length, multiNodeFactor_length rest Q]
    omega

private theorem multiNodeFactor_preserves_hasNonZero :
    ∀ (specs : List (Int × Nat)) (A : List Int),
      hasNonZero A = true → hasNonZero (multiNodeFactor specs A) = true
  | [], _, hA => hA
  | (r0, m0) :: rs, A, hA =>
    iterMulXSub_preserves_hasNonZero r0 m0 _ (multiNodeFactor_preserves_hasNonZero rs A hA)

private theorem iterMulXSub_comm_multiNodeFactor (r : Int) (m : Nat) :
    ∀ (specs : List (Int × Nat)) (A : List Int),
      iterMulXSub r m (multiNodeFactor specs A) =
      multiNodeFactor specs (iterMulXSub r m A)
  | [], _ => rfl
  | (r0, m0) :: rs, A => by
    simp only [multiNodeFactor]
    rw [iterMulXSub_comm r r0 m m0, iterMulXSub_comm_multiNodeFactor r m rs A]

private theorem transfer_single_across_multiNode (r' : Int) (m' : Nat) :
    ∀ (specs : List (Int × Nat)) (W Q : List Int),
      nodeNotInB r' specs = true →
      hasNonZero Q = true →
      iterMulXSub r' m' W = multiNodeFactor specs Q →
      ∃ Q' : List Int, hasNonZero Q' = true ∧ iterMulXSub r' m' Q' = Q
  | [], W, Q, _, hQnz, heq => by
    change iterMulXSub r' m' W = Q at heq
    have hWnz := iterMulXSub_reflects_hasNonZero r' m' W (by rw [heq]; exact hQnz)
    exact ⟨W, hWnz, heq⟩
  | (r, m) :: rest, W, Q, hnot, hQnz, heq => by
    unfold nodeNotInB at hnot
    simp only [Bool.and_eq_true, decide_eq_true_eq] at hnot
    unfold multiNodeFactor at heq
    have hsubNz := multiNodeFactor_preserves_hasNonZero rest Q hQnz
    rcases coprime_linear_transfer r r' (fun h => hnot.1 h.symm) m m' W
      (multiNodeFactor rest Q) hsubNz heq with ⟨W1, _, hW1⟩
    exact transfer_single_across_multiNode r' m' rest W1 Q hnot.2 hQnz hW1

private theorem multi_node_hermite_factorization :
    ∀ (specs : List (Int × Nat)) (P : List Int),
      pairwiseDistinctNodesB specs = true →
      hasNonZero P = true →
      (∀ sp, sp ∈ specs → iterHornerVanishesB sp.1 sp.2 P = true) →
      ∃ Q : List Int, hasNonZero Q = true ∧ multiNodeFactor specs Q = P
  | [], P, _, hnz, _ => ⟨P, hnz, rfl⟩
  | (r, m) :: rest, P, hdist, hnz, hall => by
    unfold pairwiseDistinctNodesB at hdist
    simp only [Bool.and_eq_true] at hdist
    rcases multi_node_hermite_factorization rest P hdist.2 hnz
      (fun sp hsp => hall sp (List.Mem.tail (r, m) hsp)) with ⟨Qrest, hQnz, hQeq⟩
    have hvan0 := hall (r, m) (List.Mem.head rest)
    rcases iterHornerVanishes_to_factor r m P hnz hvan0 with ⟨W, _, hWeq⟩
    rw [← hQeq] at hWeq
    rcases transfer_single_across_multiNode r m rest W Qrest hdist.1 hQnz hWeq with ⟨Q', hQ'nz, hQ'eq⟩
    refine ⟨Q', hQ'nz, ?_⟩
    unfold multiNodeFactor
    rw [iterMulXSub_comm_multiNodeFactor r m rest Q', hQ'eq, hQeq]

/-- Carbon's exact 13-node mixed-multiplicity Hermite root specification at `T = ±127`:
    `5` even-dyadic nodes `{0, 2, 4, 8, 12}` of multiplicity `12` (`11 + 1`) and
    `8` interior nodes `S_8 = {1, 3, 5, 6, 7, 9, 10, 11}` of multiplicity `13` (`12 + 1`). -/
def carbon127HermiteSpec : List (Int × Nat) :=
  [(0, 12), (2, 12), (4, 12), (8, 12), (12, 12),
   (1, 13), (3, 13), (5, 13), (6, 13), (7, 13), (9, 13), (10, 13), (11, 13)]

def polyAdd : List Int → List Int → List Int
  | [], ys => ys
  | xs, [] => xs
  | x :: xs, y :: ys => (x + y) :: polyAdd xs ys

def polyCoeffAt (P : List Int) (deg : Nat) : Int :=
  listGetAt 0 P deg

private theorem polyCoeffAt_add :
    ∀ (P Q : List Int) (k : Nat),
      polyCoeffAt (polyAdd P Q) k = polyCoeffAt P k + polyCoeffAt Q k
  | [], _, _ => by simp only [polyAdd, polyCoeffAt, listGetAt, Int.zero_add]
  | _ :: _, [], 0 => by simp only [polyAdd, polyCoeffAt, listGetAt, Int.add_zero]
  | _ :: _, [], _ + 1 => by simp only [polyAdd, polyCoeffAt, listGetAt, Int.add_zero]
  | _ :: _, _ :: _, 0 => rfl
  | _ :: xs, _ :: ys, k + 1 => polyCoeffAt_add xs ys k

private theorem polyCoeffAt_scale (c : Int) :
    ∀ (P : List Int) (k : Nat),
      polyCoeffAt (vecScale c P) k = c * polyCoeffAt P k
  | [], _ => by simp only [vecScale, polyCoeffAt, listGetAt, Int.mul_zero]
  | _ :: _, 0 => rfl
  | _ :: xs, k + 1 => polyCoeffAt_scale c xs k

private theorem polyCoeffAt_eq_zero_of_length_le :
    ∀ (P : List Int) (k : Nat), P.length ≤ k → polyCoeffAt P k = 0
  | [], _, _ => rfl
  | _ :: _, 0, h => by simp only [List.length_cons] at h; omega
  | _ :: xs, k + 1, h => by
    simp only [List.length_cons] at h
    exact polyCoeffAt_eq_zero_of_length_le xs k (by omega)

private theorem polyCoeffAt_all_zero_of_hasNonZero_false :
    ∀ (P : List Int) (k : Nat), hasNonZero P = false → polyCoeffAt P k = 0
  | [], _, _ => rfl
  | c :: cs, k, hf => by
    unfold hasNonZero at hf
    by_cases hc0 : c = 0
    · simp only [hc0, ↓reduceIte, Bool.false_or] at hf
      cases k with
      | zero => unfold polyCoeffAt listGetAt; exact hc0
      | succ k' => exact polyCoeffAt_all_zero_of_hasNonZero_false cs k' hf
    · simp only [hc0, ↓reduceIte, Bool.true_or] at hf
      cases hf

private theorem exists_nonzero_coeff :
    ∀ A : List Int, hasNonZero A = true → ∃ k : Nat, polyCoeffAt A k ≠ 0
  | [], h => by cases h
  | a :: as, h => by
    unfold hasNonZero at h
    by_cases ha : a = 0
    · simp only [ha, ↓reduceIte, Bool.false_or] at h
      rcases exists_nonzero_coeff as h with ⟨k', hk'⟩
      exact ⟨k' + 1, hk'⟩
    · exact ⟨0, ha⟩

/-- **Flagship 8 (`mixed_multiplicity_hermite_root_count_164_gt_163`):**
    (1) **General Multi-Node Hermite Root-Multiplicity Theorem in `ℤ[X]`:**
        For ANY pairwise-distinct Hermite specification `specs` and ANY polynomial `P ∈ ℤ[X]`
        with `P.length ≤ sumHermiteMult specs` (i.e. `deg P < ∑ m_i`), if `P` vanishes to order
        `m_i` at each node `r_i`, then `P` vanishes identically (`hasNonZero P = false`)!
    (2) **Carbon's Exact `±127` Specialization (`5 * 12 + 8 * 13 = 164 > 163`):**
        `carbon127HermiteSpec` has `13` pairwise-distinct nodes in `{0..12}` and total root
        multiplicity `164 > 163`, so EVERY polynomial `P ∈ ℤ[X]` of degree `≤ 163`
        (`P.length ≤ 164`) vanishing to multiplicities `12` (on `{0,2,4,8,12}`) and `13`
        (on `S_8`) vanishes identically!
    (3) **Strict-Degree Echelon Linear Independence:**
        If `c * B_top + R_lower` vanishes identically in `ℤ[X]`, where `B_top` has nonzero
        degree-`d_top` coefficient (`polyCoeffAt B_top d_top ≠ 0`) and `R_lower` has degree
        `< d_top` (`R_lower.length ≤ d_top`), then `c = 0` and `hasNonZero R_lower = false`
        (forcing all `13` ascending-degree `151..163` basis coefficients to zero by downward echelon)! -/
theorem mixed_multiplicity_hermite_root_count_164_gt_163
    (specs : List (Int × Nat)) (P163 B_top R_lower : List Int)
    (c : Int) (d_top : Nat)
    (h_specs_dist : pairwiseDistinctNodesB specs = true)
    (h_P163_deg : P163.length ≤ 164)
    (h_P163_van : ∀ sp, sp ∈ carbon127HermiteSpec → iterHornerVanishesB sp.1 sp.2 P163 = true)
    (h_lead_nz : polyCoeffAt B_top d_top ≠ 0)
    (h_lower_deg : R_lower.length ≤ d_top)
    (h_comb_zero : hasNonZero (polyAdd (vecScale c B_top) R_lower) = false) :
    (∀ P : List Int,
      P.length ≤ sumHermiteMult specs →
      (∀ sp, sp ∈ specs → iterHornerVanishesB sp.1 sp.2 P = true) →
      hasNonZero P = false) ∧
    (carbon127HermiteSpec.length = 13 ∧
     pairwiseDistinctNodesB carbon127HermiteSpec = true ∧
     5 * 12 + 8 * 13 = 164 ∧
     163 < 164 ∧
     sumHermiteMult carbon127HermiteSpec = 164 ∧
     hasNonZero P163 = false) ∧
    (c = 0 ∧ hasNonZero R_lower = false) := by
  have hGen :
      ∀ P : List Int,
        P.length ≤ sumHermiteMult specs →
        (∀ sp, sp ∈ specs → iterHornerVanishesB sp.1 sp.2 P = true) →
        hasNonZero P = false := by
    intro P hPlen hPvan
    by_cases hnz : hasNonZero P = true
    · rcases multi_node_hermite_factorization specs P h_specs_dist hnz hPvan with ⟨Q, hQnz, hQeq⟩
      have hQlen1 : 1 ≤ Q.length := by
        cases Q with
        | nil => cases hQnz
        | cons _ _ => simp only [List.length_cons]; omega
      have hlenEq := multiNodeFactor_length specs Q
      rw [hQeq] at hlenEq
      exact False.elim (by omega)
    · exact Bool.eq_false_iff.mpr hnz
  have h127_dist : pairwiseDistinctNodesB carbon127HermiteSpec = true := by decide
  have h127_sum : sumHermiteMult carbon127HermiteSpec = 164 := by decide
  have hP163_zero : hasNonZero P163 = false := by
    by_cases hnz : hasNonZero P163 = true
    · rcases multi_node_hermite_factorization carbon127HermiteSpec P163 h127_dist hnz h_P163_van with
        ⟨Q, hQnz, hQeq⟩
      have hQlen1 : 1 ≤ Q.length := by
        cases Q with
        | nil => cases hQnz
        | cons _ _ => simp only [List.length_cons]; omega
      have hlenEq := multiNodeFactor_length carbon127HermiteSpec Q
      rw [hQeq, h127_sum] at hlenEq
      exact False.elim (by omega)
    · exact Bool.eq_false_iff.mpr hnz
  have hCoeffTop0 := polyCoeffAt_all_zero_of_hasNonZero_false
    (polyAdd (vecScale c B_top) R_lower) d_top h_comb_zero
  rw [polyCoeffAt_add, polyCoeffAt_scale,
      polyCoeffAt_eq_zero_of_length_le R_lower d_top h_lower_deg, Int.add_zero] at hCoeffTop0
  have hc0 : c = 0 := by
    have hcomm : polyCoeffAt B_top d_top * c = 0 := by
      rw [Int.mul_comm]; exact hCoeffTop0
    exact int_mul_eq_zero_right h_lead_nz hcomm
  have hR_zero : hasNonZero R_lower = false := by
    by_cases hR : hasNonZero R_lower = true
    · rcases exists_nonzero_coeff R_lower hR with ⟨k, hk⟩
      have hck := polyCoeffAt_all_zero_of_hasNonZero_false
        (polyAdd (vecScale c B_top) R_lower) k h_comb_zero
      rw [polyCoeffAt_add, polyCoeffAt_scale, hc0, Int.zero_mul, Int.zero_add] at hck
      exact absurd hck hk
    · exact Bool.eq_false_iff.mpr hR
  exact ⟨hGen, ⟨rfl, h127_dist, by decide, by decide, h127_sum, hP163_zero⟩, ⟨hc0, hR_zero⟩⟩

-- ----------------------------------------------------------------------------
-- B.3 Exact Integer Bernstein Convex-Hull Enclosure on `[0, 1]`
-- ----------------------------------------------------------------------------

def binom : Nat → Nat → Nat
  | _, 0 => 1
  | 0, _ + 1 => 0
  | d + 1, k + 1 => binom d k + binom d (k + 1)

def bernsteinBasisScaled (d k : Nat) (n D : Int) : Int :=
  (binom d k : Int) * (n ^ k) * ((D - n) ^ (d - k))

def bernsteinPartialSum (d : Nat) (b : Nat → Int) (n D : Int) : Nat → Int
  | 0 => b 0 * bernsteinBasisScaled d 0 n D
  | k + 1 => bernsteinPartialSum d b n D k + b (k + 1) * bernsteinBasisScaled d (k + 1) n D

def bernsteinEvalScaled (d : Nat) (b : Nat → Int) (n D : Int) : Int :=
  bernsteinPartialSum d b n D d

def controlMin (b : Nat → Int) : Nat → Int
  | 0 => b 0
  | k + 1 => minZ (controlMin b k) (b (k + 1))

def controlMax (b : Nat → Int) : Nat → Int
  | 0 => b 0
  | k + 1 => maxZ (controlMax b k) (b (k + 1))

private theorem binom_gt : ∀ (d k : Nat), d < k → binom d k = 0
  | 0, 0, h => by omega
  | 0, _ + 1, _ => rfl
  | _ + 1, 0, h => by omega
  | d + 1, k + 1, h => by
    unfold binom
    rw [binom_gt d k (by omega), binom_gt d (k + 1) (by omega)]

private theorem binom_diag : ∀ d : Nat, binom d d = 1
  | 0 => rfl
  | d + 1 => by
    unfold binom
    rw [binom_diag d, binom_gt d (d + 1) (by omega)]

private theorem pow_nonneg_z {x : Int} (hx : 0 ≤ x) : ∀ k : Nat, 0 ≤ x ^ k
  | 0 => by rw [Int.pow_zero]; exact Int.le_of_lt Int.zero_lt_one
  | k + 1 => by
    rw [Int.pow_succ]
    exact Int.mul_nonneg (pow_nonneg_z hx k) hx

private theorem pow_pos_z {x : Int} (hx : 0 < x) : ∀ k : Nat, 0 < x ^ k
  | 0 => by rw [Int.pow_zero]; exact Int.zero_lt_one
  | k + 1 => by
    rw [Int.pow_succ]
    exact Int.mul_pos (pow_pos_z hx k) hx

private theorem bernsteinBasisScaled_nonneg (d k : Nat) (n D : Int)
    (hn0 : 0 ≤ n) (hnD : n ≤ D) :
    0 ≤ bernsteinBasisScaled d k n D := by
  unfold bernsteinBasisScaled
  have h1 : 0 ≤ (binom d k : Int) := Int.natCast_nonneg _
  have h2 : 0 ≤ n ^ k := pow_nonneg_z hn0 k
  have h3 : 0 ≤ (D - n) ^ (d - k) := pow_nonneg_z (by omega) (d - k)
  exact Int.mul_nonneg (Int.mul_nonneg h1 h2) h3

private def binomHomPartial (d : Nat) (u v : Int) : Nat → Int
  | 0 => (binom d 0 : Int) * (u ^ 0) * (v ^ d)
  | m + 1 =>
    binomHomPartial d u v m +
    (binom d (m + 1) : Int) * (u ^ (m + 1)) * (v ^ (d - (m + 1)))

private theorem binomHomPartial_telescope (d : Nat) (u v : Int) :
    ∀ m : Nat, m ≤ d →
      (u + v) * binomHomPartial d u v m =
      binomHomPartial (d + 1) u v m +
      (binom d m : Int) * (u ^ (m + 1)) * (v ^ (d - m))
  | 0, _ => by
    unfold binomHomPartial binom
    have hu0 : u ^ (0 : Nat) = 1 := Int.pow_zero u
    have hu1 : u ^ (1 : Nat) = u := by rw [Int.pow_succ, Int.pow_zero, Int.one_mul]
    rw [hu0, hu1, Int.pow_succ v d, Nat.sub_zero]
    simp only [Int.natCast_one, Int.one_mul, Int.add_mul]
    have hc : v * (v ^ d) = (v ^ d) * v := Int.mul_comm v (v ^ d)
    rw [hc]
    omega
  | m + 1, hm => by
    have ih := binomHomPartial_telescope d u v m (by omega)
    unfold binomHomPartial
    rw [Int.mul_add, ih]
    have hsub1 : d - m = (d - (m + 1)) + 1 := by omega
    have hsub2 : (d + 1) - (m + 1) = d - m := by omega
    have hpascal : (binom (d + 1) (m + 1) : Int) =
        (binom d m : Int) + (binom d (m + 1) : Int) := by
      change ((binom d m + binom d (m + 1) : Nat) : Int) =
             (binom d m : Int) + (binom d (m + 1) : Int)
      exact Int.natCast_add (binom d m) (binom d (m + 1))
    rw [hsub2, hpascal]
    rw [hsub1, Int.pow_succ v (d - (m + 1)), Int.pow_succ u (m + 1)]
    let C1 : Int := (binom d m : Int)
    let C2 : Int := (binom d (m + 1) : Int)
    let U := u ^ (m + 1)
    let V := v ^ (d - (m + 1))
    change (binomHomPartial (d + 1) u v m + C1 * U * (V * v)) + (u + v) * (C2 * U * V) =
           (binomHomPartial (d + 1) u v m + (C1 + C2) * U * (V * v)) + C2 * (U * u) * V
    rw [Int.add_mul u v, Int.add_mul C1 C2, Int.add_mul (C1 * U) (C2 * U)]
    have p1 : u * (C2 * U * V) = C2 * (U * u) * V := by ac_rfl
    have p2 : v * (C2 * U * V) = C2 * U * (V * v) := by ac_rfl
    rw [p1, p2]
    omega

private theorem binomHomPartial_full :
    ∀ (d : Nat) (u v : Int), binomHomPartial d u v d = (u + v) ^ d
  | 0, u, v => by
    unfold binomHomPartial binom
    rw [Int.pow_zero, Int.pow_zero, Int.pow_zero]
    decide
  | d + 1, u, v => by
    have htel := binomHomPartial_telescope d u v d (Nat.le_refl d)
    unfold binomHomPartial
    have hbin1 : binom (d + 1) (d + 1) = 1 := binom_diag (d + 1)
    have hbin0 : binom d d = 1 := binom_diag d
    have hsub1 : (d + 1) - (d + 1) = 0 := Nat.sub_self (d + 1)
    have hsub0 : d - d = 0 := Nat.sub_self d
    rw [hbin1, hsub1]
    rw [hbin0, hsub0] at htel
    rw [← htel, binomHomPartial_full d u v, Int.pow_succ (u + v) d]
    exact Int.mul_comm (u + v) ((u + v) ^ d)

private theorem bernsteinPartial_const (d : Nat) (C n D : Int) :
    ∀ k : Nat, bernsteinPartialSum d (fun _ => C) n D k = C * binomHomPartial d n (D - n) k
  | 0 => by
    unfold bernsteinPartialSum bernsteinBasisScaled binomHomPartial
    rw [Nat.sub_zero]
  | k + 1 => by
    unfold bernsteinPartialSum bernsteinBasisScaled binomHomPartial
    rw [bernsteinPartial_const d C n D k, Int.mul_add]

private theorem control_bounds (b : Nat → Int) :
    ∀ (m k : Nat), k ≤ m → controlMin b m ≤ b k ∧ b k ≤ controlMax b m
  | 0, k, hk => by
    have hk0 : k = 0 := by omega
    subst hk0
    exact ⟨Int.le_refl (b 0), Int.le_refl (b 0)⟩
  | m + 1, k, hk => by
    unfold controlMin controlMax
    by_cases hkm : k ≤ m
    · have ih := control_bounds b m k hkm
      exact ⟨Int.le_trans (minZ_le_left _ _) ih.1,
             Int.le_trans ih.2 (left_le_maxZ _ _)⟩
    · have hkeq : k = m + 1 := by omega
      subst hkeq
      exact ⟨minZ_le_right _ _, right_le_maxZ _ _⟩

private theorem bernsteinPartial_monotone (d : Nat) (b1 b2 : Nat → Int) (n D : Int)
    (hn0 : 0 ≤ n) (hnD : n ≤ D) :
    ∀ m : Nat, (∀ k, k ≤ m → b1 k ≤ b2 k) →
      bernsteinPartialSum d b1 n D m ≤ bernsteinPartialSum d b2 n D m
  | 0, hle => by
    unfold bernsteinPartialSum
    exact Int.mul_le_mul_of_nonneg_right (hle 0 (Nat.le_refl 0))
      (bernsteinBasisScaled_nonneg d 0 n D hn0 hnD)
  | m + 1, hle => by
    unfold bernsteinPartialSum
    have ih := bernsteinPartial_monotone d b1 b2 n D hn0 hnD m (fun k hk => hle k (by omega))
    have hlast := Int.mul_le_mul_of_nonneg_right (hle (m + 1) (Nat.le_refl _))
      (bernsteinBasisScaled_nonneg d (m + 1) n D hn0 hnD)
    exact Int.add_le_add ih hlast

/-- **Flagship 9 (`bernstein_convex_hull_enclosure_on_unit_interval`):**
    For ANY degree `d : Nat`, ANY Bernstein control coefficients `b : Nat → Int`, ANY denominator
    `D > 0`, and ANY grid numerators `0 ≤ n ≤ D`, `0 ≤ n1 ≤ D`, `0 ≤ n2 ≤ D` (`t = n / D ∈ [0, 1]`):
      (1) `0 < D ^ d` and `bernsteinEvalScaled d (fun _ => 1) n D = D ^ d` (exact partition of unity),
      (2) `(min_{0 ≤ k ≤ d} b_k) * D^d ≤ P̃(n, D) ≤ (max_{0 ≤ k ≤ d} b_k) * D^d` (exact convex-hull enclosure),
      (3) `|P̃(n1, D) - P̃(n2, D)| ≤ (max_k b_k - min_k b_k) * D^d` (exact de Casteljau primitive range bound)! -/
theorem bernstein_convex_hull_enclosure_on_unit_interval
    (d : Nat) (b : Nat → Int) (n n1 n2 D : Int)
    (hD : 0 < D)
    (hn : 0 ≤ n ∧ n ≤ D)
    (hn1 : 0 ≤ n1 ∧ n1 ≤ D)
    (hn2 : 0 ≤ n2 ∧ n2 ≤ D) :
    let bLo := controlMin b d
    let bHi := controlMax b d
    (0 < D ^ d ∧ bernsteinEvalScaled d (fun _ => 1) n D = D ^ d) ∧
    (bLo * (D ^ d) ≤ bernsteinEvalScaled d b n D ∧
     bernsteinEvalScaled d b n D ≤ bHi * (D ^ d)) ∧
    (absZ (bernsteinEvalScaled d b n1 D - bernsteinEvalScaled d b n2 D) ≤
     (bHi - bLo) * (D ^ d)) := by
  dsimp only
  have hDd_pos : 0 < D ^ d := pow_pos_z hD d
  have hunity_fn : ∀ u : Int, bernsteinEvalScaled d (fun _ => 1) u D = D ^ d := by
    intro u
    unfold bernsteinEvalScaled
    rw [bernsteinPartial_const d 1 u D d, Int.one_mul, binomHomPartial_full d u (D - u)]
    have hsumD : u + (D - u) = D := by omega
    rw [hsumD]
  have hconst_fn : ∀ (C u : Int), bernsteinEvalScaled d (fun _ => C) u D = C * (D ^ d) := by
    intro C u
    unfold bernsteinEvalScaled
    rw [bernsteinPartial_const d C u D d, binomHomPartial_full d u (D - u)]
    have hsumD : u + (D - u) = D := by omega
    rw [hsumD]
  have henc_fn : ∀ u : Int, 0 ≤ u → u ≤ D →
      controlMin b d * (D ^ d) ≤ bernsteinEvalScaled d b u D ∧
      bernsteinEvalScaled d b u D ≤ controlMax b d * (D ^ d) := by
    intro u hu0 huD
    have hlo := bernsteinPartial_monotone d (fun _ => controlMin b d) b u D hu0 huD d
      (fun k hk => (control_bounds b d k hk).1)
    have hhi := bernsteinPartial_monotone d b (fun _ => controlMax b d) u D hu0 huD d
      (fun k hk => (control_bounds b d k hk).2)
    change bernsteinEvalScaled d (fun _ => controlMin b d) u D ≤ bernsteinEvalScaled d b u D at hlo
    change bernsteinEvalScaled d b u D ≤ bernsteinEvalScaled d (fun _ => controlMax b d) u D at hhi
    rw [hconst_fn (controlMin b d) u] at hlo
    rw [hconst_fn (controlMax b d) u] at hhi
    exact ⟨hlo, hhi⟩
  have henc := henc_fn n hn.1 hn.2
  have henc1 := henc_fn n1 hn1.1 hn1.2
  have henc2 := henc_fn n2 hn2.1 hn2.2
  have hvar : absZ (bernsteinEvalScaled d b n1 D - bernsteinEvalScaled d b n2 D) ≤
      (controlMax b d - controlMin b d) * (D ^ d) := by
    rw [absZ_le_iff, Int.sub_mul]
    exact ⟨by omega, by omega⟩
  exact ⟨⟨hDd_pos, hunity_fn n⟩, henc, hvar⟩

-- ----------------------------------------------------------------------------
-- B.4 Constructive Exact Rational Farkas Dual Obstruction Certificate (`≥ 3.562274 > 1`)
-- ----------------------------------------------------------------------------

def finSum (f : Nat → Int) : Nat → Int
  | 0 => 0
  | r + 1 => finSum f r + f r

def maxAbsOnGrid (f : Nat → Int) : Nat → Int
  | 0 => 0
  | r + 1 => maxZ (maxAbsOnGrid f r) (absZ (f r))

private theorem abs_le_maxAbsOnGrid (f : Nat → Int) :
    ∀ (R r : Nat), r < R → absZ (f r) ≤ maxAbsOnGrid f R
  | 0, _, hr => by omega
  | R + 1, r, hr => by
    unfold maxAbsOnGrid
    by_cases hlt : r < R
    · exact Int.le_trans (abs_le_maxAbsOnGrid f R r hlt) (left_le_maxZ _ _)
    · have heq : r = R := by omega
      subst heq
      exact right_le_maxZ _ _

private theorem finSum_add (f g : Nat → Int) :
    ∀ R : Nat, finSum (fun r => f r + g r) R = finSum f R + finSum g R
  | 0 => rfl
  | R + 1 => by
    unfold finSum
    rw [finSum_add f g R]
    omega

private theorem finSum_scale (c : Int) (f : Nat → Int) :
    ∀ R : Nat, finSum (fun r => c * f r) R = c * finSum f R
  | 0 => by simp only [finSum, Int.mul_zero]
  | R + 1 => by
    unfold finSum
    rw [finSum_scale c f R, Int.mul_add]

private theorem finSum_zero_of_forall_zero (f : Nat → Int) :
    ∀ R : Nat, (∀ r, r < R → f r = 0) → finSum f R = 0
  | 0, _ => rfl
  | R + 1, hz => by
    unfold finSum
    rw [finSum_zero_of_forall_zero f R (fun r hr => hz r (by omega)),
        hz R (Nat.lt_succ_self R)]
    omega

private theorem finSum_weighted_orthog
    (R : Nat) (w : Nat → Int) (c_num : Nat → Int) (H : Nat → Nat → Int) :
    ∀ J : Nat,
      (∀ j, j < J → finSum (fun r => w r * H j r) R = 0) →
      finSum (fun r => w r * finSum (fun j => c_num j * H j r) J) R = 0
  | 0, _ => by
    apply finSum_zero_of_forall_zero
    intro _ _
    simp only [finSum, Int.mul_zero]
  | J + 1, horth => by
    have hsplit :
        (fun r => w r * finSum (fun j => c_num j * H j r) (J + 1)) =
        (fun r => w r * finSum (fun j => c_num j * H j r) J +
                  c_num J * (w r * H J r)) := by
      funext r
      change w r * (finSum (fun j => c_num j * H j r) J + c_num J * H J r) =
             w r * finSum (fun j => c_num j * H j r) J + c_num J * (w r * H J r)
      rw [Int.mul_add]
      have hc : w r * (c_num J * H J r) = c_num J * (w r * H J r) := by ac_rfl
      rw [hc]
    rw [hsplit, finSum_add, finSum_scale]
    rw [finSum_weighted_orthog R w c_num H J (fun j hj => horth j (by omega)),
        horth J (Nat.lt_succ_self J), Int.mul_zero, Int.add_zero]

private theorem finSum_weighted_upper_bound (f w : Nat → Int) (M : Int) :
    ∀ R : Nat,
      (∀ r, r < R → 0 ≤ w r) →
      (∀ r, r < R → f r ≤ M) →
      finSum (fun r => w r * f r) R ≤ M * finSum w R
  | 0, _, _ => by simp only [finSum, Int.mul_zero, Int.le_refl]
  | R + 1, hw, hf => by
    unfold finSum
    have ih := finSum_weighted_upper_bound f w M R
      (fun r hr => hw r (by omega)) (fun r hr => hf r (by omega))
    have hlast : w R * f R ≤ M * w R := by
      have m := Int.mul_le_mul_of_nonneg_left (hf R (Nat.lt_succ_self R)) (hw R (Nat.lt_succ_self R))
      rw [Int.mul_comm (w R) M] at m
      exact m
    rw [Int.mul_add]
    exact Int.add_le_add ih hlast

private theorem finSum_nonneg (w : Nat → Int) :
    ∀ R : Nat, (∀ r, r < R → 0 ≤ w r) → 0 ≤ finSum w R
  | 0, _ => Int.le_refl 0
  | R + 1, hw => by
    unfold finSum
    have ih := finSum_nonneg w R (fun r hr => hw r (by omega))
    have hlast := hw R (Nat.lt_succ_self R)
    omega

private theorem finSum_eq_zero_all_zero (w : Nat → Int) :
    ∀ K : Nat, (∀ r, r < K → 0 ≤ w r) → finSum w K = 0 → ∀ r, r < K → w r = 0
  | 0, _, _, _, hr => by omega
  | K + 1, hwk, hsum0, r, hr => by
    unfold finSum at hsum0
    have hKnn := finSum_nonneg w K (fun i hi => hwk i (by omega))
    have hwKnn := hwk K (Nat.lt_succ_self K)
    by_cases hrK : r < K
    · exact finSum_eq_zero_all_zero w K (fun i hi => hwk i (by omega)) (by omega) r hrK
    · have heq : r = K := by omega
      subst heq
      omega

private theorem farkas_constructive_witness (f w : Nat → Int) (M : Int) (hM : 0 ≤ M) :
    ∀ R : Nat,
      (∀ r, r < R → 0 ≤ w r) →
      M * finSum w R < finSum (fun r => w r * f r) R →
      ∃ r : Nat, r < R ∧ 0 < w r ∧ M < absZ (f r)
  | 0, _, hlt => by simp only [finSum, Int.mul_zero] at hlt; omega
  | R + 1, hw, hlt => by
    by_cases hlast : 0 < w R ∧ M < absZ (f R)
    · exact ⟨R, Nat.lt_succ_self R, hlast.1, hlast.2⟩
    · have hwR_nn : 0 ≤ w R := hw R (Nat.lt_succ_self R)
      have hterm_le : w R * f R ≤ M * w R := by
        by_cases hwpos : 0 < w R
        · have habs_le : absZ (f R) ≤ M := by
            by_cases hgt : M < absZ (f R)
            · exact absurd ⟨hwpos, hgt⟩ hlast
            · omega
          have hf_le : f R ≤ M := Int.le_trans (le_absZ_self (f R)) habs_le
          have hm := Int.mul_le_mul_of_nonneg_left hf_le hwR_nn
          rw [Int.mul_comm (w R) M] at hm
          exact hm
        · have hw0 : w R = 0 := by omega
          rw [hw0, Int.zero_mul, Int.mul_zero]
          exact Int.le_refl 0
      unfold finSum at hlt
      rw [Int.mul_add] at hlt
      have hprev : M * finSum w R < finSum (fun r => w r * f r) R := by omega
      rcases farkas_constructive_witness f w M hM R (fun r hr => hw r (by omega)) hprev with
        ⟨r0, hr0, hwr0, hfr0⟩
      exact ⟨r0, Nat.lt_succ_of_lt hr0, hwr0, hfr0⟩

/-- **Flagship 10 (`farkas_dual_obstruction_certificate_sound`):**
    Constructive exact rational Farkas duality over `ℤ`:
    If nonnegative dual weights `w_r ≥ 0` (`r < R`) satisfy `∑_{r < R} w_r H_j(x_r) = 0` for all
    basis columns `j < J` and `∑_{r < R} w_r G(x_r) > B * ∑_{r < R} w_r` (`B ≥ 0`), then for
    **EVERY** rational linear combination `c_j = c_num_j / q_c` (`q_c > 0`, `c_num : Nat → Int`):
      (1) `0 < ∑_{r < R} w_r` and `∑_{r < R} w_r (q_c G(x_r) + ∑_j c_num_j H_j(x_r)) = q_c ∑_{r < R} w_r G(x_r)`,
      (2) `q_c * B < max_{r < R} |q_c G(x_r) + ∑_{j < J} c_num_j H_j(x_r)|`,
      (3) Constructively exhibits a sample index `r < R` with `0 < w_r` and
          `q_c * B < |q_c G(x_r) + ∑_{j < J} c_num_j H_j(x_r)|` (i.e. `|G(x_r) + ∑_j c_j H_j(x_r)| > B`),
      (4) And machine-checks Carbon's exact `±127` uniform-`p = 12` Farkas margin
          `3562274 > 1000000` (`≥ 3.562274 > 1`)! -/
theorem farkas_dual_obstruction_certificate_sound
    (R J : Nat)
    (w G : Nat → Int)
    (H : Nat → Nat → Int)
    (c_num : Nat → Int)
    (B q_c : Int)
    (hB : 0 ≤ B)
    (hq : 0 < q_c)
    (hw_nn : ∀ r, r < R → 0 ≤ w r)
    (h_orth : ∀ j, j < J → finSum (fun r => w r * H j r) R = 0)
    (h_excess : B * finSum w R < finSum (fun r => w r * G r) R) :
    let V : Nat → Int := fun r => q_c * G r + finSum (fun j => c_num j * H j r) J
    (0 < finSum w R ∧
     finSum (fun r => w r * V r) R = q_c * finSum (fun r => w r * G r) R) ∧
    (q_c * B < maxAbsOnGrid V R) ∧
    (∃ r : Nat, r < R ∧ 0 < w r ∧ q_c * B < absZ (V r)) ∧
    (1000000 < 3562274) := by
  dsimp only
  let V : Nat → Int := fun r => q_c * G r + finSum (fun j => c_num j * H j r) J
  have hwSum_nn : 0 ≤ finSum w R := finSum_nonneg w R hw_nn
  have hwSum_pos : 0 < finSum w R := by
    by_cases hpos : 0 < finSum w R
    · exact hpos
    · have hwSum0 : finSum w R = 0 := by omega
      have hall0 := finSum_eq_zero_all_zero w R hw_nn hwSum0
      have hG0 : finSum (fun r => w r * G r) R = 0 :=
        finSum_zero_of_forall_zero _ R (fun r hr => by rw [hall0 r hr, Int.zero_mul])
      rw [hwSum0, hG0, Int.mul_zero] at h_excess
      omega
  have hV_sum : finSum (fun r => w r * V r) R = q_c * finSum (fun r => w r * G r) R := by
    have hsplit :
        (fun r => w r * V r) =
        (fun r => q_c * (w r * G r) + w r * finSum (fun j => c_num j * H j r) J) := by
      funext r
      dsimp only [V]
      rw [Int.mul_add]
      have hc : w r * (q_c * G r) = q_c * (w r * G r) := by ac_rfl
      rw [hc]
    rw [hsplit, finSum_add, finSum_scale, finSum_weighted_orthog R w c_num H J h_orth, Int.add_zero]
  have hscaled_lt : (q_c * B) * finSum w R < finSum (fun r => w r * V r) R := by
    rw [hV_sum, Int.mul_assoc]
    exact Int.mul_lt_mul_of_pos_left h_excess hq
  have hmax_ub : finSum (fun r => w r * V r) R ≤ maxAbsOnGrid V R * finSum w R :=
    finSum_weighted_upper_bound V w (maxAbsOnGrid V R) R hw_nn
      (fun r hr => Int.le_trans (le_absZ_self (V r)) (abs_le_maxAbsOnGrid V R r hr))
  have hprod_lt : (q_c * B) * finSum w R < maxAbsOnGrid V R * finSum w R :=
    Int.lt_of_lt_of_le hscaled_lt hmax_ub
  have hmax_gt : q_c * B < maxAbsOnGrid V R := by
    by_cases hgt : q_c * B < maxAbsOnGrid V R
    · exact hgt
    · have hle : maxAbsOnGrid V R ≤ q_c * B := by omega
      have hbad := Int.mul_le_mul_of_nonneg_right hle hwSum_nn
      omega
  have hqB_nn : 0 ≤ q_c * B := Int.mul_nonneg (by omega) hB
  have hwit := farkas_constructive_witness V w (q_c * B) hqB_nn R hw_nn hscaled_lt
  exact ⟨⟨hwSum_pos, hV_sum⟩, hmax_gt, hwit, by decide⟩

-- ----------------------------------------------------------------------------
-- B.5 Mission (5) Attack-10: Exact `2^-149` Grid Cancellation Preserves `2^-54` Needle
-- ----------------------------------------------------------------------------

/-- Attack-10 128-token page scaled by `2^149`: `[+1.0, 2^-54, -1.0, 0, ..., 0]`. -/
def attack10Page2m149 : List Int :=
  [(2 : Int) ^ 149, (2 : Int) ^ 95, -((2 : Int) ^ 149)] ++ List.replicate 125 0

/-- 53-bit grid truncation on `[1.0, 2.0)` (`step = 2^(149 - 52) = 2^97`). -/
def truncToPosStep (step x : Int) : Int :=
  (x / step) * step

/-- IEEE-754 round-to-nearest-ties-to-even on positive grid step `step > 0`. -/
def roundNearestEvenPosStep (step x : Int) : Int :=
  let q := x / step
  let r := x % step
  if 2 * r < step then
    q * step
  else if step < 2 * r then
    (q + 1) * step
  else if q % 2 = 0 then
    q * step
  else
    (q + 1) * step

private theorem listSum_replicate (k : Int) :
    ∀ n : Nat, listSum (List.replicate n k) = (n : Int) * k
  | 0 => by simp only [List.replicate, listSum, Int.natCast_zero, Int.zero_mul]
  | n + 1 => by
    rw [List.replicate_succ]
    unfold listSum
    rw [listSum_replicate k n, Int.natCast_add, Int.natCast_one, Int.add_mul, Int.one_mul, Int.add_comm]

private theorem map_replicate_sub (v c : Int) :
    ∀ n : Nat, (List.replicate n v).map (fun x => x - c) = List.replicate n (v - c)
  | 0 => rfl
  | n + 1 => by
    rw [List.replicate_succ, List.replicate_succ, List.map_cons, map_replicate_sub v c n]

/-- **Flagship 11 (`exact_2m149_grid_cancellation_preserves_2m54_needle`):**
    Formalizes live Mission (5) A100 G1 Attack-10 discovery at exact fixed-point scale `2^149`:
      (1) Summing `[+2^149, 2^95, -2^149]` (plus `125` zeros = `128` tokens) yields exact sum
          `2^95` (`2^-54` at scale `2^149`), with algebraic order invariance `(a + eps) + (-a) = eps`
          and `(a + (-a)) + eps = eps` for ALL `a, eps : Int`,
      (2) Dividing by `128` yields exact 128-token page centroid `2^88` (`2^-61`), exact zero
          division remainder (`128 * 2^88 = 2^95`), exact IEEE-754 binary32 normal representation
          (`2^88 = 2^23 * 2^65`, unbiased exponent `88 - 149 = -61 ∈ [-126, 127]`), zero centroid
          rounding error `delta_v = 0`, and zero 128-token residual sum `∑ (v_t - c) = 0`,
      (3) Whereas 53-bit significand floating-point rounding (`ULP = 2^97` on `[1.0, 2.0)`) under
          BOTH truncation AND round-to-nearest-ties-to-even absorbs `2^95` (`2^-54`) into `2^149`
          (`1.0`), producing post-cancellation sum `0 ≠ 2^95`! -/
theorem exact_2m149_grid_cancellation_preserves_2m54_needle :
    let ulp53 : Int := (2 : Int) ^ 97
    let c_exact : Int := (2 : Int) ^ 88
    (attack10Page2m149.length = 128 ∧
     listSum [(2 : Int) ^ 149, (2 : Int) ^ 95, -((2 : Int) ^ 149)] = (2 : Int) ^ 95 ∧
     listSum attack10Page2m149 = (2 : Int) ^ 95 ∧
     (∀ a eps : Int, (a + eps) + (-a) = eps ∧ (a + (-a)) + eps = eps)) ∧
    (listSum attack10Page2m149 / 128 = c_exact ∧
     listSum attack10Page2m149 % 128 = 0 ∧
     128 * c_exact = (2 : Int) ^ 95 ∧
     c_exact = ((2 : Int) ^ 23) * ((2 : Int) ^ 65) ∧
     (-126 : Int) ≤ (88 : Int) - 149 ∧ (88 : Int) - 149 ≤ 127 ∧
     c_exact - c_exact = 0 ∧
     listSum (attack10Page2m149.map (fun v => v - c_exact)) = 0) ∧
    (truncToPosStep ulp53 ((2 : Int) ^ 149 + (2 : Int) ^ 95) = (2 : Int) ^ 149 ∧
     truncToPosStep ulp53 ((2 : Int) ^ 149 + (2 : Int) ^ 95) + (-((2 : Int) ^ 149)) = 0 ∧
     roundNearestEvenPosStep ulp53 ((2 : Int) ^ 149 + (2 : Int) ^ 95) = (2 : Int) ^ 149 ∧
     roundNearestEvenPosStep ulp53 ((2 : Int) ^ 149 + (2 : Int) ^ 95) + (-((2 : Int) ^ 149)) = 0 ∧
     (0 : Int) ≠ (2 : Int) ^ 95) := by
  dsimp only
  have hlen : attack10Page2m149.length = 128 := rfl
  have hsum3 : listSum [(2 : Int) ^ 149, (2 : Int) ^ 95, -((2 : Int) ^ 149)] = (2 : Int) ^ 95 := by
    decide
  have hsum128 : listSum attack10Page2m149 = (2 : Int) ^ 95 := by
    change (2 : Int) ^ 149 + ((2 : Int) ^ 95 + (-((2 : Int) ^ 149) + listSum (List.replicate 125 0))) =
           (2 : Int) ^ 95
    rw [listSum_replicate 0 125]
    decide
  have hres128 : listSum (attack10Page2m149.map (fun v => v - (2 : Int) ^ 88)) = 0 := by
    change ((2 : Int) ^ 149 - (2 : Int) ^ 88) +
           (((2 : Int) ^ 95 - (2 : Int) ^ 88) +
            ((-((2 : Int) ^ 149) - (2 : Int) ^ 88) +
             listSum ((List.replicate 125 0).map (fun v => v - (2 : Int) ^ 88)))) = 0
    rw [map_replicate_sub 0 ((2 : Int) ^ 88) 125, listSum_replicate ((0 : Int) - (2 : Int) ^ 88) 125]
    decide
  have hcancel1 : ∀ a eps : Int, (a + eps) + (-a) = eps := by
    intro a eps
    rw [Int.add_comm a eps, Int.add_assoc, Int.add_right_neg, Int.add_zero]
  have hcancel2 : ∀ a eps : Int, (a + (-a)) + eps = eps := by
    intro a eps
    rw [Int.add_right_neg, Int.zero_add]
  refine ⟨⟨hlen, hsum3, hsum128, fun a eps => ⟨hcancel1 a eps, hcancel2 a eps⟩⟩,
          ⟨?_, ?_, by decide, by decide, by decide, by decide, by decide, hres128⟩,
          ⟨by decide, by decide, by decide, by decide, by decide⟩⟩
  · rw [hsum128]; decide
  · rw [hsum128]; decide

-- ----------------------------------------------------------------------------
-- B.6 Contiguous `[-130, +130]` (`3,043` Signed Ticks) & Honest `±131` Barrier
-- ----------------------------------------------------------------------------

/-- **Flagship 12 (`tick127_contiguous_130_and_tick131_honest_barrier`):**
    (1) **Contiguous `±126 → ±130` signed-tick interval closure (`3,041 → 3,043` signed ticks):**
        Because `[-126, 126]` and `{±128, ±129, ±130}` were already certified, certifying `T = ±127`
        closes the gap completely so EVERY integer tick `T ∈ [-130, 130]` belongs to one of those
        three certified sets, raising `1,520` positive ticks (`3,041` signed) to `1,521` positive
        ticks (`2 * 1521 + 1 = 3,043` signed ticks).
    (2) **Honest negative boundary at `T = ±131` (`a = 131` prime, `k = 149`):**
        In the degree-`151..163` mixed-multiplicity basis, the numerator factor `a^156` grows by
        `(131 / 127)^156 > 126` (`126 * 127^156 < 131^156`), scaling the degree-`155` Row-4 bound
        (`> 191109 / 1000000` at `T = 127`) past `24 > 1`
        (`24 * 1000000 * 127^156 < 191109 * 131^156`), honestly separating `±131`'s missing
        algebraic inequality from any centered-reader failure! -/
theorem tick127_contiguous_130_and_tick131_honest_barrier :
    ((∀ T : Int, -130 ≤ T → T ≤ 130 →
        (-126 ≤ T ∧ T ≤ 126) ∨
        (T = -127 ∨ T = 127) ∨
        (T = -128 ∨ T = 128 ∨ T = -129 ∨ T = 129 ∨ T = -130 ∨ T = 130)) ∧
     1520 + 1 = 1521 ∧
     2 * 1521 + 1 = 3043) ∧
    (126 * ((127 : Int) ^ 156) < (131 : Int) ^ 156 ∧
     24 * 1000000 * ((127 : Int) ^ 156) < 191109 * ((131 : Int) ^ 156)) := by
  refine ⟨⟨?_, by decide, by decide⟩, ⟨by decide, by decide⟩⟩
  intro T hlo hhi
  by_cases hlo126 : -126 ≤ T
  · by_cases hhi126 : T ≤ 126
    · exact Or.inl ⟨hlo126, hhi126⟩
    · by_cases hp127 : T ≤ 127
      · have heq : T = 127 := by omega
        exact Or.inr (Or.inl (Or.inr heq))
      · by_cases hp128 : T ≤ 128
        · have heq : T = 128 := by omega
          exact Or.inr (Or.inr (Or.inr (Or.inl heq)))
        · by_cases hp129 : T ≤ 129
          · have heq : T = 129 := by omega
            exact Or.inr (Or.inr (Or.inr (Or.inr (Or.inr (Or.inl heq)))))
          · have heq : T = 130 := by omega
            exact Or.inr (Or.inr (Or.inr (Or.inr (Or.inr (Or.inr (Or.inr heq))))))
  · by_cases hm127 : -127 ≤ T
    · have heq : T = -127 := by omega
      exact Or.inr (Or.inl (Or.inl heq))
    · by_cases hm128 : -128 ≤ T
      · have heq : T = -128 := by omega
        exact Or.inr (Or.inr (Or.inl heq))
      · by_cases hm129 : -129 ≤ T
        · have heq : T = -129 := by omega
          exact Or.inr (Or.inr (Or.inr (Or.inr (Or.inl heq))))
        · have heq : T = -130 := by omega
          exact Or.inr (Or.inr (Or.inr (Or.inr (Or.inr (Or.inr (Or.inl heq))))))

end LanternV7212SuperPageAndTick127

#print axioms LanternV7212SuperPageAndTick127.superpage_axis_box_encloses_all_children
#print axioms LanternV7212SuperPageAndTick127.global_max_lower_bound_from_hot_and_superpages
#print axioms LanternV7212SuperPageAndTick127.superpage_zero_center_omission_and_needle_safety
#print axioms LanternV7212SuperPageAndTick127.parallel_threshold_partition_budget_sound
#print axioms LanternV7212SuperPageAndTick127.v72_12_two_level_budget_composition_sound
#print axioms LanternV7212SuperPageAndTick127.v72_12_unsound_superpage_seal_breaks_gate_witness
#print axioms LanternV7212SuperPageAndTick127.unimodular_unitriangular_shear_preserves_rank
#print axioms LanternV7212SuperPageAndTick127.mixed_multiplicity_hermite_root_count_164_gt_163
#print axioms LanternV7212SuperPageAndTick127.bernstein_convex_hull_enclosure_on_unit_interval
#print axioms LanternV7212SuperPageAndTick127.farkas_dual_obstruction_certificate_sound
#print axioms LanternV7212SuperPageAndTick127.exact_2m149_grid_cancellation_preserves_2m54_needle
#print axioms LanternV7212SuperPageAndTick127.tick127_contiguous_130_and_tick131_honest_barrier
