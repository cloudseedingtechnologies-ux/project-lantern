/-!
# LanternCore.V7214HbmBreakerSoundness — Constructive Lean v4.36.0 Proofs for Project Lantern V72.14 ("HBM-Breaker")

Mechanizes six constructive public flagship theorems (`ZERO Classical.choice`, `ZERO sorryAx`,
`ZERO` custom axioms, `Init`-only) establishing all mathematical guarantees of V72.14:

  1. `v7214_centroid_tail_fold_sound`:
     Proves arbitrary-dimension (`ℤ^d`) soundness of Centroid Tail-Folding: partitioning omitted
     pages into kept pages (`p.keep = true`) and folded low-mass tail pages (`p.keep = false`),
     replacing `μ_p * c_v[p]` with `0` in `N_bar` for folded pages while adding `μ_p * ‖c_v[p]‖_2`
     to `r_ball`, preserves the exact Euclidean residual ball `‖N_true - N_bar_fold‖_2 ≤ r_ball_fold`
     and exact `1/10` relative accuracy (`100 * ‖N_true - D_true * z‖_2^2 ≤ ‖N_true‖_2^2`).
  2. `v7214_ogd_head_tail_split_sound`:
     Proves arbitrary-dimension (`ℤ^d`) soundness of OGD Tail-Folding: partitioning omitted pages
     `Om = Head ∪ Tail` and adding `tail_K = ∑_{p ∈ Tail} H_p * (99 * ‖c_v[p]‖_2 + 100 * ‖z‖_2 + τ)`
     directly to any valid OGD head bound `K_head` preserves `K_head + tail_K ≤ τ * D_bar → ‖V_all‖_2 ≤ τ * D_true`
     (where `D_true = D_bar + ∑_{Om} d_p`), certifying exact `1/10` relative accuracy when `τ ≤ 10 * z_lo`.
  3. `v7214_aligned_tail_fold_no_underestimate`:
     Proves that even when all `k` folded tail vectors align identically (`c_v[i] = α_i * u`,
     `μ_i ≥ 0, α_i ≥ 0`), the scalar triangle-inequality fold `∑_i μ_i * (α_i * ‖u‖_2)` never
     underestimates `‖∑_i μ_i * c_v[i]‖_2`, achieves exact equality (`=`) when `‖u‖_2 = uNorm`,
     and strictly exceeds (`>`) the unsound sub-Gaussian sum-of-squares whenever `≥ 2` terms are positive.
  4. `v7214_dp4a_cold_fp64_hot_hybrid_interval_sound`:
     Proves 32-bit signed accumulator safety (`|∑_{c < 128} q_c k_c| ≤ 2,064,512 < 2^31 - 1`),
     exact bilinear quantization error decomposition for `__dp4a` INT8 cold-page scores, and exact
     outward interval composition with IEEE-754 FP64 hot-token scores under common FP64 shift `S_shift64`
     and outward step-`Q` binary32 narrowing.
  5. `v7214_gqa_shared_t15_mask_noninterference`:
     Proves that GQA-shared Tier-1.5 union-mask decoding (`unionMask(p) = ⋁_{h ∈ G} mask(h, p)`)
     subsumes every participating head's active mask, never reads pages outside `unionMask`,
     reduces HBM KV-page fetches (`≤ ∑_h |A_15(h)|`), and yields the exact same (`=`) per-head
     `(N_bar, D_bar, r_ball, E_D)` as isolated single-head execution (`0` cross-head bleed).
  6. `v7214_tail_fold_witness_constructive`:
     Concrete constructive separation & efficiency witness depending on **ZERO axioms (`[]`)** —
     not even `propext` or `Quot.sound` — exhibiting a 20-page omitted state (`2` kept head pages +
     `18` adversarially aligned folded tail pages) that eliminates `18 / 20 = 90%` (`≥ 90%`) of
     centroid vector reads while certifying exact `≤ 1/10` relative error.

Standing Policy:
  - Strictly `Init`-only (zero Mathlib, zero external imports).
  - Strictly constructive (`ZERO Classical.choice`, `ZERO sorryAx`, `ZERO native_decide`).
  - Zero warnings under `-DwarningAsError=true` and `relaxedAutoImplicit = false`.
-/

namespace LanternV7214HbmBreakerSoundness

-- ============================================================================
-- 0. Constructive Arithmetic & Vector Primitives (`0 Classical.choice`)
-- ============================================================================

def absZ (x : Int) : Int := if 0 ≤ x then x else -x
def minZ (a b : Int) : Int := if a ≤ b then a else b
def maxZ (a b : Int) : Int := if a ≤ b then b else a

def divFloor (a Q : Int) : Int := a / Q
def divCeil (b Q : Int) : Int := -((-b) / Q)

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

def dotVec : List Int → List Int → Int
  | x :: xs, y :: ys => x * y + dotVec xs ys
  | _, _ => 0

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

private theorem absZ_le_bounds {x B : Int} (h : absZ x ≤ B) : -B ≤ x ∧ x ≤ B := by
  unfold absZ at h
  by_cases hx : 0 ≤ x <;> simp only [hx, ↓reduceIte] at h
  · exact ⟨by omega, h⟩
  · exact ⟨by omega, by omega⟩

private theorem absZ_triangle (a b : Int) : absZ (a + b) ≤ absZ a + absZ b := by
  unfold absZ
  by_cases ha : 0 ≤ a <;> by_cases hb : 0 ≤ b <;> by_cases hab : 0 ≤ a + b <;>
    simp only [ha, hb, hab, ↓reduceIte] <;> omega

private theorem minZ_le_left (a b : Int) : minZ a b ≤ a := by
  unfold minZ
  by_cases h : a ≤ b <;> simp only [h, ↓reduceIte] <;> omega

private theorem minZ_le_right (a b : Int) : minZ a b ≤ b := by
  unfold minZ
  by_cases h : a ≤ b <;> simp only [h, ↓reduceIte] <;> omega

private theorem le_minZ {x a b : Int} (ha : x ≤ a) (hb : x ≤ b) : x ≤ minZ a b := by
  unfold minZ
  by_cases h : a ≤ b <;> simp only [h, ↓reduceIte]
  · exact ha
  · exact hb

private theorem left_le_maxZ (a b : Int) : a ≤ maxZ a b := by
  unfold maxZ
  by_cases h : a ≤ b <;> simp only [h, ↓reduceIte] <;> omega

private theorem right_le_maxZ (a b : Int) : b ≤ maxZ a b := by
  unfold maxZ
  by_cases h : a ≤ b <;> simp only [h, ↓reduceIte] <;> omega

private theorem sq_mono_nonneg_z {a b : Int} (ha : 0 ≤ a) (hab : a ≤ b) : a * a ≤ b * b := by
  have hb : 0 ≤ b := Int.le_trans ha hab
  have h1 : a * a ≤ a * b := Int.mul_le_mul_of_nonneg_left hab ha
  have h2 : a * b ≤ b * b := Int.mul_le_mul_of_nonneg_right hab hb
  exact Int.le_trans h1 h2

private theorem le_of_sq_le_sq_nonneg {P M : Int} (hM : 0 ≤ M) (hsq : P * P ≤ M * M) :
    P ≤ M := by
  by_cases hle : P ≤ M
  · exact hle
  · have hgt : M < P := by omega
    have hPpos : 0 < P := by omega
    have s1 : M * M ≤ M * P := Int.mul_le_mul_of_nonneg_left (by omega) hM
    have s2 : M * P < P * P := Int.mul_lt_mul_of_pos_right hgt hPpos
    omega

private theorem divFloor_bounds (a Q : Int) (hQ : 0 < Q) :
    Q * divFloor a Q ≤ a ∧ a < Q * divFloor a Q + Q := by
  unfold divFloor
  have h1 := Int.mul_ediv_add_emod a Q
  have h2 := Int.emod_nonneg a (by omega : Q ≠ 0)
  have h3 := Int.emod_lt_of_pos a hQ
  exact ⟨by omega, by omega⟩

private theorem divCeil_bounds (b Q : Int) (hQ : 0 < Q) :
    b ≤ Q * divCeil b Q ∧ Q * divCeil b Q < b + Q := by
  have hf := divFloor_bounds (-b) Q hQ
  unfold divCeil
  unfold divFloor at hf
  rw [Int.mul_neg]
  exact ⟨by omega, by omega⟩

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

private theorem vecSub_length :
    ∀ (u v : List Int), u.length = v.length → (vecSub u v).length = u.length
  | [], [], _ => rfl
  | _ :: _, [], h => by cases h
  | [], _ :: _, h => by cases h
  | _ :: xs, _ :: ys, h => by
    simp only [List.length_cons] at h
    simp only [vecSub, List.length_cons, vecSub_length xs ys (by omega)]

private theorem vecNormSq_nonneg : ∀ v : List Int, 0 ≤ vecNormSq v
  | [] => Int.le_refl 0
  | x :: xs => Int.add_nonneg (sq_nonneg_z x) (vecNormSq_nonneg xs)

private theorem vecNormSq_scale (c : Int) :
    ∀ v : List Int, vecNormSq (vecScale c v) = (c * c) * vecNormSq v
  | [] => by simp only [vecScale, vecNormSq, Int.mul_zero]
  | x :: xs => by
    unfold vecScale vecNormSq
    rw [vecNormSq_scale c xs, Int.mul_add]
    have hhead : (c * x) * (c * x) = (c * c) * (x * x) := by ac_rfl
    rw [hhead]

private theorem vecAdd_vecZero_left :
    ∀ (v : List Int), vecAdd (vecZero v.length) v = v
  | [] => rfl
  | x :: xs => by
    simp only [List.length_cons, vecZero, List.replicate_succ, vecAdd, Int.zero_add]
    exact congrArg (x :: ·) (vecAdd_vecZero_left xs)

private theorem vecAdd_vecZero_right :
    ∀ (v : List Int), vecAdd v (vecZero v.length) = v
  | [] => rfl
  | x :: xs => by
    simp only [List.length_cons, vecZero, List.replicate_succ, vecAdd, Int.add_zero]
    exact congrArg (x :: ·) (vecAdd_vecZero_right xs)

private theorem vecSub_eq_add_neg :
    ∀ (u v : List Int), u.length = v.length → vecSub u v = vecAdd u (vecScale (-1) v)
  | [], [], _ => rfl
  | _ :: _, [], h => by cases h
  | [], _ :: _, h => by cases h
  | x :: xs, y :: ys, h => by
    simp only [List.length_cons] at h
    unfold vecSub vecAdd vecScale
    rw [vecSub_eq_add_neg xs ys (by omega)]
    have hy : x - y = x + (-1) * y := by omega
    rw [hy]

private theorem vecSub_add_distrib :
    ∀ (a1 a2 b1 b2 : List Int),
      a1.length = a2.length → a2.length = b1.length → b1.length = b2.length →
      vecSub (vecAdd a1 a2) (vecAdd b1 b2) = vecAdd (vecSub a1 b1) (vecSub a2 b2)
  | [], [], [], [], _, _, _ => rfl
  | _ :: _, [], _, _, h1, _, _ => by cases h1
  | [], _ :: _, _, _, h1, _, _ => by cases h1
  | _ :: _, _ :: _, [], _, _, h2, _ => by cases h2
  | [], [], _ :: _, _, _, h2, _ => by cases h2
  | _ :: _, _ :: _, _ :: _, [], _, _, h3 => by cases h3
  | [], [], [], _ :: _, _, _, h3 => by cases h3
  | x1 :: xs1, x2 :: xs2, y1 :: ys1, y2 :: ys2, h1, h2, h3 => by
    simp only [List.length_cons] at h1 h2 h3
    simp only [vecAdd, vecSub]
    rw [vecSub_add_distrib xs1 xs2 ys1 ys2 (by omega) (by omega) (by omega)]
    have hlin : (x1 + x2) - (y1 + y2) = (x1 - y1) + (x2 - y2) := by omega
    rw [hlin]

private def lagrangeList (C B : Int) : List Int → List Int → Int
  | x :: xs, y :: ys => (C * x - B * y) * (C * x - B * y) + lagrangeList C B xs ys
  | _, _ => 0

private theorem lagrangeList_nonneg (C B : Int) :
    ∀ (u v : List Int), 0 ≤ lagrangeList C B u v
  | [], _ => Int.le_refl 0
  | _ :: _, [] => Int.le_refl 0
  | x :: xs, y :: ys => Int.add_nonneg (sq_nonneg_z (C * x - B * y)) (lagrangeList_nonneg C B xs ys)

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

private theorem vecNormSq_sub_bound
    (u v : List Int) (Mu Mv : Int)
    (hlen : u.length = v.length) (hMu : 0 ≤ Mu) (hMv : 0 ≤ Mv)
    (hu : vecNormSq u ≤ Mu * Mu) (hv : vecNormSq v ≤ Mv * Mv) :
    vecNormSq (vecSub u v) ≤ (Mu + Mv) * (Mu + Mv) := by
  rw [vecSub_eq_add_neg u v hlen]
  have hlenNeg : u.length = (vecScale (-1) v).length := by rw [vecScale_length, hlen]
  have hvNeg : vecNormSq (vecScale (-1) v) ≤ Mv * Mv := by
    rw [vecNormSq_scale (-1) v]
    have h1 : (-1 : Int) * (-1) = 1 := by decide
    rw [h1, Int.one_mul]
    exact hv
  exact vecNormSq_add_bound u (vecScale (-1) v) Mu Mv hlenNeg hMu hMv hu hvNeg

