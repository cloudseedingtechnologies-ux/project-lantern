# Project Lantern V68 — Mathematical Proofs & Correctness Contracts

This document proves the soundness of every V68 mathematical and systems upgrade introduced in the solo Neon qualification pass (`v68_suite/`), preserving full wire and mathematical compatibility with Constellation's V66 (`L66`) and V67 (`V67`) contracts.

---

## 1. Exact `64 × 64` Factorized Cross-Page Operator-Norm & Row-Norm Theorem

**Problem in V67:** For distinct pages $i, j$, V67 forms the $128 \times 128$ cross-Gram matrix $A = B_i B_j^\top$ ($B_i, B_j \in \mathbb{Z}^{128 \times 64}$, entries bounded by $2^{22}$), then forms the $128 \times 128$ matrix $A^\top A$ and performs $128 \times 128$ eigendecomposition and Cholesky factorization per pair.

**Theorem 1 (Exact Factorized Reduction from $128 \times 128$ to $64 \times 64$):**  
Suppose for each page $i$ we construct an integer upper-triangular matrix $R_i \in \mathbb{Z}^{64 \times 64}$ (with $|(R_i)_{k\ell}| < 2^{28}$) and prove in exact integer arithmetic that the symmetric residual $W_i = B_i^\top B_i - R_i^\top R_i$ satisfies the Gershgorin condition
$$(W_i)_{kk} + \sum_{\ell \ne k} |(W_i)_{k\ell}| \le 0 \qquad \forall\, k \in \{0, \dots, 63\}.$$
Then $W_i \preceq 0$, i.e., $B_i^\top B_i \preceq R_i^\top R_i$, so $\|B_i w\|_2 \le \|R_i w\|_2$ for every $w \in \mathbb{R}^{64}$. Consequently:
1. **Cross-page operator norm (`uu`):**
   $$\|B_i B_j^\top\|_2 = \max_{\|u\|_2=1} \|B_i (B_j^\top u)\|_2 \le \max_{\|u\|_2=1} \|R_i B_j^\top u\|_2 = \|B_j R_i^\top\|_2 = \max_{\|y\|_2=1} \|B_j (R_i^\top y)\|_2 \le \max_{\|y\|_2=1} \|R_j R_i^\top y\|_2 = \|R_i R_j^\top\|_2.$$
2. **Mixed column/row norm (`uv`, `vu`) and within-page diagonal `u-v` cosine (`i = j`):**  
   For every token row $r_m = (B_j)_{m,:}^\top \in \mathbb{Z}^{64}$ ($m = 0, \dots, 127$):
   $$\|(B_i B_j^\top)_{:, m}\|_2 = \|B_i r_m\|_2 \le \|R_i r_m\|_2.$$

**Integer Certification & Overflow Safety:**
- $R_i$ is proposed by floating-point Cholesky of $B_i^\top B_i + \tau I_{64}$ ($\tau_0 = \max(64,\, 96\lfloor\sqrt{\max_k (B_i^\top B_i)_{kk}}\rfloor)$) and rounded to integers; **it is accepted ONLY after exact integer Gershgorin verification of $W_i \preceq 0$**. If verification fails, the pair falls back conservatively to $255/255 = 1$.
- For `uu`, $R_i$ and $R_j$ are scaled down once per page/depth via $R_i = h_{R,i} S_{R,i} + E_{R,i}$ ($|S_{R,i}| \le 2^{22}$). Since $R_i$ is upper triangular ($2,080$ nonzero entries), $\|E_{R,i}\|_2 \le \|E_{R,i}\|_F \le \lceil\sqrt{2080}\,e_{R,i}\rceil = d_{R,i}$, giving the certified upper bound
  $$\|R_i R_j^\top\|_2 \le h_{R,i} h_{R,j}\,\operatorname{spec}_{64}(S_{R,i} S_{R,j}^\top) + s_{R,i}^{\text{ub}} d_{R,j} + d_{R,i} s_{R,j}^{\text{ub}}.$$
- Every spectral norm $\operatorname{spec}_{64}$ is proposed by deterministic 20-step Lanczos + Sturm bisection on the $64 \times 64$ Gram matrix $G$ and **proved in exact integer arithmetic** via $W = d I_{64} - G - L L^\top \implies G \preceq (d + \max_k \sum_\ell |W_{k\ell}|) I_{64}$.
- **Empirical tightness (`432/432` archived depth-0/1 pairs):** `0` soundness violations, **`432/432` exact byte match (`0/255` diff)** against V67's $128 \times 128$ proof, max ratio to true $\sigma_1 = 1.000062\times$.

