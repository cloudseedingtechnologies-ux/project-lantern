# Two linear passes over page summaries

This is a sufficient Euclidean screen for exact or outward-enclosed summaries. It recovers all 532 missed cases in the two-page test. With more pages it can hold safe outputs. Keep the old test and use **either** valid certificate to pass an output. The screen consumes O(PD) arithmetic and O(D) extra words for P pages in D coordinates, counting a fixed number of pivots. It rereads summaries. These are operation counts, with no timing claim.

## Inputs

For positive total mass and the supplied page balls use the unnormalized test
‖Σ mᵢxᵢ‖ ≤ Σ mᵢ(−tᵢ), where xᵢ=(1−τ²)cᵢ−z, tᵢ=(1−τ²)rᵢ−τ‖z‖, z denotes the delivered vector, and 0 ≤ τ < 1. Include active terms, all errors and a common mass scale. The norm minus its allowance is convex in the masses, so testing vertices suffices. The **squared** difference need not be convex.

Write each mass as midpoint plus sign times halfwidth. Collect midpoint contributions (including fixed groups) into (C,b), and halfwidth contributions into (vᵢ,hᵢ), multiplying xᵢ and −tᵢ respectively. At vertices, for εᵢ=±1,

    X = C + Σ εᵢ vᵢ
    H = b + Σ εᵢ hᵢ.

First require b ≥ Σ |hᵢ|. Otherwise squaring can falsely accept a negative allowance. Certify every vertex if ‖X‖²−H² ≤ 0.

## Bound and proof

Optionally choose a single pivot p. The example chooses the largest ‖vᵢ‖²+hᵢ². For each pivot sign σ, set Y=C+σvₚ and k=b+σhₚ. Without a pivot take Y=C and k=b. All following sums run over remaining rows only.

    W = Σ εᵢ vᵢ,     T = Σ εᵢ hᵢ,
    Rⱼ = Σ |vᵢⱼ|,    a = Σ |hᵢ|,    g = max(0, 2 maxᵢ |hᵢ| − a).

Take max of an empty set of magnitudes as zero. For any scalar α,

    ‖Y+W‖² − (k+T)² =
      ‖Y‖² − k² + 2 Σ εᵢ (Y·vᵢ − (k+α)hᵢ) + ‖W‖² + α² − (T−α)².

Coordinate intervals imply ‖W‖² ≤ Σ Rⱼ². At vertices |T| ≥ g by reverse triangle, so use g² as a lower bound on (T−α)² at α=0 and zero otherwise. An upper bound follows by taking absolute values of the linear coefficients. The code tries α=0 and ±a, using the smallest valid upper bound for each pivot sign. **All sides must pass**. This is a finite inequality proof under the input hypotheses, independent of empirical tests. Even the zero shift alone is exact with at most one varying row left, since ‖W‖² and T² then equal their bounds and the sign can maximize the sole linear term. One pivot therefore suffices for exactness with at most two nonzero widths in any dimension.

The implementation takes Python integers in a common exact scale. It does not construct the enclosure from a model. For production, outward evaluations must cover midpoint formation, products, norms, signs and the gate comparison. In particular g must be **lower** bounded before subtraction, and a computed α must be used consistently. An outward enclosure of the actual pivot row must include its full effect. A verified orthonormal frame may reduce the coordinate box. Approximate rotations need their own error bounds.

## Exact synthetic results

Run `python3 -IBS stream.py | cmp - stream.json` in this directory. Inputs are self-contained. For the ordered 65,610 configurations, the active mass A ranges over 1, 2, 4, 8, 16 with residual −1 along the first axis and allowance 10 per unit mass. Each omitted page has residual k ∈ {0, ±8, ±16, ±32, ±64} and allowance 10−j with j ∈ {0,4,12}, mass in [L,1] with 2L ∈ {0,1,2}. The first page is on the active axis and the second is either there or on an orthogonal axis. Two axes encode exact orthonormal coordinates in 64D. Inputs are multiplied by four for midpoint arithmetic. The direct oracle instead works in endpoint masses at twice scale. The old q* test uses each page's positive and negative axial support values.

| Geometry | Old q* | No pivot | Old OR no pivot | One pivot | Endpoint oracle |
|---|---:|---:|---:|---:|---:|
| Same axis | 20,518 | 20,428 | 20,518 | 20,518 | 20,518 |
| Orthogonal | 19,514 | 20,040 | 20,040 | 20,046 | 20,046 |

No pivot recovers 526 of 532 but loses 90 old collinear passes on its own. One pivot recovers all 532. The test raises on any false pass or one-pivot disagreement with the oracle. No workload frequency follows from this grid.

**Larger dimensions.** In 64D use active residual −A e₀ and budget 10A. Place n pages equally across at most 63 other axes, c copies on each occupied axis, with k=16, j=10 and L=0. All masses at one simultaneously maximize the squared norm, so safety is exactly 99 A² ≥ 256 n c. At each of ten counts from 3 through 1,008, both screens pass the smallest safe integer A and hold A−1. The old q* test holds both. This is a designed favorable case using known orthonormal coordinates.

**Limitation.** Four halfwidth vectors 2eᵢ with C=0, b=4, h=0 are certified. Rotating them into the four length-2 rows of a Hadamard matrix leaves every true norm at 4 but the one-pivot box now holds. Dense coordinates can erase the gains. Thus these synthetic results do not establish recall or speed on Lantern traces.
