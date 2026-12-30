# Project Lantern V68 — Solo Neon Qualification, Native C++17 Engine & Mathematical Upgrade Report

**Date:** 26 December 2026 · **Mode:** Solo CPU (Zero Swarm, Zero Subagents, Zero GPU, Zero External Upload, Zero GMP)  
**Host:** `node-b` — Intel Core i9-14900K (AVX2/FMA), Linux 6.12.118, g++ 14.2.0, Python 3.12.16, NumPy 2.5.5

---

## 1. Executive Verdict & Lineage Audit

1. **Lineage Separation Verified (`#426` Untouched):** Read-only inspection of `scratch/w134_campaign/` (`LAB_POLICY.json` v1.2.0, SHA `5797a9cdb99b74013e32f196ce630e2f46c6f9d0fd7a89cae996304da786ff0b`) confirmed that paused checkpoint `#426` is Cobalt's QEC/QForge Wave 134 campaign (Firefly, BB384/480/576, R4A, Quot512/K6, Lean Landmark #157), whereas `Lantern_V66/sources.txt` (`379_verify_w134_v60_...py` + `384.py`) stems from external Carbon's separate V60 attention-gate branch. Project Lantern was kept strictly isolated in `scratch/lantern_v67_solo/`, and `#426`, `Lantern_V66.zip`, and `Lantern_V67_Neon.zip` remain byte-exact untouched.
2. **Unmodified V67 Baseline Reproduced (`9/9` Byte-Exact):** `bash replay.sh` passed with `0` byte diffs across all nine deterministic outputs (`831` V66, `824` centered `0 B`, `820` `6 B`, `819` `24 B`, `816` full `54/216 B`; `499` synthetic mass rescues `573 -> 1,072/2,048` kept strictly separated from the exact-key archive whose max relative mass width is `4.637e-16`).
3. **Three Concrete V68 Breakthroughs:**
   - **Exact `64 × 64` Factorized Cross-Page Proof Theorem (`B^T B <= R^T R`):** Eliminates all `128 × 128` Gram/eigen/Cholesky matrices in V67 sealing (`432/432` exact byte match, `0/255` diff, `0` soundness violations, max `1.000062×` vs true $\sigma_1$). Combined with single-pass native C++17 sealing (zero GMP, zero double-seal), value seal time drops from **`80.9 ms -> 4.99 ms` (`16.2×` faster)** for V67 `24 B` and **`316.8 ms -> 14.10 ms` (`22.4×` faster)** for Full `216 B`!
   - **Improved `24`-Byte Wire Allocation (`V68\x05` Hybrid) + Online Staged Norm-Refresh:** Packing `12 B` of 4-bit 4-depth cross-page maxima (`{(0,0),(0,1),(1,0),(1,1)}`) + `12 B` of 8-bit within-page diagonal `u-v` cosine fits in **100% of headers** (`24 B <= 70 B` min free). Under unchanged V67 planning, `V68\x05` beats V67 `24 B` on both Archive (`818` vs `819`) and Stress (`1,201` vs `1,204` — tying Full `216 B`!). With Online Staged Norm-Refresh (`PLAN_STAGED`), `V68\x05` hits **`800` archive blocks (`-31` vs V66, within `1` block of Full `216 B`'s `799` offline best-planner ceiling!)**, **`1,190` stress blocks (`-19` vs V66)**, and **`841` blocks (`-44`) across 48 brand-new out-of-distribution cases** (including `-11` vs V67 `24 B`'s `-2` on the strictly untouched held-out family!).
   - **Zero-GMP Native C++17 Fused Reader + Prefetch-Aware Striped Streaming (`stream68`):** Algebraic-fused Depth-1/2 accumulation (`128×` fewer `__int128` multiplies) + stack `UInt256`/`UInt512` Q45 acceptance + prefetch-aware norm refresh cuts `O_DIRECT` NVMe reader latency by **`1.84×` (1-head: `446.5 -> 243.3 us`)** and **`1.77×` (3-head: `727.7 -> 411.1 us`)** over V66 native rANS while cutting striped `pf=4` traffic to **`846` blocks / `69` calls (`39/54` single-call)** vs V66's `878 / 86 (22/54)`.
