# Wave 142.1r4 Technical Report and Cobalt Palomar 6-Kernel Replay Handoff: Pure-Init Lean 4.36.0 Formalization of Coupled Trapezoid Inclusion, Convex-Chord Exact-Theta Dual, and Integer Apollonius Discriminant (Artifacts 444 to 448)

## 1. Executive Summary and Standing Guardrails

Wave 142.1r4 delivers the standalone Pure-Init Lean 4.36.0 formalization (`444_`) accompanying Wave 142.1r3's zero-`libm` C++23 Coupled Trapezoid and Apollonius certifier (`439_` through `443_`). All Wave 142.1r4 outputs occupy slots `444_` through `448_`, leaving prior artifacts `397_` through `443_`, paused issue `#426` (`0` files matching `426_*`), Cobalt's reserved Palomar promotion slot `438` (`0` files matching `438_*`), and Cobalt's Antigravity experiments completely untouched.

| Guardrail or Invariant | Verified Wave 142.1r4 State |
| :--- | :--- |
| Prior artifacts `397_` through `443_` and prior ZIPs untouched | `36/36` pinned local files SHA-256 verified read-only |
| Archived `407_.hpp` status | Permanently quarantined (`0` includes, `0` calls, `0` reruns) |
| Issue `#426` and prefix `426_*` | Paused and unused (`0` files matching `426_*`) |
| Cobalt Palomar 6-kernel promotion slot `438_*` | Reserved and unused (`0` files matching `438_*`) |
| Real V72 production qualification | `HOLD` (`QPU = false`; `clay_proof = 0`) |
| External observer custody | `UNRESOLVED` |
| NR09 epistemic status | `SOURCE_STATIC_AUDIT_ONLY_AWAITING_COBALT_LEAN436_KERNEL` |
| Local `lean` compiler executed on Carbon VM | `false` (`which lean elan lake` empty on CPU sandbox VM) |
| Palomar single-file budget (`<= 1,000` lines, `<= 100,000` bytes) | `914` lines, `91,408` bytes |
| Pure-Init theorem and `#print axioms` 1-to-1 parity | `36 / 36` interleaved 1-to-1, `57 / 57` defs/inductives preserved |
| Forbidden tokens, `import`s, and `structure` declarations | `0` (`0 / 17` Pure-Init bans, `0 / 15` Collimator bans, `0` `Expr::Proj` data structs) |
| Maximum raw numeric literal (`ZeroUnaryRecDepth <= 400`) | `160` |
| Live single-edit Collimator mutant kills | `15 / 15` killed (`100%`) |
| Zero-tolerance-subtraction integer and rational cross-oracle | `4,048 / 4,048` passed (`0` false certificates) |
| Three-mode cleanroom Python receipt parity | Byte-identical across `-P -B`, `-P -B -O`, and cleanroom `-I -P -B` |

## 2. Formal Mathematical Architecture of `444_.lean` (`namespace QForgeW142_1R4`)

To eliminate `Expr::Proj` data-projection type hazards in `nanoda_bin 0.4.33 + NdjsonProjTypeGuardV50` and avoid `Classical.choice` (`permitted_axioms = ["Quot.sound", "propext"]`), `444_.lean` uses zero `import` lines, zero `structure` declarations, zero `omega`/`decide`/`simp`/`native_decide` tactics, and represents signed integers (`SInt`) and Euclidean vectors (`List SInt`) constructively over `Nat`.

### 2.1 Section 1: Constructive `Nat`, `SInt`, Coordinatewise `VecEq`, and Arbitrary-Dimension Cauchy-Schwarz (`12` Theorems)

