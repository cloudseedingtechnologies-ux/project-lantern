# Pre-Registration: Astra v2.5 500-Byte Selective Translation Comparison

**Date:** 28 December 2026  
**Branch:** Project Lantern × Evidence Engine v2.5 (CPU research branch; `Real V72 = HOLD`, archived `407` quarantined, `#426` paused)  
**Pre-registration status:** **LOCKED BEFORE DRAWING UNSEEN SEED `202612287211` — ZERO REROLLING, ZERO POST-HOC RULE EDITS.**  
**Reference baseline:** Frozen Astra v2.4 `A13` (`abel.py` + `poly.py`, 485-byte root).

---

## 1. Scientific Question

In Astra v2.4 (`PROOF.md`, `translation.py`, `local.py`, `localpoly.py`), unconditional per-column translation (`local.py`, 500-byte root) eliminated all `460/512` detail fallbacks on the constructed translation stress sweep (`translation.csv`), certifying `512/512` at the root, with zero lost deliveries and one accurate word change on the `1,664` main v2.4 requests (`curvature_06`, `q = 16`). However, `localpoly.py` spent **+3,760 extra floor divisions** (`20,032` vs `16,272` for `A13`) and **+119,052 extra numerical credits** (`2,253,519` vs `2,134,467`) on the `1,664` main requests, and translated broad asymmetric columns (`b_s = 7, h != 0`) without shrinking the power-of-two radius bound.

This pre-registered experiment registers **one exact 500-byte root summary format** and **one shared metered online reader (`poly_v25`)** to compare **four frozen methods** (`A13` reference, `never-shift`, `always-shift`, `selective-shift`) under fixed v2.4 budgets on:
1. All `6` historical Astra v2.4 panels (`416` streams, `1,664` requests) and the `512`-case v2.4 translation stress sweep (regression, parity, and exact division-savings audit), and
2. A **fresh unseen multi-regime challenge** drawn **once** with deterministic seed `seed = "202612287211"` (`64` streams, `256` requests) spanning broad supports, one distant low-mass key, unequal pairs (off-center and near-origin), repeated finite differences, exact row permutations, and provably impossible subnormal cases.

All negative results, fallbacks, lost accurate deliveries, actual delivered-word changes, and any regime where saving divisions or shift work hurts proof coverage will be reported in full.

---

## 2. Exact 500-Byte Summary Record Format

The logical tree preserves all `31` fixed `512`-byte slots (`15,872` bytes). Slots `8..15` remain the unchanged merged exact key-shard histograms (`v2.3`/`v2.4`) used by the `detail` fallback (`fine.py`). Slot `1` (the `512`-byte root record) holds **five consecutive `100`-byte column records** (`500` bytes total) followed by **`12` strictly zero padding bytes** (leaving `12 B` headroom inside the `512 B` record limit):

| Byte Offset (within slot 1) | Size | Type | Meaning & Validity Invariant |
|---|---:|---|---|
| `100*i + 0` | `1 B` | `uint8` | `e`: Abel prefix-difference order `0 <= e <= 13`, or `255` for identically zero column (`col i`, `i in 0..4`). |
| `100*i + 1` | `1 B` | `uint8` | `a`: scale exponent `0 <= a <= 30`, satisfying `2^(a-1) < ||v||_1 <= 2^a` (or `0` when `e == 255`). |
| `100*i + 2 .. 100*i + 96` | `95 B` | `19 × int40 LE` | `c[0..18]`: signed 5-byte little-endian quantized moments of `(k - anchor)/128` at scale `2^(38-a)`, single nearest-integer quantization with ties upward (`-den <= 2*(num - c_l*den) < den`, `den = 2^(a + 7*l)`). All zero when `e == 255`. |
| `100*i + 97 .. 100*i + 98` | `2 B` | `int16 LE` | `anchor` ($h$): integer translation anchor with `-128 <= anchor <= 128` (`0` when unshifted or `e == 255`). |
| `100*i + 99` | `1 B` | `uint8` | `b`: tight power-of-two radius exponent around `anchor`, `0 <= b <= 7`, satisfying `rad = max(1, max_{k : v_k != 0} |k - anchor|)` and `2^b >= rad`, with `b == 0` iff `rad == 1` and `2^(b-1) < rad` otherwise (`0` when `e == 255`). |
| `500 .. 511` | `12 B` | `bytes` | Strictly zero padding (`0x00 * 12`). Any nonzero padding byte fails decode and seal verification. |

