# Project Lantern · When can attention stop reading?

project lead & the Constellation Crew · 27 December 2026 · Mathematical companion to the supplied sparse-attention sheet

## Suggested reply

Your B₈ formula keeps the same tail mass in the residual. We carried that dependence through the relative-error test as well. In a two-coordinate example the original bound gives 10.43%, while the exact worst case for the same output is 9.95%. If we can choose a new BF16 output, we get 9.17%. The attached sheets show the four checks and the worked example. I’d be curious how often this changes a read decision on your traces.

## Scope

The illustrated cover and three typeset sheets are an extension of the B₀ and B₈ part of the original figure. Keep the original sampling, support, audit, snapshot, complexity and accounting assumptions separate. No claim of authorship of the original, novelty, measured speedup or production qualification is made. Both displayed percentages on the cover are rounded. The second is the exact worst relative error rounded for display, so use 1/√101 for decisions. This example alone says nothing about coverage across other heads.

## The four checks

Let y=N/D be exact dense attention on the same stored inputs and support as the reader, after a common scaling of the positive weights. All vector norms are Euclidean. Let z denote the final delivered vector, including every cast or shrink. For 0<t<1 put a=1−t². Expanding both sides gives

    ‖aN−Dz‖² − t²D²‖z‖² = a (‖N−Dz‖² − t²‖N‖²).

Since D>0 and a>0, either side being nonpositive is equivalent to ‖y−z‖≤t‖y‖. Multiplying the norm inequality by 100 at t=1/10 yields the first sheet. A zero return needs a separate exact-zero proof. A target of zero can only pass with an exact zero return.

Write N=m(s)+f and D=D̄+s+e. Require the whole domain to have positive D, affine m and affine nonnegative r, with ‖f‖≤r(s) and |e|≤E_D. Here s denotes a mass perturbation, distinct from any common logit shift on the original sheet. For fixed s and e the maximum left-hand norm is ‖99m(s)−100Dz‖+99r(s). This follows by taking f aligned with the residual, or any direction when the residual is zero. Subtract 10D‖z‖. The resulting function is convex in (s,e). Each point of the rectangle is a convex combination of its corners. Checking all four corners is necessary and sufficient for that whole enclosing family. If the physical data obey further restrictions, the test remains sufficient and can decline useful results. No independence in a probabilistic sense is required.

For B₀ the omitted nonnegative remainder mass s is at most R⁺. Bounding the norm of every associated value by v_* gives at most s v_* extra numerator uncertainty. For B₈ the remaining mass is centered and the same s multiplies c_v in the numerator. V₈⁺ covers residual value spread. Keep E and E_D in numerator and mass units respectively. A separate normalized output bound E_out ≥ ‖z−y‖ gives the familiar sufficient test 11 E_out ≤ ‖z‖ by the reverse triangle inequality. Do not mix those units.

## Reproduce the example

Use a retained mass of 9/10 with mean value (5/9,4/9). The tail has mass 1/10+s and value (0,1). This mass stays positive on the specified interval. With exact arithmetic, h₈=1/11 and E=E_D=V₈⁺=0. Then N̄=(1/2,1/2) and D̄=1. At fixed z=N̄/D̄ the original B₈ ratio is 1/(11−√2). It bounds the residual and the normalizing norm separately. In the linked expression, the error squared is s²/((1+s)²+s²). Its derivative has sign s on the interval. The maximum occurs at −1/11 and equals 1/101. This difference is in what can be certified. The output itself is unchanged.

All possible y lie on the straight segment between y₋ and y₊. For any t<1, the acceptable set of y for fixed z is a ball centered on z/(1−t²), with radius t‖z‖/(1−t²). Thus a bound below one at both endpoints holds over the segment. Conversely, balls in z of radii t b₋ and t b₊ around those endpoints can intersect only if t≥‖y₋−y₊‖/(b₋+b₊). At equality they touch at z_* on sheet 2. This proves the real minimax value 11/(6√101+5√145). The segment argument suffices for all pairs competitive with this example’s rounded return, even if other pairs have errors above one.

At y₋ the admissible radius is √202/200, less than 3/40. Both coordinates must therefore lie in [3/8,5/8]. The positive BF16 grid here consists of k/512 for k=192,…,255 and k/256 for k=128,…,160. Allow all coordinate pairs, with no extra normalization. The script enumerates all 97² pairs using exact fractions and compares the largest squared endpoint errors. The unique minimizer (129/256,127/256) is also the nearest-even BF16 rounding of z_* in this example. Rounding the real minimizer need not work in general. Recheck the returned vector.

## Implementation cautions

The last sheet offers a second enclosure if midpoint-weighted value sums are available or can be bounded cheaply. It centers the individual weights as well as the total mass. Expanding w_i=a_i+(w_i−a_i) and subtracting s c_v gives the displayed residual. The new center can cost more to compute or be less certain. Keep either valid enclosure, charge every read, and do not assume the midpoint method is always faster or tighter. Zero-centered tails can have nonzero radii. Use outward bounds or exact arithmetic, never sign-blind squaring. The script also checks a BF16 cast regression in which the nominal vector passes at equality and the actual return fails.

## Reproduction

Use Python 3.11 or newer and the standard library. Run the following in the extracted directory.

    sha256sum --check --strict SHA256SUMS
    python3 -IBS check_lantern.py

Compare against checked.txt. The proof covers the continuum. The 2,916 midpoint controls are finite diagnostics. To rebuild the technical pages, run XeLaTeX twice on Lantern.tex with TikZ, fontspec, unicode-math, IBM Plex Sans, Lora and Latin Modern Math. Render each PDF page at 3200 pixels square with Poppler. Rendering can vary by font and engine version. The illustrated cover is a separate generated design using the supplied figure as a reference.

## Lineage

The supplied WebP has SHA-256 2438823e635d9a3cab2afe44e2bf01ebbaf551880ac0476080b74a88bf4fd852. The original stays separate. The robust geometry and shared-mass center follow the crew’s Lantern V66 square card of 26 December. The delivered-vector and precision checks reflect subsequent Lantern work. The explicit application to both original bounds, example and BF16 grid audit are documented in this edition. No private archive, credentials, unpublished raw traces, or external recipient details are needed to reproduce the math.
