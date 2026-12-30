# Wave 134 (Gate V60) — Certified Zero-Libm AVX2 SIMD INT8/INT4-Key Gate, Ellipsoidal Cauchy-Schwarz Bounds, Bimodal RoPE Frequency-Split Key Sketch & Dual-Baseline CPU Amortization

## 1. Executive Summary & Standing Guardrails

Wave 134 (`Gate V60`) answers the two core open engineering and mathematical questions left by Wave 133 (`Gate V59`):

1. **Can a certified `0-libm` integer/fixed-point AVX2 SIMD `Tier-1` Value-Cold gate close the `11.4x` software `u128` CPU wall-clock gap (`448–455 us` vs `39–40 us` dense attention at `T = 544`) while preserving `100%` bit-exact cross-compiler determinism and `0` bound violations?**
   - **Result**: Replacing Wave 133's scalar `Q4.60` `u128` inner loop with a `0-libm` outward-rounded `Q30` + Zero-128-Bit `Q20` (`int32_t -> int64_t`) fixed-point pipeline and `<immintrin.h>` AVX2 SIMD dot-product kernels (`_mm256_cvtepi8_epi16` + `_mm256_madd_epi16` for `INT8 x INT16`, `_mm256_abs_epi8` + `_mm256_sign_epi8` + `_mm256_maddubs_epi16` for `[-127, +127]` `INT8 x INT8`, and 4-instruction nibble-unpacked 16-level odd mid-riser `INT4 x INT16`) accelerates `k = 0` gate evaluation **`25.0x–28.4x`** (`455.606 -> 18.252 us` on `SmolLM2-135M`; `448.028 -> 15.794 us` on `GPT-2 124M`) and progressive `k <= 4` reopen evaluation **`43.9x–49.8x`** (`3,725.801 -> 74.890 us` on `SmolLM2-135M`; `2,561.656 -> 58.328 us` on `GPT-2 124M`).
   - **Dual-Baseline Honest CPU Wall-Clock Verdict**: Under strict honest accounting (charging every uncertified head the **full `gate + dense` fallback**), `MODE_0` (`15.794 us`, `42.25%` `k = 0` cert) **crosses net CPU wall-clock break-even (`1.0037x`, `37.578 vs 37.719 us`)** against Wave 133's `0-libm` `FP64` dense baseline on `GPT-2 124M`, while `MODE_1` reaches `0.9565x` (`tau_rel = 0.15`) to `0.9903x` (`tau_rel = 0.20`). Against a newly built **hand-vectorized 8-YMM register-resident AVX2 `FP32` dense baseline** (`4.579–5.259 us` at `T = 544`; `48.771 us` at `T = 4,128`), honest net CPU compute ratio is **`0.21x–0.28x`**: even though the pure AVX2 `INT8 x INT16` 512-token dot product takes only ~`56.5 ns`, the certified `Q30` softmax/interval reduction (`15–18 us`) exceeds an L2-cache-resident `FP32` AVX2 scan (`4.6–5.3 us`). Thus `Gate V60` is **not** a single-socket L2-resident `FP32` CPU compute accelerator; its true physical win is **disaggregated / tiered-memory Value-cache skip** (`DRAM / CXL / NVMe / PCIe`, where skipping `22%–59%` of cold Value pages saves `10–100+ us` of interconnect transfer per head).

2. **Can RoPE frequency-splitting compress the `64 B/tok` `INT8` Key Sketch on `SmolLM2-135M` (`rope_theta = 100,000`, `3:1` GQA) without collapsing certification?**
   - **Discovery (The Bimodal U-Shaped Post-RoPE Spectrum)**: Direct measurement of all `32` rotary channel pairs `(m, m + 32)` across `30` layers of `SmolLM2-135M` refutes the naive assumption that low-frequency RoPE channels have small intra-page variance. While `32 * omega_m` shrinks monotonically from `32.0` rad/page (`m = 0`) to `0.00046` rad/page (`m = 31`), post-RoPE intra-page key variance `Var(k_{i,c} | i in p)` is **strongly U-shaped**: high in fast positional pairs `m = 0..7` (`2.30..5.29`), dropping into a mid-frequency **Quiet Valley** at `m = 10..18` (`1.19..1.44`), and **rebounding sharply** in ultra-low-frequency **Semantic Carrier** pairs `m = 22..31` (`2.16..3.70`) due to token-to-token pre-RoPE content variation `W_K h_i` — right where scaled query energy peaks **`12.8x`** higher (`0.63496` at `m = 23` vs `0.04953` at `m = 13`).
   - **Consequence & Solution**: Naive `0`-bit low-frequency RoPE mean-splitting (`MODE_5`, `32 B/tok`) inflates median page logit half-width **`123x`** (`0.09553 -> 11.77024` nats) and drops `SmolLM2-135M` certification to **`0.00%`**. Replacing isotropic `L2` residuals with **Ellipsoidal Diagonal-Preconditioned Cauchy-Schwarz bounds** + absorbed per-channel scales (`MODE_1`, `64 B/tok` = `21.33 B/tok/Q-head`) boosts `SmolLM2-135M` certification from `31.02%` (`V59`) to **`37.76%–38.36%`** (`34.60%–35.04%` cold Value pages skipped) and `GPT-2 124M` to **`61.08%–61.23%`** (`58.60%–58.81%` skipped). Allocating `INT8` to both bimodal peaks `m in {0..7, 24..31}` and **16-level odd mid-riser `INT4`** `{-15, -13, ..., +15}` to the quiet valley `m in {8..23}` (`MODE_2`, `48 B/tok` = **`16.00 B/tok/Q-head`**, `25%` compression) achieves **`28.43%` certification (`25.60%` skipped)** with `25.0%` tighter logit bounds than naive monotone `INT8+INT4` (`MODE_3`, `25.31%`), while **Full 16-Level Mid-Riser `INT4`** (`MODE_4`, `32 B/tok` = **`2.0x` compression**, `10.67 B/tok/Q-head`) retains **`51.56%` certification (`49.21%` skipped) at `T = 544` and `43.23%` (`41.87%` skipped) at `T = 992` on `GPT-2 124M`** (`17.72%` on `SmolLM2-135M`), with **`100.0%` closed-loop Top-1 logit agreement** across all tested modes and **`0` bound violations** across the entire campaign.

