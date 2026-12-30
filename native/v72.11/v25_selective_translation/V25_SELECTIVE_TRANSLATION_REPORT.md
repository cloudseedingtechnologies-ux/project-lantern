# Astra v2.5 Pre-Registered 500-Byte Selective Translation Report

**Date:** 28 December 2026  
**Branch:** Project Lantern × Evidence Engine v2.5 (CPU research branch)  
**Standing Guardrails:** `Real V72 = HOLD`, archived `407` quarantined (zero paths touched), `#426` paused, zero GPU execution, single-core `nice -n 19 python3 -B` (`17.16 s` wall time), zero rerolls, zero post-hoc edits.

---

## 1. Executive Summary & Pre-Registration Binding

Before drawing any unseen data, we pre-registered one exact **`500`-byte root summary format** (`12 B` zero-padded headroom inside the `512 B` root slot), one **shared metered online kernel** (`poly_v25.py`), four frozen methods (`A13`, `never-shift`, `always-shift`, `selective-shift`), fixed Astra v2.4 budgets (`171,665` logical bytes, `24,576` online numerical credits, `15` summary visits, `2` raw page opens, `10` gate attempts, `1,023`-bit integer limit, exact inclusive `1/10` delivered-word gate), and a single deterministic unseen seed (`seed = "202612287211"`).

### Artifact & Pre-Registration Digests

| File | Role | SHA-256 (verified) |
|---|---|---|
| `PREREGISTRATION_V25.md` | Pre-registered protocol (locked prior to draw) | `740ef49c99a37b22a6af4dd8c1dbbb7343ef734efb2758c67a151ff776bf5df4` |
| `poly_v25.py` | Shared AST-metered degree-18 kernel for `500 B` format | `bf106eadbb5d435bbcca4a1858589ebfb9e8a94353cd17445f68a05dba4409df` |
| `run_v25_frozen_comparison.py` | Single-core reproducible runner & independent verifier | `2eb02da15c543b90d69459dbf63d35ae8aa8d7447d142cb0284fbf37541e37f4` |
| `v25_results_receipt.json` | Complete structured metrics, controls, parity & diffs | `a07a030c34f5eb6765111b108dd71bc0a1196e7a0896b2d2e7681c064249e198` |
| `v25_unseen_ledger.csv` | Full `1,024`-row unseen challenge ledger (`256 × 4`) | `a810a68de759f3e8284c287bfd71c43905af8c1fdee3951f7805dbc42b11338b` |

### Headline Findings (Separating Proofs from Empirical Observations)

- **Proved mathematical results (exact integer / rational arithmetic):**
  1. **Closed-form Taylor tail theorem (`128/128` `(q, b)` pairs verified):** For degree $m = 18$ and $1 \le |q| \le 16$, the exact ceiling tail $T(q, b) = \lceil 5 |q|^{19} 2^{38} / (304 W \cdot 2^{19(7-b)}) \rceil$ satisfies $T(q, b) \equiv 1$ for all $b \le 5$ (allowance $= 29$), $T(q, 6) = 1$ for $|q| \le 15$ and $2$ for $|q| = 16$ (allowance $= 29$ or $30$), eliminating **every** per-column tail `FloorDiv` for $b \le 6$ while computing the $b = 7$ tail lazily **at most once per query** (bit-for-bit identical integer error bounds to v2.4 `localpoly.py`).
  2. **Independent seal & gate verification:** Every sealed root across all `416 + 512 + 64 = 992` streams passed independent binomial-inverse-convolution verification from raw physical rows, and all `2,432 × 4 = 9,728` query calls passed `old/referee.py` (`256..4096`-bit containment and exact inclusive `1/10` BF16 word audit) plus `independent23.gate_check` (all `32` box vertices).
  3. **Controls & invariants:** `120/120` bit-flip root corruptions rejected (including `24/24` trailing `12`-byte padding corruptions and `3/3` zero-column trailing-byte corruptions), `64/64` strict `credits - 1` budget halts verified across all `4` methods, `8/8` exact byte-level row-permutation pairs invariant across all `4` methods, and `16/16` provably impossible subnormal requests (`0 < |y_1| < (10/11) \cdot 2^{-133}`) honestly returned `HOLD` by all `4` methods (zero false approvals).