private theorem vec_99_100_10_identity (D : Int) :
    ∀ (N z : List Int), N.length = z.length →
      vecNormSq (vecSub (vecScale 99 N) (vecScale (100 * D) z)) - (10 * D) * (10 * D) * vecNormSq z =
        99 * (100 * vecNormSq (vecSub N (vecScale D z)) - vecNormSq N)
  | [], [], _ => by simp only [vecScale, vecSub, vecNormSq, Int.mul_zero, Int.sub_zero]
  | _ :: _, [], h => by cases h
  | [], _ :: _, h => by cases h
  | n :: ns, zc :: zs, h => by
    simp only [List.length_cons] at h
    unfold vecScale vecSub vecNormSq
    have ih := vec_99_100_10_identity D ns zs (by omega)
    let P := D * zc
    have h100 : (100 * D) * zc = 100 * P := by dsimp only [P]; ac_rfl
    have hhead :
        (99 * n - 100 * P) * (99 * n - 100 * P) - (10 * D) * (10 * D) * (zc * zc) =
        99 * (100 * ((n - P) * (n - P)) - n * n) := by
      have h10 : (10 * D) * (10 * D) * (zc * zc) = 100 * (P * P) := by
        dsimp only [P]
        have ha : (10 * D) * (10 * D) * (zc * zc) = ((10 : Int) * 10) * ((D * zc) * (D * zc)) := by ac_rfl
        have hb : (10 : Int) * 10 = 100 := by decide
        rw [ha, hb]
      rw [h10]
      rw [Int.sub_mul (99 * n) (100 * P), Int.mul_sub (99 * n), Int.mul_sub (100 * P)]
      rw [Int.sub_mul n P, Int.mul_sub n n P, Int.mul_sub P n P]
      have c1 : (99 * n) * (99 * n) = 9801 * (n * n) := by ac_rfl
      have c2 : (99 * n) * (100 * P) = 9900 * (n * P) := by ac_rfl
      have c3 : (100 * P) * (99 * n) = 9900 * (n * P) := by ac_rfl
      have c4 : (100 * P) * (100 * P) = 10000 * (P * P) := by ac_rfl
      have c5 : P * n = n * P := Int.mul_comm P n
      rw [c1, c2, c3, c4, c5]
      omega
    rw [h100, Int.mul_add ((10 * D) * (10 * D))]
    have hrhs :
        99 * (100 * ((n - P) * (n - P) + vecNormSq (vecSub ns (vecScale D zs))) - (n * n + vecNormSq ns)) =
        99 * (100 * ((n - P) * (n - P)) - n * n) +
        99 * (100 * vecNormSq (vecSub ns (vecScale D zs)) - vecNormSq ns) := by
      rw [← Int.mul_add 99]
      congr 1
      omega
    change (99 * n - 100 * P) * (99 * n - 100 * P) +
        vecNormSq (vecSub (vecScale 99 ns) (vecScale (100 * D) zs)) -
        ((10 * D) * (10 * D) * (zc * zc) + (10 * D) * (10 * D) * vecNormSq zs) =
      99 * (100 * ((n - P) * (n - P) + vecNormSq (vecSub ns (vecScale D zs))) - (n * n + vecNormSq ns))
    rw [hrhs]
    omega

private theorem residual_99_100_decomp (D_true D_bar : Int) :
    ∀ (N_true N_bar z : List Int),
      N_true.length = N_bar.length → N_bar.length = z.length →
      vecSub (vecScale 99 N_true) (vecScale (100 * D_true) z) =
        vecAdd
          (vecSub (vecScale 99 N_bar) (vecScale (100 * D_bar) z))
          (vecSub (vecScale 99 (vecSub N_true N_bar)) (vecScale (100 * (D_true - D_bar)) z))
  | [], [], [], _, _ => rfl
  | _ :: _, [], _, h1, _ => by cases h1
  | [], _ :: _, _, h1, _ => by cases h1
  | _ :: _, _ :: _, [], _, h2 => by cases h2
  | [], [], _ :: _, _, h2 => by cases h2
  | nt :: nts, nb :: nbs, zc :: zs, h1, h2 => by
    simp only [List.length_cons] at h1 h2
    simp only [vecScale, vecSub, vecAdd]
    rw [residual_99_100_decomp D_true D_bar nts nbs zs (by omega) (by omega)]
    have hcoord :
        99 * nt - (100 * D_true) * zc =
        (99 * nb - (100 * D_bar) * zc) + (99 * (nt - nb) - (100 * (D_true - D_bar)) * zc) := by
      rw [Int.mul_sub 99 nt nb, Int.mul_sub 100 D_true D_bar, Int.sub_mul (100 * D_true) (100 * D_bar) zc]
      omega
    rw [hcoord]

private theorem rel10_ball_certificate_core
    (d : Nat) (N_true N_bar z : List Int)
    (D_true D_bar r_ball E_D A_hi z_lo z_hi : Int)
    (hNt_len : N_true.length = d) (hNb_len : N_bar.length = d) (hz_len : z.length = d)
    (hr_nn : 0 ≤ r_ball) (hED_nn : 0 ≤ E_D) (hA_nn : 0 ≤ A_hi)
    (hzlo_nn : 0 ≤ z_lo) (hzhi_nn : 0 ≤ z_hi)
    (hD_pos : 0 < D_bar - E_D)
    (hN_ball : vecNormSq (vecSub N_true N_bar) ≤ r_ball * r_ball)
    (hD_int : absZ (D_true - D_bar) ≤ E_D)
    (hz_lo : z_lo * z_lo ≤ vecNormSq z)
    (hz_hi : vecNormSq z ≤ z_hi * z_hi)
    (hA_hi : vecNormSq (vecSub (vecScale 99 N_bar) (vecScale (100 * D_bar) z)) ≤ A_hi * A_hi)
    (h_gate : A_hi + 99 * r_ball + 110 * E_D * z_hi ≤ 10 * D_bar * z_lo) :
    0 < D_true ∧
    100 * vecNormSq (vecSub N_true (vecScale D_true z)) ≤ vecNormSq N_true := by
  have hDb := absZ_le_bounds hD_int
  have hDtrue_pos : 0 < D_true := by omega
  have hz_le : z_lo ≤ z_hi := le_of_sq_le_sq_nonneg hzhi_nn (Int.le_trans hz_lo hz_hi)
  have hdecomp := residual_99_100_decomp D_true D_bar N_true N_bar z (by omega) (by omega)
  let u1 := vecSub (vecScale 99 N_bar) (vecScale (100 * D_bar) z)
  let v1 := vecScale 99 (vecSub N_true N_bar)
  let v2 := vecScale (100 * (D_true - D_bar)) z
  have hu1_len : u1.length = d := by
    dsimp only [u1]
    rw [vecSub_length _ _ (by rw [vecScale_length, vecScale_length]; omega), vecScale_length, hNb_len]
  have hv1_len : v1.length = d := by
    dsimp only [v1]
    rw [vecScale_length, vecSub_length _ _ (by omega), hNt_len]
  have hv2_len : v2.length = d := by
    dsimp only [v2]
    rw [vecScale_length, hz_len]
  have hv1_sq : vecNormSq v1 ≤ (99 * r_ball) * (99 * r_ball) := by
    dsimp only [v1]
    rw [vecNormSq_scale]
    have hm := Int.mul_le_mul_of_nonneg_left hN_ball (by decide : (0 : Int) ≤ 99 * 99)
    have he : (99 * 99) * (r_ball * r_ball) = (99 * r_ball) * (99 * r_ball) := by ac_rfl
    rw [he] at hm; exact hm
  have hv2_sq : vecNormSq v2 ≤ (100 * E_D * z_hi) * (100 * E_D * z_hi) := by
    dsimp only [v2]
    rw [vecNormSq_scale]
    let dD := absZ (D_true - D_bar)
    have hdD_sq : (100 * (D_true - D_bar)) * (100 * (D_true - D_bar)) = (100 * dD) * (100 * dD) := by
      dsimp only [dD]
      have p1 : (100 * (D_true - D_bar)) * (100 * (D_true - D_bar)) =
          (100 * 100) * ((D_true - D_bar) * (D_true - D_bar)) := by ac_rfl
      have p2 : (100 * absZ (D_true - D_bar)) * (100 * absZ (D_true - D_bar)) =
          (100 * 100) * (absZ (D_true - D_bar) * absZ (D_true - D_bar)) := by ac_rfl
      rw [p1, p2, absZ_sq]
    rw [hdD_sq]
    have hdD_le : 100 * dD ≤ 100 * E_D := Int.mul_le_mul_of_nonneg_left hD_int (by decide)
    have hdD_nn : 0 ≤ 100 * dD := Int.mul_nonneg (by decide) (absZ_nonneg _)
    have h100_sq := sq_mono_nonneg_z hdD_nn hdD_le
    have m1 : ((100 * dD) * (100 * dD)) * vecNormSq z ≤ ((100 * dD) * (100 * dD)) * (z_hi * z_hi) :=
      Int.mul_le_mul_of_nonneg_left hz_hi (sq_nonneg_z _)
    have m2 : ((100 * dD) * (100 * dD)) * (z_hi * z_hi) ≤ ((100 * E_D) * (100 * E_D)) * (z_hi * z_hi) :=
      Int.mul_le_mul_of_nonneg_right h100_sq (sq_nonneg_z z_hi)
    have he : ((100 * E_D) * (100 * E_D)) * (z_hi * z_hi) = (100 * E_D * z_hi) * (100 * E_D * z_hi) := by ac_rfl
    exact he ▸ Int.le_trans m1 m2
  have h99r_nn : 0 ≤ 99 * r_ball := Int.mul_nonneg (by decide) hr_nn
  have h100E_nn : 0 ≤ 100 * E_D * z_hi :=
    Int.mul_nonneg (Int.mul_nonneg (by decide) hED_nn) hzhi_nn
  have hpert_sq : vecNormSq (vecSub v1 v2) ≤ (99 * r_ball + 100 * E_D * z_hi) * (99 * r_ball + 100 * E_D * z_hi) :=
    vecNormSq_sub_bound v1 v2 (99 * r_ball) (100 * E_D * z_hi) (by omega) h99r_nn h100E_nn hv1_sq hv2_sq
  have hpert_len : (vecSub v1 v2).length = d := by
    rw [vecSub_length _ _ (by omega), hv1_len]
  have htot_sq :
      vecNormSq (vecSub (vecScale 99 N_true) (vecScale (100 * D_true) z)) ≤
      (A_hi + (99 * r_ball + 100 * E_D * z_hi)) * (A_hi + (99 * r_ball + 100 * E_D * z_hi)) := by
    rw [hdecomp]
    exact vecNormSq_add_bound u1 (vecSub v1 v2) A_hi (99 * r_ball + 100 * E_D * z_hi)
      (by omega) hA_nn (Int.add_nonneg h99r_nn h100E_nn) hA_hi hpert_sq
  have h10E_mono : (10 * E_D) * z_lo ≤ (10 * E_D) * z_hi :=
    Int.mul_le_mul_of_nonneg_left hz_le (Int.mul_nonneg (by decide) hED_nn)
  have hsplit110 : 110 * E_D * z_hi = 100 * E_D * z_hi + (10 * E_D) * z_hi := by
    have p1 : (110 : Int) * E_D * z_hi = 110 * (E_D * z_hi) := Int.mul_assoc 110 E_D z_hi
    have p2 : (100 : Int) * E_D * z_hi = 100 * (E_D * z_hi) := Int.mul_assoc 100 E_D z_hi
    have p3 : (10 : Int) * E_D * z_hi = 10 * (E_D * z_hi) := Int.mul_assoc 10 E_D z_hi
    rw [p1, p2, p3]; omega
  have hlhs_le_rhs0 : A_hi + (99 * r_ball + 100 * E_D * z_hi) ≤ 10 * (D_bar - E_D) * z_lo := by
    have hsub10 : 10 * D_bar * z_lo - (10 * E_D) * z_lo = 10 * (D_bar - E_D) * z_lo := by
      rw [Int.mul_sub 10 D_bar E_D, Int.sub_mul (10 * D_bar) (10 * E_D) z_lo]
    omega
  have hrhs_mono : 10 * (D_bar - E_D) * z_lo ≤ 10 * D_true * z_lo := by
    have hd10 : 10 * (D_bar - E_D) ≤ 10 * D_true := by omega
    exact Int.mul_le_mul_of_nonneg_right hd10 hzlo_nn
  have hlhs_le : A_hi + (99 * r_ball + 100 * E_D * z_hi) ≤ 10 * D_true * z_lo :=
    Int.le_trans hlhs_le_rhs0 hrhs_mono
  have hsq_chain1 := sq_mono_nonneg_z (Int.add_nonneg hA_nn (Int.add_nonneg h99r_nn h100E_nn)) hlhs_le
  have hsq_chain2 : (10 * D_true * z_lo) * (10 * D_true * z_lo) ≤ (10 * D_true) * (10 * D_true) * vecNormSq z := by
    have he : (10 * D_true * z_lo) * (10 * D_true * z_lo) = ((10 * D_true) * (10 * D_true)) * (z_lo * z_lo) := by ac_rfl
    rw [he]
    exact Int.mul_le_mul_of_nonneg_left hz_lo (sq_nonneg_z (10 * D_true))
  have hlorentz :
      vecNormSq (vecSub (vecScale 99 N_true) (vecScale (100 * D_true) z)) ≤
      (10 * D_true) * (10 * D_true) * vecNormSq z :=
    Int.le_trans htot_sq (Int.le_trans hsq_chain1 hsq_chain2)
  have hid99 := vec_99_100_10_identity D_true N_true z (by omega)
  exact ⟨hDtrue_pos, by omega⟩

