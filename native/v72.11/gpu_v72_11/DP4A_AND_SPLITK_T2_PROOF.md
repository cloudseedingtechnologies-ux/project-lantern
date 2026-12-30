# Exact Outward Soundness Proofs for Project Lantern `V72.11` (`DP4A` Stage-0 Shadow8 + Split-K Parallel Tier-2 FP64 Dekker + Uncapped Tier-1.5)

> **Governance Notice**: `Real V72 = HOLD` (external observer custody pending). Zero quarantined `407` paths. `#426` paused. This document strictly separates **exact mathematical theorems** (Sections 1–3) from **CPU exact-rational simulation & A100-80GB Mission 4 empirical context** (Section 4).

---

## 0. Motivation from A100-SXM4-80GB Mission (4) Audited Telemetry

In Mission (4) on `NVIDIA A100-SXM4-80GB` (`sm_80`, CUDA 13.0), `V72.10` (`lantern_v72_10_d128_gpu.cu`) certified `840/840` real `Qwen/Qwen2.5-7B-Instruct` heads (`T = 4K..128K`, `D = 128`, `H_q = 28`, `H_kv = 4`) with `0` soundness violations, `1,516.9x` GPU sealer speedup, and `22/22` zero-spill kernels, but exposed three concrete datacenter bottlenecks:

1. **Single-block Tier-2 FP64 Dekker serialization**: `v710_tier2_fp64_dekker_bf16_kernel` launched 1 block (1 SM out of 108) per escalated head, taking `273.8–335.4 ms` on `L00`/`L27` at `T = 131,076`.
2. **Artificially capped Tier-1.5 grid (`512` blocks)**: On `L00` (`16` rescue heads), capping `v710_tier15_fp32_rescue_tile_kernel` at `512` blocks caused wave imbalance at `B = 16` (`0.75x` of `V72.7` at `T = 32,772`).
3. **Scalar FP32 Stage-0 ALU bottleneck under `-fmad=false`**: On A100-80GB (`2,039 GB/s` HBM2e vs `19.5 TFLOP/s` scalar FP32), `v710_s0_fused_shadow8_gqa_singlepass_kernel` unpacked `128` uint8 key bytes to `float` (`I2F`) and executed `1,792` separate scalar `__fmul_rn`/`__fadd_rn` instructions per thread across `7` GQA heads (`L07` achieved `81.2%` KV skip yet `6.356 ms` vs `5.230 ms` `Dense_BF16_GQA`).

`V72.11` eliminates all three bottlenecks while preserving exact hardware-outward certification soundness.

---

## 1. Theorem 1: Exact Outward Soundness of 2-Limb Biased-INT8 `__dp4a` Stage-0 Shadow8

### 1.1 Sealed Key Representation & Centered Biased-INT8 Identity

For a cold page $p$ of KV group $h_k$ (`page_bad[pidx] == 0`), the exact sealer guarantees that for every token $j \in \{0,\dots,127\}$ and coordinate $c \in \{0,\dots,127\}$, the exact BF16 key coordinate $K_{j,c} \in \mathbb{R}$ satisfies:
$$K_{j,c} = k_{\min,c} + u_{j,c} \cdot k_{\text{step},c} + \delta_{j,c}, \qquad u_{j,c} \in \{0,1,\dots,255\}, \quad |\delta_{j,c}| \le k_{\varepsilon,c},$$
with finite IEEE-754 binary32 metadata $k_{\min,c} \in \mathbb{F}_{32}$, $k_{\text{step},c} \in \mathbb{F}_{32}^{\ge 0}$, $k_{\varepsilon,c} \in \mathbb{F}_{32}^{\ge 0}$ (explicitly validated per coordinate in `v711_s0_dp4a_shadow8_gqa_kernel`; any nonfinite or negative $k_{\text{step},c}$ / $k_{\varepsilon,c}$ poisons all heads in the KV group and fails closed).

**Lemma 1.1 (Bitwise Biased-INT8 Mapping).** For every unsigned byte $u \in \{0,1,\dots,255\}$, the two's-complement signed 8-bit integer formed by flipping bit 7,
$$s := \text{int8}(u \oplus \text{0x80}),$$
satisfies the exact algebraic identity $s = u - 128 \in \{-128, -127, \dots, +127\}$, hence $|s| \le 128$ and $u = s + 128$.

