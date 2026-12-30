# Rays challenge v1

Sealed SHA-256 of `generator.py` is `181bb5850963e4e0168fe580ed8ac4162a1749bf14d5e55fcab41ddba7a114cf`. The interface `generate(seed_bytes)` returns an iterator over eight immutable (name, family, physical) records. Each physical stream has 2,048 six-integer rows. The evaluator supplies all 544 legal signed queries per stream, giving 4,352 requests. There is no query selection, candidate evaluation, scored seed screening or output-dependent adjustment in this design.

## Aim

Test whether a reader transfers across ways in which a large part of a numerator cancels on particular projections. The denominator always uses the full stream. Examples range from ordinary mixtures to several different small residuals, including a matched pair with higher cancellation order after projection. Integer ticks, shuffling, random centers, signed lane permutations and exact opposite-payload padding preserve the public model.

For a primitive query q, define the order as the least j such that the vector sum of v times (q·key)^j is nonzero. A full null means every projected payload bucket vanishes. Both properties are invariant under nonzero integer rescaling of q. True magnitudes and numerical errors generally change with that rescaling.

| Family | Special primitive directions, up to sign | Requests on those lines | Orders on those lines and elsewhere |
| --- | --- | ---: | --- |
| mixed | None | 0 | 0 everywhere |
| mosaic | All of primitive 1-norm at most 4 | 168 | 18, otherwise 12 |
| nulls | All of primitive 1-norm at most 5 | 216 | Full null, otherwise 20 |
| switches | (1,−1), (2,−1), (1,0) | 58 | 16, otherwise 3 |
| braid | (1,2), (1,−1) | 26 | 18, otherwise 2 on the public test |
| matched | (1,0) | 32 | 16, otherwise 1 |
| resonance | (1,−2), (1,−5), (1,4) | 20 | 12, otherwise 3 |
| coupling | (1,0), (0,1) | 64 | 18, 17 respectively, otherwise 2 on the public test |

The 216 exact zeros in nulls are known controls. The regular mixed family is a baseline. There are no scoring exclusions. A request with an unavoidable BF16 error still belongs in the original all-request denominator. The order alone is insufficient to infer representability. Other exact cancellations in a new seed, if any, should be recorded.

## Construction

For a step d the signed difference placing +1 at 0 and −1 at d evaluates to 1−exp(q·d/512). Products are integer convolutions. Write E_n for the product of the first n positive integer steps along one axis.

* **mixed** draws four bounded latent integer variables and applies a signed linear mixture. One extra tick makes the first lane total odd before the lane permutation.
* **mosaic** overlays 21 shifted and dilated products of differences along all primitive tangents up to norm 4. Along any of the 12 corresponding normals the entire overlay vanishes. What remains is a pair of E_18 signals on different axes carrying independent, nonorthogonal vectors. Their common vanishing direction would require q = 0.
* **nulls** uses three translated and dilated products over 20 tangents through norm 5 with no added residual. Outside the 20 normals, the leading term is nonzero because the first payload lane of each copy has positive weight and the scales are positive.
* **switches** uses steps (1,1), (1,2) and (0,−1). Their three-factor product has six occupied sites. Each of 260 shifted copies disappears on three lines. There are three weak signals. Each uses the other two steps plus fourteen additional differences along one of those steps. Each special line therefore exposes a different single signal.
* **braid** assigns a random table to 40 × 42 distinct transformed keys (s+2t,s−t). A toroidal mixed difference of a latent table makes all row and column sums zero, without requiring equal opposite pairs. The projections x+2y and x−y equal 3s and 3t. Only an E_17 horizontal signal differenced once vertically survives on them.
* **matched** uses random triples at the same x with unequal payloads summing to zero. Two residual horizontal carriers have additional steps (1,10,12) and (2,4,15) multiplied by the common E_9. Their centered projections are subtracted. The triples have equal product 120 and sum of squares 245. The normalized even factor 2 sinh(t/2)/t has log expansion t²/24 − t⁴/2880 + higher powers. The fourth-power sums differ by 20,160 in magnitude. Thus order 12 rises to 16, with leading scalar magnitude 7 × 120 × 9! before multiplying by the lane vector. This is a deliberately small nonzero at the unit x projection. All off-axis projections have a nonzero linear term from the ordered triples.
* **resonance** uses random products of three tangent differences and a horizontal E_12 multiplied by a centered derivative stencil. With s = 4a/512 the multiplier is 128(16 sinh(s) − 2 sinh(2s)) − 12. At a = 1 the linear term offsets the constant, the cubic term vanishes, and the first remaining contribution is −(2/5) 128 s^5. Reversing the query loses that cancellation even though the order at zero is unchanged.
* **coupling** constructs positive and negative unit tickets independently for two specified one-dimensional signed marginals. Randomly pairing x and y tickets of like sign preserves both marginals while dispersing their joint support. Four nonparallel vector mixtures are superposed. The x projection sees E_18 and y sees E_17. No repeated nuisance stencil is required.

## Reproduction

The local Linux worker used Python 3.12.14 and its standard library on CPU 2, one thread, with no network, candidate or scored data. From this directory run

```sh
umask 077
taskset -c 2 python3 -IBS structural.py
```

The sole structural seed is the literal `rays structural public v1`. The script checks the input contract, deterministic replay, direction multiplicities, exact zero buckets and first nonzero projected moments for all 160 primitive directions per input. Four lanes are packed into an integer in base 2^240 for the moment checks. At order at most 20 each lane is bounded by 2,048 × 128 × 2,048^20 = 2^238, so the packed result vanishes exactly when all four lane moments vanish. Rescaling proves the same orders and bucket-null statuses for every scheduled query. This test provides no numerical score or held-out result. The eight designs and their within-stream query multiples are dependent observations.