-- ============================================================================
-- FLAGSHIP 1: Centroid Tail-Folding Soundness (`v7214_centroid_tail_fold_sound`)
-- ============================================================================

/-- Omitted page record for V72.14 Centroid Tail-Folding:
    when `keep = true`, `μ_p * c_v[p]` is accumulated into `N_bar`;
    when `keep = false` (`p ∈ F_μ`), `c_v[p]` is never read from `cv_soa` (`0` added to `N_bar`)
    and `μ_p * cvNorm` is added to `r_ball`! -/
structure FoldableCentroidPage where
  keep   : Bool
  N_true : List Int
  W_true : Int
  mu     : Int
  H      : Int
  B      : Int
  cvNorm : Int
  cv     : List Int
  deriving DecidableEq, Repr

def sumFoldTrueN (d : Nat) : List FoldableCentroidPage → List Int
  | [] => vecZero d
  | p :: ps => vecAdd p.N_true (sumFoldTrueN d ps)

def sumFoldTrueW : List FoldableCentroidPage → Int
  | [] => 0
  | p :: ps => p.W_true + sumFoldTrueW ps

def sumFoldDbar : List FoldableCentroidPage → Int
  | [] => 0
  | p :: ps => p.mu + sumFoldDbar ps

def sumFoldED : List FoldableCentroidPage → Int
  | [] => 0
  | p :: ps => p.H + sumFoldED ps

def sumFoldedNbar (d : Nat) : List FoldableCentroidPage → List Int
  | [] => vecZero d
  | p :: ps =>
    let term := if p.keep then vecScale p.mu p.cv else vecZero d
    vecAdd term (sumFoldedNbar d ps)

def sumFoldedRball : List FoldableCentroidPage → Int
  | [] => 0
  | p :: ps =>
    let rad := if p.keep then p.B + p.H * p.cvNorm else p.B + (p.H + p.mu) * p.cvNorm
    rad + sumFoldedRball ps

private theorem keptPageDiffDecomp (W mu : Int) :
    ∀ (nt c : List Int), nt.length = c.length →
      vecSub nt (vecScale mu c) = vecAdd (vecSub nt (vecScale W c)) (vecScale (W - mu) c)
  | [], [], _ => rfl
  | _ :: _, [], h => by cases h
  | [], _ :: _, h => by cases h
  | x :: xs, y :: ys, h => by
    simp only [List.length_cons] at h
    simp only [vecSub, vecScale, vecAdd]
    rw [keptPageDiffDecomp W mu xs ys (by omega), Int.sub_mul W mu y]
    have hlin : x - mu * y = (x - W * y) + (W * y - mu * y) := by omega
    rw [hlin]

private theorem vecSub_vecZero_self : ∀ d : Nat, vecSub (vecZero d) (vecZero d) = vecZero d
  | 0 => rfl
  | k + 1 => by
    unfold vecZero
    rw [List.replicate_succ]
    unfold vecSub
    have ih := vecSub_vecZero_self k
    unfold vecZero at ih
    rw [ih]
    rfl

private theorem foldedPageZeroDiffDecomp (W : Int) :
    ∀ (nt c : List Int), nt.length = c.length →
      vecSub nt (vecZero nt.length) = vecAdd (vecSub nt (vecScale W c)) (vecScale W c)
  | [], [], _ => rfl
  | _ :: _, [], h => by cases h
  | [], _ :: _, h => by cases h
  | x :: xs, y :: ys, h => by
    simp only [List.length_cons] at h
    have hzero : vecZero (x :: xs).length = 0 :: vecZero xs.length := rfl
    rw [hzero]
    unfold vecSub vecScale vecAdd
    rw [foldedPageZeroDiffDecomp W xs ys (by omega)]
    have hlin : x - 0 = (x - W * y) + W * y := by omega
    rw [hlin]

private theorem centroidTailFold_inductive (d : Nat) :
    ∀ (pages : List FoldableCentroidPage),
      (∀ p, p ∈ pages →
        p.N_true.length = d ∧ p.cv.length = d ∧
        0 ≤ p.mu ∧ 0 ≤ p.H ∧ 0 ≤ p.B ∧ 0 ≤ p.cvNorm ∧
        vecNormSq (vecSub p.N_true (vecScale p.W_true p.cv)) ≤ p.B * p.B ∧
        vecNormSq p.cv ≤ p.cvNorm * p.cvNorm ∧
        absZ (p.W_true - p.mu) ≤ p.H) →
      (pages.filter (fun p => p.keep)).length + (pages.filter (fun p => !p.keep)).length = pages.length ∧
      (sumFoldTrueN d pages).length = d ∧
      (sumFoldedNbar d pages).length = d ∧
      0 ≤ sumFoldedRball pages ∧
      0 ≤ sumFoldED pages ∧
      vecNormSq (vecSub (sumFoldTrueN d pages) (sumFoldedNbar d pages)) ≤
        sumFoldedRball pages * sumFoldedRball pages ∧
      absZ (sumFoldTrueW pages - sumFoldDbar pages) ≤ sumFoldED pages
  | [], _ => by
    unfold sumFoldTrueN sumFoldedNbar sumFoldedRball sumFoldED sumFoldTrueW sumFoldDbar
    rw [vecSub_vecZero_self d, vecNormSq_vecZero d]
    exact ⟨rfl, vecZero_length d, vecZero_length d, Int.le_refl 0, Int.le_refl 0, Int.le_refl 0, by decide⟩
  | p :: rest, hall => by
    have hp := hall p (List.Mem.head rest)
    have ih := centroidTailFold_inductive d rest (fun q hq => hall q (List.Mem.tail p hq))
    rcases hp with ⟨hpNtL, hpCvL, hpmu, hpH, hpB, hpNrm, hpBall, hpCvSq, hpWint⟩
    rcases ih with ⟨ihCnt, ihNtL, ihNbL, ihRnn, ihEDnn, ihSq, ihED⟩
    unfold sumFoldTrueN sumFoldedNbar sumFoldedRball sumFoldED sumFoldTrueW sumFoldDbar
    have hNtLen : (vecAdd p.N_true (sumFoldTrueN d rest)).length = d := by
      rw [vecAdd_length _ _ (by omega), hpNtL]
    have hED_tot :
        absZ ((p.W_true + sumFoldTrueW rest) - (p.mu + sumFoldDbar rest)) ≤
        p.H + sumFoldED rest := by
      have heq : (p.W_true + sumFoldTrueW rest) - (p.mu + sumFoldDbar rest) =
          (p.W_true - p.mu) + (sumFoldTrueW rest - sumFoldDbar rest) := by omega
      rw [heq]
      exact Int.le_trans (absZ_triangle _ _) (Int.add_le_add hpWint ihED)
    cases hkeep : p.keep with
    | true =>
      simp only [List.filter, hkeep, Bool.not_true, ↓reduceIte, List.length_cons]
      have hNbLen : (vecAdd (vecScale p.mu p.cv) (sumFoldedNbar d rest)).length = d := by
        rw [vecAdd_length _ _ (by rw [vecScale_length]; omega), vecScale_length, hpCvL]
      have hWmuSq : vecNormSq (vecScale (p.W_true - p.mu) p.cv) ≤ (p.H * p.cvNorm) * (p.H * p.cvNorm) := by
        rw [vecNormSq_scale]
        have habs : (p.W_true - p.mu) * (p.W_true - p.mu) ≤ p.H * p.H := by
          rw [← absZ_sq (p.W_true - p.mu)]
          exact sq_mono_nonneg_z (absZ_nonneg _) hpWint
        have m1 := Int.mul_le_mul_of_nonneg_left hpCvSq (sq_nonneg_z (p.W_true - p.mu))
        have m2 := Int.mul_le_mul_of_nonneg_right habs (sq_nonneg_z p.cvNorm)
        have he : (p.H * p.H) * (p.cvNorm * p.cvNorm) = (p.H * p.cvNorm) * (p.H * p.cvNorm) := by ac_rfl
        exact he ▸ Int.le_trans m1 m2
      have hpRad_nn : 0 ≤ p.B + p.H * p.cvNorm := Int.add_nonneg hpB (Int.mul_nonneg hpH hpNrm)
      have hpSq : vecNormSq (vecSub p.N_true (vecScale p.mu p.cv)) ≤
          (p.B + p.H * p.cvNorm) * (p.B + p.H * p.cvNorm) := by
        rw [keptPageDiffDecomp p.W_true p.mu p.N_true p.cv (by omega)]
        exact vecNormSq_add_bound _ _ p.B (p.H * p.cvNorm)
          (by rw [vecSub_length _ _ (by rw [vecScale_length]; omega), vecScale_length]; omega)
          hpB (Int.mul_nonneg hpH hpNrm) hpBall hWmuSq
      have htotSq :
          vecNormSq (vecSub (vecAdd p.N_true (sumFoldTrueN d rest))
                            (vecAdd (vecScale p.mu p.cv) (sumFoldedNbar d rest))) ≤
          ((p.B + p.H * p.cvNorm) + sumFoldedRball rest) * ((p.B + p.H * p.cvNorm) + sumFoldedRball rest) := by
        rw [vecSub_add_distrib p.N_true (sumFoldTrueN d rest) (vecScale p.mu p.cv) (sumFoldedNbar d rest)
              (by omega) (by rw [vecScale_length]; omega) (by rw [vecScale_length]; omega)]
        exact vecNormSq_add_bound _ _ (p.B + p.H * p.cvNorm) (sumFoldedRball rest)
          (by rw [vecSub_length _ _ (by rw [vecScale_length]; omega), vecSub_length _ _ (by omega)]; omega)
          hpRad_nn ihRnn hpSq ihSq
      exact ⟨by omega, hNtLen, hNbLen, Int.add_nonneg hpRad_nn ihRnn, Int.add_nonneg hpH ihEDnn, htotSq, hED_tot⟩
    | false =>
      simp only [List.filter, hkeep, Bool.not_false, Bool.false_eq_true, ↓reduceIte, List.length_cons]
      have hNbLen : (vecAdd (vecZero d) (sumFoldedNbar d rest)).length = d := by
        rw [vecAdd_length _ _ (by rw [vecZero_length]; omega), vecZero_length]
      have hWb := absZ_le_bounds hpWint
      have hWabs : absZ p.W_true ≤ p.H + p.mu := by
        unfold absZ
        by_cases hw0 : 0 ≤ p.W_true <;> simp only [hw0, ↓reduceIte] <;> omega
      have hWSq : vecNormSq (vecScale p.W_true p.cv) ≤
          ((p.H + p.mu) * p.cvNorm) * ((p.H + p.mu) * p.cvNorm) := by
        rw [vecNormSq_scale]
        have habs : p.W_true * p.W_true ≤ (p.H + p.mu) * (p.H + p.mu) := by
          rw [← absZ_sq p.W_true]
          exact sq_mono_nonneg_z (absZ_nonneg _) hWabs
        have m1 := Int.mul_le_mul_of_nonneg_left hpCvSq (sq_nonneg_z p.W_true)
        have m2 := Int.mul_le_mul_of_nonneg_right habs (sq_nonneg_z p.cvNorm)
        have he : ((p.H + p.mu) * (p.H + p.mu)) * (p.cvNorm * p.cvNorm) =
            ((p.H + p.mu) * p.cvNorm) * ((p.H + p.mu) * p.cvNorm) := by ac_rfl
        exact he ▸ Int.le_trans m1 m2
      have hHmu_nn : 0 ≤ (p.H + p.mu) * p.cvNorm := Int.mul_nonneg (Int.add_nonneg hpH hpmu) hpNrm
      have hpRad_nn : 0 ≤ p.B + (p.H + p.mu) * p.cvNorm := Int.add_nonneg hpB hHmu_nn
      have hpSq : vecNormSq (vecSub p.N_true (vecZero d)) ≤
          (p.B + (p.H + p.mu) * p.cvNorm) * (p.B + (p.H + p.mu) * p.cvNorm) := by
        have hzeroEq : vecZero d = vecZero p.N_true.length := by rw [hpNtL]
        rw [hzeroEq, foldedPageZeroDiffDecomp p.W_true p.N_true p.cv (by omega)]
        exact vecNormSq_add_bound _ _ p.B ((p.H + p.mu) * p.cvNorm)
          (by rw [vecSub_length _ _ (by rw [vecScale_length]; omega), vecScale_length]; omega)
          hpB hHmu_nn hpBall hWSq
      have htotSq :
          vecNormSq (vecSub (vecAdd p.N_true (sumFoldTrueN d rest))
                            (vecAdd (vecZero d) (sumFoldedNbar d rest))) ≤
          ((p.B + (p.H + p.mu) * p.cvNorm) + sumFoldedRball rest) *
          ((p.B + (p.H + p.mu) * p.cvNorm) + sumFoldedRball rest) := by
        rw [vecSub_add_distrib p.N_true (sumFoldTrueN d rest) (vecZero d) (sumFoldedNbar d rest)
              (by omega) (by rw [vecZero_length]; omega) (by rw [vecZero_length]; omega)]
        exact vecNormSq_add_bound _ _ (p.B + (p.H + p.mu) * p.cvNorm) (sumFoldedRball rest)
          (by rw [vecSub_length _ _ (by rw [vecZero_length]; omega), vecSub_length _ _ (by omega)]; omega)
          hpRad_nn ihRnn hpSq ihSq
      exact ⟨by omega, hNtLen, hNbLen, Int.add_nonneg hpRad_nn ihRnn, Int.add_nonneg hpH ihEDnn, htotSq, hED_tot⟩