- **Empirical benchmark observations (`2,432` requests across all three suites):**
  1. **Zero lost accurate deliveries and zero extra fallbacks:** Across all `2,416` feasible requests (`1,664` v2.4 historical + `512` v2.4 translation + `240` unseen feasible), **`selective-shift` certified `2,416 / 2,416` (`100%`) at the root**, matching `always-shift` (`2,416 / 2,416` root) while eliminating all `464` detail fallbacks of `A13` (`460` translation + `4` unseen) and all `207` detail fallbacks of `never-shift` (`204` translation + `3` unseen).
  2. **Exact division & credit savings:**
     - On Astra's `1,664` historical v2.4 requests, `poly_v25` + `selective-shift` cuts floor divisions from **`20,032`** (v2.4 `localpoly.py`) down to **`16,128`** (**`-3,904` divisions**, `-19.5%`, even **`-144` fewer than `A13`'s `16,272`**!), and cuts total credits from **`2,253,519`** (v2.4 `localpoly.py`) and **`2,158,607`** (v2.5 `always-shift`) down to **`2,132,346`** (**`-2,121` below `A13`'s `2,134,467`**!), shifting only `217 / 1,356` nonzero columns (`-61.7%` vs `always-shift`'s `566`).
     - On Astra's `512` translation stress cases, `selective-shift` achieves `512/512` root certification in **`2,560` divisions** (`-1,024` vs v2.4 `localpoly.py`, `-972` vs `A13`) and **`463,618` credits** (`-9,140` vs `always-shift`, `-355,104` vs `A13`), shifting half as many columns (`512` vs `1,020`).
     - On the fresh unseen `256`-request multi-regime challenge (`seed = "202612287211"`), `selective-shift` certifies **`240/240` feasible requests at `root`** (plus `16/16` exact `HOLD`s on provably impossible subnormals) with **`3,468` divisions** (`-104` vs `A13`, `-67` vs `never-shift`) and **`535,664` credits** — strictly cheaper than or equal to `always-shift` on **every single one of the `256` unseen requests** (`112` strictly lower by up to `-96` credits, `144` tied, `0` higher; **`-7,303` total credits** vs `always-shift` and **`-30,155`** vs `A13`).
  3. **Honest tradeoff preserved (Section 5):** Refusing to shift when $b$ does not drop (`b_0 = b_s = 7, h \neq 0` or `b_0 = 6, h \neq 0`) trades a symmetric query-sign width factor of up to `~7.4x` ($\exp(\pm |q h|/512)$) — avoiding `6.52x–7.16x` error amplification when $q h > 0$ (`broad_asym_00`, `distant_low_mass_05`, `unequal_center_00/07`) while accepting `5.58x–7.39x` wider intervals when $q h < 0$ (`broad_asym_01`, producing `1` accurate word change `b631 -> b624`, and `distant_low_mass_04`).

---

## 2. Suite 1: Historical Astra v2.4 Six Panels (`416` Streams, `1,664` Requests)

Exact parity verified: `A13` reproduced `1,664 / 1,664` raw/tree hashes, delivered words, stages, credits, and divisions from `measured/ledger.csv`; `always-shift` reproduced `1,664 / 1,664` exact tree SHA-256 digests and delivered words from `local.csv`.