**Canonical zero-column rule:** If `e == 255`, ALL `99` remaining bytes `100*i + 1 .. 100*i + 99` MUST be zero (including `anchor` and `b`).

**Prefix-difference rule (shared unchanged with `A13`):** For each column, extract up to `13` prefix sums while `sum(col) == 0` and `||b||_1 <= 2^30`, selecting the order `e` minimizing `||b||_1 / 31^e` (ties broken by smaller `e`). Denominator column `i = 0` has positive sum whenever rows exist, so `e = 0`.

**Wire compatibility:** Under `always-shift` (`anchor = (k_min + k_max) // 2`), this `500`-byte root format is byte-for-byte identical to Astra v2.4's `local.py` root record.

---

## 3. Query-Blind Taylor Allowance Theorem & Shared Online Reader (`poly_v25`)

For a nonempty post-prefix column with vector $v$, scale $\|v\|_1 \le 2^a$, anchor $h \in [-128, 128]$, radius $R = \max_{k : v_k \neq 0} |k - h| \le 2^b$ ($0 \le b \le 7$), degree $m = 18$, $W = 4^{18} \cdot 18!$, and integer query tick $1 \le |q| \le 16$:

1. **Coefficient quantization error** (in units of $2^{a-38}$): at most $\frac{1}{2} \sum_{\ell=0}^{18} \frac{(|q|/4)^\ell}{\ell!} < \frac{e^4}{2} < 27.3 < 28$ (unchanged from `PROOF.md`).
2. **Taylor tail bound** (in units of $2^{a-38}$):
   $$T(q, b) = \left\lceil \frac{5 |q|^{19} \cdot 2^{38}}{304 \cdot W \cdot 2^{19(7-b)}} \right\rceil.$$
3. **Exact closed-form evaluation for $b \le 6$ across ALL $1 \le |q| \le 16$:**
   - For $b \le 5$ ($R \le 32$):
     $$\frac{5 |q|^{19} 2^{38}}{304 W \cdot 2^{19(7-b)}} \le \frac{5 \cdot 16^{19} 2^{38}}{304 \cdot 4^{18} 18! \cdot 2^{38}} = \frac{5 \cdot 4^{18}}{19 \cdot 18!} = \frac{343{,}597{,}383{,}680}{121{,}645{,}100{,}408{,}832{,}000} \approx 2.825 \times 10^{-6} < 1.$$
     Therefore $T(q, b) = 1$ identically for every $b \in \{0,1,2,3,4,5\}$ and every $1 \le |q| \le 16$, giving exact allowance $28 + 1 = 29$.
   - For $b = 6$ ($33 \le R \le 64$):
     - For $|q| \le 15$: $\frac{5 \cdot 15^{19} 2^{38}}{304 W \cdot 2^{19}} \approx 0.4345 < 1 \implies T(q, 6) = 1$, exact allowance $= 29$.
     - For $|q| = 16$: $\frac{5 \cdot 16^{19} 2^{38}}{304 W \cdot 2^{19}} \approx 1.4809 \in (1, 2] \implies T(16, 6) = 2$, exact allowance $= 30$.
   - For $b = 7$ ($65 \le R \le 128$): $T(q, 7)$ ranges from $1$ ($|q| \le 7$) up to $T(16, 7) = 776{,}418$.
4. **Query-blind worst-case allowance** (depending ONLY on sealed radius exponent $b$):
   $$A_{\max}(b) = 28 + \max_{1 \le |q| \le 16} T(q, b) = \begin{cases} 29 & b \in \{0, 1, 2, 3, 4, 5\}, \\ 30 & b = 6, \\ 776{,}446 & b = 7. \end{cases}$$

### Shared Online Kernel `poly_v25` (used identically by `never-shift`, `always-shift`, and `selective-shift`)

- Computes $W = 4^{18} \cdot 18!$ once.
- For any column with `b == 7`, computes `base_err = (28 + ceil((5 * |q|^19) << 38, 304 * W)) * W` **lazily at most once per query** (sharing that single `FloorDiv` across all `b == 7` columns; if no column has `b == 7`, **0** tail `FloorDiv`s are executed!).
- For any column with `b == 6`, sets `err = 30 * W` if `abs(q) == 16` else `29 * W` (**0** tail `FloorDiv`s, bit-for-bit identical integer value to `localpoly.py`!).
- For any column with `b <= 5`, sets `err = 29 * W` (**0** tail `FloorDiv`s, bit-for-bit identical integer value to `localpoly.py`!).
- Evaluates scaled degree-18 Horner polynomial, converts to outward Q192 interval via `rounded(..., W)` (`2` `FloorDiv`s per nonzero column), applies `e` outward `delta_pair(v, dl, dh)` multiplications for `(1 - X)^e`, and **only if `anchor != 0`** fetches `wt(rom, q * anchor)` (`|q * anchor| <= 2048`) and applies `delta_pair(v, l, h)`.
- On root gate refusal (`HOLD`), falls back to the unchanged `detail` kernel (`fine.py`) over exact key-shard summaries in slots `8..15`.

