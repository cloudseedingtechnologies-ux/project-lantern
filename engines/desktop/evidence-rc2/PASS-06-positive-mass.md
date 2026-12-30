# Lantern • Positive weights, exact mass and the nearest attainable answers

**A new synthetic construction passes every numerical test in the unchanged receiver for all 2,748 attainable settings.** All 132 weights are strictly positive and sum to one exactly on each of 618 inputs. The 960 remaining settings are impossible at the exact relative tolerance 1/10. The experiment generates no native proofs. With the runtime trace absent, the receiver correctly keeps full delivery evidence on HOLD.

The construction is an independent mathematical witness using the existing fixed-point format. No engine was compiled or executed. It uses the frozen synthetic reference to choose coefficients and must not be substituted for observations, proof bodies or a prospective test. No claim of speed or generality.

## Why an ordinary midpoint is insufficient

The discrete [integer check](discrete-check/README.md) tests direct and radius intervals separately. Every model box permits a strictly positive real vector with unit mass. On this grid the winning weights lie on binary64 spacings of at least 2⁻⁵³, 2⁻⁵⁴ or 2⁻⁶⁰. The sum of every allowed positive tail is smaller than half a winning spacing. The winners' represented sum therefore cannot offset a strictly positive tail. This rules out a represented, strictly positive unit-sum solution at 53-bit center precision in all 618 cases, even in the scaled model. Allowing exact zeros admits 384 public solutions. Scaled nonwinning lower bounds are positive.

A separate [receiver comparison](link-check/README.md) tests a potential adapter mistake. In the sequential model, using public binary64 centers with the scaled accumulator's unchanged charges makes link 4 fail for 264 of 570 FP64 returns and 192 of 402 returns in each narrower format, per tested OFF setting. Of these, 88, 64 and 64 also fail link 2. The grouped model gives the same link 4 counts with a different set of keys and 24, 0 and 0 link 2 failures. The original modeled scaled centers pass both checks. The public weight API, the PUBLIC_STORE acquisition path and the internal execution route need separate fields.

## A normalized witness

Let Q = 2^k. Each frame has m equal maxima, with identical value vector a. All n = 132−m remaining rows have a common value v on this grid. Choose the positive integer Y for each small center and set the common winning numerator to X = (Q−nY)/m. Each position uses X/Q or Y/Q. Then

    mX + nY = Q
    center-weighted value = a + (nY/Q)(v−a).

For 131 maxima, require Y ≡ Q (mod 131). For one or two maxima the very large gap allows Y = 1. The construction intersects the sequential and grouped public boxes. For the 131-maximum rows the stronger version also respects both scaled center boxes. For one or two maxima, Y/Q exceeds the tiny scaled upper endpoint, which is near 2⁻⁹⁴⁵⁴⁸. It is inside the public interval [0,2⁻¹⁰⁷⁴]. These are deliberately new centers with new enclosures and charges. They cannot describe the original scaled engine.

Each field covers the frozen real interval and the new center, rounded outward to the chosen grid. The radius covers both endpoints. Since the true weights and the chosen centers each sum to one, subtracting a from all value vectors leaves the weighted error unchanged. Its norm is bounded by n times the tail radius times ‖v−a‖₂. The implementation separately charges the error of rounding the exact center dot to the binary64 nominal, then the requested final cast. The pre-output budget excludes the output term. The total budget includes it. We check the true target, proxy, final delivery, complete charge, 11E guard, exact zero and the frozen box criterion independently.

## Minimal precision for these constraints

The same k and one set of coefficients per gap profile must work across layouts, signs and amplitudes. Winners are tied, positive weight centers must be inside the public direct boxes and every binary64 nominal must be the nearest target word in numerical value. The 131-maximum profiles impose the following limits.

| Gap | Public mass only | Also in 131-winner scaled boxes | Also nearest binary64 nominal |
|---|---:|---:|---:|
| 708 + 190/256 | 1076 | 1076 | 1087 |
| 708 + 191/256 | 1075 | 1075 | 1088 |
| 712 | 1080 | 1083 | **1093** |

