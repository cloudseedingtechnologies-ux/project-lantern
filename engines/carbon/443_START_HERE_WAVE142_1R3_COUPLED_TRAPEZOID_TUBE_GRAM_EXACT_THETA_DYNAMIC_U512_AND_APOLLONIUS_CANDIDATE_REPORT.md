# Wave 142.1r3 Technical Report: Coupled Trapezoid Tube, Gram + Exact-Theta Dual, Dynamic U512 Apollonius Verifier, and Closed-Form Apollonius Candidate (Artifacts 439 to 443)

## 1. Executive Summary and Standing Guardrails

Wave 142.1r3 translates the manuscript audit of Sheet 1 and Sheet 2 (`C_{8,G}(z)`) into a standalone, zero-`libm` C++23 reference header (`439_`), a four-mode x86-64 MXCSR and three-tier compiler parity driver (`440_`), and an air-gapped, zero-tolerance-subtraction Python exact integer and rational referee (`441_`) with machine-verified receipt (`442_`). All new work is numbered strictly above Cobalt's reserved `438` Palomar promotion slot (`439_` through `443_`), leaving prior artifacts `397_` through `437_` completely untouched.

| Guardrail or Invariant | Verified Wave 142.1r3 State |
| :--- | :--- |
| Prior artifacts `397_` through `437_` untouched | `12/12` local Wave 142.1r2 pins SHA-256 verified read-only |
| Archived `407_.hpp` status | Permanently quarantined (`0` includes, `0` calls, `0` baseline reruns) |
| Issue `#426` and prefix `426_*` | Paused and completely unused (`0` files matching `426_*`) |
| Cobalt Palomar 6-kernel promotion slot `438_*` | Reserved and completely unused (`0` files matching `438_*`) |
| Real V72 production qualification | `HOLD` (CPU-only mathematical prototype; `QPU = false`; `clay_proof = 0`) |
| External observer custody | `UNRESOLVED` |
| CPU execution envelope | Single low-priority core (`nice -n 19 taskset -c 0`) |
| Forbidden math or runtime symbols | `0` `<cmath>`, `0` `<cfenv>`, `0` `<cassert>`, `0` `libm.so`, `0` GMP ELF symbols |
| C++23 three-tier binary parity | Byte-identical across `-O0`, `-O1 -fsanitize=address,undefined`, and `-O3` |
| x86-64 hardware rounding invariance | Bit-identical across all `4` MXCSR rounding modes (`RNE`, `RDN`, `RUP`, `RTZ`) |
| Fresh Wave 142.1r3 negative controls | `24/24` passed (`0x0000000000ffffff`), strictly separated from prior epochs |
| Exact rational referee false certificates | `0 / 1,147,268` exact continuous-polytope corners (`0` tolerance subtraction) |

## 2. Four Core Mathematical and Algorithmic Upgrades Over Sheet 1 and Sheet 2

### 2.1 Coupled Trapezoid Tube `U_G^trap` (Resolving Sheet 2 Block 1 at `G = 1`)

In Sheet 1, the uncoupled Cartesian tube `U_G` assigns each group `g` an independent scalar weight shift `s_g in [-H_g, +H_g]` alongside the full worst-case within-group drift ball `R_g = sum_{P in Gamma_g} h_P * ||v_bar_P - c_g||_2`. Because `s_g = sum_{P in Gamma_g} delta_P` can only reach `+-H_g` when all `delta_P` saturate with identical signs `+-h_P`, and because the `h_P`-weighted group centroid `c_g* = (1 / H_g) * sum_{P in Gamma_g} h_P * v_bar_P` satisfies `sum_{P in Gamma_g} h_P * (v_bar_P - c_g*) = 0` in exact arithmetic, the drift norm `||sum_{P in Gamma_g} delta_P * (v_bar_P - c_g)||_2` must collapse at the scalar weight endpoints `s_g = +-H_g`.

In finite IEEE-754 binary64 arithmetic, the rounded centroid `c_tilde_g` has a tiny nonzero endpoint residual. `439_.hpp` encloses this residual outward via directed software interval arithmetic:

```text
eps_{g,end} = || sum_{P in Gamma_g} h_P * (v_bar_P - c_tilde_g) ||_2  (rounded UP)
M_g         = max_{P in Gamma_g} || v_bar_P - c_tilde_g ||_2          (rounded UP)
R_g         = sum_{P in Gamma_g} h_P * || v_bar_P - c_tilde_g ||_2    (rounded UP)
rho_g(s_g)  = min( R_g,  eps_{g,end} + (H_g - |s_g|) * M_g )
```