/-- **Flagship 1 (`v7214_centroid_tail_fold_sound`):**
    Replacing `μ_p * c_v[p]` with `0` for folded low-mass pages (`p.keep = false`) while adding
    `μ_p * ‖c_v[p]‖_2` to `r_ball` (`p.B + (p.H + p.mu) * p.cvNorm`) preserves the exact Euclidean
    residual ball bound `‖N_true - N_bar_fold‖_2^2 ≤ r_ball_fold^2` and certifies exact `1/10`
    relative accuracy `100 * ‖N_true - D_true * z‖_2^2 ≤ ‖N_true‖_2^2` whenever the runtime gate passes! -/
theorem v7214_centroid_tail_fold_sound
    (d : Nat)
    (N_hot_true N_hot_bar z : List Int)
    (pages : List FoldableCentroidPage)
    (W_hot_true D_hot_bar r_hot ED_hot A_hi z_lo z_hi : Int)
    (hNh_len : N_hot_true.length = d)
    (hNhb_len : N_hot_bar.length = d)
    (hz_len : z.length = d)
    (hr_hot_nn : 0 ≤ r_hot) (hED_hot_nn : 0 ≤ ED_hot)
    (hA_nn : 0 ≤ A_hi) (hzlo_nn : 0 ≤ z_lo) (hzhi_nn : 0 ≤ z_hi)
    (h_hot_N : vecNormSq (vecSub N_hot_true N_hot_bar) ≤ r_hot * r_hot)
    (h_hot_D : absZ (W_hot_true - D_hot_bar) ≤ ED_hot)
    (h_pages : ∀ p, p ∈ pages →
      p.N_true.length = d ∧ p.cv.length = d ∧
      0 ≤ p.mu ∧ 0 ≤ p.H ∧ 0 ≤ p.B ∧ 0 ≤ p.cvNorm ∧
      vecNormSq (vecSub p.N_true (vecScale p.W_true p.cv)) ≤ p.B * p.B ∧
      vecNormSq p.cv ≤ p.cvNorm * p.cvNorm ∧
      absZ (p.W_true - p.mu) ≤ p.H)
    (hz_lo : z_lo * z_lo ≤ vecNormSq z)
    (hz_hi : vecNormSq z ≤ z_hi * z_hi)
    (hD_pos : 0 < (D_hot_bar + sumFoldDbar pages) - (ED_hot + sumFoldED pages))
    (hA_hi :
      vecNormSq (vecSub (vecScale 99 (vecAdd N_hot_bar (sumFoldedNbar d pages)))
                        (vecScale (100 * (D_hot_bar + sumFoldDbar pages)) z)) ≤ A_hi * A_hi)
    (h_gate :
      let r_ball_fold := r_hot + sumFoldedRball pages
      let E_D := ED_hot + sumFoldED pages
      let D_bar := D_hot_bar + sumFoldDbar pages
      A_hi + 99 * r_ball_fold + 110 * E_D * z_hi ≤ 10 * D_bar * z_lo) :
    let kept := pages.filter (fun p => p.keep)
    let folded := pages.filter (fun p => !p.keep)
    let N_true := vecAdd N_hot_true (sumFoldTrueN d pages)
    let D_true := W_hot_true + sumFoldTrueW pages
    let N_bar_fold := vecAdd N_hot_bar (sumFoldedNbar d pages)
    let D_bar := D_hot_bar + sumFoldDbar pages
    let r_ball_fold := r_hot + sumFoldedRball pages
    let E_D := ED_hot + sumFoldED pages
    kept.length + folded.length = pages.length ∧
    vecNormSq (vecSub N_true N_bar_fold) ≤ r_ball_fold * r_ball_fold ∧
    absZ (D_true - D_bar) ≤ E_D ∧
    0 < D_true ∧
    100 * vecNormSq (vecSub N_true (vecScale D_true z)) ≤ vecNormSq N_true := by
  dsimp only at h_gate ⊢
  have hf := centroidTailFold_inductive d pages h_pages
  have hNball :
      vecNormSq (vecSub (vecAdd N_hot_true (sumFoldTrueN d pages))
                        (vecAdd N_hot_bar (sumFoldedNbar d pages))) ≤
      (r_hot + sumFoldedRball pages) * (r_hot + sumFoldedRball pages) := by
    rw [vecSub_add_distrib N_hot_true (sumFoldTrueN d pages) N_hot_bar (sumFoldedNbar d pages)
          (by omega) (by omega) (by omega)]
    exact vecNormSq_add_bound _ _ r_hot (sumFoldedRball pages)
      (by rw [vecSub_length _ _ (by omega), vecSub_length _ _ (by omega), hNh_len, hf.2.1])
      hr_hot_nn hf.2.2.2.1 h_hot_N hf.2.2.2.2.2.1
  have hDint :
      absZ ((W_hot_true + sumFoldTrueW pages) - (D_hot_bar + sumFoldDbar pages)) ≤
      ED_hot + sumFoldED pages := by
    have heq : (W_hot_true + sumFoldTrueW pages) - (D_hot_bar + sumFoldDbar pages) =
        (W_hot_true - D_hot_bar) + (sumFoldTrueW pages - sumFoldDbar pages) := by omega
    rw [heq]
    exact Int.le_trans (absZ_triangle _ _) (Int.add_le_add h_hot_D hf.2.2.2.2.2.2)
  have hNtLen : (vecAdd N_hot_true (sumFoldTrueN d pages)).length = d := by
    rw [vecAdd_length _ _ (by omega), hNh_len]
  have hNbLen : (vecAdd N_hot_bar (sumFoldedNbar d pages)).length = d := by
    rw [vecAdd_length _ _ (by omega), hNhb_len]
  have hcore := rel10_ball_certificate_core d
    (vecAdd N_hot_true (sumFoldTrueN d pages))
    (vecAdd N_hot_bar (sumFoldedNbar d pages)) z
    (W_hot_true + sumFoldTrueW pages) (D_hot_bar + sumFoldDbar pages)
    (r_hot + sumFoldedRball pages) (ED_hot + sumFoldED pages)
    A_hi z_lo z_hi
    hNtLen hNbLen hz_len
    (Int.add_nonneg hr_hot_nn hf.2.2.2.1)
    (Int.add_nonneg hED_hot_nn hf.2.2.2.2.1)
    hA_nn hzlo_nn hzhi_nn hD_pos hNball hDint hz_lo hz_hi hA_hi h_gate
  exact ⟨hf.1, hNball, hDint, hcore.1, hcore.2⟩

-- ============================================================================
-- FLAGSHIP 2: OGD Head/Tail Split Soundness (`v7214_ogd_head_tail_split_sound`)
-- ============================================================================

/-- Omitted page entry for V72.14 OGD Head/Tail decomposition (`Om = Head ∪ Tail`). -/
structure OgdOmittedPage where
  inHead : Bool
  dp     : Int
  Hp     : Int
  cvNorm : Int
  cv     : List Int
  deriving DecidableEq, Repr

def ogdPageVec (z : List Int) (p : OgdOmittedPage) : List Int :=
  vecScale p.dp (vecSub (vecScale 99 p.cv) (vecScale 100 z))

def sumOgdVec (d : Nat) (z : List Int) : List OgdOmittedPage → List Int
  | [] => vecZero d
  | p :: ps => vecAdd (ogdPageVec z p) (sumOgdVec d z ps)

def sumOgdHeadVec (d : Nat) (z : List Int) : List OgdOmittedPage → List Int
  | [] => vecZero d
  | p :: ps =>
    if p.inHead then vecAdd (ogdPageVec z p) (sumOgdHeadVec d z ps)
    else sumOgdHeadVec d z ps

def sumOgdTailVec (d : Nat) (z : List Int) : List OgdOmittedPage → List Int
  | [] => vecZero d
  | p :: ps =>
    if p.inHead then sumOgdTailVec d z ps
    else vecAdd (ogdPageVec z p) (sumOgdTailVec d z ps)

def sumOgdShift : List OgdOmittedPage → Int
  | [] => 0
  | p :: ps => p.dp + sumOgdShift ps

def sumOgdHeadShift : List OgdOmittedPage → Int
  | [] => 0
  | p :: ps => (if p.inHead then p.dp else 0) + sumOgdHeadShift ps

def sumOgdTailShift : List OgdOmittedPage → Int
  | [] => 0
  | p :: ps => (if p.inHead then 0 else p.dp) + sumOgdTailShift ps

/-- Exact V72.14 OGD folded tail penalty:
    `tail_K = ∑_{p ∈ Tail} H_p * (99 * ‖c_v[p]‖_2 + 100 * ‖z‖_2 + τ)`. -/
def ogdTailK (tau z_hi : Int) : List OgdOmittedPage → Int
  | [] => 0
  | p :: ps =>
    let cur := if p.inHead then 0 else p.Hp * (99 * p.cvNorm + 100 * z_hi + tau)
    cur + ogdTailK tau z_hi ps

private def ogdTailVecBound (z_hi : Int) : List OgdOmittedPage → Int
  | [] => 0
  | p :: ps =>
    let cur := if p.inHead then 0 else p.Hp * (99 * p.cvNorm + 100 * z_hi)
    cur + ogdTailVecBound z_hi ps

private def ogdTailTauBound (tau : Int) : List OgdOmittedPage → Int
  | [] => 0
  | p :: ps =>
    let cur := if p.inHead then 0 else p.Hp * tau
    cur + ogdTailTauBound tau ps

private theorem vecAdd_assoc_d :
    ∀ (a b c : List Int), a.length = b.length → b.length = c.length →
      vecAdd (vecAdd a b) c = vecAdd a (vecAdd b c)
  | [], [], [], _, _ => rfl
  | _ :: _, [], _, h1, _ => by cases h1
  | [], _ :: _, _, h1, _ => by cases h1
  | _ :: _, _ :: _, [], _, h2 => by cases h2
  | [], [], _ :: _, _, h2 => by cases h2
  | x :: xs, y :: ys, w :: ws, h1, h2 => by
    simp only [List.length_cons] at h1 h2
    simp only [vecAdd]
    rw [vecAdd_assoc_d xs ys ws (by omega) (by omega), Int.add_assoc]

private theorem vecAdd_comm_d :
    ∀ (a b : List Int), a.length = b.length → vecAdd a b = vecAdd b a
  | [], [], _ => rfl
  | _ :: _, [], h => by cases h
  | [], _ :: _, h => by cases h
  | x :: xs, y :: ys, h => by
    simp only [List.length_cons] at h
    simp only [vecAdd]
    rw [vecAdd_comm_d xs ys (by omega), Int.add_comm]

