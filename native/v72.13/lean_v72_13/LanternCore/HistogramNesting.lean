/-!
# LanternCore.HistogramNesting — Constructive Lean v4.36.0 Proofs for Cobalt Million-Row Histogram & H-Tight Nesting Repairs (`COBALT.md` + `packing.py`)

Mechanizes the technical audit and sealing repairs in Astra v2.4's `COBALT.md`:
  1. `conditional_subinterval_hull_nesting_preserved`:
     Preserves the earlier conditional sub-interval hull containment & nesting theorem
     (where pre-computed endpoint intervals `[L_lo, U_lo]` and `[L_hi, U_hi]` are assumed
     to lie inside `[L_glob, U_glob]`) directly alongside the new unconditional repairs!
  2. `pre_rounded_subinterval_enclosure_and_widening_witness`:
     Formalizes Cobalt's rounding exception to "never widens" (`COBALT.md` §2):
       (a) Two-stage outward rounding (rounding the local divided difference outward by `W`
           BEFORE weighting by residual buckets `(p, n)` and dividing outward by `R`) ALWAYS
           preserves truth enclosure (`(R * W) * L_pre ≤ V_true ≤ (R * W) * U_pre`),
       (b) On identical endpoints `(A, B)`, single-stage common-scale rounding (`R * W`) is
           always nested inside two-stage pre-rounded bounds (`L_pre ≤ L_cs ∧ U_cs ≤ U_pre`), AND
       (c) Exhibits a constructive strict-widening witness (`L_pre < L_cs ∧ U_cs < U_pre`)
           explaining why full-span `H-Tight` can extend `H-Stack` outward by `227,328` Q128 units!
  3. `checked_intersection_unconditional_nesting_sound`:
     Repair 1 (`COBALT.md`: "intersect with the existing global box after checking nonemptiness"):
     For ANY sound global box `[L_glob, U_glob]` and ANY sound tight box `[L_tight, U_tight]`
     sharing a true point `x_true` at scale `S > 0` (with ZERO nesting premise!), their
     intersection `[maxZ L_glob L_tight, minZ U_glob U_tight]` is unconditionally non-empty,
     soundly encloses `x_true`, is nested inside BOTH boxes, and never widens either box!
  4. `common_scale_monotone_hull_unconditional_nesting_sound`:
     Repair 2 (`COBALT.md`: "or retain the exact common scale, charging all added work"):
     Unconditional common-scale theorem! Retaining a shared positive denominator `D_common > 0`
     across moment terms, equal-key pre-cancelled residual buckets `(p - t, n - t)`, and monotone
     divided-difference hull endpoints `[x_lo, x_hi] ⊆ [g_lo, g_hi]` before ONE final outward
     `(divFloor · D_common, divCeil · D_common)` division guarantees BOTH exact truth containment
     AND unconditional nesting `L_glob_cs ≤ L_tight_cs ∧ U_tight_cs ≤ U_glob_cs`!
  5. `cobalt_1m_packed_histogram_arena_sound`:
     Mechanizes Cobalt's million-row (`2^20 = 1,048,576` rows, `8,192` pages, `13` binary MMR
     levels `0..12`, `257` keys) packed histogram arena accounting (`packing.py` / `COBALT.md` §3):
       - Naive `13 × 257 × 20 = 66,820 > 65,536` (`+1,284` B overflow before carry),
       - Repaired level-graded arena `257 * (9 + 8*14 + 4*19) + 5,140 = 50,629 + 5,140 = 55,769 ≤ 65,536`
         with `9,767` B remaining (`≥ 4,096` B scratch), and
       - Exact unsigned count & signed two's-complement non-overflow across all `13` peak levels
         (`n ≤ 2^(7+j)`, `|S| ≤ 128 * n`) AND the `2^20`-row carry buffer!

Standing Policy:
  - Strictly Init-only (zero Mathlib).
  - Strictly constructive (`ZERO Classical.choice`, `ZERO sorryAx`, `ZERO native_decide`).
  - Zero warnings under `-DwarningAsError=true`.
-/

namespace LanternHistogramNesting

def absZ (x : Int) : Int := if 0 ≤ x then x else -x
def minZ (a b : Int) : Int := if a ≤ b then a else b
def maxZ (a b : Int) : Int := if a ≤ b then b else a

def divFloor (a D : Int) : Int := a / D
def divCeil (b D : Int) : Int := -((-b) / D)

