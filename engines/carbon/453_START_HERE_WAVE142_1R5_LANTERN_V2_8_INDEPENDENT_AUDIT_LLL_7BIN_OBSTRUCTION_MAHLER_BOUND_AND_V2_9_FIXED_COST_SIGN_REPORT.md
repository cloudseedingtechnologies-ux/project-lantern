# Wave 142.1r5 — Independent Audit of Project Lantern v2.8, Constructive 7-Bin LLL Same-Cell Obstruction, Hermite Type-II Zero-Gap Precision Theorem, and Carbon v2.9 Fixed-Cost Polynomial Sign Certifier

## 1. Executive Summary and Standing Guardrails

This Wave 142.1r5 technical report documents Carbon's independent mathematical review, cleanroom C++23 and Python 3 replication, adversarial red-teaming, and fixed-cost algorithmic advancement of Astra and the Constellation Crew's **Project Lantern v2.8 ("Resolving the last exponential cell")** research checkpoint.

All standing Project Lantern and QForge-Atlas-Live safety and blinding rules remain strictly in effect:

- **Real V72 Qualification**: Remains **HOLD** (the seven-bin dyadic slope model does not settle general flat attention or constant-time live inference).
- **Quarantine and Slot Reservations**: Archived `407_.hpp` remains **PERMANENTLY_QUARANTINED** (zero includes, zero baseline reruns); campaign `#426` remains **PAUSED** (zero `426_*` artifacts); slot `438_` remains **RESERVED** and unused for Cobalt's Palomar 6-kernel promotion receipt; external observer custody remains **UNRESOLVED**; `QPU = false`; `clay_proof = 0`.
- **Artifact Non-Interference and Blinding**: Slots `397_` through `448_`, all Astra Drive folders, and Cobalt's concurrent Antigravity runs remain 100% untouched. Unshared concurrent folders visible in recent Drive metadata were strictly left unopened to preserve experimental blinding.
- **Intake Transparency on Tool Size Cap**: Ten of the eleven files in `Lantern_v2_8_Symbolic_Cell_2026-12-27` (`00_START_Lantern_v2_8.md`, `Lantern_v2_8.pdf`, `Lantern_v2_8.tex`, `Lantern_v2_8_Equations.pdf`, `Lantern_v2_8_Equations.png`, `Lantern_v2_8_Equations.tex`, `Lantern_Equations_Large_Print.pdf`, `Lantern_Equations_Large_Print.tex`, `Lantern_v2_8_Results.csv`, and `Lantern_v2_8_Portable.zip.sha256` pinning `28d5a9b62f82896f57f367db64c2e6f476598bc02107e6ad179714a0dfdb87e1`) were downloaded and read in full, alongside the complete parent archive `Lantern_v2_7_Portable.zip` (`5,784,600` B, SHA-256 `10753de076d69693f6161f67d5f3b5f06c064d274c897f772d508d214e228679`, `68 / 68` internal `SHA256SUMS` entries verified). `Lantern_v2_8_Portable.zip` (`12,156,765` B) exceeded the `10,485,760` B (`10` MB) `drive:download_file_content` tool limit and was not directly downloaded; instead, all mathematical specifications from `Lantern_v2_8.tex` and `Lantern_v2_8_Equations.tex` were reconstructed from first principles and verified against `Lantern_v2_8_Results.csv` and all `8,806` parent ledger records.

### Headline Scientific Findings (`449_` through `453_`)