### Standing QForge Guardrails Enforced

- `QPU = false`, `clay_proof = 0`, `R64_shm_qv3 = IMMUTABLE`, `H5 = STRICTLY_SEALED`, `H2 / Cert C / V51–V60 = LOG_ONLY_ZERO_AUTHORITY`, `Q16 = EXPERIMENTAL_ONLY`.
- **Zero-`libm` & Zero-Bare-Assert Discipline**: `0` math headers (`<cmath>`, `<math.h>`, `<cfenv>`, `<fenv.h>`, `<cassert>`, `<assert.h>`), `0` undefined `libm` ELF symbols (`nm -u` and `nm -D -u`), `0` direct `DT_NEEDED` `libm.so` entries (`readelf -d` under `-Wl,--as-needed`), and `0` bare `assert` statements across C++ and Python.
- **Three-Tier Compiler & Three-Way Cleanroom Determinism**: Byte-for-byte identical `--selftest` JSON (`sha256 = 6b83f4...` verified inside `380_.json`) across `g++ -std=c++17 -O0`, `g++ -std=c++17 -O1 -fsanitize=address,undefined`, and `g++ -std=c++23 -O3 -march=haswell`, and byte-for-byte identical `380_.json` across `python3 -P -B`, `python3 -P -B -O`, and isolated `/tmp` cleanroom execution.
- **Archive Integrity**: All prior files `100_` through `376_` (including `367_.hpp`, `372_.hpp`, and Canvas-synchronized `376_.md`) remain strictly untouched.

## 2. Deliverable Manifest (`377_` through `381_`)

| Artifact | Role | Size (Bytes) | SHA-256 Digest |
| :--- | :--- | ---: | :--- |
| `377_w134_v60_zero_libm_avx2_simd_int8_key_gate_and_rope_frequency_split_sketch.hpp` | Header-only C++17/C++23 `0-libm` AVX2 SIMD `INT8`/`INT4` gate, `Q30`/`Q20` interval engine, Ellipsoidal CS, 8 `SketchModeV60` modes, 8-YMM AVX2 `FP32` dense baseline, `60/60` NCs | `153,603` | `79f5ff4dfce36b0277a89445b887470160382e379a795fe444e6e4250a85b2c5` |
| `378_w134_v60_avx2_int8_gate_and_rope_split_cli_profiler.cpp` | CLI selftest (`--selftest`), AVX2 vs scalar microbenchmarker (`--microbench`), and binary trace replay profiler (`--eval-v60-trace-bin`) | `36,456` | `409517151edafabe5ac26c3c879f11c5a4b8ca63428da886a0f0cb1d4876b96f` |
| `379_verify_w134_v60_avx2_simd_int8_gate_rope_frequency_split_and_cpu_amortization.py` | Self-contained cleanroom verifier: source/ELF hygiene, 3-tier compilation, exact `Fraction`/`110`-digit `Decimal` proofs, and live binary replay of 6 embedded pretrained `SmolLM2-135M` & `GPT-2 124M` trace fixtures | `2,351,114` | `5224d6cb06b37fc6fb475565cd1a62c175181f2c40ce3512ab6fa2aaf02e9510` |
| `380_carbon_w134_v60_avx2_simd_int8_gate_and_rope_frequency_split_receipt.json` | Deterministic verification & full real-LLM campaign receipt (`-P -B == -P -B -O == /tmp` cleanroom) | `163,110` | `00217de47b2e0476d22453b0ead19d41166f0d331c697ebf487e9ff9649f57fe` |
| `381_START_HERE_WAVE134_V60_AVX2_SIMD_INT8_KEY_GATE_CPU_AMORTIZATION_AND_ROPE_FREQUENCY_SPLIT_REPORT.md` | Engineering, mathematical, and empirical audit report (`0` literal dollar signs, `0` horizontal rules, `0` level-4 headings) | Verified via Drive `cmp -s` | Verified via Drive `cmp -s` |

