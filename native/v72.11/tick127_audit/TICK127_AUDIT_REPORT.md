# Seven-Bin `±126` Independent Rebuild, `±127` Proof Extension (`±126 -> ±130`), and `131,080`-Bit State-Model Audit

**Date:** 2026-12-28 · **Swarm Track:** Project Lantern V72.11 Convergence Swarm (`tick127_audit`)  
**Standing Guardrails:** `Real V72 = HOLD` · `407` quarantined (untouched) · `#426` paused · CPU-only single-core (`nice -n 19 python3 -B`) · Zero Astra script imports

---

## 1. Executive Summary (Strongest Supported Conclusions First)

1. **Independent From-Scratch Rebuild of `2,905 -> 3,041` (`±112 -> ±126`) — VERIFIED (`PASS`):**  
   Without importing any producer script, [`verify_3041_and_attack_127.py`](file:///opt/lantern/scratch/v72_11_convergence_swarm_2026-12-28/tick127_audit/verify_3041_and_attack_127.py) independently verifies all `1,452` base positive ticks (`2,905` signed ticks, SHA-256 `2b0bf8b05f040132bda345147868c50124b9c6a9334b3e762811448a3f464e30`) and independently rediscovers and certifies all `68` added positive ticks (`136` signed ticks, total `1,520` positive / `3,041` signed ticks, SHA-256 `e8ec53475a47c085e42477ba2cb43e2dbf2f0875b2b13d27e1977ad419324182`). All `30,400` exact rational inequalities, `3,040` full-rank matrices (including dual-prime rank mod `1,000,000,007` and `998,244,353` on all `136` added matrices after explicit integer row additions), `139` shaped equations, `789` nonzero integer row additions, `9` negative-$L(i)$ sign-flip cases (`i = 12, h = 3`), `0` discrepancies between uniform $D_{64}$ and actual-$k$ $D_k$, common-anchor $2 r(H_j)$ residual charges, and nearestness/saturation prerequisites hold strictly.

2. **Why `DESKTOP.md` Stopped at `±126` — PROVED OBSTRUCTION in the Uniform-$p=12$ Single-Row Family:**  
   At the first omitted tick $T = \pm 127$ ($a = 127$ prime, $k = 149$, $\ell = \operatorname{bitlength}(6 \cdot 127) = 10$, centered Taylor degree $M = 164$), auxiliary row $H_8^{(12)}$ has degree $164$ and $U_{H_8^{(12)}} \approx 3.9067 \times 10^{45} \gg 1$, while $U_{H_7^{(12)}} \approx 0.033381$ and $A_{G_i^{(12)}} / A_{H_7^{(12)}} > 10^{18}$. Thus any single-row polynomial damping in Astra's uniform-$p=12$ basis can use at most $H_0^{(12)}, \dots, H_6^{(12)}$ and must retain at least $5$ standard rows $G_i^{(12)}$. Using **9-point exact rational Farkas duality certificates**, we prove that for **every** node $i \in \{0, \dots, 12\}$ and **every** real vector $(c_0, \dots, c_6) \in \mathbb{R}^7$:
   $$A_{G_i^{(12)}}\, r\!\left(G_i^{(12)} + \sum_{j=0}^6 c_j H_j^{(12)}\right) \;\ge\; 3.562274 \;>\; 1.$$
   Because $127 = 2^7 - 1$ is prime (coprime to $2, 3, 5, 7, 11$), $127^{156}$ receives zero prime cancellation in $D_{G_i^{(12)}}$ while every $G_i^{(12)}$ pays full degree $155$ at minimum multiplicity $m = 11$.

3. **Exact Bank-Independent Proof Extension to `±127` (`3,041 -> 3,043` Signed Ticks; Contiguous Range `±126 -> ±130`) — PROVED (Conditional on Parent Reader Lemmas):**  
   Replacing the $5$ retained degree-$155$ standard polynomials *before* divisor normalization by an ascending-degree **mixed-multiplicity Hermite basis** $\{B_0, \dots, B_4\}$ of degrees $151, 152, 153, 154, 155$ (concentrating multiplicity-$11$ nodes onto $\{0, 2, 4, 8, 12\}$ and $\{0, 4, 8, 12\}$ where $\nu_2(i!(12-i)!) \in \{9, 10\}$ is maximal, saving $127^4, \dots, 127^1$ in $a^{n+1}$ while keeping 100% of roots inside $\{0, \dots, 12\}$), paired with $\{H_0^{(12)}, \dots, H_7^{(12)}\}$ (degrees $156 \dots 163$), an explicit **unitriangular shear $Z_{127} \in \mathrm{SL}_{13}(\mathbb{Z})$** ($\det Z_{127} = +1$), and **exact integer de Casteljau Bernstein convex-hull primitive bounds**, certifies all $7$ midpoint inequalities (max LHS $4.7108 \times 10^{-29} < 1$) and all $13$ margin inequalities at $T = \pm 127$ with **maximum LHS $= 0.19110966 < 1$** (`191,110` ppm ceiling), plus exact $23,313$-bit integer divisibility on all $169$ entries of $M_{127} \in \mathbb{Z}^{13 \times 13}$ and dual-prime full rank.  
   Because `±128` (`a=1, k=142`), `±129` (`a=129, k=149`), and `±130` (`a=65, k=148`) are **already certified** in `desktop_range.json`, certifying `±127` raises certified coverage to **`3,043` signed ticks** (`1,521` positive ticks + `0`, positive-ticks SHA-256 `2957083ce087d5a5283b84eadb9134da47af01fc24f0bbe92a876a750e050b58`) and extends the **contiguous certified interval from `[-126, +126]` to `[-130, +130]`**. The new first omitted signed tick is **`±131`** ($a = 131$ prime, $k = 149$).

4. **Adversarial Legal 7-Bin Physical Bank Search at `±127` and `±131` — SEPARATES MISSING INEQUALITY FROM READER FAILURE:**  
   A clean-room zero-import implementation of the centered reader (verified against the 1,298-byte `series.bin` SHA-256 `b6eb810dae68c3a1f0e2d6a3afc500aa2a03ff6ea3969ad1f970d7bda4eac5d6` and both `544`-record and `8`-record SHA-256 digests in `desktop_physical.json`) was stressed on `64` newly synthesized high-order legal physical BF16 banks (`32` at `±127` and `32` at `±131`, up to `59,295` tokens/bank): `16+16` **order-40 contact `YES` banks** (relative-error gap $\sim 2^{-5680}$, forcing `sig = "OPEN"` on the 4,800-bit wide interval and exercising the degree-164 centered Taylor `series` rule), `8+8` **order-26 paired-midpoint negative-contact `NO` banks**, and `8+8` **near-midpoint BF16 rounding-guard banks**. Result: **`0` failures and `0` `HOLD`s at both `±127` and `±131`**, confirming that `±131` (where $(131/127)^{156} \approx 126.17\times$ pushes degree-`151..155` Hermite bounds to $\approx 23.15 > 1$) is an honest **missing algebraic inequality**, not a centered-reader failure.

5. **`131,080`-Bit (`16,385`-Byte) State Count & Integral Referee Scope — VERIFIED & SEPARATED:**  
   Independent discrete generating-function and block-enumeration checks reproduce $Z_{\text{states}} > 143.432503 \cdot 2^{131072}$ (`131,080` bits = `16,385` whole bytes) at the `33,372 / 32,164` row cut using separating ticks $T \in \{1,\dots,7\}$. The `60`-byte (`473`-bit) difference against the `16,445`-byte (`131,553`-bit) offline frame compares two different algebraic spaces and contracts (reachable behavioral prefix classes under delayed query vs. offline ranking of the full algebraic count/status/mass/numerator envelope including unreachable states) and is **not** an online implementation gap; apples-to-apples online decodable bank layouts occupy `16,457` B (`Mixed`), `16,505` B (`Shift`), and `16,727` B (`Byte-aligned`, within `40,963` B total centered working memory). Desktop's `46,992`-byte integral referee (`132/132` NOs verified in `desktop_signs.json`) uses a distinct $\tanh(s/2)$ differential-operator lift + Beta-integral dominance rule and remains strictly independent of the centered Taylor tick-list certificates.

---

## 2. Evidence & Claim Separation Table

| Claim / Check | Category | Verdict / Value | Exact Evidence / Witness |
|---|---|---|---|
| Prerequisites (ORDERS, `2,560`-bit lanes, `2^2250` irrevocable clip, `B_6 = 2^296`, nearest `B_12 = 102·2^592`, $C_6, C_{12}$) | **Proved** (exact rational/integer inequalities) | `PASS` (pre-clip $\le 2^{2407} < 2^{2559}$; threshold $< 2^{2277} < 2^{2314}$) | `audit_prerequisites()` in [`verify_3041_and_attack_127.py`](file:///opt/lantern/scratch/v72_11_convergence_swarm_2026-12-28/tick127_audit/verify_3041_and_attack_127.py#L575-L636) |
| Independent rebuild of `2,905 -> 3,041` (`+136` signed / `+68` positive ticks, `±112 -> ±126`) | **Proved** (conditional on parent reader transfer lemmas) | `30,400` exact inequalities, `3,040` full-rank matrices, `139` shaped rows, `789` nonzero additions | Positive SHA-256 `e8ec53475a47c085e42477ba2cb43e2dbf2f0875b2b13d27e1977ad419324182` |
| Divisor, sign & common-anchor audit on all `139` shaped equations | **Proved** (exact polynomial & integer GCD checks) | `0` $D_{64}$ vs $D_k$ diffs; `9` negative-$L(i)$ rows (`i=12, h=3, L(12)=-103823`) verified; direct Bernstein matches split bound | `rebuild_3041` in [`tick127_receipt.json`](file:///opt/lantern/scratch/v72_11_convergence_swarm_2026-12-28/tick127_audit/tick127_receipt.json#L67-L148) |
| Uniform-$p=12$ single-row impossibility at `T = ±127` | **Proved Negative / Obstruction** (9-point exact rational Farkas duals) | $\inf_{c \in \mathbb{R}^7} A_{G_i} r(G_i + \sum_{j=0}^6 c_j H_j) \ge 3.562274 > 1$ for all $i \in \{0..12\}$ | `FARKAS_ALTERNANTS_127` & `prove_uniform_p12_obstruction_at_127()` |
| Mixed-multiplicity unimodular certificate for `T = ±127` (`3,041 -> 3,043` signed, contiguous `±130`) | **Proved** (conditional on parent reader transfer lemmas) | Midpoint max LHS `4.71e-29 < 1`; Margin max LHS **`0.19110966 < 1`**; $\det Z_{127} = +1$; dual-prime full rank | `Z_127` in [`tick127_receipt.json`](file:///opt/lantern/scratch/v72_11_convergence_swarm_2026-12-28/tick127_audit/tick127_receipt.json#L207-L420); extended positive SHA-256 `2957083ce087d5a5283b84eadb9134da47af01fc24f0bbe92a876a750e050b58` |
| Boundary check at new first omitted tick `T = ±131` in degree-`151..163` basis | **Honest Negative Result** (insufficient Hermite bound) | $(131/127)^{156} \approx 126.17\times \implies$ damped Row 4 $\approx 23.15 > 1$ | `tick_131_honest_boundary_diagnostic` in [`tick127_receipt.json`](file:///opt/lantern/scratch/v72_11_convergence_swarm_2026-12-28/tick127_audit/tick127_receipt.json#L630-L643) |
| Standalone centered-reader replay (`544 + 8` Desktop probes) + `64` high-order adversarial legal BF16 banks at `±127` & `±131` | **Empirically Verified** (exact execution + 7,200-bit interval ground truth) | `544/544` + `8/8` SHA-256 exact match; `32/32` pass at `±127` (`0` HOLD), `32/32` pass at `±131` (`0` HOLD) | `physical_and_adversarial_checks` in [`tick127_receipt.json`](file:///opt/lantern/scratch/v72_11_convergence_swarm_2026-12-28/tick127_audit/tick127_receipt.json#L10-L54) |
| `131,080`-bit (`16,385` B) delayed-query lower bound vs `16,445` B offline frame & `132`-case integral referee scope | **Proved** (exact discrete counting, conditional on Desktop separation construction) | `143,432,503` millionths of $2^{131072}$ (`16,385` B) vs `16,445` B offline envelope vs `16,457` / `16,505` / `16,727` B online codecs | `state_and_integral_audit` in [`tick127_receipt.json`](file:///opt/lantern/scratch/v72_11_convergence_swarm_2026-12-28/tick127_audit/tick127_receipt.json#L150-L204) |

---

## 3. Detailed Audit of the `2,905 -> 3,041` Rebuild (`+136` Signed Ticks)

### 3.1 Common Anchor, Residual Charges, Sign Constraints, and Divisors
For any base polynomial $R(u) \in \mathbb{Z}[u]$ of degree $n$ with all roots in $[0, 12]$ and minimum multiplicity $m = \min_{0 \le \nu \le 12} \operatorname{mult}_\nu(R)$, setting $f_R(x) = q^{n-m} t^n R(x/t)/m!$ and $F_R = \sum_{r=0}^n f_R^{(r)}$ satisfies $\frac{d}{dx}(e^{-x} F_R(x)) = -e^{-x} f_R(x)$. Integrating every component of a modified row $G_i + \sum_{j=0}^{2h-1} z_j H_j$ ($z_j \in \mathbb{Z}$) from **one common anchor $\rho t$** ($\rho \in [0, 12]$) yields:
$$\frac{F_{G_i}(\nu t)}{D_{G_i}} + \sum_{j=0}^{2h-1} z_j \frac{F_{H_j}(\nu t)}{D_{H_j}} \;=\; e^{(\nu-\rho)t}\!\left(\frac{F_{G_i}(\rho t)}{D_{G_i}} + \sum_{j=0}^{2h-1} z_j \frac{F_{H_j}(\rho t)}{D_{H_j}}\right) - e^{\nu t}\int_\rho^\nu e^{-tu}\!\left(S_{G_i} G_i(u) + \sum_{j=0}^{2h-1} z_j S_{H_j} H_j(u)\right)du,$$
where $S_R = \frac{a^{n+1}}{m! D_R q^{m+1}} = \frac{A_R}{C_{12} B_{12}} > 0$.

Our audit verified four potential pitfalls across all `68` added positive ticks (`139` modified equations, `789` nonzero integer additions):
1. **Why residual charges carry $2 r(H_j)$ rather than $r(H_j)$:** Integration by parts on $A_{t,R}(u) = \int_0^u e^{-tv} R(v)\,dv$ gives $|A_{t,R}(w) - A_{t,R}(u)| \le 2 r(R) e^{-tu} \le 2 r(R)$ for all $0 \le u \le w \le 12$ without requiring constant sign on unit intervals. Choosing $\rho$ at the midrange of $A_{t,J}$ bounds $|A_{t,J}(\nu) - A_{t,J}(\rho)| \le r(J)$, whereas at that *same* $\rho$ (not the midrange of $A_{t,H_j}$), each residual $(z_j A_{H_j} - c_j A_{G_i}) H_j$ can traverse up to the full range $2 r(H_j)$.
2. **Negative-$L(i)$ sign-flip equations (`9` occurrences):** For $L_h(u) = [529 - 16(u-6)^2]^h$, at outer nodes $i \in \{0, 12\}$ we have $529 - 16 \cdot 36 = -47 < 0$, so $L_3(12) = (-47)^3 = -103,823 < 0$ on `9` shaped equations in `desktop_result.json` (e.g., `T = 2,256`, `a = 141, k = 145, i = 12, h = 3`). We verified coefficient-by-coefficient over $\mathbb{Q}[u]$ that $G_i(u) L_h(u) = L_h(i)\left(G_i(u) + \sum_{j<2h} c_j H_j(u)\right)$ keeps $+1$ on $G_i$, uses $|L_h(i)|$ in $r(J)$, and preserves the signed quotient $c_j$ in $z_j = \operatorname{round}(c_j A_{G_i}/A_{H_j})$.
3. **Uniform $D_{64}$ vs. actual-$k$ $D_k$ (`0` discrepancies):** Across all retained and auxiliary rows of all `68` added ticks (and at `T = 127`), replacing $2^{64(r-m)}$ by the actual denominator power $2^{k(r-m)}$ produces **zero** changes in $D_R$, because the $r = m$ term carries $2^0 = 1$ with $2$-adic valuation $\le 120 < 110 + 64$.
4. **Independent no-split Bernstein cross-check & dual-prime matrix shear:** Directly bounding the unsplit integer-combination polynomial $\tilde{Q}(u) = A_{G_i} G_i(u) + \sum_j z_j A_{H_j} H_j(u)$ via Bernstein convex hulls agrees closely with the split formula (e.g., at `T = 2,256, node = 12`: `68,865` ppm vs `68,692` ppm), and applying the `789` integer row additions directly to the normalized matrices preserves full rank modulo both `1,000,000,007` and `998,244,353`.

---

## 4. Breaking Through `±127`: Exact Obstruction & Unimodular Mixed-Multiplicity Proof

### 4.1 Exact Rational Farkas Dual Proof of the Uniform-$p=12$ Single-Row Barrier at `T = ±127`
At $(a, k) = (127, 149)$ ($\ell = 10, M = 164$):
- $H_8^{(12)}$ ($\deg 164, m = 12$) has $U_{H_8^{(12)}} \approx 3.9067 \times 10^{45} > 1$, so at most $8$ standard rows can be omitted ($s \le 8$).
- $H_7^{(12)}$ ($\deg 163, m = 12$) has $E \cdot R + U \approx 0.033381 < 1$ (valid as an untouched basis row), but $A_{G_i^{(12)}} / A_{H_7^{(12)}} > 10^{18}$ forces $z_7 = 0$ in any damping sum.
- For each $i \in \{0, \dots, 6\}$ (and $12 - i$ by symmetry), [`verify_3041_and_attack_127.py`](file:///opt/lantern/scratch/v72_11_convergence_swarm_2026-12-28/tick127_audit/verify_3041_and_attack_127.py#L970-L1048) solves an $8 \times 9$ exact rational linear system at 9 Chebyshev-alternant points $u_0 < \dots < u_8 \in [0, 12] \cap \mathbb{Q}$ to obtain weights $w \in \mathbb{Q}^9$ satisfying $\sum_m w_m = 0$, $\sum_m w_m \int_0^{u_m} H_j^{(12)}(v)\,dv = 0$ ($0 \le j \le 6$), and $\|w\|_1 = 2$. Weak duality certifies:
  - $i \in \{4, 8\}$: $A_{G_i} r(J) \ge \mathbf{3.562275} > 1$
  - $i \in \{0, 12\}$: $A_{G_i} r(J) \ge \mathbf{6,848.994} > 1$
  - $i \in \{2, 10\}$: $A_{G_i} r(J) \ge \mathbf{132,078.46} > 1$
  - $i = 6$: $A_{G_6} r(J) \ge \mathbf{11,753,719.67} > 1$
  - $i \in \{3, 9\}, \{1, 11\}, \{5, 7\}$: $\ge 4.32 \times 10^7$, $1.38 \times 10^{10}$, $1.63 \times 10^{11} > 1$.

### 4.2 Exact Mixed-Multiplicity Basis + Unitriangular Shear $Z_{127} \in \mathrm{SL}_{13}(\mathbb{Z})$ + Bernstein Certificate
Define $S_8 = \{1, 3, 5, 6, 7, 9, 10, 11\}$ (leaving $\{0, 2, 4, 8, 12\}$ with $\nu_2(i!(12-i)!) \in \{9, 10\}$) and $S_9 = S_8 \cup \{2\}$ (leaving $\{0, 4, 8, 12\}$ with $\nu_2(i!(12-i)!) = 10$), and take the 13 monic integer polynomials of strictly ascending degrees $151, 152, \dots, 163$:
$$B_0(u) = W_{11}(u)\!\prod_{i \in S_8}(u-i),\qquad B_{1+j}(u) = B_0(u)(u-2)(u-6)^j\;\;(0 \le j \le 3),\qquad B_{5+\ell}(u) = W_{12}(u)(u-6)^\ell\;\;(0 \le \ell \le 7).$$

- **Root & Derivative Validity:** Every root of every $B_\alpha(u)$ ($\alpha = 0, \dots, 12$) lies in $\{0, 1, \dots, 12\} \subset [0, 12]$, so the anchor derivative bound $|F_{B_\alpha}(\rho t)| \le C_{12} n_\alpha! q^{n_\alpha - m_\alpha} / m_\alpha!$ holds unchanged for all $\rho \in [0, 12]$.
- **Analytic & Exact-Integer Full Rank:** Every $B_\alpha$ vanishes to order $\ge 11$ at the $5$ nodes outside $S_8$ and to order $\ge 12$ at the $8$ nodes in $S_8$. Any linear combination of $F_{B_\alpha}$ vanishing at all $13$ nodes $\{0, t, \dots, 12t\}$ therefore vanishes to order $\ge 12$ outside $S_8$ and $\ge 13$ on $S_8$, giving $5 \cdot 12 + 8 \cdot 13 = 164$ zeros at degree $\le 163$, hence vanishes identically; distinct degrees $151 \dots 163$ force all coefficients to zero. Moreover, [`verify_3041_and_attack_127.py`](file:///opt/lantern/scratch/v72_11_convergence_swarm_2026-12-28/tick127_audit/verify_3041_and_attack_127.py#L1067-L1158) explicitly constructs all $169$ exact integers of $M_{127} = (F_{B_\alpha}(\nu t)/D_{B_\alpha}) \in \mathbb{Z}^{13 \times 13}$ (up to `23,313` bits), verifies zero remainder on every division by $D_{B_\alpha}$, applies $\tilde{M}_{127} = Z_{127} M_{127}$ over $\mathbb{Z}$ where $Z_{127} = \begin{pmatrix} L_{5\times 5} & W_{5\times 8} \\ 0 & I_8 \end{pmatrix}$ has unit lower-triangular $L_{5\times 5}$ ($\det Z_{127} = +1$), and confirms nonsingularity modulo `1,000,000,007` and `998,244,353`.
- **Exact Bernstein Primitive Bounds (`13/13` Margin Rows $< 1$):** Using 1-subdivision exact integer de Casteljau Bernstein convex hulls on each unit interval $[m, m+1]$ ($0 \le m \le 11$) for rows $0..4$ and exact node primitives for untouched rows $5..12$:

| Row $r$ | Base $\deg$ | $m_r$ | $\log_2 D$ | Nonzero $Z_{127}[r, 0..4]$ | $\tilde{U}_r$ | Exact Area Bound | Certified LHS |
|---:|---:|---:|---:|---|---:|---:|---:|
| `0` | 151 | 11 | 143 | `[1, 0, 0, 0, 0]` | `8.06e-36` | `0.01239781` | **`0.01239781`** |
| `1` | 152 | 11 | 152 | `[0, 1, 0, 0, 0]` | `7.80e-36` | `0.00367764` | **`0.00367764`** |
| `2` | 153 | 11 | 153 | `[-316, -255, 1, 0, 0]` | `9.47e-36` | `0.00570264` | **`0.00570264`** |
| `3` | 154 | 11 | 157 | `[0, -20737, 0, 1, 0]` | `2.87e-35` | `0.00084558` | **`0.00084558`** |
| `4` | 155 | 11 | 158 | `[247431, 10028964, -21523, -474, 1]` | `6.39e-33` | `0.19110966` | **`0.19110966`** |
| `5..11` | 156..162 | 12 | 123..126 | `0` (identity on $H_0..H_6$) | `<= 2.87e-49` | `<= 1.10e-10` | **`<= 1.10e-10`** |
| `12` | 163 | 12 | 126 | `0` (identity on $H_7$) | `0.03338074` | `3.99e-08` | **`0.03338078`** |

*(Full exact integer entries of $Z_{127}[:, 5..12]$ are embedded in [`verify_3041_and_attack_127.py`](file:///opt/lantern/scratch/v72_11_convergence_swarm_2026-12-28/tick127_audit/verify_3041_and_attack_127.py#L86-L139) and [`tick127_receipt.json`](file:///opt/lantern/scratch/v72_11_convergence_swarm_2026-12-28/tick127_audit/tick127_receipt.json#L207-L420).)*

### 4.3 Contiguous Coverage Jump `±126 -> ±130` and Honest Boundary at `±131`
- `T = ±128` ($a = 1, k = 142$), `T = ±129` ($a = 129 = 3 \cdot 43, k = 149$), and `T = ±130` ($a = 65 = 5 \cdot 13, k = 148$) are already certified in `desktop_range.json`. Thus adding `±127` produces **`3,043` certified signed ticks** (`1,521` positive ticks) and contiguous certified range **`[-130, +130]`**.
- At **`T = ±131`** ($a = 131$ prime, $k = 149$), $(131/127)^{156} \approx 126.1658\times$ scales the degree-$155$ row bound from $\approx 0.191$ to $\approx 23.15 > 1$, leaving `±131` unproved by this degree-`151..163` basis.
- Across `32` high-order adversarial legal BF16 banks at `±127` and `32` at `±131` (including all `8` order-40 positive contact shapes at both orientations where the 4,800-bit wide interval is `OPEN` and the gap below $1/10$ is $\sim 2^{-5680}$, `8` order-26 paired-midpoint negative-contact exclusions, and `8` near-midpoint rounding-guard banks), the standalone centered reader achieves **`32/32` exact matches at `±127` and `32/32` exact matches at `±131` (`0` `HOLD`s)** against 7,200-bit exact interval ground truth.

---

## 5. `131,080`-Bit Delayed-Query vs. Online State Model & Integral Referee Scope

| Quantity | Bits | Whole Bytes | Exact Scope & Contract |
|---|---:|---:|---|
| Delayed-query streaming lower bound (33,003 / 32,533 cut) | `131,073` | `16,385` | $> 1.334879 \cdot 2^{131072}$ reachable prefix classes; excludes pure 16 KiB (`16,384` B) |
| Delayed-query streaming lower bound (33,372 / 32,164 cut, `DESKTOP.md`) | **`131,080`** | **`16,385`** | $> 143.432503 \cdot 2^{131072}$ reachable prefix classes; one pass, arbitrary order, no reread, delayed query $T \in \{1..7\}$, all channels charged, mandatory YES for $\eta \le 1/10 - 2^{-1059}$, no false YES |
| Offline full algebraic envelope rank (`review/codec`) | `131,553` | `16,445` | $> 1.226581 \cdot 2^{131552}$ and $< 2^{131553}$ tuples `(count, 256 statuses, D_j, N_{j,h})` including states unreachable by 65,536 BF16 tokens; variable-work colexicographic + $7 \times 64!$ Lehmer ranking |
| Online/decodable `Mixed` radix bank (`theory/LAYOUT.md`) | `131,656` | `16,457` | Exact bank + count/status (`+72` B above `16,385` B; costs 384 multi-precision unpack divisions) |
| Online/decodable `Shift` bit-field bank (`theory/LAYOUT.md`) | `132,040` | `16,505` | Exact bank + count/status (`+120` B above `16,385` B; shift/mask unpack) |
| Online `Byte-aligned` seven-bin bank | `133,816` | `16,727` | `4 + 7 * (21 + 64 * 37)` B (`+342` B above `16,385` B); `40,963` B full centered working budget (`+1,298` B ROM `+42` B ORDERS `+22,896` B scratch) |
| Desktop integral referee working budget (`contact/KERNEL.md`) | — | `46,992` | Replaces 42 B `ORDERS` with `6,058` B `map.bin` + `13` B scales; independent $\tanh(s/2)$ lift + Beta-integral sign rule (`132/132` NOs verified in `desktop_signs.json`) |

**Key Audit Conclusion:** The `60`-byte (`16,445 B - 16,385 B`) difference is **not** an online implementation gap because the two numbers measure different state spaces and computational models. Any online state-efficiency claim must compare against the same one-pass online contract (`16,457` B / `16,505` B / `16,727` B retained bank, or `40,963` B total working memory). Furthermore, Desktop's integral referee (`integral_reader.py`) does not use the centered degree-$M$ Taylor remainder, so the `2,905 -> 3,041 -> 3,043` Hermite tick certificates apply strictly to the centered reader, while the integral referee stands independently as an orthogonal mathematical sign check.

---

## 6. Reproducibility & File Manifest

Run from any working directory on a single CPU core (`< 21s` elapsed on Linux CPython 3.13, zero GPU, zero non-stdlib packages):

```bash
nice -n 19 python3 -B /opt/lantern/scratch/v72_11_convergence_swarm_2026-12-28/tick127_audit/verify_3041_and_attack_127.py
```

| Artifact | Absolute Path | SHA-256 |
|---|---|---|
| Standalone Verifier & `±127` Prover | `/opt/lantern/scratch/v72_11_convergence_swarm_2026-12-28/tick127_audit/verify_3041_and_attack_127.py` | `e5ec855fbc6afb3eba5a0aa68ed85671e8fa4e049ce5bef98752421bcc71ab4d` |
| Structured JSON Receipt & Matrices | `/opt/lantern/scratch/v72_11_convergence_swarm_2026-12-28/tick127_audit/tick127_receipt.json` | `a5a54f64c908e8f1f4fead48f0e7babfec3693d90cd63012df4ae9db19af05a0` |
| Full Technical Audit Report | `/opt/lantern/scratch/v72_11_convergence_swarm_2026-12-28/tick127_audit/TICK127_AUDIT_REPORT.md` | *(self)* |