At 712, frame 64 has amplitude 2²⁰. The closed binary64 rounding cell at k = 1092 requires 245365136307734640 ≤ Y ≤ 245365136307734672. The first legal numerator in the residue class at or above the lower edge is 245365136307734719. Even allowing both ties cannot help. Every coarser dyadic selection embeds in the finer grid by doubling all numerators. At 1093, Y = 490730272615469307 works. A second implementation reconstructs each decisive cell from IEEE fields. See [precision.json](normalized/nearest/precision.json) and [frozen.json](normalized/frozen/frozen.json). This lower bound concerns the stated witness class only. It is not a precision requirement for computing attention or meeting 10%.

The five recipes at k = 1093 need just four different nonwinning numerators. Each fits an unsigned 64-bit integer. The 1,093-bit complement is implicit until expanded for the receiver's existing uq2304.1093 format.

| m | Gap family | Y |
|---:|---|---:|
| 1 or 2 | All large gaps on this grid | 1 |
| 131 | 708 + 190/256 | 12755363565187098840 |
| 131 | 708 + 191/256 | 12705635115372109396 |
| 131 | 712 | 490730272615469307 |

## Comparisons and failed controls

Compared to the sequential prediction on the same 2,748 returned settings, all branches keep every decision unchanged. The other 960 stay withheld. Counts include both fallback settings.

| k | Strictly closer | Equal | Farther | All centers positive, exactly unit |
|---:|---:|---:|---:|---:|
| 1080 | 768 | 1716 | 264 | 618 |
| 1083 | 888 | 1812 | 48 | 618 |
| 1093 | **936** | **1812** | **0** | **618** |

All 936 improvements are in FP64. Against grouped predictions the 1093 construction improves 552 settings and ties on 2196. All 190 permutation families have equal proposed plans. Nominals stored for inapplicable cases carry numerical zero without an asserted sign. Only delivered vectors are scored and hashed. The frozen receiver rechecks all 64 words, the exact target endpoints, requested format, charge links and every represented weight for the 2,748 deliveries. The full decision stays HOLD with missing proof. A separately identified synthetic positive control passes. A changed coordinate, a one-unit center defect, a missing trace and an altered proof association are all detected. The center-sum check remains diagnostic.

An early draft wrongly excluded a positive magnitude rounding to zero. At indices 73 and 74 the magnitude instead rounds to three minimum subnormals, yet no binary64 value meets 10%. The corrected test includes the zero rounding cell and excludes formats by proving the entire tolerance interval contains no legal point. The raw intermediate results for 1080 and 1083 are preserved.

## Reproduce

Use the previously verified [parent resume.1]([private-source]) as OLD. Set MODEL to the extracted [pass 05]([private-source]) model/expected directory or identically regenerated files. The local path in the original discrete check README refers to its development workspace. The commands here work from the pass root or the integrated archive.

```sh
set -eu
umask 077
work="$(mktemp -d)"
export UV_THREADPOOL_SIZE=1
python3 -IBS discrete-check/check.py "$MODEL" "$work/discrete"
node --single-threaded --v8-pool-size=1 link-check/cross.cjs "$OLD" "$MODEL" "$work/links"
python3 -IBS normalized/propose.py "$OLD" "$MODEL" "$work/choice"
python3 -IBS normalized/precision.py "$OLD" "$MODEL" "$work/nearest"
node --single-threaded --v8-pool-size=1 normalized/verify.cjs "$OLD" "$work/nearest" "$work/frozen"
diff -rq discrete-check/expected "$work/discrete"
diff -rq link-check/expected "$work/links"
diff -rq normalized/expected "$work/choice"
diff -rq normalized/nearest "$work/nearest"
diff -rq normalized/frozen "$work/frozen"
```

Codex Cloud CPU. Python 3.12.14 and 3.13.5 produced identical files. Node.js 24.22.3 ran the read-only JavaScript referee in memory. Both JS harnesses use only the pinned referee and Node built-ins. No native execution, captured proof, GPU test, fallback call or external observer. Real V72 HOLD. Archived 407 quarantined. #426 paused.
