# Project Lantern v2.6 / v2.7 — Carbon Mathematical & Adversarial Controls + Lean 4.36 (`89 → 99` Flagships) Report

- **Operating State & Guardrails**: `Real V72 = HOLD`, `#426` paused, strictly single-core CPU verification (`taskset -c 0 nice -n 19`), zero GPU execution, zero SSH/network activity, read-only intake preserved untouched, zero bare Python `assert`s (`0` `ast.Assert` nodes, fail-closed `require_ok` everywhere), and strict separation between kernel-verified mathematical theorems, exact integer/rational CPU control replays, and unmeasured hardware throughput.

---

## 1. Part 1 — Carbon Mathematical & Adversarial Control Audit (`carbon_v26_controls/`)

- **Replay Command**:
  `taskset -c 0 nice -n 19 python3 -B /opt/lantern/scratch/v72_12_astra_v26_audit_and_v27_router_2026-12-28/carbon_v26_controls/carbon_v26_controls.py`
- **Receipt**: `carbon_v26_controls_receipt.json` (`9,713` B, SHA-256 `84e293b6ccc09a26f020a4cd89d2d6c47ce1fbfcad78113ad364cfb4ad8523bb`), `"status": "PASS"`

### 1.1 Power-Mean Transfer & `E_m` Schedule Audit (Exact Integer & Rational Arithmetic)
1. **Exhaustive `(z, m)` Ceiling Sweep (`10,240` pairs, `z ∈ 1..2048 × m ∈ {4, 8, 12, 14, 18}`)**:
   - Exact ceiling $\lceil \frac{2^{38}(m+2)z^{m+1}}{(m-2)\,512^{m+1}(m+1)!}\rceil$ equals `1` across the entire prefix up to `z = 5` (`m = 4`), `z = 107` (`m = 8`), `z = 372` (`m = 12`), `z = 557` (`m = 14`), and `z = 1003` (`m = 18`), and jumps to `2` (`≥ 2`) at every boundary successor `z = 6, 108, 373, 558, 1004`.
   - `kernel26.narrow(z)` matches the exact degree schedule (`{4: 5, 8: 102, 12: 265, 14: 185, 18: 1491}`) and exact integer ceiling across all `2,048` values of `z`, including confirming `kernel25.tail(z)`'s fixed-point multiplier `25441633801 >> 224` equals the exact integer ceiling on `1004..2048` (peaking at `776,418` at `z = 2048`).
2. **Exact Rational Rounding-Error & Geometric Tail Bounds**:
   - Degree-18 polynomial rounding sum: $\frac{1}{2}\sum_{j=0}^{18}\frac{4^j}{j!} = \frac{5333827852183}{195384939750} \approx 27.2990736 < 28$, margin `0.7009264 > 0.70`.
   - Infinite series `PROOF.md` term-12 + geometric-tail ($4/14$) upper bound on $e^4/2$: margin `28 - upper(e^4/2) = 0.7008533 > 0.70` (and `e^4 < 55`).
   - Geometric tail ratio for $|\theta| = |(k-h)q/512| \le 4$: verified $\frac{4}{j+1} \le \frac{4}{m+2} < 1$ and $\frac{1}{1 - 4/(m+2)} = \frac{m+2}{m-2}$ across `195` `(m, j)` pairs.
3. **Extreme Boundary Distributions & Missing-`A` Counterexamples (`p = 1..19`)**:
   - Verified both discrete Hölder $(\sum |b_k||k-h|^p)^{19} \le A^{19-p}(\sum |b_k||k-h|^{19})^p$ and transferred radius bound $\sum |b_k||k-h|^p \le A R^p$ across `6` boundary families (`slack_mass_near_2x`, `single_outlier_gt_R` where $\max |k-h| = 128 > R = 62$, `zero_displacement_R0`, `bimodal_boundary_128`, `sparse_heavy_tail`, `exact_A_no_slack`).
   - Preserved `2` negative controls when $A < \sum |b_k|$: minimal 1-point `w = [3], d = [1], A = 1, R = 2` ($3 \le 524288$ at $p = 19$ yet $3 > 2$ at $p = 1$) and 2-point `w = [1, 1], d = [2, 2], A = 1, R = 3` ($1048576 \le 1162261467$ at $p = 19$ yet $4 > 3$ at $p = 1$).

### 1.2 Factor Restoration `(1 - X)^e`, Anchor `X^h`, Bit-Width, & Compact Gate Controls
1. **Outward Restoration & `1,023`-Bit Ceiling**:
   - Verified fixed-sign Q128 ROM invariants ($1 - X < 0$ for $q \in 1..16$, $1 - X > 0$ for $q \in -16..-1$, $X^h > 0$ for all $h \in [-128, 128]$) and outward containment against `ref26.exp_bounds` (`768`-bit grid) across `1,792` `(1 - X)^e` cases (`e = 0..13`) and `32,896` `X^h` anchor cases (`h = -128..128`).
   - Maximum observed integer bit-width across worst-case `a = 30` shifted polynomials, Q128 products, and 4D squared gate accumulators: **`940` bits `≤ 1,023` bits**.