| Method | Root / Total (`YES`) | Fallbacks (`detail`/`hold`) | Lost Acc. (vs A13 / Alw) | Word Chg (vs A13 / Alw) | Raw Opens | Visits | Total Divs (`max`) | Total Credits (`med` / `max`) | ROM Reads | Shifted Cols | Seal Med (`ms`) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| *v2.4 `local.py` (unshared ref)* | `1,664 / 1,664` | `0 / 0` | `0 / 0` | `1 / 0` | `0` | `1,664` | `20,032` (`19`) | `2,253,519` (`—` / `2,417`) | `—` | `566 / 1,356` | `—` |
| **`A13`** *(reference, `485 B`)* | `1,664 / 1,664` | `0 / 0` | `0 / 0` | `0 / 1` | `0` | `1,664` | `16,272` (`15`) | `2,134,467` (`954` / `2,264`) | `1,664` | `0 / 1,356` | `2.862` |
| **`never-shift`** *(`500 B`)* | `1,664 / 1,664` | `0 / 0` | `0 / 0` | `0 / 1` | `0` | `1,664` | `16,256` (`15`) | `2,121,139` (`943` / `2,261`) | `1,664` | `0 / 1,356` | `2.868` |
| **`always-shift`** *(`500 B`)* | `1,664 / 1,664` | `0 / 0` | `0 / 0` | `1 / 0` | `0` | `1,664` | `16,128` (`15`) | `2,158,607` (`976` / `2,345`) | `3,928` | `566 / 1,356` | `2.857` |
| **`selective-shift`** *(`500 B`)* | **`1,664 / 1,664`** | **`0 / 0`** | **`0 / 0`** | **`1 / 0`** | **`0`** | **`1,664`** | **`16,128` (`15`)** | **`2,132,346` (`963` / `2,345`)** | **`2,532`** | **`217 / 1,356`** | **`2.858`** |