- **Ring, Order, Lattice, and Square Monotonicity (`nZero_cta` to `nSqMono_cta`)**: Proves additive/multiplicative cancellation, four-term additive and multiplicative shuffles `(a * b) * (c * d) = (a * c) * (b * d)`, recursive `natMin`/`natMax` lattice bounds, `(a + b)^2 = a^2 + b^2 + 2ab`, integer AM-GM `4ab <= (a + b)^2`, and square monotonicity `a <= b <-> a^2 <= b^2` and `a < b <-> a^2 < b^2`.
- **Subtraction-Free Signed Integer Algebra (`sEq_ops_cta` to `sAbs_sq_cta`)**: Represents signed integers as `SInt.mk p n` (`p - n`) with recursive cancellation magnitude `sAbs` (zero `Nat.sub`), proving `sEq` congruence, ring commutativity/associativity/distributivity of `sMul`, triangle inequality `sAbs (sAdd x y) <= sAbs x + sAbs y`, multiplicative homogeneity `sAbs (sMul x y) = sAbs x * sAbs y`, and exact square expansion `sEq (sFromNat (|x + y|^2)) (sAdd (sFromNat (|x|^2 + |y|^2)) (sScale 2 (sMul x y)))`.
- **Zero-Padded Arbitrary-Dimension Euclidean Vectors (`vec_ops_cta`, `vec_cs_tri_cta`)**: Defines zero-extending `vecAdd` alongside `vecGet : List SInt -> Nat -> SInt` (`[]` padded with `sZero`) and `VecEq u v := forall i, sEq (vecGet u i) (vecGet v i)`, proving norm invariance `VecEq u v -> vNormSq u = vNormSq v`, arbitrary-dimension Cauchy-Schwarz `(|<u, v>|)^2 <= ||u||_2^2 * ||v||_2^2` (inductively via `L <= R <-> L^2 <= R^2` and `4 U V <= (U + V)^2` without real square roots or subtraction), and the squared triangle envelope `||u||_2^2 <= w_u^2 -> ||v||_2^2 <= w_v^2 -> ||u + v||_2^2 <= (w_u + w_v)^2`.

### 2.2 Section 2 (Pillar I): Coupled Trapezoid Tube Inclusion `U_G^trap` (`8` Theorems)

- **Closed-Form Endpoint Slack Identity (`sPosSlack_nonneg_and_endpoint_identity_cta`)**: For any page `BucketPage.mk delta h w dVec` with `|delta| <= h`, `sPosSlack delta h := |h - delta|` satisfies `delta + sPosSlack = h` (`sEq`) and `VecEq (delta * dVec + sPosSlack * dVec) (h * dVec)` across all coordinates.
- **Arbitrary-Bucket, Arbitrary-Dimension Coupled Trapezoid Inclusion (`coupled_trapezoid_tube_inclusion_theorem_cta`)**: Splits on the sign of `s_g = sum_P delta_P` (reducing `s_g < 0` to `s_g >= 0` via `negateBucket` symmetry) to prove that for every valid page list `pages : List BucketPage` in any dimension `d` and any outward endpoint residual bound `||sum_P h_P d_P||_2^2 <= epsEnd^2`:
  `||sum_P delta_P d_P||_2^2 <= (min(R_g, epsEnd + (H_g - |s_g|) * M_g))^2`.
- **Multi-Group Total Drift, Strict Corner Exclusion, Monotonicity, and Sheet 2 Block 1 Resolution**:
  - `multigroup_coupled_trapezoid_total_drift_bound_cta`: Arbitrary-`G` total residual drift squared norm is bounded by `(sum_g rho_g(s_g))^2`.
  - `coupled_trapezoid_strictly_excludes_cartesian_corners_cta`: Whenever `epsEnd < R_g` (including exact centroid `epsEnd = 0 < R_g`), `rho_g(+-H_g) = epsEnd` and `rho_g(+-H_g)^2 < R_g^2`, strictly excluding the uncoupled Cartesian corners `(+-H_g, R_g)`.
  - `coupled_trapezoid_outward_parameter_monotonicity_cta`: Outward enlargement of `(R_g, epsEnd, M_g)` monotonically enlarges `trapRadius`.
  - `sheet2_block1_g1_coupled_trapezoid_resolution_cta`: Integer-cleared Sheet 2 Block 1 `G = 1` witness (`v = (3/8, 5/8)`, `mu = (1/2, 1/2)`, `h = (1/6, 1/6)`, `z = 1/2`) verifying `epsEnd = 0`, uncoupled Cartesian failure `1/7 > 1/10`, and Coupled Trapezoid `G = 1` certification `1/11 < 1/10`.

