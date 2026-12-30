# Cobalt v2.4 Implementation Red-Team & Whole-Path Cost Repricing Report

**Swarm Track:** Project Lantern V72.11 Convergence Swarm (Option A) — Cobalt v2.4 Audit  
**Date:** 2026-12-28 (UTC)  
**Standing Guardrails:** `Real V72 = HOLD` · Zero quarantined `407` paths · `#426` paused · Zero local GPU execution · Zero SSH · Single-core `nice -n 19 python3 -B` only (`4.209 s` full audit runtime)  
**Artifacts Produced (this workspace only):**
- Audit driver: [redteam_v24_impl.py](file:///opt/lantern/scratch/v72_11_convergence_swarm_2026-12-28/v24_cobalt_audit/redteam_v24_impl.py)
- Structured JSON receipt: [v24_cobalt_cost_ledger.json](file:///opt/lantern/scratch/v72_11_convergence_swarm_2026-12-28/v24_cobalt_audit/v24_cobalt_cost_ledger.json) (`SHA-256: 369dd873ec70e76c9658af6a537e54f19e06340d21f69f36a991eede25bd0e5a`)

---

## Executive Verdict (Proofs vs. Observations Separated)

| Audit Pillar | Verdict | Headline Finding |
|---|---|---|
| **1. `abel.py` / `poly.py` Soundness & Budget** | **PASS (Soundness & Caps) · 3 Honest Completeness HOLDs** | `0/75` adversarial violations (containment, exact inclusive `1/10` referee, 32-corner gate, `24,576` credit cap, `1,023`-bit cap). Worst-case stress (all 4 value cols `e=13` + 257-key `detail` fallback) hits **`13,908 / 24,576` credits** (`43.4%` headroom) and **`705 / 1,023` bits**. Constructively found **3 BF16-feasible `A13` HOLDs** (e.g., `(1-X^6)^{17}` at `q=1`, true BF16 error `0.9956% < 10%`, honest `HOLD` due to `u > 2^{30}` prefix truncation + Q128 `fine` loss). |
| **1b. `checkroot.py` & `local.py` Audit** | **4 Honest Implementation Gaps Found** | **Gap 1 (HIGH if standalone):** `checkroot.check(t, rows, layers)` **never inspects slots `8..15`** used by `abel.read(..., detail=True)`. Corrupting one key in slot 8 passes `checkroot.check == True` while causing `abel.read(detail=True)` to certify a **false vector** (`referee == 'NO'`, `rel_err = 5.66e6`). *(Mitigated inside `compare.py` by prior `independent23.check`, so frozen v2.4 benchmark results stand, but standalone `checkroot.py` is incomplete for `detail=True` trees.)* Plus 3 low-severity validation gaps documented below. |
| **2a. Million-Row Packed Arena (`COBALT.md`)** | **EXACT VERIFICATION PASS** | Bit-by-bit verification confirms every level `j = 0..12` is minimal for two's-complement positive extremes (`+2^{14+j}` overflows 2B at `j=1` and 3B at `j=9`). Total arena **`55,769 B`** (`50,629 B` peaks + `5,140 B` carry; vs prior `66,820 B` without carry / `71,960 B` with carry). Exact 8,192-page simulation confirms all 13 peaks + carry (`55,769 B`) are simultaneously live at page `8,191`, leaving `9,767 B` inside `65,536 B` (`5,671 B` spare after `4,096 B` aux scratch). `packing.py` stdout SHA-256 independently reproduced (`4bede5f4...33f5ed`). |
| **2b. `+227,328` Q128 Witness & Common-Scale Nesting Proof** | **EXHAUSTIVE FINITE PROOF + COST WIN** | Reproduced exact **`+227,328` Q128** widening (`W/R = 224` at `m=6`; `2048 * 111 = 227,328`). Exhaustive check across **all `15,968` non-knot `(m, q, x)` tuples** proves **`0 / 15,968`** unrounded common-scale widenings (vs `128 / 15,968` early-rounded widenings, all at `x ∈ {-128, +128}`). By monotonicity of `floor`/`ceil`, **`H_Tight_CommonScale(v) ⊆ H_Stack(v)` unconditionally** — preserving `V729CrossPageCancellation.lean`'s conditional theorem while discharging its hypotheses. Across the 256-request Cobalt panel, `H_Tight_CommonScale` is **strictly cheaper** than `H_Tight` (**`-3,588` credits, `-3,056` `FloorDiv`s**, `256/256` nested, `max_bits = 562`), whereas explicit `H_Tight_Intersect` adds `+704` to `+766` credits/node. |
| **3. Whole-Path Cost Repricing (`P` vs `A13` vs `H-Tight`)** | **REGIME-DEPENDENT BREAK-EVEN + A100 BRIDGE** | `A13` strictly dominates `H-Tight` at all `Q ≥ 1` (faster seal *and* faster query). Against `v2.3 P`, `A13` breaks even in **`Q* = 2.04` queries** (mean wall-clock, all 1,664), **`0.89`** (fresh 256), **`0.46`** (34 recovered refusals), and **`1.60` queries** in unified AST credits once dead Newton slots `2..7` are skipped (`A13_streamlined`). **Honest negative regime:** on well-conditioned `primary` (`384/384` `P` root-only), `P` beats `A13` on both seal and query (`Q* = ∞`). Parallels real `NVIDIA A100-SXM4-80GB` `V72.10` `128K` findings directly. |

---

## 1. Line-by-Line Audit & Adversarial Red-Team (`abel.py`, `poly.py`, `checkroot.py`, `local.py`)

### 1.1 Exact-Rational Formula Verification (Mathematical Proofs)
- **Quantization & Taylor Tail in `poly.py`:** Verified via exact `Fraction` arithmetic that $e^4 / 2 < 27.29907502 < 28$ (degree-25 Taylor + geometric tail) and that `allowance = 28 + ceil((5 * |q|^19 << 38) / (304 * 4^18 * 18!))` upper-bounds the exact remainder $\sum_{\ell=19}^\infty (|q|/4)^\ell / \ell!$ for all $16$ magnitudes $|q| \in \{1,\dots,16\}$ (max `allowance = 776,446` at $|q| = 16$).
- **Bit-Shift vs. `divmod` Nearest-Integer Ties:** Verified across `165` boundary test points spanning $a \in \{0, 1, 7, 18, 30\}$, $j \in \{0, 1, 18\}$, exact positive/negative half-integer midpoints, and extrema $\pm 2^{a+7j}$: `abel.pack` (`((s << 39) + denom) >> (a + 7*j + 1)`) and `checkroot.check` (`q + int(2*r >= denom)`) match bit-for-bit, stay within $[-2^{38}, +2^{38}] \subset [-2^{39}, 2^{39}-1]$ (5-byte signed), and satisfy $-D \le 2(N - vD) < D$ (ties upward).
- **`delta_pair(v, dl, dh)` Sign Precondition (Audit Catch #3):** Verified exact outward interval multiplication across all 16 non-straddling sign pairs (`dl >= 0` or `dh <= 0`). Constructively verified that if `delta_pair` were ever passed a zero-straddling interval (`[10, 20] * [-5, 7]`), it returns `[-100, 70]` instead of the true `[-100, 140]`. Exhaustively verified on the pinned Q128 ROM that for all 32 legal queries $q \in [-16, 16] \setminus \{0\}$, $1 - \exp(q/512)$ stays strictly bounded away from zero (`(dl > 0 and dh > 0)` for $q < 0$, `(dl < 0 and dh < 0)` for $q > 0$), so the invariant holds across the entire legal contract.

### 1.2 Adversarial Stress Battery (18 Streams, 75 Metered Queries)
Every query was checked against unmodified `abel.read`, bit-width-tracked `WidthTrackingMeter`, `independent23.gate_check` (all 32 corners), and independent `old/referee.py` (`contains` + inclusive `1/10` `check`):

| Stress Class | Key Shape / Boundary Tested | `e` (cols 0..4) | `a` (cols 0..4) | Max Credits | Max Bits | Stages Observed | Soundness |
|---|---|---|---:|---:|---:|---|---|
| `S1_exact_u_2p30_a30_e3` | $(1-X^{32})^3 \cdot 32768$: exact $u = 2^{30} = 1{,}073{,}741{,}824$ | `[0,3,3,3,3]` | `[11,30,30,30,30]` | `1,830` | `697` | `4× root` | **0 violations** |
| `S2a/b_u_break_d4/d11_o13` | $(1-X^d)^{13}\cdot 27$: triggers `if u > 1<<30: break` | `e=12 / e=6` | `a=29 / a=30` | `2,258` | `632` | `root / detail` | **0 violations** |
| `S3a/b_moment_extrema` | $a=0$ & $a=18$ at $k=\pm 128$ (exact $\pm 2^{38}$ 5B moments) | `[0,0,0,…]` | `0 / 18` | `1,693` | **`705`** | `8× root` | **0 violations** |
| `S4a/b_nonzero_sum_adj` | Non-zero sum masks $1023$ adjacent pairs; shifted `(+65,-63)` | `[0,0,0,0,0]` | `18 / 7` | `2,526` | `695` | `root` + `detail` | **0 violations** |
| `S5a/b_zero_and_d256` | All-zero (`e=255`) & distance-256 zero-sum (`-128` vs `+128`) | `255 / 0` | `0 / 18` | `1,691` | `704` | `7× root` | **0 violations** |
| `S6a/b/c_high_order_p13..15` | Repeated roots $p=13$ (subnormal), $p=14$ (`>13`), $p=15$ (infeasible) | `e=13` | `5 / 2` | `2,323` | `547` | `root` + honest `hold` | **0 violations** |
| **`S7a/b_feasible_A13_HOLD`** | **$(1-X^6)^{17}$ & $(1-X^5)^{17}$ at $q=\pm 1$: `u>2^{30}` caps `e`** | **`e=10 / 12`** | **`a=30`** | `2,498` | `587` | **3 feasible `HOLD`s** | **0 violations** |
| `S8a/b_unit_and_e8_shift` | Exact unit/zero & $e^8 \approx 2981\times$ key leverage | `[0,0,…]` | `18 / 0` | `1,695` | `694` | `8× root` | **0 violations** |
| **`S9a_worst_credit_257k`** | **All 4 value cols `e=13` root fail $\to$ 257-key `detail`** | **`[0,13,13,13,13]`** | `[11,1,1,1,1]` | **`13,908`** | `530` | `hold` (after `poly+fine`) | **0 violations** |
| **`S9b_worst_cert_257k`** | **3 cols `e=13` + 1 shifted col $\to$ 257-key `detail` YES** | `[0,13,13,13,0]` | `[11,0,0,0,7]` | **`13,844`** | `673` | `detail` YES | **0 violations** |

- **Budget & Width Ceilings Verified:** Even when forcing all 4 value columns to pay the maximum `e = 13` Abel layers (`52` calls to `delta_pair`) AND fail root certification into a full 257-key `detail` scan (`fine.py`), `abel.read` peaks at **`13,908 / 24,576` credits** (`43.41%` headroom), **`19` `FloorDiv`s**, **`34` `wide` ops**, **`9/15` summary slots**, **`0/2` raw opens**, and **`705 / 1,023` magnitude bits** (`318` bits below `OverflowError`). Resident logical memory matches `171,665 B` (`31×512 = 15,872 B` tree + `20,480 B` raw + `69,649 B` Q128 ROM + `128 B` descriptor + `65,536 B` workspace); actual `A13` query scratch needs `4,984 B` and streaming seal scratch needs `11,820 B` inside `65,536 B`.
- **Constructive Completeness Frontier (3 BF16-Feasible `A13` HOLD Witnesses):**
  1. `S7a` — $(1-X^6)^{17}$ at $q = +1$: `prefix()` stops at `e = 10, a = 30` due to `u > 2^{30}`; `poly` + Q128 `detail` both abstain (`HOLD`, `2,421` credits), even though BF16 word `0x8032` passes the referee with **`0.9956%`** relative error.
  2. `S7a` at $q = -1$: `HOLD` (`2,414` credits), whereas `0x004a` passes at **`0.5494%`** error.
  3. `S7b` — $(1-X^5)^{17}$ at $q = +1$: `e = 12, a = 30`, `HOLD` (`2,443` credits), whereas `0x8002` passes at **`9.4816% < 10%`**.
  *Soundness is 100% preserved (honest `HOLD`, zero false accepts).*

### 1.3 Honest Implementation Gaps Found in `checkroot.py` and Exploratory `local.py`
1. **Gap 1 — Standalone `checkroot.py` Does NOT Verify Fallback Shards `8..15` (`HIGH` if used standalone; mitigated in `compare.py`):**
   - `checkroot.check(t, rows, layers)` validates only `len(t) == 31*512`, root padding `t[485:512] == 0`, and the 485-byte root `t[0:485]`. It **never inspects `t[512:]`**, including slots `8..15` (`t[7*512 : 15*512]`) consumed by `abel.read(..., detail=True)`.
   - **Constructive exploit verified:** On `rows = [(-128, 65, 0, 0, 0), (-127, -63, 0, 0, 0)] + [(128, 0, 0, 0, 0)]*2046` at $q = 16$, mutating key `-128`'s signed `v0` sum in slot 8 from `+65` to `+1000` still passes **`checkroot.check(t_mut, rows, 13) == True`**, yet causes `abel.read(t_mut, rom, 16, detail=True)` to fall back to `detail` and certify **`0x35a1`** (vs. clean `0x2a6e`), which **FAILS the independent 1/10 referee (`verdict = 'NO'`, `rel_err = 5,664,248.1×`)**.
   - *Fair provenance note:* In `compare.py`, `independent23.check(rows, m, t)` runs on slots `1..31` *before* `abel.seal` overwrites slot 1, protecting the frozen v2.4 run. Any standalone caller validating an `A13` tree for `detail=True` **must** verify slots `8..15` as well.
2. **Gap 2 — `checkroot.py` Non-Canonical `p` & Unvalidated `rows` (`LOW`):**
   - `checkroot.check` caught `13/13` single-bit root corruptions (`0..484` and padding `485..511`), but accepts suboptimal valid `p` (e.g., `p = 0` when canonical `abel.seal` emits `p = 13` — sound for enclosure, not canonical byte pinning). It also omits `len(rows) == 2048` and `-128 <= k <= 128` checks: appending `(129, 50, 0, 0, 0)` to a stream passes `checkroot.check` on nonzero columns (only caught on `p == 255` zero columns).
3. **Gap 3 — Exploratory `local.py` / `localpoly.py` Unpack Validation (`LOW`, outside frozen `A13`):**
   - `local.unpack` checks `not any(b[p+1:p+97])` on zero columns (`e == 255`) instead of `b[p+1:p+100]` (leaving the 3-byte `anchor`/`bpow` tail unvalidated), and omits `bpow <= 7` and `-128 <= anchor <= 128` bounds checks (passing `bpow = 8` raises `ValueError: negative shift count` inside `localpoly.py`).

---

## 2. Independent Verification of Both Million-Row `COBALT.md` Findings

### 2.1 Finding (a): Packed Peak Widths, Carry & Simultaneous Scratch (`55,769 B` vs. `66,820 B`)
Every level `j = 0..12` holds at most $2^{7+j}$ rows, requiring $8+j$ unsigned bits for count $n$ and **$16+j$ two's-complement signed bits** for each value sum $|S| \le 2^{14+j}$ (because positive extreme $+2^{14+j}$ exceeds $2^{8(v-1)-1}-1$ whenever one fewer byte is used — critically at **`j = 1`** where $+32{,}768 > 32{,}767$ overflows 2B signed, and **`j = 9`** where $+8{,}388{,}608 > 8{,}388{,}607$ overflows 3B signed):

| Levels `j` | Max Rows $2^{7+j}$ | Max $|S|$ ($2^{14+j}$) | Min Bits `(u, s)` | Bytes `(u, v)` | Stride / Key | Peaks | Total Bytes (`×257`) | Minimal? |
|---|---:|---:|---|---:|---:|---:|---:|---|
| `0` | `128` | `16,384` | `(8, 16)` | `(1, 2)` | `9 B` | `1` | `2,313 B` | Exact (`1B`/`2B`) |
| `1..8` | `256..32,768` | `32,768..4,194,304` | `(9..16, 17..24)` | `(2, 3)` | `14 B` | `8` | `28,784 B` | Exact (`+32,768` needs `3B`) |
| `9..12` | `65,536..524,288` | `8,388,608..67,108,864` | `(17..20, 25..28)` | `(3, 4)` | `19 B` | `4` | `19,532 B` | Exact (`+8,388,608` needs `4B`) |
| **13 Peaks** | — | — | `1,326 b/key` | — | **`197 B`** | **`13`** | **`50,629 B`** | Byte-aligned (`42,598 B` bit-packed floor) |
| **Carry (`<Iiiii`)** | `1,048,576` ($2^{20}$) | `134,217,728` ($2^{27}$) | `(21, 29)` | `(4, 4)` | **`20 B`** | `1` | **`5,140 B`** | Fits `uint32`/`int32` |
| **Total Arena** | — | — | — | — | **`217 B`** | **`13+1`** | **`55,769 B`** | **Matches `COBALT.md` exact** |

- **Prior Overrun Confirmed:** Unpacked `13 × 5,140 = 66,820 B` exceeded `65,536 B` by `1,284 B` *before* the incoming carry (`14 × 5,140 = 71,960 B`, exceeding by `6,424 B`).
- **Simultaneous Occupancy & Scratch Verified:** Exact 8,192-page simulation confirms all 13 levels + incoming carry (**`55,769 B`**) are simultaneously live on page `8,191` (`0b1_1111_1111_1111`). Remaining `9,767 B` inside `65,536 B` accommodates `512 B` root + `1,280 B` page buffer + `2,304 B` scalar scratch (`59,865 B` total; **`5,671 B` spare**). All 9 degree-7 1M-row moment fields fit signed `8B`/`12B` (`max 81 bits <= 96 bits`). Scaling to `2M` rows (`16,384` pages, adding level 13 = `4,883 B`) reaches `60,652 B` (leaving `4,884 B`).
- **Independent Replay Match:** Running `nice -n 19 python3 -IBS packing.py` produced exact stdout SHA-256 `4bede5f41776125a58ab00b702c689811d44066f1fe9683c056123303e33f5ed`, matching `COBALT.md`.

### 2.2 Finding (b): `+227,328` Q128 Witness, Exhaustive Common-Scale Proof & Op-by-Op Pricing
- **Exact Reproduction & Origin:** On `1,024 × (-128, 1, 0, 0, 0) + 1,024 × (+128, 1, 0, 0, 0)` (`m = 6, q = 1`, `wire_sha256 = eda255ab...7366f1`), `H_Tight` widens both endpoints of coordinates 0 and 1 by **exact `+227,328` Q128 units** (`words = 0x3c00, 0, 0, 0`). Cause: `eval_F_x` rounds `r / W` outward *before* multiplying by `v_pos + v_neg = 2,048 · W`, amplifying a `< 1`-unit rounding loss by $2048 \cdot (W/R) = 2048 \cdot 224 = 458{,}752$ (actual fractional loss $\approx 111/224 \implies 2048 \times 111 = 227{,}328$).
- **Exhaustive Finite Proof (`15,968` Non-Knot Tuples):** Across all $m \in \{6, 7\}$, all $32$ nonzero $q \in [-16, 16]$, and all $257 - (m+1)$ non-knot ticks $x \in [-128, 128] \setminus g$ (`15,968` tuples total):
  - **Current early-rounded `H_Tight`:** widens on **`128 / 15,968`** tuples — **exclusively at $x \in \{-128, +128\}$** ($2 \text{ degrees} \times 32 \text{ queries} \times 2 \text{ endpoints}$).
  - **Unrounded common-scale (`H_Tight_CommonScale`):** widens on **`0 / 15,968`** tuples! Putting $(r_1, h_1)$ and $(r_2, h_2)$ on common denominator $H = h_1$ (if $h_1 = h_2$) else $h_1 h_2$, and performing a **single** final `rounded((t·H + rem), R·H)`, preserves the exact rational inequality $r_{\text{glob},\text{lo}}/W \le u_{\text{lo}}/H \le u_{\text{hi}}/H \le r_{\text{glob},\text{hi}}/W$ before monotone `floor`/`ceil`. Therefore:
    $$\text{H\_Tight\_CommonScale}(v) \subseteq \text{H\_Stack}(v) \quad \text{UNCONDITIONALLY for all valid } v, m \in \{6,7\}, q \in [-16,16]\setminus\{0\}.$$
  - **Lean Continuity:** Leaves `LanternV729CrossPageCancellation.monotone_divided_diff_subinterval_hull_sound` in [V729CrossPageCancellation.lean](file:///opt/lantern/scratch/v72_11_convergence_swarm_2026-12-28/lean_v72_11/LanternCore/V729CrossPageCancellation.lean) untouched while discharging its exact hypotheses (`hgL1, hgL2, hgU1, hgU2`) on the rational grid.

#### Exact AST-Metered Op Pricing (`old/meter.py` Tariff, Zero Unmetered Ops)

| Test Case (`m, q`) | `H_Stack` Cr (`div`) | `H_Tight` Cr (`div`) / Max Widen | **`H_Tight_CommonScale` Cr (`Δ`, `div`, `wide`, `max_b`)** | `H_Tight_Intersect` Cr (`Δ`, `div`) |
|---|---:|---|---|---|
| `witness_full_span` (`6, 1`) | `1,326` (`18`) | `1,347` (`22`) / **`+227,328`** | **`1,339` (`-8`, `18`, `22`, `551b`) — `0` delta!** | `2,051` (`+704`, `32`) |
| `asym_left_edge [-128,0]` (`6, 1`) | `1,326` (`18`) | `1,351` (`22`) / **`+180,224`** | **`1,355` (`+4`, `18`, `22`, `551b`) — nested!** | `2,055` (`+704`, `32`) |
| `asym_h1_ne_h2 [-128,127]` (`7, 16`) | `1,574` (`22`) | `1,587` (`26`) / **`+9,123,344`** | **`1,591` (`+4`, `22`, `34`, `576b`) — nested!** | `2,353` (`+766`, `36`) |
| `interior_knot_step` (`7, 1`) | `1,439` (`19`) | `1,454` (`23`) / `0` | **`1,446` (`-8`, `19`, `22`, `565b`) — nested!** | `2,220` (`+766`, `33`) |
| `split_rv_ne_rmass` (`7, 16`) | `1,441` (`19`) | `1,708` (`27`) / **`+74,133`** | **`1,679` (`-29`, `19`, `22`, `560b`) — nested!** | `2,474` (`+766`, `37`) |
| **Cobalt 256-Req Panel Total** | — | `851,585` cr (`13,312` div) | **`847,997` cr (`-3,588`), `10,256` div (`-3,056`), `256/256` nested, `max 562b`!** | — |

**Key Insight:** `H_Tight_CommonScale` eliminates early `FloorDiv`s (`-4` to `-8` divisions/node = `-32` to `-64` credits), adds zero extra `wide` ops (`<= 368` bits in `moment_tight_common`), proves unconditional nesting, and is **net cheaper across the 256-request Cobalt panel** than original `H_Tight` (saving `3,588` credits and `3,056` divisions), whereas explicit `H_Tight_Intersect` costs `+704` to `+766` extra credits per node!

---

## 3. Whole-Path Cost-Repricing Ledger (`v2.3 P` vs. `v2.4 A13` vs. `H-Tight`)

### 3.1 Full Per-Operation & Sealing Breakdown (Pinned to `measured/proofs.xz`, `times.csv`, `builds.csv`)

| Scope & Method | Cert / Root | Seal (ms med / mean) | Seal Credits (`old/meter` tariff) | Query (ms med / mean) | Query Cr (mean / max) | `wide` (mean) | `FloorDiv` (mean) | `ROM` (mean) | Summary Reads (`×512B`) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **All (`1,664` req / `416` streams)** | | | | | | | | | |
| `H-Tight` | `1524 / 1520` | `12.514 / 17.728` | `378,345` | `1.295 / 2.293` | `2,754.2 / 24,576` | `37.2` | `43.3` | `13.1` | `2.20` (`1,126 B`) |
| `v2.3 P` | `1662 / 1480` | `6.035 / 6.070` | `34,684` | `1.170 / 1.826` | `2,164.3 / 13,408` | `23.9` | `19.8` | `24.7` | `1.89` (`965 B`) |
| **`v2.4 A13`** | **`1664 / 1664`** | `7.819 / 7.810` | `59,258` (`36,098`\* / `24,573`†) | **`0.793 / 0.973`** | **`1,282.7 / 2,264`** | **`22.8`** | **`9.8`** | **`1.0`** | **`1.00` (`512 B`)** |
| `X` (direct bins) | `1662 / 0` | `6.035 / 6.070` | `34,684` | `5.989 / 6.100` | `6,866.2 / 11,831` | `21.4` | `2.3` | `143.8` | `8.00` (`4,096 B`) |
| **Fresh `new` (`256` req / `64` streams)** | | | | | | | | | |
| `H-Tight` | `182 / 182` | `13.682 / 21.698` | `449,105` | `1.352 / 5.105` | `6,101.0 / 24,576` | `75.0` | `95.9` | `22.5` | `5.05` (`2,584 B`) |
| `v2.3 P` | `254 / 175` | `6.384 / 6.397` | `34,431` | `1.294 / 3.275` | `3,725.1 / 13,408` | `30.0` | `21.3` | `56.8` | `3.53` (`1,808 B`) |
| **`v2.4 A13`** | **`256 / 256`** | `8.095 / 8.213` | `63,402` (`40,496`\* / `28,971`†) | `1.313 / 1.227` | **`1,561.5 / 2,264`** | **`26.1`** | **`12.4`** | **`1.0`** | **`1.00` (`512 B`)** |
| **Target 34 Refusals (`34` req / `16` streams)** | | | | | | | | | |
| `H-Tight` | `0 / 0` | `35.761 / 36.270` | `781,272` | `13.112 / 13.035` | `15,989.0 / 16,497` | `272.0` | `249.5` | `37.5` | `15.00` (`7,680 B`) |
| `v2.3 P` | `34 / 0` | `7.436 / 7.288` | `52,297` | `11.349 / 11.338` | `13,220.0 / 13,295` | `68.0` | `25.5` | `263.4` | `9.00` (`4,608 B`) |
| **`v2.4 A13`** | **`34 / 34`** | `12.023 / 11.937` | `129,131` (`88,359`\*) | **`1.330 / 1.334`** | **`1,736.7 / 1,744`** | **`34.0`** | **`15.0`** | **`1.0`** | **`1.00` (`512 B`)** |
| **Well-Conditioned `primary` (`384` req — Honest Negative Regime for `A13`!)** | | | | | | | | | |
| `v2.3 P` | `384 / 384` | **`6.137 / 6.001`** | **`31,228`** | **`1.256 / 1.218`** | **`1,529.5 / 1,596`** | **`32.6`** | `21.5` | `9.5` | `1.00` (`512 B`) |
| `v2.4 A13` | `384 / 384` | `9.067 / 8.808` | `76,916` (`57,214`\*) | `1.270 / 1.234` | `1,715.7 / 1,895` | `34.0` | **`15.0`** | **`1.0`** | `1.00` (`512 B`) |

*\* `A13_streamlined` builds only shards `8..15` + `abel.seal` (skipping unused Newton slots `2..7` that `compare.py`'s `engine.build + abel.seal` pays `~23.2K` dead credits for). † `A13_root_rebuild_only` is the incremental root rebuild cost when shards `8..15` are updated in place (`A13` roots cannot be merged directly).*

### 3.2 Repeated Queries per Update (`Q = 1, 8, 64, 512`) & Exact Amortization Break-Evens `Q*`

| Scope & Method | `Q = 1` (ms/q · cr/q) | `Q = 8` (ms/q · cr/q) | `Q = 64` (ms/q · cr/q) | `Q = 512` (ms/q · cr/q) | Break-Even `Q*` (`A13` beats `P`) |
|---|---:|---:|---:|---:|---|
| **All (`1,664`)** | | | | | |
| `H-Tight` | `20.02 ms · 381.1K cr` | `4.51 ms · 50.0K cr` | `2.57 ms · 8.67K cr` | `2.33 ms · 3.49K cr` | `A13` beats `H` at **`Q* = 0`** (all `Q ≥ 1`) |
| `v2.3 P` | **`7.90 ms · 36.8K cr`** | `2.59 ms · 6.50K cr` | `1.92 ms · 2.71K cr` | `1.84 ms · 2.23K cr` | — |
| **`v2.4 A13`** | `8.78 ms · 60.5K cr` | **`1.95 ms`** · `8.69K cr` | **`1.09 ms · 2.21K cr`** | **`0.99 ms · 1.40K cr`** | **Wall mean: `2.04` · Wall med: `4.73`** / Cr full: `27.87` · **Cr streamlined: `1.60`** |
| **Fresh `new` (`256`)** | | | | | |
| `H-Tight` | `26.80 ms · 455.2K cr` | `7.82 ms · 62.2K cr` | `5.44 ms · 13.12K cr` | `5.15 ms · 6.98K cr` | `A13` beats `H` at **`Q* = 0`** |
| `v2.3 P` | `9.67 ms · 38.2K cr` | `4.07 ms · 8.03K cr` | `3.38 ms · 4.26K cr` | `3.29 ms · 3.79K cr` | — |
| **`v2.4 A13`** | **`9.44 ms`** · `65.0K cr` | **`2.25 ms`** · `9.49K cr` | **`1.36 ms · 2.55K cr`** | **`1.24 ms · 1.69K cr`** | **Wall mean: `0.89`** (med: `∞`, `P` med `1.294 < 1.313 ms`) / Cr full: `13.39` · **Cr streamlined: `2.80`** |
| **Target 34 (`34`)** | | | | | |
| `H-Tight` (`0/34` YES) | `49.31 ms · 797.3K cr` | `17.57 ms · 113.6K cr` | `13.60 ms · 28.20K cr` | `13.11 ms · 17.51K cr` | `A13` beats `H` at **`Q* = 0`** |
| `v2.3 P` | `18.63 ms · 65.5K cr` | `12.25 ms · 19.76K cr` | `11.45 ms · 14.04K cr` | `11.35 ms · 13.32K cr` | — |
| **`v2.4 A13`** | **`13.27 ms`** · `130.9K cr` | **`2.83 ms · 17.88K cr`** | **`1.52 ms · 3.75K cr`** | **`1.36 ms · 1.99K cr`** | **Wall mean/med: `0.46`** / Cr full: `6.69` · **Cr streamlined: `3.14`** |
| **Primary (`384`)** | | | | | |
| `v2.3 P` | **`7.22 ms · 32.8K cr`** | **`1.97 ms · 5.43K cr`** | **`1.31 ms · 2.02K cr`** | **`1.23 ms · 1.59K cr`** | **`P` dominates `A13` at all `Q ≥ 1`** (`Q* = ∞`!) |
| `v2.4 A13` | `10.04 ms · 78.6K cr` | `2.34 ms · 11.33K cr` | `1.37 ms · 2.92K cr` | `1.25 ms · 1.87K cr` | — |

---

## 4. Bridge to Real `NVIDIA A100-SXM4-80GB` `V72.10` `128K` Hardware Findings

Pinned directly to our verified Colab Ultra Mission (4) A100-80GB receipt ([a100_80gb_m4_summary_receipt.json](file:///opt/lantern/scratch/v72_10_fused_gqa_colab_mission4_2026-12-28/a100_80gb_m4_summary_receipt.json), `Qwen/Qwen2.5-7B-Instruct`, `D=128, H_q=28, H_kv=4, GQA=7, T=131,076` YaRN 4×, `840/840` heads certified, `0` violations, `Real V72 = HOLD`):

| `A100-80GB` `128K` (`B=16`) Metric (Layer `L07`, `81.2%` KV Skip) | `Q = 1` | `Q = 8` | `Q = 64` | `Q = 512` | Break-Even `Q*` |
|---|---:|---:|---:|---:|---|
| Full GPU Seal (`53.871 ms`, `1,516.9×` vs CPU `81,714.6 ms`; inc-1 page `0.519 ms`) amortized + `V72.10_GQA` (`6.356 ms`) | `60.227 ms` | `13.090 ms` | `7.198 ms` | `6.461 ms` | — |
| vs. `Dense_PerHead` (`18.252 ms`) | `0.30×` | **`1.39×`** | **`2.54×`** | **`2.82×`** | **`Q* = 4.53` decode batches** |
| vs. Matched `Dense_BF16_GQA` (`5.230 ms`) | `0.09×` | `0.40×` | `0.73×` | `0.81×` | **`NEVER` on `V72.10`** (`0.82×` steady-state) |

**Two Structural Laws Connecting Scalar v2.4 and Real A100-80GB `V72.10` `128K`:**
1. **Rare Escalations Dominate Whole-Path Mean Latency:** Just as `v2.3 P`'s `31.6%` `detail` fallbacks on `new` inflate its mean query time from `1.294 ms` median to `3.275 ms` mean (making `A13` win at `Q* = 0.89`), on `A100-80GB` `128K`, just **`0.71%`** (`6/840`) Tier-2 escalated heads running single-block FP64 Dekker consume **`309.5–335.4 ms`** (`98%` of layer time on `L00`/`L27`!). That directly motivates `V72.11`'s **Split-K parallel Tier-2 Dekker** (`~30–60×` tail reduction).
2. **Summary Byte Reduction Alone Does Not Guarantee Wall-Clock Speedup Over Matched Dense Baselines:** On scalar `primary`, `A13` reads 1 summary (`512 B`, 1 ROM fetch) yet trails `P` in wall-clock and credits because its degree-18 Horner polynomial pays higher fixed arithmetic when `P` doesn't escalate. On real `A100-80GB` `L07`, `V72.10_GQA` skips **`81.2%`** of cold KV pages yet trails matched `Dense_BF16_GQA` (`6.356 ms` vs `5.230 ms`, `0.82×`) because `-fmad=false` scalar FP32 Stage-0 is ALU-bound on A100 (`19.5 TF / 2,039 GB/s`). That directly motivates `V72.11`'s **exact integer `__dp4a` / INT8 Tensor Core Stage-0**, confirming Astra's warning in `Lantern_v2_4_Crew.txt` (*"A byte ratio alone leaves wall-clock speed open"*).
