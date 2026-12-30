# Project Lantern Wave 142.1 (Gate V72.1 Continuation): Q112 Overflow Repair, Experimental Patch Refutation, and Joint-Centroid Minimax Geometry

## 1. Executive Summary and Qualification Status

This Wave 142.1 continuation incorporates Astra's independent verification archive [Lantern_Independent_Checks.zip]([private-source]) (`18,017` B, SHA-256 `625dc08b94d78104b3507963d8f7eb2469998701cc86531e5c4275e5c15bb1da`) without restarting or modifying any frozen Wave 140, Wave 141, or Wave 142 source of record (`397_.hpp`, `402_` through `406_`, and `407_` through `412_` remain byte-exact on disk and in [Independent_Audit]([private-source])).

Real V72 qualification remains strictly **HOLD** until Cobalt / Neon independently integrates the repaired `U192` + `2,304`-bit Kulisch arithmetic path and Astra's constant-value and hot-cancelling-pair regressions into V72.1, and Codex Desktop + Codex CLI complete independent v1.2 receiver cross-replay. All theorems proved in this continuation are analytic mathematical and primal-dual certificates verified by exact rational (`fractions.Fraction`), arbitrary-precision decimal (`Decimal(75) == Decimal(120)`), linear programming (`highs`), and three-tier zero-libm C++23 checks (`-O0 == -O1 ASan+UBSan == -O3`); no Lean kernel proof is claimed because `lean` is not installed in this VM.

| Priority Track | Headline Finding in Wave 142.1 (`413_` through `418_`) | Verification Outcome |
| :--- | :--- | :--- |
| Archive & Source Verification | Verified `Lantern_Independent_Checks.zip` (`13/13` `SHA256SUMS`), [Lantern_532_Replay.zip]([private-source]) (`54/54` + `9/9`), [Lantern_532.pdf]([private-source]), and Auditor v1.1 [SHA-256 sidecar]([private-source]) + [detached receipt]([private-source]) (logging the 10 MB MCP download cap on the `30,839,501` B [Auditor v1.1 archive]([private-source]) per `SOURCES.txt` L2-3). | `100%` byte-exact match on `q112.json`, `credit.json`, and `heads.json` |
| Priority 1A: Router Reachability | Resolved Astra's open question: pure constant-`V` stays on Tier 0 (`FastPath`), **but** adding one hot cancelling pair (`V[0] = +2^65 e_0, V[1] = -2^65 e_0` at `T = 32,804, P = 256, hot = 36`) causes frozen [407_.hpp]([private-source]) `route_progressive_gate_v72` to enter Tier 1B normally and **falsely accept** `z0 = 1.121469e-5` vs exact `0.99993903` (`99.99888%` error). | Repaired `route_progressive_gate_v72_1` returns `0.99993903067044162` (`0.0` error) plus `quarantine_tier1b_hold` switch |
| Priority 1B: Challenge of `isolated_change` | **Refuted standalone `rem >= den - rem` as an incomplete replacement**: because `sum_lo` and `sum_hi` in `407_.hpp` are `U128` (`2^128 = 65,536 * 2^112`), **even with `isolated_change` applied**, Tier 1B wraps at `T >= 65,537` — triggering unsigned `U128` underflow in `den - rem` at `T = 65,537` and **falsely accepting `z0 = 47,911.655` (`4,791,065.5%` error) at `T = 65,538` and `z0 = 2.901613` (`190.16%` error) at `T = 100,000`**! | Closed via 5-part V72.1 repair (`U192` sums, Partition-of-Unity Gate, `u128_to_f64_up`, `2,304`-bit Kulisch, scale-free subnormal Box-03) |
| Priority 2: Joint-Centroid Geometry | Proved Astra's fixed-weight `Phi_joint*(w; r, delta, rho)` is globally exact over `R^D` (`11/4 = 2.75 < 3.0` on `w = (0,1,1,2), r = rho = 1, delta = 1/4`), mapped its 3-regime phase diagram unifying `Phi_1*` and `Phi_2*`, quantified discrete ternary conservatism (`2.0 < 2.75`), proved naive `Phi_joint*(w_hi)` is **unsound** on interval weights (`0.0` vs true `1.0`), and proved + implemented the exact `O(m log m)` interval-weight minimax solver. | `0` gap vs `300` fixed-weight LPs (`1.42e-14`), `200` interval LPs (`7.11e-15`), and `32 x 2^4` exhaustive corner checks |
| Cross-Crew Sections 2 & 3 | Explained the `530 -> 532` compatible-credit step geometrically on `(1, 8, 12, 0, +-16, 0, 0)` (`+1/5` phantom chord at `s = -4` vs `-15`), proved omitting Ising `2 u_1 . u_2` on non-orthogonal pages is unsound (`-28 <= 0` vs true `+44 > 0`), and formalized `evaluate_auditor_v12_monotone_head` preventing `FAIL -> HOLD` upgrades when deleting proof on contradictory `[1000, 1000]`. | `484 -> 530 -> 532` exact `Fraction` match; `38/60` `Decimal(75) == Decimal(120)` match |