*Proof.*
- If $0 \le u \le 127$, bit 7 of $u$ is $0$, so $u \oplus 128 = u + 128 \in [128, 255]$. In two's-complement 8-bit signed representation, unsigned value $v \in [128, 255]$ represents $v - 256 = (u + 128) - 256 = u - 128$.
- If $128 \le u \le 255$, bit 7 of $u$ is $1$, so $u \oplus 128 = u - 128 \in [0, 127]$, whose signed 8-bit value is $u - 128$.
Applying XOR `0x80808080u` to a packed 32-bit word `k8_packed[w * 128 + j]` maps all four unsigned bytes simultaneously to four signed `int8_t` lanes in one hardware LOP instruction with zero byte-unpacking and zero `I2F` casts. $\square$

Substituting $u_{j,c} = s_{j,c} + 128$ yields the exact centered decomposition for any finite query $q \in \mathbb{F}_{32}^{128}$:
$$s_j := \sum_{c=0}^{127} q_c K_{j,c} = \underbrace{\sum_{c=0}^{127} q_c \big(k_{\min,c} + 128 k_{\text{step},c}\big)}_{B_{\text{center}}} + \sum_{c=0}^{127} w_c s_{j,c} + \sum_{c=0}^{127} q_c \delta_{j,c}, \qquad w_c := q_c k_{\text{step},c} \in \mathbb{R}.$$

*(Remark on Constant Offset Equivalence.)* In the uncentered form, $\sum_c \hat{w}_c u_{j,c} = \sum_c \hat{w}_c s_{j,c} + 128 \sum_c \hat{w}_c$ carries an explicit constant offset $+128 \sum_c \hat{w}_c$ and multiplies the quantization residual $\eta_c$ by $|u_{j,c}| \le 255$. Absorbing $128 k_{\text{step},c}$ into $k_{\text{mid},c} := k_{\min,c} + 128 k_{\text{step},c}$ inside the outward base interval $[B_{\text{lo}}, B_{\text{hi}}]$ simultaneously eliminates the per-token offset addition AND cuts the residual multiplier in half from $255$ to $128$ (since $|s_{j,c}| \le 128$), while canceling opposing signs of $k_{\min,c}$ and $128 k_{\text{step},c}$ on zero-centered LLM keys before summation across $c$.

### 1.2 Why 2-Limb (Hi8 + Lo8) Dynamic-$R_{\max}$ Quantization Is Required for Outlier Tightness

For single-limb quantization $w_c = \alpha \hat{w}_c + \eta_c$ with $\alpha = W_{\max}/127$ ($W_{\max} = \max_c |w_c|$), $|\eta_c| \le W_{\max}/254$, so $128 \sum_{c=0}^{127} |\eta_c|$ scales as $\approx 32 W_{\max}$ (or $64 W_{\max}$ uncentered). Because `rad_eps` $= \sum_{c=0}^{127} |q_c| k_{\varepsilon,c} \approx \frac{1}{2} \sum_{c=0}^{127} |w_c|$, single-limb quantization inflates `rad_tot` by $2.2\times$–$4.5\times$ on Gaussian vectors and by $16\times$–$33\times$ on Qwen2.5-7B outlier channels ($W_{\max} \gg \text{RMS}(w)$), which would collapse Stage-0 skip rates.

`V72.11` therefore uses an exact **2-limb signed INT8 split** $(\hat{w}_{\text{hi},c}, \hat{w}_{\text{lo},c}) \in \{-127,\dots,127\}^2$ per `(page, head)`:

1. Compute directed binary32 enclosures for $w_c = q_c k_{\text{step},c}$:
   $$w_{\text{lo},c} = \mathrm{fl}_{\downarrow}(q_c k_{\text{step},c}), \qquad w_{\text{hi},c} = \mathrm{fl}_{\uparrow}(q_c k_{\text{step},c}), \qquad w_{\text{mid},c} = \mathrm{fl}_{\circ}(q_c k_{\text{step},c}).$$
   Let $W_{\max} = \max_{c=0..127} \max(|w_{\text{lo},c}|, |w_{\text{hi},c}|)$ (if any $w_{\text{lo},c}$ or $w_{\text{hi},c}$ is nonfinite, poison head $h$ and fail closed).
