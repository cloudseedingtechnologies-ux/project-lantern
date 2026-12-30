# Scalar attention trial v1

This independent synthetic challenge uses only Python's standard library. I used CPython 3.12.14 on Linux, CPU 3, nice 18. The only test seed was 32 zero bytes. Rerun from this directory with

```sh
sha256sum --check SHA256SUMS
taskset --cpu-list 3 nice -n 18 python3 -B verify.py
```

## Contract and sampling

`generator.generate(seed)` takes 32 bytes and yields 64 seven-tuples of the form `("trial", name, family, m, raw, qs, 4)`. The 20,480 bytes of each `raw` encode exactly 2,048 little-endian `<5h` rows. All five columns are signed ticks in [-128,128]. When m is 6, all columns use even ticks. The four distinct nonzero signed queries have magnitude at most 16.

For each base case SHAKE256 provides a fixed array of little-endian words. Choices use integer remainder and shuffling uses Fisher–Yates. There is a small modulo bias. No rejection, redrawing, result testing or adaptive selection occurs during generation. Paired cases share a stream, as do permutations of the same input. These are designed stress cases, so the observed frequencies do not estimate a population failure rate.

| Ordinals | Family | Purpose |
|---|---|---|
| 00–07 | scatter | Full support, endpoints, correlations and signed noise |
| 08–15 | thin | Point masses, narrow supports, rare keys and sparse signals |
| 16–23 | paired | Exact zero and small defects in cancelling pairs |
| 24–31 | moments | Vanishing low-order moments and differing component scales |
| 32–39 | floor | Integer amplitudes near the BF16 subnormal step |
| 40–47 | threshold | Relative-error and rounding boundaries, higher orders |
| 48–55 | midpoints | Exact ties and controlled perturbations of signed ties |
| 56–63 | permutations | Two multisets in four row orders each, with fixed query order |

## Construction

Write x = exp(q/512). Signed coefficients of a shifted product of factors (x^d − 1) become per-key value totals. Splitting each total across rows preserves the exact polynomial while respecting the tick bound. Padding uses equal-key opposite pairs. The denominator always counts both members. A 13th difference at q = 1 gives about a quarter of a BF16 minimum subnormal per unit of amplitude when the key distribution is centered near the numerator.

In trials 40 and 41 the nonzero numerator is ±4(x − 1)^13 up to a common key shift. Let D be the denominator sum before the factor 128, with that shift removed. At q = 1 the output magnitude in units of 2^−133 is 2^128 (x − 1)^13 / D. Rounding gives one unit. The relative error crosses 1/10 at D = (11/10) 2^128 (x − 1)^13. The occupancy counts are fixed integers. They were constructed by spending a row budget on shifts of products of two through seven differences, using powers of two for step lengths to refine D. Changing the counts by the coefficients of x^61 (x − 1)^7 moves D across the target. The verifier checks both strict signs directly from the encoded rows.

## Independent checks

`verify.py` imports only the generator entry point. It parses the bytes, checks interface and permutation invariants, and repeats generation. It encloses exp for positive arguments by 160 Taylor terms plus the constant term, using directed integer divisions on a scale of 2^384. The remaining term ratios are at most 4/161. Reciprocal intervals cover negative arguments. Proportional per-key totals give exact rational coordinates, including zero and exact ties. All other coordinates use rational bounds. The rounding function is checked separately by enumerating BF16 encodings through magnitude one and testing each adjacent midpoint with both signs.

The verifier compares 100 times the squared Euclidean rounding error with the squared exact norm, accepting equality. It requires exact zero output for an exact zero vector. Componentwise nearest rounding minimizes the squared Euclidean error, so a strict failure rules out any BF16 vector meeting the tolerance. Any ambiguous interval aborts verification.

For the public seed, 13 trials use m = 6 and 51 use m = 7. Of 256 query results, 229 nonzero vectors met the tolerance, 23 exceeded it, and 4 were exactly zero. There were 88 exact component ties. Of the 229 successes, 21 had largest rounded magnitude 2^−133. The signed margins 100 times squared relative error minus one for trials 40 and 41 at q = 1 were approximately −1.965353320 × 10^−22 and +9.892534136 × 10^−22. These are public-seed reference checks only. No candidate reader or hidden draw was tested.