private theorem ogdSplit_inductive
    (d : Nat) (z : List Int) (tau z_hi : Int)
    (hz_len : z.length = d) (htau_nn : 0 ≤ tau) (hzhi_nn : 0 ≤ z_hi)
    (hz_hi : vecNormSq z ≤ z_hi * z_hi) :
    ∀ (pages : List OgdOmittedPage),
      (∀ p, p ∈ pages → p.cv.length = d ∧ 0 ≤ p.Hp ∧ 0 ≤ p.cvNorm ∧
        absZ p.dp ≤ p.Hp ∧ vecNormSq p.cv ≤ p.cvNorm * p.cvNorm) →
      (sumOgdHeadVec d z pages).length = d ∧
      (sumOgdTailVec d z pages).length = d ∧
      sumOgdVec d z pages = vecAdd (sumOgdHeadVec d z pages) (sumOgdTailVec d z pages) ∧
      sumOgdShift pages = sumOgdHeadShift pages + sumOgdTailShift pages ∧
      ogdTailK tau z_hi pages = ogdTailVecBound z_hi pages + ogdTailTauBound tau pages ∧
      0 ≤ ogdTailVecBound z_hi pages ∧
      vecNormSq (sumOgdTailVec d z pages) ≤ ogdTailVecBound z_hi pages * ogdTailVecBound z_hi pages ∧
      -(tau * sumOgdTailShift pages) ≤ ogdTailTauBound tau pages
  | [], _ => by
    simp only [sumOgdHeadVec, sumOgdTailVec, sumOgdVec, sumOgdShift, sumOgdHeadShift,
               sumOgdTailShift, ogdTailK, ogdTailVecBound, ogdTailTauBound]
    have hz0 := vecZero_length d
    have hadd0 : vecZero d = vecAdd (vecZero d) (vecZero d) := by
      have h := vecAdd_vecZero_left (vecZero d)
      rw [hz0] at h
      exact h.symm
    rw [vecNormSq_vecZero d]
    exact ⟨hz0, hz0, hadd0, by omega, by omega, Int.le_refl 0, Int.le_refl 0, by omega⟩
  | p :: rest, hall => by
    have hp := hall p (List.Mem.head rest)
    have ih := ogdSplit_inductive d z tau z_hi hz_len htau_nn hzhi_nn hz_hi rest
      (fun q hq => hall q (List.Mem.tail p hq))
    rcases hp with ⟨hpCvL, hpH, hpNrm, hpDp, hpCvSq⟩
    rcases ih with ⟨ihHL, ihTL, ihVecEq, ihShEq, ihKEq, ihVBnn, ihTSq, ihTauSh⟩
    have hgpLen : (ogdPageVec z p).length = d := by
      unfold ogdPageVec
      rw [vecScale_length, vecSub_length _ _ (by rw [vecScale_length, vecScale_length]; omega),
          vecScale_length, hpCvL]
    unfold sumOgdHeadVec sumOgdTailVec sumOgdVec sumOgdShift sumOgdHeadShift sumOgdTailShift
           ogdTailK ogdTailVecBound ogdTailTauBound
    cases hIn : p.inHead with
    | true =>
      simp only [↓reduceIte]
      have hHL : (vecAdd (ogdPageVec z p) (sumOgdHeadVec d z rest)).length = d := by
        rw [vecAdd_length _ _ (by omega), hgpLen]
      have hVecEq :
          vecAdd (ogdPageVec z p) (sumOgdVec d z rest) =
          vecAdd (vecAdd (ogdPageVec z p) (sumOgdHeadVec d z rest)) (sumOgdTailVec d z rest) := by
        rw [ihVecEq]
        exact (vecAdd_assoc_d (ogdPageVec z p) (sumOgdHeadVec d z rest) (sumOgdTailVec d z rest)
          (by omega) (by omega)).symm
      exact ⟨hHL, ihTL, hVecEq, by omega, by omega, by omega,
             by simp only [Int.zero_add]; exact ihTSq,
             by simp only [Int.zero_add]; exact ihTauSh⟩
    | false =>
      simp only [Bool.false_eq_true, ↓reduceIte]
      have hTL : (vecAdd (ogdPageVec z p) (sumOgdTailVec d z rest)).length = d := by
        rw [vecAdd_length _ _ (by omega), hgpLen]
      have hVecEq :
          vecAdd (ogdPageVec z p) (sumOgdVec d z rest) =
          vecAdd (sumOgdHeadVec d z rest) (vecAdd (ogdPageVec z p) (sumOgdTailVec d z rest)) := by
        rw [ihVecEq,
            ← vecAdd_assoc_d (ogdPageVec z p) (sumOgdHeadVec d z rest) (sumOgdTailVec d z rest)
              (by omega) (by omega),
            vecAdd_comm_d (ogdPageVec z p) (sumOgdHeadVec d z rest) (by omega),
            vecAdd_assoc_d (sumOgdHeadVec d z rest) (ogdPageVec z p) (sumOgdTailVec d z rest)
              (by omega) (by omega)]
      have h99cv : vecNormSq (vecScale 99 p.cv) ≤ (99 * p.cvNorm) * (99 * p.cvNorm) := by
        rw [vecNormSq_scale]
        have hm := Int.mul_le_mul_of_nonneg_left hpCvSq (by decide : (0 : Int) ≤ 99 * 99)
        have he : (99 * 99) * (p.cvNorm * p.cvNorm) = (99 * p.cvNorm) * (99 * p.cvNorm) := by ac_rfl
        exact he ▸ hm
      have h100z : vecNormSq (vecScale 100 z) ≤ (100 * z_hi) * (100 * z_hi) := by
        rw [vecNormSq_scale]
        have hm := Int.mul_le_mul_of_nonneg_left hz_hi (by decide : (0 : Int) ≤ 100 * 100)
        have he : (100 * 100) * (z_hi * z_hi) = (100 * z_hi) * (100 * z_hi) := by ac_rfl
        exact he ▸ hm
      have hdiffSq :
          vecNormSq (vecSub (vecScale 99 p.cv) (vecScale 100 z)) ≤
          (99 * p.cvNorm + 100 * z_hi) * (99 * p.cvNorm + 100 * z_hi) :=
        vecNormSq_sub_bound _ _ (99 * p.cvNorm) (100 * z_hi)
          (by rw [vecScale_length, vecScale_length]; omega)
          (Int.mul_nonneg (by decide) hpNrm) (Int.mul_nonneg (by decide) hzhi_nn)
          h99cv h100z
      let Cp := p.Hp * (99 * p.cvNorm + 100 * z_hi)
      have hCp_nn : 0 ≤ Cp :=
        Int.mul_nonneg hpH (Int.add_nonneg (Int.mul_nonneg (by decide) hpNrm) (Int.mul_nonneg (by decide) hzhi_nn))
      have hpVecSq : vecNormSq (ogdPageVec z p) ≤ Cp * Cp := by
        unfold ogdPageVec
        rw [vecNormSq_scale]
        have hdpSq : p.dp * p.dp ≤ p.Hp * p.Hp := by
          rw [← absZ_sq p.dp]
          exact sq_mono_nonneg_z (absZ_nonneg _) hpDp
        have m1 := Int.mul_le_mul_of_nonneg_left hdiffSq (sq_nonneg_z p.dp)
        have m2 := Int.mul_le_mul_of_nonneg_right hdpSq (sq_nonneg_z (99 * p.cvNorm + 100 * z_hi))
        have he : (p.Hp * p.Hp) * ((99 * p.cvNorm + 100 * z_hi) * (99 * p.cvNorm + 100 * z_hi)) = Cp * Cp := by
          dsimp only [Cp]; ac_rfl
        exact he ▸ Int.le_trans m1 m2
      have htotTSq :
          vecNormSq (vecAdd (ogdPageVec z p) (sumOgdTailVec d z rest)) ≤
          (Cp + ogdTailVecBound z_hi rest) * (Cp + ogdTailVecBound z_hi rest) :=
        vecNormSq_add_bound _ _ Cp (ogdTailVecBound z_hi rest) (by omega) hCp_nn ihVBnn hpVecSq ihTSq
      have hdpB := absZ_le_bounds hpDp
      have hpTau : -(tau * p.dp) ≤ p.Hp * tau := by
        have hm : tau * (-p.dp) ≤ tau * p.Hp := Int.mul_le_mul_of_nonneg_left (by omega) htau_nn
        have hc1 : tau * (-p.dp) = -(tau * p.dp) := Int.mul_neg tau p.dp
        have hc2 : tau * p.Hp = p.Hp * tau := Int.mul_comm tau p.Hp
        omega
      have htotTau : -(tau * (p.dp + sumOgdTailShift rest)) ≤ p.Hp * tau + ogdTailTauBound tau rest := by
        rw [Int.mul_add]
        omega
      have hKsplit : p.Hp * (99 * p.cvNorm + 100 * z_hi + tau) = Cp + p.Hp * tau := by
        dsimp only [Cp]
        rw [Int.mul_add]
      exact ⟨ihHL, hTL, hVecEq, by omega, by omega, Int.add_nonneg hCp_nn ihVBnn, htotTSq, htotTau⟩

/-- **Flagship 2 (`v7214_ogd_head_tail_split_sound`):**
    Partitioning omitted pages `Om = Head ∪ Tail` and adding
    `tail_K = ∑_{p ∈ Tail} H_p * (99 * ‖c_v[p]‖_2 + 100 * ‖z‖_2 + τ)` to any valid OGD head bound
    `K_head` (`‖V_head‖_2 ≤ M_head ≤ K_head + τ * ∑_{Head} d_p`) guarantees:
      (1) `K_head + tail_K ≤ τ * D_bar` implies `‖V_all‖_2^2 ≤ (τ * D_true)^2` where
          `D_true = D_bar + ∑_{Om} d_p`,
      (2) When `0 < D_true`, `τ ≤ 10 * z_lo`, `z_lo^2 ≤ ‖z‖_2^2`, and
          `V_all = 99 * N_true - 100 * D_true * z`, exact `1/10` relative accuracy holds:
          `100 * ‖N_true - D_true * z‖_2^2 ≤ ‖N_true‖_2^2`! -/
theorem v7214_ogd_head_tail_split_sound
    (d : Nat)
    (V_base N_true z : List Int)
    (pages : List OgdOmittedPage)
    (D_bar K_head M_head tau z_lo z_hi : Int)
    (hVb_len : V_base.length = d)
    (hNt_len : N_true.length = d)
    (hz_len : z.length = d)
    (hM_nn : 0 ≤ M_head) (htau_nn : 0 ≤ tau)
    (hzhi_nn : 0 ≤ z_hi)
    (hz_lo : z_lo * z_lo ≤ vecNormSq z)
    (hz_hi : vecNormSq z ≤ z_hi * z_hi)
    (h_pages : ∀ p, p ∈ pages → p.cv.length = d ∧ 0 ≤ p.Hp ∧ 0 ≤ p.cvNorm ∧
      absZ p.dp ≤ p.Hp ∧ vecNormSq p.cv ≤ p.cvNorm * p.cvNorm)
    (h_head_sq : vecNormSq (vecAdd V_base (sumOgdHeadVec d z pages)) ≤ M_head * M_head)
    (h_head_ogd : M_head ≤ K_head + tau * sumOgdHeadShift pages)
    (hD_pos : 0 < D_bar + sumOgdShift pages)
    (h_gate : K_head + ogdTailK tau z_hi pages ≤ tau * D_bar)
    (h_tau_10 : tau ≤ 10 * z_lo)
    (h_Vall_id :
      vecAdd V_base (sumOgdVec d z pages) =
        vecSub (vecScale 99 N_true) (vecScale (100 * (D_bar + sumOgdShift pages)) z)) :
    let V_all := vecAdd V_base (sumOgdVec d z pages)
    let D_true := D_bar + sumOgdShift pages
    0 < D_true ∧
    0 ≤ tau * D_true ∧
    vecNormSq V_all ≤ (tau * D_true) * (tau * D_true) ∧
    100 * vecNormSq (vecSub N_true (vecScale D_true z)) ≤ vecNormSq N_true := by
  dsimp only
  have hsp := ogdSplit_inductive d z tau z_hi hz_len htau_nn hzhi_nn hz_hi pages h_pages
  rcases hsp with ⟨hHL, hTL, hVecEq, hShEq, hKEq, hVBnn, hTSq, hTauSh⟩
  let V_head := vecAdd V_base (sumOgdHeadVec d z pages)
  let V_tail := sumOgdTailVec d z pages
  let D_true := D_bar + sumOgdShift pages
  have hVall_eq : vecAdd V_base (sumOgdVec d z pages) = vecAdd V_head V_tail := by
    dsimp only [V_head, V_tail]
    rw [hVecEq]
    exact (vecAdd_assoc_d V_base (sumOgdHeadVec d z pages) (sumOgdTailVec d z pages)
      (by omega) (by omega)).symm
  have hVh_len : V_head.length = d := by
    dsimp only [V_head]
    rw [vecAdd_length _ _ (by omega), hVb_len]
  have hVall_sq0 :
      vecNormSq (vecAdd V_base (sumOgdVec d z pages)) ≤
      (M_head + ogdTailVecBound z_hi pages) * (M_head + ogdTailVecBound z_hi pages) := by
    rw [hVall_eq]
    exact vecNormSq_add_bound V_head V_tail M_head (ogdTailVecBound z_hi pages)
      (by rw [hVh_len]; exact hTL.symm) hM_nn hVBnn h_head_sq hTSq
  have hM_plus_le : M_head + ogdTailVecBound z_hi pages ≤ tau * D_true := by
    dsimp only [D_true]
    rw [hShEq, Int.mul_add tau D_bar, Int.mul_add tau (sumOgdHeadShift pages)]
    omega
  have htauD_nn : 0 ≤ tau * D_true := Int.mul_nonneg htau_nn (by omega)
  have hVall_sq :
      vecNormSq (vecAdd V_base (sumOgdVec d z pages)) ≤ (tau * D_true) * (tau * D_true) :=
    Int.le_trans hVall_sq0 (sq_mono_nonneg_z (Int.add_nonneg hM_nn hVBnn) hM_plus_le)
  have htauD_le_10 : tau * D_true ≤ (10 * D_true) * z_lo := by
    have hm := Int.mul_le_mul_of_nonneg_right h_tau_10 (by omega : 0 ≤ D_true)
    have he : (10 * z_lo) * D_true = (10 * D_true) * z_lo := by ac_rfl
    exact he ▸ hm
  have hsq10_1 := sq_mono_nonneg_z htauD_nn htauD_le_10
  have hsq10_2 : ((10 * D_true) * z_lo) * ((10 * D_true) * z_lo) ≤
      (10 * D_true) * (10 * D_true) * vecNormSq z := by
    have he : ((10 * D_true) * z_lo) * ((10 * D_true) * z_lo) =
        ((10 * D_true) * (10 * D_true)) * (z_lo * z_lo) := by ac_rfl
    rw [he]
    exact Int.mul_le_mul_of_nonneg_left hz_lo (sq_nonneg_z (10 * D_true))
  have hlorentz :
      vecNormSq (vecSub (vecScale 99 N_true) (vecScale (100 * D_true) z)) ≤
      (10 * D_true) * (10 * D_true) * vecNormSq z := by
    rw [← h_Vall_id]
    exact Int.le_trans hVall_sq (Int.le_trans hsq10_1 hsq10_2)
  have hid99 := vec_99_100_10_identity D_true N_true z (by omega)
  dsimp only [D_true] at hid99 hlorentz htauD_nn hVall_sq
  exact ⟨hD_pos, htauD_nn, hVall_sq, by omega⟩

-- ============================================================================
-- FLAGSHIP 3: Aligned Tail Fold No-Underestimate & Exactness
-- ============================================================================

/-- Sum of `k` aligned tail centroid vectors `∑_i μ_i * (α_i * u)` along direction `u ∈ ℤ^d`. -/
def sumAlignedTailVec (d : Nat) (u : List Int) : List (Int × Int) → List Int
  | [] => vecZero d
  | (mu_i, alpha_i) :: rest =>
    vecAdd (vecScale mu_i (vecScale alpha_i u)) (sumAlignedTailVec d u rest)

/-- Scalar triangle-inequality fold `∑_i μ_i * (α_i * uNorm)` for aligned tail pages. -/
def sumAlignedTailScalarFold (uNorm : Int) : List (Int × Int) → Int
  | [] => 0
  | (mu_i, alpha_i) :: rest =>
    mu_i * (alpha_i * uNorm) + sumAlignedTailScalarFold uNorm rest

/-- Naive sub-Gaussian sum-of-squares `∑_i (μ_i * (α_i * uNorm))^2` (unsound on aligned tails!). -/
def sumAlignedTailRmsSq (uNorm : Int) : List (Int × Int) → Int
  | [] => 0
  | (mu_i, alpha_i) :: rest =>
    let t := mu_i * (alpha_i * uNorm)
    t * t + sumAlignedTailRmsSq uNorm rest