### Pinned Pretrained Checkpoints Audited

- **`HuggingFaceTB/SmolLM2-135M`** (`commit = 93efa2f097d58c2a74874c7e644dbc9b0cee75a2`): `LlamaForCausalLM`, `30` layers, `hidden_size = 576`, `9` Q / `3` KV heads (`3:1` GQA), `d = 64`, half-split Llama `RoPE` (`rope_theta = 100,000`), `BF16`; `model.safetensors` SHA-256 `80521b40281d6ce74e35c9282c22539e75aa0ac8578892b2a59955ef78d55da1`.
- **`openai-community/gpt2`** (`commit = 607a30d783dfa663caf39e06633721c8d4cfcd7e`): `GPT2LMHeadModel`, `12` layers, `hidden_size = 768`, `12` Q / `12` KV heads (`1:1` MHA), `d = 64`, learned absolute positional embeddings (`n_ctx = 1,024`), `FP32`; `model.safetensors` SHA-256 `248dfc3911869ec493c76e65bf2fcf7f615828b0254c12b473182f0f81d3a707`.

## 3. Mathematical Architecture of Gate V60

### 3.1 Outward-Rounded `Q30` / Zero-128-Bit `Q20` Fixed-Point Arithmetic & AVX2 Hazards Cured

1. **The `_mm256_maddubs_epi16` `-128` Saturation Trap (`NC_W134_01`)**:
   - Intel's `vpmaddubsw` (`_mm256_maddubs_epi16(u8, s8)`) multiplies unsigned bytes by signed bytes and horizontally sums adjacent pairs into signed `int16_t` with **signed saturation**. Using `_mm256_abs_epi8(a)` and `_mm256_sign_epi8(b, a)` maps `a_r * b_r` to `|a_r| * sign(b_r, a_r)`, which fails catastrophically at `-128`: `_mm256_abs_epi8(-128) = 128` (`0x80` unsigned), `_mm256_sign_epi8(-128, -128) = +128 -> -128` (`int8_t` wrap!), and even `(128 * 127) + (128 * 127) = 32,512` while `(-128)*(-128) + (-128)*(-128) = +32,768` saturates to `32,767`, silently corrupting the certified upper/lower logit bounds!
   - **Cure**: All `INT8` quantized coordinates are strictly clamped to `[-127, +127]`, where the maximum adjacent pair sum is `127 * 127 + 127 * 127 = 32,258 <= 32,767` (`0` saturation possible), and `NC_W134_01` fails closed (`ok = false`) if any `-128` byte enters a page sketch.