## 2. Priority 1: Root-Cause Autopsy, Router Reachability, Refutation of Standalone Patch, and Five-Part V72.1 Repair

### 2.1 Root Cause of the Frozen `407_.hpp` Q112 Overflow and End-to-End Router Witness

In frozen [407_.hpp]([private-source]) (`div_q112_ratio_floor_v72`, line 1023), the restoring shift-subtract divider holds `num_q112 = w_t_q112 <= 2^112` and `den_q112 = sum_s w_s_q112` in unsigned 128-bit `U128`. Whenever `T >= 32,769` equal-logit tokens occur (plus any positive tail), `den_q112 > 32,768 * 2^112 = 2^127` sets bit 127 of `den_q112`. Inside the 112-iteration loop (`b = 111 .. 0`), after 15 left shifts (`b = 97`), `rem` reaches `2^112 * 2^15 = 2^127 < den_q112`, so no subtraction fires; on the next iteration (`b = 96`), `rem <<= 1U` wraps `2^127 * 2 = 2^128 === 0 (mod 2^128)`! Every remaining iteration shifts zero, returning `quo = 0` and `exact_div = true`.

Because `w_lo_q = 0` and `w_hi_q = 0 + 0 = 0` on all `T - 1` equal tokens while only the suppressed token (`e^-1 < 1`) escapes the wrap (or shifts out before `b = 0`), the midpoint vector collapses to `(e^-1 / den) * e_0` (`1.122666e-5` at `T = 32,769` and `1.121469e-5` at `T = 32,804`) while the corrupted interval radius `b_weight_hi = sum_t ((w_hi_q - w_lo_q)/2) * ||V_t||_2 / 2^112` collapses to `~4.06e-29`, tricking Box-03 certification into **falsely accepting** a `99.99888%` relative error! At `T = 65,536` equal tokens (`den_q112 = 65,536 * 2^112 = 2^128 === 0 mod 2^128`), `den_q112 == 0` hits the `den == 0` branch returning `z = 0`, which Box-03 declines (`bh == 0`).

Astra asked whether the normal progressive router (`route_progressive_gate_v72`) can reach this Tier-1B path. We proved **YES** with a concrete deterministic witness (`NC_W142_1_02` and `NC_W142_1_03` in `413_.hpp`):
1. On Astra's pure constant-`V` input (`V_t = e_0` for all `t`), Tier 0 (`FastPath`) certifies immediately (`status = 0, z0 = 0.99999999999942668`) because there is no catastrophic `V` cancellation.
2. Take `T = 32,804` (`128` full pages of `P = 256` plus `hot = 36` tail tokens), `Q = e_0`, `K_0 .. K_32802 = 0`, `K_32803 = -e_0`, and place **one hot cancelling pair** `V_0 = +2^65 e_0, V_1 = -2^65 e_0` with `V_2 .. V_32803 = e_0`. Exact attention cancels `V_0 + V_1 = 0` identically and equals `y_0* = (32,801 + e^-1) / (32,803 + e^-1) = 0.99993903067044162`.
3. In `route_progressive_gate_v72`, the `+-2^65` cancellation defeats Tier 0 (`FastPath`), the non-uniform final logit (`-1 != 0`) bypasses Tier 1A (`UniformBf16Exact`), and the router enters Tier 1B (`status = 2`), returning `ok = true, z0 = 1.1214685105610851e-05` (`99.99888%` error).
4. Setting `quarantine_tier1b_hold = true` in `413_.hpp` cleanly intercepts Tier-1B entry with `CertStatusV72_1::kQuarantinedTier1BHold` (`ok = false`), giving Cobalt / Neon an immediate zero-authority safety latch while V72.1 qualification is on `HOLD`.

