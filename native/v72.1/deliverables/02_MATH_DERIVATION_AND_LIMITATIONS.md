# 02 · Mathematical Derivation, Proofs, and Limitations (`Feature C2 / M5b`)

## 1. Exact Setup and Zero Double-Counting in V72.1
Consider one omitted KV page $p$ containing $N = 128$ value vectors $V_1, \dots, V_N \in \mathbb{R}^{64}$ with stored centroid $c \in \mathbb{R}^{64}$ (FP64, FP32, or BF16). Define:
$$d_i := V_i - c, \qquad \bar{d} := \frac{1}{N} \sum_{i=1}^N d_i = \mathrm{mean}(V) - c.$$
Suppose independently justified outward bounds establish $\|d_i\|_2 \le r$ ($\forall i$) and $\|\bar{d}\|_2 \le \delta$, and consistent-scale token weights satisfy $0 \le l_i \le w_i \le u_i$ with $L_p := \sum_{i=1}^N l_i \le W_p := \sum_{i=1}^N w_i \le U_p := \sum_{i=1}^N u_i$.

In V72's relative-error certificate ($\|y - z\|_2 \le \tau \|y\|_2 \iff \|d N_{\mathrm{tot}} - D_{\mathrm{tot}} z\|_2 \le R D_{\mathrm{tot}}$, $d = 1 - \tau^2$, $R = \tau \|z\|_2$), page $p$'s contribution to the omitted-page debt satisfies:
$$\|d \sum_{i=1}^N w_i V_i - W_p z\|_2 - R W_p = \left\|W_p (d c - z) + d \sum_{i=1}^N w_i d_i\right\|_2 - R W_p \le W_p \bigl(\|d c - z\|_2 - R\bigr) + d \left\|\sum_{i=1}^N w_i d_i\right\|_2.$$
Because the center distance $\|d c - z\|_2$ is evaluated at the **exact same stored centroid $c$** that defines $d_i = V_i - c$, the centroid displacement $\delta \ge \|\mathrm{mean}(V) - c\|_2$ enters **exclusively inside the residual bound $B(a)$** — **zero double-counting**. Bounding the first term with $W_p \in [L_p, U_p]$ yields:
$$\mathrm{debt}_p(a) = \max\bigl(U_p(\|d c - z\|_2 - R),\; L_p(\|d c - z\|_2 - R)\bigr) + d \cdot B(a).$$

---

## 2. Independent Proof of $B(a)$ and Its Exact Decomposition $B(a) = H_0 + F(a)$
**Theorem 1 (Arbitrary-Pivot Soundness & Exact Decomposition).** For **any** finite scalar $a \in \mathbb{R}$,
$$\left\|\sum_{i=1}^N w_i d_i\right\|_2 \le B(a) := r \sum_{i=1}^N \max(u_i - a,\; a - l_i) + N |a| \delta.$$
*Proof.* Using $\sum_{i=1}^N d_i = N \bar{d}$:
$$\sum_{i=1}^N w_i d_i = \sum_{i=1}^N (w_i - a) d_i + a \sum_{i=1}^N d_i = \sum_{i=1}^N (w_i - a) d_i + N a \bar{d}.$$
By the triangle inequality in $\mathbb{R}^{64}$ and $|w_i - a| \le \max(u_i - a,\; a - l_i)$ for $w_i \in [l_i, u_i]$:
$$\left\|\sum_{i=1}^N w_i d_i\right\|_2 \le \sum_{i=1}^N |w_i - a| \|d_i\|_2 + N |a| \|\bar{d}\|_2 \le r \sum_{i=1}^N \max(u_i - a,\; a - l_i) + N |a| \delta = B(a). \quad \square$$

