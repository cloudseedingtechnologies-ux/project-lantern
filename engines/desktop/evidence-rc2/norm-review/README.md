# CPU Build 5 • lower norm and the exact 10% decision

**The printed lower norm can be too large. The default final comparison absorbs the rounding error under strict IEEE arithmetic and valid upstream error bounds.** This is a static source argument with exact arithmetic controls. The count of new native observations is zero. Real V72 remains on HOLD.

## Reproduce

The reader requires only Python and the original, separately pinned V72.2 Build 5 ZIP. Set `B5` to its path. Set `OUT` to an absent private directory. Run from this folder.

```sh
python3 -IBS norm.py "$B5" "$OUT"
cmp expected/norm.json "$OUT/norm.json"
```

Both Python 3.12.14 and 3.13.5 on the Cloud CPU gave SHA-256 `9a7737a649164891d82ac23792a0ccbe41d9bff9060e91fcd09fb98f71725f09`. The reader checks archive and CPU header identities and uses integers and rational arithmetic. No native source or archive script runs. The report includes seven small controls, 16 additional scale controls and a separate 24,576-pair abstract integer lattice test. The lattice test omits the router and has no empirical interpretation.

## Scope of the result

Line numbers refer to `src/feature_e_build5_engine.hpp`. The relevant defaults in `src/lantern_v72_2_build5.hpp` lines 24–33 set the full repair mask and the binary64 literal 0.10. Both the full mask 0x1ff and the named 0x03f mask include bits 3 and 4. A named mask in this header does not establish the behavior of an earlier release.

Assume strict IEEE binary64 round-to-nearest ties-to-even, gradual underflow, no contraction, no extended intermediate precision and the source's intended finite inputs. Let η = 2⁻¹⁰⁷⁴, u = 2⁻⁵³, z be the actual delivered 64-vector, h the pre-output vector and y the true reference. The supplied pre-output terms must together bound ‖y−h‖₂. Finite nonnegative terms alone cannot establish that assumption. In particular this analysis does not certify a general upstream weight proof, page omission, measured kernel or hardware setting.

## Exact controls

In the following examples h = z, missing coordinates are zero and one pre-output term equals E, with every other term zero. Bit 4 denotes `FE_FIX_EXACT_11E_GATE_AND_ZERO`. Clearing it here leaves bit 3 enabled so the comparison still runs. The abstract target examples test the certificate interface without claiming that a router emitted them.

| z in units of η | E in units of η | Exact norm in units of η | Lower value returned | Default | Bit 4 cleared |
|---|---:|---:|---:|---|---|
| (1,1,1) | 1 | √3 | 2 | Reject | Reject |
| (10,4) | 1 | √116 | 11 | Reject | Accept |
| (11) | 1 | 11 | 11 | Reject | Accept |
| (12) | 1 | 12 | 12 | Accept | Accept |
| (12,4) | 1 | √160 | 13 | Accept | Accept |

For (10,4) take y = (465/512)z. The squared error is (64061/65536)η², below E². The actual relative error 47/465 exceeds 1/10. The unpadded comparison accepts 11η ≤ 11η. The default compares 12η to 11η and refuses. The (11) and (12) cases illustrate a conservative refusal at equality and a genuine acceptance. In the (12,4) case even the default can pass with an inaccurate intermediate lower endpoint while the exact 11E inequality holds.

An ordinary-scale check isolates the effect of product rounding. Use z = (1), E = RN(1/11) = 3275345183542179 / 36028797018963968 and y = (1−E)z. Exact 11E equals 1 + 2⁻⁵⁵. Unpadded nearest rounding gives 1 and accepts. The relative error exceeds 1/10 by exactly 1/327534518354217890. The default rejects. Thus the disabled guard matters even for a correct normal-range norm diagnostic.

## Why the default comparison still works

**1. Normalize and sum the squares.** Lines 344–369 select m = max |zᵢ|. If m > 0 set e = floor(log₂ m). The two power-of-two factors scale m to [1,2) exactly. Each nonzero component scales exactly unless the downscaling rounds in the subnormal region. Then the scaled magnitude, both exact and computed, is at most the minimum normal. Its square rounds to zero and contributes zero to the lower sum. Any omitted upper contributions in this category sum to at most 64·2⁻²⁰⁴⁴. The largest scaled coordinate is exact and its square is at least one. Taking the successor of its rounded square alone adds slack of at least 2⁻⁵³, covering those omissions. The other exact scaled coordinates use predecessor and successor bounds on their rounded squares. The nonnegative sums use the exact TwoSum remainder (lines 130–150), adjusting toward the required side. All normalized partial sums stay below 512. For instance each term is below 5 and 64 upward additions introduce fewer than 64·2⁻⁴² extra units. Each nonempty final radicand is at least 1−u.