### 2.2 Four-Axis Challenge and Decisive Refutation of Standalone `isolated_change`

We challenged Astra's 1-line experimental divider patch (`if (rem >= den_q112 - rem) { rem -= den_q112 - rem; ... } else { rem += rem; }`) separately across all four required axes:

1. **Sum Range (`U128` Denominator Wrap at `T >= 65,537` — Fatal Failure of Standalone Patch)**:
   - Even if `div_q112_ratio_floor_v72` avoids `2 * rem` overflow when `0 <= rem < den < 2^128`, `sum_lo` and `sum_hi` in `407_.hpp` are `U128` accumulators (`max = 2^128 - 1 < 65,536 * 2^112`)!
   - At `T = 65,537` (`65,536` tokens with logit `0` and `1` token with logit `-1`), true `sum_hi = (65,536 + e^-1) * 2^112` wraps modulo `2^128` to `e^-1 * 2^112 < 2^112 = num_q112`! Inside `isolated_change` (if called without a `num > den` rejection, or on any token where `rem` exceeds wrapped `den`), `den_q112 - rem` **underflows unsigned `U128`**!
   - Worse still, at `T = 65,538` (`65,537` tokens with logit `0` and `1` token with logit `-1`, exact `y_0* = 1.0`), wrapped `sum_lo` and `sum_hi` equal `(1 + e^-1) * 2^112 > num_q112 = 2^112`! Now `0 < num_q112 < den_q112 < 2^128` holds on **every** token, so `isolated_change` executes with zero arithmetic overflow inside the divider and assigns weight `1 / (1 + e^-1) = 0.7310585786` to each of the `65,537` tokens! Summing over `65,538` constant-`V` tokens produces **`z0 = 47,911.655009096001`** with tiny interval radius `b_weight_hi = 4.67e-20`, causing Box-03 to **falsely accept a `4,791,065.5%` relative error** (`NC_W142_1_04`)!
   - The exact same silent false acceptance recurs across every `2^16`-token periodic window: at `T = 100,000` (`100K` context), `sum` wraps to `(34,463 + e^-1) * 2^112` and `isolated_change` **falsely accepts `z0 = 2.9016133370730417`** (`190.16%` error, `b_weight_hi = 1.73e-28`)!
2. **Preconditions (`den == 0` and `num > den`)**:
   - Frozen `div_q112_ratio_floor_v72` returned `(0, exact_div = true)` on `den == 0` and clamped `(2^112, num == den)` on `num > den`. Returning `exact_div = true` on `den == 0` or clamping `num > den` silently fabricates a zero-width weight interval instead of failing closed. In `413_.hpp`, `div_q112_u192_floor_and_ceil_v72_1` returns `bool` and **fails closed (`false`)** whenever `den == 0` or `num > den` (`NC_W142_1_05`).
3. **Quotient Ceiling (`floor + 1` Overflow Hazard)**:
   - Computing upper Q112 weight via `quo_floor + (exact ? 0 : 1)` satisfies `quo_ceil <= 2^112` if and only if `num <= den` (since `num < den` implies `floor(num * 2^112 / den) <= 2^112 - 1`, so `+1 <= 2^112`, verified on `num = 2^112, den = 2^112 + 1` in `NC_W142_1_07`). Without strict `num <= den` enforcement and a runtime Partition-of-Unity check, corrupted weights violate simplex normalization without tripping any alarm.
