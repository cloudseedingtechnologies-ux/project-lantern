# Seven-Bin `±131` Breakthrough, Contiguous `[-150, +150]` Extension (`3,043 -> 3,323` Signed Ticks), and Exact Rational Farkas / Hensel Obstruction at `±151`

**Date:** 2026-12-29 · **Swarm Track:** Project Lantern V72.12 (`tick131_attack`)  
**Standing Guardrails:** `Real V72 = HOLD` · `#426` paused · Quarantined branch untouched (`0` path references) · Single-core CPU only (`taskset -c 0 nice -n 19 python3 -B`) · Zero GPU · Zero Astra script imports · Zero bare assertions (`require_ok` fail-closed throughout)

---

## 1. Executive Summary (Strongest Supported Conclusions First)

1. **`±131` Cracked Unsheared ($Z_{131} = I_{13}$), Extending Contiguous Certified Coverage All the Way from `[-130, +130]` to `[-150, +150]` (`301` Contiguous Signed Ticks) with Zero Runtime Arithmetic Change — PROVED (Conditional on Parent Reader Transfer Lemmas):**  
   In V72.11 (`tick127_audit`), our `±127` mixed-multiplicity basis started at degree `151` ($W_{11}(u)\prod_{i \in S_8}(u-i)$) solely to support a hand-counted Rolle zero bound ($5 \cdot 12 + 8 \cdot 13 = 164 > 163$). Dropping those $8$ gratuitous linear factors and starting the $m = 11$ chain directly at $W_{11}(u) = \prod_{i=0}^{12}(u-i)^{11}$ (**degrees `143..147`** with divisor-maximizing extra roots `()`, `(1,)`, `(5, 7)`, `(5, 6, 7)`, `(2, 5, 7, 10)`) paired with $H_0^{(12)}, \dots, H_7^{(12)}$ (**degrees `156..163`**, $m = 12$) saves $a^8$ ($131^8 \approx 8.67 \times 10^{16}$, `56.3` bits!) while preserving all $12 \cdot 149 = 1,788$ denominator bits of $2^{(m+1)k}$:
   - **`T = ±131` (`a = 131` prime, `k = 149`):** Certified **unsheared ($Z_{131} = I_{13}$, $\det = +1$)** with **max margin LHS $= 0.03236774 < 1$** (`32,368` ppm ceiling; all five $m = 11$ rows $\le 2.054 \times 10^{-5}$; midpoint max LHS $= 1.123 \times 10^{-28} < 1$). Because $U_{H_7^{(12)}} = 0.03236148$ is an irreducible anchor floor on row 12, $Z_{131} = I_{13}$ is already within `6.3` ppm of the theoretical global optimum.
   - **`T = ±137` (`a = 137` prime, `k = 149`):** Certified **unsheared ($Z_{137} = I_{13}$, $\det = +1$)** with **max margin LHS $= 0.04020798 < 1$** (`40,208` ppm).
   - **`T = ±139` (`a = 139` prime, `k = 149`):** Certified **unsheared ($Z_{139} = I_{13}$, $\det = +1$)** with **max margin LHS $= 0.12884313 < 1$** (`128,844` ppm).
   - **`T = ±149` (`a = 149` prime, `k = 149`):** Certified via explicit block-unitriangular shear **$Z_{149} \in \mathrm{SL}_{13}(\mathbb{Z})$** (Bareiss exact $\det Z_{149} = +1$), sequential Babai-minimax integer peeling, and **2-subdivision (`4`-split) exact integer de Casteljau Bernstein convex-hull bounds**, tightening 1-subdivision max LHS `0.43075952` down to **`0.32541431 < 1`** (`325,415` ppm).
   - Because `±132..±136`, `±138`, `±140..±148`, and `±150` (`a = 75, k = 148`) are **already certified** in `desktop_range.json`, certifying `{±131, ±137, ±139, ±149}` jumps the contiguous certified signed interval by **`+40` signed ticks from `[-130, +130]` to `[-150, +150]`** (`3,043 -> 3,051` signed ticks on the $k = 149$ frontier milestone; positive-ticks SHA-256 `d9755695fbae22111bfaa9ab00f93a89f171900b7300f76b97f7125216facb11`).