**2. Check the square-root corrections.** At lines 300–342 the Newton iteration normalizes a radicand to s in [1,4). Write T = √s and let β bound relative error in a current iterate. Initially (s+1)/(2T) lies between 1 and 5/4, so β₀ = 1/4 + 5u/4 suffices. For iterate T(1+δ), ideal Newton relative excess is δ²/[2(1+δ)]. Division contributes at most u/[2(1−β)] in relative units of T before the final rounded addition. Halving is exact. It follows that an admissible next bound is

    β′ = u + (1+u)(β²+u) / (2(1−β)).

The script rounds each bound upward to a 2⁻¹²⁸ lattice. After eight iterations β < 1.51u, hence absolute error is less than 3.02u in normalized coordinates. Each adjacent move across that neighborhood has spacing at least u. Testing the successor or predecessor of a rounded square always moves a candidate lying on the wrong side, and further steps move outward. The extra powers of two in those comparisons are exact within the stated radicand range. Four steps suffice. This argument concerns the normalized radicands in the norm routine.

**3. Restore the scale.** In lines 372–381 the first multiplication of the lower root is exact. Its exponent shift lies between −537 and 511. The final factor is another exact power of two. A finite result rounds only at the bottom of the format, with upward error bounded by η/2. Clamping to m is harmless since m ≤ ‖z‖₂. Thus the printed finite L satisfies

    L ≤ ‖z‖₂ + η/2.

The upper root uses upward multiplication at both stages. A separate extreme control with five components equal to 2¹⁰²³ causes the lower restoration to overflow to infinity. In that case the real norm is greater than the largest finite binary64 value. The reported lower endpoint itself is invalid in both the upward-underflow and positive-overflow examples.

**4. Obtain a full delivery budget.** Lines 1075–1092 upward-sum the pre-output terms. Each absolute difference between h and z is zero for equality or replaced by the successor of a rounded nonnegative difference. Its upper norm bounds ‖h−z‖₂ by steps 1–3. The code takes the larger of this charge and the supplied output charge, then outward-adds it to the pre-output budget. Nonfinite totals are rejected. Under the stated premise, the resulting E bounds ‖y−z‖₂.

**5. Compare at the true threshold.** For E > 0, lines 171–178 and 1111–1113 require finite A = nextUp(RN(11E)). If p = RN(11E), then 11E ≤ p + (nextUp(p)−p)/2. Every binary64 gap is at least η. Consequently A ≥ 11E + η/2. Acceptance gives

    11E + η/2 ≤ A ≤ L ≤ ‖z‖₂ + η/2.

If L overflowed, finite A is already smaller than the real norm. For E = 0 the implication also holds. Therefore 11E ≤ ‖z‖₂. The reverse triangle inequality gives ‖y‖₂ ≥ ‖z‖₂ − E ≥ 10E. For z = 0, lines 1098–1102 additionally demand zero total charge and an all-zero proof flag. The special comparison implements the exact rational threshold 1/10, independently of the binary representation of 0.1.

For the other positive binary64 tolerances τ < 1 with bit 4 enabled, lines 1115–1119 compare an upward product at least (1+τ)E + η/2 for E > 0 to a downward product at most τL. Since τη/2 ≤ η/2 the same compensation suffices. Infinite L maps to zero on this downward path. Clearing bit 3 can bypass the entire fast certificate at lines 1753–1755. Such ablations require separate status. The optional C2 skip threshold uses a provisional norm, whereas the final decision must still include the omission charge.

## Suggested repair and limits

Keep the padded final test. To correct the reusable lower endpoint independently, clamp a positive overflow to the largest finite number. For a small finite restored value at or below the minimum normal, reverse the final power-of-two scale and compare to the value just before that multiplication. If the reverse-scaled result is larger, move down one representable step. Then clamp to m. The script checks this proposal on its finite controls. This may lose tightness near exact Pythagorean norms. Re-evaluate delivery counts separately before adopting any change. All project sources remain untouched.
