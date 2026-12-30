# Wider stream verification

Run in a clean output area with Python 3.12. INDEPENDENT points to the companion directory with check_frozen.py and check_v24.py. All input paths are explicit. No model execution or third-party packages are needed.

```sh
python3 -IBS broad/wide_v24.py "$INDEPENDENT" "$WIDE" "$LINEAR" "$OUT/wide"
python3 -IBS broad/affine_v24.py "$INDEPENDENT" "$SLABS" "$OUT/affine_summary.json"
```

## Direct scoring

The first review regenerates all 65,536 key and signed-value rows, the 12 requests and the five selected prefixes. The stream digest must match the original. A separate elimination modulo 257 proves rank 64 of the stored keys. It recomputes both integer proxy sums on raw inputs grouped exactly by the residual dot product, with first-coordinate multiplicity 2^(j+60). Each proposed coordinate is independently rounded by comparing the adjacent BF16 words as integers. The reader also recomputes every raw scatter entry, all four spectral caps and the reported algebraic screen. It checks reported moment bytes by dimensions. It does not measure actual interpreter or system memory.

For the true target, each dot-product group is weighted by exp(δ/64), with an exact common shift before evaluation. The exponential enclosure from check_frozen.py uses a 512-bit fractional grid. Signed integer sums in each group are formed before multiplying by intervals. With the unnormalized vector N in integer value units of 1/16, normalizer D and BF16 answer Z scaled by 2^133, the comparison is

    100 ‖2^133 N − 16 D Z‖² ≤ ‖2^133 N‖².

All interval signs and both sides of this inequality are checked before computing the outward relative error in units of 10⁻¹⁵. These observed errors concern 60 requests per method. The continuum argument below is separate.

## Continuous affine certificate

The second review uses a finer mesh of 2,048 intervals and an independent exponential enclosure. It takes outward square roots twice from exp(1/256), then multiplies outward to get all knots. On every interval the exponential lies below its chord and differs from it by at most 3/(8·1024²). Both bounding lines use the same affine fit g. This bounds the ratio f/g with f = exp and positive g. The range of t = E[f]/E[g] is covered by the supplied slabs.

Let a > 0 and b be the unscaled parameters for one slab, U = 2²⁶ and w = f − t g. The reader checks a completed square at both slab endpoints, each mesh knot and both bounding lines.

    (2 a w − b)² ≤ 4 a U (609/2000) t g + b² − U².

Convexity of the square gives the inequality throughout each linear interpolation for fixed t, and then throughout the slab for each fixed x. Taking expectations eliminates the term proportional to E[w]. The arithmetic-geometric mean inequality gives ‖w‖₂ ≤ (609/2000) E[f]. This is a bound on normalized weight discrepancy under the base probability measure. The two lower contrasts apply to positive affine fits normalized to constant term 1. Above the pivot slope 95773/125000 the first contrast difference can only increase. Below it the second can only increase. Their minimum bounds the worst-case discrepancy of every such fit from below.

The resulting output bound uses the center-to-scatter condition at least 22/5, the exact-query mean displacement at most 6/5 scatter units, and the BF16 rounding allowance including subnormals. It concerns the stated single-head region, specified inputs and valid prefix screens. The checker does not audit the quadratic continuum approximation, the implementation's packed state digest, or performance.
