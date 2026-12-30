# What can identical Lantern summaries guarantee?

For the actual synthetic three-bit route, two different inputs can leave **every stored numerical field unchanged** while reversing the true target. Any output determined only by that summary and the same query has worst-case relative error at least 1 on the pair. Zero attains 1. A safe receiver at 10% can HOLD, obtain more evidence, or use a richer summary.

## Reproduction

Run from the project root after the local sources have been prepared.

```sh
python3 -IBS limitscheck/check.py | cmp - limitscheck/receipt.json
```

The independent generator is `families.twins(k, amplitude, pad=0, layout="split")`. The check uses the local Desktop modules, including `limits/trial.py` for a fixture cross-check, `limits/endpoints.py`, and `lantern.seal` with `sources/v22/poly.json`. It uses the standard library and runs with one CPU thread. CPython 3.12.14 and 3.13.5 in the Cloud executor produced identical receipts. No solver search or archived producer code is run.

The 19 input pairs comprise seven aligned and seven opposite pairs on the split layout, three opposite pairs without the split and two with unit masses. Equality uses actual Bank and Half fields, full sorted row indices and all query fields, including the original all-zero proposal. The optional endpoint packets are checked separately. Raw inputs differ. The proof concerns the retained mathematical summary alone. Raw-input identifiers, extra preparation records, other side information, and new key-level encodings lie outside the claim.

## Two constructions

Use zero-based coordinates. For each j from 0 through k let c = floor(k/2), χ = (−1)^(k−j), and m = binom(k,j). For each σ = ±1 take key a=(j−c,0,0), b=0, and mass m. The two value families, with all other coordinates zero, are

* **Aligned** with A = 13 or 16 and V = (16σ, 16σ, 0, Aχ).
* **Opposite** with τ = −1 or +1 and V = (16σ, 16σ, 2σχ, (29σ+3τχ)/2).

The last coordinate is always integral. The split layout divides the negative row at j=1 into two copies of masses 1 and m−1. Four optional mass-one rows take a=0 and V=(16σ,16σ,σ,t) for every σ=±1 and t=±14. Pad 1 uses b=0. Pad 2 uses b=(sign(t),0,…). Let p indicate either padding. The query has T=1, u=(1,0,0), d=0, gain=0. The tagged padding has the same scores here.

Put r=exp(1/32). After multiplying numerator and denominator by r^c, the coefficient of r^j in the mass sum is 2m + 4p·[j=c]. In the vector numerator only coordinate 3 survives, with coefficients 2Amχ or 3τmχ. The script checks every integer coefficient. The binomial theorem gives the common positive factor

```
L = (r−1)^k / (16 ((1+r)^k + 2p r^c)).
```

Thus y = A L e₃ or y = (3τ/2) L e₃. The triangle inequality forces any common relative error bound to exceed or equal the distance between targets divided by the sum of their norms. This gives **3/29** for the aligned pair, attained at (416/29)L e₃. At 10%, the intervals end at 14.3L and start at 14.4L. For the opposite pair the ratio is **1**, attained at zero even in BF16. Neither proof relies on treating tiny nonzero outputs as zero.

For aligned BF16 outputs, coordinate projection cannot increase either error. On the line the maximum error decreases then increases around the real minimizer. The check compares the two neighboring words using an exact rational interval for r. A Taylor sum through order 24 is a lower bound, and twice the next term covers the tail because successive ratios are below 1/2. The discrete optima range from 10.3866758% to 10.5428595% with outward rounding. Each receipt interval uses parts per billion of relative error.

## Why the information agrees

* The degree-six bank cannot see a kth finite difference when k>6. The varying lane sums vanish against every retained monomial. All b-dependent columns receive identical padding contributions. The degree-k moment in a₀ is instead 2A·k! or 3τ·k!, so additional measurements can separate the pair. The k=6 controls really do give different stored banks.
* Sorting by (V,a,b,m) matters. Within each sign, the aligned last-lane signs give a fixed order. In the opposite family the earlier 2σχ coordinate fixes it. The padding's σ in that same coordinate keeps the padding separated. Removing this guard from the aligned family changes the actual key and mass order for both padding variants.
* The codes for ±13 and ±16 have doubled centroids ±29. The only changing residual is (2A−29)χ or 3τχ. Its weighted mean is zero and its square unchanged. For any other residual coordinate, summing across the two signs gives a constant independent of χ, including when the input is ±2. Therefore the changing cross terms vanish by the same binomial sum. Every entry of the centered residual Gram agrees.
* For the opposite family the entire raw Gram agrees too. In the last lane's square, terms odd in σ cancel. In cross products the τ-dependent terms are odd in σ. For the aligned family the raw lane energy changes, but only a scalar cap survives. With n=2^(k+1)+4p and U=0 the original Gram is n times the second-moment sum. Its isolated last diagonal before multiplication is at most 256n. The other block has entries 256n on the leading 2×2 block, 64p coupling each to lane 2, and diagonal 4p there. The leading eigenvalue before multiplication is 512n when unpadded and 512n+δ when padded, where δ(512n−4+δ)=8192. Substituting 16/n and 17/n brackets δ strictly. The actual retained cap is checked to equal the ceiling 512n²+17p in every aligned case.
* The split layout has odd physical count, disabling a complete pairing. Opposite pairs also agree without splitting. In the unpadded unit layout each of the four distinct row values occurs an even number of times. Canonical adjacent matching then pairs equal vectors, producing zero difference cap and leaving the three-bit route active. The receipt includes exact pair counts and all three caps.

The nine-byte endpoint option separates the unpadded aligned pair. Both swapped declarations were rejected at every k. Padded aligned inputs contain interior values ±14. The opposite family already contains interior values ±2 and mixes endpoints. These inputs give the same unavailable byte 00. The experiment permits 512 physical rows and total mass 1024. Padding k=9 exceeds the mass cap and padding k=8 with unit masses exceeds the row cap. All 16 over-cap controls are expected rejections. This is a finite synthetic limitation of a specified summary and query, with no conclusion about model accuracy, throughput or the frequency of such examples.