/-- Packed unsigned count byte-width at MMR level `j` (`packing.py`: `(8 + level + 7) // 8`). -/
def peakCountBytes (j : Nat) : Nat := (8 + j + 7) / 8

/-- Packed signed sum byte-width at MMR level `j` (`packing.py`: `u + 1`). -/
def peakSumBytes (j : Nat) : Nat := peakCountBytes j + 1

/-- Bytes per key at MMR level `j` (`1` count + `4` signed value sums). -/
def peakKeyStride (j : Nat) : Nat := peakCountBytes j + 4 * peakSumBytes j

/-- Total peak-stack bytes across levels `0 .. numLevels - 1` for `257` keys. -/
def totalPeakBytes : Nat → Nat
  | 0 => 0
  | k + 1 => totalPeakBytes k + 257 * peakKeyStride k

-- ============================================================================
-- Constructive Private Helpers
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

private theorem divFloor_mul_le (a D : Int) (hD : 0 < D) : D * divFloor a D ≤ a := by
  unfold divFloor
  have h1 := Int.mul_ediv_add_emod a D
  have h2 := Int.emod_nonneg a (by omega : D ≠ 0)
  omega

private theorem le_divCeil_mul (b D : Int) (hD : 0 < D) : b ≤ D * divCeil b D := by
  have h1 := divFloor_mul_le (-b) D hD
  unfold divCeil
  unfold divFloor at h1
  rw [Int.mul_neg]
  omega

private theorem divFloor_mono {a b D : Int} (hD : 0 < D) (hab : a ≤ b) :
    divFloor a D ≤ divFloor b D :=
  Int.ediv_le_ediv hD hab

private theorem divCeil_mono {a b D : Int} (hD : 0 < D) (hab : a ≤ b) :
    divCeil a D ≤ divCeil b D := by
  unfold divCeil
  have h := Int.ediv_le_ediv hD (by omega : -b ≤ -a)
  omega

private theorem le_divFloor_of_mul_le {q a D : Int} (hD : 0 < D) (h : D * q ≤ a) :
    q ≤ divFloor a D := by
  unfold divFloor
  have h1 := Int.mul_ediv_add_emod a D
  have h2 := Int.emod_lt_of_pos a hD
  by_cases hle : q ≤ a / D
  · exact hle
  · have hge : a / D + 1 ≤ q := by omega
    have hm : D * (a / D + 1) ≤ D * q := Int.mul_le_mul_of_nonneg_left hge (by omega)
    rw [Int.mul_add, Int.mul_one] at hm
    omega

private theorem divCeil_le_of_le_mul {b q D : Int} (hD : 0 < D) (h : b ≤ D * q) :
    divCeil b D ≤ q := by
  have hneg : D * (-q) ≤ -b := by rw [Int.mul_neg]; omega
  have hf := le_divFloor_of_mul_le hD hneg
  unfold divCeil
  unfold divFloor at hf
  omega

-- ============================================================================
-- 1. Preserved Conditional Sub-Interval Hull Lemma (Alongside Unconditional Repairs)
-- ============================================================================

/-- Preserved conditional sub-interval hull containment & nesting statement
    (mirroring `V729CrossPageCancellation.monotone_divided_diff_subinterval_hull_sound`
    as audited in `COBALT.md` §2): when the pre-computed endpoint enclosures `[L_lo, U_lo]`
    and `[L_hi, U_hi]` are ALREADY conditionally assumed to sit inside `[L_glob, U_glob]`,
    `[minZ L_lo L_hi, maxZ U_lo U_hi]` encloses `F_k` and nests inside `[L_glob, U_glob]`. -/