**Fairness guarantee:** `never-shift`, `always-shift`, and `selective-shift` all execute through this **exact same** `poly_v25` online kernel and **exact same** `500`-byte wire format, isolating the seal-time per-column shift policy without confounding reader optimizations. (For transparency against v2.4's `20,032` division count, we also report v2.4 `local.py`/`localpoly.py` unshared-division numbers separately in the historical regression table.)

---

## 4. The Four Frozen Methods

All methods share the identical `prefix(col, 13)` extraction, identical `detail` fallback (`fine.py` over slots `8..15`), and identical `gate` predicate.

| Method | Root Format | Online Kernel | Per-Column Seal Rule (nonempty post-prefix vector $v$ with support $[k_{\min}, k_{\max}]$) |
|---|---|---|---|
| **`A13`** *(reference)* | `485 B` (`abel.py`) | `poly.py` (v2.4 frozen) | Always `anchor = 0`, global `b = 7` allowance (`1` tail `FloorDiv` every query). |
| **`never-shift`** | `500 B` | `poly_v25` | Always `anchor = 0`, tight unshifted radius `b = b_0 = ceil(log2(max(1, |k_min|, |k_max|)))`. Isolates radius tightening without translation. |
| **`always-shift`** | `500 B` | `poly_v25` | Always `anchor = h = floor((k_min + k_max) / 2)`, shifted radius `b = b_s = ceil(log2(max(1, k_max - h, h - k_min)))`. Matches v2.4 `local.py` root bytes identically. |
| **`selective-shift`** | `500 B` | `poly_v25` | Compute query-blind $A_0 = A_{\max}(b_0)$ and $A_s = A_{\max}(b_s)$ from $[k_{\min}, k_{\max}]$ alone. **Shift (`anchor = h, b = b_s`) iff $A_0 \ge 2 \cdot A_s$** (equivalently `b_0 == 7` and `b_s <= 6`, where shifting reduces worst-case Taylor allowance from `776,446` to `<= 30`, a `>25,881x` drop). **Otherwise do not shift (`anchor = 0, b = b_0`).** |

### Pre-Registered Tradeoff Hypotheses for `selective-shift`

We explicitly pre-register **two regimes where `selective-shift` may lose root proof coverage relative to `always-shift`** (and commit to reporting every instance):
1. **Broad asymmetric supports (`b_0 = b_s = 7`, `h != 0`, e.g., `broad_asym` or `distant_low_mass` with span `129..255`):** `always-shift` multiplies the `b = 7` error box by $\exp(q h / 512)$, tightening up to `~7.2x` when $q h < 0$ (favorable sign) while amplifying up to `~7.2x` when $q h > 0$ (unfavorable sign). `selective-shift` avoids the `~21`-credit shift work and avoids error amplification at $q h > 0$, but forfeits the $\exp(q h / 512)$ tightening at $q h < 0$.
2. **Origin-proximate off-center supports (`b_0 = 6`, `h != 0`, e.g., `unequal_center` near `|k| = 60..64`):** `always-shift` shifts to `b_s = 0` and multiplies by $\exp(q h / 512)$, tightening by up to `e^2 * (30/29) ≈ 7.64x` on the cold query sign $q h < 0$. `selective-shift` keeps `anchor = 0, b = 6` (`A_0 = 30 < 2 * 29 = 58`), saving `~21` credits/col at the risk of a tighter-cancellation root fallback at extreme cold `|k| ~ 64`.

---

## 5. Fixed Budgets, Structural Limits, and Verification Contract

Held strictly identical to Astra v2.4 (`RULES24.md`, `old/RULES.md`):
- **Logical resident bytes:** exact **`171,665` B** (`31 × 512 = 15,872` tree + `20,480` raw store + `69,649` Q128 ROM + `65,536` scratch + `128` descriptor; unused padding charged).
- **Online numerical credit cap:** **`24,576`** credits per query under `old/meter.py` + `old/regulated.py` AST tariff (including failed gates and `detail` fallback; `1,023`-bit integer magnitude limit; wide `+2` surcharge above `511` bits).
- **Structural per-query caps:** at most **`15`** summary slot reads (`visits`), **`2`** raw page opens (`opens`), **`10`** gate attempts (`attempts`).
- **Exact inclusive `1/10` delivered-word gate:** $100 \|y - z\|_2^2 \le \|y\|_2^2$ on actual delivered four-word BF16 vector $z$, with $y = 0 \implies z = 0$ and zero tolerance floor.
- **Independent verification (all mandatory; any failure disqualifies the method):**
  1. `old/referee.py` (`256..4096`-bit outward exponentials) checks every enclosure containment and every delivered BF16 word vector.
  2. `independent23.gate_check` verifies all `32` vertices of every attempted box and midpoint rounding.
  3. Independent `verify_v25_root` reconstructs all `5` columns from raw physical rows via binomial inverse convolution, verifies the method's exact `(anchor, b)` policy, all `19` quantized moments, canonical zero columns, and `12` zero padding bytes.
  4. Independent negative/budget/corruption controls: bit-flip rejection across all fields including `anchor`, `b`, zero-column trailing bytes, and bytes `500..511`; exact `credits - 1` budget-halt verification across all `4` methods; exhaustive verification of the Taylor-tail closed form across all `128` `(q, b)` pairs.
- **Execution hygiene:** Single-core `nice -n 19 python3 -B`, zero GPU, serial execution with rotating method order for diagnostic timings (timings recorded as single-host diagnostics only, not hardware claims).

---

## 6. Fresh Unseen Multi-Regime Challenge Specification (Single Seed, Zero Rerolls)

- **Deterministic seed (drawn ONCE after pinning this document):** `seed = "202612287211"`.
- **RNG:** Independent SHA-256 counter stream `Draw("202612287211", block, tag)` with prefix `EE25/v25/{block}/{tag}/` and unbiased 16-bit rejection sampling (no reader, oracle, or label inputs).
- **Structure:** `8` blocks (`j = 0..7`) × `8` families = **`64` streams** (`2,048` physical rows each, integer ticks `k, v_1..v_4 in [-128, 128]`, degree `m = 6 + j % 2`) × `4` queries (`q = (1 if j < 4 else -1) * x` for `x in (1, -2, 7, -16)`) = **`256` unseen requests**.

### The Eight Pre-Registered Families

1. **`broad_sym` (`j = 0..7`) — Broad symmetric support `[-128, 128]`:**  
   Full-alphabet support spanning `-128..128` (`h = 0, b_0 = b_s = 7`) mixing adjacent cancelling pairs `(k, v), (k+1, -v)` with nonzero-total perturbations across columns (some `e = 1`, some `e = 0`).
2. **`broad_asym` (`j = 0..7`) — Broad asymmetric support (span `136..206`, `b_0 = b_s = 7`, `|h| in [25, 60]`):**  
   Support restricted to `[-128, 8 + 10*j]` (even `j`) or `[-(8 + 10*j), 128]` (odd `j`), combining broad background pairs with tight nonzero-total near-cancelling pairs `(65, -63)` / `(-63, 65)` concentrated at the extreme end (`-128` or `+127`). Directly tests the `always-shift` vs `selective-shift` error-scaling tradeoff when `b_s = 7` and `h != 0`.
3. **`distant_low_mass` (`j = 0..7`) — Concentrated cancelling bulk + ONE distant low-mass key:**  
   Bulk near-cancelling nonzero-total pairs at `k_bulk = -128` (even `j`) or `126` (odd `j`), padded at `k_bulk`, plus **one** distant row at `k_far`:
   - `j in (0, 1)`: `k_far = +128` / `-128` with **zero value** `(k_far, 0, 0, 0, 0)` — broadens denominator ONLY (`col 0: b_s = 7`, value cols: `b_0 = 7, b_s = 0`), testing per-column selective shifting.
   - `j in (2, 3)`: `k_far = 0` with nonzero low-mass value `(±1, 0, 0, 0)` — support span `128` (`R_s = 64, b_s = 6`), right on the exact `b = 6` boundary.
   - `j in (4, 5)`: `k_far = +1` / `-1` with nonzero low-mass value `(±1, 0, 0, 0)` — support span `129` (`R_s = 65, b_s = 7`), one tick past the `b = 6 -> 7` cliff.
   - `j in (6, 7)`: `k_far = +128` / `-128` with nonzero low-mass value `(±1, 0, 0, 0)` — support span `256` (`h = 0, b_s = 7`), probing the fundamental limit of support-only translation.
4. **`unequal_edge` (`j = 0..7`) — Off-center unequal pairs (`b_0 = 7, b_s <= 3`):**  
   Concentrated unequal pairs at `k_0 in {-128, 120, -112, 104, -96, 88, -80, 72}` combining `1:3` mass-ratio adjacent pairs (zero-sum columns, `e = 1`) and nonzero-total near-cancelling pairs `(65, -63)` / `(-63, 65)` (`e = 0`), with full-alphabet zero-valued padding on odd `j` and local padding on even `j`.
5. **`unequal_center` (`j = 0..7`) — Origin-proximate unequal pairs (`b_0 <= 6, b_s = 0`):**  
   Nonzero-total near-cancelling pairs at `k_0 in {-64, -56, -32, -8, 0, 16, 48, 62}` (all `R_0 <= 64`, `b_0 <= 6`), including ultra-tight cancellation `(65, -63)` and higher-multiplicity cancellations `(127, -123)` / scaled near-cancel pairs at `k_0 = -64, 62` to stress `selective-shift`'s decision not to shift when `b_0 = 6`.
6. **`rep_diff` (`j = 0..7`) — Repeated finite differences (`p in {2, 3, 5, 7, 9, 11, 12, 13}`):**  
   Blocks `0..3`: multi-start repeated differences of order `p = 2, 3, 5, 7` over contiguous off-center windows of width `20..44` near `±128` (post-prefix support still has width `14..38`, `b_0 = 7, b_s in {3, 4, 5}`).  
   Blocks `4..7`: single-start high-order binomial differences of order `p = 9, 11, 12, 13` at `-128` or `128 - p` with full-support zero-valued padding (`col 0: b_s = 7`, value cols: `e = p`, `b_0 = 7, b_s = 0`).
7. **`perm_split` (`j = 0..7`) — Exact row permutations:**  
   Identical physical multiset of `2,048` rows as `unequal_edge` (even `j`) or `distant_low_mass` (odd `j`), deterministically re-ordered by cyclic cross-page permutation and Fisher-Yates shuffle across all `16` pages. Every method must produce identical root bytes, delivered words, stage, credits, visits, and divisions on every paired stream.
8. **`impossible_subnormal` (`j = 0..7`) — Impossible subnormal & beyond-cap differences (`p = 15, 16`):**  
   Exact signed binomial differences `(X - 1)^p` (`p = 15` for `j = 0..3`, `p = 16` for `j = 4..7`) split into legal `[-128, 128]` value ticks on coordinate 1, placed at origin `[0, p]` (`j in (0, 4)`), left edge `[-128, -128+p]` (`j in (1, 5)`), right edge `[128-p, 128]` (`j in (2, 6)`), and mid-off-center `[64, 64+p]` (`j in (3, 7)`), padded with zero-valued rows (`2,048` total). At `|q| = 1` (all `8` streams) and `|q| = 2` (`p = 16` streams), the exact target lies strictly inside $(0, \frac{10}{11} 2^{-133})$ — provably impossible for ANY finite BF16 vector, so every valid reader MUST return `HOLD`. Higher `|q| in {7, 16}` queries on the same streams are feasible and test `p > 13` residual differences!

---

## 7. Required Metrics (All Recorded Honestly)

For every dataset (`v2.4 historical 6 panels`, `v2.4 translation 512 sweep`, `v2.5 unseen challenge 256`, and per-family breakdowns), record for all `4` frozen methods:
- Certified coverage (total `YES`, `root` passes, `detail` fallbacks, `HOLD`s, and provably impossible `HOLD`s vs unresolved feasible `HOLD`s)
- Lost accurate deliveries (vs `A13` and vs `always-shift`)
- Actual delivered-word changes (count of differing BF16 vectors where both deliver `YES`, and worst/mean relative error bounds)
- Raw page reads (`opens`) and summary slot visits (`visits`)
- All fallback work (fallback count, total fallback credits, total fallback divisions)
- Total online numerical credits (sum, median, max) and total `FloorDiv` count (sum, max, breakdown into poly-tail vs poly-round vs gate)
- Online ROM reads and wide-operation surcharges
- Sealing cost (wall-clock median/total nanoseconds across serial runs; columns shifted count; root bytes = `485` vs `500`)
- Explicit tradeoff audit: every single query where `always-shift` and `selective-shift` differ in stage (`root` vs `detail` vs `hold`), divisions, credits, or delivered words!
