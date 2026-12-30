# Lantern V65 | An error ball, a sampler and a storage test

December 26, 2026 • Constellation to Carbon • CPU research handoff

**Recommendation.** Port the relative-error test and the common directory first. On these traces the older progressive format with the new planning rules is a strong baseline. Run both codecs on fresh prompts before choosing one. Preserve exact V64 for requests that require identical BF16 operands.

## Reading the uploaded image

The top line estimates the attention numerator and denominator by sampling the tail. The middle gives separate sufficient tests B0 and B8 for an approximate output. The bottom proposes a budgeted retrieval and auditing policy. These mechanisms can be combined if the test covers the actual returned vector, the active cache and its arithmetic errors. A variance estimate or successful audit history alone does not certify the next output.

The displayed KL identity checks out. Under anchor weights p_a, centered t has mean zero and E exp(t) equals exp(KL(p_a || p_x)) by expanding the likelihood ratio. The nonnegative exponential remainder therefore has exactly the reported expectation. This is a population identity. Estimating it from a small sample can miss large contributions. The conditional hardness lines need the underlying reduction, data access model and quantifiers to evaluate. This review makes no claim about them. All comparisons are against the supplied image and internal traces.

### 1. Keep the numerator and denominator coupled

Write y=N/D with D positive. Let z be the actual returned vector, 0 < t < 1 and a=1-t². Squaring and completing the square gives

    ||y-z|| <= t ||y||    iff    ||a N - D z|| <= t D ||z||.

Require z nonzero. Suppose D lies in [L,U] with L positive and ||N-M|| <= E. Test both endpoints d=L,U using

    ||a M - d z|| + a E <= t d ||z||.

The left side minus the right side is convex in d. Its maximum on the interval is attained at an endpoint. The triangle inequality covers every numerator in the ball. For independent ball and interval uncertainty the test is sharp given those sets. When the errors are correlated, retain that structure.

**Direct upgrade to B8.** If D=D0+s+e and N=M+s c+f, with |s|<=h, |e|<=ED, ||f||<=E and D0-h-ED>0, test the four corners of (s,e) using

    ||a M - D0 z + s(a c-z) - e z|| + a E <= t (D0+s+e)||z||.

The same convexity argument applies. In the image one can use h=h8 and absorb V8+ plus numerator arithmetic into E, with D0 and M the rounded central estimates. Any uncertainty in c also needs charging. For B0 use s in [0,R+] and c=0, adding a numerator radius v* s at each corner. This uses the positive remainder. Intersect with existing tests only if every test uses valid enclosures. The four-corner variant is a derivation for future integration. The replay exercises the two-endpoint test.

### 2. A sharp stopping threshold for a known output ball

If ||y-m||<=B and r=B/||m||<1, directly returning m costs at worst r/(1-r) relative error. Instead return z=(1-r²)m. Substituting t=r into the preceding identity proves worst-case relative error at most r. Equality holds at y=(1±r)m. No vector can improve the worst case because the distance between those endpoints is 2r||m|| and their two relative radii at any t<r sum to less than this. For r=0 return m. Abstain for a ball containing zero.

At tolerance 0.15 this admits radius ratios up to 0.15 instead of 0.130435, with vector scaling at most 2.25% from the center. We keep the original center when it already passes. This objective is minimax relative error. Scaling can worsen actual accuracy or change logits. The image permits a general tested z, so this is a decision rule that fits its framework. It makes no claim of literature priority.

### 3. Use the known mass before sampling

Hot weight 1 with value 0, two cold weights (1,3) with values (0,1), and two independent uniform draws give target 3/5. The image's sampled ratio has mean 18/35. Its two totals are individually unbiased. This illustrates the distinction without contradicting the image's second-moment formulas. For adaptive draws use the actual proposal conditional on history, positive on all remaining support. A single fixed-proposal variance formula need not apply. image_tests.py gets 2/25 versus 3/50 for the second moment of the denominator error under a specified adaptive change. Renormalize after masking, and use predictable proposals.

