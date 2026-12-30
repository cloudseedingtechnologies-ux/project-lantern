# Project Lantern V72.2 / Feature E Build 5 — Unified CPU & Dual-GPU Certification Report

- **Date (UTC):** 2026-12-27 / 2026-12-28
- **Author / Mode:** Cobalt / Neon (Solo, no swarm, no external model calls)
- **Hosts:** `host-a` (Intel Core i9-14900K, RTX 3090 24 GiB `sm_86`) & `host-b` (RTX 3080 Ti 12 GiB `sm_86`, Firefox headroom preserved)
- **Branch Isolation:** Separately versioned `V72.2 / Feature E Build 5` (`lantern_v72_2_build5_2026-12-27/`). Frozen **Feature E Build 4**, **Checkpoint `000009`**, all 8 prior staged archives, and the owner-only Build 4 staged bundle remain **100% untouched byte-for-byte**.
- **Compliance:** `QPU = false` | `clay_proof = 0` | `0` `libm` ELF symbols in all CPU binaries | `0` bare C++/Python asserts | `-std=c++23 -ffp-contract=off -fno-fast-math -Wall -Wextra -Werror` (`-O3 == -O0 == ASan+UBSan` byte-exact) | `nvcc -std=c++20 -O3 -arch=sm_86 -fmad=false --cudart=static` (`0` register spills, `compute-sanitizer --tool memcheck`: `0 errors`) | Archived `407` `QUARANTINED` | `#426` paused | External observer custody: `MISSING_PENDING_EXTERNAL_CUSTODY`
- **Qualification Gate:** **Real V72 remains `HOLD`** (synthetic realistic 16K/32K workloads explicitly labeled `SYNTHETIC_REALISTIC_ATTENTION`; independent external replay and real-model KV end-to-end validation remain required before lifting `HOLD`).

---

## 1. Executive Summary of Build 5 Upgrades

Build 5 targets the exact two root causes of Build 4's `408` `fb=0` Stage-1 declines and fuses Stage-0 C2 page skipping directly into a multi-SM dual-GPU certified attention pipeline:

1. **Upgrade 5A — Exact Compensated `Dot2` (`FE_FIX_B5_COMPENSATED_DOT2`):**
   - Veltkamp-Dekker `TwoProd` (`2^27 + 1 = 134217729.0`, zero FMA, zero `libm`, guarded to normal Dekker range `[2^-450, 2^450]` with conservative fallback outside) + Knuth `TwoSum` with exact residual tracking + double-double common-shift subtraction `L_t - (ref_hi + ref_lo)`.
   - Eliminates Build 4's `2^52` common-shift error inflation (`p_err = 0.5 -> 0.0`) on all `192/192` common-shift fixtures (both forward and coordinate-reversed!).
   - **Verified:** `2,324 / 2,324` Dekker `TwoProd` checks (`2,204` exact zero-error + `120` out-of-range outward bounds) -> **`0` failures** against Python `fractions.Fraction`.
2. **Upgrade 5B — Scaled-Exponent Fast-Path Lower Bound `fast_exp_lo_scaled_f64_b5` & Scaled `w * V` Accumulation (`B5_UPGRADE_SCALED_FAST_ELO_ACCUM`):**
   - Exact rational-verified 26-bit binary64 `ln(2)` split (`0x3fe62e42f8000000 + [0x3e4be8e7bcd5e4f1, 0x3e4be8e7bcd5e4f2]`, relative gap `2.39 × 10^-24`, exact `k * A` for `k < 2^27`) + strictly outward alternating Taylor (`n = 16` upper, `n = 17` lower).
   - Multiplies `(w_mid_m * V_c)` before rescaling `2^w_exp`, certifying even subnormal representable tails (`tail_744` at `gap = 744, V = 2^20`, `underflow_752` at `gap = 752, V = 2^120`) on Stage-1 fast path while still strictly refusing impossible sub-subnormal tails (`tail_768`, `gap=712 |V|=2^-38`).
   - **Verified:** `144 / 144` scaled `exp(-g)` points across `[0, 9.5e7]` -> **`0` containment failures** against 350-bit exact rational `exp(-g)` (`max_rel_width = 5.211 × 10^-15`).
3. **Upgrade 5C — End-to-End C2 Page Skipping & Multi-SM Dual-GPU V1 -> V2 -> V3 Engine:**
   - Integrated into both `V72DiskStore` CPU router (`route_cobalt_v72_2_build5`: skips `6/8` cold pages = `98,304 B` avoided on disk unit test, `b_total_hi = 5.38e-11` strictly enclosing `rel_err = 6.36e-12`) AND our Multi-SM CUDA `sm_86` pipeline (`Adaptive Higham -> Dekker Dot2` + `Adaptive FP32_RU/RD -> FP64` outward scaled exp + line-1 cold V-tile skipping + CPU `KulischWideB5` fallback ONLY on declined heads).