2. **Absorbed Per-Channel Scale `INT8`-Key x `INT16`-Query AVX2 Kernel (`NC_W134_02`, `NC_W134_03`)**:
   - Quantizing the query `x = Q / sqrt(d)` to `INT8` adds `+0.22` nats of query-quantization slack (`127`-level step), erasing half of the certification gain. Instead, `V60` absorbs each page's per-channel key scale `s_{p,r}` directly into a page-specific `INT16` quantized query `q_{p,r} in [-16384, +16384]` (`128x` finer resolution than `INT8`, adding `< 0.002` nats of outward-bounded query residual `delta_q_hi = step_{x,p} * sum_r |q_k[i,r]|`) and evaluates `sum_r q_k[i,r] * q_{p,r}` via `_mm256_cvtepi8_epi16` + `_mm256_madd_epi16` (`vpmovsxbd/w` + `vpmaddwd`) directly into `int32_t` lanes with zero `int16_t` overflow risk (`127 * 16384 * 2 = 4,161,536 << 2^31 - 1`).
   - For **16-level odd mid-riser `INT4`** (`u in {0..15} -> 2u - 15 in {-15, -13, ..., +13, +15}`, `12.5%` tighter worst-case interval half-width `R / 16` than 15-level symmetric `[-7..+7]`'s `R / 14`), two channels pack per byte (`32 B/tok` for `d = 64`) and unpack in 4 AVX2 instructions (`_mm_and_si128`, `_mm_srli_epi16`, `_mm_slli_epi16`, `_mm_sub_epi8(..., 15)`) before `_mm256_cvtepi8_epi16` + `_mm256_madd_epi16`.
   - Every AVX2 kernel has a structurally identical scalar reference loop; `NC_W134_03` verifies `100%` bitwise equality between AVX2 and scalar execution across all `8` modes, and `--selftest` produces byte-identical JSON across `-O0` (scalar), `-O1 ASan+UBSan` (scalar), and `-O3 -march=haswell` (AVX2).

3. **Zero-128-Bit `Q20` Fast-Leibniz `exp` & Midpoint-Shifted Convex-Hull Diameter Cap (`NC_W134_11`, `NC_W134_12`)**:
   - All gate reductions run in `int64_t` (`Q30`, `1.0 = 2^30`, plus `Q20`, `1.0 = 2^20`, for dyadic `1/256` table + degree-4 Taylor outward `exp_lo_q20` / `exp_hi_q20`), eliminating `unsigned __int128` multiplications on the hot path while `NC_W134_12` proves strict outward enclosure of `Q4.60` `exp`.
   - When `0`-bit ablation modes produce wide logit uncertainties (`z_half > 9` nats), shifting the softmax anchor to `S_anchor_mid = max(S_hot_mid, max_p (z_mid - z_half))` prevents `D_lo` underflow (`D_lo >= 1.0`), and capping `w_hi * sigma_v_p` by the exact **Simplex Convex-Hull Diameter Bound** `max_{k in all} ||v_k - yhat_box||_2` guarantees boundedness even when `w_hi -> 1`.

### 3.2 Ellipsoidal Diagonal-Preconditioned Cauchy-Schwarz & AM-GM Variational Hierarchy

In Wave 133 (`MODE_0`), a single page-wide scale `s_p = max_{i,r} |k_{i,r} - mu_{p,r}| / 127` forced quiet channels to inherit the quantization step of the widest outlier channel, and isotropic `L2` Cauchy-Schwarz paid the cross-term between coarse quiet-channel residuals and hot semantic query channels.

In `Gate V60` (`MODE_1`–`MODE_4`), each page `p` stores per-channel half-step upper bounds `e_{p,r} > 0` (`|Delta k_{i,r}| <= e_{p,r}`) and the single preconditioned page ellipsoid radius:

`Gamma_p = max_{i in p} sqrt( sum_{r=0}^{d-1} (Delta k_{i,r} / e_{p,r})^2 ) <= sqrt(d)`

At query time, for any scaled query `x = Q / sqrt(d)`, `Gate V60` computes the tightest certified enclosure across the per-channel `L1` box bound, the preconditioned Ellipsoidal Cauchy-Schwarz bound, and (for split modes) the Orthogonal Subspace Cauchy-Schwarz bound:

`|Delta k_i . x| <= min( sum_r e_{p,r} |x_r|,  Gamma_p * sqrt( sum_r (e_{p,r} * x_r)^2 ),  R_{p,H} ||x_H||_2 + R_{p,L} ||x_L||_2 )`

Verified in `379_.py` / `380_.json` using exact `fractions.Fraction` and `110`-digit `decimal.Decimal` arithmetic on a 4-channel bimodal RoPE witness (`Delta k = [1/128, -1/256, 3/4, -1/2]`, `e = [1/128, 1/128, 3/4, 3/4]`, `x = [3/2, -1/2, 1/32, 1/64]`):
- True inner-product error: **`0.02929688`** nats
- Orthogonal Subspace CS (`inf_{alpha > 0}` AM-GM variational floor): **`0.04530387`** nats
- `Gate V60` single-radius Ellipsoidal/Box bound: **`0.04755279`** nats (**`29.98x` tighter** than Isotropic `L2` CS!)
- Monolithic Isotropic `L2` Cauchy-Schwarz: **`1.42563412`** nats

## 4. Empirical Discovery: The Bimodal U-Shaped Post-RoPE Key-Variance & Query-Energy Spectrum

Across all `30` layers and `3` KV heads of `SmolLM2-135M` (`T = 544`, `16` cold pages of `32` tokens, `rope_theta = 100,000`), measuring post-RoPE intra-page key variance `Var(k_{i,c} | i in p)` and mean scaled query energy `E[x_{m,0}^2 + x_{m,1}^2]` across all `32` rotary pairs `m in {0..31}` reveals three distinct physical regimes:

| Rotary Pair `m` | Channels `(m, m+32)` | `omega_m` (rad/tok) | 32-Token Page Phase `32*omega_m` (rad) | Mean Intra-Page Key Var | Mean Scaled Query Energy | Physical Regime |
| ---: | :--- | ---: | ---: | ---: | ---: | :--- |
| `0` | `(0, 32)` | `1.0000000` | `32.00000` | `5.2861` | `0.07086` | Fast Positional Mixing (`> 5` cycles/page) |
| `3` | `(3, 35)` | `0.3398208` | `10.87427` | `3.5929` | `0.05564` | Fast Positional Mixing |
| `7` | `(7, 39)` | `0.0805842` | `2.57870` | `2.3029` | `0.04436` | Upper Positional Shoulder |
| `11` | `(11, 43)` | `0.0191095` | `0.61150` | `1.1953` | `0.05743` | **Mid-Frequency Quiet Valley** (`INT4` sweet spot) |
| `12` | `(12, 44)` | `0.0133352` | `0.42673` | `1.1880` | `0.05272` | **Global Variance Minimum** |
| `15` | `(15, 47)` | `0.0045316` | `0.14501` | `1.3074` | `0.05118` | **Mid-Frequency Quiet Valley** |
| `18` | `(18, 50)` | `0.0015399` | `0.04928` | `1.4355` | `0.05259` | Upper Quiet Valley |
| `22` | `(22, 54)` | `0.0003652` | `0.01169` | `2.1625` | `0.16911` | Semantic Carrier Onset |
| `23` | `(23, 55)` | `0.0002548` | `0.00815` | `2.4491` | **`0.63496`** | **Peak Query-Energy Semantic Carrier (`12.8x` valley)** |
| `24` | `(24, 56)` | `0.0001778` | `0.00569` | `2.8454` | **`0.50768`** | **High-Energy Semantic Carrier** |
| `29` | `(29, 61)` | `0.0000294` | `0.00094` | `3.7027` | `0.19483` | **Ultra-Low-Freq Semantic Peak** |
| `30` | `(30, 62)` | `0.0000205` | `0.00066` | **`3.7047`** | `0.21458` | **Ultra-Low-Freq Semantic Peak** |
| `31` | `(31, 63)` | `0.0000143` | `0.00046` | `3.4402` | `0.29137` | **DC-Limit Content Matching** |

**Why Naive `0`-Bit Low-Frequency RoPE Dropping Fails**: A 32-token page only freezes the *rotary angle* `m_pos * omega_m` on pairs `m >= 22` (`32 * omega_m <= 0.012` rad); it does **not** freeze the pre-RoPE key vector `k_i^{pre} = W_K h_i`, because `32` consecutive tokens are `32` distinct words/subwords! Trained GQA transformers deliberately concentrate content-matching semantic variance and massive query norm (`||x_m||_2^2 = 0.508..0.635`) in those rotationally invariant low-frequency pairs `m = 23..31` so long-range semantic matching is not scrambled by phase rotation. Dropping `m = 16..31` to a `0`-bit page mean (`MODE_5`) hits the exact worst-case inner product between `Var ~ 3.7` unquantized key residuals and `||x||^2 ~ 0.635` query spikes, exploding median page logit uncertainty from `0.09553` nats to `11.77024` nats (`0.00%` certified).

## 5. Sketch Compression & RoPE Frequency-Split Sweep (`T = 544`, `tau_rel = 0.15`, `0` Bound Violations)

### 5.1 `SmolLM2-135M` (`30` Layers, `3:1` GQA, `3,240` Head-Steps per Mode, `16` Cold Pages)

| Sketch Mode | KV Tag (`B/tok`) | GQA Tag (`B/tok/Q-head`) | Median `z_half` (nats) | `k = 0` Cert % | `k <= 1` Cert % | `k <= 2` Cert % | `k <= 4` Cert % | Cold Value Pages Skipped (`k <= 4`) | `k = 0` Gate (`us`) | Bound Violations |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `V59` Software `Q4.60` Uniform `INT8` (Ref) | `64` | `21.33` | `~0.18` | `11.87%` | `17.50%` | `22.52%` | `31.02%` | `28.23%` | `455.606` | `0` |
| `MODE_0` `V60` AVX2 Uniform `INT8` | `64` | `21.33` | `0.17689` | `14.60%` | `20.86%` | `26.42%` | `36.20%` | `32.95%` | **`17.651`** | `0` |
| **`MODE_1` `V60` Per-Channel Ellipsoid `INT8`** | **`64`** | **`21.33`** | **`0.09553`** | **`16.27%`** | **`22.62%`** | **`28.33%`** | **`38.36%`** | **`35.04%`** | **`18.792`** | **`0`** |
| **`MODE_2` Bimodal RoPE `INT8 + INT4`** | **`48`** | **`16.00`** | **`0.53922`** | **`10.03%`** | **`15.06%`** | **`19.69%`** | **`28.43%`** | **`25.60%`** | **`22.629`** | **`0`** |
| `MODE_3` Naive High-Freq RoPE `INT8 + INT4` | `48` | `16.00` | `0.71855` | `9.38%` | `14.17%` | `17.65%` | `25.31%` | `22.88%` | `22.698` | `0` |
| **`MODE_4` Full 16-Level Mid-Riser `INT4`** | **`32`** | **`10.67`** | **`1.17870`** | **`4.51%`** | **`8.15%`** | **`11.57%`** | **`17.72%`** | **`15.73%`** | **`22.834`** | **`0`** |
| `MODE_7` Per-Page Variance Top-`48` `INT8 + 0b` | `48` | `16.00` | `3.38454` | `0.77%` | `1.51%` | `2.22%` | `3.95%` | `3.43%` | `30.061` | `0` |
| `MODE_6` Bimodal Top-`48` `INT8 + 0b` | `48` | `16.00` | `3.36610` | `0.40%` | `0.77%` | `1.27%` | `3.15%` | `2.65%` | `24.199` | `0` |
| `MODE_5` Naive High-Freq Top-`48` `INT8 + 0b` | `48` | `16.00` | `6.75942` | `0.09%` | `0.34%` | `0.46%` | `1.36%` | `1.12%` | `26.281` | `0` |
| `MODE_5` Naive High-Freq Top-`32` `INT8 + 0b` | `32` | `10.67` | `11.77024` | `0.00%` | `0.00%` | `0.00%` | `0.00%` | `0.00%` | `26.075` | `0` |
| `MODE_7` `0`-Bit Mean Only (`Tier-0` Limit) | `0` | `0.00` | `18.32891` | `0.00%` | `0.00%` | `0.00%` | `0.00%` | `0.00%` | `26.804` | `0` |

### 5.2 `GPT-2 124M` (`12` Layers, `1:1` MHA, `1,728` Head-Steps per Mode, `16` Cold Pages)

| Sketch Mode | KV Tag (`B/tok`) | Median `z_half` (nats) | `k = 0` Cert % | `k <= 1` Cert % | `k <= 2` Cert % | `k <= 4` Cert % | Cold Value Pages Skipped (`k <= 4`) | `k = 0` Gate (`us`) | Speedup vs `FP64` Ref | Bound Violations |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `V59` Software `Q4.60` Uniform `INT8` (Ref) | `64` | `~0.11` | `38.31%` | `45.34%` | `50.69%` | `57.06%` | `54.68%` | `448.028` | `0.08x` | `0` |
| **`MODE_0` `V60` AVX2 Uniform `INT8`** | **`64`** | **`0.10541`** | **`42.25%`** | **`49.36%`** | **`54.51%`** | **`60.42%`** | **`58.04%`** | **`15.794`** | **`1.0037x` (Amortizes!)** | **`0`** |
| **`MODE_1` `V60` Per-Channel Ellipsoid `INT8`** | **`64`** | **`0.07858`** | **`43.17%`** | **`49.71%`** | **`55.21%`** | **`61.23%`** | **`58.81%`** | **`17.226`** | **`0.9742x`** | **`0`** |
| **`MODE_4` Full 16-Level Mid-Riser `INT4`** | **`32`** | **`0.94656`** | **`31.13%`** | **`40.39%`** | **`47.22%`** | **`51.56%`** | **`49.21%`** | **`21.336`** | **`0.8156x`** | **`0`** |
| `MODE_7` Per-Page Variance Top-`48` `INT8 + 0b` | `48` | `2.72557` | `5.50%` | `14.00%` | `25.64%` | `37.79%` | `33.10%` | `29.307` | `0.5924x` | `0` |
| `MODE_7` Per-Page Variance Top-`32` `INT8 + 0b` | `32` | `5.68118` | `0.69%` | `1.04%` | `2.43%` | `7.81%` | `6.46%` | `26.978` | `0.5908x` | `0` |
| `MODE_7` `0`-Bit Mean Only (`Tier-0` Limit) | `0` | `13.98387` | `0.00%` | `0.00%` | `0.00%` | `0.17%` | `0.13%` | `22.938` | `0.6314x` | `0` |

## 6. Long-Context Scaling (`T = 544 -> 4,128`), `tau_rel` Sweep & Dual-Baseline CPU Wall-Clock Amortization

### 6.1 Context-Length Scaling up to `T = 4,128` (`128` Cold Pages, `tau_rel = 0.15`)

| Model & Context (`Pages`) | Mode (`Tag`) | `k = 0` Cert % | `k <= 4` Cert % | Cold Value Pages Skipped (`k <= 4`) | `k = 0` Gate (`us`) | `k <= 4` Prog Gate (`us`) | Dense `0-libm` `FP64` (`us`) | Dense 8-YMM AVX2 `FP32` (`us`) | Honest Net Ratio vs `FP64` / `FP32` (`k = 0`) | Bound Violations |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `SmolLM2` `T = 544` (`16p`) | `MODE_1` (`64B`) | `16.37%` | `37.76%` | `34.60%` | `18.252` | `74.890` | `37.368` | `4.579` | `0.7549x` / `0.2074x` | `0` |
| `SmolLM2` `T = 1,056` (`32p`) | `MODE_1` (`64B`) | `14.63%` | `32.50%` | `31.27%` | `37.405` | `151.845` | `75.808` | `10.522` | `0.7423x` / `0.2268x` | `0` |
| `SmolLM2` `T = 1,056` (`32p`) | `MODE_2` (`48B`) | `8.52%` | `23.15%` | `22.10%` | `41.597` | `181.651` | `74.844` | `10.445` | `0.6800x` / `0.2042x` | `0` |
| `SmolLM2` `T = 2,080` (`64p`) | `MODE_1` (`64B`) | `14.17%` | `31.39%` | `30.72%` | `67.089` | `272.372` | `139.745` | `17.810` | `0.7472x` / `0.2162x` | `0` |
| `SmolLM2` `T = 2,080` (`64p`) | `MODE_2` (`48B`) | `7.22%` | `21.67%` | `21.13%` | `75.559` | `328.822` | `140.412` | `19.862` | `0.6822x` / `0.2113x` | `0` |
| **`SmolLM2` `T = 4,128` (`128p`)** | **`MODE_1` (`64B`)** | **`10.83%`** | **`22.31%`** | **`22.08%`** | **`132.505`** | **`558.264`** | **`278.250`** | **`48.771`** | **`0.7311x` / `0.2771x`** | **`0`** |
| `SmolLM2` `T = 4,128` (`128p`) | `MODE_2` (`48B`) | `5.65%` | `15.28%` | `15.12%` | `150.410` | `662.659` | `280.255` | `49.649` | `0.6756x` / `0.2517x` | `0` |
| `SmolLM2` `T = 4,128` (`128p`) | `MODE_4` (`32B`) | `2.69%` | `8.52%` | `8.40%` | `153.456` | `711.639` | `280.000` | `49.008` | `0.6574x` / `0.2436x` | `0` |
| `GPT-2` `T = 544` (`16p`) | `MODE_1` (`64B`) | `42.74%` | `61.08%` | `58.60%` | `18.411` | `58.328` | `38.933` | `5.259` | `0.9565x` / `0.2455x` | `0` |
| **`GPT-2` `T = 992` (`30p`)** | **`MODE_1` (`64B`)** | **`34.90%`** | **`54.51%`** | **`53.21%`** | **`31.090`** | **`107.690`** | **`69.331`** | **`9.455`** | **`0.9095x` / `0.2539x`** | **`0`** |
| **`GPT-2` `T = 992` (`30p`)** | **`MODE_4` (`32B`)** | **`25.35%`** | **`43.23%`** | **`41.87%`** | **`35.316`** | **`138.341`** | **`69.102`** | **`8.603`** | **`0.7952x` / `0.2061x`** | **`0`** |

- **`tau_rel` Sensitivity (`T = 544`, `MODE_1` `64 B/tok`, `8` steps x `3` prompts)**:
  - `SmolLM2-135M` (`6,480` head-steps/tau): `tau = 0.10 -> 12.11% (k=0) / 31.05% (k<=4, 28.34% skip)`; `tau = 0.15 -> 16.37% / 37.76% (34.60% skip)`; `tau = 0.20 -> 19.51% / 43.40% (39.83% skip)` (`0` violations).
  - `GPT-2 124M` (`3,456` head-steps/tau): `tau = 0.10 -> 38.60% (k=0) / 56.48% (k<=4, 54.20% skip)`; `tau = 0.15 -> 42.74% / 61.08% (58.60% skip)`; `tau = 0.20 -> 45.86% / 64.81% (62.11% skip, 0.9903x vs FP64)` (`0` violations).
- **Worst-Case Skewed-Prior `BF16` Reserve Check (`NC_W134_16`)**: Enforcing conservative worst-case adversarial `BF16` rounding reserves (`2 * tanh(eta_bf16 / 2)` + value reserve in `Q30`) passes with `0` violations (`8.39%` `GPT-2`, `0.31%` `SmolLM2` at `tau = 0.15`), confirming that storing `BF16` KV directly as the ground-truth attention cache (zero reserve against stored `BF16`) is the practical deployment contract.

## 7. Closed-Loop All-Layer Logit Fidelity (`tau_rel = 0.15`, `12` Decode Positions Across `3` Domains)

Replacing every certified head's output across all `30` layers of `SmolLM2-135M` (`49,152`-token vocab) and all `12` layers of `GPT-2 124M` (`50,257`-token vocab) in closed-loop forward propagation:

| Model (`All Layers`) | Gate V60 Policy (`k <= 4`) | Tag (`B/tok`) | Certified Heads % | Unread Cold Value Pages Skipped % | Top-1 Next-Token Agreement | Top-5 Overlap | Mean Full-Vocab KL (nats) | Median KL (nats) |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `SmolLM2-135M` (`30L`) | `MODE_1` Per-Channel `INT8` | `64` (`21.33`/Q) | `38.27%` | `34.97%` | **`100.0%` (`12/12`)** | `96.67%` | `0.000285` | `0.000017` |
| `SmolLM2-135M` (`30L`) | `MODE_2` Bimodal RoPE `INT8+INT4` | `48` (`16.00`/Q) | `28.43%` | `25.59%` | **`100.0%` (`12/12`)** | `98.33%` | `0.000098` | `0.000005` |
| `SmolLM2-135M` (`30L`) | `MODE_4` Mid-Riser `INT4` (`2x` comp) | `32` (`10.67`/Q) | `17.69%` | `15.71%` | **`100.0%` (`12/12`)** | `98.33%` | `0.000005` | `0.000001` |
| `GPT-2 124M` (`12L`) | `MODE_1` Per-Channel `INT8` | `64` | `61.23%` | `58.80%` | **`100.0%` (`12/12`)** | `98.33%` | `0.000034` | `0.000003` |
| `GPT-2 124M` (`12L`) | `MODE_4` Mid-Riser `INT4` (`2x` comp) | `32` | `51.50%` | `49.13%` | **`100.0%` (`12/12`)** | **`100.0%`** | `0.000027` | `0.000001` |

## 8. 60/60 Fail-Closed Negative Controls (`24` V58 + `20` W133 + `16` W134)

All `16` new Wave 134 negative controls fail closed identically across `-O0`, `-O1 ASan+UBSan`, and `-O3 -march=haswell`:

1. `NC_W134_01_Avx2MaddubsNeg128SaturationTrapRejected`: Rejects `-128` (`0x80`) `INT8` bytes that trigger `vpmaddubsw` `int16_t` `+32,768 -> 32,767` saturation.
2. `NC_W134_02_OmittedQueryQuantResidualTrapCaught`: Proves omitting `delta_q_hi` violates soundness on adversarial quantized queries while `V60` encloses `100%`.
3. `NC_W134_03_Avx2VsScalarBitwiseEquivalenceAcrossAllModes`: Bitwise equality of AVX2 and scalar reference evaluation across all `8` `SketchModeV60` modes.
4. `NC_W134_04_Non16AlignedSimdStrideRejected`: Rejects `d` not divisible by `16` or `d > 64` for AVX2 `INT8`/`INT4` kernels.
5. `NC_W134_05_RopeRotaryPairStraddlingSplitRejected`: Rejects half-split RoPE masks that assign `(m, m + d/2)` to inconsistent rotary pair partitions.
6. `NC_W134_06_SubspaceMaskOverlapOrChannelLossRejected`: Rejects overlapping `(mask_int8 & mask_int4) != 0` or incomplete channel partitions.
7. `NC_W134_07_EllipsoidalZeroVarianceChannelSafe`: Verifies `0` divide-by-zero on identically constant channels via `kMinSafeScaleQ30 >= 1`.
8. `NC_W134_08_EllipsoidalStrictlyTighterThanMonolithicIsotropicL2`: Proves strict tightness gain on bimodal `INT8 + INT4` residual distributions.
9. `NC_W134_09_InvalidPackedInt4ChannelBlockSizeRejected`: Rejects odd `INT4` channel counts that cannot pack cleanly into nibble pairs.
10. `NC_W134_10_Q30CoordinateOverflowOrNanRejected`: Rejects `NaN`, `Inf`, or `|coord| > 512.0` overflow before `Q30` conversion.
11. `NC_W134_11_Q30IsqrtExactBoundaryPostconditions`: Exhaustively checks `lo^2 <= x*2^30 <= hi^2` and `hi - lo <= 1` on boundary `Q30` values.
12. `NC_W134_12_Q30FastLeibnizExpEnclosesCertifiedQ60`: Verifies `Q20` dyadic-table outward `exp` strictly encloses `V58` `Q4.60` `exp`.
13. `NC_W134_13_ProgressiveReopenRestoresExactColdTokensNotInt4Sketch`: Verifies reopened pages inject exact cold `(K_i, V_i)` tokens rather than quantized `INT4` sketches.
14. `NC_W134_14_GqaStaleSketchEpochTagRejected`: Rejects GQA query evaluations against mismatched KV-head sketch epochs after streaming page seal.
15. `NC_W134_15_HonestCpuAmortizationChargesUncertifiedFullFallback`: Rejects optimistic speedup calculators that omit gate cost on uncertified fallback heads.
16. `NC_W134_16_StoredBf16QuantizationReserveEnforcedInQ30`: Verifies outward `Q30` `2 * tanh(eta/2)` skewed-prior reserve encloses adversarial `BF16` drift.

## 9. Next Architectural Horizon (Wave 135)

Because `Gate V60` proves that certified Value-Cold `INT8`/`INT4` key sketches skip `22%–59%` of cold Value pages with `100%` Top-1 fidelity (`KL < 0.0003` nats) while an L2-resident 8-YMM AVX2 `FP32` CPU scan takes only `4.6–5.3 us` at `T = 544`, the high-leverage Wave 135 move is **Tiered-Memory / PCIe-Disaggregated Value Offload & Multi-Token Batched / CUDA Warp-Specialized `INT8`/`INT4` Gate Execution**, where resident HBM/L2 holds only hot `(Sink + Recent)` KV plus compact `32–48 B/tok` `INT4` / Bimodal `INT8+INT4` cold Key tags (`4.0x–5.3x` smaller than `FP16`/`BF16` cold KV!) and cold Value pages remain in host DRAM/CXL/PCIe unless a progressive reopen (`k <= 4`) or fallback demands them.