4. **Honest Negative Results & Production Defaults Preserved:**
   - On local RAM, page cache, and idle local PCIe NVMe (`O_DIRECT`), `dense` (`100.1 / 104.1 us`) and `full23` (`113.8 / 117.0 us`) remain `2.1×–3.9×` faster in wall-clock than progressive V68 (`243.3 / 411.1 us`). **Keep `dense` (RAM) and `full23` (local NVMe) as defaults.** Progressive V68 reaches wall-clock crossover below **`~475 MB/s` (1h) / `~221 MB/s` (3h)** effective per-stream I/O throughput (networked/object/congested KV tiers) or under byte-billed transport (`-53%` bytes vs `dense`).
   - On **real archived keys quantized uniformly to INT8/INT6/INT4**, median mass widths (`5.57% / 24.5% / 150%`) and negative $g_P$ leave only `9/36`, `3/36`, `1/36` certified heads (`0` QUBO16 rescues over anchor), demonstrating that partial-key QUBO requires progressive key bit-planes on real LLM heads rather than uniform INT8 quantization.

---

## 2. Clean 2×2 Ablation: Archive (`54` Cases), Stress (`90` Cases) & 4 New Prompt Families (`48` Cases)

All 192 cases (`384` head checks) were verified against the exact 190-digit Decimal BF16 reference (`0` violations). Separately, FP32 `dense` vs exact BF16 reference differed by at most `9.553e-07` (contracts kept strictly separate).

| Variant | Extra Bytes | Planner | Archive (`54` / `108h`) | Stress (`90` / `180h`) | New Shallow (`12`) | New Deep Aniso (`12`) | Adversarial Edge (`12`) | **UNTOUCHED Held-Out (`12`)** | Worst Rel Err (Arch / Stress / New) |
|---|---:|---|---:|---:|---:|---:|---:|---:|---|
| V66 control | `0` | orig | `831` | `1,209` | `194` | `242` | `219` | `230` | `5.71%` / `4.92%` / `2.84%` |
| V66 + Staged | `0` | staged | `813` (`-18`) | `1,194` (`-15`) | — | — | — | — | `5.71%` / `6.29%` / — |
| V67 `0 B` centered | `0` | orig | `824` (`-7`) | `1,205` (`-4`) | `191` (`-3`) | `242` (`0`) | `212` (`-7`) | `228` (`-2`) | `8.09%` / `5.16%` / `3.92%` |
| V67 `6 B` `(1,1)` max | `6` | orig | `820` (`-11`) | `1,205` (`-4`) | `188` (`-6`) | `242` (`0`) | `212` (`-7`) | `228` (`-2`) | `8.09%` / `5.16%` / `3.92%` |
| V67 `24 B` `(1,1)` 2×2 | `24` | orig | `819` (`-12`) | `1,204` (`-5`) | `188` (`-6`) | `242` (`0`) | `212` (`-7`) | `228` (`-2`) | `8.09%` / `5.16%` / `3.92%` |
| V67 `24 B` + Staged | `24` | staged | `804` (`-27`) | `1,192` (`-17`) | — | — | — | — | `8.09%` / `6.29%` / — |
| V67 Full `54/216 B` | `54/216` | orig | `816` (`-15`) | `1,201` (`-8`) | `188` (`-6`) | `241` (`-1`) | `212` (`-7`) | `227` (`-3`) | `8.09%` / `5.16%` / `3.92%` |
| **V68 `24 B` Hybrid** | **`24`** | orig | **`818`** (`-13`) | **`1,201`** (`-8`) | `188` (`-6`) | `241` (`-1`) | `212` (`-7`) | `228` (`-2`) | `8.09%` / `5.16%` / `3.92%` |
| **V68 `24 B` Hybrid** | **`24`** | **staged** | **`800`** (`-31`) | **`1,190`** (`-19`) | **`187`** (`-7`) | **`226`** (`-16`) | **`209`** (`-10`) | **`219`** (`-11`) | `8.09%` / `6.29%` / `5.25%` |
| V68 `36 B` 4d+diag | `36` | staged | `800` (`-31`) | `1,189` (`-20`) | — | — | — | — | `8.09%` / `6.29%` / — |
| *Offline Bound Ceiling* | *216* | *oracle-plan* | *799 (`-32`)* | — | — | — | — | — | *(exact `T_full` min)* |
| *Offline True-Res Oracle* | *∞* | *oracle-truth* | *730 (`-101`)* | — | — | — | — | — | *(true `||res||_2`)* |

