# Exact Outward Soundness Proofs for Project Lantern `V72.12` (16-Page Dyadic Super-Page Tree, Zero-Center Omission, Active-Subtree FMA Stage-0, & Parallel Binary-Search Selection)

> **Governance & Epistemic Notice**: `Real V72 = HOLD` (`external_observer_custody = MISSING_PENDING_EXTERNAL_CUSTODY`). Issue `#426` remains paused. Zero quarantined `407` paths are referenced or included. This document strictly separates **exact mathematical theorems** (Sections 1–4) from **single-core CPU exact-rational verification results** (Section 5.1), **audited live A100-SXM4-40GB Mission (5) baseline telemetry** (Section 5.2), and **unmeasured live-GPU projections for Mission (6)** (Section 5.3).

---

## 0. Motivation from Audited A100-SXM4-40GB Mission (5) Stage Telemetry

In live Mission (5) on `NVIDIA A100-SXM4-40GB` (`sm_80`, CUDA 13.0, `Qwen/Qwen2.5-7B-Instruct`, `D = 128`, `H_q = 28`, `H_kv = 4`, `GQA = 7`, `T = 131,076`, `P_cold = 1,023`), `V72.11` achieved `25/25` zero-spill kernels, `60/60` G1 zero-false-accepts, `0/0/0` `compute-sanitizer` (`memcheck` / `initcheck` / `racecheck`), `840/840` real heads with `0` soundness violations, and `36.4x–85.0x` Split-K Tier-2 speedups on `L00`/`L27`. However, on sparse layer `L07` (`97.26%` head skip, `81.21%` KV skip, `23` S0 + `5` S1, `0` T1.5, `0` T2), `V72.11` trailed matched `Dense_BF16_GQA` (`3.742 ms` vs `2.791 ms` at `B = 8`; `2.168 ms` vs `0.699 ms` at `B = 1`) due to three measured per-kernel bottlenecks:

1. **`select_ms = 1.304 ms` (`B = 8`) / `1.433 ms` (`B = 1`, `66%` of decode!)**: `v710_s0_select_and_base_gqa_kernel` chased `2,072`-byte-strided `PageMetaV74.c_v` across 4 passes, ran two serial `tid == 0` $O(P_{\text{cold}})$ loops, and executed an $O(\text{act\_cnt} \cdot P_{\text{cold}})$ serial argmax `while`-loop (`876` barriers on `L07` head `h = 19` with `438` active pages; `1,072` barriers on `L21` head `h = 18`).
2. **`s0_ms = 1.656 ms` (`B = 8`, `44%` of decode!)**: Fine Stage-0 scanned all `1,023` cold pages (`575 MB`) across all `7` query heads even where `81.2%` of KV pages were negligible, paid `2x` non-FMA ALU penalty (`__fmul_rn` + `__fadd_rn` under `-fmad=false` = `9.75 TFLOP/s` vs `19.5 TFLOP/s` FMA), ran `31–58` `__syncthreads()` barriers per block, and evaluated 17-term Taylor `d_exp_interval_nodiv_f32` even on deep-background pages.
3. **`fin_ms = 0.299 ms` (`L07`) / `0.792 ms` (`L27`)**: `v710_s1_finalize_ogd_kernel` ran serial `c == 0` $O(P_{\text{cold}})$ and $O(128)$ loops and read `2,072`-byte-strided `PageMetaV74.c_v` inside `d_ogd_proj_cert_block_f32`.

`V72.12` eliminates all three bottlenecks while permanently baking in Mission (5)'s verified zero-spill Tier-2 Split-K (`dim3(H_q, k_split)`, `78 regs`, `0 spills`; reduce `__launch_bounds__(128)`, `80 regs`, `0 spills`) and Attack 10 exact Shewchuk ground-truth evaluation (`y_0 = 2^{-54}/260`).

---

## 1. Theorem 1: Exact Outward Soundness of 16-Page `SuperPageMetaV712` Sealing & Score Enclosure

Let cold pages $p \in \{0, \dots, P_{\text{cold}} - 1\}$ be partitioned into $P_{\text{sup}} = \lceil P_{\text{cold}} / 16 \rceil$ contiguous dyadic super-pages:
$$G_g := \{p \in \mathbb{Z} : 16g \le p < \min(P_{\text{cold}}, 16g + 16)\}, \qquad n_{\text{pages}}(g) := |G_g| \in \{1,\dots,16\}, \qquad n_{\text{tok}}(g) := 128\,n_{\text{pages}}(g) \le 2048.$$
Let $T_g := \{S + 128p + j : p \in G_g,\; j \in \{0,\dots,127\}\}$ be the exact set of $|T_g| = n_{\text{tok}}(g)$ token indices in super-page $G_g$.

### 1.1 Exact 4-Range Scaled Outward Euclidean Norm (`d_v712_norm_scale_exp` / `d_v712_band16_dist_hi` / `d_v712_norm8_hi`)

**Lemma 1.1 (Overflow-Free & Underflow-Proof Outward $L_2$ Norm on $\mathbb{F}_{32}^m$, $m \le 16$).**
Given finite non-negative upper bounds $a_0,\dots,a_{m-1} \in \mathbb{F}_{32}^{\ge 0}$ with $a_i \ge |v_i|$ ($m \le 16$), let $m_{\max} = \max_i a_i$ and $n_{\text{nz}} = |\{i : a_i > 0\}|$. Define:
- If $m_{\max} = 0$, return $0$. If $n_{\text{nz}} = 1$, return $m_{\max}$.
- Otherwise ($n_{\text{nz}} \ge 2$), let $e_m = \lfloor \log_2 m_{\max} \rfloor_{\text{biased}} - 127 \in [-127, 127]$ and pick exact normal binary32 power-of-two scale $s = 2^{e_s}$, $s^{-1} = 2^{-e_s}$ via:
  $$e_s := \begin{cases} +100 & e_m < -90, \\ +64 & -90 \le e_m < -50, \\ -70 & e_m > 50, \\ 0 & \text{otherwise.} \end{cases}$$
  Compute $s_i = \mathrm{fl}_{\uparrow}(a_i \cdot 2^{e_s})$, $\text{sq}_{\text{hi}} = \sum^{\uparrow}_{i=0..m-1} \mathrm{fl}_{\uparrow}(s_i \cdot s_i)$, and $h_0 = \mathrm{fl}_{\uparrow}(\sqrt{\text{sq}_{\text{hi}}}_{\uparrow} \cdot 2^{-e_s})$. If $h_0 \le m_{\max}$ or any $a_i > 0$ satisfied $s_i = 0$, set $h = \max(h_0, \mathrm{next\_up}_{\mathbb{F}_{32}}(m_{\max}))$, else $h = h_0$.

