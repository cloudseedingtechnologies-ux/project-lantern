# Lantern · independent crew review

**Real V72 HOLD** · 407 quarantined · #426 paused · exact tolerance 1/10

This offline review separates Carbon’s 3,708 synthetic requests from Cobalt’s 626 captured heads per GPU and the v2.3 moment experiment. No native program, archived code or Lean kernel was run. No challenge labels were used.

## Carbon • 413 and 1r2

Each log has 618 fixtures, 570 distinct stored inputs, three formats and two fallback settings. Four logs gave 14,832 request records. Counts below are per policy. The two corrected policies delivered identical native vector bytes and weight digests on identical keys.

| Log | Accurate | Wrong | Refused or held |
|---|---:|---:|---:|
| Frozen default | 1,548 | 864 | 1,296 |
| Frozen extra quarantine | 1,260 | 864 | 1,584 |
| Corrected default | 2,748 | 0 | 960 |
| Corrected extra quarantine | 2,748 | 0 | 960 |

* All 864 wrong answers were zero against nonzero truth. Their request keys equal the Desktop historical reporting misses. The ordered Desktop raw-line digest commitment is `4a98fcf5a0e414e2011b67faa83ce6aec541700e303ceb392915e5930c77e01b`. Carbon’s log bytes differ. This overlap gives no count of native V72.3 failures.
* The corrected default preserved accuracy on all 1,548 earlier good answers, recovered 984 refusals and corrected 216 of the 864. The remaining 648 became necessary refusals.
* **Accuracy and weight validity diverge.** I matched all 264 center/radius words by digest on every frozen fast transcript. Of 2,124 such requests, 2,088 contain a zero upper weight for a strictly positive exponential. These include 1,224 accurate answers and all 864 wrong ones. The other 36 pass weight containment. The 288 older default non-fast admissions had their answer accuracy checked separately. No full reconstruction of their internal proof is claimed.
* The corrected outputs passed all 2,748 vector, pre-error, output displacement and robust-ball tests. Reconstructed lower/upper digests match on all 2,748, enclosing 362,736 token weights. Only 15 distinct weight hashes occur. Bind the input, format, fallback, route, vector and budget to each proof in a separate request receipt.
* All 960 refusals are forced by the requested formats. Each target has only one nonzero coordinate. Its allowed magnitude interval contains no integer multiple of the smallest positive format unit. For 936 this interval lies strictly between 0 and 1 unit. For 24 FP64 calls it lies strictly between 3 and 4 units. In particular, **#73 and #74** have magnitude strictly between 3.405 and 3.406 units. Correct the “below 0.9” description in #425. Returned FP64 values on #64 and #90 are normal even though small weights occur.

### Independent methods

The checker binds fixture, query and wire byte hashes to each log key, then reads BF16 directly from stored records. It does not independently decode the wire codec. It uses exact dyadic dot products. For each gap in [0, 65536], it brackets exp(−gap/65536) between alternating Taylor sums 255 and 256, then applies 16 outward squarings on a 1536-fraction-bit grid. This retains a positive upper endpoint even for deep tails. By comparison, #423 sets exp(−gap) to zero past 10,000 before converting decimal approximations to fractions.

For all 64 coordinates the check bounds both sides of 100‖N−Dz‖² ≤ ‖N‖² with integers. A verdict requires a separating inequality. The corrected gate also checks ‖99h−100z‖ + 99E ≤ 10‖z‖ using a sign guard before squaring. Recorded budget components are summed, the nominal error is checked directly and the output charge is compared with the actual displacement. Individual causes of each component remain unaudited. Legacy transcript constants in `old_fast` are empirical witnesses for this packet only. Every witness must match the archived digest before use. Corrected transcripts are regenerated via directed binary64 interval sums and ratios.

## Cobalt • what the real-head records establish

The two GPUs agree on file labels, shapes and per-file tier counts. The archives lack original per-head delivery words. V72.4 GPU stages account for 136 + 471 heads per board. In `gpu_v72_4/lantern_v72_4_gpu.cu` lines 2220–2236, both successful fast CPU delivery and complete refusal can increment Tier 2. The digest omits the vector and that distinction. The reporting path at 1991–2003, 2205–2213 and 2230–2234 still squares in binary64, switches to absolute error on a zero norm and adds slack. Those checks cannot independently establish exact relative accuracy.

| Captured file family | T | Layer | V72.3 Tier 2 | V72.4 Tier 2 |
|---|---:|---:|---:|---:|
| Qwen needle | 32,772 | 00 | 1 | 1 |
| Qwen prose | 16,388 | 00 | 0 | 1 |
| SmolLM needle | 4,100 | 00 | 3 | 2 |
| SmolLM needle | 4,100 | 07 | 4 | 4 |
| SmolLM needle | 8,196 | 00 | 2 | 2 |
| SmolLM needle | 8,196 | 07 | 5 | 9 |
| **Unresolved per machine** | | | **15** | **19** |
| **Possible deliveries** | | | **611–626** | **607–626** |

