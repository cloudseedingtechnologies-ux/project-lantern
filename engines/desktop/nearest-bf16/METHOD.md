# Why the returned vector is optimal on the finite grid

This is a mathematical derivation and an executable integer check under explicit hypotheses. No proof assistant verified the implementation. Historical data remain unchanged. A finite output is a 64-word vector. In particular, separate coordinate rounding does not optimize a model loss, a distributional metric, or a later quantizer.

## Inputs and scope

One JSON object has `rows` and `queries` arrays. Each physical row is `{"a":[...],"b":[...],"v":[...],"mass":1}` with lengths 3, 61 and 64. The coordinates are integers. The bounds are $\|a\|_\infty\le 8$, $\|b\|_1\le4$, $\|v\|_\infty\le16$. There are 1 to 512 rows and positive integer masses $m_i$ with $n=\sum_i m_i\le1024$. A question is `{"u":[...],"d":[...],"T":1,"gain":16}` with lengths 3, 61, $T\in\{1,2\}$, $\|u\|_1\le4T$, $\|d\|_\infty\le4$ and $g\in\{0,1,2,4,8,16\}$. There must be at least one question. Duplicate JSON keys are rejected. The base release generates the D64 reference proposal $q$ from pinned integer coefficients. The original target for measuring error is

$$
 s_i=(8a_i^\top u+g b_i^\top d)/256,\qquad |s_i|\le3,\qquad
 y=\frac{\sum_i m_i e^{s_i}V_i}{16\sum_i m_i e^{s_i}}.
$$

For $z=Z/2^{133}$ the rule is $100\|y-z\|_2^2\le\|y\|_2^2$. At $y=0$ exactly zero is required. A correction also requires $40000\|y-z\|_2^2\le\|y\|_2^2$. This stronger test implies the original one. The comparison uses finite BF16 with subnormals, round once to nearest with ties to even, and canonical positive zero. Signed zeros have the same numerical loss.

## An interval from the stored moments

Let $C=2^{85}$, $P_i=\lfloor C\sum_{j=0}^{30}s_i^j/j!\rfloor$, $D=\sum m_iP_i$ and $e_i=Ce^{s_i}-P_i$. The successive absolute Taylor terms starting with the degree-31 term have ratio at most $3/32$. The floor adds less than one unit. Therefore

$$
 |e_i|\le E=1+\left\lceil\frac{32 C\,3^{31}}{29\,31!}\right\rceil=3\,206\,557.
$$

Check $D>nE$ before any use of a ratio. Use the 6,489 existing moment features $F$, with integer coefficients $\theta$ and $f=q+2^{35}F\theta$. The sealed bank supplies $\sum_i m_i f_i V_i$. The scalar residual $r=P-f$ can be computed from keys, inputs and coefficients.

Check a complete disjoint pairing. Each $\delta_k=V_i+V_j$ is zero or a signed coordinate unit. The assigned symbol can represent exactly these 129 possibilities. The term $m_i r_i V_i+m_j r_j V_j$ equals $(m_i r_i-m_j r_j)V_i+m_j r_j\delta_k$, without equal masses. Set

$$
 c_k=m_i r_i-m_j r_j,\qquad
 H=\sum_i m_i f_iV_i+\sum_{k=(i,j)}m_j r_j\delta_k.
$$

Hence $\sum_i m_i P_i V_i=H+\sum_k c_k V_i$. The remaining coordinate error is at most $16\sum |c_k|$. The unfitted exponential error costs at most $16 nE$ separately using the actual integer value limit. With $B=16(\sum_k |c_k|+nE)$ and $d_\pm=D\pm nE$,

$$
 y_\ell\in I_\ell=\frac{[H_\ell-B,H_\ell+B]}{16[d_-,d_+]}.
$$

Compute a common positive denominator $16 d_- d_+$. Take the minimum of the two products of the lower numerator with each endpoint, and the maximum of the two corresponding upper products. This works for negative or sign-changing intervals. For an interval $[l,u]$ and point $v$, the squared distance has lower bound $\max(0,l-v,v-u)^2$ and upper bound $\max((l-v)^2,(u-v)^2)$. Sum the bounds in each of the 64 lanes. Accept the original only if 100 times the upper error is at most the lower squared norm. Change it only if 100 times the lower error is strictly greater than the upper squared norm.

