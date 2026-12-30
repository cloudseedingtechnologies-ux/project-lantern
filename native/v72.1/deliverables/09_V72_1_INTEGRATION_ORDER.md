# 09 · Recommended V72.1 Integration Order (Decision-Gated)

*Real V72 qualification remains **`HOLD`** and Carbon W142 Tier 1B Q112 (`407`) remains **`QUARANTINED`** until every stage below passes independent verification.*

## Stage 1 — Mandatory Soundness Closure (`Feature E` First, Before Any New Speed Optimization!)
1. Delete `!any_omitted && E_V_norm_hi == 0` bypass (`lantern_v72_core.hpp:674`) and V71's `B_hi == 0` bypass.
2. Add active-token underflow tail charge `kExpNeg708HiV72 * ||V_i||_hi` for active logits `<= -708` (closes our newly caught Cobalt V72 `underflow_752_T544` failure!).
3. Cast candidate to delivered byte format before certification and replace heuristic `delta_fp64` with Astra's active-only budget $E_A = D_{\mathrm{active}}\tanh(w/4) + \eta + \rho$ + explicit `{CERTIFIED_PASS, FALLBACK_DENSE_CERTIFIED, INCONCLUSIVE_HOLD, FAIL_CLOSED}` status enum.
4. **Hard Gate:** Pass ALL four regression suites (`-O0 == -O3` byte-exact, `0` false accepts):
   - 544-token cancelling-`V` suite (`24/24` orders at `2^0` and `2^-67`),
   - 180-check constant-value & large-`T` suite (`544..65,537`),
   - All 20 C2 correctness & centroid-drift checks + `underflow_752_T544` + `four_entry_T32804` + `gap_65536_T544`,
   - Astra's 60 synthetic heads.
5. **Carbon W142 Quarantine:** Keep `407` Tier 1B out of Feature E until Carbon repairs divider wrap, `sum_lo/sum_hi` `U128` wrap, `gap_q112_hi` wrap + inverted interval, AND `407:876` `kUnderflowTail == 0.0`, and independently clears all regressions.

## Stage 2 — Latency-Dominant Cold-KV Transport (`Feature A` + `Feature B`)
- Ship **One-Shot Predicted K-Promotion Batching (`Feature A`)** and **Pre-Promotion Flat-Attention Detection (`Feature B`)** as the primary attack on `32K Cold-KV` `p99 <= 5 ms`. (Note: C2 saves `1.25%–6.31%` of promoted pages on 32K, which is a clean secondary multiplier, NOT a substitute for eliminating 8–10 sequential NVMe promotion round trips!)

## Stage 3 — Deploy `Feature C2 / M5b` Matched to Execution Residency (Hardware-Aware!)
1. **If Shadow4 / Omitted-Page Gate Runs on GPU (Device-Resident — Recommended Long-Term Architecture):**
   - Store Shadow4 `[l_i, u_i]` directly in **outward `FP32_RU` (`1 KiB/page`)** with automatic fail-closed fallback to `F64_M2b_Ballot32` on nonfinite/overflow (`> 1e35`).
   - Run **`F32_M3_Pure`** as the zero-cost default (`+0.00%–0.19%` over `M0`, `866 GB/s` HBM2e wall!), OR **`F32_M4d_RegMed4` / `F32_M2a_Bitonic`** (`+2–3 µs` at `B=1`, `+0.16–0.20 µs/head` at `B=64`) on `16K+` spiky/realistic and Hot-K/Cold-V workloads where median pivots skip **`1.5×–2.2×` more pages** than `M3`!
   - Wrap with **`M5_HybridCertSkip`** (avoiding `95%–99%` of sorts with `0` false negatives!) and auto-bypass C2 when `P <= 4` or `L_p / U_p < 0.05`.
   - **Bonus Metadata Win:** Because BF16 centroid rounding (`delta_bf16`) lost **`0` skipped pages** across every single tested real and 32K suite, V72.2 can safely compress stored `c_V` from `512 B` (FP64) to `128 B` (BF16) + `4 B` (`delta_bf16_hi`), **saving `380 B/page` (`74%` of centroid RAM)** with zero certification loss!
2. **If Shadow4 Runs on Host CPU (Current V72 CPU Architecture):**
   - **Do NOT transfer `[l_i, u_i]` over PCIe to GPU for `M3`!** Run our verified **`CPU AVX2 FE_UPWARD` `M3_Pure`** directly on host (`8.4 µs` at `B=1` on i9-14900K, `5.5×` faster than PCIe GPU E2E!).
   - Reserve GPU offload on CPU-fed hosts strictly for batched exact `M2` (`B >= 1` on Gen4 `node-b`, `B >= 16` on Gen3 `node-a`).

## Stage 4 — Orthogonal Geometric Composition (`Feature D` + Tighter Keys)
- Compose C2 (intra-page zero-mean residual tightening) with Phase 4's Stage-2 `Feature D` (`split_opt` inter-page center cancellation).
- Investigate **6-bit/8-bit Shadow keys** for V72.2: lifting Shadow4 `L/U` from `0.137` toward `0.6–0.9` directly removes the $H_0$ interval-width floor and unlocks the full `Exact-K` (`30%–78%` radius reduction, `5%–6.3%` page skip) regime even in Cold-KV!