These counts cannot identify the individual heads. Preserve the original status as unresolved unless original records surface. For each new capture save machine, input digest, layer, query and KV group, format, initial decision and page mask, CPU attempts, final outcome, both vectors, full budget and proof binding. A later capture needs a distinct version.

### Page coverage on common denominators

V72.4 makes one additional 128-token page hot. Including it in the comparison gives 47,531/64,992 head-pages skipped (73.13%) and 4,940/10,656 physical KV pages skipped by GPU masks (46.36%). V72.3 had 44,535 and 4,311 respectively (68.52% and 40.46%). Published V72.4 cold-only denominators drop to 64,366 and 10,538. These counts reconstruct integers from rounded file percentages.

**Even with unknown fallback identities there is a lower bound on the gain in a specific model.** In each file let S be the GPU-mask-skipped physical page count, P the cold pages per KV group, K the group count, g the query heads per group and T the Tier 2 count. Both versions read the entire group's K and V for CPU fallback. Tier 3 is zero. Between ceil(T/g) and min(T,K) groups see a fallback. The number still untouched by the GPU active mask and CPU fallback together lies in

    [max(0, S − P min(T,K)), min(S, P(K − ceil(T/g)))].

Summing the intervals gives **3,796–4,215** for V72.3 and **4,266–4,761** for V72.4, out of 10,656. The lower gain is **51 physical pages** in this model, conditional on the published masks, counts and file shapes. It excludes setup, shadow reads, reference scans and transport. It gives no direct measurement of bytes saved.

### Timing and offload

| FastDense / V72.4, ratio of summed per-file medians | Jaguarshark | Cthulu |
|---|---:|---:|
| Seven Qwen 32K files | 1.606× | 1.267× |
| All 44 files, equal file weights | 0.977× | 0.739× |
| Files faster than FastDense | 7 | 6 |

HBM timing replicates each file’s sequence across the batch. It excludes sealing and CPU fallback. The 32K board-energy estimates multiply both timings by one interleaved average power, so their percent gains effectively measure time. The cited 4.08× NVMe result is a staging proxy. Lines 2432–2466 allow buffered fallback, ignore read lengths, read into `dst` and transfer pre-existing pinned K/V buffers. A disk-to-answer test must consume the checked read buffers and include all fallback costs.

The CPU moment ablation reported only 0.01% physical skip with full covariance. Test v2.3 separately on comparable wide-logit inputs before predicting real-head savings.

## Mathematical checks and a tighter bound

I independently enumerated mean-slice vertices using the grid literals from #423. All 4,410 fixed-weight outward bounds and flags passed, including 203 strict cases. All 875 interval bounds passed, with 870 pivot enclosures and five conservative fallbacks. Files #427 and #431 have 40 theorem/print pairs each. Their kernel status remains pending. Cobalt’s four public Lean statements cover conditional algebra. In `LanternV724Soundness.lean` the fourth theorem’s prose reverses the actual hypothesis S² ≤ 4(x²+R²). The prose permits x=t=R=Bp=Bm=K=0, S=1, which violates the conclusion.

**Sharpen Carbon’s trapezoid.** For within-group offsets δᵢ with |δᵢ| ≤ hᵢ, let H=Σhᵢ, s=Σδᵢ and c be the h-weighted centroid. For H=0 the drift vanishes. Otherwise put bᵢ=‖vᵢ−c‖, R=Σhᵢbᵢ and tᵢ=hᵢ−sign(s)δᵢ, choosing either sign at zero. Centering cancels Σhᵢ(vᵢ−c), so drift is bounded by

    min(R, max Σ tᵢbᵢ over 0 ≤ tᵢ ≤ 2hᵢ, Σtᵢ = H−|s|).

Fill capacities 2hᵢ in descending bᵢ order. Any mass on a smaller score can move to a larger score with spare capacity. This is piecewise linear and at most Carbon’s min(R, (H−|s|) max bᵢ). For unit h and scalar centered values (3,−2,−2,1) with s=3/2, it improves 7.5 to 7. Evaluate endpoints and all piecewise kinks, including intersections with R. This is a separate proposal with no added v2.3 recovery credit.

Two implementation limits remain. A common exact dyadic scale for (1, 2⁻¹⁰⁷⁴) needs at least 1,075 magnitude bits. Fixed U512 thus needs range checks or outward rounding. Four fixed Walsh projections can miss all variance for keys ±u in their orthogonal complement with query u. A positive lower variance bound requires additional evidence.

## Reproduce

Use the original [Carbon](private-source-omitted), [Cobalt](private-source-omitted) and [Desktop](private-source-omitted) ZIPs in that order. The standard-library script checks their pinned hashes and manifests. The unified Carbon package contains 18 separately indexed source and receipt files. Its earlier separately listed ZIP is absent. The prior Cobalt archive and stored inputs come from Desktop’s nested evidence.

```bash
python3 -IBS check_crew.py carbon.zip cobalt.zip desktop.zip > replay.json
cmp replay.json facts.json
```

The JSON records the numerical checks. Source-level interpretations and the proposed tighter bound are documented here. Hash agreement establishes byte identity only. External observer custody remains unresolved.