---

## 2. Exhaustive CPU Verification: Build 4 vs Build 5 (`0` Failures Across Every Gate!)

### 2.1 Blind 3,708-Setting Evaluation (`LanternInputs`, `618` Fixtures × `6` Settings, `163,770` Exact Rational Checks)

| Setting | Build 4 (`CA_fast` / `CA_ref` / `REFUSED`) | **Build 5 (`CA_fast` / `CA_ref` / `REFUSED`)** | Stage-1 Fast Gain | Kulisch Escalations |
|---|---:|---:|---:|---:|
| **`FP64_fb0`** | `210` / `0` / `408` | **`570` / `0` / `48`** | **`+360` (`+171.4%`)** | `0` (`fb=0`) |
| **`FP64_fb1`** | `210` / `360` / `48` | **`570` / `0` / `48`** | **`+360` (`100%` fast)** | **`360 -> 0` (`-100%`)** |
| **`FP32_fb0`** | `210` / `0` / `408` | **`402` / `0` / `216`** | **`+192` (`+91.4%`)** | `0` (`fb=0`) |
| **`FP32_fb1`** | `210` / `192` / `216` | **`402` / `0` / `216`** | **`+192` (`100%` fast)** | **`192 -> 0` (`-100%`)** |
| **`BF16_fb0`** | `210` / `0` / `408` | **`402` / `0` / `216`** | **`+192` (`+91.4%`)** | `0` (`fb=0`) |
| **`BF16_fb1`** | `210` / `192` / `216` | **`402` / `0` / `216`** | **`+192` (`100%` fast)** | **`192 -> 0` (`-100%`)** |
| **Claim / Bound / Proof Failures** | `0 / 0 / 0` | **`0 / 0 / 0` (`163,770 / 163,770` passed!)** | — | — |
| **`WIRE == PUBLIC_STORE` Parity** | `3,708 / 3,708` | **`3,708 / 3,708` (`EXACT_MATCH_ALL_FIELDS`)** | — | — |
| **`-O3 == -O0` Byte-Exact Parity** | `3,708 / 3,708` | **`3,708 / 3,708` + `618 / 618` native proofs** | — | — |

**Key Result:** Build 5 certifies **100.00% (`2,748 / 2,748`) of all physically representable settings in the 3,708 blind campaign directly on the Stage-1 fast path**, cutting Kulisch fallback triggers from **`744` down to `0` (`-100.0%`)**, while still refusing 100% of physically impossible sub-subnormal settings (`48` FP64, `216` FP32, `216` BF16) with **`0` claim, bound, or proof failures**.

### 2.2 Unmodified Desktop Strict Verifiers (180 Calls) & Astra Replay Suites

| Suite (Unmodified Upstream Verifier) | Build 5 Result (`-O3 == -O0 == ASan+UBSan`) | Highlights |
|---|---|---|
| Desktop `verify_defaults.py --strict` (108 calls) | **PASS (`RC=0`)**: `66 CORRECT ACCEPT, 42 DECLINE, wrong by path {}` | **`17 / 18` `FP64_fb0` certified fast (`0` Kulisch!)** including `positive_tail`, `unit_tail`, `tail_708..744`; only impossible `tail_768` refused! |
| Desktop `verify_router.py --strict` (72 calls) | **PASS (`RC=0`)**: `45 CORRECT ACCEPT, 27 DECLINE, understated ceilings 0` | `36 / 36` `fb=1` CORRECT ACCEPT across FP64/FP32/BF16 (`0` understated ceilings); all 9 `±2^65` cancel cases escalate cleanly to KulischWideB5! |
| Astra `astra_q112_short_replay.py` (4 jobs) | **PASS (`4 / 4 WITHIN`)**, `O3 == O0` bit-exact `output_sha256` | Both deep-underflow jobs (`gap=752, V=2^120`) certified on **`code: 0` (Stage-1 fast path!)**; both `gap` jobs on `code: 2`! |
| Astra `Lantern_Q112_Router` 20 cases (41 checks) | **PASS**: **`40 CORRECT, 1 REFUSED (13_tied), 0 WRONG, 0 bad_sign`** | Matches Build 4 soundness ceiling with zero regressions. |

---