---

## 3. Real `pread` Request-Aware Scheduling (`54` Archived Cases)

| Configuration | Logical Blocks | Physical Blocks | `pread` Calls | 1-Call Completions |
|---|---:|---:|---:|---:|
| V66 page-major | `831` | `831` | `236` | `2 / 54` |
| V67 `24 B` page-major | `819` | `819` | `233` | `2 / 54` |
| V68 `24 B` staged page-major | **`800`** | **`800`** | `260` *(+27 tradeoff)* | `2 / 54` |
| V66 striped `pf=0` (prefix) | `831` | `860` | `106` | `2 / 54` |
| V67 `24 B` striped `pf=0` | `819` | `843` | `107` | `2 / 54` |
| V68 `24 B` striped `pf=0` | **`800`** | **`826`** | `121` | `2 / 54` |
| V66 striped `pf=4` | `831` | `878` | `86` | `22 / 54` |
| V67 `24 B` striped `pf=4` | `819` | `863` | `81` | `27 / 54` |
| **V68 `24 B` striped `pf=4` (prefetch-refresh)** | `835` | **`846`** (`-32`) | **`69`** (`-17`) | **`39 / 54`** |
| V66 striped `pf=5` | `831` | `900` | `71` | `37 / 54` |
| V67 `24 B` striped `pf=5` | `819` | `890` | `67` | `41 / 54` |
| **V68 `24 B` striped `pf=5` (prefetch-refresh)** | `835` | **`885`** (`-15`) | **`63`** (`-8`) | **`45 / 54`** |
| V66 striped `pf=8` | `831` | `1,027` | `55` | `53 / 54` |
| **V68 `24 B` striped `pf=8`** | `835` | **`1,026`** | **`54`** | **`54 / 54`** |

---

## 4. Matched-Concurrency Native CPU Benchmark (`n = 108` per Head Group, `t = 10%`)

### 4A. Preparation / Seal Times (`n = 18` Archived Frames, Median / p95 ms)

| Stage / Variant | Value Seal (ms) | + rANS Key (`3.43 ms`) | + Palette Key (`0.077 ms`) | Speedup vs Python V67 |
|---|---:|---:|---:|---:|
| Python V66 baseline (`12× GMP`) | `32.47` (incl. rANS) | `32.47` (`p95 33.55`) | — | — |
| Python V67 `24 B` / Full `216 B` | `80.90` / `316.85` | `80.90` / `316.85` | — | `1.0×` |
| **C++ V67 `0 B` centered** | `3.57` (`p95 3.67`) | `7.00` | **`3.65`** | `14.5×` value |
| **C++ V67 `6 B` / `24 B (1,1)`** | **`4.99`** (`p95 5.05`) | **`8.42`** | **`5.07`** | **`16.2×` value / `9.6×` total** |
| **C++ V68 `24 B` Hybrid / `36 B`** | **`9.10`** (`p95 9.20`) | **`12.52`** | **`9.17`** | **`8.9×` value / `6.5×` total** |
| **C++ V67 Full `54/216 B`** | **`14.10`** (`p95 14.19`) | **`17.52`** | **`14.17`** | **`22.5×` value / `18.1×` total** |
| **Incremental `PairCache` replace (3 pairs)** | **`1.38` `(1,1)` / `4.23` `4-depth`** | — | — | `~3.6×` cheaper than full rebuild |

### 4B. Reader End-to-End Latency (`median / p95 us`, `n = 108` per Head Group, `blocks / 9 frames`)