1. **Analytic Uniqueness and Exact Cleanroom Verification of Lantern v2.8**: We prove that the unimodular Farey optimality criteria `p / q < exp(t) < r / s`, `r * q - p * s = 1`, and `0 < q, s <= 2^160 < q + s` uniquely determine all four anchor records at `t in {1/4, 1/2, 3/4, 1}`. Our zero-`libm` C++23 and Python diagonal-Padé (`n = 40, 41`) compilers recover Astra's exact 50-digit Page 3 integers at `t = 1` character-for-character, verify all `315` settled dyadic floor/ceiling comparisons (`0 <= j <= 314`) and the exact first split at `j = 315`, confirm the `8,183`-byte `Atlas` ROM budget (`23 + 16 * 21 + 326 * 24 = 8,183 <= 8,192` B) and `46,862 <= 49,495` B total logical memory, verify the Page 7 sufficient-condition inequality `6400 > 5797` (`eta <= 1/10 - 2^-792`), and match `Lantern_v2_8_Results.csv` across all `8,882` replayed regression requests (`0` false accepts).
2. **Discovery 1 — Unseen Nonradial Interior High-Order Contacts (`0 / 48` in Both Frozen `v2.8` Policies -> `48 / 48` Feasible + `48 / 48` Certified Infeasible in Carbon `v2.9`)**: Answering Astra's Page 9 open challenge, we construct a `96`-request **Unseen Nonradial Interior High-Order Contact Panel** (`48` feasible, `48` infeasible, at most `727` legal tokens per request) spanning three families where the target `Y(x)` moves tangentially along the `10%` accuracy sphere (`J'(x_0) != 0`, velocity orthogonal to the radial axis) at interior contact points `x_0 in (1, e)`:
   - **Family A (`32` cases)**: Interior rational eighth-order contacts `P_Z(x) = 39600 * (q_0 * x - p_0)^8` (feasible) vs `-39600 * (q_0 * x - p_0)^8` (infeasible) at `p_0 / q_0 in {4/3, 3/2, 5/3, 7/4, 2, 9/4, 11/5, 12/5}`.
   - **Family B (`32` cases)**: Interior rational seventh-order sign-changing contacts `P_Z(x) = 39600 * (3 - x) * (q_0 * x - p_0)^7` where `P_Z(1) < 0` (`s_0 < 0`) and odd order `7` causes feasibility to flip across adjacent ticks straddling `p_0 / q_0`.
   - **Family C (`32` cases)**: **Irrational cubic algebraic** fourth-order nonradial contacts `P_Z(x) = 39600 * (1 + m) * A_cubic(x)^4` (`m in {+1, +2}` feasible; `m in {-2, -3}` shifted to `-1, -2` net curvature infeasible) constructed via 4D LLL on `(1, X, X^2, X^3)` at non-anchor interior ticks `t in {3/10, 11/20, 7/10, 17/20}` (`|X - x_0|^4 ~ 2^-992 << 2^-938`), where `A_cubic` is irreducible over `Q` and has **zero rational roots**.
   On this `96`-case unseen panel, `v2.7 Projective`, `v2.8 Symbolic Atlas`, and `v2.8 Experimental Polynomial` all score **`0 / 48` (`0.0%`)**, whereas **Carbon `v2.9` certifies `48 / 48` (`100.0%`) feasible requests, `0 / 48` false accepts, and proves `48 / 48` (`100.0%`) infeasible requests mathematically impossible (`CERTIFIED_INFEASIBLE`)**.
3. **Discovery 2 — Carbon `Lantern v2.9` Fixed-Cost Square-Free Localized Dyadic Möbius–Horner–Nearest-Word Certifier**: Without adding a single ROM byte (`7,680` B policy data), adaptive precision loop (`0` retries), or proof-lane bit beyond `v2.8` (`2,462` peak bits across all `8,980` requests, strictly below `v2.8`'s `2,549`-bit ceiling and `2,560`-bit hardware lane), `v2.9` extracts the primitive odd-multiplicity square-free core `G_odd(x)` of `P_Z(x)` over `Z[x]` via Yun's algorithm (`<= 12` primitive pseudo-remainder GCD steps). By **Lindemann–Weierstrass**, `X = exp(|T| / 2^149)` is transcendental for `T != 0`, so every nontrivial even-multiplicity factor `F_even(X)^2` is **strictly positive** (`F_even(X)^2 > 0`) and cancels from `sgn(P_Z(X))` with zero precision loss. Evaluating `G_odd` via localized `[a / 2^156, b / 2^156]` Möbius–Bernstein (`<= 2,521` bits) and directed `948`-bit interval Horner (`<= 2,535` bits), paired with `956`-bit midpoint nearest-word verification (`<= 2,232` bits), certifies `100%` of regression and unseen nonradial contacts while automatically upgrading **`2,566 / 2,566` non-LLL infeasible requests** from `HOLD` to **`CERTIFIED_INFEASIBLE`**.
4. **Discovery 3 — Constructive `12,826`-Token 7-Bin LLL Same-Cell Obstruction Pair at `T = 2^149` and Self-Contained Hermite Type-II Zero-Gap Precision Theorem**:
   - Using exact rational LLL in `Z^7` on `(1, e, e^2, e^3, e^4, e^5, e^6)`, we construct two explicit `12,826`-token legal 7-bin requests at `T = 2^149` (`X = e`) — `LLL_PLUS_FEASIBLE` and `LLL_MINUS_IMPOSSIBLE` — satisfying `11 * N_63(x) - 10 * D(x) = +- 11 * sum_{j=0}^6 a_j * x^j` with `max |a_j| < 2^213` and `2,048`-bit interval-certified residual **`0 < sum_{j=0}^6 a_j * e^j < 2^-1275`**. Both requests share `v2.8 Atlas`'s `2^-316` Padé cell and `v2.8 Experimental Polynomial`'s `S = 2^963` simplex cell, causing every fixed `<= 963`-bit policy (`v2.7`, `v2.8 Atlas`, `v2.8 Poly`, and `948`-bit `v2.9`) to return `HOLD`, while the exhaustive-precision referee separates them at grid exponent **`p = 3,072` bits**.
   - To answer whether the sufficient-condition gap can be closed altogether by a bounded symbolic procedure, we examine `v2.7`'s `FULL.md` termination proof (`|P(exp(u / A))| > 2^(-2^2009)`, requiring `p = 2^2010` bits) and prove a **self-contained elementary Hermite Type-II Simultaneous `(d + 1) x (d + 1)` Determinant Theorem** (`32 / 32` rational determinant systems machine-verified) that eliminates `FULL.md`'s coprimality multiplier `beta ~ 2^928`, cofactor blowup, and unreduced `gcd(u, 2^149)` factor — slashing the proven zero-gap worst-case precision from **`2^2010` bits** down to **`10,029` bits (`2^13.29`)** at `T = 1` (Page 8's tick) and **`131,074,493,786` bits (`2^36.93`)** at `T = 2^149` (`X = e`, Page 2's tick; `1,331` bits for 2-bin banks and `67,634` bits for degree-6 midpoint polynomials), a reduction of **more than 593 orders of magnitude**.

## 2. Cleanroom Verification Matrix Across `8,980` Requests

All `8,980` requests were verified with zero floating-point comparisons across cleanroom Python (`-P -B == -P -B -O == -I -P -B`, SHA-256 `ab65acf6fd66d54bd734287622dc3275480d9ac4b9d79ac0334dbecc8ff1fdfe`), and all `176` standalone challenge/contact cases (`pair_2`, `page8_contact_4`, `curve_72`, `unseen_nonradial_96`, `lll_7bin_obstruction_2`) were cross-checked line-for-line against zero-`libm` C++23 (`-O0 == -O1 ASan+UBSan == -O3` + 4-mode MXCSR `RN/RD/RU/RZ`, SHA-256 `e8bf893f3dff70d3f72af5028ec774d3374f0664f87b865ddd7f809fdbfbb017`).

| Cohort | Total `n` | Feasible | Infeasible | `v2.7` Feas | `v2.8 Atlas` Feas | `v2.8 Poly` Feas | Carbon `v2.9` Feas | Carbon `v2.9` Certified Infeasible | `v2.9` Peak Lane Bits (Cap `2,549`) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Historical Disputed Pair (`pair_2`) | 2 | 1 | 1 | 0 | 1 | 1 | **1** | **1 / 1** | 2,303 |
| Parent Main (`main_8036`) | 8,036 | 6,056 | 1,980 | 6,056 | 6,056 | 6,056 | **6,056** | **1,980 / 1,980** | 2,462 |
| Parent Rotated (`rotated_768`) | 768 | 256 | 512 | 256 | 256 | 256 | **256** | **512 / 512** | 2,029 |
| Page 8 Circular Contacts (`curve_72`) | 72 | 48 | 24 | 24 | 24 | 48 | **48** | **24 / 24** | 1,924 |
| Page 8 Eighth-Order (`page8_contact_4`) | 4 | 3 | 1 | 0 | 0 | 3 | **3** | **1 / 1** | 1,927 |
| **Unseen Nonradial Interior (`unseen_nonradial_96`)** | **96** | **48** | **48** | **0** | **0** | **0** | **48** | **48 / 48** | **2,061** |
| **7-Bin LLL Same-Cell Pair (`lll_7bin_obstruction_2`)** | **2** | **1** | **1** | **0** | **0** | **0** | **0 (HOLD)** | **0 / 1 (HOLD)** | **2,326** |
| **Combined Verified Total** | **8,980** | **6,413** | **2,567** | **6,336** | **6,337** | **6,364** | **6,412** | **2,566 / 2,567** | **2,462** |

### Breakdown of the `96`-Case Unseen Nonradial Interior Contact Panel

| Unseen Sub-Family | Requests | Feasible | `v2.7` | `v2.8 Atlas` | `v2.8 Poly` | Carbon `v2.9` Feas | Carbon `v2.9` Cert Infeas | Peak Bits |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `FamilyA_8th_Order_Interior_Rational` (`(q_0 x - p_0)^8`) | 32 | 16 | 0 | 0 | 0 | **16 / 16** | **16 / 16** | 1,957 |
| `FamilyB_7th_Order_SignChanging_Interior` (`(3 - x)(q_0 x - p_0)^7`) | 32 | 16 | 0 | 0 | 0 | **16 / 16** | **16 / 16** | 1,957 |
| `FamilyC_Irrational_Cubic_4th_Order` (`A_cubic(x)^4`, irreducible over `Q`) | 32 | 16 | 0 | 0 | 0 | **16 / 16** | **16 / 16** | 2,061 |

## 3. Why Both Frozen `v2.8` Policies Score `0 / 48` on Unseen Interior Nonradial Contacts — and How Carbon `v2.9` Solves Them at Fixed Cost

### Structural Diagnosis of `v2.8`

In `Lantern v2.8`, the Experimental Polynomial verifier accepts a candidate BF16 vector `Z` when either:

1. **Global `[1, 3]` Prefix Criterion (`min_{0 <= j <= 12} s_j >= 0`)**: Using `P_Z(1 + u) = sum_{j=0}^12 b_j u^j`, `s_j = sum_{i=0}^j 2^i b_i`, and `rho = (X - 1) / 2 in [0, 1)`, `P_Z(X) = (1 - rho) sum_{j=0}^11 s_j rho^j + s_12 rho^12`. This succeeded on Astra's Page 8 eighth-order contacts `W in {u^6, (3 - x) u^5}` solely because Page 8 placed the contact point at the **left boundary `x_0 = 1`** (`u = x - 1`), where `(x - 1)^8` has nonnegative prefixes on `[1, 3]`. At **any interior contact point** `x_0 in (1, 3)` — even for the globally positive quadratic `(x - 2)^2 = 1 - 2 u + u^2 >= 0` — the prefix vector gives `s_0 = 1`, **`s_1 = 1 + 2(-2) = -3 < 0`**, `s_2 = +1`, causing `min_j s_j >= 0` to fail unconditionally. For odd-order interior contacts like `(3 - x)(q_0 x - p_0)^7`, `s_0 = P_Z(1) < 0` fails at the very first entry.
2. **6D Off-Curve Simplex Criterion (`C_triangle >= 0`)**: Enclosing `S * (1, X, ..., X^6)` in the 6-simplex `conv({L} union {L + d e_i}_{i=1}^6)` (`d / S = 2^-938` for `0 < t <= 5/8` and `2^-931` for `5/8 < t <= 1`) relaxes the 1D Veronese moment curve `(1, X, ..., X^6)` into six off-curve directions where the indefinite `7 x 7` Gram matrix `G` has negative curvature (`-99 ||N||_2^2`). Whenever an interior nonradial tangential contact satisfies `P_Z(X) / ||H||^2 << d / S` (such as `(2^-148)^8 = 2^-1184 << 2^-938` in Family A, `(2^-148)^7 = 2^-1036 << 2^-938` in Family B, or `(2^-248)^4 = 2^-992 << 2^-938` in Family C), at least one off-curve simplex vertex `m + 2 d v_i + d^2 G_{ii}` drops strictly negative.

### Carbon `v2.9` Fixed-Cost Square-Free + Localized Dyadic Möbius–Horner–Nearest-Word Architecture

Carbon `v2.9` reuses `v2.8`'s exact `S = 2^963` weight generator (`L_0, ..., L_6`, zero extra ROM bytes) and executes a deterministic, retry-free four-stage pipeline inside the `2,560`-bit hardware proof lane (`< 2,549` magnitude bits enforced on every product):

1. **Yun Primitive Square-Free Odd-Multiplicity Reduction over `Z[x]` (`<= 12` Pseudo-Remainder Steps)**: Factor `c * P_Z(x) = F_even(x)^2 * (sigma * G_odd(x))` in `Z[x]`, where `G_odd(x)` is primitive and strictly square-free (`gcd(G_odd, G_odd') = 1`, `deg G_odd <= 12`, `||G_odd||_1 < 2^613` by Mignotte's factor inequality) and `sigma in {-1, +1}`. For `T != 0`, `X = exp(|T| / 2^149)` is transcendental by **Lindemann–Weierstrass (1882)**, so `F_even(X) != 0` and **`F_even(X)^2 > 0` holds strictly**. Consequently `sgn(P_Z(X)) = sigma * sgn(G_odd(X))` with zero numerical loss. Notice that Yun's algorithm operates purely by polynomial GCDs over `Z[x]` and strips **irrational algebraic** repeated factors like `A_cubic(x)^4` (Family C) just as easily as rational factors `(q_0 x - p_0)^8` (Family A) or even sub-factors `(q_0 x - p_0)^6` inside `(3 - x)(q_0 x - p_0)^7` (Family B).
2. **Localized `[a / 2^156, b / 2^156]` Dyadic Möbius–Bernstein Sign Check (`<= 2,521` Bits `< 2,549` Cap)**: Setting `a = floor(L_1 / 2^807)` and `b = floor((L_1 + 2^21) / 2^807) + 1`, we have `X in [a / 2^156, b / 2^156]` of width `<= 2^-155`. Expanding `(2^156 (1 + w))^d * sigma * G_odd((a + b w) / (2^156 (1 + w))) = sum_{k=0}^d B_k w^k` keeps every integer `|B_k| < 2^(625 + 12 * 158) = 2^2521 < 2^2549`. Once repeated tangential roots are stripped, `G_odd` is bounded well away from zero across `[a / 2^156, b / 2^156]`, so all `B_k` share a strict uniform sign.
3. **Directed `948`-Bit Interval Horner Evaluation (`<= 2,535` Bits `< 2,549` Cap)**: When `G_odd` has a simple sign-changing root within `2^-156` of `X` (as in Family B or Astra's Page 2 `200`-bit disputed pair), `v2.9` evaluates `sigma * G_odd` by directed outward fixed-point Horner on `[x_lo, x_hi]` at scale `S_G = 2^948` (`x_lo = floor(L_1 / 2^15)`, `x_hi = ceil((L_1 + 2^21) / 2^15)`). Every Horner product satisfies `|y * x_hi| < 2^2535 < 2^2549`, resolving simple roots down to `~ 2^-942` (improving `v2.8`'s sufficient-threshold slack by another `2^11 = 2,048x` to `eta <= 1/10 - 2^-803`, and `0` gap on pure even algebraic contacts).
4. **Automatic 64-Coordinate BF16 Midpoint Nearest-Word Impossibility Proof (`<= 2,232` Bits `< 2,549` Cap)**: Whenever `sigma * G_odd(X) < 0` is certified, `v2.9` evaluates the `<= 128` distinct-column degree-6 BF16 midpoint polynomials `M_{c, +-}(x) = +-((z_near + z_adj) D(x) - 2 N_c(x))` (`||M||_1 <= 2^295`) at scale `2^956` (settling exact `M == 0` ties symbolically by nearest-even parity). Because nearest rounding minimizes Euclidean error coordinatewise, certifying `M_{c, +-}(X) >= 0` across all coordinates proves `Z` is the global BF16 error minimizer, turning `P_Z(X) < 0` into a **general, bank-geometry-independent proof of mathematical impossibility (`CERTIFIED_INFEASIBLE`)**.

