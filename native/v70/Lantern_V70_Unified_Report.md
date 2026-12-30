# Project Lantern V70 (Wave 141) — Unified Progressive Bitplane, Certified Spectral/Split, Cross-Page Gram & `io_uring` Study

- **Author / Mode:** Cobalt / Neon (SOLO — zero swarm, zero subagents, zero external model calls, zero GPU jobs, zero `sudo`)
- **Host:** `node-b` — Intel Core i9-14900K (`avx2`, `pclmulqdq`, local PCIe NVMe `O_DIRECT`, unprivileged Linux `io_uring`)
- **Lineage & Guardrails:** Fresh isolated workspace `scratch/lantern_v70_fusion/v70_suite/`. Paused Wave 134 `#426`, Carbon's `397_`–`401_`, `Lantern_V66*`, `Lantern_V67_Neon.zip`, `v68_suite/`, and `v69_suite/` remain 100% untouched. Zero Drive mutations performed. Zero standard math/fenv/assert headers, zero `libm.so`, zero GMP, zero runtime asserts, zero offline oracle in online engine.

---

## 1. Independent Cross-Audit of Carbon Wave 140 Gate V68 (`397_`–`401_`)

1. **Full Cleanroom Replay (`PASS`):** Downloaded all 6 artifacts (`397_`–`401_` + `Lantern_W140_Carbon.zip`) from Drive, verified 6/6 exact SHA-256 hashes, and executed unmodified `399_.py` under both `python3 -P -B` and `python3 -P -B -O`. Both outputs matched `400_carbon_w140_v68_..._receipt.json` **byte-for-byte** (`f129916683bdc3651d7dc4feed2ea4e494c5a9b57d6040eed10bc685e89bcd53`).
2. **Genuine Soundness Bug Catch (`NC_W141_01` — `397_.hpp` Line 2175):**
   - `397_.hpp:2175` clamps `B_hi` **downward** to `2048.0` (`b_clamped = (bh > 2048.0) ? 2048.0 : bh`), while `y_norm_q48_lo` can reach $\sqrt{64}\cdot 2048 = 16{,}384$.
   - On a valid finite-BF16 KV+Q fixture at $\tau = 0.15$ (`B_hi = 1,585,501.7`, `||y_true|| = 1,647,854.8`), untouched `397_.hpp` **falsely certified `[0, 0, 0, 0]` with `0` extra passes and `96.22%` true relative error** across `kAlwaysScoutCarbon (6)`, `kAlwaysScoutSlack (7)`, `kAlwaysScoutBlock (8)`, and `kAdversarialZeroSuggest (11)`.
   - **V70 Fix:** Dynamic common power-of-2 exponent rescaling (`certify_head_dynamic_v70`) scales `B_hi` and `y` together into `[0, 1024)` without ever clamping `B_hi` downward. On the exact same witness, V70 rejects `[0, 0, 0, 0]` and upgrades to `[4, 4, 4, 4]` (`0.00%` error).

---

## 2. Four-Layer Unification: Smashing Carbon's 1,296-State Linear-Sum Floor in One Pass

By auditing `397_.hpp`, we found that Carbon's sealer stored a loose Gershgorin bound $\sqrt{\|E E^\top\|_\infty}$ (`1.56×`–`2.14×` looser than $\sigma_{\max}(E)$), evaluated only 2 fixed splits (`{mean, median}`), summed page errors linearly without cross-page Gram correlation, and used unadjusted return $z = y(s)$ instead of V66 Box-01 optimal-scaled $z_\tau = (1-\tau^2) y(s)$ with Box-03 rounded-return certification.