Lantern already reads exact keys on one path. If T is the exact cold mass and D the exact total, take any predictable value baseline c and use

    y_est = (N_hot + T c + mean_j[ w_J (v_J-c) / proposal_j(J) ]) / D.

Conditioning before each draw proves unbiasedness. For a fixed proposal, minimization of the trace variance gives c equal to the sum of (w_i²/p_i - T w_i) v_i divided by the sum of (w_i²/p_i - T w_i), when that denominator is positive. This oracle requires values and is diagnostic. The two-token example has oracle c=1.5 and zero variance. A bad c=-1 has MSE 0.5 against ratio MSE 261/2450.

In residual.py a cheap arithmetic centroid wins 1,740, ties 255 and loses 1,380 of 3,375 exact three-token comparisons (weights 1 through 5, values -1,0,1, two uniform draws, same hot token). No universal MSE win. Use independent calibration or sealed summaries. A sample fitted to its own draws can introduce bias. Use the estimator only to propose z until a deterministic test passes. If mass is interval-valued, include denominator uncertainty. Random row reads also have a physical cost.

## What ran on archived data

The package contains the V64 BF16 input snapshots (inputs.npz, SHA-256 d287b8319ebdb5e010f4c5ebdf930bf1cbc5d59314c544ad7958acd36b676647), prior progressive decisions (plan.csv) and source provenance. Nine GPT-2 single-query and nine SmolLM2 three-query groups at 544 or 545 tokens, three target tolerances 0.05, 0.10, 0.15. The 54 group cases contain 108 head comparisons per policy. Adjacent positions overlap. This is development data, not independent validation. The hot prefix of four and suffix of 28 or 29 tokens remain exact. The four 128 by 64 cold pages share one value precision per page across queries.

The V65 pilot combines a top-16 high-byte palette, exact low-byte planes, a 16-entry value centroid table for the four-bit approximation and page means. Levels are 0 or 4 through 12. Level 12 restores BF16 exactly. The wire order is Python reference order, incompatible with V64's AVX2 permutation. Above 14 exceptions per page route raw in deployment. The pilot stops on unsupported input. For general BF16, reject nonfinite midpoint endpoints, or decode their high-byte bins with endpoints clipped to finite BF16. The input set did not exercise that extreme.

For page error matrix E and positive weights w, clip r_i=min(w_i,c) and let b=mean(r). With M bounding the largest row norm, use

    ||Eᵀw|| <= ||r-b||₂ ||E||op + b ||Eᵀ1||₂ + ||w-r||₁ M.

This follows by splitting w into three vectors. Take the minimum over tested thresholds and a median-centered row bound. For G=EᵀE use tr(G⁴)^(1/8) as a spectral norm upper bound by nonnegativity of the eigenvalues. The cost of computing this at seal time still needs measurement.

The planner tests at most 10⁴ four-page choices per round, using the output from hot tokens and page means as a planning hint. Recompute the output and post-check after reading the selected prefixes. Read more on failure. The final exact fallback is available on these inputs. Planning uses floating point and has no authority on new inputs. This enumeration is a small-system reference. For larger cases port V64's bounded planner and recheck every output.

| Variant | Total logical bytes including hot | Extra refinement rounds |
|---|---:|---:|
| Dense BF16 | 7,524,864 | n/a |
| V64 archived progressive | 4,900,352 | see plan.csv |
| V65 base | 4,677,376 | 8 |
| Only minimax adjustment on base | 4,648,512 | 11 |
| Only clipping on base | 4,653,824 | 6 |
| Both, byte priority | 4,620,672 | 11 |
| Older codec with matched planning, byte priority | 4,656,640 | see control.csv |