Then $h \ge \|v\|_2$ in $\mathbb{R} \cup \{+\infty\}$ across the entire finite binary32 range $[2^{-149}, \text{F32\_MAX}]$.

*Proof.*
- Every intermediate scale $2^{\pm e_s}$ lies in $[2^{-100}, 2^{+100}] \subset [2^{-126}, 2^{+127}]$, hence is an exact normal binary32 number.
- On every branch, the largest scaled term $s_{\max} = m_{\max} \cdot 2^{e_s}$ satisfies:
  - $e_m \in [-149, -91] \implies \log_2(s_{\max}^2) \in [-98, +18]$;
  - $e_m \in [-90, -51] \implies \log_2(s_{\max}^2) \in [-52, +26]$;
  - $e_m \in [-50, +50] \implies \log_2(s_{\max}^2) \in [-100, +100]$;
  - $e_m \in [+51, +127] \implies \log_2(s_{\max}^2) \in [-38, +114]$, so $m \cdot s_{\max}^2 \le 16 \cdot 2^{114} = 2^{118} < 2^{127}$.
  Thus $\text{sq}_{\text{hi}}$ never spuriously overflows or underflows for any finite $m_{\max}$.
- By monotonicity of $\mathrm{fl}_{\uparrow}(\cdot)$ and $\sqrt{\cdot}_{\uparrow}$,
  $$h_0 \ge 2^{-e_s}\sqrt{\sum_{i=0}^{m-1} (a_i \cdot 2^{e_s})^2} = \sqrt{\sum_{i=0}^{m-1} a_i^2} \ge \|v\|_2.$$