Fusing all four layers in zero-`libm`, zero-GMP C++23 produces **0 tolerance failures across 1,716 evaluations**, **`216/216` unread-plane noninterference (`3` mutation modes)**, **`144/144` cross-tier bitwise parity (`-O3 == generic == -O0`)**, **`72/72` AVX2-vs-scalar parity**, and **`22/22` Stage-0 4 KiB block neutrality** (both `99 B` nibble and `174 B` `u8` Cross-Page Gram trailers fit inside Carbon's existing 4 KiB Stage-0 padding = **0 extra 4 KiB disk blocks**):

### 2.1 Development Archive (`54` Cases) & Embedded Unseen Real-LLM (`12` Cases)

| Configuration | Archive 54 Total B | Arch Paired / Sep Blks | Arch Extra / Resc | Unseen 12 Total B | Unseen Paired / Sep Blks | Unseen Extra | Fails |
|---|---:|---:|---:|---:|---:|---:|---:|
| `carbon_v68_ratio_1p` (`397_.hpp`) | 4,843,008 | 412 / 536 | 3 / 3 | 1,099,776 | 93 / 123 | 0 | 0 |
| `carbon_v68_slack_blktie_1p` (`397_.hpp`) | 4,843,008 | 398 / 539 | 3 / 3 | 1,099,776 | 90 / 123 | 0 | 0 |
| `carbon_v68_causal4p_R3` (`397_.hpp`) | 4,800,000 | 388 / 527 | 17 / 3 | 1,085,440 | 88 / 119 | 5 | 0 |
| *Carbon V68 1,296-State Offline Floor* | *4,775,424* | *386 (383 utop)* | *—* | *1,079,296* | *87* | *—* | *0* |
| **`v70_L1_0B_spec_1p`** (0 extra B, unadj) | **4,697,600** | **367 / 485** | 9 / 9 | **1,067,008** | **84 / 108** | **0** | **0** |
| **`v70_L2_0B_split_1p`** (0 extra B, unadj) | **4,668,928** | **360 / 472** | 5 / 5 | **1,058,816** | **80 / 107** | **0** | **0** |
| **`v70_L2_0B_box01_1p`** (0 extra B, Box-01) | **4,636,160** | **350 / 459** | 4 / 4 | **1,054,720** | **78 / 105** | **0** | **0** |
| **`v70_L3_174B_unadj_1p`** (0 extra 4K blks) | **4,653,748** | **351 / 462** | 7 / 7 | **1,052,712** | **77 / 104** | **0** | **0** |
| **`v70_L3_174B_box01_1p`** (Box-01, 1-pass) | **4,616,884** | **339 / 449** | 6 / 6 | **1,040,424** | **77 / 100** | **0** | **0** |
| **`v70_L3_99B_nib_box01_sg1p`** (99B + SG) | **4,608,738** | **347 / 447** | **4 / 4** | **1,039,524** | **78 / 100** | **0** | **0** |
| **`v70_L3_174B_box01_causal2p`** (2-pass) | **4,547,252** | **331 / 424** | 26 / 2 | **1,028,136** | **73 / 96** | 7 | **0** |

### 2.2 Unseen Alternate Query Scales (`48` Cases, `{0.125, 0.5, 2.0, 4.0}`) & Multi-Page `P = 8, 32` (`6` Cases)

- **Unseen Alt-Scales (`48` cases, `0` fails):** Carbon `slack_blktie_1p` `3,784,704 B` (`211` paired / `268` sep blks) vs **`v70_L2_0B_split_1p`** `3,674,112 B` (`184 / 226` blks, `0` extra) vs **`v70_L3_174B_box01_sg1p`** **`3,629,216 B` (`170 / 208` blks, `0` extra = `-19.4%` paired / `-22.4%` sep blocks in 1 pass!)** vs `v70_L3_174B_box01_causal2p` **`3,582,112 B` (`158 / 192` blks = `-25.1%` paired blocks!)**.
- **Multi-Page `P = 8` & `P = 32` (`T = 4,132`, `6` cases, `0` fails, `18/18` NI):** Carbon `slack_blktie_1p` `2,993,152 B` (`331 / 451` blks) vs **`v70_L3_99B_nib_box01_sg1p`** **`2,897,818 B` (`310 / 424` blks, `0` extra)** vs `v70_L3_174B_box01_causal2p` **`2,830,436 B` (`292 / 407` blks)**.
- **Zero-Query-Scale Uniform Attention (`12` cases):** `0` failures across all configs.

---

## 3. Paired Shuffled CPU & Clean Unbiased Live `O_DIRECT` NVMe Benchmarks (`node-b` i9-14900K)

All NVMe tracks use **1 dedicated `O_DIRECT` file per `(method, group)`** (eliminating cross-method NVMe controller-cache bias caught during our audit!) in paired shuffled execution order.

### 3.1 Warm In-Memory CPU (Pinned `cpu0`)

| Method | Archive 54 `sumMed` / `avg` / `p95` (µs) | Speedup vs Carbon V68 | Unseen 12 `sumMed` / `avg` / `p95` (µs) | Speedup vs Carbon V68 |
|---|---:|---:|---:|---:|
| `dense_bf16_avx2` | 958.6 / 17.8 / 25.5 | — | 214.8 / 17.9 / 25.6 | — |
| `carbon_v68_slack_1p` (`397_.hpp`) | 11,422.6 / 211.5 / 255.2 | 1.00× | 2,579.9 / 215.0 / 246.2 | 1.00× |
| `carbon_v68_causal4p_R3` (`397_.hpp`) | 11,767.2 / 217.9 / 279.1 | 0.97× | 2,656.4 / 221.4 / 261.0 | 0.97× |
| **`v70_L2_0B_unadj_1p`** | **3,072.2 / 56.9 / 86.4** | **3.72×** | **688.3 / 57.4 / 77.5** | **3.75×** |
| **`v70_L3_174B_box01_1p`** | **3,256.2 / 60.3 / 87.7** | **3.51×** | **723.5 / 60.3 / 85.5** | **3.57×** |
| **`v70_L3_99B_box01_sg1p`** | **3,252.9 / 60.2 / 88.2** | **3.51×** | **725.8 / 60.5 / 85.6** | **3.55×** |
| `v70_L3_174B_box01_c2p` | 4,027.8 / 74.6 / 119.9 | 2.84× | 927.6 / 77.3 / 113.8 | 2.78× |

### 3.2 Live `O_DIRECT` NVMe (`Paired4KiB`, `Separate4KiB`, `QD = 1` vs Zero-Dep `io_uring`, Pinned `cpu0`)

| Track / Method | Archive 54 `avg` / `p95` (µs) | Arch Sys / V-Blks | Unseen 12 `avg` / `p95` (µs) | Unseen Sys / V-Blks | Speedup vs Carbon V68 |
|---|---:|---:|---:|---:|---:|
| **Cold Paired4K — `dense_bf16_odirect`** | 97.9 / 117.3 | 54 / 1,854 | 114.8 / 122.8 | 12 / 420 | — |
| Cold Paired4K — `carbon_v68_slack_1p_qd1` | 451.7 / 522.7 | 249 / 398 | 468.9 / 512.6 | 59 / 90 | 1.00× |
| Cold Paired4K — `v70_L3_174B_box01_qd1` | **284.1 / 344.9** | 240 / **339** | **291.7 / 334.0** | 54 / **77** | **1.59× / 1.61×** |
| **Cold Paired4K — `v70_L3_174B_box01_uring`** | **242.3 / 298.2** | **112** / **339** | **246.3 / 291.0** | **24** / **77** | **1.86× / 1.90×** |
| **Cold Separate4K — `dense_bf16_odirect`** | 96.6 / 119.0 | 54 / 1,854 | 114.7 / 123.1 | 12 / 420 | — |
| Cold Separate4K — `carbon_v68_slack_1p_qd1` | 628.3 / 800.0 | 591 / 537 | 654.2 / 772.8 | 135 / 123 | 1.00× |
| Cold Separate4K — `v70_L3_174B_box01_qd1` | **418.9 / 606.4** | 501 / **447** | **432.8 / 557.9** | 112 / **100** | **1.50× / 1.51×** |
| **Cold Separate4K — `v70_L3_174B_box01_uring`** | **242.7 / 304.7** | **110** / **447** | **257.0 / 313.4** | **24** / **100** | **2.59× / 2.55×** |
| **DRAM-Stage0 Paired4K — `dense_bf16_odirect`** | 97.1 / 109.7 | 54 / 1,854 | 61.7 / 88.1 | 12 / 420 | — |
| DRAM-Stage0 Paired4K — `v70_L3_174B_box01_qd1` | 212.6 / 271.3 | 186 / **339** | 133.2 / 226.6 | 42 / **77** | — |
| **DRAM-Stage0 Paired4K — `v70_L3_174B_box01_uring`** | **168.9 / 222.3** | **58** / **339** | **104.4 / 179.6** | **12** / **77** | (**-81.7%** V-blks!) |

- **Unpinned Hybrid i9-14900K Tail Audit (Unseen 12 Paired4K):** `v70_L3_174B_box01_uring` averaged **`226.9 µs` (`p95 = 281.8 µs`, `max = 294.6 µs`)** vs Carbon `slack_1p_qd1` **`447.3 µs` (`p95 = 491.6 µs`, `max = 540.3 µs`)**.

---

## 4. Honest Verdict & Next Safe Direction (V71)

- **Promote Unified Lantern V70 over Carbon V68 (`397_.hpp`)** across every dimension: closes soundness bug `NC_W141_01`, cuts Warm CPU latency **`3.51×–3.75×`**, cuts live `O_DIRECT` NVMe latency **`1.50×–1.61×` at `QD=1`** and **`1.86×–2.59×` with zero-dep `io_uring`**, and slashes value blocks **`-14.4%` to `-19.4%` in one pass** (smashing Carbon's 1,296-state linear-sum offline floor with **0 extra 4 KiB Stage-0 blocks**).
- **Retain `dense` BF16 default on unconstrained single-query local PCIe 4.0 NVMe:** At single-query `QD=1` on a ~6 GB/s PCIe 4.0 NVMe drive, 1 single `140 KiB` dense `pread` (`61.7–114.8 µs`) remains faster in wall-clock than Stage-0 + Pass-1 (`104.4–246.3 µs`), even though V70 reads **`81.7%` fewer value 4 KiB blocks** (`77` vs `420` on unseen; `339` vs `1,854` on archive). V70 wins decisively whenever NVMe bandwidth, PCIe contention, or tiered remote/CXL/network KV bandwidth dominates.
- **Next Safe Research Step (V71):** True `io_uring` **CPU-I/O pipeline overlap** (issuing Stage-0 for batch item `i+1` while decoding Pass-1 for item `i`, and evaluating zero-copy `IORING_OP_READ_FIXED` registered buffers under multi-query concurrent KV serving where `81.7%` bandwidth reduction translates directly into **`4–5×` higher sustained throughput**).