private def sumAlignedCoeffs : List (Int × Int) → Int
  | [] => 0
  | (mu_i, alpha_i) :: rest => mu_i * alpha_i + sumAlignedCoeffs rest

private theorem vecScale_mul_scale (a b : Int) :
    ∀ (u : List Int), vecScale a (vecScale b u) = vecScale (a * b) u
  | [] => rfl
  | x :: xs => by
    simp only [vecScale]
    rw [vecScale_mul_scale a b xs, Int.mul_assoc]

private theorem vecAdd_scale_same (c1 c2 : Int) :
    ∀ (u : List Int), vecAdd (vecScale c1 u) (vecScale c2 u) = vecScale (c1 + c2) u
  | [] => rfl
  | x :: xs => by
    simp only [vecScale, vecAdd]
    rw [vecAdd_scale_same c1 c2 xs, Int.add_mul]

private theorem vecScale_zero_eq_vecZero :
    ∀ (u : List Int), vecZero u.length = vecScale 0 u
  | [] => rfl
  | _ :: xs => by
    simp only [List.length_cons, vecZero, List.replicate_succ, vecScale, Int.zero_mul]
    exact congrArg (0 :: ·) (vecScale_zero_eq_vecZero xs)

private theorem sumAlignedTailVec_eq_scale (d : Nat) (u : List Int) (hu : u.length = d) :
    ∀ (items : List (Int × Int)),
      sumAlignedTailVec d u items = vecScale (sumAlignedCoeffs items) u
  | [] => by
    unfold sumAlignedTailVec sumAlignedCoeffs
    rw [← hu]
    exact vecScale_zero_eq_vecZero u
  | (mu_i, alpha_i) :: rest => by
    unfold sumAlignedTailVec sumAlignedCoeffs
    rw [vecScale_mul_scale mu_i alpha_i u,
        sumAlignedTailVec_eq_scale d u hu rest,
        vecAdd_scale_same (mu_i * alpha_i) (sumAlignedCoeffs rest) u]

private theorem sumAlignedScalar_eq_coeff_mul (uNorm : Int) :
    ∀ (items : List (Int × Int)),
      sumAlignedTailScalarFold uNorm items = sumAlignedCoeffs items * uNorm
  | [] => by simp only [sumAlignedTailScalarFold, sumAlignedCoeffs, Int.zero_mul]
  | (mu_i, alpha_i) :: rest => by
    unfold sumAlignedTailScalarFold sumAlignedCoeffs
    rw [sumAlignedScalar_eq_coeff_mul uNorm rest, Int.add_mul, Int.mul_assoc]

private theorem sq_add2_expand (a b : Int) :
    (a + b) * (a + b) = a * a + 2 * (a * b) + b * b := by
  rw [Int.add_mul, Int.mul_add, Int.mul_add]
  have hc : b * a = a * b := Int.mul_comm b a
  rw [hc]
  omega

private theorem sumAlignedRmsSq_le_sq_and_nonneg (uNorm : Int) (huN : 0 ≤ uNorm) :
    ∀ (items : List (Int × Int)),
      (∀ it, it ∈ items → 0 ≤ it.1 ∧ 0 ≤ it.2) →
      0 ≤ sumAlignedTailScalarFold uNorm items ∧
      sumAlignedTailRmsSq uNorm items ≤
        sumAlignedTailScalarFold uNorm items * sumAlignedTailScalarFold uNorm items
  | [], _ => by
    simp only [sumAlignedTailScalarFold, sumAlignedTailRmsSq]
    exact ⟨Int.le_refl 0, Int.le_refl 0⟩
  | (mu_i, alpha_i) :: rest, hall => by
    unfold sumAlignedTailScalarFold sumAlignedTailRmsSq
    dsimp only
    have hh := hall (mu_i, alpha_i) (List.Mem.head rest)
    have ih := sumAlignedRmsSq_le_sq_and_nonneg uNorm huN rest
      (fun it hit => hall it (List.Mem.tail (mu_i, alpha_i) hit))
    have ht_nn : 0 ≤ mu_i * (alpha_i * uNorm) := Int.mul_nonneg hh.1 (Int.mul_nonneg hh.2 huN)
    have hcross : 0 ≤ 2 * ((mu_i * (alpha_i * uNorm)) * sumAlignedTailScalarFold uNorm rest) :=
      Int.mul_nonneg (by decide) (Int.mul_nonneg ht_nn ih.1)
    have hexp := sq_add2_expand (mu_i * (alpha_i * uNorm)) (sumAlignedTailScalarFold uNorm rest)
    exact ⟨Int.add_nonneg ht_nn ih.1, by omega⟩

/-- **Flagship 3 (`v7214_aligned_tail_fold_no_underestimate`):**
    Even when all `k` tail vectors align identically along `u ∈ ℤ^d` (`c_v[i] = α_i * u` with
    `μ_i ≥ 0, α_i ≥ 0`):
      (1) **No Underestimate:** For any outward norm bound `vecNormSq u ≤ uNormHi^2`,
          `vecNormSq (sumAlignedTailVec d u items) ≤ (sumAlignedTailScalarFold uNormHi items)^2`,
      (2) **Exact Tightness Equality (`=`):** When `vecNormSq u = uNorm^2`,
          `vecNormSq (sumAlignedTailVec d u items) = (sumAlignedTailScalarFold uNorm items)^2`,
      (3) **Strict Sub-Gaussian Failure (`<`):** For any two positive head items `(μ0, α0) :: (μ1, α1) :: rest`
          with `0 < μ0, 0 < α0, 0 < μ1, 0 < α1, 0 < uNorm`, the naive sum-of-squares `sumAlignedTailRmsSq`
          strictly underestimates the true aligned squared norm! -/
theorem v7214_aligned_tail_fold_no_underestimate
    (d : Nat) (u : List Int) (uNorm uNormHi : Int)
    (p0 p1 : Int × Int) (rest : List (Int × Int))
    (items : List (Int × Int))
    (hu_len : u.length = d)
    (huNorm_pos : 0 < uNorm)
    (hu_hi : vecNormSq u ≤ uNormHi * uNormHi)
    (hu_eq : vecNormSq u = uNorm * uNorm)
    (hp0_pos : 0 < p0.1 ∧ 0 < p0.2)
    (hp1_pos : 0 < p1.1 ∧ 0 < p1.2)
    (h_rest_nn : ∀ it, it ∈ rest → 0 ≤ it.1 ∧ 0 ≤ it.2) :
    vecNormSq (sumAlignedTailVec d u items) ≤
      sumAlignedTailScalarFold uNormHi items * sumAlignedTailScalarFold uNormHi items ∧
    vecNormSq (sumAlignedTailVec d u items) =
      sumAlignedTailScalarFold uNorm items * sumAlignedTailScalarFold uNorm items ∧
    sumAlignedTailRmsSq uNorm (p0 :: p1 :: rest) <
      vecNormSq (sumAlignedTailVec d u (p0 :: p1 :: rest)) := by
  have hvec_sc := sumAlignedTailVec_eq_scale d u hu_len items
  have hfold_hi := sumAlignedScalar_eq_coeff_mul uNormHi items
  have hfold_eq := sumAlignedScalar_eq_coeff_mul uNorm items
  let C := sumAlignedCoeffs items
  have h1 : vecNormSq (sumAlignedTailVec d u items) ≤
      sumAlignedTailScalarFold uNormHi items * sumAlignedTailScalarFold uNormHi items := by
    rw [hvec_sc, vecNormSq_scale, hfold_hi]
    have hm := Int.mul_le_mul_of_nonneg_left hu_hi (sq_nonneg_z C)
    have he : (C * C) * (uNormHi * uNormHi) = (C * uNormHi) * (C * uNormHi) := by ac_rfl
    exact he ▸ hm
  have h2 : vecNormSq (sumAlignedTailVec d u items) =
      sumAlignedTailScalarFold uNorm items * sumAlignedTailScalarFold uNorm items := by
    rw [hvec_sc, vecNormSq_scale, hu_eq, hfold_eq]
    ac_rfl
  have h2_pair : vecNormSq (sumAlignedTailVec d u (p0 :: p1 :: rest)) =
      sumAlignedTailScalarFold uNorm (p0 :: p1 :: rest) *
      sumAlignedTailScalarFold uNorm (p0 :: p1 :: rest) := by
    rw [sumAlignedTailVec_eq_scale d u hu_len (p0 :: p1 :: rest), vecNormSq_scale, hu_eq,
        sumAlignedScalar_eq_coeff_mul uNorm (p0 :: p1 :: rest)]
    ac_rfl
  have h3 : sumAlignedTailRmsSq uNorm (p0 :: p1 :: rest) <
      vecNormSq (sumAlignedTailVec d u (p0 :: p1 :: rest)) := by
    rw [h2_pair]
    rcases p0 with ⟨m0, a0⟩
    rcases p1 with ⟨m1, a1⟩
    simp only [sumAlignedTailRmsSq, sumAlignedTailScalarFold]
    have hrest := sumAlignedRmsSq_le_sq_and_nonneg uNorm (by omega) rest h_rest_nn
    have ht0_pos : 0 < m0 * (a0 * uNorm) := Int.mul_pos hp0_pos.1 (Int.mul_pos hp0_pos.2 huNorm_pos)
    have ht1_pos : 0 < m1 * (a1 * uNorm) := Int.mul_pos hp1_pos.1 (Int.mul_pos hp1_pos.2 huNorm_pos)
    have ht01_pos : 0 < (m0 * (a0 * uNorm)) * (m1 * (a1 * uNorm)) := Int.mul_pos ht0_pos ht1_pos
    have h1_cross : 0 ≤ (m1 * (a1 * uNorm)) * sumAlignedTailScalarFold uNorm rest :=
      Int.mul_nonneg (by omega) hrest.1
    have h0_cross : 0 ≤ (m0 * (a0 * uNorm)) * (m1 * (a1 * uNorm) + sumAlignedTailScalarFold uNorm rest) :=
      Int.mul_nonneg (by omega) (by omega)
    have hexp1 := sq_add2_expand (m0 * (a0 * uNorm)) (m1 * (a1 * uNorm) + sumAlignedTailScalarFold uNorm rest)
    have hexp2 := sq_add2_expand (m1 * (a1 * uNorm)) (sumAlignedTailScalarFold uNorm rest)
    have hmul_dist : (m0 * (a0 * uNorm)) * (m1 * (a1 * uNorm) + sumAlignedTailScalarFold uNorm rest) =
        (m0 * (a0 * uNorm)) * (m1 * (a1 * uNorm)) +
        (m0 * (a0 * uNorm)) * sumAlignedTailScalarFold uNorm rest := Int.mul_add _ _ _
    have h0r_nn : 0 ≤ (m0 * (a0 * uNorm)) * sumAlignedTailScalarFold uNorm rest :=
      Int.mul_nonneg (by omega) hrest.1
    omega
  exact ⟨h1, h2, h3⟩

-- ============================================================================
-- FLAGSHIP 4: `__dp4a` Cold + FP64 Hot Hybrid Interval Composition Soundness
-- ============================================================================

def dp4aAccI32 : List (Int × Int) → Int
  | [] => 0
  | (q, k) :: rest => q * k + dp4aAccI32 rest

private theorem dp4aAccI32_bound :
    ∀ (pairs : List (Int × Int)),
      (∀ pk, pk ∈ pairs → absZ pk.1 ≤ 127 ∧ absZ pk.2 ≤ 127) →
      absZ (dp4aAccI32 pairs) ≤ (pairs.length : Int) * (127 * 127)
  | [], _ => by simp only [dp4aAccI32, List.length_nil]; decide
  | (q, k) :: rest, hall => by
    unfold dp4aAccI32
    simp only [List.length_cons]
    have hh := hall (q, k) (List.Mem.head rest)
    have ih := dp4aAccI32_bound rest (fun pk hpk => hall pk (List.Mem.tail (q, k) hpk))
    have hqb := absZ_le_bounds hh.1
    have hkb := absZ_le_bounds hh.2
    have hqk_sq : (q * k) * (q * k) ≤ (127 * 127) * (127 * 127) := by
      have hq2 : q * q ≤ 127 * 127 := by
        rw [← absZ_sq q]; exact sq_mono_nonneg_z (absZ_nonneg q) hh.1
      have hk2 : k * k ≤ 127 * 127 := by
        rw [← absZ_sq k]; exact sq_mono_nonneg_z (absZ_nonneg k) hh.2
      have p1 : (q * k) * (q * k) = (q * q) * (k * k) := by ac_rfl
      have p2 : (127 * 127 : Int) * (127 * 127) = (127 * 127) * (127 * 127) := rfl
      rw [p1]
      have m1 := Int.mul_le_mul_of_nonneg_left hk2 (sq_nonneg_z q)
      have m2 := Int.mul_le_mul_of_nonneg_right hq2 (by decide : (0 : Int) ≤ 127 * 127)
      exact Int.le_trans m1 m2
    have hqk_abs : absZ (q * k) ≤ 127 * 127 := by
      have hsq : absZ (q * k) * absZ (q * k) ≤ (127 * 127) * (127 * 127) := by
        rw [absZ_sq]; exact hqk_sq
      exact le_of_sq_le_sq_nonneg (by decide) hsq
    have htri := absZ_triangle (q * k) (dp4aAccI32 rest)
    have hlen_expand : ((rest.length + 1 : Nat) : Int) * (127 * 127) =
        127 * 127 + (rest.length : Int) * (127 * 127) := by
      have hc : ((rest.length + 1 : Nat) : Int) = (rest.length : Int) + 1 := by omega
      rw [hc, Int.add_mul, Int.one_mul]
      omega
    omega