## 4. Constructive 7-Bin LLL Obstruction at `T = 2^149` and Hermite Type-II Zero-Gap Bounds

### Constructive `12,826`-Token 7-Bin LLL Same-Cell Pair (`LLL_PLUS_FEASIBLE` vs `LLL_MINUS_IMPOSSIBLE`)

While `v2.8 Atlas` resolves every 2-bin (`1, e`) threshold up to `314` fractional bits at `T = 2^149`, a 7-bin bank spans the **7-dimensional exponential lattice `(1, e, e^2, e^3, e^4, e^5, e^6)`**. Applying exact rational LLL in `Z^7` yields seven 213-bit integers `(a_0, ..., a_6)`:

- `a_0 = 8048106174130158653035580629729908057630882638670751234728494656`
- `a_1 = -6607574673277453531065591247294509162316072031246638978695228069`
- `a_2 = 8666374385007878640877888070665081082239581490791845836454521140`
- `a_3 = 2533403350888980644797368277814525562349533461600422797933756005`
- `a_4 = 5356367344136499821962208581755452959575226425216083631508877413`
- `a_5 = 7358732150489851857256036068015717008360641879672858840339724326`
- `a_6 = -3692320445191178279814725668945551083898776437506601687655931407`

Certified by `2,048`-bit directed Taylor arithmetic in both C++23 and Python, these integers satisfy **`0 < Delta := sum_{j=0}^6 a_j e^j < 2^-1275`**. Packing each `a_j` into 8-bit BF16 significand chunks with `11`-token neutral mass groups (`12,826` legal tokens total, less than `20%` of the `65,536`-token cap) yields `11 * N_63(x) - 10 * D(x) = +- 11 * sum_{j=0}^6 a_j x^j` at `T = 2^149`. For `+a_j` (`LLL_PLUS_FEASIBLE`), `Y_63(e) > 10 / 11` and `Z = (0, ..., 0, 1)` is strictly feasible; for `-a_j` (`LLL_MINUS_IMPOSSIBLE`), `0 < Y_63(e) < 10 / 11` so `1.1 * ||Y(e)||_2 < 1` and no BF16 vector can achieve `1/10` relative accuracy. Both requests propose `word63 = 1` and trigger `HOLD` across `v2.7`, `v2.8 Atlas`, `v2.8 Experimental Polynomial`, and `948`-bit `v2.9`, proving constructively that **no fixed precision below `1,275` bits can achieve zero holds across all legal 7-bin inputs**.