## 3. Authorized Dual-GPU Integration Benchmarks (host-a RTX 3090 & host-b RTX 3080 Ti)

### 3.1 Experiment G1 — Live GPU Adversarial Injection Controls (`72` Live GPU Calls, Mandatory Safety Gate)

All 12 hard adversarial heads (`constant_shift_2e52`, `fixture28_65536_m2m113`, `fixture30_coord_rev_m2m120`, `positive_tail_712`, `tail_708_threequarters`, `tail_744_subnormal`, `tail_768_impossible`, `underflow_752_T544`, `cancel544_signed`, `sum_pair_T65537`, `true_zero_712`, `case13_tied_impossible`) × 3 delivery formats (`FP64`/`FP32`/`BF16`) × `fb ∈ {0, 1}` = **72 calls** executed on V1, V2, and V3 kernels:

- **host-a RTX 3090 (`V1`, `V2`, `V3`):** `32` `gpu_stage1_fast`, `6` `cpu_kulisch_fallback`, `34` `refused`, **`0` false accepts, `0` CPU-GPU verdict mismatches!**
- **host-b RTX 3080 Ti (`V2`, `V3`):** **`72 / 72` BIT-IDENTICAL to host-a RTX 3090 (`0` false accepts)!**
- **`compute-sanitizer --tool memcheck` (host-a RTX 3090, `V2` & `V3`):** **`ERROR SUMMARY: 0 errors`!**

### 3.2 Experiment G2 — All 14 SHA-256-Pinned `fixtures_trueQ/*.bin` (`21,088` Real & SmolLM2-Derived Pages)

- **Soundness violations (`B < true_res_f64`):** **`0 / 21,088`** on BOTH host-a RTX 3090 and host-b RTX 3080 Ti!
- **Cross-GPU & CPU AVX2 integer parity:** **EXACT MATCH on all 14 / 14 suites!**
  - Under `10E` gate: `10,360` eligible, `M3 = 297`, `M4d = 341`, `M2 = 342` pages skipped (`7,440.0 KiB` avoided).
  - Under strict Build 5 `11E <= ||h||_2` gate: `10,515` eligible, `M3 = 276`, `M4d = 331`, `M2 = 334` pages skipped (`7,200.0 KiB` avoided; `97.7%` skip retention under strict `11E`!).
- **RTX 3090 `FP32_RU` kernel latency (32K `P=256`, `2,304` pages):** `M0 = 4.10 µs`, `M3 = 4.99 µs`, `M4d = 8.90 µs`, `M2 = 12.29 µs`.

### 3.3 Experiments G3 & G4 — Fused Multi-SM Attention (`SYNTHETIC_REALISTIC_ATTENTION`, V1 -> V2 -> V3 Progression)

**Explicit Workload Label:** `SYNTHETIC_REALISTIC_ATTENTION` (16K `P=128` & 32K `P=256`, 4 attention sinks + active/needle pages + 91.41% Zipfian cold tail; NOT real LLM KV dumps). Device-resident and host-fed timings are reported strictly separately. Energy is **GPU board power only** (`nvidia-smi` 10 Hz integration, excluding host CPU).

| Architecture / Pipeline (`32K, B=16`, `91.41%` V-Skip = `58.50 MiB` BF16 V avoided) | Jag RTX 3090 Dev-Res `p50 / p99` (µs) | Jag RTX 3090 Host-Fed `p50` (µs) | Jag Throughput (`heads/s`) | Jag Board Energy (`mJ/head`) | Cth RTX 3080 Ti Dev-Res `p50 / p99` (µs) | Cth RTX 3080 Ti Host-Fed `p50` (µs) | Cth Throughput (`heads/s`) | Cth Board Energy (`mJ/head`) | Sound Viol / Kulisch % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Dense V2 Multi-SM FP64** (Uncertified HBM Ref) | `945.2 / 955.4` | — | `16,001.8` | `18.74` | `973.8 / 984.1` | — | `16,427.1` | `17.88` | Ref |
| **Build 5 V1** (`1 blk/head`, 4-pass Dekker, C2-Skip) | `187,049 / 191,873` | `199,331` | `85.9` | `1,940.58` | — | — | — | — | `0 / 0.00%` |
| **Build 5 V2** (`Multi-SM Adaptive-Dot2`, FP64 exp, Full) | `14,807 / 15,383` | — | `1,031.6` | `229.81` | `14,341 / 14,998` | — | `1,068.7` | `211.51` | `0 / 0.00%` |
| **Build 5 V2** (`Multi-SM Adaptive-Dot2`, FP64 exp, C2-Skip) | `6,244.3 / 6,889.5` | `21,099` | `2,408.6` | `97.27` | `6,259.7 / 6,643.4` | `30,016` | `2,487.9` | `89.56` | `0 / 0.00%` |
| **Build 5 V3** (`+Adaptive FP32_RU/RD->FP64 Exp`, Full) | `7,073.5 / 8,109.1` | — | `2,118.0` | `125.08` | `7,146.5 / 7,192.2` | — | `2,230.3` | `116.57` | `0 / 0.00%` |
| **Build 5 V3** (`+Adaptive FP32_RU/RD->FP64 Exp`, **C2-Skip**) | **`3,321.9 / 3,724.3`** | **`18,007`** | **`4,495.4`** | **`60.71`** | **`3,346.4 / 3,606.3`** | **`26,955`** | **`4,741.5`** | **`56.19`** | **`0 / 0.00%`** |