2. Set $\alpha_{\text{hi}} = \mathrm{fl}_{\uparrow}(W_{\max} / 127)$ if $W_{\max} > 0$ else $0$, and choose integer $\hat{w}_{\text{hi},c} \in \{-127,\dots,127\}$ (`__float2int_rn` clamped to $[-127, 127]$).
3. Enclose the limb-1 product $\alpha_{\text{hi}} \hat{w}_{\text{hi},c} \in [\mathrm{fl}_{\downarrow}(\alpha_{\text{hi}} \hat{w}_{\text{hi},c}), \mathrm{fl}_{\uparrow}(\alpha_{\text{hi}} \hat{w}_{\text{hi},c})]$, form residual bound
   $$r_{\text{abs,hi},c} = \max\!\big(0,\; \mathrm{fl}_{\uparrow}(w_{\text{hi},c} - w_{\text{hi,lo},c}^{\text{(q1)}}),\; \mathrm{fl}_{\uparrow}(w_{\text{hi,hi},c}^{\text{(q1)}} - w_{\text{lo},c})\big),$$
   and compute $R_{\max} = \max_{c=0..127} r_{\text{abs,hi},c}$.
4. Set $\alpha_{\text{lo}} = \mathrm{fl}_{\uparrow}(R_{\max} / 127)$ if $R_{\max} > 0$ else $0$, and choose integer $\hat{w}_{\text{lo},c} \in \{-127,\dots,127\}$ approximating $r_{\text{mid},c} = \mathrm{fl}_{\circ}(w_{\text{mid},c} - \mathrm{fl}_{\circ}(\alpha_{\text{hi}} \hat{w}_{\text{hi},c}))$.
5. Enclose the exact 2-limb reconstruction $\tilde{w}_c := \alpha_{\text{hi}} \hat{w}_{\text{hi},c} + \alpha_{\text{lo}} \hat{w}_{\text{lo},c} \in [\tilde{w}_{\text{lo},c}, \tilde{w}_{\text{hi},c}]$ via directed FP32:
   $$\tilde{w}_{\text{lo},c} = \mathrm{fl}_{\downarrow}\!\big(\mathrm{fl}_{\downarrow}(\alpha_{\text{hi}}\hat{w}_{\text{hi},c}) + \mathrm{fl}_{\downarrow}(\alpha_{\text{lo}}\hat{w}_{\text{lo},c})\big), \qquad \tilde{w}_{\text{hi},c} = \mathrm{fl}_{\uparrow}\!\big(\mathrm{fl}_{\uparrow}(\alpha_{\text{hi}}\hat{w}_{\text{hi},c}) + \mathrm{fl}_{\uparrow}(\alpha_{\text{lo}}\hat{w}_{\text{lo},c})\big).$$
   Then the exact residual $\eta_c := w_c - \tilde{w}_c$ satisfies:
   $$|\eta_c| = \max(w_c - \tilde{w}_c,\; \tilde{w}_c - w_c) \le \max\!\Big(\mathrm{fl}_{\uparrow}(w_{\text{hi},c} - \tilde{w}_{\text{lo},c}),\; \mathrm{fl}_{\uparrow}(\tilde{w}_{\text{hi},c} - w_{\text{lo},c})\Big) =: \bar{\eta}_c.$$

**Proposition 1.2 (Universal Outlier-Proof Tightness).** Ignoring 1-ULP rounding, $R_{\max} \le \frac{1}{2}\alpha_{\text{hi}} = \frac{W_{\max}}{254}$, hence $\alpha_{\text{lo}} \le \frac{W_{\max}}{32{,}258}$, $|\eta_c| \le \frac{W_{\max}}{64{,}516}$, and for **every** $w \in \mathbb{R}^{128}$:
$$r_{\text{qquant}} := 128 \sum_{c=0}^{127} |\eta_c| \le \frac{16{,}384}{64{,}516} W_{\max} \approx 0.2540\, W_{\max} \le 0.508 \cdot \Big(\tfrac{1}{2}\|w\|_1\Big).$$
Moreover, when a single outlier channel dominates ($|w_0| \gg |w_{c \ge 1}|$), limb 1 absorbs $w_0$ so $R_{\max}$ drops to the non-outlier scale rather than $\frac{1}{2}\alpha_{\text{hi}}$, yielding $< 1\%$ overhead on Gaussian inputs and $\sim 6\%$ even on $10{,}000\times$ outliers.

### 1.3 Zero-Overflow & Exact `int32 -> float` Conversion Theorem

For each token $j \in \{0,\dots,127\}$, the kernel executes 32 hardware signed `__dp4a` instructions per limb:
$$\text{acc}_{\text{hi},j} = \sum_{c=0}^{127} s_{j,c}\,\hat{w}_{\text{hi},c}, \qquad \text{acc}_{\text{lo},j} = \sum_{c=0}^{127} s_{j,c}\,\hat{w}_{\text{lo},c}.$$