4. **Interval Rounding & Secondary Audit Bugs Discovered by Carbon**:
   - **RNE Downward Rounding in `static_cast<double>(U128)`**: Converting `dw_q = w_hi_q - w_lo_q` via `static_cast<double>(dw_q)` uses IEEE-754 round-to-nearest-even, which rounds **downward** on `2^53 + 1` (`9007199254740993 -> 9007199254740992.0`) and `2^100 + 1`! We replaced it with bit-exact outward `u128_to_f64_up_v72_1` (`NC_W142_1_08`).
   - **Non-Dyadic `logit_scale` Pre-Kulisch Rounding**: Even though `q_j * k_j` is exact in binary64 for BF16/FP32 inputs, multiplying the exact dot product by a non-dyadic `logit_scale` (such as `1 / sqrt(32)`) incurs `0.5` ULP of binary64 rounding before `exp(-d)`. Repaired Tier 1B widens each token's `[l_lo, l_hi]` by `1` ULP (`nextafter_up / nextafter_down`) whenever `logit_scale` is non-dyadic (`NC_W142_1_09`).
   - **Owning `411_.md`'s Kulisch Span Overstatement (`NW = 24 -> NW = 36`) & Subnormal Box-03 Underflow**: In `407_.hpp`, `NW = 24` words with `kFracBits = 1216` covered `24 * 64 - 1216 - 1 = +319` integer bits (`~2^207` after `Q112`), **not** full binary64 `+1023` as overstated in `411_.md` prose! Furthermore, `rc_hi * rc_hi` in `certify_returned_vector_v72` underflowed to `0.0` when `|z_j| < 2^-537` (`DBL_TRUE_MIN = 2^-1074`). In `413_.hpp`, we widened the superaccumulator to `NW = 36` words (`2,304` bits, exact exponent span `[-1216, +1087]`, `18 KiB/head`) and added `certify_returned_vector_scale_free_v72_1` (rescaling subnormal inputs `< 2^-400` by exact `2^+600`), certifying `[+2^900, 4 * 2^-1074, -2^900]` cleanly down to `DBL_TRUE_MIN` (`NC_W142_1_10` and `NC_W142_1_11`)!

### 2.3 Five-Part Repaired V72.1 Specification (`413_.hpp`)

1. **`U192V72_1` (`192`-bit) Checked Denominator Accumulators**: Accumulates `sum_lo` and `sum_hi` across up to `2^80` tokens without overflow (`T = 10^9` uses `< 2^142 << 2^192`), failing closed on carry out of bit 191 (`NC_W142_1_06`).
2. **Overflow-Free `div_q112_u192_floor_and_ceil_v72_1`**: Shifts `U192` remainder `rem` across 112 fractional bits with maximum intermediate value `< 2 * den <= 2^193` using explicit `carry` tracking (`carry > 0 || rem >= den`), failing closed on `den == 0` or `num > den`.
3. **Runtime Partition-of-Unity Invariant Gate**: Verifies `sum_{t=0}^{T-1} w_lo_q[t] <= 2^112 <= sum_{t=0}^{T-1} w_hi_q[t]` in `U192` on every Tier-1B invocation (`NC_W142_1_12`); any future divider or `exp` defect that breaks simplex normalization is immediately rejected.
4. **Outward `u128_to_f64_up_v72_1` + Non-Dyadic `logit_scale` ULP Widening**: Guarantees rigorous directed outward interval propagation from logits through `b_weight_hi`.
5. **`2,304`-Bit (`36`-Word) Kulisch Superaccumulator + Scale-Free Subnormal Box-03**: Covers the entire IEEE-754 binary64 finite exponent range (`[-1074, +1023]`) with zero overflow and zero subnormal `rc_hi^2` underflow.

## 3. Priority 2: Joint-Centroid Minimax Proof, Phase Diagram, and Interval-Weight Extension

### 3.1 Exact Minimax Proof and Three-Regime Phase Diagram for Fixed Weights

Consider `m` page rows `d_1, ..., d_m` in `R^D` with nonnegative weights `w_1 >= w_2 >= ... >= w_m >= 0`, row radius `||d_i||_2 <= r`, centroid bound `||mu||_2 <= delta` (`mu = (1/m) sum_{i=1}^m d_i`), and centroid-deviation radius `||d_i - mu||_2 <= rho`.

**Theorem 1 (Exact Fixed-Weight Joint-Centroid Envelope)**:
Over any dimension `D >= 1`, the supremum `sup_{d_1, ..., d_m in R^D} ||sum_{i=1}^m w_i d_i||_2` subject to `||d_i||_2 <= r`, `||mu||_2 <= delta`, and `||d_i - mu||_2 <= rho` equals the 1-D colinear slice value at `t* = min(delta, r)`:
- Let `a = min(r, t* + rho)` and `b = max(-r, t* - rho)`. Since `t* <= r` and `rho >= 0`, `b <= t* <= a` is always non-empty.
- Let `S = sum_{i=1}^m w_i`, `P_k = sum_{i=1}^k w_i`, and fractional capacity `C = m * (t* - b) / (a - b)` (when `a > b`), with `k = floor(C)` and `theta = C - k in [0, 1)`. Then:
  `Phi_joint*(w; r, delta, rho) = b * S + (a - b) * (P_k + theta * w_{k+1})` (with `w_{m+1} := 0`).