### 2.3 Section 3 (Pillar II): Pairwise-Gram Orthogonal Radius and Convex-Chord Exact-Theta Dual (`8` Theorems)

- **Arbitrary-`G` Pairwise-Gram Orthogonal Squared Radius Bound (`pairwise_gram_orthogonal_radius_bound_cta`)**: For any list of orthogonal-subspace group projections `OrthGroup.mk s_g H_g w_g v_g` (`|s_g| <= H_g`, `||v_g||_2^2 <= w_g^2`), proves the two-sided chain
  `||sum_g s_g v_g||_2^2 <= sum_g H_g^2 ||v_g||_2^2 + 2 * sum_{g < h} H_g H_h |<v_g, v_h>| <= (sum_g H_g w_g)^2`,
  paired with the strict `2 < 4` orthogonal 2-group witness (`pairwise_gram_strict_orthogonal_separation_cta`).
- **Breakpoint-Approximation-Free Barycentric Convex-Chord Exact-Theta Bound (`coupled_trapezoid_psi_barycentric_convexity_cta`, `multigroup_exact_theta_convex_chord_upper_bound_cta`)**: Formalizes the homogenized two-piece Coupled-Trapezoid (and Cartesian special-case) dual objective `psiHomog W T = max(H_g * |T * a_g - W * tau| + W * C_end, k_g * |T * a_g - W * tau| + W * C_R)` and proves that for **any** knot endpoints `t_L, t_R`, **any** nonnegative integer barycentric weights `(alpha, beta)`, and **any** outward-rounded endpoint evaluations `phiHomog 1 t_L <= phiLHi` and `phiHomog 1 t_R <= phiRHi`:
  `phiHomog (alpha + beta) (alpha * t_L + beta * t_R) <= alpha * phiLHi + beta * phiRHi`,
  with zero dependence on exact kink locations.
- **2D Stationary Chord-Plus-Circle Bound and Interior-Knot Separation (`stationary_chord_plus_circle_2d_cauchy_bound_cta`, `clamped_monotone_chord_endpoint_bound_cta`, `exact_theta_interior_knot_beats_global_secant_cta`)**: Proves `(|m * theta_1 + R_perp * theta_2|)^2 <= (|m|^2 + R_perp^2) * S^2` whenever `theta_1^2 + theta_2^2 <= S^2`, endpoint clamping `alpha * y_L + beta * y_R <= (alpha + beta) * max(y_L, y_R)`, and the exact Pythagorean `(9, 12, 15)` interior-knot `theta = 0` separation where Exact-Theta certifies `15 <= 20` while Sheet 2 Block 4's global secant fails at `12 + 9 = 21 > 20`.

### 2.4 Section 4 (Pillar III): Integer Apollonius Discriminant Identity, Scale Invariance, and Soundness (`8` Theorems)

- **General Rational `eps = p / q` Four-Term Completion-of-Square and `1/10` Vector Equivalence (`apollonius_four_term_scalar_completion_identity_cta`, `apollonius_vector_norm_identity_and_iff_cta`, `apollonius_one_tenth_100_99_10_iff_cta`)**: Under `kappa + p^2 = q^2`, proves for all vectors `N, z : List SInt` in arbitrary dimension `d`:
  `||kappa * N - q^2 * (D * z)||_2^2 + (kappa * p^2) * ||N||_2^2 = (kappa * q^2) * ||N - D * z||_2^2 + (p^2 * q^2) * ||D * z||_2^2`,
  yielding `q^2 ||N - D z||_2^2 <= p^2 ||N||_2^2 <-> ||kappa N - q^2 D z||_2^2 <= (p * q * D)^2 ||z||_2^2` when `0 < kappa`, and `100 ||N - D z||_2^2 <= ||N||_2^2 <-> ||99 N - 100 D z||_2^2 <= (10 D)^2 ||z||_2^2` at `p = 1, q = 10, kappa = 99`.
