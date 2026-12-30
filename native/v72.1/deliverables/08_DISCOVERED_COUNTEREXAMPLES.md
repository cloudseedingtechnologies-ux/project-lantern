# 08 · All Discovered Counterexamples, Failures, and Honest Self-Corrections

Every counterexample below is preserved with its exact inputs, root cause, and reproducible verifier artifact.

## 1. Carbon W142 (`407` / `408`) Post-Seal Arithmetic Failures (Independently Reproduced)
*Status: Carbon's W142 Tier 1B Q112 (`407`) remains **strictly quarantined outside trusted V72.1 certification**.*
1. **Fast-Path `kUnderflowTail` Underflow-to-Zero (`407:876`):**
   - `bits_to_f64_v68(1ULL << 52U) * 1.0e-308` multiplies $2^{-1022} \approx 2.225 \times 10^{-308}$ by `1e-308`, underflowing to **exact `0.0`**!
   - Reproducer (`phase2_w142_audit/carbon_w142_postseal_replay.json`): `T=544, P=4, sink=4, H=1, Q[0]=1, K[1,0]=-752, V[1,0]=2^120` (all other entries `0`). Exact output is normal binary64 **`+6.300126342168944e-294`**. Unmodified Carbon `408` returns **`ok=true, status=0, z0=0.0`** with all 5 reported budgets `0.0`!
2. **Router-Reachable `gap = 65536 - 2^-113` Wrong Sign (`T=544` & `T=132`):**
   - Reproducer: `Q=[1, 2^-50], K[1]=[-65536, 2^-63], V[0,0]=1, V[1,0]=-1, V[2,0]=-1, V[3,0]=2^-60`. Exact output is **`+1.5973512670136346e-21`** (`T=544`) / **`+6.615291532331068e-21`** (`T=132`). Unmodified Carbon `408` accepts **`z0 = -0.0009208103130755065`** (`T=544`) and **`z0 = -0.003816793893129771`** (`T=132`), Tier 1B `status = 2`!
3. **Prior Cobalt Checkpoint `000002` `407` Catches (Still Active):** `T = 65,537` uniform `K=0` denominator wrap (`z0 = 65537` vs `1` / `z0 = 1` vs `1/65537`, surviving Astra's divider-only patch) and `T = 2` `gap_q112_hi` inverted interval (`rad_q = 0`).

## 2. NEW Self-Audit Catch on Cobalt's OWN Unmodified V72 Engine!
- **Active-Sink Underflow Tail Bypass (`phase2_w142_audit/cobalt_v72_on_astra_witnesses.txt`):**
  - Testing Astra's three witnesses directly on **Cobalt's unmodified V72 (`lantern_v72_io.hpp`)**:
    - `four_entry_T32804` (`K[1,0]=-2^-40, V=[1,-1]`): **PASS** (`z0 = +2.772508e-17` vs exact `+2.772512e-17`, `0` wrong accepts).
    - `gap_65536_T544` (`gap = 65536 - 2^-113`): **PASS** (`z0 = +1.597351e-21 == exact`, `0` wrong accepts).
    - **`underflow_752_T544` (`K[1,0]=-752, V[1,0]=2^120`):** **WRONG ACCEPTANCE (`ok=1, z0=0.0` vs exact `+6.300126e-294`) on BOTH `HotK` and `HotShadow`!**
  - **Root cause in Cobalt's unmodified V72:** Although Cobalt's `exp_hi_v72` has a nonzero floor `kExpNeg708HiV72 = 3.32e-308` on *omitted* Shadow4 pages, `K[1]` lies in the *active hot sink*, where active softmax flushes `exp(-752)` to `0` AND `E_V_norm_hi == 0` triggers the `!any_omitted && E_V_norm_hi == 0` fast bypass (`lantern_v72_core.hpp:674`), certifying `z = 0`!
  - **Required V72.1 Feature E Fix:** Delete the `!any_omitted && E_V == 0` bypass (already planned) **AND** charge `kExpNeg708HiV72 * ||V_i||_hi` for every active token whose shifted logit is `<= -708`! Add `underflow_752_T544` permanently to Feature E's Falsification Criterion 4!

## 3. Honest Self-Correction of Checkpoint `000002` `Q/8` Double-Scaling Bug
- In Checkpoint `000002`, `audit_joint_centroid_and_credit.py` divided `verify_v71`'s already-pre-scaled `Q` by `8` (`qh = Q0[h] / 8.0`), flattening softmax logits `8×`, artificially raising Shadow4 `median(L/U)` from **`0.079` -> `0.728`**, and reporting `-57.07%` aggregate omitted debt reduction on `real_archived_176pages`.
- Corrected on **true pre-scaled `Q`**: Shadow4 `median(L/U)` is **`0.079`** (`real_archived_176pages`, `-2.80%` total debt / `-3.88%` radius debt, `0` skipped pages) and **`0.137`** (`32K_LC_Realistic`, `-13.49%` total debt / `-17.21%` radius debt, `2.38%` skipped pages), while Exact-K (`L/U = 1.0`) achieves `-23.50%` total debt / `-30.02%` radius debt (`6.31%` skipped pages on 32K Realistic) and up to `-59.54%` total debt on 32K Flat!

## 4. Feature C2 Mathematical Counterexamples & Sharpness Witnesses (Exact Rational Verified)
1. **Unpadded Zero-Mean Centroid-Drift Failure (`w_i = 1/128`, `V_i - c = 0.75 e_0`):** Unpadded C2 ($\delta = 0$) returns **`0 < 0.75`** (unsound!); padded $B(a) = r \sum \max(u_i - a, a - l_i) + N|a|\delta$ returns **`0.75`** (exact!).
2. **Single-Spike Regress of Raw `M3` (`[0,...,0,1]`, $\delta = 0, N = 128$):** Raw $B(a_{\mathrm{mean}}) = \mathbf{127/64 = 1.984375} \times B_{\mathrm{opt}}$, whereas `M0 = B(0) = 1 = B_opt` — proving `min(B(0), B(a_mean))` is mandatory.
3. **High-Drift Sharpness (`[0,...,0,1]`, $L = 256 r, N = 128$):** Exact $B(a_{\mathrm{mean}}) / B_{\mathrm{opt}} = \mathbf{383/192 = 1.99479...}$ (analytically proving Astra's exact observed maximum!).
4. **Positive-Background Spike Counterexample to `min(M0, M3)` (`127` tokens at `1`, `1` token at `129`, $\delta = 0$):** $B_{\mathrm{opt}} = 128$, $B(0) = 256$, $B(a_{\mathrm{mean}}) = 254$, so even `min(M0, M3)` loses by **`127/64 = 1.984×`**, whereas `M4d_RegMed4` and `M2` achieve **`1.000×` (`128`)**!
5. **High-Drift Suboptimality of Unweighted `M1` (`delta = 0.5 r`, `40` low + `88` high tokens):** Unweighted `M1` (`k=64`) returns `1.800` (equal to `M0`), whereas weighted `M2` (`k*=32`) strictly improves to **`1.736`**.