### Self-Contained Hermite Type-II Simultaneous Determinant Zero-Gap Theorem

In `v2.7`'s `ref/FULL.md`, termination of exhaustive precision doubling was proved via a single-polynomial Lindemann congruence giving `|P(exp(u / A))| > 2^(-2^2009)` (`p_max = 2^2010` bits). Three compounding factors caused that doubly exponential bound: (i) `u / A` was not reduced by `gcd(u, 2^149)`, keeping `A = 2^149` even at `T = 2^149` (`X = e`); (ii) bounding `prod_{k=0}^d |t - k| <= d^(d+1)` over `[0, d]` overestimated the true maximum `<= d! / 4` by nearly `10^6` per step at `d = 12`; and (iii) enforcing `gcd(n, beta) = 1` multiplied `n` by `beta = |c_0| A u d! ~ 2^928`.

Replacing the congruence trick by the `(d + 1) x (d + 1)` **Hermite Type-II system** `varphi_h(t) = (1 / (n - 1)!) prod_{k=0}^d (t - k)^(n - delta_{k,h})` (`h in {0, ..., d}`, `N = (d + 1) n - 1`) and `Phi_h(t) = sum_{m=0}^N z^(N - m) varphi_h^(m)(t)` at reduced `z = u_0 / A_0`:

1. **Pure `A_0^(d n)` Denominator**: Because `(t - j)` divides `varphi_h(t)` to order `n - delta_{j,h} >= n - 1`, every surviving derivative `varphi_h^(m)(j)` is an exact integer (`m! / (n - 1)! in Z`) and `N - m <= d n`. Thus **`Q_{h,j} := A_0^(d n) Phi_h(j) in Z`** with **zero `n!`, `(d!)^n`, or `lcm(1..d)^n` factors**.
2. **Exact Non-Vanishing Determinant (Zero Coprimality Multiplier)**: Because `deg_z Phi_h(h) = d n` while `deg_z Phi_h(j) = d n - 1` for `j != h`, and `Phi_h(0) exp(j z) - Phi_h(j) = R_{h,j}(z) = O(z^((d+1)n))`, `det_{0 <= h,j <= d}(Q_{h,j}) != 0` for every `z > 0` (`32 / 32` rational determinant systems machine-verified in `451_.py`). Hence for any nonzero `c = (c_0, ..., c_d) in Z^(d+1)`, at least one index `h*` satisfies **`|J_{h*}| = |sum_{j=0}^d c_j Q_{h*, j}| >= 1`** directly — with no `(d - 1)`-fold cofactor product and no coprimality constraint on `n`.
3. **Resulting Proven Zero-Gap Worst-Case Precision Bounds (`||P||_1 < 2^601`)**:

| Query Tick `T` (Reduced `u_0 / A_0`) | `FULL.md` Baseline | Hermite Type-II (`deg = 1`, 2-Bin) | Hermite Type-II (`deg = 6`, Midpoints) | Hermite Type-II (`deg = 12`, Full 7-Bin) |
|---|---:|---:|---:|---:|
| `T = 1` (`u_0 = 1, A_0 = 2^149`, Page 8 tick) | `2^2010` bits | **1,241 bits** (`n = 4`) | **5,288 bits** (`n = 5`) | **10,029 bits** (`n = 5`, `2^13.29`) |
| `T = 2^147` (`t = 1/4` anchor, `u_0 = 1, A_0 = 4`) | `2^2010` bits | **1,313 bits** (`n = 70`) | **33,304 bits** (`n = 377`) | **32,768,759,067 bits** (`2^34.93`) |
| `T = 2^148` (`t = 1/2` anchor, `u_0 = 1, A_0 = 2`) | `2^2010` bits | **1,325 bits** (`n = 78`) | **45,774 bits** (`n = 539`) | **65,537,337,307 bits** (`2^35.93`) |
| `T = 2^149` (`t = 1, X = e`, Page 2 tick) | `2^2010` bits | **1,331 bits** (`n = 87`) | **67,634 bits** (`n = 823`) | **131,074,493,786 bits** (`2^36.93`) |
| `T = 3 * 2^147` (`t = 3/4` anchor, `u_0 = 3, A_0 = 4`) | `2^2010` bits | **1,667 bits** (`n = 101`) | **38,447,073 bits** (`n = 267,949`) | **84,323,474,766,290,355 bits** (`2^56.23`) |