Setting midpoint $m_i := \frac{u_i + l_i}{2} \ge 0$, half-width $h_i := \frac{u_i - l_i}{2} \ge 0$, and $L := N \delta \ge 0$, we have $\max(u_i - a, a - l_i) = |m_i - a| + h_i$ identically for all $a \in \mathbb{R}$. Therefore:
$$B(a) = \underbrace{r \sum_{i=1}^N h_i}_{H_0 \ge 0\text{ (irreducible!)}} + \underbrace{r \sum_{i=1}^N |m_i - a| + L |a - 0|}_{F(a)}.$$

**Corollary 1 (Global Minimizer $a^*$ for Arbitrary $\delta \ge 0$).** Since $m_i \ge 0$ for all $i$, $F(a)$ is a weighted $L_1$ distance to $N+1$ nonnegative points: $\{m_1, \dots, m_N\}$ with weight $r$ each, and $x_0 = 0$ with weight $L = N\delta$ (total weight $W = N r + L$).
- If $L \ge N r$ ($\delta \ge r$), then $a^* = 0$ is immediately globally optimal ($B(0) = r U_p = B_{\mathrm{opt}}$, zero sorting needed).
- If $0 \le L < N r$, any global minimizer $a^*$ is the $k^*$-th smallest midpoint $m_{(k^*)}$ (1-indexed), where $k^* = \lceil \frac{N(1 - \delta/r)}{2} \rceil \in \{1, \dots, N\}$.
- When $\delta = 0$ and $N = 128$ is even, $k^* = 64$, recovering Cobalt's top-64 identity:
  $$B(a^*) = r \left(\sum_{k=1}^{64} (u + l)_{(k)} - \sum_{i=1}^{128} l_i\right).$$

---

## 3. Independent Proof of Astra's Strengthened 2-Approximation & Cobalt's Certified-Skip Bound
**Theorem 2 (Strengthened Weighted-Mean 2-Approximation).** Define $a_{\mathrm{mean}} := \frac{r \sum_{i=1}^N m_i}{N r + L}$ (with $a_{\mathrm{mean}} = 0$ if $N r + L = 0$). Then for every valid page:
$$B(a_{\mathrm{mean}}) \le 2 B(a^*) - H_0 \le 2 B(a^*), \qquad \text{equivalently} \qquad B(a^*) \ge \frac{B(a_{\mathrm{mean}}) + H_0}{2}.$$
*Proof.* Let $(x_0, \omega_0) = (0, L)$ and $(x_i, \omega_i) = (m_i, r)$ for $i = 1, \dots, N$, with $W = \sum_{j=0}^N \omega_j = N r + L$. If $W = 0$, both sides are $0$. Otherwise $a_{\mathrm{mean}} = \frac{1}{W} \sum_{j=0}^N \omega_j x_j$. By the triangle inequality:
$$F(a_{\mathrm{mean}}) = \sum_{j=0}^N \omega_j |x_j - a_{\mathrm{mean}}| \le \sum_{j=0}^N \omega_j |x_j - a^*| + W |a_{\mathrm{mean}} - a^*| = F(a^*) + \left|\sum_{j=0}^N \omega_j (x_j - a^*)\right| \le 2 F(a^*).$$
Adding $H_0 \ge 0$ to both sides gives $B(a_{\mathrm{mean}}) = H_0 + F(a_{\mathrm{mean}}) \le H_0 + 2 F(a^*) = 2 B(a^*) - H_0 \le 2 B(a^*)$. $\square$