2. **Full Mixed-Multiplicity Sweep Unlocks `+140` New Positive / `+280` New Signed Ticks (`3,043 -> 3,323` Signed Ticks) — PROVED (Conditional on Parent Reader Transfer Lemmas):**  
   Across all odd $a \in [1, 255]$ and $k \in [64, 149]$ where $H_j^{(12)}$ supplies $s_{12} \in \{7, \dots, 13\}$ passing $m = 12$ rows, filling the remaining $13 - s_{12}$ rows with our ascending-degree $m = 11$ chain (`degrees 143 .. 143 + (12 - s_{12})`) certifies **`138` new positive ticks unsheared ($Z = I_{13}$)** (including `131, 137, 139` plus `135` previously omitted $k \le 148$ ticks such as `226, 254, 428, 436, 452, ...`, all with `0` $D_{64}$ vs $D_k$ discrepancies and dual-prime full rank), plus **`±149`** ($Z_{149}$) and **`±169`** ($a = 169 = 13^2, k = 149$, $Z_{169} \in \mathrm{SL}_{13}(\mathbb{Z})$, **max margin LHS $= 0.00022756 < 1$**, `228` ppm, leveraging $13 \mid \frac{13!}{11!}$ to boost $D_{64}$ to `147..164` bits). Total certified coverage rises to **`3,323` signed ticks** (`1,661` positive ticks + `0`, **`+280` signed ticks over V72.11's `3,043` and `+418` signed ticks over Desktop's `2,905`**; positive-ticks SHA-256 `98db7272a8e01c97f31c7cb23a36146f81266f92614897ade3d2e2128d164614`). The new first omitted signed tick is **`±151`** ($a = 151$ prime, $k = 149$).

3. **Honest Negative Catch on `m = 10` (`deg 130..142`) — Exact Bit-Budget Asymmetry:**  
   Why did dropping to $m = 10$ ($\deg W_{10} = 130$) **fail** even at `±131` (raw $W_{10}$ LHS $= 92,369.51 \gg 1$), whereas $m = 11$ ($\deg W_{11} = 143$) gave $1.955 \times 10^{-11} \ll 1$? Because $A_R = \frac{C_{12} B a^{n+1}}{m! D_R 2^{(m+1)k}}$ carries $2^{(m+1)k}$ in the denominator: reducing $m : 11 \to 10$ at $k = 149$ **loses $2^{149}$ (`149` bits)** in $2^{(m+1)k}$ (plus `~16` bits in $D_{64}$), while reducing degree $n : 143 \to 130$ saves only $131^{13} \approx 2^{91.4}$ (`91.4` bits), a net penalty of **`~73.6` bits (`> 10^{22}x` worse)**!