private theorem bilinear_quant_dot_decomp (s_q s_k : Int) :
    ∀ (Q K qi8 ki8 : List Int),
      Q.length = K.length → K.length = qi8.length → qi8.length = ki8.length →
      dotVec Q K - (s_q * s_k) * dotVec qi8 ki8 =
        dotVec Q (vecSub K (vecScale s_k ki8)) +
        dotVec (vecSub Q (vecScale s_q qi8)) (vecScale s_k ki8)
  | [], [], [], [], _, _, _ => by simp only [dotVec, vecSub, vecScale, Int.mul_zero]; omega
  | _ :: _, [], _, _, h1, _, _ => by cases h1
  | [], _ :: _, _, _, h1, _, _ => by cases h1
  | _ :: _, _ :: _, [], _, _, h2, _ => by cases h2
  | [], [], _ :: _, _, _, h2, _ => by cases h2
  | _ :: _, _ :: _, _ :: _, [], _, _, h3 => by cases h3
  | [], [], [], _ :: _, _, _, h3 => by cases h3
  | q :: qs, k :: ks, qc :: qcs, kc :: kcs, h1, h2, h3 => by
    simp only [List.length_cons] at h1 h2 h3
    simp only [dotVec, vecSub, vecScale]
    have ih := bilinear_quant_dot_decomp s_q s_k qs ks qcs kcs (by omega) (by omega) (by omega)
    rw [Int.mul_add (s_q * s_k)]
    have hhead :
        q * k - (s_q * s_k) * (qc * kc) =
        q * (k - s_k * kc) + (q - s_q * qc) * (s_k * kc) := by
      rw [Int.mul_sub q k (s_k * kc), Int.sub_mul q (s_q * qc) (s_k * kc)]
      have hsc : (s_q * qc) * (s_k * kc) = (s_q * s_k) * (qc * kc) := by ac_rfl
      rw [hsc]
      omega
    omega

/-- **Flagship 4 (`v7214_dp4a_cold_fp64_hot_hybrid_interval_sound`):**
    Formalizes exact `__dp4a` INT8 cold-page score enclosure composed with IEEE-754 FP64 hot-token
    score enclosure under common shift `S_shift64 = maxZ shi_hot64 shi_cold` and outward step-`Q_step`
    narrowing:
      (1) 128-dim `__dp4a` signed int32 safety: `|dp4aAccI32 pairs| ≤ 2,064,512 < 2^31 - 1`,
      (2) Exact bilinear quantization error enclosure: `slo_cold ≤ dotVec Q K ≤ shi_cold`,
      (3) Common FP64 shift `S_shift64` + outward step-`Q_step` narrowing encloses BOTH shifted
          hot-token and cold-page scores inside non-positive intervals `[x_lo32, x_hi32] ⊆ (-∞, 0]`! -/
theorem v7214_dp4a_cold_fp64_hot_hybrid_interval_sound
    (Q_step s_q s_k core_lo core_hi err_qk err_dqk slo_cold shi_cold
     s_hot_true acc_hot64 err_hot64 slo_hot64 shi_hot64 : Int)
    (Q K qi8 ki8 : List Int)
    (pairs : List (Int × Int))
    (hQ_step : 0 < Q_step)
    (hlen1 : Q.length = K.length) (hlen2 : K.length = qi8.length) (hlen3 : qi8.length = ki8.length)
    (hpairs_len : pairs.length ≤ 128)
    (hpairs_i8 : ∀ pk, pk ∈ pairs → absZ pk.1 ≤ 127 ∧ absZ pk.2 ≤ 127)
    (hcore_lo : core_lo ≤ (s_q * s_k) * dotVec qi8 ki8)
    (hcore_hi : (s_q * s_k) * dotVec qi8 ki8 ≤ core_hi)
    (herr_qk : absZ (dotVec Q (vecSub K (vecScale s_k ki8))) ≤ err_qk)
    (herr_dqk : absZ (dotVec (vecSub Q (vecScale s_q qi8)) (vecScale s_k ki8)) ≤ err_dqk)
    (hslo_cold : slo_cold ≤ core_lo - (err_qk + err_dqk))
    (hshi_cold : core_hi + (err_qk + err_dqk) ≤ shi_cold)
    (herr_hot : absZ (s_hot_true - acc_hot64) ≤ err_hot64)
    (hslo_hot : slo_hot64 ≤ acc_hot64 - err_hot64)
    (hshi_hot : acc_hot64 + err_hot64 ≤ shi_hot64) :
    let S_shift64 := maxZ shi_hot64 shi_cold
    let x_hot_lo32 := divFloor (slo_hot64 - S_shift64) Q_step
    let x_hot_hi32 := minZ 0 (divCeil (minZ 0 (shi_hot64 - S_shift64)) Q_step)
    let x_cold_lo32 := divFloor (slo_cold - S_shift64) Q_step
    let x_cold_hi32 := minZ 0 (divCeil (minZ 0 (shi_cold - S_shift64)) Q_step)
    (absZ (dp4aAccI32 pairs) ≤ 2064512 ∧ 2064512 < (2 : Int) ^ 31 - 1) ∧
    (slo_cold ≤ dotVec Q K ∧ dotVec Q K ≤ shi_cold) ∧
    (slo_hot64 ≤ s_hot_true ∧ s_hot_true ≤ shi_hot64) ∧
    (Q_step * x_hot_lo32 ≤ s_hot_true - S_shift64 ∧
     s_hot_true - S_shift64 ≤ Q_step * x_hot_hi32 ∧
     x_hot_hi32 ≤ 0) ∧
    (Q_step * x_cold_lo32 ≤ dotVec Q K - S_shift64 ∧
     dotVec Q K - S_shift64 ≤ Q_step * x_cold_hi32 ∧
     x_cold_hi32 ≤ 0) := by
  dsimp only
  have hdp := dp4aAccI32_bound pairs hpairs_i8
  have hlen_le : (pairs.length : Int) * (127 * 127) ≤ 128 * (127 * 127) :=
    Int.mul_le_mul_of_nonneg_right (by omega) (by decide)
  have hi32_max : (2064512 : Int) < (2 : Int) ^ 31 - 1 := by decide
  have hbil := bilinear_quant_dot_decomp s_q s_k Q K qi8 ki8 hlen1 hlen2 hlen3
  have hb1 := absZ_le_bounds herr_qk
  have hb2 := absZ_le_bounds herr_dqk
  have hb3 := absZ_le_bounds herr_hot
  have hcold_lo : slo_cold ≤ dotVec Q K := by omega
  have hcold_hi : dotVec Q K ≤ shi_cold := by omega
  have hhot_lo : slo_hot64 ≤ s_hot_true := by omega
  have hhot_hi : s_hot_true ≤ shi_hot64 := by omega
  let S_sh := maxZ shi_hot64 shi_cold
  have hsh_ge_hot : shi_hot64 ≤ S_sh := left_le_maxZ shi_hot64 shi_cold
  have hsh_ge_cold : shi_cold ≤ S_sh := right_le_maxZ shi_hot64 shi_cold
  -- Hot outward shift-narrowing
  have hdf_hot := divFloor_bounds (slo_hot64 - S_sh) Q_step hQ_step
  let dxh_c := minZ 0 (shi_hot64 - S_sh)
  have hdc_hot := divCeil_bounds dxh_c Q_step hQ_step
  have hxh_le_c : s_hot_true - S_sh ≤ dxh_c := le_minZ (by omega) (by omega)
  have hdxh_le0 : dxh_c ≤ 0 := minZ_le_left 0 (shi_hot64 - S_sh)
  have hQh_hi : dxh_c ≤ Q_step * minZ 0 (divCeil dxh_c Q_step) := by
    unfold minZ
    by_cases hc0 : 0 ≤ divCeil dxh_c Q_step <;> simp only [hc0, ↓reduceIte]
    · rw [Int.mul_zero]; exact hdxh_le0
    · exact hdc_hot.1
  -- Cold outward shift-narrowing
  have hdf_cold := divFloor_bounds (slo_cold - S_sh) Q_step hQ_step
  let dxc_c := minZ 0 (shi_cold - S_sh)
  have hdc_cold := divCeil_bounds dxc_c Q_step hQ_step
  have hxc_le_c : dotVec Q K - S_sh ≤ dxc_c := le_minZ (by omega) (by omega)
  have hdxc_le0 : dxc_c ≤ 0 := minZ_le_left 0 (shi_cold - S_sh)
  have hQc_hi : dxc_c ≤ Q_step * minZ 0 (divCeil dxc_c Q_step) := by
    unfold minZ
    by_cases hc0 : 0 ≤ divCeil dxc_c Q_step <;> simp only [hc0, ↓reduceIte]
    · rw [Int.mul_zero]; exact hdxc_le0
    · exact hdc_cold.1
  dsimp only [S_sh, dxh_c, dxc_c] at hdf_hot hdf_cold hxh_le_c hxc_le_c hQh_hi hQc_hi hsh_ge_hot hsh_ge_cold
  exact ⟨⟨by omega, hi32_max⟩, ⟨hcold_lo, hcold_hi⟩, ⟨hhot_lo, hhot_hi⟩,
         ⟨by omega, Int.le_trans hxh_le_c hQh_hi, minZ_le_left 0 _⟩,
         ⟨by omega, Int.le_trans hxc_le_c hQc_hi, minZ_le_left 0 _⟩⟩

-- ============================================================================
-- FLAGSHIP 5: GQA-Shared Tier-1.5 Union-Mask Non-Interference
-- ============================================================================

/-- Shared KV page accessed across a GQA group of query heads:
    `cv, vmax, deltav` are shared KV-page properties; `N_dec, D_dec, r_dec, ED_dec, mu, H, B`
    are per-head functions `headIdx → ...`. -/
structure GqaSharedPage where
  pid    : Nat
  cv     : List Int
  vmax   : Int
  deltav : Int
  N_dec  : Nat → List Int
  D_dec  : Nat → Int
  r_dec  : Nat → Int
  ED_dec : Nat → Int
  mu     : Nat → Int
  H      : Nat → Int
  B      : Nat → Int

/-- GQA KV-group union mask: page `pid` is fetched into SMEM iff at least one head in `groupHeads` requests it. -/
def gqaUnionMask (groupHeads : List Nat) (headMask : Nat → Nat → Bool) (pid : Nat) : Bool :=
  groupHeads.any (fun h => headMask h pid)

/-- Isolated private per-head Tier-1.5 weighted numerator sum. -/
def isolatedHeadNbar (d h : Nat) (headMask : Nat → Nat → Bool) : List GqaSharedPage → List Int
  | [] => vecZero d
  | p :: ps =>
    let cur := if headMask h p.pid then p.N_dec h else vecScale (p.mu h) p.cv
    vecAdd cur (isolatedHeadNbar d h headMask ps)

def isolatedHeadDbar (h : Nat) (headMask : Nat → Nat → Bool) : List GqaSharedPage → Int
  | [] => 0
  | p :: ps =>
    let cur := if headMask h p.pid then p.D_dec h else p.mu h
    cur + isolatedHeadDbar h headMask ps

def isolatedHeadRball (h : Nat) (headMask : Nat → Nat → Bool) : List GqaSharedPage → Int
  | [] => 0
  | p :: ps =>
    let cur := if headMask h p.pid then p.r_dec h else p.B h + p.H h * (p.vmax + p.deltav)
    cur + isolatedHeadRball h headMask ps

def isolatedHeadED (h : Nat) (headMask : Nat → Nat → Bool) : List GqaSharedPage → Int
  | [] => 0
  | p :: ps =>
    let cur := if headMask h p.pid then p.ED_dec h else p.H h
    cur + isolatedHeadED h headMask ps

/-- GQA-Shared Union-Mask single-fetch Tier-1.5 execution:
    fetches shared page `p` ONLY when `gqaUnionMask groupHeads headMask p.pid = true`,
    and within that shared fetch updates head `h` iff `headMask h p.pid = true`. -/
def gqaSharedUnionNbar (d h : Nat) (groupHeads : List Nat) (headMask : Nat → Nat → Bool) :
    List GqaSharedPage → List Int
  | [] => vecZero d
  | p :: ps =>
    let cur :=
      if gqaUnionMask groupHeads headMask p.pid then
        if headMask h p.pid then p.N_dec h else vecScale (p.mu h) p.cv
      else
        vecScale (p.mu h) p.cv
    vecAdd cur (gqaSharedUnionNbar d h groupHeads headMask ps)

def gqaSharedUnionDbar (h : Nat) (groupHeads : List Nat) (headMask : Nat → Nat → Bool) :
    List GqaSharedPage → Int
  | [] => 0
  | p :: ps =>
    let cur :=
      if gqaUnionMask groupHeads headMask p.pid then
        if headMask h p.pid then p.D_dec h else p.mu h
      else
        p.mu h
    cur + gqaSharedUnionDbar h groupHeads headMask ps

def gqaSharedUnionRball (h : Nat) (groupHeads : List Nat) (headMask : Nat → Nat → Bool) :
    List GqaSharedPage → Int
  | [] => 0
  | p :: ps =>
    let cur :=
      if gqaUnionMask groupHeads headMask p.pid then
        if headMask h p.pid then p.r_dec h else p.B h + p.H h * (p.vmax + p.deltav)
      else
        p.B h + p.H h * (p.vmax + p.deltav)
    cur + gqaSharedUnionRball h groupHeads headMask ps