## 5. Deliverable Manifest and Reproducibility Commands

- `449_w142_1r5_v29_zero_libm_fixed_cost_squarefree_localized_mobius_horner_and_v28_verifier.hpp` — Zero-`libm` C++23 header (`0` `<cmath>`, `0` `<cfenv>`, `0` `<cassert>`, `0` `libm`, `0` GMP) implementing `LanternV28Atlas`, `LanternV28ExperimentalPoly`, `LanternV29FixedCostVerifier`, `16` malformed-input negative guards, and the `176`-case C++23 benchmark suite.
- `450_w142_1r5_v28_audit_nonradial_contacts_lll_7bin_cell_and_v29_cli_driver.cpp` — Zero-`libm` C++23 CLI and 4-mode MXCSR rounding-invariance driver (`--mxcsr-4mode`, `--dump-cases`).
- `451_w142_1r5_cleanroom_v28_replay_lll_7bin_witness_mahler_bound_and_v29_verifier.py` — Cleanroom Python 3 verifier (`-P -B == -P -B -O == -I -P -B`) executing the `8,980`-request campaign, `176`-case C++23 line-by-line parity check, and `32`-system Hermite Type-II determinant verification.
- `452_carbon_w142_1r5_lantern_v28_audit_and_v29_fixed_cost_sign_breakthrough_receipt.json` — Complete machine-verifiable JSON receipt with SHA-256 digests, compiler/interpreter/ELF audits, and cohort tables.
- `453_START_HERE_WAVE142_1R5_LANTERN_V2_8_INDEPENDENT_AUDIT_LLL_7BIN_OBSTRUCTION_MAHLER_BOUND_AND_V2_9_FIXED_COST_SIGN_REPORT.md` — This scientific report.
- `Lantern_W142_1R5_V2_8_Audit_And_V2_9_Fixed_Cost_Sign_Package.zip` — Checksummed archival package containing `449_` through `453_` and `SHA256SUMS`.

```bash
nice -n 19 taskset -c 0 g++ -std=c++23 -Wall -Wextra -Werror -O3 \
  450_w142_1r5_v28_audit_nonradial_contacts_lll_7bin_cell_and_v29_cli_driver.cpp -o w142_1r5_O3
nice -n 19 taskset -c 0 ./w142_1r5_O3 --mxcsr-4mode
nice -n 19 taskset -c 0 python3 -I -P -B \
  451_w142_1r5_cleanroom_v28_replay_lll_7bin_witness_mahler_bound_and_v29_verifier.py \
  --cpp-bin ./w142_1r5_O3
```