2. **Compact Gate (`compact`) vs. 32-Corner `ref26.certify` & Legacy `gate`**:
   - **Exact-zero & zero-spanning boxes (`10` controls)**: `[0, 0]^4` shortcut requires `D_lo > 0` (fail-closes to `((), False)` on `D_lo ≤ 0`); symmetric and strongly asymmetric nonzero $N$-boxes containing `0` (e.g., `[-1, 1000]`) never falsely accept `0` or nonzero words.
   - **Exact 10% boundary equality (`3` families + `3` 1-unit outside rejections)**: verified lower `10/11` boundary, upper `10/9` subnormal boundary, and 4D Pythagorean `(60, 80, 0, 0)` boundary equality.
   - **All-axis tiny-target exclusion & operational catch**:
     - Verified `tiny()` exclusion agrees with `ref26.impossible` on multi-axis tiny targets and verified the **1-unit sharp feasible boundary witness** `D_min = 11 * 2^126`, `N = (10, 0, 0, 0)` (`11 * 2^126 * U == 10 * D_min`, delivering `w = (1, 0, 0, 0)` with exact `1/10` error).
     - **Operational Conservatism Catch (`tiny_band_conservatism_catch`)**: in the subnormal band $\frac{1}{2} \cdot 2^{-133} < |y_{\text{mid},i}| < \frac{10}{11} \cdot 2^{-133}$ (witness: `D = 11 * 2^126, N = (9, 0, 0, 0)`), the target is mathematically BF16-impossible (`11 * 2^126 * 9 < 10 * D_min`, `ref26.impossible == True`), `compact()` proposes `w = (1, 0, 0, 0)` and soundly rejects (`ok == False`), while `kernel26.tiny(box, words)` conservatively returns `False` due to its `if w != 0: return False` early check. Impact: **100% sound** (zero false exclusions or false deliveries; requests in this narrow band fall through safely to `'hold'`).

### 1.3 Adversarial Controls for `f.mass`, `late18`, Nested-Box Rounding, & Zero Cancellation
1. **Explicit Legal 2,048-Row Stream Triggering `f.mass -> detail` (`q = 16`, raw SHA-256 `82f9674bf2c5d98c737cd61aea81e23807aab9f1b12a6c62998131e40c733798`)**:
   - Passes `seal25.validate`, FAILS `root` (`ok = False`), FAILS `mixed` (`ok = False`, because the retained root denominator interval `[D_lo, D_hi]` widens the corner residual past `1/10`), triggers `f.mass` across all `257` retained key counts to rebuild the tight Q128 denominator, and **SUCCEEDS at `detail`** (`reason = 'detail'`, `trace_ok = [False, False, True]`, `words = (39, 0, 0, 0)`, `1,788` credits, certified by `ref26.Ref(rows).check` with `upper = 0.024206 ≤ 0.10`). Also verified bit-identical `signed + mass == fine` across `257` active keys.
2. **Explicit Legal 2,048-Row Stream Where `root` Passes While Direct Q128 `detail` Fails (`q = 1`, raw SHA-256 `0308767aeab5030ac1c29579ef8918b227829671d2a10c7522a4d73638fc81c8`)**:
   - With `S_k = 20 (-1)^k C(13, k)` (`e = 13`), `root` preserves $(1 - X)^{13}$ symbolically and delivers `(32773, 0, 0, 0)` (`-5 * 2^-133`, `ref26` `upper = 0.004667 ≤ 0.10`), whereas direct Q128 `detail` sums key-by-key without $(1 - X)^{13}$ factorization, yielding zero-straddling `N_1 ∈ [-104720, 59100]` (`ok = False`).