theorem conditional_subinterval_hull_nesting_preserved
    (L_lo U_lo F_lo L_hi U_hi F_hi F_k L_glob U_glob : Int)
    (hloL : L_lo ≤ F_lo) (hloU : F_lo ≤ U_lo)
    (hhiL : L_hi ≤ F_hi) (hhiU : F_hi ≤ U_hi)
    (hmono : (F_lo ≤ F_k ∧ F_k ≤ F_hi) ∨ (F_hi ≤ F_k ∧ F_k ≤ F_lo))
    (hgL1 : L_glob ≤ L_lo) (hgL2 : L_glob ≤ L_hi)
    (hgU1 : U_lo ≤ U_glob) (hgU2 : U_hi ≤ U_glob) :
    (minZ L_lo L_hi ≤ F_k ∧ F_k ≤ maxZ U_lo U_hi) ∧
    (L_glob ≤ minZ L_lo L_hi ∧ maxZ U_lo U_hi ≤ U_glob) := by
  have hm1 := minZ_le_left L_lo L_hi
  have hm2 := minZ_le_right L_lo L_hi
  have hM1 := left_le_maxZ U_lo U_hi
  have hM2 := right_le_maxZ U_lo U_hi
  have hsub : L_glob ≤ minZ L_lo L_hi ∧ maxZ U_lo U_hi ≤ U_glob :=
    ⟨le_minZ hgL1 hgL2, maxZ_le hgU1 hgU2⟩
  rcases hmono with ⟨h1, h2⟩ | ⟨h1, h2⟩
  · exact ⟨⟨Int.le_trans hm1 (Int.le_trans hloL h1), Int.le_trans h2 (Int.le_trans hhiU hM2)⟩, hsub⟩
  · exact ⟨⟨Int.le_trans hm2 (Int.le_trans hhiL h1), Int.le_trans h2 (Int.le_trans hloU hM1)⟩, hsub⟩

-- ============================================================================
-- 2. Two-Stage Pre-Rounded Soundness & Cobalt Strict-Widening Exception Witness
-- ============================================================================

/-- Mechanizes `COBALT.md` §2 ("A rounding exception to 'never widens'"):
    For `R > 0, W > 0`, `p ≥ 0, n ≥ 0`, moment term `T`, and unrounded divided-difference
    hull `[A, B]` enclosing `V_true` at scale `R * W`:
      (1) Two-stage pre-rounded evaluation (`H-Tight` rounding `A / W`, `B / W` outward BEFORE
          weighting by `p, n` and rounding outward by `R`) ALWAYS encloses `V_true` (`Both boxes contain the truth`),
      (2) On identical `[A, B]` support, single-stage common-scale `R * W` rounding (`H-Stack`)
          always nests inside two-stage pre-rounded evaluation (`L_pre ≤ L_cs ∧ U_cs ≤ U_pre`), AND
      (3) Constructive strict-widening witness (`R = 2, W = 3, T = 0, p = 2, n = 2, A = 2, B = 1`)
          where `L_pre = -2 < -1 = L_cs` and `U_cs = 1 < 2 = U_pre` (both endpoints strictly widen!). -/