**Sharpness Constants (Verified in Exact Rational Arithmetic):**
- For $H_0 = 0$, $x_1 = \dots = x_{N-1} = 0$, $x_N = 1$, equality in $W|a_{\mathrm{mean}} - a^*| = F(a^*)$ yields the exact maximum ratio $2\bigl(1 - \frac{r}{N r + L}\bigr)$:
  - At $\delta = 0, N = 128$: **`127/64 = 1.984375`** (where `M0 = B(0) = 1 = B_opt`, proving **`min(B(0), B(a_mean))` is mandatory** so single-spike pages never regress vs `M0`!).
  - At $L = 256 r$ ($\delta = 2 r$), $N = 128$: **`383/192 = 1.9947916...`** (analytically explaining Astra's exact largest observed value across 92,880 synthetic pages!).
- **Challenge to `min(B(0), B(a_mean))`:** On a positive-background spike ($127$ tokens at $1$, $1$ token at $129$, $\delta = 0$), $B_{\mathrm{opt}} = 128$, $B(0) = 256$, and $B(a_{\mathrm{mean}}) = 254$, so even `min(B(0), B(a_mean))` still loses by **`127/64 = 1.984×`** — whereas `RegMed4` and `M2` achieve **`1.000×` (`128`)**!

**Cobalt's Certified-Skip Gate (`M5_HybridCertSkip`):** Rearranging Theorem 2 gives a rigorous lower bound on the best achievable pivot bound:
$$B_{\mathrm{opt}} \ge B_{\mathrm{opt}}^{\mathrm{lb}} := \max\left(H_0,\; \frac{B(a_{\mathrm{mean}}) + H_0}{2}\right).$$
If replacing every omitted page's radius bound with an inward-rounded lower bound on $B_{\mathrm{opt}}^{\mathrm{lb}}$ still leaves total omitted head debt strictly above `rhs_slack`, then **no pivot (not even exact `M2`) can certify the head** — allowing `M5_HybridCertSkip` to skip sorting with **0% false negatives** (`94.9%–99.2%` of sorts avoided across all 17 real/long-context suites!).

---

## 4. Soundness of Hardware-Outward FP32 Evaluation (`FP32_RU`)
Given exact intervals $[l_i, u_i]$ and bounds $(r, \delta)$, bracket outward into binary32:
$$l_i^{(32)} := \mathrm{fl}_{32,\downarrow}(l_i) \le l_i, \quad u_i^{(32)} := \mathrm{fl}_{32,\uparrow}(u_i) \ge u_i, \quad r^{(32)} := \mathrm{fl}_{32,\uparrow}(r) \ge r, \quad \delta^{(32)} := \mathrm{fl}_{32,\uparrow}(\delta) \ge \delta.$$
For any finite binary32 pivot $a$, evaluating $\max\bigl(\mathrm{sub}_{32,\uparrow}(u_i^{(32)}, a),\; \mathrm{sub}_{32,\uparrow}(a, l_i^{(32)}),\; 0\bigr)$, summing with `__fadd_ru`, and multiplying with `__fmul_ru` is **monotonically non-decreasing** and strictly $\ge B_{\mathrm{exact}}(a) \ge \|\sum w_i d_i\|_2$. Any overflow (`+Inf`) or nonfinite input returns `valid = 0` and falls back to the FP64 outward path.

## 5. Fundamental Limitations (Measured & Proved)
1. **Irreducible Interval-Width Floor $H_0$:** On Shadow4 Cold-KV with true pre-scaled `Q`, wide 4-bit key error $\eta$ yields `median(L/U) = 0.079` (real `P=4`) to `0.137` (32K `Realistic`), making $H_0 = \frac{r}{2}(U_p - L_p) \approx 0.43\, r U_p$. Thus C2's radius reduction is fundamentally bounded above by $\sim 55\%$ on wide Shadow4 intervals (and realized at `3.9%–17.2%` on spiky real pages vs `15.0%–30.1%` on Exact-K and `63.4%–78.0%` on Flat).
2. **Centroid Drift Must Never Be Omitted:** If $\delta > 0$ is omitted (`unpadded C2`), constant-weight pages with $w_i = 1/128$ and uniform displacement $V_i - c = v_0 \ne 0$ falsely report `0` residual instead of $\|v_0\|$.
3. **Sub-Page Geometry Still Unused:** $B(a)$ treats all 128 vectors as lying in a single ball of radius $r$; it does not exploit low-rank value covariance or cross-page center cancellation (Phase 4 `Feature D` remains orthogonal and composable!).