3. **Explicit Legal 2,048-Row Stream Triggering `late18` Final Degree-18 Rescue (`q = 5`, raw SHA-256 `4aac3423c52140ddb01c1244762551c1f46b4438365c73a6e1a8dbbebf321e50`) + Nested-Box Paradox**:
   - **Legal Stream Witness**: `orders = (18, 8, 0, 0, 0)`; FAILS `root` (`m = 8`, `ok = False`), FAILS `mixed` (`ok = False`), runs `f.mass` and FAILS `detail` (`ok = False`), then **SUCCEEDS at `late18`** (`reason = 'late18'`, `trace_ok = [False, False, False, True]`, `words = (32779, 0, 0, 0)`, `ref26` `upper = 0.000569 ≤ 0.10`).
   - **Direct Motivation for Neon's v2.7 Causal Near-Miss Router**: on this exact near-miss witness, `late26` pays **`3,566` credits and `9` visits** (opening all `8` summary shards unnecessarily), whereas early degree-18 retry (`joint` / `adaptive`) pays **`1,065` credits and `1` visit** (saving all `8` shard reads and `2,501` credits!).
   - **Synthetic Nested-Box Midpoint-Shift Witness**: `box_inner = [(10*2^126, 10*2^126), (80,80), (50,60), (0,0), (0,0)] ⊂ box_outer = [(10*2^126, 10*2^126), (80,80), (49,60), (0,0), (0,0)]` proves that even when `box_detail ⊂ box_late18` strictly (zero $(1-X)^e$ advantage), asymmetric widening can shift the midpoint across a BF16 ties-to-even boundary (`5.50 -> 6` vs `5.45 -> 5`), making `compact(box_inner) == False` while `compact(box_outer) == True` (whereas for any *fixed* word `z`, subset containment always preserves `1/10` validity).
4. **Exact Cancellation to Zero vs. Tiny Nonzero Safety**:
   - Verified `0` false accepts across `root`, `mixed`, `detail`, and `late18` on cross-row exact-zero cancellation (`6` signed queries, both `late26` and `shared18`) and on $(1 - X)^{14}$ tiny nonzero cancellation at `q = 1` (`|y_1| ~ 2^-144 ≠ 0`, cleanly excluded as `'tiny'` in `late26` and `'hold'` in `shared18`, `ref26` `impossible = True`).

---

## 2. Part 2 — Constructive Lean 4.36 Formalization (`lean_v26_v27/`, `89 → 99` Flagships)

- **Toolchain**: `leanprover/lean4:v4.36.0` (`Init`-only, zero Mathlib, `-DwarningAsError=true`, `relaxedAutoImplicit = false`)
- **Build Command**:
  `export PATH="/home/research/.elan/toolchains/leanprover--lean4---v4.36.0/bin:$PATH" && cd /opt/lantern/scratch/v72_12_astra_v26_audit_and_v27_router_2026-12-28/lean_v26_v27 && taskset -c 0 nice -n 19 lake build Checks`
- **Prior Modules Integrity**: All `13` prior `LanternCore/*.lean` modules (`89` prior flagships) verified **100% byte-identical untouched**.
- **Headline Counts**:
  - **`99`** compiler-verified public flagship theorems across **`14`** `LanternCore` modules (`+10` new constructive flagships in `LanternCore/V26AdaptiveMoments.lean`)
  - **`93 / 99`** zero-`Classical.choice` flagships (`12 / 14` modules in `constructiveModules`, **`10 / 10` (`100%`) zero-`Classical.choice` in `LanternCore.V26AdaptiveMoments`**)
  - **`6 / 6`** JSON meta-audit gates `true` + `#hypothesis_scan` (`99` flagships verified) + **`4 / 4` `Checks.GateTests` PASS** + **`0 sorryAx`** + **`0` custom axioms**

### New Flagships in `LanternCore/V26AdaptiveMoments.lean` (`10` Theorems)