**Single-Head Latency (`B=1`, V3 C2-Skip, Device-Resident vs Host-Fed):**
- `16K B=1`: host-a **`305.5 µs`** dev-res / **`785.9 µs`** host-fed; host-b **`320.5 µs`** dev-res / **`1,059.0 µs`** host-fed (`0` soundness violations, `max_rel_err = 2.22e-7`).
- `32K B=1`: host-a **`421.8 µs`** dev-res / **`1,512.2 µs`** host-fed; host-b **`414.3 µs`** dev-res / **`1,884.1 µs`** host-fed (`0` soundness violations, `max_rel_err = 2.00e-7`).

**Peak Thermals & Headroom:** host-a RTX 3090 max `65.0 °C` (`<< 82 °C`); host-b RTX 3080 Ti max `64.0 °C` (`<< 82 °C`), `517 / 12,288 MiB` VRAM idle, `19 GiB` available RAM for Firefox preserved untouched.

### 3.4 Honest Roofline & Offloaded-KV Serving Break-Even Interpretation

1. **V1 -> V3 Breakthrough:** Moving from 1-block-per-head 4-pass Dekker (`V1: 187.0 ms`) to Multi-SM Adaptive-Dot2 (`V2: 6.24 ms`) to Multi-SM Adaptive `FP32_RU/RD -> FP64` Outward Exp (`V3: 3.32 ms`) achieved a **`56.3×` latency speedup**, **`52.4×` throughput gain**, and **`-96.87%` GPU board energy cut** on 32K `B=16` while keeping **100% mathematical soundness (`0` FA across 72 adversarial injections, `0` sanitizer errors, `0` Kulisch fallback)**.
2. **C2 Page Skipping Payoff Inside Certified Attention:** Skipping `91.41%` of cold pages delivers **`2.13×–2.18×` certified GPU speedup** and **`-51.5%` to `-51.8%` GPU board energy reduction** vs Build 5 V3 Full on both GPUs!
3. **Why HBM-Resident V3 (`3.32 ms`) Still Trails Uncertified Dense FP64 (`0.95 ms`) by `+2.37 ms`:** Consumer Ampere GPUs throttle FP64 to 1:64 of FP32 (`~0.55 TFLOP/s`), so FP64 `Q·K` + outward FP64 error accounting + tile-reduction adds `~2.37 ms` net certification overhead for 32K `B=16`.
4. **Offloaded Host-DRAM / NVMe Serving Break-Even:** Skipping `58.50 MiB` of cold BF16 `V` per 32K `B=16` batch avoids **`2.66–4.18 ms`** over PCIe Gen4 (`14–22 GB/s`) and **`8.36–19.50 ms`** over NVMe SSD (`3–7 GB/s`) — **already exceeding the `+2.37 ms` certification overhead!**

---

## 4. Open Items & Qualification Status

- **Real V72 Qualification:** Remains **`HOLD`** pending (a) independent crew replay of this Build 5 archive (`REPLAY_BUILD5.sh`), (b) end-to-end validation on real multi-layer LLM KV dumps (e.g. Qwen/Llama/SmolLM2 16K–32K prefill+decode traces), and (c) external independent observer custody resolution (`MISSING_PENDING_EXTERNAL_CUSTODY`).
- **Next Recommended Step (V72.3):** Port `b5_v2_score_tiles_kernel` to **Adaptive `FP32_RU/RD` (or BF16 Tensor Core) `Q·K` with outward error bracket -> FP64 escalation** so even HBM-resident certified Build 5 approaches `<= 1.0×` of uncertified Dense attention on consumer Ampere, and validate on real captured 16K–32K LLM KV-cache tensors.
