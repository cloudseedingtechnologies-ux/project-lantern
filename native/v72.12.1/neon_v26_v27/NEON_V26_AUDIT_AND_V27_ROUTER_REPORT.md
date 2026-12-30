# Neon Independent Audit of Astra Lantern v2.6 & v2.7 Causal Near-Miss Router (`route27.py`)

**Date:** 2026-12-29 | **Execution Mode:** Strictly single-core CPU (`taskset -c 0 nice -n 19 python3 -IBS`, 0 local GPU, 0 SSH) | **Governance:** `Real V72 = HOLD`, `#426 = PAUSED`, zero quarantined paths, zero bare `assert`s (`require_ok` fail-closed), strictly separate panels (zero pooling of Astra's disjoint prospective draws).

---

## Executive Summary

1. **Part 1 — Cleanroom Replay of Astra Lantern v2.6: 100% PASS.**
   - All `124/124` entries in `SHA256SUMS` verified (`parent.zip` `126` PASS, `swarm.zip` `82` PASS).
   - Full single-core cleanroom replay passed in `65.72 s`: `reproduce.py` (full including `fresh` `1,792`, `balanced` `1,280`, `history` `3,984`, `39.10 s`), `ridge.py` (`4.95 s`), `order.py --all` (`20.99 s`), `rollup.py` byte-for-byte identical to `Lantern_v26_Comparisons.csv` (`cmp` exit 0), and `change.py` byte-for-byte identical to `change.json` (`cmp` exit 0; balanced stream `167`, query `668`, `q=+2`, `threeway`: `fixed = af96 afdf 2f82 afa5` [nearest] vs `joint/late = af96 afdf 2f83 afa5`, both passing exact inclusive `1/10`).
   - `checks26.check(rom)` independently verified `2,048` exact tail ceilings, `4,096` compact-vs-legacy gate matches, `186` altered-record rejections across 31 slots, `dense_scans = 15,425` credits, and all `ref26` self-tests.

2. **Part 2 — Cobalt / Neon Memory Layout, Separate Cost Accounting & `checkroot_v25.py` Audit:**
   - **Logical `171,665 B` Ceiling & `514 B` Retained Counts:** Verified exact (`15,872 B` 31 records + `20,480 B` rows + `69,649 B` Q128 ROM + `128 B` descriptor + `65,536 B` scratch = `171,665 B`). Peak live workspace across all phases is **`205 / 1,024` 64-byte slots (`13,120 B`, `20.02%`)** with **zero lifetime collisions** and **zero hidden RAM**, provided `counts` (`257 × 2 B = 514 B`) is packed into `9` of Region 5's `128` 64-byte scratch slots (catch: an unpacked 1-slot-per-key array of `257` slots would overflow Region 5's `128`-slot sub-budget, though still `< 1,024` total).
   - **Empirical Bit-Width Ceiling:** Across all **`35,840`** metered reader executions (`7,168` queries × `5` methods), peak result width was **`873` bits**, comfortably below our `941`-bit (and `PROOF.md`'s `947`-bit) analytical bound and `Meter`'s `1,023`-bit hard cap.
   - **AST Tariff Exclusions (Honest Accounting Catch):** Astra's `Meter` excludes `115` packed root field loads (`500 B`) on every query and **`1,285` packed shard integer decodes (`257` uint16 + `1,028` int24 = `4,096 B`)** on every 8-shard fallback (`209,455` uncharged shard integer decodes on `fresh`, `201,745` on `order`, and `257,000` for `late26` on `prospective_v27` vs `92,520` for `route27`).
   - **`checkroot_v25.py` Compatibility:** On `40` sampled Astra v2.6 streams (`10`/panel), `checkroot_v25.verify_fallback_shards` passed **`40/40`** bit-for-bit and rejected **`40/40`** 1-bit slot-8 tamper attacks. On root slot 0, `checkroot_v25.diagnose_tree_v25` properly failed closed (`40/40` `root_v25_bpow_range`) because byte 99 of each 100-byte column carries Cobalt v2.5's exponent `bpow ∈ [0..7]` in `checkroot_v25.py` vs Astra v2.5/v2.6's integer weighted 19th-moment radius `R ∈ [1..128]` (confirming `SCALAR.md`'s rule that seal mode must travel with the stream; `seal25.validate(..., 'weighted')` passed `40/40`).

3. **Part 3 — Explicit Adversarial "Early Degree-18 Rescues & Saves 8 Summary Reads" Witnesses:**
   - **Key Mathematical Finding:** For every shortened column (`0 < m < 18`, `|q| <= 7`), `z = |q| R <= 557 <= 1,003`, so **`E_m = 29 = E_18`** (the half-width does **not** shrink!). Early degree-18 rescues happen exclusively via the omitted polynomial shift **`ΔP = P_18(q) - P_m(q)`** (`|ΔP| <= 0.99165 < 1.0` coefficient units out of width `58`), through two exact mechanisms:
     1. **Mechanism 1 (`ΔP > 0` same-word threshold crossing)** near `|P| ≈ 290..325` (`10E..11.2E`),
     2. **Mechanism 2 (`ΔP < 0` 1-ULP downward BF16 rounding-cell flip**, `w_short != w_18`, e.g., `0x3068 -> 0x3067`), shifting the proposed BF16 word into the off-center feasible interval `[0.9(P+E), 1.1(P-E)]` (centered at `P - 0.1E`).
   - Constructed **11** explicit, legal 2,048-row, `seal25.validate`-verified, `checkroot_v25.verify_fallback_shards`-verified, `ref26` 32-corner-verified witnesses across `m ∈ {8, 12, 14}` and both mechanisms. On dense 4-axis witnesses, `late26` explodes to **`11,477` credits and `9` summary visits**, while `route27` rescues at the root in **`1,964` credits and `1` visit** — saving **`9,513` credits (`-82.9%`) and `8` summary reads** on a single query! On `M1_m8_q5_beats_both_4q` (4 queries on one stream), `route27` (`3,928`) beats **`fixed` (`3,968`)**, **`reuse` (`3,968`)**, AND **`late26` (`5,079`, saving `8` summary reads)** simultaneously.

4. **Part 4 — v2.7 Causal Near-Miss Adaptive Router (`route27.py`):**
   - Uses **0 new seal bytes**, **0 extra worst-case summary reads**, unchanged `171,665 B` / `24,576`-credit / `<= 4`-gate / `<= 2`-poly-pass / exact inclusive `1/10` gate, 100% charged under Astra's exact AST `Meter`.
   - Adds **0 credits on every root-pass query**. After a failed short root check (`m < 18`, non-tiny), `nearmiss` enforces: (i) Tier 1 exact Cauchy-Schwarz L1 filter (`0` wide ops), (ii) Tier 2 right-shifted L2 antipodal-corner theorem `98 Σ w_i^2 <= Σ s_hi_i^2` (`0` wide ops), (iii) exhaustively proved 3-tier `z`-aware `coldelta` (`557/557` `z`-values verified, min safety margin `1.0217×`), short-circuiting immediately to early degree-18 on medium/high-`z` near-misses and running Tier 3 shifted residual + BF16 rounding-cell check on tiny-`z` near-misses, plus exact partial-column `upgrade18` when `M == 18` (`35/35` bit-identical to `fixed`+`shared`).
   - **Retrospective panels (strictly separate):** `route27` beats `reuse` (hard comparator) on **all four** Astra panels (`fresh` `+4.635%`, `balanced` `+4.348%`, `ridge` `+5.494%`, `order` `+5.420%`), eliminates `97.7%–100%` of `joint`'s wasted degree-18 retries (`0/16` `fresh`, `0/0` `balanced`, `1/121` `ridge`, `3/128` `order`), stays within `0.00%–0.96%` of `late26`, and has **zero lost deliveries** and **zero word changes vs `late26`**.
   - **Pre-frozen Disjoint Prospective v2.7 Panel (`512` streams / `2,048` queries, seed bound to frozen `route27.py` SHA-256 `8357d73b...`, `0` overlap with all `2,660` prior Astra streams, `100%` `ref26` 32-corner PASS):** `route27` (`1,564,517` credits, `2,624` visits) **beats all four competitors simultaneously**: `-2.377%` vs `fixed` (`1,602,612`), **`-0.747%` vs `reuse` (`1,576,298`)**, `-1.055%` vs `joint` (`1,581,192`), and **`-29.830%` vs `late26` (`2,229,609`, `3,648` visits, `peak = 10,641`) — saving `665,092` credits and `1,024` summary reads**, with **`128/128` (`100%`) rescue recall** and `128/132` (`96.97%`) early-retry precision.

---

## Part 1 — Cleanroom Replay Parity & Integrity

| Check | Scope | Result | Timing (1-core `nice -n 19`) |
| --- | --- | --- | ---: |
| `sha256sum --check --strict --quiet SHA256SUMS` | 124 archive files | **124/124 PASS** | `< 0.1 s` |
| `reproduce.py` (full incl. `history`) | `fresh` (`1,792`), `balanced` (`1,280`), `history` (`3,984`) | **PASS** (exact ledger/summary/stream hashes) | `39.10 s` |
| `ridge.py` | `ridge` (`1,024`) | **PASS** (exact ledger/summary hashes) | `4.95 s` |
| `order.py --all` | `order` (`1,024`) + retro `fresh`/`balanced`/`ridge` | **PASS** (exact CSV/JSON hashes) | `20.99 s` |
| `rollup.py` vs `Lantern_v26_Comparisons.csv` | 34 comparison rows | **BYTE-FOR-BYTE IDENTICAL (`cmp` 0)** | `0.48 s` |
| `change.py` vs `change.json` | Balanced stream 167, query 668, `q=+2` | **BYTE-FOR-BYTE IDENTICAL (`cmp` 0)** | `0.19 s` |
| `checks26.check(rom)` | 2,048 tails, 4,096 gates, 186 bit-flips, dense scans | **PASS** (`dense_scans = 15,425`) | `< 1.0 s` |

Independent confirmation of balanced stream `167`, query `668` (`threeway`, `q=+2`, `degrees=(12, 12, 12, 8, 12)`): `fixed` delivers `af96 afdf 2f82 afa5` (nearest, relative error `1.705014e-3`), while `joint`/`late`/`route27` deliver `af96 afdf 2f83 afa5` (relative error `1.746026e-3`); both pass the exact inclusive `1/10` gate.

---

## Part 2 — Memory Layout Audit, Separate Cost Accounting & `checkroot_v25.py` Compatibility

### 2.1 Exact `171,665 B` Logical Ceiling & `65,536 B` Scratch Liveness

- **Permanent + Workspace Breakdown:** `31 × 512 B` records (`15,872 B`) + `2,048 × 10 B` rows (`20,480 B`) + `4,097 × 17 B` Q128 ROM (`69,649 B`) + `128 B` descriptor + `1,024 × 64 B` scratch (`65,536 B`) = **`171,665 B` exact**.
- **7-Region Scratch Partition (`old/RULES.md`, 64 B/slot, 1,024-bit values = 2 slots):**

| Execution Phase | R1 Active (192) | R2 Boxes (192) | R3 Coeff (192) | R4 Decoded (192) | R5 Scratch (128) | R6 Wide Gate (64) | R7 Stream (64) | Total Slots (/1024) | Live Bytes (/65,536) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Phase 1: `prepare`+`shared`+`compact` | 0 | 11 | 29 | 115 | 8 | 32 | 0 | 195 | 12,480 B |
| Phase 1b: `route27.nearmiss` | 0 | 11 | 10 | 115 | 16 | 16 | 0 | 168 | 10,752 B |
| Phase 2: `signed`+`hybrid`+`compact` | 1 | 23 | 0 | 115 | **17** (`9` packed counts + `8`) | 32 | 11 | 199 | 12,736 B |
| Phase 3: `mass`+`compact` | 0 | 10 | 0 | 115 | 13 (`9` packed counts + `4`) | 32 | 2 | 172 | 11,008 B |
| Phase 4: `early18`/`late18` (`upgrade18`) | 0 | 21 | 29 | 115 | 8 | 32 | 0 | **205** | **13,120 B (20.02%)** |

- **Retained Counts (`514 B`) Finding:** `257` unsigned 16-bit counts (`0 <= n_k <= 2,048`) occupy `514 B = ceil(514 / 64) = 9` 64-byte slots (`576 B`, `62 B` slack) inside Region 5 (`128` slots) — confirmed exact with zero lifetime collisions. Note that `cols` conservatively assumes `115` unpacked scalar slots (`8` slots if packed `500 B`). Packing `counts` at 2 B/key is necessary to stay inside Region 5's `128`-slot sub-budget.
- **Bit-Width Audit:** Analytical bounds verified (`W_18 = 89` bits, shifted endpoints `<= 318` bits, post-anchor `<= 324` bits, gate residual `<= 470` bits, gate squared sum `<= 941` bits `<= 947` claimed `<= 1,023` meter cap). Empirical maximum across all `35,840` metered executions: **`873` bits**.

### 2.2 Separate Cost Accounting (Logical Credits vs Excluded Packed Work vs Host Python CPU Time)

> **Strict Separation Notice:** Logical credits are Astra's deterministic AST instruction tariff. Uncharged packed root/shard decodes are excluded by that tariff. Wall-clock timings (`wall_ms`, `p50_us`) are single-core CPython observations on node-b core 0 (`nice -n 19`) with rotating method order and establish **no** hardware, CUDA, or live-GPU latency claim. Panels are never pooled.

| Panel (`n`) | Method | Credits | vs `reuse` | Peak | `FloorDiv` ops (cred) | Selection cred | Gate cred | Failed 1st / Wasted 18 / Route cred | Visits | Uncharged Shard Ints | Host Python `wall_ms` (`p50_us`) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **fresh** (`1,792`) | `fixed` | 1,719,610 | -3.757% | 2,735 | 5,083 (40,664) | 70,865 | 488,150 | 208,145 / 0 / 0 | 3,096 | 209,455 | 925.6 ms (509.2 us) |
| | `reuse` | 1,657,348 | 0.000% | **2,195** | 5,083 (40,664) | 70,865 | 493,162 | 208,145 / 0 / 0 | 3,096 | 209,455 | 896.6 ms (511.7 us) |
| | `joint` | 1,592,122 | +3.936% | 3,033 | 5,129 (41,032) | 84,061 | 495,595 | 186,291 / 12,442 / 0 | 3,096 | 209,455 | 869.3 ms (491.4 us) |
| | `late` | **1,579,680** | +4.686% | 2,197 | 5,083 (40,664) | 84,061 | 491,786 | 186,291 / 0 / 0 | 3,096 | 209,455 | 862.4 ms (490.9 us) |
| | **`route27`** | 1,580,534 | **+4.635%** | 2,197 | 5,083 (40,664) | 84,061 | 491,786 | 186,291 / **0** / 854 | 3,096 | 209,455 | 868.5 ms (496.7 us) |
| **balanced** (`1,280`) | `fixed` | 1,152,834 | -0.019% | 1,962 | 3,858 (30,864) | 51,984 | 377,617 | 4,718 / 0 / 0 | 1,320 | 6,425 | 589.5 ms (483.7 us) |
| | `reuse` | 1,152,615 | 0.000% | **1,931** | 3,858 (30,864) | 51,984 | 377,789 | 4,718 / 0 / 0 | 1,320 | 6,425 | 592.5 ms (484.8 us) |
| | `joint` | **1,102,496** | +4.348% | 1,933 | 3,858 (30,864) | 64,534 | 377,700 | 4,728 / 0 / 0 | 1,320 | 6,425 | 576.4 ms (438.2 us) |
| | `late` | **1,102,496** | +4.348% | 1,933 | 3,858 (30,864) | 64,534 | 377,700 | 4,728 / 0 / 0 | 1,320 | 6,425 | 569.3 ms (428.1 us) |
| | **`route27`** | **1,102,496** | **+4.348%** | 1,933 | 3,858 (30,864) | 64,534 | 377,700 | 4,728 / **0** / **0** | 1,320 | 6,425 | 576.3 ms (432.2 us) |
| **ridge** (`1,024`) | `fixed` | 1,022,190 | -6.000% | 2,759 | 3,172 (25,376) | 19,152 | 304,413 | 99,983 / 0 / 0 | 2,216 | 191,465 | 560.8 ms (460.2 us) |
| | `reuse` | 964,331 | 0.000% | 2,142 | 3,172 (25,376) | 19,152 | 309,081 | 99,983 / 0 / 0 | 2,216 | 191,465 | 531.6 ms (463.0 us) |
| | `joint` | 988,849 | -2.542% | 3,050 | 3,486 (27,888) | 39,510 | 335,341 | 90,877 / 85,706 / 0 | 2,216 | 191,465 | 555.9 ms (429.0 us) |
| | `late` | **903,143** | +6.345% | **2,044** | 3,172 (25,376) | 39,510 | 309,075 | 90,877 / 0 / 0 | 2,216 | 191,465 | 514.5 ms (434.5 us) |
| | **`route27`** | 911,354 | **+5.494%** | 2,664 | 3,175 (25,400) | 39,510 | 309,320 | 90,877 / **753** / 7,458 | 2,216 | 191,465 | 518.7 ms (433.6 us) |
| **order** (`1,024`) | `fixed` | 1,029,792 | -6.496% | 2,651 | 3,169 (25,352) | 19,260 | 304,346 | 101,079 / 0 / 0 | 2,280 | 201,745 | 563.2 ms (474.2 us) |
| | `reuse` | 966,981 | 0.000% | 2,160 | 3,169 (25,352) | 19,260 | 309,086 | 101,079 / 0 / 0 | 2,280 | 201,745 | 533.1 ms (473.2 us) |
| | `joint` | 992,141 | -2.602% | 3,015 | 3,478 (27,824) | 39,588 | 335,203 | 92,763 / 86,234 / 0 | 2,280 | 201,745 | 558.0 ms (439.4 us) |
| | `late` | **905,907** | +6.316% | **2,083** | 3,169 (25,352) | 39,588 | 309,080 | 92,763 / 0 / 0 | 2,280 | 201,745 | 519.6 ms (438.4 us) |
| | **`route27`** | 914,575 | **+5.420%** | 2,638 | 3,176 (25,408) | 39,588 | 309,669 | 92,763 / **1,692** / 6,976 | 2,280 | 201,745 | 522.0 ms (439.4 us) |

*Every query also executes `115` uncharged root field loads (`500 B`): `206,080` on `fresh`, `147,200` on `balanced`, `117,760` on `ridge`, `117,760` on `order`.*

### 2.3 Hardened `checkroot_v25.py` Compatibility Audit

Tested read-only against `40` Astra v2.6 streams (`10` each from `fresh`, `balanced`, `ridge`, `order`):
- `seal25.validate(..., 'weighted')`: **`40/40` PASS**.
- `checkroot_v25.verify_fallback_shards`: **`40/40` PASS** on all 8 fallback shards (`slots 8..15`, `4,096 B`, `257` signed keys) and **`40/40` REJECTED** on 1-bit slot-8 tamper attacks.
- `checkroot_v25.diagnose_tree_v25`: **`40/40` fail-closed rejection (`root_v25_bpow_range`)**, confirming the exact schema difference: byte 99 of each 100-byte root column stores Cobalt v2.5's exponent `bpow ∈ [0..7]` vs Astra v2.5/v2.6 weighted's integer 19th-moment radius `R ∈ [1..128]`. Adding a `mode="weighted"` branch to `checkroot_v25.py` requires only replacing the byte-99 check with `(R^19 << a) >= sum |b_k| |k-h|^19` minimality.

---

## Part 3 — Adversarial "Early Degree-18 Rescues & Saves 8 Summary Reads" Witnesses

**Exact Mechanism:** Every shortened column (`0 < m < 18`, `|q| <= 7`) satisfies `z = |q| R <= 557 <= 1,003`, so `tail(z) = 1` and **`E_m = 29 = E_18`**. Degree-18 rescues a failed short check solely via the omitted-term center shift `ΔP = P_18(q) - P_m(q)` (`|ΔP| <= 0.99165` coefficient units out of width `58`):
- **Mechanism 1 (`ΔP > 0`, same-word threshold crossing):** shifts `[P - 29, P + 29]` outward past the `1/10` pass edge (`P ≈ 290..325`).
- **Mechanism 2 (`ΔP < 0`, 1-ULP downward BF16 rounding-cell flip):** flips the proposed BF16 word `w_short -> w_short - 1` into the off-center feasible interval `[0.9(P+E), 1.1(P-E)]` (centered at `P - 0.1E`).

All **11** explicit 2,048-row witnesses below passed `seal25.validate('weighted')`, `checkroot_v25.verify_fallback_shards`, and independent `ref26.Ref` 32-corner verification (100% `route27` early rescue, `visits = 1` vs `late26` `visits = 9`, saving **8 summary reads** each):

| Witness | Mechanism | `q` | Orders | `ΔP` | `route27` (v=1) | `late26` (v=9) | Saved vs `late26` | 4-Query Stream (`r27` / `reuse` / `late`) |
| --- | --- | ---: | --- | ---: | ---: | ---: | ---: | --- |
| `M1_m14_q5_dense220_4ax` | Threshold crossing | +5 | `(14,14,14,14,14)` | +0.2899 | 1,960 | 11,473 | **+9,513** (`8` reads) | `4,406` / `3,972` / `13,919` |
| `M1_m14_q6_dense180_4ax` | Threshold crossing | +6 | `(14,14,14,14,14)` | +0.2203 | 1,968 | 9,721 | **+7,753** (`8` reads) | `4,304` / `3,964` / `12,057` |
| `M1_m14_q7_M18_partial` | Threshold (`upgrade18`) | +7 | `(18,14,14,14,14)` | +0.3856 | 1,884 | 8,446 | **+6,562** (`8` reads) | `4,367` / `3,964` / `10,929` |
| `M1_m12_q4_dense180_4ax` | Threshold crossing | -4 | `(12,12,12,12,12)` | +0.2490 | 1,897 | 9,650 | **+7,753** (`8` reads) | `4,178` / `3,968` / `11,931` |
| `M1_m12_q6_dense120_4ax` | Threshold crossing | +6 | `(12,12,12,12,12)` | +0.3933 | 1,897 | 6,834 | **+4,937** (`8` reads) | `4,174` / `3,964` / `9,111` |
| `M1_m12_q7_M18_partial` | Threshold (`upgrade18`) | +7 | `(18,12,12,12,12)` | +0.3762 | 1,848 | 6,122 | **+4,274** (`8` reads) | `4,291` / `3,972` / `8,565` |
| **`M1_m8_q5_beats_both_4q`** | Threshold crossing | +5 | `(8,8,8,8,8)` | +0.2880 | 1,776 | 2,927 | **+1,151** (`8` reads) | **`3,928` < `3,968` (`reuse`) & `5,079` (`late`)** |
| `M1_m8_q5_M18_partial_4q` | Threshold (`upgrade18`) | +5 | `(18,8,8,8,8)` | +0.2880 | 1,759 | 3,042 | **+1,283** (`8` reads) | `4,058` / `3,968` / `5,341` |
| `M2_flip_m14_q5_dense220` | BF16 flip (`3068->3067`) | +5 | `(14,14,14,14,14)` | -0.2898 | 1,964 | 11,477 | **+9,513** (`8` reads) | `4,366` / `3,932` / `13,879` |
| `M2_flip_m12_q4_dense180` | BF16 flip (`3081->3080`) | +4 | `(12,12,12,12,12)` | -0.2489 | 1,901 | 9,654 | **+7,753** (`8` reads) | `4,146` / `3,936` / `11,899` |
| `M2_flip_m12_q6_dense120` | BF16 flip (`3005->3004`) | +6 | `(12,12,12,12,12)` | -0.3932 | 1,901 | 6,838 | **+4,937** (`8` reads) | `4,146` / `3,936` / `9,083` |

---

## Part 4 — Prospective v2.7 Benchmark (`512` Disjoint Streams / `2,048` Queries)

**Pre-Frozen Commitment & Honest Pilot Disclosure:**
- During an initial `v1` development pilot (before freezing `route27.py`), `nearmiss` ran Tier 3 unconditionally on high-`z` rescues (`~554` credits/rescue), causing `route27` (`1,609,154`) to trail `reuse` (`1,570,482`, `-2.46%`) despite crushing `late26` (`2,219,346`, `+27.49%`, `1,024` reads saved).
- We then added the mathematically proved fast-path short-circuiting Tier 3 when `z` is in the medium/high `coldelta` bucket (still 0 false negatives, exhaustively proved over all `557` `z`-values with `>= 1.0217×` margin), froze `route27.py` (`SHA-256 = 8357d73b46c7cc114001147fe55c98ed7c650d7769698ea77e39c8e514e68385`), bound a **brand-new unseen deterministic seed** `ed049a9a37c8fb65d1c85de230ca8663827ecf1094d9e12b64329a47a3c4cfac` directly to that frozen SHA-256, and verified **0 overlap** across all `2,660` prior Astra streams and **100% `ref26` 32-corner PASS** on all `2,048 × 5 = 10,240` prospective executions (`33/33` `upgrade18` exact box parity). Note: this is a local deterministic commitment, not an external-timestamped witness.

### 4.1 Prospective v2.7 Overall (`512` Streams / `2,048` Queries, `1,920` Delivered, `128` Tiny Impossible)

| Method | Credits | vs `fixed` | vs `reuse` | vs `late` | Peak | `FloorDiv` | Visits | Uncharged Shard Ints | Early Tries / Rescues | Host Python `wall_ms` (`p50_us`) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `fixed` | 1,602,612 | 0.000% | -1.669% | +28.121% | 2,695 | 5,153 | 2,624 | 92,520 | 0 / 0 | 847.2 ms (454.4 us) |
| `reuse` *(hard comparator)* | 1,576,298 | +1.642% | 0.000% | +29.302% | **2,176** | 5,153 | 2,624 | 92,520 | 0 / 0 | **834.0 ms** (457.7 us) |
| `joint` | 1,581,192 | +1.337% | -0.310% | +29.082% | 3,054 | 5,806 | 2,624 | 92,520 | 185 / 128 | 852.5 ms (388.8 us) |
| `late26` | 2,229,609 | -39.123% | -41.446% | 0.000% | 10,641 | 5,665 | 3,648 | 257,000 | 0 / 0 | 1,206.5 ms (386.1 us) |
| **`route27`** | **1,564,517** | **+2.377%** | **+0.747%** | **+29.830%** | 3,003 | 5,679 | **2,624** | **92,520** | **132 / 128** | 850.9 ms (**390.2 us**) |

### 4.2 Prospective v2.7 Subfamily Breakdown (`128` Streams / `512` Queries Each)

| Subfamily | `fixed` | `reuse` | `joint` | `late26` (visits) | **`route27` (visits)** | `route27` vs `reuse` | `route27` vs `late26` | Early Tries / Rescues |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `rescue_near` | 507,420 | **507,420** | 544,576 | 1,232,196 (`1,536`) | 559,232 (`512`) | -10.21% | **+54.62% (`-1,024` reads)** | **128 / 128 (100%)** |
| `severe_cancel` | 505,760 | 479,549 | 487,855 | **448,652** (`1,080`) | 456,524 (`1,080`) | **+4.80%** | -1.75% | 4 / 0 |
| `general_mix` | 349,398 | 349,295 | **333,764** | **333,764** (`520`) | **333,764** (`520`) | **+4.45%** | **+0.00%** | 0 / 0 |
| `controls_zero_tiny` | 240,034 | 240,034 | **214,997** | **214,997** (`512`) | **214,997** (`512`) | **+10.43%** | **+0.00%** | 0 / 0 |

### 4.3 Honest Negative Results & Catches
1. **Tail peak vs `reuse`:** `reuse` retains the lowest worst-case single-query peak on every panel (`2,176` vs `route27 = 3,003` on `prospective_v27`, `2,160` vs `2,638` on `order`) because `reuse` never pays for a failed short prefix + retry. Keep `reuse` as the strict tail-cost control.
2. **Routing overhead on zero-rescue severe-cancellation draws:** On `ridge` and `order` (where 0/249 short failures are rescuable by degree-18), `route27` pays `~0.91%–0.96%` more than `late26` (`7,458` + `753` credits on `ridge`; `6,976` + `1,692` credits on `order`), though still beating `reuse` by `+5.42%–5.49%` and `joint` by `+7.8%`.
3. **Pure rescue-dominated mix vs `reuse`:** On `rescue_near` alone, `reuse` (`507,420`) beats both `joint` (`544,576`) and `route27` (`559,232`), because every stream has a degree-18-only query where trying short prefix first adds work; `route27`'s net win over `reuse` (`+0.747%` overall) comes from pairing rescue protection against `late26`'s `10,641`-credit catastrophe with small-`q` savings on the other subfamilies.
4. **Host Python wall clock vs logical credits:** On `prospective_v27`, `route27` beats `reuse` in logical credits (`-0.75%`) and median latency (`390.2 us` vs `457.7 us`), but `reuse` has `2.0%` lower total CPython wall time (`834.0 ms` vs `850.9 ms`) due to Python AST-metered loop overhead in `nearmiss` + `early18`; neither Python wall time nor logical credits implies GPU/CUDA latency.
5. **Mix dependence:** All overall panel gains are conditional on query-magnitude and near-boundary frequencies; no universal or real-LLM workload claim follows.

---

## Deliverable SHA-256 Manifest

All artifacts reside strictly under `/opt/lantern/scratch/v72_12_astra_v26_audit_and_v27_router_2026-12-28/neon_v26_v27/`:
- `route27.py` — `8357d73b46c7cc114001147fe55c98ed7c650d7769698ea77e39c8e514e68385`
- `audit_v26_and_bench_v27.py` — `d7d02a2ac66ac12b55c1813ea542c0d00a0b166325320b9f68be83dc66163b6f`
- `audit_v26_and_v27_receipt.json` — `92e7dc4545b114f9ae371b23fd948100919e5570ad908b098702834fcf64225e`
- `NEON_V26_AUDIT_AND_V27_ROUTER_REPORT.md` — *(digest reported in completion receipt)*