| # | Qualified Theorem Name | Core Verified Mathematical Property | Kernel Axioms |
|---:|---|---|---|
| 1 | `LanternV26AdaptiveMoments.discrete_holder_power_mean_transfer_19` | Constructive integer discrete Hölder & power-mean transfer over `ℕ` via moment log-convexity `M_{r+1}^2 ≤ M_r M_{r+2}` (`1 ≤ p ≤ 19`, `∑ w_k ≤ A`, `M_19 ≤ A R^19 → M_p^19 ≤ A^(19-p) M_19^p ∧ M_p ≤ A R^p`). | `[propext, Quot.sound]` |
| 2 | `LanternV26AdaptiveMoments.power_mean_slack_mass_and_missing_A_counterexample` | Zero-displacement slack padding `(A_slack - ∑ w_k, 0)` preserves `M_p` and power-mean transfer, plus explicit counterexample `[(3, 1)], A = 1 < 3, R = 2` (`3 ≤ 524288` at `p = 19`, `¬ (3 ≤ 2)` at `p = 1`). | `[propext, Quot.sound]` |
| 3 | `LanternV26AdaptiveMoments.v26_truncation_tail_and_schedule_thresholds_sound` | Constructive verification of `v26SelectDegree` (`5 → 4, 107 → 8, 372 → 12, 557 → 14`, plus `1003 → 18`): exact tail ceiling `≤ 1` (`E_m ≤ 29`) across all `z ≤ 557` and strict failure (`> 1`) at `z = 6, 108, 373, 558, 1004`. | `[propext, Quot.sound]` |
| 4 | `LanternV26AdaptiveMoments.v26_compact_relative_10pct_algebraic_equivalence` | Arbitrary-dimension exact `ℤ` identity `compactResSq - compactRhsSq = 99 * (100 * origErrSq128 - origSigSq)` and `↔` equivalence of `100 ∑ (N_i - 128 D z_i)^2 ≤ ∑ N_i^2` with `∑ (99 N_i - 12800 D z_i)^2 ≤ (1280 D)^2 ∑ z_i^2`. | `[propext, Quot.sound]` |
| 5 | `LanternV26AdaptiveMoments.v26_compact_gate_endpoint_convexity_sound` | Arbitrary-dimension joint-box convexity: for `0 < Dmin ≤ D ≤ Dmax` and `L_i ≤ N_i ≤ H_i`, passing `compactEndpointResSq ≤ compactRhsSq` at `Dmin` and `Dmax` certifies both compact and original `1/10` bounds at every interior `(D, N)`. | `[propext, Quot.sound]` |
| 6 | `LanternV26AdaptiveMoments.v26_zero_target_and_tiny_bf16_exclusion_sound` | Exact-zero soundness (`0 < D, N = 0 → z = 0`) + arbitrary-dimension BF16 `2^-133`-lattice exclusion via `(99A + 100B)^2 - 40000AB = (100B - 121A)(100B - 81A) > 0` whenever `11 * 2^126 * U < 10 * Dmin` and some axis excludes `0`. | `[propext, Quot.sound]` |
| 7 | `LanternV26AdaptiveMoments.v26_factor_restoration_and_anchor_shift_enclosure` | Fixed-sign 2-branch `v26Pair` (`1 - X ≥ 0` and `1 - X ≤ 0`), `e`-step `iteratedFactorRestore`, outward bit-shift `2^s`, and positive anchor `X^h` preserve interval ordering and exact cross-multiplied containment. | `[propext, Quot.sound]` |
| 8 | `LanternV26AdaptiveMoments.v26_hybrid_signed_refinement_box_sound` | Retaining wider `[D_lo, D_hi]` at scale `u * S_raw` while rescaling tighter `[N'_lo, N'_hi]` from `S_raw` by `u > 0` preserves common-scale containment and certifies true `100 ∑ (N_true_i - 128 D_true z_i)^2 ≤ ∑ N_true_i^2`. | `[propext, Quot.sound]` |
| 9 | `LanternV26AdaptiveMoments.v26_nonpositive_denominator_breaks_gate_witness` | Three-part trust-boundary witness for `Dmin ≤ 0`: false nonzero acceptance on `N = 0` at `D = 0`, interior pole `D = 0 ∈ [-1, 1]` despite passing endpoints `±1`, and squared-vs-Lorentz-cone sign loss at `D = -1 < 0`. | `[]` *(zero axioms)* |
| 10 | `LanternV26AdaptiveMoments.v27_causal_nearmiss_deg18_futility_sound` | Neon v2.7 causal router futility backbone: under inward degree-18 tightening bounds `Δ_D, Δ_i ≥ 0`, both per-proposal optimistic residual excess and proposal-independent width-gap excess guarantee no degree-18 retry can certify. | `[propext, Quot.sound]` |

---

## 3. Exact File Manifest & SHA-256 Digests

- `carbon_v26_controls/carbon_v26_controls.py` (`44,604` B): `9e85411363c1541657aa5a5db6703fbaf89965ed47804f7c7f6bc2b18917b35f`
- `carbon_v26_controls/carbon_v26_controls_receipt.json` (`9,713` B): `84e293b6ccc09a26f020a4cd89d2d6c47ce1fbfcad78113ad364cfb4ad8523bb`
- `lean_v26_v27/LanternCore/V26AdaptiveMoments.lean` (`107,214` B): `b928df02b51473eba346b5cb0f1c86091508b0d8815c2a3a9cfaa9a2d67eb2e3`
- `lean_v26_v27/LanternCore.lean` (`522` B): `441c0e976002b7ee2f084d1ad5b43b76b003da76002764671851e635152a10cd`
- `lean_v26_v27/Checks.lean` (`13,550` B): `b7519929962b53f3ea534e1403e5881834fe2a30d5824febc66e535d429cae44`
- `lean_v26_v27/Checks/TrustAudit.lean` (`7,098` B): `91635aa5e713a8b0cc868e7f8221c8b81b61fe8a796c4f37e87bea852fe52e7a`
- `lean_v26_v27/Checks/CorePath.lean` (`2,883` B): `cca2b15870e94305e9475e69a4156be534608f0c672b55f864ddbf109272b1b4`
- `lean_v26_v27/formal_checks_graph.json` (`40,847` B): `75ce0a2111b712f269573b485bbcfd1ccbe1c47272c37a4514f282d66f307f43`
- `lean_v26_v27/formal_checks_graph_v26_v27.json` (`40,847` B): `75ce0a2111b712f269573b485bbcfd1ccbe1c47272c37a4514f282d66f307f43`