Every true `delta_P in [-h_P, +h_P]` satisfies `||sum_{P in Gamma_g} delta_P * (v_bar_P - c_tilde_g)||_2 <= rho_g(s_g)` by writing `delta_P = +-h_P - u_P` with `u_P >= 0` and `sum_P u_P = H_g - |s_g|`. Because `(s_g, rho_g(s_g))` is the intersection of `[-H_g, +H_g] x [0, R_g]` with two linear half-planes, its upper envelope has at most `4` trapezoid corners `(+-H_g, eps_{g,end})` and `(+-k_g, R_g)` where `k_g = max(0, H_g - (R_g - eps_{g,end}) / M_g)` is rounded upward so the plateau `[-k_g, +k_g]` only expands outward.

On Sheet 2 Block 1's witness (`G = 1`, `v = (3/8, 5/8)`, `mu = (1/2, 1/2)`, `h = (1/6, 1/6)`, `z = 1/2`), uncoupled Cartesian `C_{8,1}` fails for every `c in R` with exact worst-case ratio `1/7 > 1/10`, whereas `U_1^trap` certifies `z = 1/2` directly at `G = 1` with exact worst-case ratio `1/11 < 1/10` in both exact Dynamic-`U512` vertex mode and `O(d)` polynomial dual mode.

### 2.2 Outward-Sound `O(Gd + G^2)` Pairwise-Gram and Exact-Theta Dual

Sheet 2 Block 4's polynomial sufficient condition `K_secant <= tau * D_bar` suffers from two simultaneous relaxations:
1. It bounds the orthogonal projection via the scalar triangle sum `R_perp^tri = ||P_perp A||_2 + sum_g H_g * ||P_perp a_g||_2`, ignoring near-orthogonality across distinct groups in `R^{d-1}`.
2. It replaces the convex 1D function `phi(theta)` on `[-1, 1]` by a single global chord between `theta = -1` and `theta = +1`, which severely overestimates `phi(0)` where `sqrt(1 - theta^2) * R_perp` peaks (demonstrated cleanly in `NC_W142_1R3_17`, where `K_secant = 11.464 > 9.20` fails at `G = 1` while Exact-Theta certifies `8.922 <= 9.20`).

`439_.hpp` eliminates both losses in `O(Gd + G^2)` arithmetic:
- **Pairwise-Gram Orthogonal Radius**: `R_perp^Gram = ||P_perp A||_2 + sqrt( sum_g H_g^2 * ||P_perp a_g||_2^2 + 2 * sum_{g < h} H_g * H_h * |<P_perp a_g, P_perp a_h>| )`, evaluated outward in directed `FP64`.
- **Breakpoint-Approximation-Free Convex Secant Envelope on `[-1, 1]`**: For Coupled Trapezoid `U_G^trap`, each group's exact 1D dual contribution is the convex two-piece maximum `psi_g(theta) = max( H_g * |theta * u^T a_g - tau| + 99 * eps_{g,end},  k_g * |theta * u^T a_g - tau| + 99 * R_g )`. Because `phi(theta)` is globally convex on `[-1, 1]`, on **any** sorted knot partition `-1 = t_0 < t_1 < ... < t_M = +1` (seeded with the candidate kinks `tau / u^T a_g` and `(tau +- 99 * M_g) / u^T a_g` plus `-0.1` and a 17-point mesh), the piecewise-linear chord connecting `(t_k, phi_hi(t_k))` and `(t_{k+1}, phi_hi(t_{k+1}))` is provably an upper bound on `phi(theta)` for every real `theta in [t_k, t_{k+1}]`, even when floating-point division shifts the estimated kink location. Maximizing each linear chord plus concave `R_perp^Gram * sqrt(1 - theta^2)` in closed form via clamped stationary point `theta*_k = clamp(m_k / sqrt(m_k^2 + (R_perp^Gram)^2), t_k, t_{k+1})` gives a 100% outward-sound `O(Gd + G^2)` verifier that scales cleanly to `G = 32` (`NC_W142_1R3_24`).

### 2.3 Scale-Covariant Dynamic `(F_D, F_v)` Branchless `U512 x U512 -> U1024` Verifier

Static fixed-point scaling (`Q = 2^112`) fails at both ends of the IEEE-754 binary64 exponent range: deep subnormals (`||z|| ~ 88 * 2^-1074`, as in `LanternInputs` fixture `#99`) underflow `2^112 * z` to zero, while wide normals (`||m|| ~ 2^+600`) overflow static 256-bit or 940-bit buffers.