For a strict miss, require both endpoints of every $I_\ell$ to round to the same BF16 word. Monotonicity of nearest-even rounding proves that the whole interval rounds to that value. This word minimizes squared error at that coordinate. The finite vector constraint is a Cartesian product, so the sum of the minima is the global minimum. A fixed positive denominator $\|y\|_2$ preserves the ordering. Require the separate factor-40,000 test on the final rounded vector. If proof is missing or the interval crosses a decision threshold, withhold the result. A standalone refusal has no delivered word. In the retrospective upgrade comparison the original verified 1.0 answer is still available.

## Proposal and independent check

On the fixed 50, the mass within each pair is equal. In `trial01` exact sparse elimination reached 18 valid fits. The other 32 needed coefficients with 64 to 88 magnitude bits. Those failures are recorded. In `trial02` a pivoted QR suggestion supplied 50 verified fits with at most 49 magnitude bits. The 62-bit limit remained unchanged. Rank estimates and floating arithmetic only propose.

For the general case let $R=P-q$ and $g_k=\gcd(m_i,m_j)$. Form the matrix and right-hand side

$$
 A_{k\ell}=(m_i F_{i\ell}-m_j F_{j\ell})/g_k,\qquad
 b_k=(m_i R_i-m_j R_j)/(2^{35}g_k).
$$

The right singular directions never enter the proof. Normalize each column by $\sqrt{\max(1,\|A_{:\ell}\|_2)}$, choose at most one pivot per pair by QR, solve the triangular proposal, undo the scaling and round to integers. Charge exact residuals for the rounded coefficients. Require distinct legal indices, nonzero integer coefficients with $|\theta_j|<2^{62}$, and a complete proof tied to the input, state and query. A programmer can use a different proposer without changing the soundness argument. Missing rank, bandwidth or a rounding witness can cause HOLD.

[The second reader](audit.py) reconstructs the moment table from the pinned 1.0 verification path. It uses raw contractions to check the pair identity and strict inequalities against both neighboring midpoints with each denominator endpoint. It checks the sign and final error by clearing the actual positive denominator before taking interval bounds. This is a different test from the receiver’s coordinate boxes. The independent dense calculation reconstructs the Walsh transform and exponentials from the original input. See [the independent account](prefixcheck/README.md) for the additional real-tail comparison and tie analysis.

## What the eight saved words imply

Let $p$ be the observed eight-word prefix. Every finite BF16 completion has squared loss at least

$$
 \sum_{j<8}(p_j-y_j)^2 + \sum_{8\le j<64} \min_{v\in\mathrm{BF16}_{\mathrm{finite}}}(v-y_j)^2 .
$$

This lower bound is attained by coordinatewise nearest rounding of the tail. For a real suffix the second sum can instead vanish. All reported strict comparisons use outward interval endpoints without a floating tolerance. In [matched.csv](matched.csv), compare `optimal_upper_ppq` with `best_completion_lower_ppq`. Divide an integer endpoint by $10^{15}$ for relative error or $10^{13}$ for percent.

Line 1644 is the closest numerical challenge to the old guarantee. In $10^{-15}$ relative-error units, Desktop 1.0 lies in [1239880509087,1239880509088], the best BF16 completion in [1212563110818,1212563110819], and the new result in [1208782197196,1208782197197]. Even attaching the old Desktop suffix to Cobalt’s prefix beats Desktop 1.0 on this line. The precise historical output cannot be recovered from the eight words. It is also unnecessary for the new strict comparison. The 48 strict real-suffix comparisons exclude lines 1644 and 1674.

## Frozen inputs

| Object | SHA-256 |
|---|---|
| Astra v2.3 ZIP | `517854cda026c60eaeae7759dc7abd9dcda7eed0b1f08b1d23e346099bbd3e17` |
| Cobalt / Neon v2.4 ZIP | `f667cf1afaafcf05ad0ebe806512869f6cfbb7959bcc3104e8a14b7d09f984ac` |
| Desktop Pair Sums 1.0.0 ZIP | `9278478ac23ab8bd925c0e158ba48dfff38aff83c8ad3992bc34c61e635494ce` |
| Desktop 1.0 manifest | `794020f32f4815f6cfdfbecbd3b97333845bb29c2a9226c58cd8d013286551c8` |
| New numerical plan and code manifest | `1f79530f1d08af60d14766d3d89368437d7c035dccb838464853c5da7cc251c8` |
| Frozen follow-up calls, decompressed | `9ff2b0f9b4750caee825571cf13f5089da92dc8952ef657d0eba18f6a7c84745` |
| Engineering plan and code manifest | `3b1ecf943b1c5406004014a21d3a8755c80ee08ad3bc5103ae749eced91d7ebc` |
| Reuse calls, decompressed | `8a1c71cdcb354f446a80ce1ac7c01e7f80569bbb72874094a460d7e15df7eaa3` |