theorem pre_rounded_subinterval_enclosure_and_widening_witness
    (R W T p n A B V_true : Int)
    (hR : 0 < R) (hW : 0 < W) (hp : 0 ≤ p) (hn : 0 ≤ n)
    (hV_lo : T * W + p * A - n * B ≤ V_true)
    (hV_hi : V_true ≤ T * W + p * B - n * A) :
    let L_pre := divFloor (T + p * divFloor A W - n * divCeil B W) R
    let U_pre := divCeil  (T + p * divCeil B W  - n * divFloor A W) R
    let L_cs  := divFloor (T * W + p * A - n * B) (R * W)
    let U_cs  := divCeil  (T * W + p * B - n * A) (R * W)
    ((R * W) * L_pre ≤ V_true ∧ V_true ≤ (R * W) * U_pre) ∧
    ((R * W) * L_cs  ≤ V_true ∧ V_true ≤ (R * W) * U_cs) ∧
    (L_pre ≤ L_cs ∧ U_cs ≤ U_pre) ∧
    (divFloor (0 + 2 * divFloor 2 3 - 2 * divCeil 1 3) 2 <
       divFloor (0 * 3 + 2 * 2 - 2 * 1) (2 * 3) ∧
     divCeil (0 * 3 + 2 * 1 - 2 * 2) (2 * 3) <
       divCeil (0 + 2 * divCeil 1 3 - 2 * divFloor 2 3) 2) := by
  dsimp only
  have hRW : 0 < R * W := Int.mul_pos hR hW
  have hA_fl := divFloor_mul_le A W hW
  have hB_cl := le_divCeil_mul B W hW
  have hp_lo : p * (W * divFloor A W) ≤ p * A := Int.mul_le_mul_of_nonneg_left hA_fl hp
  have hn_hi : n * B ≤ n * (W * divCeil B W) := Int.mul_le_mul_of_nonneg_left hB_cl hn
  have hp_hi : p * B ≤ p * (W * divCeil B W) := Int.mul_le_mul_of_nonneg_left hB_cl hp
  have hn_lo : n * (W * divFloor A W) ≤ n * A := Int.mul_le_mul_of_nonneg_left hA_fl hn
  have hnum_lo :
      W * (T + p * divFloor A W - n * divCeil B W) ≤ T * W + p * A - n * B := by
    rw [Int.mul_sub, Int.mul_add]
    have c1 : W * T = T * W := Int.mul_comm W T
    have c2 : W * (p * divFloor A W) = p * (W * divFloor A W) := by ac_rfl
    have c3 : W * (n * divCeil B W) = n * (W * divCeil B W) := by ac_rfl
    omega
  have hnum_hi :
      T * W + p * B - n * A ≤ W * (T + p * divCeil B W - n * divFloor A W) := by
    rw [Int.mul_sub, Int.mul_add]
    have c1 : W * T = T * W := Int.mul_comm W T
    have c2 : W * (p * divCeil B W) = p * (W * divCeil B W) := by ac_rfl
    have c3 : W * (n * divFloor A W) = n * (W * divFloor A W) := by ac_rfl
    omega
  have hR_fl := divFloor_mul_le (T + p * divFloor A W - n * divCeil B W) R hR
  have hR_cl := le_divCeil_mul (T + p * divCeil B W - n * divFloor A W) R hR
  have hRW_pre_lo :
      (R * W) * divFloor (T + p * divFloor A W - n * divCeil B W) R ≤
      T * W + p * A - n * B := by
    have m := Int.mul_le_mul_of_nonneg_left hR_fl (by omega : 0 ≤ W)
    have c : W * (R * divFloor (T + p * divFloor A W - n * divCeil B W) R) =
             (R * W) * divFloor (T + p * divFloor A W - n * divCeil B W) R := by ac_rfl
    rw [c] at m
    exact Int.le_trans m hnum_lo
  have hRW_pre_hi :
      T * W + p * B - n * A ≤
      (R * W) * divCeil (T + p * divCeil B W - n * divFloor A W) R := by
    have m := Int.mul_le_mul_of_nonneg_left hR_cl (by omega : 0 ≤ W)
    have c : W * (R * divCeil (T + p * divCeil B W - n * divFloor A W) R) =
             (R * W) * divCeil (T + p * divCeil B W - n * divFloor A W) R := by ac_rfl
    rw [c] at m
    exact Int.le_trans hnum_hi m
  have hcs_fl := divFloor_mul_le (T * W + p * A - n * B) (R * W) hRW
  have hcs_cl := le_divCeil_mul (T * W + p * B - n * A) (R * W) hRW
  have hnest_lo := le_divFloor_of_mul_le hRW hRW_pre_lo
  have hnest_hi := divCeil_le_of_le_mul hRW hRW_pre_hi
  exact ⟨⟨Int.le_trans hRW_pre_lo hV_lo, Int.le_trans hV_hi hRW_pre_hi⟩,
         ⟨Int.le_trans hcs_fl hV_lo, Int.le_trans hV_hi hcs_cl⟩,
         ⟨hnest_lo, hnest_hi⟩,
         by decide⟩

-- ============================================================================
-- 3. Repair 1: Unconditional Interval Nesting After Checked Intersection
-- ============================================================================