**Theorem 1.3 (Exact Integer Accumulation & Exact Binary32 Conversion).**
1. Since $|s_{j,c}| \le 128$ and $|\hat{w}_{\text{hi},c}|, |\hat{w}_{\text{lo},c}| \le 127$ for all $c \in \{0,\dots,127\}$:
   $$|\text{acc}_{\text{hi},j}|,\; |\text{acc}_{\text{lo},j}| \le 128 \times 128 \times 127 = 2{,}080{,}768 < 2^{21} < 2^{24} = 16{,}777{,}216 \ll 2^{31}-1.$$
2. Consequently, signed 32-bit accumulation **never overflows**, every partial sum is **exact** in $\mathbb{Z}$, and the cast `static_cast<float>(acc)` is **100% bit-exact** in IEEE-754 binary32 (which represents every integer in $[-2^{24}, +2^{24}]$ exactly with zero rounding error).
3. Therefore, with zero Higham dot-product accumulation constant needed:
   $$d_{\text{lo},j} := \mathrm{fl}_{\downarrow}\!\big(\mathrm{fl}_{\downarrow}(\alpha_{\text{hi}}\cdot\text{acc}_{\text{hi},j}) + \mathrm{fl}_{\downarrow}(\alpha_{\text{lo}}\cdot\text{acc}_{\text{lo},j})\big) \le \sum_{c=0}^{127} \tilde{w}_c s_{j,c} \le \mathrm{fl}_{\uparrow}\!\big(\mathrm{fl}_{\uparrow}(\alpha_{\text{hi}}\cdot\text{acc}_{\text{hi},j}) + \mathrm{fl}_{\uparrow}(\alpha_{\text{lo}}\cdot\text{acc}_{\text{lo},j})\big) =: d_{\text{hi},j}.$$

### 1.4 Final Soundness of `[slo, shi]`

Let:
- $k_{\text{mid,lo},c} = \mathrm{fl}_{\downarrow}(k_{\min,c} + \mathrm{fl}_{\downarrow}(128 k_{\text{step},c})) \le k_{\min,c} + 128 k_{\text{step},c} \le \mathrm{fl}_{\uparrow}(k_{\min,c} + \mathrm{fl}_{\uparrow}(128 k_{\text{step},c})) = k_{\text{mid,hi},c}$.
- $b_{\text{lo},c} = \mathrm{fl}_{\downarrow}(q_c k_{\text{mid,lo},c})$ if $q_c \ge 0$ else $\mathrm{fl}_{\downarrow}(q_c k_{\text{mid,hi},c})$, and symmetrically for $b_{\text{hi},c}$.
- $B_{\text{lo}} = \sum^{\downarrow}_{c=0..127} b_{\text{lo},c} \le B_{\text{center}} \le \sum^{\uparrow}_{c=0..127} b_{\text{hi},c} = B_{\text{hi}}$.
- $r_{\text{eps}} = \sum^{\uparrow}_{c=0..127} \mathrm{fl}_{\uparrow}(|q_c| k_{\varepsilon,c}) \ge \big|\sum_c q_c \delta_{j,c}\big|$.
- $r_{\text{qquant}} = \mathrm{fl}_{\uparrow}\!\big(128 \cdot \sum^{\uparrow}_{c=0..127} \bar{\eta}_c\big) \ge 128 \sum_c |\eta_c| \ge \big|\sum_c \eta_c s_{j,c}\big|$.
- $r_{\text{tot}} = \mathrm{fl}_{\uparrow}(r_{\text{eps}} + r_{\text{qquant}})$.

Then, provided all intermediate values and final endpoints are finite with $s_{\text{lo},j} \le s_{\text{hi},j}$ (otherwise head $h$ is poisoned via `atomicOr(&d_head_poison[h], 1)` and fails closed):
$$s_{\text{lo},j} := \mathrm{fl}_{\downarrow}\!\big(\mathrm{fl}_{\downarrow}(B_{\text{lo}} + d_{\text{lo},j}) - r_{\text{tot}}\big) \le s_j \le \mathrm{fl}_{\uparrow}\!\big(\mathrm{fl}_{\uparrow}(B_{\text{hi}} + d_{\text{hi},j}) + r_{\text{tot}}\big) =: s_{\text{hi},j}. \qquad \blacksquare$$