**Proof Sketch (Rotational Reduction + Slice Monotonicity)**:
By Cauchy-Schwarz (`||sum w_i d_i||_2 = max_{||u||_2 = 1} sum w_i <u, d_i>`), projecting onto any unit vector `u` sets `x_i = <u, d_i> in R` and `t = <u, mu> = (1/m) sum x_i` satisfying `|t| <= min(delta, r)`, `|x_i| <= r`, and `|x_i - t| <= rho`; conversely, `d_i = x_i u` is feasible in `R^D` for every `D >= 1`, so the `R^D` supremum equals the 1-D LP maximum. For fixed `t in [-t*, t*]`, `x_i in [b(t), a(t)] = [max(-r, t - rho), min(r, t + rho)]` with `sum x_i = m * t` is a continuous bounded-knapsack LP whose greedy optimum assigns `a(t)` to the top `floor(C(t))` weights, the residual to `w_{k+1}`, and `b(t)` to the rest. Because `a(t)` and `b(t)` have slopes in `{0, 1}` while `t` has slope `1`, for any `t_1 < t_2 <= t*` and any feasible `x^(1)` at `t_1`, pushing each coordinate upward toward `a(t_2)` by enough total mass `m * (t_2 - t_1) <= sum_i (a(t_2) - x_i^(1))` yields a feasible `x^(2)` at `t_2` with **`x_i^(2) >= x_i^(1)` coordinatewise** (**Coordinatewise Slice-Majorization Lemma**). Since `w_i >= 0`, the slice maximum is nondecreasing in `t` and attains its global maximum at `t* = min(delta, r)`.

On Astra's benchmark `r = 1, delta = 1/4, rho = 1, w = (0, 1, 1, 2)` (`m = 4`):
- `Phi_1* = 3` and `Phi_2* = 3`, whereas `t* = 1/4, a = 1, b = -3/4, C = 4 * 1 / (7/4) = 16/7 = 2 + 2/7` gives `Phi_joint* = -3/4 * 4 + (7/4) * (2 + 1 + 2/7 * 1) = -3 + 23/4 = 11/4 = 2.75`, attained by `d* = (-3/4, 3/8, 3/8, 1)` (and extreme point `(-3/4, -1/4, 1, 1)`), certified by the one-line algebraic dual identity:
  `d_1 + d_2 + 2 d_3 = (d_0 + d_1 + d_2 + d_3) - d_0 + d_3 = 3 mu + (mu - d_0) + d_3 <= 3*(1/4) + 1 + 1 = 11/4`!

**Three-Regime Phase Diagram**:
1. **Regime I (`rho >= r + min(delta, r)`)**: `a = r, b = -r`, so `Phi_joint* === Phi_1*` (centroid-deviation constraint redundant).
2. **Regime II (`r >= delta + rho`)**: `t* = delta, a = delta + rho, b = delta - rho`, so `Phi_joint* === Phi_2*` (global radius redundant).
3. **Regime III (`max(r - delta, 0) < rho < r + min(delta, r)`)**: Both clamps active; `Phi_joint* < min(Phi_1*, Phi_2*)` strictly whenever `w` is non-constant (`63/300` random LP instances verified with `0` gap to `1.42e-14`).

### 3.2 Discrete-Row Conservatism and Exact Interval-Weight Minimax Extension

We resolved both open regimes noted in Section 4 of `Lantern_Independent_Checks`:

1. **Discrete Quantized Rows (Strict Conservatism)**:
   - When `d_i` lies on a discrete integer/ternary lattice `{-1, 0, +1}^4` under `r = 1, delta = 1/4, rho = 1, w = (0, 1, 1, 2)`, exhaustive enumeration (`NC_W142_1_17`) gives exact discrete maximum **`2.0`** (attained at `d = (0, 0, 0, 1)` with `mu = 1/4`), strictly below continuous `Phi_joint* = 2.75` because `(-3/4, 3/8, 3/8, 1)` is non-integral. Thus `Phi_joint*` is sound on discrete rows and conservative by `0.75` on `(0, 1, 1, 2)`.