---

## 2. `V68\x05` 24-Byte Hybrid Wire Contract (Cross-Page + Within-Page Diagonal `u-v`)

Expanding the squared Euclidean norm of the centered page residual sum $\sum_{i=0}^3 (G_i^\top u_i + G_i^\top v_i)$ gives:
$$\Big\|\sum_{i=0}^3 (G_i^\top u_i + G_i^\top v_i)\Big\|_2^2 = \sum_{i=0}^3 \big(\|G_i^\top u_i\|_2^2 + 2\langle G_i^\top u_i, G_i^\top v_i\rangle + \|G_i^\top v_i\|_2^2\big) + 2\sum_{i<j} \langle G_i^\top(u_i+v_i),\, G_j^\top(u_j+v_j)\rangle.$$
V67 bounded the within-page cross term $2\langle G_i^\top u_i, G_i^\top v_i\rangle \le 2 A_i B_i$ with implicit coefficient $1$. Using $|\langle G_i^\top u_i, G_i^\top v_i\rangle| = |u_i^\top G_i G_i^\top v_i| \le \|u_i\|_2 \|v_i\|_1 \max_m \|G_i (G_i)_{m,:}^\top\|_2$, we certify an upward-rounded byte $\alpha_{i,d} \in \{0,\dots,255\}$ with $\max_m \|G_i (G_i)_{m,:}^\top\|_2 \le (\alpha_{i,d}/255)\,\sigma_{i,d} R_{i,d}$, replacing $255(A_i+B_i)^2$ by
$$255(A_i^2 + B_i^2) + 2\,\alpha_{i,d}\, A_i B_i.$$

**24-Byte Hybrid Layout (`V68\x05` for rANS / `P68\x05` for Palette, exact `24` extra header bytes):**
- **Bytes `0..11` (12 B):** 24 upward-rounded 4-bit nibbles (units of $1/15$, unpacked as $17 \cdot n \in \{0, 17, \dots, 255\}$) storing the scalar pair maximum $\max(uu, uv, vu, vv)$ for all 6 unordered page pairs across the 4 active low-depth pairs $\{(0,0), (0,1), (1,0), (1,1)\}$. Unstored depth pairs default conservatively to `255`.
- **Bytes `12..23` (12 B):** 12 upward-rounded 8-bit bytes (units of $1/255$) storing $\alpha_{p,d}$ for $p \in \{0..3\},\, d \in \{0,1,2\}$.
- Fits in **100%** of archived headers (`24 B <= 70 B` minimum free tail), covered by header CRC32.
- `V68\x06` (`36 B`) replaces the 12-byte 4-bit cross table with full 8-bit precision (`24 B` + `12 B` = `36 B`).

---

## 3. Algebraic-Fused Depth-1/2 Value Accumulation & Zero-GMP Q45 Acceptance

For depth $d \in \{1, 2\}$ ($m_1 = 16,\, m_2 = 1$), the V66/V67 page reconstruction is $\hat{v}_{r,j} = \mu_j + (128 q_{r,j} - \sum_{r'} q_{r',j})\,\text{span}_j\,m_d$. Summing against Q48 weights $w_r \in [0, 2^{48}]$ with $W_p = \sum_{r=0}^{127} w_r$:
$$\sum_{r=0}^{127} w_r \hat{v}_{r,j} = W_p \mu_j + \Big(128 \sum_{r=0}^{127} w_r q_{r,j} - W_p \sum_{r=0}^{127} q_{r,j}\Big)\,\text{span}_j\,m_d.$$
Since $q_{r,j} \in [0, 255]$ and $w_r \le 2^{48}$, the inner accumulator satisfies $\sum_{r=0}^{127} w_r q_{r,j} \le 128 \cdot 255 \cdot 2^{48} < 2^{63}$, fitting **without overflow** in unsigned `uint64_t` (computed via AVX2 `_mm256_mul_epu32` on split 32+16-bit limbs of $w_r$) and cutting $8,192$ `__int128` multiplies per page down to $64$ (`128×` fewer) while remaining **bit-for-bit identical** to V66 `Page::restore`.

