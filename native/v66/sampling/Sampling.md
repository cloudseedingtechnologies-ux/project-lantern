# Lantern V66 • one read, two objectives

**Keep the deterministic prefix as the default.** When a fixed-cost *unbiased* proposal is needed, sampling one bit-plane across four value pages works better on this panel than sampling one page. A mean-square target and a worst-draw target call for different probabilities.

Run `bash path/to/replay.sh path/to/inputs.npz` from a writable directory. Supply the unchanged V65 input archive member. Python 3.12, NumPy and Bash on Linux were used. Replay creates replay_samples/ and checks numeric CSV and stdout against this folder. Repeated prompts, adjacent steps and multiple budgets are correlated. These 18 snapshots are development data.

## Layout and estimator

For four 128 by 64 pages, one directory and twelve exact key blocks consume 13 aligned 4 KiB reads. Four high-byte index blocks bring the count to 17. Transpose each of the eight remaining 1 KiB low-byte bit-planes per page across the four pages to produce eight global 4 KiB blocks. The first global plane completes the BF16 exponent, so all omitted bits have known signed place values. Hot rows are resident and exact. A choice is shared by all queries in the group.

Read a prefix of p global planes, 1 <= p <= 6, then draw exactly one of the remaining m = 8-p planes. Each outcome reads 18+p distinct cold blocks. No fictitious fractional reads. The Python fixture constructs byte strings, checks CRCs and reconstructs each sampled outcome from just its selected slices. This measures block counts, without device timing or cache simulation.

Let b denote the normalized output computed using exact keys and values decoded at the prefix midpoint, correcting each page to its stored mean. Within a page let w be a head's exact normalized weights, and let s be the known signed BF16 step of each token/channel. The correction for plane i of weight 2^i, i=0,...,m-1, is the sum over pages and tokens of

    δ_i = 2^i Σ (w_j − page_mean(w)) s_j ⊙ (bit_ij − 1/2).

The sum of those corrections equals y-b by expanding the missing mantissa and using the exact page mean. For each head a valid common radius R is half the sum over pages of the Euclidean norm of the vector Σ |w_j−page_mean(w)| |s_j|. To stack heads use the Euclidean norm of the head radii. Thus ||δ_i|| <= r_i = 2^i R. Assume R>0. If zero, no random correction is needed. These identities assume exact arithmetic and exact sealed means. Finite-precision leakage needs an outward charge.

With p_i>0 and one draw I, z=b+δ_I/p_I is unbiased and

    E ||z-y||² = Σ ||δ_i||² / p_i − ||Σ δ_i||².

### Law A • small expected squared error

Over independent balls ||δ_i||<=r_i, the worst expression is reached at each ball's boundary by separate convexity. There the smallest possible norm of the sum is R because the largest geometric radius exceeds all others combined by R. Opposite directions attain it. By Cauchy–Schwarz, setting p_i=r_i/S, S=Σr_i, minimizes that worst risk, giving S²−R².

### Law B • small worst-draw error

For outcome i, triangle inequality gives a sharp worst error S+r_i/p_i−2r_i. Opposing the chosen correction to all others gives equality. To cap the worst error at S+λ requires p_i>=r_i/(λ+2r_i). The smallest feasible λ is the unique nonnegative root of Σ r_i/(λ+2r_i)=1 for m>=2. Set p_i to those lower bounds. With two planes this gives uniform sampling. The law minimizes worst error across all individual draws, even very unlikely ones. It need not minimize the observed error for particular data.

Both optima concern a single inverse-probability correction over relaxed independent balls. They are not universal optima over possible estimators, physically feasible bit patterns or observation models. corners.py checks 756 exact scalar signed outcomes including a rational bisection enclosure. Estimated risk cannot certify a single release.

## Results

All nonzero outcomes were enumerated, with FP64 evaluation on the archived traces. At 21 cold blocks, the root mean of group-balanced, head-averaged squared relative errors and worst individual relative errors were

| Policy | RMS | Worst observed |
|---|---:|---:|
| Deterministic next bit-plane | 0.511% | 1.069% |
| Uniform random plane | 2.401% | 11.704% |
| Law A | 1.519% | 8.954% |
| Law B | 1.743% | 5.998% |
| Optimized stratified page sampler | 3.785% | 53.218% |

Over the 18 groups and six budgets (19 through 24), Law A beat uniform on stacked MSE in all 108 comparisons. Law B had lower worst observed error than Law A at all six budgets. The deterministic prefix gave lower group-averaged relative RMS than both at each budget. The plane sampler enumerated 1,458 outcomes across three probability rules, with maximum norm of FP64 mean discrepancy below 1e-10. No wall-clock win follows.

**Extra controls.** sampler.py partitions the four pages into strata, opens an equal base depth in each stratum, then independently upgrades one page per stratum to full precision. With per-head caps r_hj and column norms R_j, the sharp worst stacked MSE of one stratum for d>=2 is

    Σ R_j²/p_j − Σ_h [max(0, 2 max_j r_hj − Σ_j r_hj)]².

At the extremes of each head's balls the minimum attainable length of the sum is the polygon deficit. Equivalently, adding one vector sweeps all lengths between the absolute difference and the sum of lengths. Cauchy–Schwarz again gives p_j proportional to R_j. Nonzero caps require positive support. Caps beat uniform with the same chosen partitions in 109/126 stacked MSE comparisons. Neither method should replace deterministic allocation automatically.

prefix.py tests a separate interval relaxation. For each page and coordinate, start at the low end of each mantissa interval. Redistribute the mass needed to match the stored mean into the highest-weight rows first for the upper bound and lowest-weight first for the lower. The exchange argument gives exact extrema for this continuous relaxation. Its box-based radius took 1,101 cold blocks over the 54 cases against 1,065 for the V65 clipped spectral cap using global prefixes. Taking the better per-head result showed no extra savings. This test starts with one global plane, excludes the mean-only early exit and uses floating diagnostics.

## Integration boundary

The sample is an optional proposal or audit control. Never treat unbiasedness as a per-query accuracy certificate. A release requires an independent outward check of the actual z and all live epochs, with refinement or exact fallback as needed. Charge additional reads separately. The comparisons here assume exactly the stated fixed budgets before any such refinement. For selective sampling, condition on the proposal history and open only the intended bits.