2. **Interval Weights `0 <= w_lo_i <= w_i <= w_hi_i` (Naive Endpoint Unsoundness + Exact `O(m log m)` Solver)**:
   - **Trap Refutation (`NC_W142_1_18`)**: Evaluating `Phi_joint*(w_hi)` at the upper weight endpoints is **UNSOUND**! Take `m = 2, r = 1, delta = 0, rho = 1, w_1, w_2 in [0, 1]`. At `w_hi = (1, 1)`, `mu = 0` forces `d_1 + d_2 = 0`, so `Phi_joint*(1, 1) = 0.0`! Yet `w = (1, 0) in [0, 1]^2` with `d = (+1, -1)` (`mu = 0`) achieves **`w . d = 1.0 > 0.0`**! Why? Negative coordinates `x_i < 0` reduce `sum w_i x_i` when `w_i` increases!
   - **Theorem 2 (Interval-Weight Minimax at `t* = min(delta, r)`)**: Because our Coordinatewise Slice-Majorization Lemma satisfies `x^(2) >= x^(1)` coordinatewise and every `w_i >= 0`, for **every** `x^(1) in F(t_1)` there exists `x^(2) in F(t_2)` such that `max_{w in [w_lo, w_hi]} w . x^(2) >= max_{w in [w_lo, w_hi]} w . x^(1)`! Therefore `t* = min(delta, r)` **remains globally optimal for interval weights** (`0/200` interior-`t` wins across `200` random LPs, max gap `7.11e-15`), and at `x_i`, the optimal weight chooses `w_hi_i` when `x_i > 0` and `w_lo_i` when `x_i < 0`. Our outward solver `compute_joint_centroid_interval_weights_outward_v72_1` in `413_.hpp` solves this exact extreme-point assignment (`NC_W142_1_19`).

## 4. Cross-Crew Independent Audit Notes (Sections 2 and 3)

### 4.1 Section 3 (Codex CLI — `484 -> 530 -> 532` Compatible-Credit & Non-Orthogonal Limit)

1. **Geometric Chord Explanation of `(1, 8, 12, 0, +-16, 0, 0)`**:
   - On both rows `(1, 8, 12, 0, 16, 0, 0)` and `(1, 8, 12, 0, -16, 0, 0)` of `held.csv` (`b07d79cd...`), `const = -43`, and the four sign corners `(s(z), 2 y(z))` are `(-6, 64), (-4, -40), (4, 40), (6, -64)`.
   - Notice the non-monotone zig-zag: `s = -6` has `+64`, whereas `s = -4` has `-40` (`104` units lower), while `s = +4` has `+40`! The decoupled shift `H(b) - min_{s in S} (b - s)^2` draws an affine upper chord `2 b s + C(b)` over all four points (`optimal slope b* = -6/5`), which overestimates `2 y` at `s = -4` as **`+59.2` (`296/5`) instead of `-40`**, and then subtracts the distance credit `(b* - (-4))^2` at `s = -4`, yielding `-43 + 296/5 - 16 = +1/5 > 0` (`HOLD`)!
   - Compatible credit evaluates `2 y(z) - s(z)^2` on the **same** corner `z`, giving `max(64 - 36, -40 - 16, 40 - 16, -64 - 36) = 28` and `-43 + 28 = -15 <= 0` (`PASS`), taking `held.csv` from `484 -> 530 -> 532/532` (`NC_W142_1_20`).
2. **Non-Orthogonal Two-Page Limit for Codex CLI (`NC_W142_1_21`)**:
   - When two pages/axes are non-orthogonal (`u_1 . u_2 != 0`), `||z_1 u_1 + z_2 u_2||_2^2 = ||u_1||_2^2 + ||u_2||_2^2 + 2 z_1 z_2 (u_1 . u_2)` introduces a bilinear Ising term `2 z_1 z_2 (u_1 . u_2)`. On parallel 1-D vectors `v = (0, 0), u_1 = 6, u_2 = 6, D = 10, c = (0, 0)`, true worst-case signs `z_1 = z_2 = +1` give `12^2 - 10^2 = +44 > 0` (unsafe!), whereas omitting `2 z_1 z_2 (u_1 . u_2)` gives `6^2 + 6^2 - 10^2 = -28 <= 0` (unsound false acceptance!). For `k = 2` pages (`2^2 = 4` corners), Codex CLI must include `2 z_1 z_2 (u_1 . u_2)` directly inside the 4-corner enumeration (`O(1)` exact!).

### 4.2 Section 2 (Codex Desktop — Auditor v1.2 Monotone Evidence Lattice)

