# The numerical decision

## Contract

For a 64-coordinate attention head, use the stored query, keys and values at scale one. The RKV1 capture has already scaled Q. Each score is the exact dot product of the stored words. The threshold is relative Euclidean error at most 1/10 on the actual final vector, including all rounded coordinates. A missing response is a refusal. At a true zero target, only a zero response is numerically accurate. A suite can additionally require refusal, even for a numerically exact answer.

The reporter validates all 64 returned values for finiteness and exact membership in the requested format. It records the carrier precision separately. For example, a BF16 result may arrive in an FP32 buffer. An exactly representable value alone cannot establish how it was rounded or that a native proof exists. The numerical verdict has no such implication.

## Why tiny answers were missed

The old BF16 and real reporting paths first materialize a serial double reference. They square its coordinates in double, and when the resulting norm is zero they switch to absolute error. The archived stress set yields 720 false passes where nonzero reference coordinates square to zero and 144 where the reference is already zero. The proposed return is zero in each case. Its relative error is exactly one because the true target is nonzero. Removing the additive slack or replacing the norm by a scaled norm alone cannot repair both mechanisms. The old FP64 G1 path also compares against the CPU branch. Agreement between two implementations cannot establish accuracy.

These causes come from a model of the old reporting formulas applied to archived rc1 answers. The claims are limited to that replay. The arithmetic is under nearest-even serial binary64 with gradual underflow in the model. Compiler reordering or different elementary functions could change native observations.

## Direct test without division

Let g range over groups of exactly equal scores s_g. Write n_g for the group count, V_g for the sum of its values and z for the returned vector. With w_g = exp(s_g − max s), define

    D = Σ n_g w_g
    N = Σ V_g w_g
    E = Σ (n_g z − V_g) w_g = Dz − N

D is strictly positive, including when most of the weights are too small to represent in a machine float. The target is N/D. The test is exactly

    F = 100 ‖E‖² − ‖N‖² ≤ 0.

All values in these integer sums use units of 2⁻¹⁰⁷⁴. BF16 inputs use multiples of 2⁻¹³³ and are shifted to those units after summation. Scores are integers times 2⁻²⁶⁶ for BF16 or 2⁻²¹⁴⁸ for binary64. No fixed absolute floor, decimal comparison or CPU comparator enters F.

For a zero return we need only decide whether N vanishes. For dyadic scores with denominator Q, a common shift converts each coordinate of N to an integer polynomial in exp(1/Q), multiplied by a nonzero factor. This base is transcendental because its Qth power is e. Distinct powers cannot cancel unless each grouped coefficient is zero. This proves the exact-zero shortcut, including opposite signs, signed zeros and cancellation across tokens. A zero return against a nonzero target always fails. The 108 accurate zero-target controls are preserved.

## Outward enclosures

The CPU scorer uses GMP integers. At precision p, weight endpoints are integers in units of 2⁻ᵖ. A zero gap has weight one. A gap at least p has weight below 2⁻ᵖ since e > 2. Otherwise reduce the argument by k halvings to at most 1/8. At working precision p+k+16, integer floors and ceilings bound the argument and each successive positive term. The odd partial sum of the alternating series for exp(−x) is a lower bound and the preceding even sum an upper bound. Repeated squaring rounds outward. Signed coefficient products choose the endpoint by sign. The lower square is zero on intervals containing zero. The upper square is the larger endpoint square.

Pass when 100 times the largest squared error numerator is no larger than the smallest squared target numerator. Fail when 100 times the smallest squared error numerator exceeds the largest squared target numerator. Otherwise refine or use one of the following certificates.

1. For fixed z, the function 100‖z−y‖²−‖y‖² is convex in y with Hessian 198I. If all equal-score group means pass, their positive mixture passes. A failed group cannot decide the mixture.
2. If the leading group's F vanishes, put r = exp(s₁−s₀) > 0 for the two highest distinct scores. Normalize all remaining groups to s₁. Divide F by r and enclose the linear cross term 2(100 E₀·E_tail − N₀·N_tail) plus r F_tail. This retains a tiny signed correction even when the lower bound for r is zero.
3. At most 132 distinct scores allow explicit collection of the coefficients of F at pairwise score sums. Cancel exact zeros and normalize at the highest surviving sum. No surviving terms means exact equality and passes.
4. For more groups, an optional exact equality certificate uses the greatest common step of the integer scores. After stripping a shared power of two, let M sum the absolute values of every numerator and error coefficient across coordinates. Each coefficient of F has magnitude at most 100 M². Evaluate at an integer base B greater than this bound. If F(B) is exactly zero, reducing modulo B and dividing by B repeatedly forces every coefficient to vanish. A nonzero evaluation supplies no sign. This shortcut limits work to 4,096 groups and 2¹⁹ packed bits per coordinate. Its direct-convolution tests include signed and perturbed coefficients.

The precision schedule is 80, 192, 384, 768, 1152, 2304 and 4608 bits. If no certificate decides the result, the verdict is HOLD. This bounded algorithm does not promise to decide every possible head. For a finite bound, the reported upper error is rounded upward to 18 decimal places by exact ceiling division and ceiling square root, or reported as 0.1 when that is the established upper bound. Undefined or unavailable bounds are null. Summary maxima cover only rows with bounds. No tolerance decision reads a display field.

## Independent challenge

The separate Python oracle works from the original capture and grid bytes. It bounds positive exponentials by a positive series plus a geometric tail, squares twelve times, takes reciprocals and bounds the target coordinates by division before forming the errors. It also reconstructs the old serial model. The C++ scorer gets no grade or case label. The comparison binds every raw line including its LF, requested mode, switch, input hash, final words and refusal. The prior archived referee supplies a second check. The complete missed-set digest concatenates the 32-byte raw-line hashes in capture order and hashes the resulting bytes once.

This is a reproducible numerical check. There is no formal verification of the C++ compiler, GMP, hardware or the complete producer. Bounds, weight normalization, proof bindings, native routing and throughput remain distinct questions.