Because the rational Apollonius ball condition `||(q^2 - p^2) * m - q^2 * D * z||_2 + (q^2 - p^2) * r <= p * q * D * ||z||_2` is bilinearly homogeneous of degree `1` in `D` and degree `1` in `(m, z, r)`, `439_.hpp` extracts exact unbiased binary64 exponents per vertex and chooses:

```text
F_D = 87 - emax_D
F_v = min( 95 - emax_z,  183 - F_D - emax_mr )
```

Every `FP64` scalar and coordinate interval is converted outward into exact `U256` integer bounds (`D_hat in [D_lo_int, D_hi_int]`, `M_hat_j in [M_lo_j, M_hi_j]`, `Z_hat_j` exact whenever `F_v >= -emax_z + 52`, and `R_hat_hi` rounded up), accumulating `X_hi`, `Y_hi`, and `W_lo` in `U512` (`<= 412` bits even at `d = 256, q = 10`) and checking the square-root-free discriminant `W_lo >= X_hi + Y_hi` and `(W_lo - X_hi - Y_hi)^2 >= 4 * X_hi * Y_hi` via a constant-structure branchless schoolbook `U512 x U512 -> U1024` kernel with zero variable-time `divmod` and zero square roots. In the `512`-query boundary audit, `F_v` dynamically spanned `[-505, +1163]` (`1,668` binary orders of magnitude) with zero overflow, zero underflow, and `0` false certificates.

### 2.4 Closed-Form Apollonius `z*` Candidate, Exact `U256` Variance `J_P`, Hadamard `q_-`, and Outward `Phi_lambda`