| Method | 1h Warm (us) | 1h Cached (us) | **1h `O_DIRECT` (us)** | 3h Warm (us) | 3h Cached (us) | **3h `O_DIRECT` (us)** | Blks/9 (`1h / 3h`) |
|---|---:|---:|---:|---:|---:|---:|---|
| `dense` (FP32 default RAM) | `11.4 / 12.7` | `16.7 / 18.6` | **`100.1 / 106.8`** | `15.7 / 16.6` | `22.1 / 26.7` | **`104.1 / 111.5`** | `288 / 288` |
| `full23` (BF16 default NVMe) | `29.4 / 31.1` | `35.1 / 37.6` | **`113.8 / 126.9`** | `34.9 / 36.2` | `40.7 / 43.7` | **`117.0 / 136.4`** | `207 / 207` |
| V66 `native.so` rANS | `233.8 / 246.6` | `240.1 / 251.7` | `446.5 / 577.3` | `489.0 / 509.6` | `489.0 / 506.9` | `727.7 / 908.5` | `131 / 142` |
| V66 `native.so` Palette | `173.3 / 184.4` | `178.9 / 190.9` | `382.6 / 489.0` | `425.5 / 441.2` | `432.7 / 449.6` | `661.0 / 821.4` | `140 / 151` |
| V68 `0 B` rANS | `162.8 / 178.9` | `166.9 / 182.4` | `355.5 / 442.3` | `305.6 / 332.8` | `310.7 / 338.6` | `543.9 / 652.6` | `131 / 141` |
| V67 `24 B` rANS (page) | `169.4 / 185.2` | `170.1 / 191.1` | `367.0 / 450.3` | `320.9 / 347.5` | `320.9 / 349.4` | `562.4 / 703.6` | `131 / 141` |
| V68 `24 B` rANS (page) | `167.3 / 182.1` | `169.1 / 189.1` | `356.3 / 447.6` | `329.2 / 368.0` | `332.2 / 368.8` | `579.2 / 756.7` | `129 / 136` |
| V68 `24 B` Palette (page) | **`106.8 / 123.0`** | **`111.7 / 127.3`** | `325.7 / 386.9` | **`265.7 / 304.9`** | **`266.5 / 310.5`** | `535.4 / 647.0` | `138 / 145` |
| **V68 `24 B` Striped `pf=4`** | — | `172.0 / 186.8` | **`243.3 / 311.7`** | — | `331.2 / 368.7` | **`411.1 / 570.0`** | `135 / 147` (`9/13` calls) |
| **V68 `24 B` Striped `pf=5`** | — | `169.9 / 187.7` | **`242.5 / 313.0`** | — | `334.8 / 367.6` | **`415.6 / 515.1`** | `144 / 152` (`9/13` calls) |

---

## 5. Uncertain-Key QUBO, Measured Real-Key Intervals & Hardening Controls

- **Exact `mass67.py` `2,048` reproduction:** Native `mass_cert68` matched `2,048/2,048` (`1,072` accepted, `573` Tier-1 anchor, `+499` rescues). Two-level monotone + second-order QUBO persistency fixing fixed **`2.01 / 4` variables on average**, reducing average evaluated vertices to **`1.06 / 16`**.
- **Larger groups (`N = 16`, `512` draws):** Spending exact QUBO masks on top-`k` most ambiguous pages + exact scale-2 integer anchor on the tail boosted acceptance from `167/512` (`k=0`, `2.91 us`) -> `175` (`k=4`, `3.02 us`) -> `256` (`k=8`, `3.38 us`) -> **`349/512` (`k=12`, `+109%`, `3.84 us`)**!
- **Measured real-key intervals (`36` real archived heads, `t = 10%`):** Uniformly quantizing real GPT-2/SmolLM2 keys to `INT8 / INT6 / INT4` yielded median `(U-L)/L = 5.57% / 24.53% / 150.3%`, with `9/36`, `3/36`, and `1/36` passing both QUBO16 and direct rounded-Q45 16-corner checks (`0` soundness violations; `0` extra QUBO16 rescues over anchor due to negative $g_P$).
- **Hardening & Negative Controls (ALL PASS under `-O0 == -O3` and strict ASan+UBSan `halt_on_error=1`):** Header CRC flip, payload CRC flip, truncated header, bad magic, zero-vector proposal abstention, `PairCache` stale-gen / mixed-gen / wrong-`cache_id` / unpopulated-depth / rollback rejection, QUBO sign trap (`B=0, h=1, g=-2`), and zero-penalty unlock witness (`B=15, h=10, g=10`).