- **Square-Root-Free Discriminant Surd IFF, Outward Monotonicity, and Irrational-Norm Ball Soundness (`apollonius_discriminant_surd_iff_cta`, `apollonius_discriminant_outward_monotone_cta`, `apollonius_discriminant_general_ball_soundness_cta`)**: For `apolloniusDiscriminant X Y W := X + Y <= W /\ 4 * (X * Y) <= (W - (X + Y))^2`, proves:
  1. Exact surd-square equivalence `x + y <= w <-> apolloniusDiscriminant (x^2) (y^2) (w^2)`.
  2. Outward interval monotonicity under `X <= XHi`, `Y <= YHi`, `WLo <= W`.
  3. Direct square-root-free arbitrary-`d` ball soundness: even when `||kappa m - q^2 D z||_2` is irrational (`X` non-square), `apolloniusDiscriminant XHi YHi WLo` implies `(2 |<u, v>|)^2 <= 4 X Y <= (W - (X + Y))^2`, hence `2 |<u, v>| <= W - (X + Y)` in `Nat`, certifying `q^2 ||(m + f) - D z||_2^2 <= p^2 ||m + f||_2^2` for **every** perturbation `f` with `||f||_2^2 <= r^2`.
- **Dynamic `(F_D, F_v)` Scale Invariance, Pure-Ball `z* = 99/100` Rescue, and Exact Bucket Variance `J_P` (`apollonius_dynamic_bilinear_scale_invariance_cta`, `apollonius_pure_ball_z_star_rescue_and_bucket_variance_cta`)**: Proves `apolloniusDiscriminant ((s_D * s_v)^2 * X) ((s_D * s_v)^2 * Y) ((s_D * s_v)^2 * W) <-> apolloniusDiscriminant X Y W` for all `s_D > 0, s_v > 0` (matching `439_.hpp`'s `2^{F_D}` scaling on `D`, `2^{F_v}` on `z`, and `2^{F_D + F_v}` on `(m, r)`), proves pure-ball `z* = 99` certifies all `||f||_2^2 <= 10^2` at `m = (100, 0), D = 1` with zero slack where naive `z_0 = 100` strictly fails at `f = (-10, 0)`, and proves cancellation-free integer bucket variance nonnegativity `||sum_{i=1}^n v_i||_2^2 <= n * sum_{i=1}^n ||v_i||_2^2`.

## 3. Artifact Inventory and Pinned SHA-256 Digests (`444_` to `448_`)

| Slot | Filename | Size (Bytes) | Verified SHA-256 |
| :--- | :--- | ---: | :--- |
| `444_` | `444_Wave142_1R4_PureInit_Lean436_CoupledTrapezoidInclusion_ConvexChordExactThetaDual_PairwiseGramRadius_And_IntegerApolloniusDiscriminant_DraftV72_1R3.lean` | `91,408` | `3c1ba0adf1921b6706eefe0cc3e00e5bfb9cbd7112fdd5734a53b3903b6a7f4d` |
| `445_` | `445_Challenge_444_SourceAudit_Freeze.lock.json` (`chmod 0444`) | `6,431` | `726f7151718e79ed1acca240c5e1167359365abe7e61d176f55c59730272da18` |
| `446_` | `446_verify_w142_1r4_lean444_collimator_palomar_stubber_and_rational_oracle.py` | `41,195` | `2dbf7c2203cbece2bd3b9ee95b5a1aaca9b25e56c543829c8458138c987f9e70` |
| `447_` | `447_carbon_w142_1r4_lean444_coupled_trapezoid_exact_theta_and_apollonius_audit_receipt.json` | `5,321` | `1417253bce691ced3cb9163f1fa3a087c8bcb7ba2b8406f8b711255237f675ec` |
| `448_` | `448_START_HERE_WAVE142_1R4_PURE_INIT_LEAN436_COUPLED_TRAPEZOID_EXACT_THETA_AND_APOLLONIUS_FORMAL_REPORT.md` | `See SHA256SUMS` | `See package SHA256SUMS` |

### 3.1 Pinned `QForgeCertLib_CI` Derived Preflight Digests (Bundled under `palomar_preflight/`)

| Derived Palomar File | Size (Bytes) | Verified SHA-256 |
| :--- | ---: | :--- |
| `palomar_preflight/Solution.lean` (`#print axioms` stripped) | `89,084` | `dc700e5c21906feffdf1a47b02f9bb299ee3b839deb4f79cf133c36c355fe4ff` |
| `palomar_preflight/Challenge.lean` (`36` theorems stubbed, `57` items preserved) | `17,240` | `5b90681d599902d11e541b2b5acbe2b9df7111fe2033acdc72650527b5807271` |
| `palomar_preflight/Solution_neg_cheat_mutant.lean` (`sorry` in theorem 1) | `88,782` | `5dbf7a916d1b2b0f72e8fbc30d0f2afbd8eb088728ef6a45bffdd7dfaccce8db` |
| `palomar_preflight/comparator_default.json` | `1,899` | `7c5a7139cb9fa413b367a91594b17b8d613b218ea002a0851d2dab668e6f90a0` |
| `palomar_preflight/comparator_strict_zero_choice.json` (`["Quot.sound", "propext"]`) | `1,877` | `dbba14a8342c7a3899a4a57fe96d5310315152cca6c15992d2e73d48d16f0e74` |

## 4. Cobalt Air-Gapped Palomar 6-Kernel Promotion Checklist

Because no local `lean` binary is installed on Carbon's CPU sandbox VM, `444_.lean` remains honestly labeled `SOURCE_STATIC_AUDIT_ONLY_AWAITING_COBALT_LEAN436_KERNEL` until Cobalt runs the air-gapped Lean 4.36.0 + Palomar 6-kernel promotion pass on host-a or Antigravity:

1. **Verify Checksums and Unpack Read-Only**:
   ```text
   sha256sum -c SHA256SUMS
   python3 -P -B 446_verify_w142_1r4_lean444_collimator_palomar_stubber_and_rational_oracle.py
   ```
2. **Compile `444_.lean` Under Lean 4.36.0 (`bwrap --unshare-net`) and Check `#print axioms`**:
   Confirm every one of the `36` `#print axioms QForgeW142_1R4.<thm>` lines outputs either `'QForgeW142_1R4.<thm>' does not depend on any axioms` or a subset of `{propext, Quot.sound}` (`0` `Classical.choice`, `0` `sorryAx`).
3. **Run All 6 Mandatory Blocking Palomar Kernels via `qforge_lean436_palomar_ci.py`**:
   Execute with `palomar_preflight/comparator_strict_zero_choice.json` (`enable_nanoda: true`, `permitted_axioms: ["Quot.sound", "propext"]`) and confirm all 6 positive kernel verdicts plus negative cheat-mutant rejection:
   - `con-ron --verified`: `con-ron kernel accepts the solution`
   - `con-leche --verified`: `con-leche kernel accepts the solution`
   - `lean4lean --import`: `lean4lean kernel accepts the solution`
   - `leanchecker-paranoid`: `Lean paranoid kernel accepts the solution`
   - `lean_default`: `Lean default kernel accepts the solution`
   - `nanoda_bin 0.4.33 + NdjsonProjTypeGuardV50`: `nanoda kernel accepts the solution` (`0` projection type mismatches)
   - Negative control (`Solution_neg_cheat_mutant.lean`): rejected (`exit != 0`) across all kernels due to `sorryAx`.