def gqaSharedUnionED (h : Nat) (groupHeads : List Nat) (headMask : Nat → Nat → Bool) :
    List GqaSharedPage → Int
  | [] => 0
  | p :: ps =>
    let cur :=
      if gqaUnionMask groupHeads headMask p.pid then
        if headMask h p.pid then p.ED_dec h else p.H h
      else
        p.H h
    cur + gqaSharedUnionED h groupHeads headMask ps

/-- Total separate per-head HBM KV page fetches across `groupHeads`. -/
def sumIsolatedPageFetches (headMask : Nat → Nat → Bool) (pages : List GqaSharedPage) :
    List Nat → Nat
  | [] => 0
  | h :: hs =>
    (pages.filter (fun p => headMask h p.pid)).length + sumIsolatedPageFetches headMask pages hs

private theorem any_true_of_mem (headMask : Nat → Nat → Bool) (pid h : Nat) :
    ∀ (gs : List Nat), h ∈ gs → headMask h pid = true →
      gqaUnionMask gs headMask pid = true
  | [], hmem, _ => by cases hmem
  | g :: rest, hmem, htrue => by
    unfold gqaUnionMask
    simp only [List.any_cons]
    cases hmem with
    | head => rw [htrue]; rfl
    | tail _ htail =>
      have ih := any_true_of_mem headMask pid h rest htail htrue
      unfold gqaUnionMask at ih
      rw [ih, Bool.or_true]

private def countHeadHits (headMask : Nat → Nat → Bool) (pid : Nat) : List Nat → Nat
  | [] => 0
  | g :: gs => (if headMask g pid then 1 else 0) + countHeadHits headMask pid gs

private theorem sumIsolated_cons_page (headMask : Nat → Nat → Bool) (p : GqaSharedPage) (ps : List GqaSharedPage) :
    ∀ (gs : List Nat),
      sumIsolatedPageFetches headMask (p :: ps) gs =
        countHeadHits headMask p.pid gs + sumIsolatedPageFetches headMask ps gs
  | [] => rfl
  | g :: rest => by
    unfold sumIsolatedPageFetches countHeadHits
    rw [sumIsolated_cons_page headMask p ps rest]
    cases hg : headMask g p.pid <;> simp only [List.filter, hg, ↓reduceIte, Bool.false_eq_true, List.length_cons] <;> omega

private theorem unionHit_le_countHeadHits (headMask : Nat → Nat → Bool) (pid : Nat) :
    ∀ (gs : List Nat),
      (if gqaUnionMask gs headMask pid then 1 else 0) ≤ countHeadHits headMask pid gs
  | [] => by
    unfold gqaUnionMask countHeadHits
    simp only [List.any_nil, Bool.false_eq_true, ↓reduceIte]
    exact Nat.le_refl 0
  | g :: rest => by
    have ih := unionHit_le_countHeadHits headMask pid rest
    unfold gqaUnionMask at ih
    unfold gqaUnionMask countHeadHits
    simp only [List.any_cons]
    by_cases hg : headMask g pid = true
    · simp only [hg, Bool.true_or, ↓reduceIte]
      omega
    · have hgf : headMask g pid = false := by
        cases h : headMask g pid
        · rfl
        · exfalso; exact hg h
      simp only [hgf, Bool.false_or, Bool.false_eq_true, ↓reduceIte]
      omega

private theorem union_fetches_le_sum_isolated (headMask : Nat → Nat → Bool) (gs : List Nat) :
    ∀ (pages : List GqaSharedPage),
      (pages.filter (fun p => gqaUnionMask gs headMask p.pid)).length ≤
        sumIsolatedPageFetches headMask pages gs
  | [] => Nat.zero_le _
  | p :: ps => by
    have ih := union_fetches_le_sum_isolated headMask gs ps
    rw [sumIsolated_cons_page headMask p ps gs]
    have hhit := unionHit_le_countHeadHits headMask p.pid gs
    cases hu : gqaUnionMask gs headMask p.pid <;>
      simp only [List.filter, hu, ↓reduceIte, Bool.false_eq_true, List.length_cons] at hhit ⊢ <;> omega

/-- **Flagship 5 (`v7214_gqa_shared_t15_mask_noninterference`):**
    For every participating query head `h ∈ groupHeads` sharing KV pages in a GQA group:
      (1) **Union-Mask Subsumption:** `headMask h pid = true → gqaUnionMask groupHeads headMask pid = true`,
      (2) **Exact Per-Head Equivalence (`=`, `0` Cross-Head Bleed):** Shared union-mask single-fetch
          execution produces the exact same `(N_bar, D_bar, r_ball, E_D)` for head `h` as isolated
          private execution, regardless of sibling heads' masks or decoded values,
      (3) **KV-Page Fetch Compression:** Shared union-mask KV page fetches never exceed total
          separate per-head KV page fetches! -/
theorem v7214_gqa_shared_t15_mask_noninterference
    (d h : Nat)
    (groupHeads : List Nat)
    (headMask : Nat → Nat → Bool)
    (pages : List GqaSharedPage)
    (h_mem : h ∈ groupHeads) :
    (∀ pid : Nat, headMask h pid = true → gqaUnionMask groupHeads headMask pid = true) ∧
    gqaSharedUnionNbar d h groupHeads headMask pages = isolatedHeadNbar d h headMask pages ∧
    gqaSharedUnionDbar h groupHeads headMask pages = isolatedHeadDbar h headMask pages ∧
    gqaSharedUnionRball h groupHeads headMask pages = isolatedHeadRball h headMask pages ∧
    gqaSharedUnionED h groupHeads headMask pages = isolatedHeadED h headMask pages ∧
    (pages.filter (fun p => gqaUnionMask groupHeads headMask p.pid)).length ≤
      sumIsolatedPageFetches headMask pages groupHeads := by
  have hsub : ∀ pid : Nat, headMask h pid = true → gqaUnionMask groupHeads headMask pid = true :=
    fun pid ht => any_true_of_mem headMask pid h groupHeads h_mem ht
  have heq_all :
      gqaSharedUnionNbar d h groupHeads headMask pages = isolatedHeadNbar d h headMask pages ∧
      gqaSharedUnionDbar h groupHeads headMask pages = isolatedHeadDbar h headMask pages ∧
      gqaSharedUnionRball h groupHeads headMask pages = isolatedHeadRball h headMask pages ∧
      gqaSharedUnionED h groupHeads headMask pages = isolatedHeadED h headMask pages := by
    induction pages with
    | nil => exact ⟨rfl, rfl, rfl, rfl⟩
    | cons p ps ih =>
      unfold gqaSharedUnionNbar isolatedHeadNbar gqaSharedUnionDbar isolatedHeadDbar
             gqaSharedUnionRball isolatedHeadRball gqaSharedUnionED isolatedHeadED
      rw [ih.1, ih.2.1, ih.2.2.1, ih.2.2.2]
      cases hhp : headMask h p.pid with
      | true =>
        have hu := hsub p.pid hhp
        rw [hu]
        exact ⟨rfl, rfl, rfl, rfl⟩
      | false =>
        cases gqaUnionMask groupHeads headMask p.pid <;>
          exact ⟨rfl, rfl, rfl, rfl⟩
  exact ⟨hsub, heq_all.1, heq_all.2.1, heq_all.2.2.1, heq_all.2.2.2,
         union_fetches_le_sum_isolated headMask groupHeads pages⟩

-- ============================================================================
-- FLAGSHIP 6: Constructive Zero-Axiom (`[]`) `>= 90%` Tail-Fold Witness
-- ============================================================================

/-- Pure 1D non-negative `Nat` page witness for V72.14 Tail-Folding (`0` axioms `[]`!). -/
structure NatTailFoldPage where
  keep : Bool
  W    : Nat
  U    : Nat
  mu   : Nat
  H    : Nat
  cv   : Nat

def absDiffNat (a b : Nat) : Nat :=
  if Nat.ble a b then b - a else a - b

def natAllPagesValid : List NatTailFoldPage → Bool
  | [] => true
  | p :: ps =>
    Nat.ble p.W p.U && Nat.ble (absDiffNat p.W p.mu) p.H && natAllPagesValid ps

def natDroppedReads : List NatTailFoldPage → Nat
  | [] => 0
  | p :: ps => (if p.keep then 0 else 1) + natDroppedReads ps

def natTrueNum (wHot vHot : Nat) : List NatTailFoldPage → Nat
  | [] => wHot * vHot
  | p :: ps => p.W * p.cv + natTrueNum wHot vHot ps

def natTrueDen (wHot : Nat) : List NatTailFoldPage → Nat
  | [] => wHot
  | p :: ps => p.W + natTrueDen wHot ps

def natFoldedNbar (wHot vHot : Nat) : List NatTailFoldPage → Nat
  | [] => wHot * vHot
  | p :: ps => (if p.keep then p.mu * p.cv else 0) + natFoldedNbar wHot vHot ps

def natFoldedDbar (wHot : Nat) : List NatTailFoldPage → Nat
  | [] => wHot
  | p :: ps => p.mu + natFoldedDbar wHot ps

def natFoldedRball : List NatTailFoldPage → Nat
  | [] => 0
  | p :: ps => (if p.keep then p.H * p.cv else (p.H + p.mu) * p.cv) + natFoldedRball ps

def natFoldedED : List NatTailFoldPage → Nat
  | [] => 0
  | p :: ps => p.H + natFoldedED ps

def natFoldGateLHS (wHot vHot z : Nat) (pages : List NatTailFoldPage) : Nat :=
  let nBar := natFoldedNbar wHot vHot pages
  let dBar := natFoldedDbar wHot pages
  let rBall := natFoldedRball pages
  let eD := natFoldedED pages
  absDiffNat (99 * nBar) (100 * dBar * z) + 99 * rBall + 110 * eD * z

def natFoldGateRHS (wHot z : Nat) (pages : List NatTailFoldPage) : Nat :=
  10 * natFoldedDbar wHot pages * z

/-- Concrete 20-page omitted list: `2` kept head pages (`W=10, mu=10, H=1, cv=10`) +
    `18` adversarially aligned folded tail pages (`W=2, U=2, mu=1, H=1, cv=10`, all attaining
    their upper weight `W = mu + H = 2` simultaneously!), paired with hot sink `(wHot=1000, vHot=10, z=10)`:
    - `18 / 20 = 90%` (`10 * dropped = 180 >= 9 * 20 = 180`) of `c_v` vector reads eliminated!
    - `N_bar_fold = 1000*10 + 2*100 = 10,200`, `D_bar = 1000 + 20 + 18 = 1,038`, `z = 10`:
      `|99 * 10200 - 100 * 1038 * 10| = |1009800 - 1038000| = 28,200`,
      `r_ball_fold = 2*(1*10) + 18*((1+1)*10) = 20 + 360 = 380` -> `99 * 380 = 37,620`,
      `E_D = 20` -> `110 * 20 * 10 = 22,000`,
      `K_fold = 28,200 + 37,620 + 22,000 = 87,820 ≤ 103,800 = 10 * 1038 * 10` (**PASSES `1/10` GATE!**),
    - True aligned output: `N_true = 10000 + 200 + 360 = 10,560`, `D_true = 1000 + 20 + 36 = 1,056`,
      so `N_true = 10,560 = D_true * z` (`100 * (N_true - D_true * z)^2 = 0 ≤ N_true^2`)! -/
def concreteTailFoldPages20 : List NatTailFoldPage :=
  List.replicate 2 { keep := true, W := 10, U := 11, mu := 10, H := 1, cv := 10 } ++
  List.replicate 18 { keep := false, W := 2, U := 2, mu := 1, H := 1, cv := 10 }

/-- **Flagship 6 (`v7214_tail_fold_witness_constructive`):**
    Concrete constructive witness proved with **ZERO axioms (`[]`)** — not even `propext`,
    `Quot.sound`, or `Classical.choice`!
    Demonstrates a 20-page omitted state (`2` kept head pages + `18` adversarially aligned folded
    tail pages) where V72.14 Tail-Folding drops `18 / 20 = 90%` (`≥ 90%`) of centroid vector reads
    (`10 * dropped ≥ 9 * total`) while strictly passing the `1/10` certificate (`87,820 ≤ 103,800`)
    and guaranteeing exact `≤ 1/10` relative accuracy (`100 * |N_true - D_true * z|^2 ≤ N_true^2`)! -/
theorem v7214_tail_fold_witness_constructive :
    ∃ pages : List NatTailFoldPage,
      pages.length = 20 ∧
      natDroppedReads pages = 18 ∧
      10 * natDroppedReads pages ≥ 9 * pages.length ∧
      natAllPagesValid pages = true ∧
      natFoldedED pages < natFoldedDbar 1000 pages ∧
      natFoldGateLHS 1000 10 10 pages = 87820 ∧
      natFoldGateRHS 1000 10 pages = 103800 ∧
      natFoldGateLHS 1000 10 10 pages ≤ natFoldGateRHS 1000 10 pages ∧
      100 * (absDiffNat (natTrueNum 1000 10 pages) (natTrueDen 1000 pages * 10)) *
            (absDiffNat (natTrueNum 1000 10 pages) (natTrueDen 1000 pages * 10)) ≤
        natTrueNum 1000 10 pages * natTrueNum 1000 10 pages :=
  ⟨concreteTailFoldPages20, by decide⟩

#print axioms v7214_centroid_tail_fold_sound
#print axioms v7214_ogd_head_tail_split_sound
#print axioms v7214_aligned_tail_fold_no_underestimate
#print axioms v7214_dp4a_cold_fp64_hot_hybrid_interval_sound
#print axioms v7214_gqa_shared_t15_mask_noninterference
#print axioms v7214_tail_fold_witness_constructive

end LanternV7214HbmBreakerSoundness