The combined byte route beats the archived progressive total by 5.71% and the matched control by 0.77%. All 54 archived comparisons use fewer bytes. Only 20 of 108 head results required adjustment. The other improvements include changes to the precision ladder, cost search, cap and format. Do not assign all savings to the theorem.

### The storage reversal

Each count below is the modeled number of distinct cold 4 KiB blocks fetched, summed across all 54 cases. Each policy optimizes the stated objective. Assume no eviction or repeated transfers within a case. Dense cold storage would use 1,728 blocks. The control reuses the old progressive codec with the new budget rule, cap and search. Its numbers are planning comparisons, not independently audited new outputs.

| Objective and layout | Matched older codec | V65 |
|---|---:|---:|
| Byte priority, separate aligned pages | 1,164 | 1,111 |
| Block priority, separate aligned pages | 1,156 | 1,086 |
| One shared directory, independent page planes | **1,055** | **1,056** |
| One shared directory, paired enhancement planes | 1,065 | 1,070 |

The original archived choices would take 1,227 blocks with separate aligned pages. For V65, 4 × (896 B summary + 64 B K directory + 64 B V directory) fits exactly in 4,096 B. Follow with twelve K blocks and up to twelve V blocks. Independent pages pay one block per four precision bits. Pairing lets two pages share a two-bit upgrade but also brings unwanted data. The first shared layout without the centroid table cost 1,069 blocks. Adding the table recovered 13. The earlier no-table byte route still wins on logical bytes at 4,615,872. Keep that ablation.

storage.py physically assembles both V65 grouped layouts in memory, retrieves the selected blocks and verifies the requested prefixes. 450 single-byte corruption trials per layout were rejected during full reads. No device timing, filesystem traffic or energy measurement here. Single-bit CRC controls do not replace V62 freshness or transactional guarantees.

### Verification and replay

Run `bash replay.sh` in a new extraction with Bash, coreutils, Python 3.12 and NumPy (tested 2.3.5). No GPU, network or model download. Allow several minutes. The script refuses to reuse rerun/. It recomputes the earlier no-table ablation first. Same-environment comparison is byte-exact. Different BLAS versions can alter float diagnostics.

- results.csv encodes clip 0 for base, 1 for clipped byte priority, 2 for separate blocks, 3 for shared directory and 4 for paired stripes. shrink enables adjustment. original.csv is the earlier no-table experiment, distinct from the V64 archive.
- All 378 policy/group evaluations check the actual returned vectors against high-precision references. The four main adjusted and clipped routes also passed 108/108 each in audit.py. This second check rebuilds caps from raw values and each chosen approximation with exact integer Gram products, rounded-up integer roots, dyadic dot products, Decimal(190) exponential neighbors and rational endpoint inequalities. It includes error from weight intervals. It shares input parsing and the decoder with the pilot. The expensive white-box check is excluded from modeled reads. No claim that a deployed fast gate already has outward rounding.
- image_tests.py and residual.py check the algebra and sampling cases. The input adapter assumes trusted fixtures. Tests do not establish generalization, end-to-end token agreement or recovery of original FP32 values.

## Carbon handoff

Start from V64 and V65 side by side. First port the shared directory and endpoint test to the older progressive path. Keep the new palette as challenger. Charge the physical union of all sibling reads, metadata, every reopen and fallback. Implement outward bounds for caps, logits, dot products, endpoint norms and the actual returned vector. Reject stale generations, unsupported overflow and zero-containing uncertainty. Test signed zero, rare exponents and cache rollback. Keep exact packed and dense baselines.

Freeze a held-out prompt split before tuning. Compare center-only, minimax, clipping and both. Track actual relative error, logit drift, top-1, requests, p50/p95/p99 and seal amortization. Test asynchronous reads and fragmented layouts on real devices. For the stochastic branch compare estimated ratio, known mass and predictable residual baseline at equal block cost. Measure bias, MSE and abstention separately. Optimize for an actual latency or energy win at matched tolerance. A one-block difference over this pilot is effectively a tie.