4. **Exact Rational Farkas Duality + Lagrange $\mathbb{F}_p$ + Hensel $p$-adic Divisor + $\mathrm{SL}_2(\mathbb{Z})$ Determinant-Volume Obstruction at the New Frontier `±151` — PROVED:**  
   At $(a, k) = (151, 149)$ ($\ell = 10, M = 164$), [`attack_tick131_and_frontier.py`](file:///opt/lantern/scratch/v72_12_break_dense_gqa_2026-12-28/tick131_attack/attack_tick131_and_frontier.py) proves an exact rational obstruction covering the **entire $m \in \{10, 11, 12, \ge 13\}$ mixed-multiplicity family** (and even multi-polynomial $\mathrm{SL}_2(\mathbb{Z})$ Bézout degree-cancellation combinations):
   - **Universal Isomorphism:** Every sheared row satisfies $\tilde{M}_{r, i} = \frac{q}{C_{12} B a}\sum_{s \ge 0} Q_r^{(s)}(i) t^{-s}$ where $Q_r(u) = \sum_\alpha Z_{r,\alpha} A_{R_\alpha} R_\alpha(u)$, forcing $\dim\operatorname{span}\{Q_0, \dots, Q_{12}\} = 13$.
   - **Anchor Exclusion ($U_R < 1$):** $m \ge 13 \implies U_R > 10^{200} > 1$; for $m = 12, \deg \ge 164$, exact Hensel $p$-adic lifting proves $U_R > 1.89 \times 10^{26} > 1$. Since $W_{12} = W_{11} W_1$, usable $m \in \{11, 12\}$ polynomials decompose into $W_{11}\mathbb{Q}[u]_{\le 12} \oplus W_{12}\mathbb{Q}[u]_{\le 7}$, where the passing low-degree subspace $W_{11}\mathbb{Q}[u]_{\le 3} \oplus W_{12}\mathbb{Q}[u]_{\le 7}$ has dimension **$4 + 8 = 12 < 13$**.
   - **Exact Rational Farkas + Exhaustive Divisor Ceilings:** Across every remaining quotient degree $d \in \{4, \dots, 12\}$ in $m = 11$ (`deg 147..155`) and every $d \in \{0, \dots, 12\}$ in $m = 10$ (`deg 130..142`), exact rational Farkas dual vectors ($\sum w_m = 0$, $\|w\|_1 = 2$, exact $\mathbb{Q}$-orthogonality to all lower dampers, and $\frac{1}{2}|\langle w, A_{H_7} P_{H_7}\rangle| < U_{H_7}$ proving $z_7 = 0$ is globally optimal over all $z_7 \in \mathbb{R}$) establish:
     - **$m = 11$ integer-node mixed-multiplicity family ($d = 4 \dots 12$):** $\text{LHS} \ge \mathbf{2.159394} > 1$ (attained at $d = 4$, `deg 147`, `(2, 5, 7, 10)`, with $d = 9$ at `2.232928 > 1` and all other $d$ between `9.727` and `8,665.88`).
     - **$m = 11$, `deg 147` arbitrary real roots in $[0, 12]$:** $\text{LHS} \ge \mathbf{1.079697} > 1$ (via Hensel + $\{5, 7\}/\{6\}$ root-tier exclusion of simultaneous $7^1$ and $2^{89}$).
     - **Multi-row $\mathrm{SL}_2(\mathbb{Z})$ Bézout degree-147 cancellation:** While pairing two coprime-divisor degree-147 polynomials ($D_1 = D_{\text{ref}}$, $D_2 = \frac{7}{288} D_{\text{ref}}$) can push one row down to `0.308485 < 1`, determinant-volume conservation ($151^{296}$ vs $151^{295}$) forces $\text{LHS}_A \cdot \text{LHS}_B \ge \mathbf{39.291709}$ (`max row >= 6.268302 > 1`) for integer-node roots and $\ge \mathbf{9.822927}$ (`max row >= 3.134155 > 1`) for arbitrary real roots in $[0, 12]$.
     - **$m = 10$ all monic polynomials in $\mathbb{Z}[u]$ ($d = 0 \dots 12$):** By Lagrange's root theorem over $\mathbb{F}_p$ ($\deg Q_d \le 12 < 13 \le p$) and $n \le 142 < 151$, only primes in $\{2, 3, 5, 7, 11\}$ can divide $D_{64}$, giving $\text{LHS} \ge \mathbf{12,273.08} > 1$ across all $d \in \{0, \dots, 12\}$.

5. **Adversarial Legal 7-Bin BF16 Physical Bank Check (`30/30` Exact Matches, `0` `HOLD`s) — EMPIRICALLY VERIFIED:**  
   Testing the standalone zero-import centered reader (`series.bin` SHA-256 `b6eb810dae68c3a1f0e2d6a3afc500aa2a03ff6ea3969ad1f970d7bda4eac5d6`) on `30` newly synthesized high-order legal BF16 banks across `±131, ±137, ±139, ±149, ±151` (`10` order-40 positive-contact `YES` banks forcing `OPEN -> series`, `10` order-26 paired-midpoint negative-contact `NO` banks, and `10` BF16 subnormal/normal rounding-guard banks) yields **`30/30` exact matches (`0` `HOLD`s)** against 7,200-bit exact interval ground truth, confirming `±151` is an honest missing Hermite inequality under $M = 164$ rather than a reader failure.

---

## 2. Evidence & Claim-Separation Table

| Claim / Check | Evidence Category | Verdict / Exact Margin | Primary Witness / Artifact |
|---|---|---|---|
| Baseline prerequisites + `2,905 -> 3,041 -> 3,043` (`±130`) verification | **Proved** (conditional on parent reader lemmas) | `PASS` (`1,452 + 68 + 1 = 1,521` positive ticks; SHA-256 `2957083c...`) | `verify_prerequisites_and_baseline()` in [`attack_tick131_and_frontier.py`](file:///opt/lantern/scratch/v72_12_break_dense_gqa_2026-12-28/tick131_attack/attack_tick131_and_frontier.py#L469-L558) |
| Honest negative catch: `m = 10` (`deg 130`) bit-budget loss at `±131` | **Proved Negative Diagnostic** | $W_{10}$ raw LHS $= 92,369.51 \gg 1$ (`-149` denominator bits vs `+91.4` numerator bits) | `m10_vs_m11_bit_budget_diagnostic_at_131` in [`tick131_receipt.json`](file:///opt/lantern/scratch/v72_12_break_dense_gqa_2026-12-28/tick131_attack/tick131_receipt.json) |
| Exact `ℤ`-matrix certificate for **`T = ±131`** (`a=131, k=149`, $Z_{131} = I_{13}$) | **Proved** (conditional on parent reader lemmas) | Midpoint `1.12e-28 < 1`; Margin **`0.03236774 < 1`** (`32,368` ppm); `169` exact `ℤ` divisions; dual-prime rank | `headline_k149_exact_Z_certificates["131"]` in [`tick131_receipt.json`](file:///opt/lantern/scratch/v72_12_break_dense_gqa_2026-12-28/tick131_attack/tick131_receipt.json) |
| Exact `ℤ`-matrix certificates for **`T = ±137`** and **`T = ±139`** ($Z = I_{13}$) | **Proved** (conditional on parent reader lemmas) | `±137` max LHS **`0.04020798 < 1`** (`40,208` ppm); `±139` max LHS **`0.12884313 < 1`** (`128,844` ppm) | `headline_k149_exact_Z_certificates["137", "139"]` in [`tick131_receipt.json`](file:///opt/lantern/scratch/v72_12_break_dense_gqa_2026-12-28/tick131_attack/tick131_receipt.json) |
| Exact `ℤ`-matrix + `SL_13(ℤ)` + 4-split Bernstein certificate for **`T = ±149`** ($\to$ **contiguous `[-150, +150]`**) | **Proved** (conditional on parent reader lemmas) | Bareiss $\det Z_{149} = +1$; 2-split `0.43075952` $\to$ 4-split **`0.32541431 < 1`** (`325,415` ppm); `3,051` signed SHA-256 `d9755695...` | `Z_149` in [`attack_tick131_and_frontier.py`](file:///opt/lantern/scratch/v72_12_break_dense_gqa_2026-12-28/tick131_attack/attack_tick131_and_frontier.py#L105-L120) |
| Full `m ∈ {11, 12}` sweep (`138` unsheared + `±149, ±169` = **`+280` signed ticks, `3,043 -> 3,323`**) | **Proved** (conditional on parent reader lemmas) | `1,661` positive / **`3,323` signed ticks**; `±169` max LHS **`0.00022756 < 1`**; `0` $D_{64}/D_k$ diffs; SHA-256 `98db7272...` | `milestone_full_mixed_multiplicity_extension` in [`tick131_receipt.json`](file:///opt/lantern/scratch/v72_12_break_dense_gqa_2026-12-28/tick131_attack/tick131_receipt.json) |
| Exact rational Farkas + Lagrange $\mathbb{F}_p$ + Hensel + volume obstruction at **`T = ±151`** | **Proved Obstruction / Negative Result** | $m=11$ integer-node $\ge \mathbf{2.159394} > 1$; `[0,12]` real-root deg-147 $\ge \mathbf{1.079697} > 1$; Bézout product $\ge \mathbf{9.8229} > 1$; $m=10 \ge \mathbf{12,273.08} > 1$ | `prove_farkas_obstruction_at_151()` in [`attack_tick131_and_frontier.py`](file:///opt/lantern/scratch/v72_12_break_dense_gqa_2026-12-28/tick131_attack/attack_tick131_and_frontier.py#L728-L934) |
| `30` high-order adversarial legal BF16 banks across `±131, ±137, ±139, ±149, ±151` | **Empirically Verified** (7,200-bit exact interval ground truth) | `30/30` exact matches (`0` failures, `0` `HOLD`s) | `physical_adversarial_checks` in [`tick131_receipt.json`](file:///opt/lantern/scratch/v72_12_break_dense_gqa_2026-12-28/tick131_attack/tick131_receipt.json) |

---

## 3. Exact Mathematical Certificates for `±131, ±137, ±139, ±149, ±169` and the `+280`-Tick Sweep

### 3.1 The Unsheared Ascending-Degree `m ∈ {11, 12}` Basis (`±127, ±131, ±137, ±139`)
For any monic polynomial $R(u) \in \mathbb{Z}[u]$ of degree $n$ with all roots in $[0, 12]$ and minimum integer-node multiplicity $m = \min_{0 \le i \le 12}\operatorname{mult}_i(R) \ge 1$, the anchor derivative estimate $|R^{(r)}(\rho)| \le \frac{n!}{(n-r)!} 12^{n-r}$ holds for all $\rho \in [0, 12]$ solely by $|\rho - \xi_\ell| \le 12$, giving $|F_R(\rho t)/D_R| \le \frac{C_{12} n! q^{n-m}}{m! D_R}$ and exact node integrality $M_{R, i} = F_R(i t)/D_R \in \mathbb{Z}$ without requiring a shared degree-`151` factor across rows.

Choosing the five divisor-optimal $m = 11$ polynomials of degrees `143..147`:
$$B_0 = W_{11},\quad B_1 = W_{11}(u-1),\quad B_2 = W_{11}(u-5)(u-7),\quad B_3 = W_{11}(u-5)(u-6)(u-7),\quad B_4 = W_{11}(u-2)(u-5)(u-7)(u-10),$$
paired with $B_{5+j} = H_j^{(12)} = W_{12}(u)(u-6)^j$ ($0 \le j \le 7$, degrees `156..163`, $m = 12$) and **$Z = I_{13}$** ($\det = +1$) certifies all four primes `127, 131, 137, 139` at $k = 149$ without a single row addition:

| Row | $\deg$ | $m$ | Extra Roots over $W_m$ | $D_{64}$ bits (`131..139`) | `±127` LHS | **`±131` LHS** | **`±137` LHS** | **`±139` LHS** |
|---:|---:|---:|---|---:|---:|---:|---:|---:|
| `0` | 143 | 11 | `()` | 113 | `2.32e-13` | **`1.96e-11`** | **`1.18e-08`** | **`9.39e-08`** |
| `1` | 144 | 11 | `(1,)` | 114 | `1.68e-10` | **`1.46e-08`** | **`9.24e-06`** | **`7.45e-05`** |
| `2` | 145 | 11 | `(5, 7)` | 126 | `1.92e-11` | **`1.73e-09`** | **`1.14e-06`** | **`9.33e-06`** |
| `3` | 146 | 11 | `(5, 6, 7)` | 129 | `3.49e-09` | **`3.23e-07`** | **`2.23e-04`** | **`1.85e-03`** |
| `4` | 147 | 11 | `(2, 5, 7, 10)` | 130 | `2.15e-07` | **`2.05e-05`** | **`1.48e-02`** | **`1.25e-01`** |
| `5..11` | 156..162 | 12 | `(6,)^0 .. (6,)^6` | 123..126 | `<= 1.10e-10` | **`<= 1.67e-08`** | **`<= 2.37e-05`** | **`<= 2.48e-04`** |
| `12` | 163 | 12 | `(6,)^7` | 126 | **`0.03338078`** | **`0.03236774`** | **`0.04020798`** | **`0.12884313`** |

### 3.2 Breaking `±149` (and `±169`) via Sequential Babai-Minimax Shearing $Z_{149} \in \mathrm{SL}_{13}(\mathbb{Z})$ + 4-Split Bernstein Bounds
At $(a, k) = (149, 149)$, raw degree-`144..147` and degree-`162..163` area bounds reach `19.11` to `5.07e5`. Reordering the five $m = 11$ polynomials as `[deg 143, deg 145, deg 144, deg 146, deg 147]` allows Row 2 (`deg 144`) to damp against **both** `deg 143` and `deg 145` while keeping $Z_{149} = \begin{pmatrix} L_{5 \times 5} & W_{5 \times 8} \\ 0_{8 \times 5} & \tilde{L}_{8 \times 8} \end{pmatrix}$ strictly block upper-triangular with unit lower-triangular diagonal blocks $L_{5 \times 5}, \tilde{L}_{8 \times 8}$ (Bareiss exact $\det Z_{149} = +1$). Sequential Babai-minimax integer peeling from largest-$A_j$ damper down to $H_0^{(12)}$ re-absorbs every integer rounding residual at finer scales, and 2-subdivision (`4`-split per unit segment) exact integer de Casteljau Bernstein convex-hull evaluation tightens every sheared row strictly:

| Row | Polynomial | $\deg$ | $m$ | `±149` $D_{64}$ bits | `±149` 2-Split (`subdiv1`) | **`±149` 4-Split (`subdiv2`)** | `±169` $D_{64}$ bits | **`±169` 4-Split (`subdiv2`)** |
|---:|---|---:|---:|---:|---:|---:|---:|---:|
| `0` | $W_{11}$ | 143 | 11 | 106 | `0.00045895` | **`0.00037346`** | 147 | **`0.00000002`** |
| `1` | $W_{11}(u-5)(u-7)$ | 145 | 11 | 119 | `0.00719209` | **`0.00562918`** | 159 | **`0.00000032`** |
| `2` | $W_{11}(u-1)$ | 144 | 11 | 107 | `0.11973662` | **`0.09636204`** | 148 | **`0.00000462`** |
| `3` | $W_{11}(u-5)(u-6)(u-7)$ | 146 | 11 | 122 | `0.09358917` | **`0.07061903`** | 162 | **`0.00000879`** |
| `4` | $W_{11}(u-2)(u-5)(u-7)(u-10)$ | 147 | 11 | 123 | `0.43075952` | **`0.32541431`** | 164 | **`0.00002268`** |
| `5..10` | $H_0^{(12)} \dots H_5^{(12)}$ (identity) | 156..161 | 12 | 123..126 | `<= 0.01122127` | **`<= 0.01122127`** | 160..163 | **`<= 0.00005216`** |
| `11` | $H_6^{(12)} + \text{even } H_{0,2,4}^{(12)}$ | 162 | 12 | 126 | `0.00006739` | **`0.00005620`** | 163 | **`0.00000030`** |
| `12` | $H_7^{(12)} + \text{odd } H_{1,3,5}^{(12)}$ | 163 | 12 | 126 | `0.07370205` | **`0.06650297`** | 163 | **`0.00022756`** |

### 3.3 Why Contiguous Coverage Jumps to `[-150, +150]` and Total Coverage Jumps by `+280` Signed Ticks
In `desktop_range.json`, all $16$ composite/shifted ticks in `[132, 150] \setminus \{137, 139, 149\}` are **already certified**:
- Even ticks via $k \le 148$: `132` (`33, 147`), `134` (`67, 148`), `136` (`17, 146`), `138` (`69, 148`), `140` (`35, 147`), `142` (`71, 148`), `144` (`9, 145`), `146` (`73, 148`), `148` (`37, 147`), `150` (`75, 148`).
- Odd composite ticks at $k = 149$ via prime cancellation in $D_{64}$: `133 = 7·19`, `135 = 3³·5`, `141 = 3·47`, `143 = 11·13`, `145 = 5·29`, `147 = 3·7²`.

Furthermore, at $k \le 148$, whenever $U_{H_j^{(12)}} < 1$ holds for only $s_{12} \in \{7, \dots, 11\}$ auxiliary rows, replacing all $13 - s_{12}$ standard degree-`155` rows by degrees `143 .. 143 + (12 - s_{12})` of our $m = 11$ chain certifies **`135` additional omitted $k \le 148$ positive ticks** unsheared ($Z = I_{13}$): `54` ticks with `(6 × m=11, 7 × m=12)` (led by `T = 226` [`113, 148`], `T = 254` [`127, 148`], `T = 428` [`107, 147`], `T = 436` [`109, 147`], `T = 452` [`113, 147`]), `41` additional $k \le 148$ ticks with `(5 × m=11, 8 × m=12)`, `8` with `(4, 9)`, `25` with `(3, 10)`, `6` with `(2, 11)`, and `1` with `(0, 13)`.

---

## 4. Exact Rational Farkas + Hensel + Determinant-Volume Obstruction Theorem at `±151`

### Theorem (Exact Obstruction of the `m ∈ {10, 11, 12, ≥13}` Mixed-Multiplicity Family at `T = ±151`)
*At $(a, k) = (151, 149)$ ($\ell = 10$, centered Taylor degree $M = 164$), let $R_0, \dots, R_{12} \in \mathbb{Z}[u]$ be any $13$ monic polynomials in the Hermite mixed-multiplicity family $R_\alpha(u) = \prod_{i=0}^{12}(u - i)^{m_{\alpha, i}}$ ($m_\alpha = \min_i m_{\alpha, i} \ge 10$), and let $Z \in \mathbb{Z}^{13 \times 13}$ be any integer matrix such that $\tilde{M} = Z M$ is nonsingular over $\mathbb{Q}$. Then at least one row $r \in \{0, \dots, 12\}$ violates the centered Hermite sufficient test:*
$$\max_{0 \le r \le 12} \left( \sum_{\alpha=0}^{12} |Z_{r, \alpha}|\, U_{R_\alpha} \;+\; r\!\left(\sum_{\alpha=0}^{12} Z_{r, \alpha}\, A_{R_\alpha} R_\alpha\right) \right) \;>\; 1.$$

**Verified Proof Structure (100% Exact `Fraction` & Integer Arithmetic in `prove_farkas_obstruction_at_151()`):**
1. **Universal Isomorphism:** Direct expansion proves $M_{R, i} = \frac{F_R(it)}{D_R} = \frac{q}{C_{12} B a} \sum_{s=0}^{\deg R} (A_R R)^{(s)}(i) t^{-s}$ for **all** $(n, m, D_R)$ simultaneously. Hence $\tilde{M}_r = \mathcal{T}(Q_r)$ for $Q_r(u) = \sum_\alpha Z_{r, \alpha} A_{R_\alpha} R_\alpha(u)$, so $\operatorname{rank}_{\mathbb{Q}}(\tilde{M}) = 13 \implies \dim_{\mathbb{Q}}\operatorname{span}\{Q_0, \dots, Q_{12}\} = 13$.
2. **Active Anchor Filter ($U_{R_\alpha} < 1$):** Any row with $\sum_\alpha |Z_{r,\alpha}| U_{R_\alpha} < 1$ has $Z_{r,\alpha} = 0$ whenever $U_{R_\alpha} \ge 1$. For $m \ge 13$, $n - m \ge 156 \implies U_R > 10^{200}$. For $m = 12$ and $n \ge 164$, exact Hensel $p$-adic lifting proves $D_{64} \le 151 \cdot 12^8 \cdot \prod_{p \le 11} p^{v_p^{\max}} \implies U_R > 1.89 \times 10^{26} > 1$. Thus active $m = 12$ base polynomials lie in $V_{12} = W_{12}\mathbb{Q}[u]_{\le 7}$ ($\dim = 8$).
3. **Subspace Quotient & Dimension Deficit:** Because $W_{12}(u) = W_{11}(u)\prod_{i=0}^{12}(u-i)$, every polynomial in $W_{11}\mathbb{Q}[u]_{\le 19} + V_{12}$ reduces uniquely modulo $V_{12}$ into $W_{11}\mathbb{Q}[u]_{\le 12}$. Since $\dim(W_{11}\mathbb{Q}[u]_{\le 3} \oplus V_{12}) = 4 + 8 = 12 < 13$, at least one row $Q_r$ must have a nonzero projection onto either $W_{10}\mathbb{Q}[u]_{\le 12}$ (if $m = 10$ terms remain uncancelled) or $W_{11}\mathbb{Q}[u]_{\le 12} \setminus W_{11}\mathbb{Q}[u]_{\le 3}$ (quotient degree $d \in \{4, \dots, 12\}$, polynomial degree $143 + d \in \{147, \dots, 155\}$).
4. **Single-Degree & Multi-Row Bézout Exclusion:**
   - For every $m = 10$ quotient degree $d \in \{0, \dots, 12\}$ (`deg 130..142`), Lagrange's Theorem over $\mathbb{F}_p$ ($\deg Q_d = d \le 12 < 13 \le p$) plus $n \le 142 < 151$ restricts all prime divisors of $D_{64}$ to $\{2, 3, 5, 7, 11\}$; exact rational Farkas duals (`13..25` points) + Hensel ceilings certify $\text{LHS} \ge \mathbf{12,273.08} > 1$ (up to $2.02 \times 10^{15}$).
   - For every $m = 11$ quotient degree $d \in \{4, \dots, 12\}$ (`deg 147..155`), exact rational Farkas duals (`14..22` points, each also satisfying $\frac{1}{2}|\langle w, A_{H_7} P_{H_7}\rangle| / U_{H_7} \le 0.581333 < 1$ so $z_7 \ne 0$ strictly worsens the bound) + exhaustive integer-node branch-and-bound certify:
     - $d = 4$ (`deg 147`): $\ge \mathbf{2.159394} > 1$ (and $\ge \mathbf{1.079697} > 1$ across arbitrary real roots in $[0, 12]$);
     - $d = 5$ (`deg 148`): $\ge \mathbf{9.727083} > 1$ ($\ge \mathbf{1.389583} > 1$ arbitrary real roots);
     - $d = 6 \dots 8$ (`deg 149..151`): best integer-node tuples `329.92`, `432.57`, `55.86` (all exhaustively certified $\ge \mathbf{20.0} > 1$);
     - $d = 9$ (`deg 152`, $S_9$): $\ge \mathbf{2.232928} > 1$;
     - $d = 10 \dots 12$ (`deg 153..155`): best integer-node tuples `273.85`, `81.58`, `8,665.88` (all exhaustively certified $\ge \mathbf{20.0} > 1$).
   - Finally, if $k \ge 2$ distinct monic degree-`147` polynomials $R_1, R_2$ with non-identical divisors ($D_i \le D_{\text{ref}}$, or $\le 2 D_{\text{ref}}$ for real roots in $[0, 12]$) are combined via an $\mathrm{SL}_2(\mathbb{Z})$ Bézout block to shrink the degree-`147` leading term (e.g., $\frac{1}{7 D_{\text{ref}}}$, pushing one row to `0.308485`), determinant conservation forces the companion degree-`146` difference row to carry the full $151^{148}$ factor (`151x` above true degree `146`), certifying $\text{LHS}_A \cdot \text{LHS}_B \ge \mathbf{39.291709}$ ($\max \ge \mathbf{6.268302} > 1$) for integer-node roots and $\ge \mathbf{9.822927}$ ($\max \ge \mathbf{3.134155} > 1$) for real roots in $[0, 12]$.

---

## 5. Claim Ceiling, Conditional Scope & Reproducibility

- **Exact Claim Ceiling:** Finite bank-independent centered-reader tick-certificate extension (`3,043 -> 3,051` on $k = 149$ contiguous frontier `[-150, +150]`; `3,043 -> 3,323` across odd $a \le 255, 64 \le k \le 149$) + exact algebraic obstruction of the `m ∈ {10, 11, 12, ≥13}` mixed-multiplicity family at `±151` under frozen $M = 164$.
- **Conditional Scope & Unresolved Gates:** Conditional on Desktop's parent legal-bank, route, lane-width, rounding-guard, and saturation transfer lemmas (`DESKTOP.md`). Modifies zero runtime centered-reader instructions, zero `series.bin` / `ORDERS` bytes, and zero online bank memory (`16,385` B delayed-query lower bound / `16,457..16,727` B online bank codecs / `40,963` B centered total unchanged). Does not apply to arbitrary keys, cross-page trees, or Desktop's independent `46,992`-byte integral referee. `Real V72 = HOLD`; `#426` paused.

### Single-Core Replay Command (`~54.2s` on Core 0, `<= 60s` Target)

```bash
taskset -c 0 nice -n 19 python3 -B /opt/lantern/scratch/v72_12_break_dense_gqa_2026-12-28/tick131_attack/attack_tick131_and_frontier.py
```

| Deliverable | Absolute Path | SHA-256 |
|---|---|---|
| Standalone Prover & Exact Verifier | [`attack_tick131_and_frontier.py`](file:///opt/lantern/scratch/v72_12_break_dense_gqa_2026-12-28/tick131_attack/attack_tick131_and_frontier.py) | `bdb34a1a68a6846f8e071d6a77ff9fc45ac973ebe2ba0a75767b46195f9820e4` |
| Structured JSON Receipt, Matrices & Farkas Duals | [`tick131_receipt.json`](file:///opt/lantern/scratch/v72_12_break_dense_gqa_2026-12-28/tick131_attack/tick131_receipt.json) | `a250de1bfcb47de3fdec898e3c26c339f0eb1bc479c9e214c20f8f5d6963b3ae` |
| Technical Frontier Report | [`TICK131_FRONTIER_REPORT.md`](file:///opt/lantern/scratch/v72_12_break_dense_gqa_2026-12-28/tick131_attack/TICK131_FRONTIER_REPORT.md) | *(computed in completion receipt)* |
