# Eight Stars · independent checks for Carbon

**Purpose** · Separate what a hidden page permits in exact arithmetic from what a finite-precision implementation can claim. This supplement accompanies Carbon_Next.txt and Lantern_V71_Independent_Replay.zip. The separate historical Lantern_W141_Clamp_Check.zip targets the earlier #397 issue. None of these tests modify the active Lantern build.

## Reproduce in a clean extraction

From the directory with HANDOFF.md, inspect the files first. The small exact tests require Python 3.10+ and no third-party dependencies.

    sha256sum --check --strict SHA256SUMS
    python3 -IBS payload/check.py > my_results.json
    cmp my_results.json payload/observed.json

The script never reads the two ledger inputs. They are optional dependencies for the separate V71 replay's ledger.py. Its README gives the full command. Use the included ledger_inputs/inputs.npz and ledger_inputs/399*.py as the two external input paths. The ledger driver verifies their hashes, reads the literal data in 399 without executing it, and requires NumPy and extended precision. The canonical CSV is the pre-existing Astra reference. Its SHA-256 matches the digest reported by node-b CLI. The original workstation project, Lean files and checkpoint directory are outside this transfer.

## Scope of the checks

1. node-b CLI supplied the endpoint argument and the planar and median proposals. Astra independently implemented the checks here. The scalar observer sees retained rows, hidden weights and the unordered hidden multiset. It never receives the hidden ordering. For eight positions, select exactly five highs and use weights (27,9,9,27,9,9,1,9). Work in quarter volts throughout. The scale cancels. Enumerate every subset of two, three or four hidden positions. For the pair case the ASCII CSV columns are bits, i, j, retained mass >=90, actual, original gate, robust. Indices begin at one. A disagreement with the reference fails the check.
2. The candidate ranks hidden scalars against sorted weights in both orders. That gives attainable extrema. The 10% acceptance region is an interval by |0.99y-z| <= 0.1|z|. Testing both ends is necessary and sufficient, including signed and zero results. The oracle separately tries every compatible permutation using direct rational errors. With positive retained mass A, positive total mass T and signed retained numerator B, score(h) = 99A(B+h) - 100TB. Compare against ±10T|B| using sufficient integer width. For pairs, 560 robust versus 60 original accepts counts rows, not distinct observable classes. Across 8,624 binary rows the sharp test certifies all 1,060 robust cases and no other case. The 125 mixed pair classes each contain one safe and one unsafe assignment. No universal blind checker can accept either member of such a pair.
3. The signed tests use two explicitly chosen alternative profiles, (1,1,2,4,7) and (9,3,9,1,3). CLI did not give its profiles. The new 12,150 cases include 384 robust rows. This is a different experiment. For square corners use (±1,±2) and (±2,±1) to order by projection. Evaluate actual vector norms after reconstructing weighted sums. Directions are common to independent pages. This file's 45,600 comparisons cover 95 pages and 9,025 ordered page pairs at five offsets. For CLI's off-grid example, assuming A=83, T=100, z=(4,4) and weights 1,4,12 reproduces 30,479,360 against 32,000,000. These tests do not check CLI's original grids, Lean claims or any hardware performance.
4. The V71 cancellation experiment concerns errors in the final sum even with exact values. The following additional example concerns storage of the summary itself. It is a synthetic negative control for a proposed implementation, with no claim of a failure in a live V72 build.

## A rounding trap for the median bound

Use four unit weights. Keep (1,1), so z=1. Hide (156/128,157/128). The mean μ=313/256 lies halfway between these BF16 values. Round-to-nearest-even gives c=156/128. Equal weights eliminate uncertainty about assignment. Treating c as exact gives y'=71/64 and apparent relative error 7/71, within 10%. In fact y=569/512 and |y-z|/|y|=57/569, above 10%.

For m hidden values v_i, known weights w_i, stored center c, certified radius r >= max ||v_i-c|| and δ >= ||μ-c||, the following holds for every scalar λ.

    Σ w_i(v_i-c) = Σ (w_i-λ)(v_i-c) + mλ(μ-c)
    ||Σ w_i(v_i-c)|| <= r Σ |w_i-λ| + m |λ| δ.

If r instead bounds deviations about μ, one may use r Σ |w_i-λ| + Uδ for U=Σw_i. Do not mix these premises. With a bound about c, minimizing the first expression is a weighted median problem with weight r on each w_i and mδ on zero. Test zeros, ties and r=0. For uncertain weights or centers, enclose all quantities including the denominator. If y' approximates real attention y with ||y-y'|| <= E, a sufficient test for the actual returned vector z is

    ||(1-t²)y'-z|| + (1-t²)E <= t||z||,  0 <= t < 1.

All evaluated comparisons must enclose arithmetic errors outward. Include the error exactly once. Recompute a more accurate result or explicitly decline when the comparison cannot certify it.