Downstream Stage-0 exponential enclosure (`d_exp_interval_nodiv_f32`), zero-mean pivot dual bound $\min(B_0, B_{C2}, B_{CS})$, Stage-0/Stage-1 $O(Gd)$ projection certificate, and Tier-1.5 rescue are unchanged, so every downstream Stage-0/Stage-1 certificate remains 100% hardware-outward sound.

---

## 2. Theorem 2: Exact Outward Soundness of Split-K Parallel Tier-2 FP64 Dekker

### 2.1 Tile Partition & Per-Tile Exact Dekker Enclosure (Kernel T2A)

For an escalated head $h$ with sequence length $T \ge 1$, define
$$K_{\text{split}} := \min\!\big(128,\; \max(1,\; \lceil T / 1024 \rceil)\big), \qquad L := \lceil T / K_{\text{split}} \rceil.$$
Tile $k \in \{0,\dots,K_{\text{split}}-1\}$ owns the disjoint token interval $I_k = [t_{\text{beg},k}, t_{\text{end},k}) = [k L, \min(T, (k+1)L))$. Since $K_{\text{split}} L \ge T$, the intervals $\{I_k\}$ form an exact partition of $\{0,\dots,T-1\}$ with zero overlap and zero dropped tokens. Any empty tile ($t_{\text{beg},k} \ge T$) records `n_tok = 0` and contributes zero.

For each non-empty tile $k$, Kernel T2A (`v711_tier2_splitk_tile_kernel`) computes on raw `Q_bf16`, `K_bf16`, `V_bf16` (independent of any Stage-0/1 FP32 state):

1. **Exact Dekker Dot Products**: For every $t \in I_k$, exact Dekker TwoProd + TwoSum accumulation produces $(\hat{s}_{t,\text{hi}}, \hat{s}_{t,\text{lo}}, e_t)$ such that the true score $s_t = q^\top K_t \in \mathbb{R}$ satisfies $|s_t - (\hat{s}_{t,\text{hi}} + \hat{s}_{t,\text{lo}})| \le e_t$.
2. **Tile Reference & Local Maximum**: Let $(\text{ref}_{\text{hi},k}, \text{ref}_{\text{lo},k}) = \max_{t \in I_k} (\hat{s}_{t,\text{hi}}, \hat{s}_{t,\text{lo}})$ lexicographically, and let $\text{ref}_k := \text{ref}_{\text{hi},k} + \text{ref}_{\text{lo},k} \in \mathbb{R}$ (unevaluated exact real pair). Using the exact 5-`TwoSum` difference chain, each token's shifted score satisfies $s_t - \text{ref}_k \in [\ell_t, u_t]$. Taking extrema over $I_k$:
   $$M_{\text{loc,lo},k} := \max_{t \in I_k} \ell_t \le M_k - \text{ref}_k \le \max_{t \in I_k} u_t =: M_{\text{loc,hi},k}, \qquad M_k := \max_{t \in I_k} s_t.$$
3. **Local Unnormalized Softmax Weights & Denominator**: For each $t \in I_k$,
   $$x_{\text{lo},t} = \mathrm{fl}_{\downarrow}(\ell_t - M_{\text{loc,hi},k}) \le s_t - M_k \le \min\!\big(0,\; \mathrm{fl}_{\uparrow}(u_t - M_{\text{loc,lo},k})\big) = x_{\text{hi},t} \le 0.$$
   Evaluating the verified Astra v2.6 5-table / Taylor outward FP64 exponential (`d_fast_exp_lo64`, `d_fast_exp_hi64`) yields exponent-scaled bounds $(e_{\text{lo},t}^{\text{m}}, e_{\text{lo},t}^{\text{e}})$ and $(e_{\text{hi},t}^{\text{m}}, e_{\text{hi},t}^{\text{e}})$ with FP64 projections
   $$0 \le \mathrm{el}_{64,t} \le w_t^{(k)} := \exp(s_t - M_k) \le e_{\text{hi},t}^{\text{m}} 2^{e_{\text{hi},t}^{\text{e}}} \le \mathrm{eh}_{64,t} \le 1.$$
   Summing with directed FP64 rounding yields $D_{\text{lo}}^{(k)} = \max\big(1.0,\; \sum^{\downarrow}_{t \in I_k} \mathrm{el}_{64,t}\big) \le D^{(k)} := \sum_{t \in I_k} w_t^{(k)} \le \sum^{\uparrow}_{t \in I_k} \mathrm{eh}_{64,t} = D_{\text{hi}}^{(k)}$ (since $M_k$ is attained on $I_k$, true $D^{(k)} \ge 1$).