In `Auditor v1.1`, injecting a contradictory observer reference `[1000, 1000]` against `[0, 1]` yields `FAIL` when `proof` is present, **but** setting `proof = None` triggers `missing_proof` first and returns `HOLD` (`check_auditor.py` L48-60). Deleting evidence must never improve a verdict from `FAIL` to `HOLD`! In `413_.hpp` (`evaluate_auditor_v12_monotone_head`, `NC_W142_1_22`), we enforce a strict monotone lattice (`PASS < HOLD < FAIL` in rejection severity):
1. Check `ref_lo <= ref_hi` (well-formed reference interval) -> else `FAIL`.
2. Check `max(ref_lo, obs_lo) <= min(ref_hi, obs_hi)` (observer-reference consistency) -> else `FAIL`.
3. Only after Steps 1 and 2 pass, check `proof_present` -> if missing, `HOLD`; else evaluate numerical certificate (`PASS` / `FAIL`).

## 5. Strictly Separated Negative-Control Ledger and Verified File Manifest

| Control Epoch | Scope | Executed Count | Pass Count | Bitmask / Separation Status |
| :--- | :--- | ---: | ---: | :--- |
| **Fresh Wave 142.1 (`NC_W142_1_01..24`)** | Q112 wrap & router reachability (`01..03`), `isolated_change` refutation & 4-axis divider/sum/ceiling/outward-f64 checks (`04..09`), `2,304`-bit Kulisch + `DBL_TRUE_MIN` scale-free Box-03 + Partition-of-Unity (`10..12`), Joint-Centroid fixed/phase/discrete/interval (`13..19`), `530->532` + Ising + Auditor v1.2 + frozen W142 regression (`20..24`) | `24` | `24` | `0x0000000000FFFFFF` (Freshly executed in `-O0`, `-O1` ASan+UBSan, `-O3`) |
| **Prior Wave 142 (`NC_W142_01..36`)** | Re-executed separately via frozen `407_.hpp` (`run_fresh_w142_negative_controls_v72`) | `36` | `36` | `0x0000000FFFFFFFFF` (Strictly separated; never pooled into `24`) |
| **Historical Waves 139-141** | Re-executed separately via frozen `397_.hpp` and `402_.hpp` | `208` | `208` | Strictly separated historical baseline |

| Deliverable File | Bytes | SHA-256 Digest | Role |
| :--- | ---: | :--- | :--- |
| `413_w142_1_v72_1_repaired_u192_q112_divider_kulisch2304_and_joint_centroid_engine.hpp` | `70,195` | `7bef69b52f1c8a549dd02a56779729d3908d7a20c4d4b3813173f6173c83b8fa` | Zero-libm C++23 V72.1 header (`U192` + `div_q112_u192` + Partition-of-Unity + `2,304`-bit Kulisch + scale-free subnormal Box-03 + Joint-Centroid fixed/interval + Auditor v1.2 + `24/24` fresh controls) |
| `414_w142_1_v72_1_q112_repair_joint_centroid_and_astra_checks_cli_driver.cpp` | `5,078` | `f1cba5afe1109a5def376a7f73704c3196692fad8bd194bf6f861f62a40c5360` | Three-mode C++23 CLI driver (`--selftest`, `--astra-probe-v72-1`, `--joint-centroid-demo`) |
| `415_w142_1_v72_1_cleanroom_q112_u192_joint_centroid_and_532_verifier.py` | `34,496` | `b126c878b5fff10fb485bfd01c5af212cec73364d7899d0b786b30473172ff63` | Zero-assert cleanroom Python verifier (`-P -B == -P -B -O == cleanroom`) |
| `416_carbon_w142_1_v72_1_q112_repair_joint_centroid_and_independent_checks_receipt.json` | `12,096` | `a9a5dc3c31b69744b2dda9652e05e35587132d17e4822cbb6f6651d69971310a` | Deterministic JSON verification receipt |
| `417_START_HERE_WAVE142_1_V72_1_Q112_OVERFLOW_REPAIR_PATCH_CHALLENGE_AND_JOINT_CENTROID_REPORT.md` | Self | Recorded in `418_.zip/SHA256SUMS` | Wave 142.1 mathematical & adversarial verification report |
| `418_Lantern_W142_1_Carbon_V72_1_Repair_And_JointCentroid_Package.zip` | Self | Verified via cleanroom replay | Standalone checksummed replay kit (`397_.hpp`, `402_.hpp`, `407_.hpp`, `413_` through `417_`, `held.csv`, `returns.f32le`, `REPLAY_W142_1_V72_1.sh`, `SHA256SUMS`) |