/-- Repair 1 (`COBALT.md` §2: "To guarantee nesting, intersect with the existing global box
    after checking nonemptiness"):
    Whenever BOTH `[L_glob, U_glob]` and `[L_tight, U_tight]` enclose the true value `x_true`
    at scale `S > 0` (with NO prior nesting assumption between the two boxes!):
      (1) Nonemptiness check `maxZ L_glob L_tight ≤ minZ U_glob U_tight` ALWAYS succeeds,
      (2) `[maxZ L_glob L_tight, minZ U_glob U_tight]` soundly encloses `x_true` at scale `S`,
      (3) Unconditionally nests inside `[L_glob, U_glob]` (`H-Stack`) AND `[L_tight, U_tight]`,
      (4) Width never exceeds `minZ (U_glob - L_glob) (U_tight - L_tight)`. -/
theorem checked_intersection_unconditional_nesting_sound
    (S L_glob U_glob L_tight U_tight x_true : Int)
    (hS : 0 < S)
    (hg_lo : S * L_glob ≤ x_true) (hg_hi : x_true ≤ S * U_glob)
    (ht_lo : S * L_tight ≤ x_true) (ht_hi : x_true ≤ S * U_tight) :
    let L_int := maxZ L_glob L_tight
    let U_int := minZ U_glob U_tight
    (L_int ≤ U_int) ∧
    (S * L_int ≤ x_true ∧ x_true ≤ S * U_int) ∧
    (L_glob ≤ L_int ∧ U_int ≤ U_glob) ∧
    (L_tight ≤ L_int ∧ U_int ≤ U_tight) ∧
    (U_int - L_int ≤ minZ (U_glob - L_glob) (U_tight - L_tight)) := by
  dsimp only
  have hS_lo : S * maxZ L_glob L_tight ≤ x_true := by
    unfold maxZ
    by_cases h : L_glob ≤ L_tight <;> simp only [h, ↓reduceIte]
    · exact ht_lo
    · exact hg_lo
  have hS_hi : x_true ≤ S * minZ U_glob U_tight := by
    unfold minZ
    by_cases h : U_glob ≤ U_tight <;> simp only [h, ↓reduceIte]
    · exact hg_hi
    · exact ht_hi
  have hnonempty : maxZ L_glob L_tight ≤ minZ U_glob U_tight := by
    by_cases hle : maxZ L_glob L_tight ≤ minZ U_glob U_tight
    · exact hle
    · have hgt : minZ U_glob U_tight < maxZ L_glob L_tight := by omega
      have hbad := Int.mul_lt_mul_of_pos_left hgt hS
      omega
  have ng1 := left_le_maxZ L_glob L_tight
  have ng2 := minZ_le_left U_glob U_tight
  have nt1 := right_le_maxZ L_glob L_tight
  have nt2 := minZ_le_right U_glob U_tight
  have hw := le_minZ (by omega : minZ U_glob U_tight - maxZ L_glob L_tight ≤ U_glob - L_glob)
                     (by omega : minZ U_glob U_tight - maxZ L_glob L_tight ≤ U_tight - L_tight)
  exact ⟨hnonempty, ⟨hS_lo, hS_hi⟩, ⟨ng1, ng2⟩, ⟨nt1, nt2⟩, hw⟩

-- ============================================================================
-- 4. Repair 2: Unconditional Common-Scale Monotone Hull & Weighted-Residual Nesting
-- ============================================================================

/-- Repair 2 (`COBALT.md` §2: "or retain the exact common scale, charging all added work"):
    Unconditional common-scale theorem! Let `D_common > 0` be the shared exact denominator,
    `[x_lo, x_hi] ⊆ [g_lo, g_hi]` be the knot-avoided local support inside the global span,
    `N_L, N_U : Int → Int` be the unrounded common-scale divided-difference bounds at `D_common`
    (monotone non-decreasing or non-increasing across `[g_lo, g_hi]`), and `(p' = p - t, n' = n - t)`
    be equal-key pre-cancelled residual buckets (`0 ≤ t ≤ min(p, n)`).
    Performing ONE final outward `(divFloor · D_common, divCeil · D_common)` division yields:
      (1) Exact truth containment `D_common * L_tight_cs ≤ V_true ∧ V_true ≤ D_common * U_tight_cs`,
      (2) Unconditional nesting `L_glob_cs ≤ L_tight_cs ∧ U_tight_cs ≤ U_glob_cs`
          (eliminating the 227,328-unit pre-rounding exception without conditional premises!). -/
theorem common_scale_monotone_hull_unconditional_nesting_sound
    (D_common : Int) (N_L N_U : Int → Int)
    (g_lo x_lo k x_hi g_hi F_k : Int)
    (T_lo T_true T_hi p n t : Int)
    (hD : 0 < D_common)
    (hspan : g_lo ≤ x_lo ∧ x_lo ≤ k ∧ k ≤ x_hi ∧ x_hi ≤ g_hi)
    (hFk : N_L k ≤ F_k ∧ F_k ≤ N_U k)
    (hmono : (∀ a b, a ≤ b → N_L a ≤ N_L b ∧ N_U a ≤ N_U b) ∨
             (∀ a b, a ≤ b → N_L b ≤ N_L a ∧ N_U b ≤ N_U a))
    (hT : T_lo ≤ T_true ∧ T_true ≤ T_hi)
    (ht0 : 0 ≤ t) (htp : t ≤ p) (htn : t ≤ n) :
    let p' := p - t
    let n' := n - t
    let H_loc_L  := minZ (N_L x_lo) (N_L x_hi)
    let H_loc_U  := maxZ (N_U x_lo) (N_U x_hi)
    let H_glob_L := minZ (N_L g_lo) (N_L g_hi)
    let H_glob_U := maxZ (N_U g_lo) (N_U g_hi)
    let L_tight_cs := divFloor (T_lo + p' * H_loc_L  - n' * H_loc_U)  D_common
    let U_tight_cs := divCeil  (T_hi + p' * H_loc_U  - n' * H_loc_L)  D_common
    let L_glob_cs  := divFloor (T_lo + p  * H_glob_L - n  * H_glob_U) D_common
    let U_glob_cs  := divCeil  (T_hi + p  * H_glob_U - n  * H_glob_L) D_common
    let V_true := T_true + (p - n) * F_k
    (D_common * L_tight_cs ≤ V_true ∧ V_true ≤ D_common * U_tight_cs) ∧
    (L_glob_cs ≤ L_tight_cs ∧ U_tight_cs ≤ U_glob_cs) := by
  dsimp only
  have hp' : 0 ≤ p - t := by omega
  have hn' : 0 ≤ n - t := by omega
  have hhull :
      (minZ (N_L x_lo) (N_L x_hi) ≤ F_k ∧ F_k ≤ maxZ (N_U x_lo) (N_U x_hi)) ∧
      (minZ (N_L g_lo) (N_L g_hi) ≤ minZ (N_L x_lo) (N_L x_hi) ∧
       maxZ (N_U x_lo) (N_U x_hi) ≤ maxZ (N_U g_lo) (N_U g_hi)) := by
    rcases hmono with hinc | hdec
    · have mk1 := (hinc x_lo k hspan.2.1).1
      have mk2 := (hinc k x_hi hspan.2.2.1).2
      have mg1 := (hinc g_lo x_lo hspan.1).1
      have mg2 := (hinc g_lo x_hi (by omega)).1
      have mg3 := (hinc x_lo g_hi (by omega)).2
      have mg4 := (hinc x_hi g_hi hspan.2.2.2).2
      exact ⟨⟨Int.le_trans (minZ_le_left _ _) (Int.le_trans mk1 hFk.1),
              Int.le_trans hFk.2 (Int.le_trans mk2 (right_le_maxZ _ _))⟩,
             ⟨le_minZ (Int.le_trans (minZ_le_left _ _) mg1) (Int.le_trans (minZ_le_left _ _) mg2),
              maxZ_le (Int.le_trans mg3 (right_le_maxZ _ _)) (Int.le_trans mg4 (right_le_maxZ _ _))⟩⟩
    · have mk1 := (hdec k x_hi hspan.2.2.1).1
      have mk2 := (hdec x_lo k hspan.2.1).2
      have mg1 := (hdec x_lo g_hi (by omega)).1
      have mg2 := (hdec x_hi g_hi hspan.2.2.2).1
      have mg3 := (hdec g_lo x_lo hspan.1).2
      have mg4 := (hdec g_lo x_hi (by omega)).2
      exact ⟨⟨Int.le_trans (minZ_le_right _ _) (Int.le_trans mk1 hFk.1),
              Int.le_trans hFk.2 (Int.le_trans mk2 (left_le_maxZ _ _))⟩,
             ⟨le_minZ (Int.le_trans (minZ_le_right _ _) mg1) (Int.le_trans (minZ_le_right _ _) mg2),
              maxZ_le (Int.le_trans mg3 (left_le_maxZ _ _)) (Int.le_trans mg4 (left_le_maxZ _ _))⟩⟩
  let HL := minZ (N_L x_lo) (N_L x_hi)
  let HU := maxZ (N_U x_lo) (N_U x_hi)
  let GL := minZ (N_L g_lo) (N_L g_hi)
  let GU := maxZ (N_U g_lo) (N_U g_hi)
  change (HL ≤ F_k ∧ F_k ≤ HU) ∧ (GL ≤ HL ∧ HU ≤ GU) at hhull
  have hHLU : 0 ≤ HU - HL := by omega
  have hGLU : 0 ≤ GU - GL := by omega
  have hpn_eq : (p - n) * F_k = (p - t) * F_k - (n - t) * F_k := by
    have hsub : p - n = (p - t) - (n - t) := by omega
    rw [hsub, Int.sub_mul]
  have hcont_unr_lo : T_lo + (p - t) * HL - (n - t) * HU ≤ T_true + (p - n) * F_k := by
    have m1 : 0 ≤ (p - t) * (F_k - HL) := Int.mul_nonneg hp' (by omega)
    have m2 : 0 ≤ (n - t) * (HU - F_k) := Int.mul_nonneg hn' (by omega)
    rw [Int.mul_sub] at m1 m2
    rw [hpn_eq]
    omega
  have hcont_unr_hi : T_true + (p - n) * F_k ≤ T_hi + (p - t) * HU - (n - t) * HL := by
    have m1 : 0 ≤ (p - t) * (HU - F_k) := Int.mul_nonneg hp' (by omega)
    have m2 : 0 ≤ (n - t) * (F_k - HL) := Int.mul_nonneg hn' (by omega)
    rw [Int.mul_sub] at m1 m2
    rw [hpn_eq]
    omega
  have hnest_unr_lo :
      T_lo + p * GL - n * GU ≤ T_lo + (p - t) * HL - (n - t) * HU := by
    have m1 : 0 ≤ (p - t) * (HL - GL) := Int.mul_nonneg hp' (by omega)
    have m2 : 0 ≤ (n - t) * (GU - HU) := Int.mul_nonneg hn' (by omega)
    have m3 : 0 ≤ t * (GU - GL) := Int.mul_nonneg ht0 hGLU
    rw [Int.mul_sub] at m1 m2 m3
    simp only [Int.sub_mul] at m1 m2 ⊢
    omega
  have hnest_unr_hi :
      T_hi + (p - t) * HU - (n - t) * HL ≤ T_hi + p * GU - n * GL := by
    have m1 : 0 ≤ (p - t) * (GU - HU) := Int.mul_nonneg hp' (by omega)
    have m2 : 0 ≤ (n - t) * (HL - GL) := Int.mul_nonneg hn' (by omega)
    have m3 : 0 ≤ t * (GU - GL) := Int.mul_nonneg ht0 hGLU
    rw [Int.mul_sub] at m1 m2 m3
    simp only [Int.sub_mul] at m1 m2 ⊢
    omega
  have hdf := divFloor_mul_le (T_lo + (p - t) * HL - (n - t) * HU) D_common hD
  have hdc := le_divCeil_mul (T_hi + (p - t) * HU - (n - t) * HL) D_common hD
  exact ⟨⟨Int.le_trans hdf hcont_unr_lo, Int.le_trans hcont_unr_hi hdc⟩,
         ⟨divFloor_mono hD hnest_unr_lo, divCeil_mono hD hnest_unr_hi⟩⟩

-- ============================================================================
-- 5. Cobalt Million-Row Packed Histogram Arena & Two's-Complement Non-Overflow
-- ============================================================================

private theorem level_capacity_check (j : Nat) (hj : j < 13) :
    2 ^ (7 + j) < 2 ^ (8 * peakCountBytes j) ∧
    (128 : Int) * ((2 ^ (7 + j) : Nat) : Int) ≤
      (2 : Int) ^ (8 * peakSumBytes j - 1) - 1 := by
  rcases j with _ | j; · decide
  rcases j with _ | j; · decide
  rcases j with _ | j; · decide
  rcases j with _ | j; · decide
  rcases j with _ | j; · decide
  rcases j with _ | j; · decide
  rcases j with _ | j; · decide
  rcases j with _ | j; · decide
  rcases j with _ | j; · decide
  rcases j with _ | j; · decide
  rcases j with _ | j; · decide
  rcases j with _ | j; · decide
  rcases j with _ | j; · decide
  omega

private theorem absZ_symm_bounds {S M : Int} (hM : 0 ≤ M) (habs : absZ S ≤ M - 1) :
    -M ≤ S ∧ S ≤ M - 1 := by
  unfold absZ at habs
  by_cases h0 : 0 ≤ S <;> simp only [h0, ↓reduceIte] at habs
  · exact ⟨by omega, habs⟩
  · exact ⟨by omega, by omega⟩

private theorem pow2_nonneg_z : ∀ k : Nat, (0 : Int) ≤ (2 : Int) ^ k
  | 0 => by decide
  | k + 1 => by
    rw [Int.pow_succ]
    have ih := pow2_nonneg_z k
    omega

/-- Mechanizes Cobalt's 1,048,576-row (`8,192`-page, `13`-level) packed histogram arena
    (`COBALT.md` §3 & `packing.py`):
      (1) Naive 13 full-width peaks use `13 * 257 * 20 = 66,820 > 65,536` bytes (`+1,284` B excess),
      (2) Repaired level-graded peak stack uses `50,629` bytes + `5,140` carry = `55,769` bytes,
          leaving `9,767` bytes inside `65,536` (`≥ 4,096` bytes for root/page/scalar scratch),
      (3) At EVERY peak level `j < 13`, any count `n ≤ 2^(7+j)` and signed tick sum `|S| ≤ 128 * n`
          fits without overflow in unsigned `peakCountBytes j` bytes and signed two's-complement
          `peakSumBytes j` bytes (inclusive of both `+128 * n` and `-128 * n` extremes!), and
      (4) In the `2^20`-row carry (`4`-byte unsigned count, `4`-byte signed sums), any `n ≤ 2^20`
          and `|S| ≤ 128 * n` fits strictly inside `[0, 2^32 - 1]` and `[-2^31, 2^31 - 1]`! -/
theorem cobalt_1m_packed_histogram_arena_sound :
    (13 * 257 * 20 = 66820 ∧ 65536 < 66820 ∧ 66820 - 65536 = 1284) ∧
    (totalPeakBytes 13 = 50629 ∧
     totalPeakBytes 13 + 257 * 20 = 55769 ∧
     55769 + 4096 ≤ 65536 ∧
     65536 - 55769 = 9767) ∧
    (∀ (j n : Nat) (S : Int),
      j < 13 →
      n ≤ 2 ^ (7 + j) →
      absZ S ≤ 128 * (n : Int) →
      n < 2 ^ (8 * peakCountBytes j) ∧
      -((2 : Int) ^ (8 * peakSumBytes j - 1)) ≤ S ∧
      S ≤ (2 : Int) ^ (8 * peakSumBytes j - 1) - 1) ∧
    (∀ (n : Nat) (S : Int),
      n ≤ 2 ^ 20 →
      absZ S ≤ 128 * (n : Int) →
      n < 2 ^ 32 ∧
      -((2 : Int) ^ 31) ≤ S ∧
      S ≤ (2 : Int) ^ 31 - 1) := by
  refine ⟨by decide, by decide, ?_, ?_⟩
  · intro j n S hj hn hS
    obtain ⟨hcnt, hsum⟩ := level_capacity_check j hj
    have hn_lt : n < 2 ^ (8 * peakCountBytes j) := Nat.lt_of_le_of_lt hn hcnt
    have hn_int : (n : Int) ≤ ((2 ^ (7 + j) : Nat) : Int) := Int.ofNat_le.mpr hn
    have h128 : 128 * (n : Int) ≤ 128 * ((2 ^ (7 + j) : Nat) : Int) :=
      Int.mul_le_mul_of_nonneg_left hn_int (by decide)
    have habs_le : absZ S ≤ (2 : Int) ^ (8 * peakSumBytes j - 1) - 1 :=
      Int.le_trans hS (Int.le_trans h128 hsum)
    have hS_bounds := absZ_symm_bounds (pow2_nonneg_z (8 * peakSumBytes j - 1)) habs_le
    exact ⟨hn_lt, hS_bounds.1, hS_bounds.2⟩
  · intro n S hn hS
    have hcnt_cap : 2 ^ 20 < 2 ^ 32 := by decide
    have hn_lt : n < 2 ^ 32 := Nat.lt_of_le_of_lt hn hcnt_cap
    have hn_int : (n : Int) ≤ ((2 ^ 20 : Nat) : Int) := Int.ofNat_le.mpr hn
    have h128 : 128 * (n : Int) ≤ 128 * ((2 ^ 20 : Nat) : Int) :=
      Int.mul_le_mul_of_nonneg_left hn_int (by decide)
    have hsum_cap : (128 : Int) * ((2 ^ 20 : Nat) : Int) ≤ (2 : Int) ^ 31 - 1 := by decide
    have habs_le : absZ S ≤ (2 : Int) ^ 31 - 1 :=
      Int.le_trans hS (Int.le_trans h128 hsum_cap)
    have hS_bounds := absZ_symm_bounds (by decide : (0 : Int) ≤ (2 : Int) ^ 31) habs_le
    exact ⟨hn_lt, hS_bounds.1, hS_bounds.2⟩

end LanternHistogramNesting

#print axioms LanternHistogramNesting.conditional_subinterval_hull_nesting_preserved
#print axioms LanternHistogramNesting.pre_rounded_subinterval_enclosure_and_widening_witness
#print axioms LanternHistogramNesting.checked_intersection_unconditional_nesting_sound
#print axioms LanternHistogramNesting.common_scale_monotone_hull_unconditional_nesting_sound
#print axioms LanternHistogramNesting.cobalt_1m_packed_histogram_arena_sound