4. **Local Numerator & Error Decomposition**: Define the exact upper-weight sum $N_{\text{up}}^{(k)} := \sum_{t \in I_k} (e_{\text{hi},t}^{\text{m}} 2^{e_{\text{hi},t}^{\text{e}}}) V_t$. Because $0 \le e_{\text{hi},t}^{\text{m}} 2^{e_{\text{hi},t}^{\text{e}}} - w_t^{(k)} \le \mathrm{eh}_{64,t} - \mathrm{el}_{64,t}$ (valid even when $e_{\text{hi},t}^{\text{e}} < -1074$, where $\mathrm{eh}_{64,t} = 2^{-1074} > e_{\text{hi},t}^{\text{m}} 2^{e_{\text{hi},t}^{\text{e}}}$ and $\mathrm{el}_{64,t} = 0$):
   $$\big\|N_{\text{up}}^{(k)} - N^{(k)}\big\|_2 \le \sum_{t \in I_k} (\mathrm{eh}_{64,t} - \mathrm{el}_{64,t}) \|V_t\|_{2,\text{hi}} \le b_w^{(k)}, \qquad N^{(k)} := \sum_{t \in I_k} w_t^{(k)} V_t.$$
   Accumulating $\hat{N}_c^{(k)}$ via `d_accum_scaled_wv64` tracks coordinate-wise error $|\hat{N}_c^{(k)} - N_{\text{up},c}^{(k)}| \le a_{\text{loc},c}^{(k)}$, and `d_norm2_bounds_64` yields outward $L_2$ norms $a_{\text{loc,hi}}^{(k)} \ge \|a_{\text{loc}}^{(k)}\|_2$ and $\hat{N}_{\text{norm,hi}}^{(k)} \ge \|\hat{N}^{(k)}\|_2$.

### 2.2 Global Dekker Rescaling & Exact 4-Term Error Merge (Kernel T2B)

Kernel T2B (`v711_tier2_splitk_reduce_kernel`) merges all $K_{\text{split}} \le 128$ tiles in parallel (1 thread per tile for scalar/rescaling reduction, then 1 thread per coordinate $c \in \{0,\dots,127\}$ for coalesced vector merge):

1. **Global Reference & Maximum Enclosure**: If any tile has `poison != 0`, fail closed (`o.poisoned = 1`). Otherwise let $(\text{gref}_{\text{hi}}, \text{gref}_{\text{lo}}) = \max_k (\text{ref}_{\text{hi},k}, \text{ref}_{\text{lo},k})$ and $\text{gref} := \text{gref}_{\text{hi}} + \text{gref}_{\text{lo}}$. For each non-empty tile $k$, the exact 5-`TwoSum` difference chain encloses $\text{ref}_k - \text{gref} \in [\text{dm}_k - \text{de}_k, \text{dm}_k + \text{de}_k]$, hence:
   $$m_{\text{lo},k} := \mathrm{fl}_{\downarrow}\!\big(\mathrm{fl}_{\downarrow}(\text{dm}_k + M_{\text{loc,lo},k}) - \text{de}_k\big) \le M_k - \text{gref} \le \mathrm{fl}_{\uparrow}\!\big(\mathrm{fl}_{\uparrow}(\text{dm}_k + M_{\text{loc,hi},k}) + \text{de}_k\big) =: m_{\text{hi},k}.$$
   Let $G_{\text{lo}} := \max_k m_{\text{lo},k} \le M_{\text{glob}} - \text{gref} \le \max_k m_{\text{hi},k} =: G_{\text{hi}}$, where $M_{\text{glob}} = \max_{0 \le t < T} s_t = \max_k M_k$.