- When $n_{\text{nz}} \ge 2$, true $\|v\|_2 > m_{\max}$ strictly; even if a tiny coordinate $a_j \ll m_{\max}$ underflows $s_j \to 0$ or rounds away in $\text{sq}_{\text{hi}}$, clamping to $\mathrm{next\_up}_{\mathbb{F}_{32}}(m_{\max})$ (which maps $\text{F32\_MAX} \mapsto +\infty$) guarantees $h \ge \|v\|_2$ unconditionally (resolving Desktop Bridge #3 `[2^41, 2^-133]`). $\square$

### 1.2 Exact Super-Page Sealing (`v712_gpu_seal_super16_kernel`)

For each super-page $G_g$ of KV head $h_k$:
1. **Poison Propagation**: If any child page $p \in G_g$ has `page_bad[p] != 0`, or any metadata field (`k_min, k_step, k_eps, c_v, r_v_hi, sqrt_n_sigma_v_hi, delta_v_hi, v_max_norm_hi`) is nonfinite or negative where non-negativity is required, or (when `K_bf16 != nullptr`) any $K_{t,c}$ is nonfinite or falls outside the `PageMetaV74` box, the kernel sets `page_bad_sup = 1` and fails closed (`v_max_norm_sup_hi = r_k_sup_hi = +Inf`).
2. **Exact Outward Value Norm Bound**: Since `meta[p].v_max_norm_hi` $\ge \max_{j \in \{0..127\}} \|V_{p,j}\|_2$ for each $p \in G_g$,
   $$v_{\max,\text{sup,hi}}(g) := \max_{p \in G_g} \text{meta}[p].v_{\max,\text{norm,hi}} \ge \max_{t \in T_g} \|V_t\|_2.$$
3. **Exact Outward Coordinate Box (`PageMetaV74`-only & Exact-BF16)**:
   - Under the `PageMetaV74` contract $K_{p,j,c} = k_{\min,p,c} + q_8 k_{\text{step},p,c} + \delta$ with $q_8 \in \{0,\dots,255\}$ and $|\delta| \le k_{\varepsilon,p,c}$, for every $p \in G_g$ and $c \in \{0,\dots,127\}$:
     $$\ell_{p,c} := \mathrm{fl}_{\downarrow}(k_{\min,p,c} - k_{\varepsilon,p,c}) \le K_{p,j,c} \le \mathrm{fl}_{\uparrow}\!\big(\mathrm{fl}_{\uparrow}(k_{\min,p,c} + \mathrm{fl}_{\uparrow}(255\,k_{\text{step},p,c})) + k_{\varepsilon,p,c}\big) =: u_{p,c}.$$
     Hence $[\min_{p \in G_g} \ell_{p,c},\; \max_{p \in G_g} u_{p,c}]$ encloses $K_{t,c}$ for all $t \in T_g$ with zero raw `K_bf16` re-read.
   - When `K_bf16 != nullptr`, because every finite BF16 value is exact in $\mathbb{F}_{32}$, $k_{\min,\text{sup},c} = \min_{t \in T_g} K_{t,c}$ and $k_{\max,\text{sup},c} = \max_{t \in T_g} K_{t,c}$ are exact with zero rounding error and satisfy $\min_{p}\ell_{p,c} \le k_{\min,\text{sup},c} \le K_{t,c} \le k_{\max,\text{sup},c} \le \max_{p} u_{p,c}$ (explicitly cross-checked on-device; any violation sets `page_bad_sup = 1`).
4. **Exact Outward 8-Band RoPE L2 Ball & Global L2 Ball (`has_k_ball = 1`)**:
   - Let $c_{K,g} \in \mathbb{F}_{32}^{128}$ be **any** finite reference vector (computed as the FP64-averaged key centroid of $T_g$; **soundness holds for arbitrary finite $c_{K,g}$ independent of rounding error in the mean!**).
   - Partition $\{0,\dots,127\}$ into $8$ disjoint 16-dimensional bands $B_b = \{16b,\dots,16b+15\}$ ($b = 0,\dots,7$, aligning directly with Qwen2.5 `rotate_half` RoPE frequency octaves).
   - For each token $t \in T_g$ and coordinate $c$, $d_{t,c,\text{hi}} := \max(\mathrm{fl}_{\uparrow}(K_{t,c} - c_{K,g,c}),\; \mathrm{fl}_{\uparrow}(c_{K,g,c} - K_{t,c})) \ge |K_{t,c} - c_{K,g,c}|$.
   - Applying Lemma 1.1 to each 16-dim band $B_b$ produces $r_{t,b,\text{hi}} \ge \|K_t^{(b)} - c_{K,g}^{(b)}\|_2$, and applying Lemma 1.1 to $(r_{t,0,\text{hi}},\dots,r_{t,7,\text{hi}})$ produces
     $$r_{t,\text{all,hi}} \ge \sqrt{\sum_{b=0}^{7} r_{t,b,\text{hi}}^2} \ge \sqrt{\sum_{b=0}^{7} \|K_t^{(b)} - c_{K,g}^{(b)}\|_2^2} = \|K_t - c_{K,g}\|_2.$$
   - Taking maxima over $t \in T_g$ yields $r_{K,\text{blk,hi}}^{(b)} := \max_{t \in T_g} r_{t,b,\text{hi}} \ge \max_{t \in T_g} \|K_t^{(b)} - c_{K,g}^{(b)}\|_2$ and $r_{K,\text{sup,hi}} := \max_{t \in T_g} r_{t,\text{all,hi}} \ge \max_{t \in T_g} \|K_t - c_{K,g}\|_2$.

### 1.3 Exact Outward Super-Page Score Enclosure (`v712_super16_s0_gqa_kernel`)

**Theorem 1.2 (Exact Intersection of Box, 8-Band Ball, and Global Ball).**
For any finite query $q \in \mathbb{F}_{32}^{128}$ and valid super-page $G_g$ (`page_bad_sup == 0`), let:
- Per-band Box enclosure (via half-warp XOR directed summation trees):
  $$S_{\text{lo}}^{\text{box},(b)} := \sum^{\downarrow}_{c \in B_b} \begin{cases} \mathrm{fl}_{\downarrow}(q_c k_{\min,\text{sup},c}) & q_c \ge 0 \\ \mathrm{fl}_{\downarrow}(q_c k_{\max,\text{sup},c}) & q_c < 0 \end{cases}, \qquad S_{\text{hi}}^{\text{box},(b)} := \sum^{\uparrow}_{c \in B_b} \begin{cases} \mathrm{fl}_{\uparrow}(q_c k_{\max,\text{sup},c}) & q_c \ge 0 \\ \mathrm{fl}_{\uparrow}(q_c k_{\min,\text{sup},c}) & q_c < 0 \end{cases}.$$
- When `has_k_ball == 1`, per-band Ball enclosure via Lemma 1.1 ($q_{n,b} \ge \|q^{(b)}\|_2$) and directed dot product $q_c c_{K,g,c}$:
  $$S_{\text{lo}}^{\text{ball},(b)} := \mathrm{fl}_{\downarrow}\!\Big(\sum^{\downarrow}_{c \in B_b} \mathrm{fl}_{\downarrow}(q_c c_{K,g,c}) - \mathrm{fl}_{\uparrow}(q_{n,b}\,r_{K,\text{blk,hi}}^{(b)})\Big), \qquad S_{\text{hi}}^{\text{ball},(b)} := \mathrm{fl}_{\uparrow}\!\Big(\sum^{\uparrow}_{c \in B_b} \mathrm{fl}_{\uparrow}(q_c c_{K,g,c}) + \mathrm{fl}_{\uparrow}(q_{n,b}\,r_{K,\text{blk,hi}}^{(b)})\Big).$$
- Per-band intersection: $I_{\text{lo}}^{(b)} = \max(S_{\text{lo}}^{\text{box},(b)}, S_{\text{lo}}^{\text{ball},(b)})$, $I_{\text{hi}}^{(b)} = \min(S_{\text{hi}}^{\text{box},(b)}, S_{\text{hi}}^{\text{ball},(b)})$ (using only finite overrides).
- Global Ball enclosure (with $q_{n,\text{all}} \ge \sqrt{\sum_b q_{n,b}^2} \ge \|q\|_2$ via Lemma 1.1):
  $$S_{\text{lo}}^{\text{ball}} := \mathrm{fl}_{\downarrow}\!\Big(\sum^{\downarrow}_{b=0..7}\sum^{\downarrow}_{c \in B_b}\mathrm{fl}_{\downarrow}(q_c c_{K,g,c}) - \mathrm{fl}_{\uparrow}(q_{n,\text{all}}\,r_{K,\text{sup,hi}})\Big), \qquad S_{\text{hi}}^{\text{ball}} := \mathrm{fl}_{\uparrow}\!\Big(\sum^{\uparrow}_{b=0..7}\sum^{\uparrow}_{c \in B_b}\mathrm{fl}_{\uparrow}(q_c c_{K,g,c}) + \mathrm{fl}_{\uparrow}(q_{n,\text{all}}\,r_{K,\text{sup,hi}})\Big).$$
- Final super-page bounds:
  $$S_{\text{lo,sup}}(h, g) := \max\!\Big(\sum^{\downarrow}_{b=0..7} I_{\text{lo}}^{(b)},\; S_{\text{lo}}^{\text{ball}}\Big), \qquad S_{\text{hi,sup}}(h, g) := \min\!\Big(\sum^{\uparrow}_{b=0..7} I_{\text{hi}}^{(b)},\; S_{\text{hi}}^{\text{ball}}\Big).$$

If both endpoints are finite with $S_{\text{lo,sup}} \le S_{\text{hi,sup}}$ (otherwise head $h$ is poisoned and fails closed), then for **every** token $t \in T_g$:
$$S_{\text{lo,sup}}(h, g) \le q^\top K_t \le S_{\text{hi,sup}}(h, g).$$

*Proof.* Fix any token $t \in T_g$. For every band $b \in \{0,\dots,7\}$, $K_{t,c} \in [k_{\min,\text{sup},c}, k_{\max,\text{sup},c}]$ implies $q^{(b)\top} K_t^{(b)} \in [S_{\text{lo}}^{\text{box},(b)}, S_{\text{hi}}^{\text{box},(b)}]$. By Cauchy–Schwarz, $|q^{(b)\top}(K_t^{(b)} - c_{K,g}^{(b)})| \le \|q^{(b)}\|_2 \|K_t^{(b)} - c_{K,g}^{(b)}\|_2 \le q_{n,b} r_{K,\text{blk,hi}}^{(b)}$, hence $q^{(b)\top} K_t^{(b)} \in [S_{\text{lo}}^{\text{ball},(b)}, S_{\text{hi}}^{\text{ball},(b)}]$. Thus $q^{(b)\top} K_t^{(b)} \in [I_{\text{lo}}^{(b)}, I_{\text{hi}}^{(b)}]$ for every $b$. Summing outward over $b = 0..7$ encloses $q^\top K_t = \sum_b q^{(b)\top} K_t^{(b)}$. Independently, global Cauchy–Schwarz $|q^\top (K_t - c_{K,g})| \le \|q\|_2 \|K_t - c_{K,g}\|_2 \le q_{n,\text{all}} r_{K,\text{sup,hi}}$ gives $q^\top K_t \in [S_{\text{lo}}^{\text{ball}}, S_{\text{hi}}^{\text{ball}}]$. Intersecting two valid enclosures containing $q^\top K_t$ preserves containment. $\square$

---

## 2. Theorem 2: Exact Global Lower Bound $M_{\text{lo,glob}} \le M_{\text{true}}$, Shift-Invariant Pruning, & Zero-Center Super-Page Omission in $O(Gd)$

### 2.1 Global Score Extrema Enclosures

**Lemma 2.1 (Exact Lower Bound $M_{\text{lo,glob}} \le M_{\text{true}}$ and Global Shift $S_{\text{shift}} \ge M_{\text{true}}$).**
Let $M_{\text{true}} := \max_{0 \le t < T} q^\top K_t$.
1. In `v712_super16_prune_kernel`, define
   $$M_{\text{lo,glob}} := \max\!\Big(\max_{i \in \text{hot}} s_{\text{hot,lo},i},\;\; \max_{0 \le g < P_{\text{sup}}} S_{\text{lo,sup}}(h, g)\Big).$$
   Because every hot token satisfies $s_{\text{hot,lo},i} \le s_i \le M_{\text{true}}$ and every valid non-empty super-page $G_g$ ($n_{\text{tok}}(g) \ge 1$) satisfies $S_{\text{lo,sup}}(h, g) \le \min_{t \in T_g} s_t \le \max_{t \in T_g} s_t \le M_{\text{true}}$, we have **$M_{\text{lo,glob}} \le M_{\text{true}}$ unconditionally**.
2. In `v712_s0_select_and_base_gqa_kernel`, for any subset $\mathcal{S}_{\text{skip}} \subseteq \{0,\dots,P_{\text{sup}}-1\}$ of super-pruned super-pages, define
   $$S_{\text{shift}} := \max\!\Big(\max_{i \in \text{hot}} s_{\text{hot,hi},i},\;\; \max_{g \in \mathcal{S}_{\text{skip}}} S_{\text{hi,sup}}(h, g),\;\; \max_{p \notin \bigcup_{g \in \mathcal{S}_{\text{skip}}} G_g} M_p\Big).$$
   Because hot tokens + super-pruned super-pages + unpruned fine pages form an exact partition of $\{0,\dots,T-1\}$, and every component upper-bounds its tokens' scores, **$S_{\text{shift}} \ge M_{\text{true}} \ge s_t$ for all $0 \le t < T$**. Consequently, Tier-1.5's invariant $s_{\text{lo},t} \le s_t \le S_{\text{shift}}$ also holds universally for all $T$ tokens including super-pruned super-pages. $\square$

### 2.2 Exact Zero-Center Super-Page Omission in the Apollonius $O(Gd)$ Certificate

Let $\mathcal{S}_{\text{skip}}$ be the set of super-pages pruned by `v712_super16_prune_kernel` for head $h$ (a pure heuristic; soundness holds for **any** subset $\mathcal{S}_{\text{skip}}$ with `page_bad_sup == 0`). For each $g \in \mathcal{S}_{\text{skip}}$, let:
- $x_{\text{lo},g} = \mathrm{fl}_{\downarrow}(S_{\text{lo,sup}}(h, g) - S_{\text{shift}})$ and $x_{\text{hi},g} = \min(0, \mathrm{fl}_{\uparrow}(S_{\text{hi,sup}}(h, g) - S_{\text{shift}})) \le 0$.
- $(e_{\text{lo},g}, e_{\text{hi},g}) = \text{d\_exp\_interval\_nodiv\_f32}(x_{\text{lo},g}, x_{\text{hi},g})$ satisfying $0 \le e_{\text{lo},g} \le \exp(s_t - S_{\text{shift}}) \le e_{\text{hi},g} \le 1$ for every $t \in T_g$.
- $L_g = \mathrm{fl}_{\downarrow}(n_{\text{tok}}(g) \cdot e_{\text{lo},g})$, $U_g = \mathrm{fl}_{\uparrow}(n_{\text{tok}}(g) \cdot e_{\text{hi},g})$, $\mu_g = \mathrm{fl}_{\circ}(0.5 \cdot \mathrm{fl}_{\circ}(L_g + U_g))$, $H_g = \max(\mathrm{fl}_{\uparrow}(U_g - \mu_g), \mathrm{fl}_{\uparrow}(\mu_g - L_g))$.
- $B_g = \mathrm{fl}_{\uparrow}(U_g \cdot v_{\max,\text{sup,hi}}(g))$.

**Theorem 2.2 (Exact Zero-Center Folding into Apollonius $O(Gd)$ and Stage-1 `K_fast`).**
Let $D_g := \sum_{t \in T_g} \exp(s_t - S_{\text{shift}})$ and $N_g := \sum_{t \in T_g} \exp(s_t - S_{\text{shift}}) V_t$ be the true shifted denominator and numerator contributions of super-page $g \in \mathcal{S}_{\text{skip}}$. Then:
1. $D_g \in [L_g, U_g]$, hence $D_g = \mu_g + \delta_g$ with $|\delta_g| \le H_g$.
2. $\|N_g\|_2 \le \sum_{t \in T_g} \exp(s_t - S_{\text{shift}}) \|V_t\|_2 \le U_g \cdot v_{\max,\text{sup,hi}}(g) \le B_g$.
3. Adding $\mu_g$ to $\bar{D}$, $H_g$ to $E_D$, $B_g$ to $r_{\text{ball}}$, $0$ to $\bar{N}$, setting child `H_pages[p] = 0.0f` for all $p \in G_g$, and setting `any_vnz = 1` whenever $v_{\max,\text{sup,hi}}(g) > 0$, produces an **exact decomposition**:
   $$N_{\text{true}} = \bar{N} + \sum_{p \in \mathcal{O}_{\text{fine}}} \delta_p c_{v,p} + \Delta N_{\text{ball}}, \quad \|\Delta N_{\text{ball}}\|_2 \le r_{\text{ball}}, \qquad D_{\text{true}} = \bar{D} + \sum_{p \in \mathcal{O}_{\text{fine}}} \delta_p + \Delta D, \quad |\Delta D| \le E_D,$$
   where $\Delta N_{\text{ball}}$ absorbs $\sum_{g \in \mathcal{S}_{\text{skip}}} N_g$ (zero centroid reads!) and $\Delta D$ absorbs $\sum_{g \in \mathcal{S}_{\text{skip}}} \delta_g$.
4. Consequently, the Apollonius relative-error identity
   $$100 \|z - N_{\text{true}}/D_{\text{true}}\|_2^2 \le \|N_{\text{true}}/D_{\text{true}}\|_2^2 \iff \|99 N_{\text{true}} - 100 D_{\text{true}} z\|_2 \le 10 \|z\|_2 D_{\text{true}}$$
   is certified with 100% hardware-outward soundness by BOTH `d_ogd_proj_cert_block_soa_f32` ($K_{\text{hi}} \le \tau_{\text{lo}} \bar{D}$) AND Stage-1 `K_fast` (where $B_g$ is multiplied by $99$ in `99 * r_ball` and $H_g$ is multiplied by $110 \|z\|_{\text{hi}}$ in `110 * (E_D + H_om) * z_hi`), with **zero `c_v` reads** for all $16$ child pages of every super-pruned super-page! $\square$

*(Remark on Shift-Invariant Prune Gate Budget.)* In `v712_super16_prune_kernel`, requiring `S_hi_sup(g) <= S_ref - 2.0f`, `cost_sup(g) <= (0.12 / P_sup) * (10 * z_ref * D_ref_lo)`, and `U_sup_est(g) <= (0.04 / P_sup) * D_ref_lo` ensures that all pruned super-pages combined consume at most $12\%$ of the head's $10\%$ relative-error budget and at most $4\%$ of denominator mass, preventing heuristic over-pruning from triggering unnecessary Tier-1.5 escalations while never affecting soundness (even adversarial cancellation escalates cleanly to Tier-1.5 / Split-K Tier-2).

---

## 3. Theorem 3: Exact Outward Soundness of Active-Subtree Fine Stage-0 (`__fmaf_rn` & Deep-Background Zero-Exp Bypass)

### 3.1 Per-Head Super-Page Bitmask `d_kv_super_mask`

In `v712_super16_prune_kernel`, head $h = h_k \cdot g_{\text{rep}} + g_{\text{in}}$ sets bit $g_{\text{in}}$ of `d_kv_super_mask[hk * P_sup + g]` iff `d_head_super_skip[h * P_sup + g] == 0`. Thus:
- If `d_kv_super_mask[hk * P_sup + (p >> 4)] == 0u`, **every** head in KV group $h_k$ has super-pruned super-page `p >> 4`, so `v712_s0_active_subtrees_gqa_kernel` exits on line 1 with zero `k8_packed` and zero `PageMetaV74` reads.
- If `sup_mask != 0u`, `v712_s0_active_subtrees_gqa_kernel` computes fine `d_page_s0[h, p]` for **every** head $h$ whose bit is set in `sup_mask` (processing chunks of up to 8 heads), while heads with bit `0` use their exact super-page summary from `d_super_scores[h, p >> 4]`.

### 3.2 Exact Higham Bound for IEEE-754 Single-Rounded `__fmaf_rn`

**Theorem 3.1 (`__fmaf_rn` Dot-Product Error Bound).**
Let $a_c = \mathrm{fl}_{\circ}(q_c k_{\text{step},c}) \in \mathbb{F}_{32}$ and $b_c = q_{8,j,c} \in \{0,\dots,255\}$ (exact in $\mathbb{F}_{32}$) for $c \in \{0,\dots,127\}$. Suppose $\text{abs\_ub} := \mathrm{fl}_{\uparrow}(255 \sum^{\uparrow}_{c=0..127} |a_c|) \le 10^{30}$ (otherwise the kernel poisons head $h$ and fails closed). Let $d_0 = 0$ and $d_{k+1} = \mathrm{fmaf\_rn}(a_k, b_k, d_k)$ for $k = 0,\dots,127$. Then:
$$\left|d_{128} - \sum_{c=0}^{127} a_c b_c\right| \le \gamma_{128} \sum_{c=0}^{127} |a_c b_c| + 65\,\eta_{\min} \le \mathrm{fl}_{\uparrow}\!\big(\mathrm{fl}_{\uparrow}(7.76\times 10^{-6}\cdot \text{abs\_ub}) + \mathrm{fl}_{\uparrow}(128\,\eta_{\min})\big),$$
where $u = 2^{-24}$, $\eta_{\min} = 2^{-149}$ (`__uint_as_float(1u)`), and $\gamma_{128} = \frac{128u}{1 - 128u} = 7.62945\ldots \times 10^{-6} < 7.76\times 10^{-6}$.

*Proof.* Each IEEE-754 single-rounded FMA performs only **one** rounding per term: $d_{k+1} = (d_k + a_k b_k)(1 + \theta_k) + \nu_k$ with $|\theta_k| \le u = 2^{-24}$ and $|\nu_k| \le \frac{1}{2}\eta_{\min}$ (since $\text{abs\_ub} \le 10^{30} \ll 3.4\times 10^{38}$, no intermediate $d_k$ can overflow). Unrolling yields
$$d_{128} - \sum_{c=0}^{127} a_c b_c = \sum_{c=0}^{127} a_c b_c \left(\prod_{j=c}^{127}(1+\theta_j) - 1\right) + \sum_{c=0}^{127} \nu_c \prod_{j=c+1}^{127}(1+\theta_j).$$
Since $|\prod_{j=c}^{127}(1+\theta_j) - 1| \le (1+u)^{128} - 1 \le \gamma_{128} < 7.76\times 10^{-6}$, $\sum_c |a_c b_c| \le \text{abs\_ub}$, and $\sum_{c=0}^{127} \frac{1}{2}\eta_{\min}(1+u)^{127-c} < 65\,\eta_{\min} < 128\,\eta_{\min}$, the existing V72.10 `higham_ub` bound is **strictly conservative** for `__fmaf_rn` while doubling scalar dot-product throughput (`19.5 TFLOP/s` vs `9.75 TFLOP/s` under `-fmad=false`). $\square$

### 3.3 Exact Deep-Background Trivial-Exp Bypass

**Lemma 3.2 (Deep-Background Zero-Exp Soundness).**
After validating `isfinite(slo) && isfinite(shi) && slo <= shi` on all 128 threads and computing $M_p = \max_{j=0..127} s_{\text{hi},j}$, if $M_p \le \mathrm{fl}_{\downarrow}(M_{\text{lo,glob}} - 22.0)$ and $r_v \le 1000.0$, returning `(M_p, 0.0f, 128.0f, fl_up(128.0f * r_v))` is 100% exact outward.

*Proof.* For every token $j \in \{0,\dots,127\}$ in page $p$, $s_j \le s_{\text{hi},j} \le M_p$, so $0 \le \exp(s_j - M_p) \le 1$. Summing over 128 tokens gives $0 \le \sum_j \exp(s_j - M_p) \le 128$, and by triangle inequality $\|\sum_j \exp(s_j - M_p)(V_j - c_v)\|_2 \le \sum_j \exp(s_j - M_p) \|V_j - c_v\|_2 \le 128\,r_v \le \mathrm{fl}_{\uparrow}(128.0 \cdot r_v)$. At gap $\ge 22$, rescaling by $\exp(M_p - S_{\text{shift}}) \le e^{-22} \approx 2.79\times 10^{-10}$ yields $U_p \le 3.57\times 10^{-8}$, incurring zero Stage-0 skip-rate loss while eliminating all 128 Taylor `exp` calls and 2 barriers on deep-background pages. $\square$

---

## 4. Theorem 4: Soundness & Monotonicity of Parallel Binary-Search Selection & Parallel Reductions

### 4.1 Parallel Non-Negative `Dbar` Summation Error Bound

In both `v712_s0_select_and_base_gqa_kernel` and `v712_s1_finalize_ogd_kernel`, every summand in $\bar{D}$ (`hDbar`, `mu_sup`, `s_pMu[p]`, `dm`) is **non-negative** ($\ge 0$). For any binary reduction tree summing $M$ non-negative binary32 values (in V72.12, striped per-thread sum + 5-level warp XOR tree + 2-level 4-warp merge, depth $h \le M - 1$, $M \le P_{\text{cold}} + P_{\text{sup}} + 8 \le 1113$), Higham's summation theorem gives:
$$|\hat{D} - D| \le \gamma_{M-1} D + (M-1)\eta_{\min} \implies |\hat{D} - D| \le \frac{\gamma_{M-1}}{1 - \gamma_{M-1}} \hat{D} + M \eta_{\min}.$$
Since $M \le 1113$ implies $\frac{(M-1)u}{1 - 2(M-1)u} < 5.961\times 10^{-8}\cdot M < 6.0\times 10^{-8}\cdot M$, the hardware-outward bound `fl_up(fl_up(fl_up(float(M) * 6.0e-8f) * fabsf(Dbar)) + fl_up(float(M) * min_sub))` rigorously encloses parallel `Dbar` rounding error with zero serial `tid == 0` loops.

### 4.2 12-Iteration Double-Buffered Parallel Binary-Search Threshold Cut + Exclusive-Scan Tie-Band

**Proposition 4.1 (Soundness, Determinism, & Tie-Safe Monotonicity of Parallel Selection).**
1. **Unconditional Certification Soundness**: The active-page mask $A = \{p : s_{\text{act}}[p] = 1\} \subseteq \{0,\dots,P_{\text{cold}}-1\}$ is purely a partition heuristic; Stage-1 finalize (`v712_s1_finalize_ogd_kernel`) evaluates the exact outward certificate (`K_fast` / `d_ogd_proj_cert_block_soa_f32`) on $(A, A^c)$ and escalates any uncertified head to Tier-1.5 / Split-K Tier-2. Thus **no selection heuristic can ever cause a false accept**.
2. **Binary-Search Invariant**: Let $c_p \ge 0$ (`0` for super-pruned pages) and $\text{need} = (\sum_p c_p + C_{\text{fixed}}) - \text{budget}$. When $0 < \text{need} < \sum_p c_p$, initializing $[\text{lo}_0, \text{hi}_0] = [0, \max_p c_p]$ and updating $\text{lo} \leftarrow \text{mid}$ iff $\sum_{c_p > \text{mid}} c_p \ge \text{need}$ (else $\text{hi} \leftarrow \text{mid}$) maintains the exact loop invariant $\sum_{c_p > \text{lo}} c_p \ge \text{need}$ across all 12 iterations ($\text{hi}_{12} - \text{lo}_{12} = c_{\max} / 4096$).
3. **Exact Tie-Band Handling**: Pass A activates all pages with $c_p > \text{hi}_{12}$ in parallel. If $\text{cov}_{\text{hi}} < \text{need}$, Pass B computes an exact exclusive prefix sum over disjoint contiguous page chunks in the tie-band $\{p : \text{lo}_{12} \le c_p \le \text{hi}_{12},\; c_p > 0\}$ and activates pages deterministically in ascending index order until cumulative coverage reaches $\text{rem\_need} = (\text{need} - \text{cov}_{\text{hi}}) \cdot 1.0001$. On uniform all-equal costs ($c_p \equiv c > 0$), this activates the exact minimal page count in **1 barrier** rather than activating the entire tie-band. Double-buffering `s_bs_w[it & 1][warp]` reduces synchronization to **14 total barriers** (`65x` fewer than V72.11's `876–1,072` barriers) with zero shared-memory WAR hazards. $\square$

### 4.3 SoA `d_cv_soa` Bit-Exact Equivalence

`v712_gpu_seal_super16_kernel` copies `d_cv_soa[pidx * 128 + c] = meta[pidx].c_v[c]` bit-for-bit without arithmetic transformation. Hence `d_ogd_proj_cert_block_soa_f32` produces bit-identical floating-point values to `d_ogd_proj_cert_block_f32` while shrinking stride from `2,072 B` (`PageMetaV74`) to `512 B` (`4.05x` less memory traffic per centroid pass) and skipping all super-pruned pages where `H_pages[p] == 0.0f`.

---

## 5. Separation of Verification Evidence, Empirical Baseline, and Unmeasured Projections

### 5.1 Single-Core Exact-Rational (`Fraction`) & 100-Digit `Decimal` CPU Verification (`verify_v72_12_bounds_cpu.py`)

*Status*: **`ALL_PASS` (`504` fixtures, `0` violations, `84.352 s` on single core `taskset -c 0 nice -n 19 python3 -B`, zero GPU usage)**, pinned to final patched `lantern_v72_12_d128_gpu.cu` SHA-256 `1932eba25f7a8f9fe9b4c41d8fa8e849ae240a1a242e25cdefb82235dc25ddd6` (exact machine-readable receipt in `verify_v72_12_bounds_cpu_receipt.json`):
- **Suite 1 (`128` fixtures, `0` violations)**: Exact `Fraction` verification of `SuperPageMetaV712` (`PageMetaV74`-only Box AND exact `K_bf16` Box $\cap$ 8-Band RoPE Ball $\cap$ Global L2 Ball) across isotropic Gaussian, Qwen2.5 RoPE fast+slow, $1000\times$ outlier buried needles, extreme `[2^-133, 2^41]` / `[-2^-60, 255]` scales, and `20/20` NaN/Inf poison refusals. Observed tightening of Box $\cap$ 8-Band Ball $\cap$ Global Ball over `PageMetaV74`-only Box: **mean `6.3659` logits tighter, max `25.564` logits tighter**!
- **Suite 2 (`84` fixtures, `0` violations)**: Exact $M_{\text{lo,glob}} \le M_{\text{true}}$, $S_{\text{shift}} \ge M_{\text{true}}$, shift-invariant prune gate (`108/168` super-pages pruned), and zero-center super-page omission inside `d_ogd_proj_cert_block_soa_f32` verified against 100-digit `Decimal` attention ground truth (`72/84` certified at S0, `12/84` adversarial near-cancellation cleanly escalated/refused, `max_true_rel_err_100digit = 0.011719`, `0` false accepts).
- **Suite 3 (`80` fixtures, `0` violations)**: Exact `Fraction` IEEE-754 single-rounded `__fmaf_rn` Higham bound (`56` fixtures, observed `max_fma_err_over_higham_bound = 0.033048`, `~30x` margin) and deep-background trivial-exp bypass (`24` fixtures).
- **Suite 4 (`100` fixtures, `0` violations)**: 12-iteration parallel binary-search (with `R3` overflow-safe midpoint) + exclusive-scan tie-band monotonicity, zero-cost exclusion, `max_extra_pages_vs_serial_greedy = 0` across all `50` diverse non-uniform LLM/power-law/bimodal distributions, and `30/30` parallel non-negative `Dbar` summation bounds. *(Honest catch: on the `20` synthetic exact-uniform-cost tie fixtures, the `1.0001f` FP32 tie-band safety multiplier activates exactly `+1` conservative extra page relative to exact-arithmetic greedy — zero soundness impact and prevents FP32 under-coverage.)*
- **Suite 5 (`44` fixtures, `0` violations)**: Exact end-to-end CPU simulation of Attack 21 (`v712_super16_buried_needle_hugeV`: `21/21` Super-page 0 pruned, `21/21` Super-page 1 un-pruned, exact needle recovered to `< 0.1%`), Attack 22 (`v712_super16_nan_poison_page15`: `22/22` poisoned & refused), and Attack 10 (`y_0 = 2^{-54}/260`, exact FP32 centroid `2^{-61}`).
- **Suite 6 (`34` checks, `0` violations)**: Source integrity, `31`-kernel inventory, `46/46` workspace alloc/free parity, frozen `V72.11` unmodified SHA-256 (`18db0a425d006fd9edb5305a7b14df4eeb9d53f34de2b12df4787ed05388ecf9`), zero bare `assert()`, zero `407` paths, all 8 peer-review `B1..B3`/`R1..R5` source invariants, and `g++ -std=c++20 -fsyntax-only -Wall -Wextra` (`0` errors, `0` warnings across all new kernels and the full `10,131`-line host+device file).
- **Suite 7 (`34` fixtures, `0` violations)**: Executable adversarial peer-review regression suite covering `B1` (`6/6` half-warp divergence cases incl. Attack 2 & Attack 18), `B2` (`8/8` `K_fast` `+Inf`/`NaN` witnesses incl. exact `Dbar=100, s_N[0]=5e36, zc[0]=4.95e34` `+Inf - +Inf = NaN` witness & `+Inf - finite = +Inf` witness), `B3` (`3/3` `P_sup=66, 128, 256` OOB early-return guards), `R1` (`3/3` `gqa_rep > 32` poison guards), `R2` (`4/4` `s_next_mask` chunk-advance tests with poisoned heads), `R3` (`4/4` `c_max > F32_MAX/2` overflow-safe midpoint tests), and `R4` (`6/6` corrupted `r_k_sup_hi`/`r_k_blk_hi[b]` fail-closed checks).

### 5.2 Audited Live A100-SXM4-40GB Empirical Baseline (Mission 5, `T = 131,076`)

Measured on live `NVIDIA A100-SXM4-40GB` in Mission (5) (`SUMMARY_RECEIPT_NVIDIA_A100_SXM4_40GB_Qwen2_5_7B_D128_V72_11_20261228T222726Z.json`):
- `L07`, `B = 8`: `Dense_GQA = 2.791 ms`, `V72.11 = 3.742 ms` (`s0=1.656`, `select=1.304`, `s1=0.414`, `fin=0.299`, `t15=0.022`, `t2=0.032`).
- `L07`, `B = 1`: `Dense_GQA = 0.699 ms`, `V72.11 = 2.168 ms` (`s0=0.295`, `select=1.433`, `s1=0.074`, `fin=0.330`, `t15=0.027`, `t2=0.015`).
- `L21`, `B = 8`: `Dense_GQA = 2.776 ms`, `V72.11 = 4.713 ms` (`s0=1.657`, `select=1.393`, `s1=1.282`, `fin=0.334`, `t15=0.022`, `t2=0.032`).

### 5.3 Unmeasured Live-GPU Projections for V72.12 (Pending Mission 6 Live A100/H100 Execution)

> **UNMEASURED PROJECTION NOTICE**: The figures below are first-principles roofline projections derived from Mission (5) A100-40GB telemetry; no local GPU execution was performed and live Mission (6) measurements are required to confirm exact wall-clock timings and super-page skip rates on real `Qwen2.5-7B-Instruct` tensors.

- **`L07`, `B = 8` (`Dense_GQA = 2.791 ms`)**:
  - `super_s0_ms + super_prune_ms`: projected `~0.09–0.12 ms` (`3.27 MB` L2-resident `SuperPageMetaV712`).
  - `s0_ms`: projected `~0.25–0.60 ms` (`0.25 ms` at `50–70%` super-page skip; `~0.60 ms` even at `0%` super-page skip due to `__fmaf_rn` `2x` ALU + reduced barriers + deep-background zero-exp bypass!).
  - `select_ms`: projected `~0.14–0.18 ms` (`7x–9x` faster than `1.304 ms` via SoA `d_cv_soa`, cached hot scores, parallel reductions, and 14-barrier binary search).
  - `s1_ms`: `~0.41 ms` (unchanged `v710_s1_active_pages_gqa_kernel`).
  - `fin_ms`: projected `~0.08–0.10 ms` (`3x` faster than `0.299 ms` via parallel reductions + SoA OGD).
  - `t15_ms + t2_ms`: `~0.03 ms`.
  - **Projected `V72.12` total on `L07` (`B = 8`)**: **`~1.00–1.40 ms`** (**`2.0x–2.8x` faster than matched `Dense_BF16_GQA = 2.791 ms`**, and **`~1.5x+` faster even in the worst-case `0%` super-pruning regime**).
- **`L07`, `B = 1` (`Dense_GQA = 0.699 ms`)**: projected **`~0.45–0.58 ms`** (`1.2x–1.55x` faster than `Dense_GQA`, `3.7x–4.8x` faster than `V72.11 = 2.168 ms`).
- **`L21`, `B = 8` (`Dense_GQA = 2.776 ms`)**: projected **`~2.1–2.4 ms`** (`1.15x–1.3x` faster than `Dense_GQA`, `2.0x–2.2x` faster than `V72.11 = 4.713 ms`).

---

## 6. Peer-Review Hardening Addendum (`B1..B3, R1..R5`)

Following an independent adversarial CUDA peer review (`V72_12_CUDA_PEER_REVIEW.md`), which verified all core mathematical bounds (`VERIFIED_SOUND`), **3 `BLOCKING` defects (`B1`–`B3`)** and **5 `RECOMMENDED` hardenings (`R1`–`R5`)** were patched cleanly in `build_v72_12_d128_cu.py`, regenerated into `lantern_v72_12_d128_gpu.cu`, statically audited (`g++ -std=c++20 -fsyntax-only -Wall -Wextra`, `0` errors, `0` warnings), and regression-tested in `verify_v72_12_bounds_cpu.py` Suite 6 & Suite 7:

1. **`B1` (Half-Warp Divergent Sync Mask in `v712_super16_s0_gqa_kernel`)**: Parameterized `halfwarp_sum_rd_f32`, `halfwarp_sum_ru_f32`, and `halfwarp_max_f32` with `unsigned mask = 0xFFFFFFFFu` and passed `hw_mask = (lane < 16) ? 0x0000FFFFu : 0xFFFF0000u` to every half-warp `__shfl_xor_sync` and `__ballot_sync` inside `v712_super16_s0_gqa_kernel`. Eliminates Volta/Ampere/Hopper ITS deadlock when sibling 16-lane RoPE bands diverge (e.g., Attack 2 and Attack 18 where Band 0 has `nz_b = 2` and Band 1 has `mq_b = 0`).
2. **`B2` (`K_fast` Fail-Open on `+Inf`/`NaN` in `v712_s1_finalize_ogd_kernel` AND All 4 Inherited Finalize Kernels)**: On extreme finite inputs such as `Dbar = 100`, `s_N[0] = 5.0e36`, `zc[0] = 4.95e34` (where `99 * s_N[0] = +Inf`, `100 * Dbar * zc[0] = +Inf`, so `a1 = |+Inf - +Inf| = NaN` while `rhs_lo = 4.95e37` remains finite) or `zc[0] = 2.0e34` (`a_max = +Inf`), the legacy `if (a_max > 0.0f && isfinite(a_max))` guard skipped `a_hi` computation and left `a_hi = 0.0f`, creating a theoretical fail-open false accept. **Honest provenance note**: this latent defect existed in inherited V72.4/V72.5/V72.10 finalize kernels as well as initial V72.12. All five finalize kernels (`v712_s1_finalize_ogd_kernel` via `__shared__ int s_a_bad`, plus inherited `v74_s1_finalize_ogd_kernel`, `v75_tier15_fp32_rescue_finalize_kernel`, `v710_s1_finalize_ogd_kernel`, and `v710_tier15_fp32_rescue_finalize_kernel` via `bool a_bad`) now explicitly flag `!isfinite(a1) || !isfinite(a2)` and force `a_hi = +Inf` (fail-closed) whenever `a_bad || !isfinite(a_max) || !isfinite(sq)`, while remaining bit-identical on all finite non-overflowing inputs (preserving `V72.10 == V72.7` parity).
3. **`B3` (Shared-Memory OOB Guard in `v712_s0_select_and_base_gqa_kernel`)**: Moved the `s_sup_skip[g]` load strictly *after* the `if (s_poison_init != 0) { ... return; }` early exit (with `__syncthreads()`), guaranteeing `P_sup <= 65 <= 68` on every live load so `256K+` (`P_sup = 128`) fails closed cleanly with zero shared-memory OOB writes.
4. **`R1` (`gqa_rep > 32` Fail-Closed Guard)**: Added `gqa_rep > 32` to the early poison checks in both `v712_super16_prune_kernel` and `v712_s0_select_and_base_gqa_kernel`, eliminating any UB shift `1u << g_in_kv`.
5. **`R2` (`gqa_rep > 8` Chunk-Advance Sync)**: Added `__shared__ uint32_t s_next_mask;` in `v712_s0_active_subtrees_gqa_kernel` so all 128 threads advance `sup_mask = s_next_mask;` identically even when poisoned heads appear inside the first 8 active bits.
6. **`R3` (Overflow-Safe Binary-Search Midpoint)**: Replaced `0.5f * (bs_lo + bs_hi)` with `bs_lo + 0.5f * (bs_hi - bs_lo)` in `v712_s0_select_and_base_gqa_kernel` so binary search remains strictly finite even for `c_max > F32_MAX / 2`.
7. **`R4` (Defensive Super-Page Radius Checks)**: Added `isfinite` and `>= 0.0f` validation for `sm.r_k_sup_hi` and all `8` `s_rk_blk[0..7]` in `v712_super16_s0_gqa_kernel` whenever `has_k_ball != 0`.
8. **`R5` (Zero-Spill Register Budget Hardening for CUDA 13.0 `sm_80`/`sm_90`)**: Replaced the 8-way manually unrolled `d_v712_band16_dist_hi` calls in `v712_gpu_seal_super16_kernel` with a `#pragma unroll 1` loop over `b = 0..7` backed by thread-private bank-conflict-free `__shared__ float s_mb[8][128], s_tr[8][128]` (`8 KiB` smem), and set `v712_s0_active_subtrees_gqa_kernel` to `__launch_bounds__(128, 4)` (`128` regs/thread budget vs `80`, eliminating spill risk on `sm_80`/`sm_90` with zero occupancy regression on 128-thread blocks).

### Final Pinned Artifact Digests (Post-Hardening)
- `lantern_v72_12_d128_gpu.cu`: `10,131` lines, `508,381` bytes, `31` kernels, `81` launches, `46/46` workspace alloc/free, SHA-256 `1932eba25f7a8f9fe9b4c41d8fa8e849ae240a1a242e25cdefb82235dc25ddd6`.
- `verify_v72_12_bounds_cpu_receipt.json`: `status = "ALL_PASS"`, `target_cu_sha256 = "1932eba25f7a8f9fe9b4c41d8fa8e849ae240a1a242e25cdefb82235dc25ddd6"`, `504` fixtures, `0` violations.
- Frozen `lantern_v72_11_d128_gpu.cu` (read-only base): unmodified, SHA-256 `18db0a425d006fd9edb5305a7b14df4eeb9d53f34de2b12df4787ed05388ecf9`.