- **Decomposition of the `-3,904` division & `-121,173` credit reduction vs v2.4 `local.py`:**
  1. **Online kernel `poly_v25` alone** (v2.4 `local.py` $\to$ v2.5 `always-shift`): removes **`-3,904` divisions** (`20,032 -> 16,128`, beating `A13`'s `16,272` by `-144` on streams where all nonzero columns satisfy $b \le 6$) and **`-94,912` credits** (`2,253,519 -> 2,158,607`).
  2. **Seal-time per-column selective shifting** (v2.5 `always-shift` $\to$ v2.5 `selective-shift`): avoids `349` unnecessary column shifts (`286` broad asymmetric columns with `b_s = 7, h != 0` plus `63` origin-proximate narrow columns with `b_0 <= 6, h != 0`), removing **`-26,261` more credits** and **`-1,396` ROM lookups**, bringing total online credits to **`2,132,346` — below the frozen `A13` reference (`2,134,467`)**!
- **Delivered-word change (`1/1,664`):** Identical to v2.4 `local.py` — `new / curvature_06`, `q = 16`: `A13` & `never-shift` deliver `3906 b6f5 3708 36eb` (`0.240083%` upper error); `always-shift` & `selective-shift` deliver `3906 b6f5 3708 36ec` (`0.240080%` upper error). Zero regressions (`max upper rel err = 7.9573%` identical across all four methods).

---

## 3. Suite 2: Historical Astra v2.4 Translation Stress Sweep (`512` Cases)

Exact parity verified against `translation.csv` (`512/512` A13 and `always-shift` decisions).

| Method | Root / Total (`YES`) | `detail` Fallbacks | Fallback Extra Credits / Divs | Word Chg (vs A13 / Alw) | Visits | Total Divs (`max`) | Total Credits (`med` / `max`) | ROM Reads | Shifted Cols |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| *v2.4 `local.py` (unshared ref)* | `512 / 512` | `0` | `0 / 0` | `10 / 0` | `512` | `3,584` (`7`) | `516,278` (`—` / `1,009`) | `—` | `1,020 / 1,024` |
| **`A13`** *(reference)* | `52 / 512` | `460` | `333,594 / 460` | `0 / 10` | `4,192` | `3,532` (`7`) | `818,722` (`1,671` / `1,696`) | `1,888` | `0 / 1,024` |
| **`never-shift`** *(`500 B`)* | `308 / 512` | `204` | `148,556 / 204` | `0 / 10` | `2,144` | `3,020` (`7`) | `614,996` (`912` / `1,684`) | `1,124` | `0 / 1,024` |
| **`always-shift`** *(`500 B`)* | `512 / 512` | `0` | `0 / 0` | `10 / 0` | `512` | `2,560` (`5`) | `472,758` (`923` / `925`) | `1,532` | `1,020 / 1,024` |
| **`selective-shift`** *(`500 B`)* | **`512 / 512`** | **`0`** | **`0 / 0`** | **`10 / 0`** | **`512`** | **`2,560` (`5`)** | **`463,618` (`906` / `925`)** | **`1,024`** | **`512 / 1,024`** |

- **Clean scientific factorization:** `never-shift` reveals that **`256` of the `460` v2.4 `A13` fallbacks** (`k in [-64, 63]`) are already resolved at the root by storing exact unshifted radius `b_0 <= 6` **without any translation** (`52 -> 308` root passes). The remaining **`204` off-center fallbacks** (`k in [-128, -65]` and `[64, 101]` for `q = +16`, and mirror for `q = -16`) genuinely require translation (`anchor != 0`). `selective-shift` translates **only** the `512` off-center columns (`b_0 = 7 -> b_s = 0`) and leaves the `512` origin-proximate columns unshifted (`anchor = 0, b_0 <= 6`), achieving `512/512` root certification with `0` fallbacks, **`-1,024` divisions vs v2.4 `local.py`**, **`-9,140` credits vs `always-shift`**, and `0` differences in delivered words vs `always-shift`!

---

## 4. Suite 3: Fresh Unseen Multi-Regime Challenge (`seed = "202612287211"`, `64` Streams, `256` Requests)

Drawn **once** after locking `PREREGISTRATION_V25.md`. Zero rerolls.

### 4.1 Overall Summary (`256` Unseen Requests = `240` Feasible + `16` Provably Impossible Subnormals)

| Method | Certified `YES` | `root` / `detail` / `hold` | Lost Acc. (vs A13 / Alw) | Word Chg (vs A13 / Alw) | Raw Opens | Visits | Fallback Extra Credits / Divs | Total Divs (`max`) | Total Credits (`med` / `max`) | ROM Reads | Wide Ops | Shifted Cols | Seal Med (`ms`) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **`A13`** *(ref)* | `240 / 256` | `236 / 4 / 16` | `0 / 0` | `0 / 9` | `0` | `416` | `139,886 / 20` | `3,572` (`15`) | `565,819` (`1,712` / `12,693`) | `3,234` | `7,356` | `0 / 296` | `2.285` |
| **`never-shift`** | `240 / 256` | `237 / 3 / 16` | `0 / 0` | `0 / 9` | `0` | `408` | `128,241 / 19` | `3,535` (`15`) | `551,642` (`1,709` / `12,681`) | `2,977` | `7,356` | `0 / 296` | `2.283` |
| **`always-shift`** | `240 / 256` | `240 / 0 / 16` | `0 / 0` | `9 / 0` | `0` | `384` | `103,621 / 16` | `3,468` (`15`) | `542,967` (`1,762` / `12,694`) | `3,414` | `7,356` | `242 / 296` | `2.269` |
| **`selective-shift`** | **`240 / 256`** | **`240 / 0 / 16`** | **`0 / 0`** | **`8 / 1`** | **`0`** | **`384`** | **`103,621 / 16`** | **`3,468` (`15`)** | **`535,664` (`1,756` / `12,694`)** | **`3,022`** | **`7,356`** | **`144 / 296`** | **`2.268`** |

*(Note: The `103,621` fallback extra credits and `16` fallback extra divisions for `always-shift` and `selective-shift` occur exclusively on the `16` provably impossible subnormal requests, where both root and `detail` are tried before returning `HOLD`. Maximum relative error bound across all `240` certified answers is `4.0920%`, well inside the `10%` gate.)*

### 4.2 Per-Family Breakdown (`32` Requests per Family)

| Family | `A13` (root/det/hold · divs · credits) | `never-shift` (root/det/hold · divs · credits) | `always-shift` (root/det/hold · divs · credits) | `selective-shift` (root/det/hold · divs · credits) | `sel - always` Credits |
|---|---|---|---|---|---:|
| **`broad_sym`** | `32/0/0 · 480 · 54,893` | `32/0/0 · 480 · 54,797` | `32/0/0 · 480 · 56,013` | `32/0/0 · 480 · 54,797` | **`-1,216`** (`32/32`) |
| **`broad_asym`** | `32/0/0 · 480 · 54,820` | `32/0/0 · 480 · 54,724` | `32/0/0 · 480 · 57,763` | `32/0/0 · 480 · 54,724` | **`-3,039`** (`32/32`) |
| **`distant_low_mass`** | `32/0/0 · 480 · 54,435` | `32/0/0 · 480 · 54,339` | `32/0/0 · 472 · 56,751` | `32/0/0 · 472 · 56,447` | **`-304`** (`8/32`) |
| **`unequal_edge`** | `32/0/0 · 480 · 54,791` | `32/0/0 · 480 · 54,695` | `32/0/0 · 464 · 56,838` | `32/0/0 · 464 · 56,838` | `0` (`0/32`) |
| **`unequal_center`** | `32/0/0 · 480 · 54,377` | `32/0/0 · 448 · 53,001` | `32/0/0 · 448 · 55,365` | `32/0/0 · 448 · 53,001` | **`-2,364`** (`28/32`) |
| **`rep_diff`** | `32/0/0 · 480 · 64,517` | `32/0/0 · 480 · 64,421` | `32/0/0 · 472 · 66,837` | `32/0/0 · 472 · 66,837` | `0` (`0/32`) |
| **`perm_split`** | `32/0/0 · 480 · 54,638` | `32/0/0 · 480 · 54,542` | `32/0/0 · 460 · 56,549` | `32/0/0 · 460 · 56,397` | **`-152`** (`4/32`) |
| **`impossible_subnormal`** | `12/4/16 · 212 · 173,348` | `13/3/16 · 207 · 161,123` | `16/0/16 · 192 · 136,851` | `16/0/16 · 192 · 136,623` | **`-228`** (`8/32`) |
| **Total (`256`)** | **`236/4/16 · 3,572 · 565,819`** | **`237/3/16 · 3,535 · 551,642`** | **`240/0/16 · 3,468 · 542,967`** | **`240/0/16 · 3,468 · 535,664`** | **`-7,303` (`112/256`)** |

### 4.3 All Stage Differences (`4 / 256` Unseen Requests)

Every single stage difference occurred on feasible `|q| = 16` queries of `impossible_subnormal` (`p = 15, 16 > 13`, leaving a 2nd/3rd-order residual difference inside the degree-18 polynomial):

| Stream & Query | Support (`col 1`) | `A13` | `never-shift` | `always-shift` | `selective-shift` | Delivered Words (all identical) |
|---|---|---|---|---|---|---|
| `impossible_subnormal_02`, `q = -16` | `[113, 128]` (`b0=7, bs=3`) | `detail` (`2,379` cr, `7` div) | `detail` (`2,367` cr, `7` div) | **`root`** (`1,027` cr, `5` div) | **`root`** (`1,027` cr, `5` div) | `8e59 0000 0000 0000` |
| `impossible_subnormal_04`, `q = +16` | `[0, 16]` (`b0=4, bs=3`) | `detail` (`12,691` cr, `7` div) | **`root`** (`1,036` cr, `6` div) | **`root`** (`1,055` cr, `6` div) | **`root`** (`1,036` cr, `6` div) | `0d79 0000 0000 0000` |
| `impossible_subnormal_05`, `q = +16` | `[-128, -112]` (`b0=7, bs=3`) | `detail` (`12,693` cr, `7` div) | `detail` (`12,681` cr, `7` div) | **`root`** (`1,056` cr, `6` div) | **`root`** (`1,056` cr, `6` div) | `0a8b 0000 0000 0000` |
| `impossible_subnormal_07`, `q = +16` | `[64, 80]` (`b0=7, bs=3`) | `detail` (`12,691` cr, `7` div) | `detail` (`12,679` cr, `7` div) | **`root`** (`1,055` cr, `6` div) | **`root`** (`1,055` cr, `6` div) | `0ea3 0000 0000 0000` |

Notice how `impossible_subnormal_04` (`[0, 16]`) cleanly isolates radius tightening (`never-shift` and `selective-shift` both certify at `root` in `1,036` credits without shifting, beating `always-shift` by `-19` credits and `A13` by **`-11,655` credits**!), while `02, 05, 07` (`b_0 = 7 -> b_s = 3`) require translation, where `selective-shift` matches `always-shift` and saves up to **`11,637` credits per query** over `A13` and `never-shift`.

### 4.4 All Delivered-Word Changes (`9 / 256` Unseen Requests)

All `9` cases certified at `root` across all `4` methods and passed the exact `1/10` gate with relative error `< 0.23%`:
- **`8` cases where `always-shift` & `selective-shift` agree and differ from `A13` & `never-shift`** (in all `8`, shifting reduced the verified relative error upper bound!):
  - `distant_low_mass_01` (`q=-16`), `distant_low_mass_03` (`q=-16`), `distant_low_mass_04` (`q=16`), `distant_low_mass_06` (`q=16`),
  - `perm_split_01` (`q=-16`), `perm_split_03` (`q=-16`) (exact mirrors of `distant_low_mass_01/03`),
  - `unequal_edge_01` (`q=-16`), `unequal_edge_03` (`q=-16`).
- **`1` case where `always-shift` and `selective-shift` differ from each other:**
  - **`broad_asym_01`, `q = -16`** (support `[-18, 128]`, `h = +55`, `b_0 = b_s = 7`):
    - `always-shift`: `3a43 b7f8 b631 391f` (upper rel err `0.159757%`, `1,806` credits, `15` divs).
    - `selective-shift` (matching `A13` and `never-shift`): `3a43 b7f8 b624 391f` (upper rel err `0.161755%`, `1,711` credits, `15` divs — **`-95` credits saved**, `+0.0020%` rel err delta, still `61×` below the `10%` gate).

### 4.5 Row-Permutation Invariance & Provably Impossible Subnormal Audit

- **Permutation invariance:** All `8 / 8` `perm_split` streams (`4` paired with `unequal_edge`, `4` paired with `distant_low_mass`) had distinct raw physical SHA-256 digests yet produced **byte-identical root slots (`512 B`), delivered BF16 words, stages, credits, divisions, visits, ROM reads, and wide-op counts** across all `4` methods (`32/32` requests × `4` methods = `128/128` exact matches).
- **Impossible subnormal verification:** Independent 2,048-bit interval arithmetic proved `16 / 32` requests (`|q| in {1, 2}` for both `p = 15` and `p = 16`) strictly satisfy $0 < |y_1| < \frac{10}{11} \cdot 2^{-133}$ and verified `referee.check == 'NO'` for `0x0000`, `0x0001`, and `0x8001`. All `4` methods returned `HOLD` on all `16 / 16` (`0` false approvals). On the `16 / 32` feasible requests (`|q| in {7, 16}`), `always-shift` and `selective-shift` certified `16/16` at `root`, whereas `A13` needed `4` `detail` fallbacks and `never-shift` needed `3`.

---

## 5. Honest Tradeoff, Negative-Result, and Limitation Audit

Per Astra's directive (*"If a rule saves divisions but makes proof coverage worse, report both"*), we explicitly document both the empirical outcome (`0` coverage loss on all `2,432` tested requests) and the **real mathematical tradeoffs observed in the enclosure widths**:

1. **Symmetric query-sign width tradeoff when $b$ does not drop (`b_0 = b_s = 7, h \neq 0` or `b_0 = 6, h \neq 0`):**
   Measured exact Q192 column-1 interval width ratios (`selective-shift / always-shift`) on unseen boundary cases at `|q| = 16`:

   | Unseen Stream & Query | Support & `always` `(h, b)` vs `sel` `(h, b)` | Sign of $q h$ | `col 1` Width Ratio (`sel / always`) | Credits (`sel - always`) | Interpretation |
   |---|---|---:|---:|---:|---|
   | `broad_asym_00`, `q = -16` | `[-128, 8]`: `(-60, 7)` vs `(0, 7)` | `+960 > 0` | **`0.1534x`** (`6.52x` tighter) | `-94` | `always-shift` **amplifies** error `6.52x`! |
   | `broad_asym_01`, `q = -16` | `[-18, 128]`: `(+55, 7)` vs `(0, 7)` | `-880 < 0` | **`5.5776x`** (`5.58x` wider) | `-95` | `selective-shift` is `5.58x` wider (caused `1` accurate word change) |
   | `distant_low_mass_02`, `q = -16` | `[-128, 0]`: `(-64, 6)` vs `(-64, 6)` | `+1024` | `1.0000x` | `0` | Exact `R_s = 64` (`b_s = 6`): both shift |
   | `distant_low_mass_04`, `q = +16` | `[-128, +1]`: `(-64, 7)` vs `(0, 7)` | `-1024 < 0` | **`7.3891x`** (`e^2` wider) | `-38` | One tick past `R_s = 64`: `selective` forfeits `e^2` tightening |
   | `distant_low_mass_05`, `q = +16` | `[-1, +128]`: `(+63, 7)` vs `(0, 7)` | `+1008 > 0` | **`0.1396x`** (`7.16x` tighter) | `-38` | One tick past `R_s = 64`: `always-shift` amplifies error `7.16x` |
   | `unequal_center_00`, `q = -16` | `[-64, -63]`: `(-64, 0)` vs `(0, 6)` | `+1024 > 0` | **`0.1400x`** (`7.14x` tighter) | `-85` | Warm sign: `always-shift` widens by `7.14x` and spends `+85` cr |
   | `unequal_center_07`, `q = +16` | `[62, 63]`: `(+62, 0)` vs `(0, 6)` | `+992 > 0` | **`0.1490x`** (`6.71x` tighter) | `-87` | Warm sign: `always-shift` widens by `6.71x` and spends `+87` cr |

   **Honest conclusion on the tradeoff:** Because sealing is strictly query-blind, whenever shifting fails to reduce `b` from `7` to `<= 6`, multiplying by $\exp(q h / 512)$ helps by up to $e^{|q h|/512} \le 7.39\times$ on one query sign ($q h < 0$) and **hurts** by the exact reciprocal factor on the opposite query sign ($q h > 0$). An adversarial stream with a cancellation lying specifically inside that `~7.4x` band on the cold sign $q h < 0$ would cause `selective-shift` to fall back to `detail` where `always-shift` certifies at `root` — and symmetrically, the mirror stream on $q h > 0$ would cause `always-shift` to fall back to `detail` where `selective-shift` certifies at `root`. Skipping the shift when $A_{\max}(b_0) < 2 A_{\max}(b_s)$ avoids the guaranteed `~19`-credit/column online shift overhead and prevents worst-case error amplification while preserving every `>25,881x` Taylor-tail win (`b_0 = 7 -> b_s <= 6`).

2. **Power-of-two radius cliff (`R_s = 64` vs `R_s = 65`):** `distant_low_mass_02` (`[-128, 0]`, `R_s = 64, b_s = 6`) vs `distant_low_mass_04` (`[-128, +1]`, `R_s = 65, b_s = 7`) exposes the sharp cliff of coarse power-of-two radius exponents: a single tick increases the worst-case Taylor tail bound from `2` to `776,418` (`388,209x`), even though the true exact tail at `R_s = 65` is still `2` (`1.9882`). Exploiting finer radii `R in [65, 112]` without adding divisions remains an open direction for a future format.
3. **Support-only vulnerability to a single distant nonzero value key:** In `distant_low_mass_06/07`, one key at `+128`/`-128` with value `±1` expands `col 1` support to `[-128, +128]` (`h = 0, b_s = 7`), defeating support-only translation on `col 1` for **all** methods (while per-column selection still translates the unaffected columns `cols 2..4` and, in `distant_low_mass_00/01` where the distant key has zero value, translates all four value columns while keeping the broad denominator unshifted).
4. **Scope & timing caveats:** Single-host serial Python wall-clock diagnostics (`seal_ns_median ≈ 2.27–2.87 ms`, total run `17.16 s`) establish algorithmic parity and metered credit/division behavior only — no native throughput, hardware speedup, or live-model inference claim is made.