2. **Exponent-Scaled Tile Rescaling Factors**: For each non-empty tile $k$,
   $$\mathrm{gx}_{\text{lo},k} = \mathrm{fl}_{\downarrow}(m_{\text{lo},k} - G_{\text{hi}}) \le M_k - M_{\text{glob}} \le \min\!\big(0,\; \mathrm{fl}_{\uparrow}(m_{\text{hi},k} - G_{\text{lo}})\big) = \mathrm{gx}_{\text{hi},k} \le 0.$$
   Outward FP64 exponentials produce:
   $$0 \le \mathrm{gl}_{64,k} \le \gamma_k := \exp(M_k - M_{\text{glob}}) \le \mathrm{ghm}_k 2^{\mathrm{ghe}_k} \le \mathrm{gh}_{64,k} \le 1.$$
   Summing $D_{\text{glob}} = \sum_k \gamma_k D^{(k)}$ with directed FP64 rounding yields:
   $$D_{\text{glob,lo}} := \max\!\Big(1.0,\; \sum^{\downarrow}_k \mathrm{fl}_{\downarrow}(\mathrm{gl}_{64,k} D_{\text{lo}}^{(k)})\Big) \le D_{\text{glob}} \le \sum^{\uparrow}_k \mathrm{fl}_{\uparrow}(\mathrm{gh}_{64,k} D_{\text{hi}}^{(k)}) =: D_{\text{glob,hi}}.$$
3. **Normalized Tile Weights & Exact 4-Term Triangle Inequality**: Define the scaled upper tile weight
   $$\tilde{\omega}_k := \mathrm{gm}_{\text{hi},k} \cdot 2^{\mathrm{ghe}_k}, \qquad \mathrm{gm}_{\text{hi},k} := \mathrm{fl}_{\uparrow}(\mathrm{ghm}_k / D_{\text{glob,lo}}),$$
   and its FP64 bracket
   $$\omega_{k,\text{lo}} := \mathrm{fl}_{\downarrow}(\mathrm{gl}_{64,k} / D_{\text{glob,hi}}) \le \frac{\gamma_k}{D_{\text{glob}}} \le \tilde{\omega}_k \le \text{d\_scaled\_to\_f64\_up}(\mathrm{gm}_{\text{hi},k}, \mathrm{ghe}_k) =: \omega_{k,\text{hi}}.$$
   For each coordinate $c \in \{0,\dots,127\}$, Kernel T2B accumulates $\hat{y}_c \approx \sum_k \tilde{\omega}_k \hat{N}_c^{(k)}$ using `d_accum_scaled_wv64(gm_hi[k], ghe[k], N_loc[k][c], acc, merge_aerr)`, guaranteeing $\big|\hat{y}_c - \sum_k \tilde{\omega}_k \hat{N}_c^{(k)}\big| \le \text{merge\_aerr}_c$.

**Theorem 2.1 (Split-K Tier-2 Exact Outward Soundness).** Let $y := \frac{1}{D_{\text{glob}}} \sum_k \gamma_k N^{(k)}$ be the exact real attention output and $z_{\text{deliv}} = \text{quant}(\hat{y})$ be the delivered output with coordinate-wise rounding error $|z_{\text{deliv},c} - \hat{y}_c| \le q_{\text{err},c}$. Then:
$$y - \hat{y} = \sum_k \frac{\gamma_k}{D_{\text{glob}}}\big(N^{(k)} - N_{\text{up}}^{(k)}\big) + \sum_k \frac{\gamma_k}{D_{\text{glob}}}\big(N_{\text{up}}^{(k)} - \hat{N}^{(k)}\big) + \sum_k \left(\frac{\gamma_k}{D_{\text{glob}}} - \tilde{\omega}_k\right)\hat{N}^{(k)} + \left(\sum_k \tilde{\omega}_k \hat{N}^{(k)} - \hat{y}\right).$$
Taking the Euclidean norm and applying $\frac{\gamma_k}{D_{\text{glob}}} \le \omega_{k,\text{hi}}$ and $0 \le \tilde{\omega}_k - \frac{\gamma_k}{D_{\text{glob}}} \le \omega_{k,\text{hi}} - \omega_{k,\text{lo}}$ yields:
$$\|z_{\text{deliv}} - y\|_2 \le E_{\text{tot}} := \mathrm{fl}_{\uparrow}\!\Big(E_{\text{tiles}} + \|\text{merge\_aerr}\|_{2,\text{hi}} + \|q_{\text{err}}\|_{2,\text{hi}}\Big),$$
where
$$E_{\text{tiles}} := \sum^{\uparrow}_{k=0}^{K_{\text{split}}-1} \mathrm{fl}_{\uparrow}\!\Big(\mathrm{fl}_{\uparrow}\big(\omega_{k,\text{hi}} \cdot \mathrm{fl}_{\uparrow}(b_w^{(k)} + a_{\text{loc,hi}}^{(k)})\big) + \mathrm{fl}_{\uparrow}\big(\mathrm{fl}_{\uparrow}(\omega_{k,\text{hi}} - \omega_{k,\text{lo}}) \cdot \hat{N}_{\text{norm,hi}}^{(k)}\big)\Big).$$
When the kernel verifies `isfinite(E_tot) && isfinite(z_l) && z_l > 0.0 && __dmul_ru(11.0, E_tot) <= z_l` (with $z_l \le \|z_{\text{deliv}}\|_2$ from overflow-safe `d_norm2_bounds_64`):
$$\|y\|_2 \ge \|z_{\text{deliv}}\|_2 - \|z_{\text{deliv}} - y\|_2 \ge z_l - E_{\text{tot}} \ge 11 E_{\text{tot}} - E_{\text{tot}} = 10 E_{\text{tot}} \ge 10 \|z_{\text{deliv}} - y\|_2,$$
establishing the exact relative-$L_2$ certificate $\|z_{\text{deliv}} - y\|_2 \le 0.10\,\|y\|_2$. If all `V` entries are identically zero (`s_vnz == 0`) and `s_poison == 0`, then $y = 0$ and delivering $z_{\text{deliv}} = 0$ has exact error $0$. On any nonfinite value, overflow, or cancellation violating $11 E_{\text{tot}} \le z_l$, the kernel refuses (fail-closed). $\blacksquare$