Exact Q45 acceptance (`H >= 0` and `H^2 >= 4XY` at $D \in \{L, U\}$) uses overflow-checked stack `Int256` / `UInt256` / `UInt512` arithmetic (and exact 20-limb stack `BigRadix` for depth-3 mixed-radix decoding), eliminating **100%** of GMP heap allocations and external `libgmp`/`libgmpxx` dependencies.

---

## 4. Online Staged Norm-Refresh & Prefetch-Aware Planner

At depth $(0,0,0,0)$, each cold page is represented by its constant mean $\mu_j$; replacing varied token values by page means often severely underestimates the true output norm $\|M_s\|$ (measured up to $2.55\times$ on `379_smol0_1` and $2.06\times$ on `384_gpt24`). Consequently, V66/V67's one-shot depth-0 planner jumps straight to depth 2 or 3 even when depth 1 already certifies once $\|Y\|$ is refreshed.

**Zero-Waste Staged Rule (100% online, zero truth leakage):**
1. **Prefetch-aware refresh (`stream68`, `pf >= 4`):** Depth-1 blocks are already resident in RAM from the initial striped `pread`. Verify and accumulate depth 1 first before planning any depth-2/3 fetch (zero extra I/O calls, zero extra blocks).
2. **Staged depth-1 cap (`round == 0`):** If the depth-0 plan proposes $\max_j s_j \ge 2$ while depth-0 uncertainty is large ($E_0 \ge \tau_{\text{stage}} \|Y_0\|_2$, $\tau_{\text{stage}} = 0.15$ staged / $0.20$ request-aware page-major), load $s_{\text{cap}} = \min(s, \mathbf{1})$ first. Because $s_{\text{cap}} \le s$ coordinatewise, **no loaded block is ever wasted**; if $s_{\text{cap}}$ certifies immediately, all deeper blocks are saved; otherwise replanning runs from the accurate refreshed $\|Y_{s_{\text{cap}}}\|_2$.
3. **Max-margin + request-aware tie-breaking:** Among minimum-block valid states, break ties by maximum worst-head relative slack (plus request-count / striped-prefix penalty in `PLAN_REQ_AWARE`), eliminating the `384_gpt25` stage-0 overshoot.

---

## 5. Exact Uncertain-Mass QUBO Verifier & Sampling Law Separation

For $\|B + \sum_{i=1}^N s_i v_i\|_2 \le h + \sum_{i=1}^N s_i g_i$ ($s_i \in [0, 1]$):
1. **Sign guard:** Reject immediately if $h + \sum_i \min(0, g_i) < 0$.
2. **Tier 1 (cheap integer anchor):** Evaluate Constellation's exact optimal separable anchor $\theta_i = \operatorname{clamp}((d_i - g_i)/(2 d_i), 0, 1)$ (zero if $d_i = 0$) in exact Q16 integer scaling with ceiling $d_i = \lceil\|v_i\|_2\rceil$.
3. **Tier 2 (exact QUBO + two-level fixing + Gray code):**
   - *First-order monotone fixing:* $g_i \ge d_i \implies s_i = 0$; $g_i \le -d_i \implies s_i = 1$.
   - *Larger-group hybrid ($N > k_{\max}$):* Keep the $k_{\max}$ most ambiguous pages (largest $d_i - g_i$) for exact QUBO and apply exact scale-2 integer anchor to the tail.
   - *Second-order QUBO persistency (exact Nemhauser–Trotter–Hammer roof duality):* For $q(x) = q_0 + \sum_a l_a x_a + \sum_{a<b} Q_{ab} x_a x_b$, if $l_a + \sum_{b \ne a} \min(0, Q_{ab}) \ge 0$ then $x_a = 1$ in $\max q$; if $l_a + \sum_{b \ne a} \max(0, Q_{ab}) \le 0$ then $x_a = 0$ in $\max q$. Iterated to fixed point, this fixes `2.01/4` variables on average and cuts average evaluated vertices to **`0.92/16`** via $O(1)$-per-step Gray-code updates.
4. **Sampling separation:** For two-read unbiased geometric-radius hybrids (read top plane deterministically + 1 HT draw on the tail $m - 1$ planes), worst-draw peak optimality ($\pi_i^{\text{peak}} = r_i / (\lambda_* + 2r_i)$) and worst-case MSE optimality ($\pi_i^{\text{MSE}} = r_i / \sum r_j$) require **distinct laws** and are never combined in a single estimator (at $m = 6$: peak-optimal yields `(44.1652, 1089.1206)`, MSE-optimal yields `(60, 960)`).