- **Two-Endpoint and Multi-Group Apollonius Candidate `z*`**: On a single-group segment (`G = 1, r = 0`), `compute_two_endpoint_apollonius_candidate_v72_1r3` evaluates the exact harmonic Apollonius center `z* = (b_- * y_+ + b_+ * y_-) / (b_- + b_+)` and rounds once to `FP64`, `FP32`, or `BF16` with `-0.0 -> +0.0` canonicalization, reproducing Sheet 2 Block 2's exact `BF16` center `(129/256, 127/256)` (`R^2 = 3481/413696 < 1/100`) and rescuing certification past `z_0`'s exact algebraic failure threshold `h_crit = (sqrt(99) - 1)/98 ~= 0.09132523`. For general multi-group tubes (`G >= 1, r > 0`), `compute_multigroup_apollonius_candidate_v72_1r3` combines the directional harmonic shift `-sum_g (H_g^2 / D_bar^2) * (c_g - z_0)` with the exact pure-ball Apollonius radial shrink `(1 - r_eff^2 / ||z_shift||_2^2)` (which certifies the zero-slack boundary `r = (1/10) * ||N_bar||_2` with `H_lo == 0`, where `z_0` fails).
- **Cancellation-Free Integer Bucket Variance `J_P`**: `ExactQuantizedBucketSummaryV72_1R3` accumulates `(n_P, A_P, C_P)` in exact `int128` / `U256` integers and computes `J_P = n_P * C_P - ||A_P||_2^2` without subtraction cancellation (`J_P == 1`, `sigma == 2^-53` exact on Sheet 2 Line 9's `(1, 1 - 2^-52)` witness in `NC_W142_1R3_11`).
- **Rank-4 Walsh-Hadamard `q_-` Sketch & Outward `Phi_lambda`**: `compute_wh4_plus_perp_q_minus_lo_v72_1r3` lifts collapsed isotropic `d = 64` lower variance bounds from `0` to `4,096` (`NC_W142_1R3_16`), and `compute_markov_krein_exp_moment_bounds_outward_v72_1r3` guards `b == 0` / `ell == 0` while switching below `b < 2^-18` to an exact Taylor-remainder outward `exp` envelope so `eta(b)` suffers zero catastrophic cancellation at `b = 2^-40` (`NC_W142_1R3_14`).

## 3. Verified 2,000-Trial Certification Waterfall and 1,147,268-Corner Exact Rational Audit

Across `2,000` deterministic dyadic-exact Q20 trials (`d = 16, G = 4, B = 8`, exact relative tolerance `1/10`), all `2,000` instances are genuinely valid over the true continuous 8-bucket uncertainty polytope (`true_8bucket_polytope_z0_certifiable_oracle = 2,000`). The seven verifier tiers exhibit a strictly monotone completeness waterfall with **zero** hierarchy violations and **zero** false certificates across `1,105,408` ablation corners plus `41,860` boundary-batch corners (`1,147,268` exact integer polytope corners total):

| Tier | Geometry & Dual / Vertex Engine | Candidate | Certified (`/ 2,000`) | Completeness | Gain vs `M0` | False Certs |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: |
| `M0` | Sheet 2 Block 4 Secant `K` on Cartesian `U_4` | `z_0` | `13` | `0.65%` | `1.00x` | `0` |
| `M1` | `O(Gd + G^2)` Gram + Exact-Theta on Cartesian `U_4` | `z_0` | `88` | `4.40%` | `6.77x` | `0` |
| `M2` | Exact Dynamic-`U512` `2^(G+1)` Vertices on Cartesian `U_4` | `z_0` | `372` | `18.60%` | `28.62x` | `0` |
| `M3` | `O(Gd + G^2)` Gram + Exact-Theta on Coupled Trapezoid `U_4^trap` | `z_0` | `700` | `35.00%` | `53.85x` | `0` |
| `M3b` | `O(Gd + G^2)` Gram + Exact-Theta on Coupled Trapezoid `U_4^trap` | `z_0` or `z*` | `715` | `35.75%` | `55.00x` | `0` |
| `M4` | Exact Dynamic-`U512` Vertices on Coupled Trapezoid `U_4^trap` | `z_0` | `1,449` | `72.45%` | `111.46x` | `0` |
| `M5` | Exact Dynamic-`U512` Vertices on Coupled Trapezoid `U_4^trap` | `z_0` or `z*` | `1,608` | `80.40%` | `123.69x` | `0` |

Key takeaways from the verified ablation:
1. **Polynomial Coupled-Trapezoid Dual Beats Exponential Cartesian Vertices**: `M3` (`700 / 2,000 = 35.00%`) runs in polynomial `O(Gd + G^2)` time yet certifies `1.88x` more valid instances than `M2` (`372 / 2,000 = 18.60%`), proving that the primary bottleneck in Sheet 1 and Sheet 2 was the uncoupled Cartesian box-and-ball geometry rather than the dual relaxation alone.
2. **Coupled Trapezoid Vertices + Closed-Form Apollonius `z*` Reach `80.40%` Without Increasing `G`**: Moving from `M2` (`372`) to `M4` (`1,449`) recovers `+1,077` valid instances at fixed `G = 4`, and shifting from `z_0` to the closed-form Apollonius candidate `z*` (`M5 = 1,608`) rescues an additional `+159` boundary instances at negligible `O(Gd)` cost.

## 4. Artifact Inventory and SHA-256 Digest Table (`439_` to `443_`)

| Slot | Filename | Role | Verified SHA-256 |
| :--- | :--- | :--- | :--- |
| `439_` | `439_w142_1r3_zero_libm_coupled_trapezoid_apollonius_gram_theta_and_dynamic_u512_certifier.hpp` | Standalone zero-`libm` C++23 header (`2,634` lines, `24/24` fresh controls) | `93b947bd5efdd281578813864468480d46089df730bd18fedb465c640deb2ba6` |
| `440_` | `440_w142_1r3_coupled_trapezoid_apollonius_cli_and_mxcsr_driver.cpp` | 3-tier C++23 CLI, 4-mode MXCSR invariance, 2,000-trial & stdin batch driver | `1ba13b346e6fa5fb03de69e658fb401b7eb171880561508916b0e309cfa48adb` |
| `441_` | `441_w142_1r3_cleanroom_coupled_trapezoid_apollonius_rational_verifier.py` | Zero-tolerance-subtraction exact integer/rational referee (`0` bare `assert`s) | `1bbd326d1e087016476c9efbfb6e96992016482ec51545d3c0e9d0e4de2e3d55` |
| `442_` | `442_carbon_w142_1r3_coupled_trapezoid_apollonius_prototype_receipt.json` | 3-way cleanroom parity receipt (`1,147,268` exact corners, `0` false certs) | `See package SHA256SUMS` |
| `443_` | `443_START_HERE_WAVE142_1R3_COUPLED_TRAPEZOID_TUBE_GRAM_EXACT_THETA_DYNAMIC_U512_AND_APOLLONIUS_CANDIDATE_REPORT.md` | This technical specification, mathematical proofs, and ablation report | `See package SHA256SUMS` |