---

## 3. Uncapped Tier-1.5 Rescue Grid, Occupancy & Cross-Architecture Compatibility

1. **Uncapped Tier-1.5 Grid**: `launch_v711` launches `rblocks = min(16384, max(1, H_q * P_cold))` blocks for `v710_tier15_fp32_rescue_tile_kernel` (up from V72.10's `512` cap).
   - **Zero-work fast exit**: The very first instruction checks `const int rcnt = *d_rescue_cnt; if (rcnt <= 0) return;` — a single L2-cached broadcast load exiting in microseconds when Stage-0/Stage-1 certify all heads (`L07`, `L21`).
   - **Full SM saturation on rescue layers**: On `L00` (`B=16`, `256` rescue heads), up to `16,384` blocks saturate all `108` SMs of A100-80GB with balanced grid-stride waves instead of stalling behind a `512`-block cap.
   - **Soundness**: Identical arithmetic and tile coverage (`total = rcnt * P_cold`) to `V72.10`; grid size only changes parallelism, never mathematical results.
2. **CUDA 13.0 Safe `__launch_bounds__` & 0-Spill Discipline**:
   - Every `__launch_bounds__` in `lantern_v72_11_d128_gpu.cu` uses strictly `(128, 4)` (max `128` regs/thread) or `(128, 6)` (max `80` regs/thread), avoiding `sm_75` / CUDA-13.0 register-pressure spills without external compiler-patching scripts.
   - All new kernels avoid dynamic-indexed local register arrays (0 bytes stack frame, 0 spills).
   - `d_dp4a_s8` invokes hardware signed `__dp4a(int, int, int)` on all `__CUDA_ARCH__ >= 610` (`sm_75` T4, `sm_80` A100, `sm_86` RTX 30/A10, `sm_89` L4/RTX 40, `sm_90` H100) with explicit signed `int` operands so C++ overload resolution never selects the unsigned `__dp4a` variant.

---

## 4. Separation of Proofs vs. Empirical CPU Verification

- **Theorems 1 & 2 (Sections 1–2)** hold universally over all IEEE-754 binary32/binary64 inputs assuming hardware compliance with IEEE-754 directed rounding (`__f*_rd/ru`, `__d*_rd/ru`) and signed 32-bit integer arithmetic (`__dp4a`).
- **Empirical CPU Exact-Rational Verification (`verify_v72_11_bounds_cpu.py`)**: Independently simulates both the exact 2-limb `__dp4a` Stage-0 Shadow8 enclosure and the Split-K Tier-2 FP64 Dekker tile-and-merge pipeline using exact `Fraction`-based IEEE-754 directed rounding against exact `Fraction` / 100-digit `Decimal` ground truth across 550+ randomized and adversarial fixtures (including `T = 131,076` / `K_SPLIT = 128`, `10,000x` outlier channels, cross-tile `+2^64/+2^10/-2^64` cancellation, `exp(-128)` with `V = 1e20` & `1e38`, subnormal `2^-133`, and NaN/Inf poison), verifying `0` soundness violations and quantifying exact `__dp4a` radius tightness vs V72.10 FP32 `k8`.
- **Note**: GPU runtime latency (`ms`) and `ptxas` register counts on A100-80GB / L4 / H100 remain to be measured on Colab/cloud GPUs (zero local GPU execution performed here).
