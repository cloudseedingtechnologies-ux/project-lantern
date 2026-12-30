# Lantern v2 · Per-head relative-error certificates

The two square LaTeX sheets use the vector that would actually be returned. The certificate keeps the tolerance at exactly 1/10 in Euclidean norm. It applies to a single attention head evaluated on the specified stored inputs. A failed certificate means more work is needed. This release contains mathematical derivations and synthetic CPU checks only.

- **Lantern_v2** develops the page summaries, exponential moments, grouped enclosure, integer comparisons and cost model.
- **Lantern_v2_Examples** gives the two-page separation, BF16 example, width checks, linear projection test, a uniform sufficient family and three synthetic comparisons.
- **DERIVATIONS.md** gives proofs, numeric requirements and the meaning of the examples.

Both sheets are supplied as editable LaTeX, vector PDF and 4096-pixel square PNG. The source files compile separately with pdfLaTeX, Latin Modern, geometry, amsmath, amssymb and xcolor. The letter G counts groups of pages, while B caps the number of pages. Each group receives one vector slope. The choice of pages and groups is part of the cost model.

## Replay

Extract into a new directory. With GNU coreutils, Bash and standard CPython 3.11 or later, run the following in that directory.

~~~bash
set -euo pipefail
sha256sum --check --strict SHA256SUMS
python3 -IBS verify.py | cmp - results.json
python3 -IBS verify_bf16.py | cmp - bf16_results.txt
python3 -IBS verify_moments.py | cmp - moments.json
python3 -IBS verify_projection.py | cmp - projection.json
~~~

To rebuild the typeset sheets into a separate directory, use the following commands. PDF bytes may depend on the TeX distribution. PNG rendering also depends on the version of Poppler.

~~~bash
set -e
build=$(mktemp -d)
for f in Lantern_v2 Lantern_v2_Examples
do
    pdflatex -no-shell-escape -halt-on-error -output-directory="$build" "$f.tex"
    pdftoppm -singlefile -png -scale-to 4096 "$build/$f.pdf" "$build/$f"
done
printf '%s\n' "$build"
~~~

## What the counts describe

All three rows compare certificates at the same delivered vector within each case. The grids serve different purposes. Their totals should stay separate.

| Synthetic grid | Cases | Earlier passes | New passes | Added | Lost |
|---|---:|---:|---:|---:|---:|
| Symmetric support with known second moment | 4,096 | 512 | 1,351 | 839 | 0 |
| One shared slope versus two page slopes | 992 | 200 | 287 | 87 | 0 |
| Split one page and keep the remaining slope | 2,250 | 306 | 430 | 124 | 0 |

1. One page has n in {2,4,8,16,32,64,128,256}, b = j/8 for j from 1 through 16 and centered scores −b, 0, …, 0, b. Half the scalar values are 1/2 − v and half are 1/2 + v, with v = i/64 for i from 1 through 32. Opposite extremes carry opposite values. Normalize a to 1, set the slope and output to 1/2, and take q = 2b²/n. The earlier pair of bounds is [1,cosh b] and sinh b. The new pair is [L₁,U₁] and ω. The positive worst-case numerator error uses 22 v ω ≤ L₁ as the test for all signs. Positive Taylor sums through degree 40 and a geometric tail enclose exponentials. Reciprocal intervals cover negative arguments. Every threshold comparison was decisive. A direct bound for the true output was checked separately for every newly certified and retained case.
2. The scalar two-page grid uses central masses 1/2, equal radii i/64 for i from 1 through 31 and page values 1/2 ± j/64 for j from 1 through 32. The old slope and proposed output are both 1/2. The new slopes are the two values.
3. The split grid exercises abstract outer enclosures, with 5 choices each for two page slopes and the parent slope, 3 choices for each mass radius, and 2 choices for the proposed output. It isolates the first page regardless of rank. The containment argument applies to any selected page. This grid includes nonzero numerator and denominator errors.

The independent nonsymmetric checks use three key coordinates and two value coordinates, which the formulas allow by zero padding the last value coordinate. A separate implementation uses a rescaled Taylor series and rational intervals rounded outward. It strictly verified the mass, variance and vector covariance bounds on all 128 pages. All 128 had asymmetric support and 118 had a positive lower second-moment bound.

The projection test uses exact integers and 1 through 7 groups. On 1,792 collinear cases its decisions matched the full test, including all 1,334 certificates. On 1,792 general two-dimensional cases it certified 1,149 of the 1,263 full-test passes. The remaining 114 illustrate why an inconclusive projection should lead to the full test. Neither grid had a projection pass that failed the full test.

The independent BF16 replay determines the best finite vector for the displayed example by enumerating all 9,409 candidates in a proved bounding box. The division comparison was checked against exact products on 105,633 triples. A single binary64 computation deliberately illustrates cancellation. None of these experiments estimates a deployed model’s fallback rate, memory bandwidth or latency.
