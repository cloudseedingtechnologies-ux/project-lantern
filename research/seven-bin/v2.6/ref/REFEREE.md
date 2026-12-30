# Independent BF16 referee

This offline reader consumes the raw rows and the signed request tick. It imports no proposer, anchor table, previous verifier, or test generator. Its precision and resource usage belong to scoring and never enter selection.

From the archive root, run

```sh
python3 -IBS ref/test_judge.py | cmp - ref/SELFTEST.json
```

Use `r = classify(rows, T)`. The field `r.nearest` is a coordinatewise nearest BF16 witness with even ties. The Boolean `r.feasible` tells whether *any* finite BF16 vector satisfies the exact 1/10 rule. For a proposed vector, `r.evaluate(words)` returns `("good", ceil(10**15 * relative_error))`, `("bad", None)` or `("unknown", None)`. A proved zero target is assigned zero error only for an all-zero result. Both signed zeros have the same value. Shape, format and range errors raise exceptions. The reader raises if even the nearest vector or feasibility cannot be decided.

## Method

Decode each value word as a signed integer in units of 2⁻¹³³. Write X = exp(T/2¹⁴⁹). For each raw record (j,b,v,c), accumulate c·2^(144+j) times (1,v) into the coefficient of X^b in the mass polynomial D and numerator polynomials Nᵢ. Here −144 ≤ j ≤ 0, 0 ≤ b ≤ 6, |T| ≤ 2¹⁴⁹, |vᵢ| ≤ 2¹³³ in these units and multiplicities total 1 to 65,536. The actual output in integer units is N/D with D positive. When T = 0, all coefficients collapse into the constant term.

At precisions 384, 832, 2048, 4096 and 8192 fractional bits as needed, enclose exp(|T|/2¹⁶¹) by directed integer Taylor sums. Once the last upper term is one unit the omitted tail is less than one unit, since successive ratios are at most 1/4096. Square twelve times and reciprocate for negative T with outward division. Directed products then give each power through degree twelve. Sign-aware sums enclose polynomial values.

1. Bound each Nᵢ/D. Its target lies in the interval between −1 and 1 in physical units, so all closest BF16 neighbors lie on the enumerated signed grid. If both endpoints round to the same word, monotonicity proves the word. For an exact tie between adjacent levels a and b the identity 2Nᵢ = (a+b)D is checked coefficient by coefficient.
2. Form integer polynomials S = Σ Nᵢ² and W = Σ (D zᵢ − Nᵢ)² **before** evaluating at X. An identically zero S gives the explicit zero rule. Otherwise require a strictly positive lower bound on S. A lower bound on 100 W larger than the upper bound on S proves failure.
3. Enclose the smallest integer k with k² S ≥ 10³⁰ W using exact integer square roots and outward ratios. Matching lower and upper ceilings prove k. For an exact boundary, the coefficient identity k² S = 10³⁰ W also suffices. Accept exactly when 10 k ≤ 10¹⁵. Unresolved comparisons never count as passes.
4. A nearest coordinate minimizes its squared error independently. Thus a proved failure for the tuple of nearest words excludes **every** BF16 output. A proved pass supplies a witness. Neither a proposal refusal nor a zero rounded reference establishes impossibility on its own.

The self-test checks all signed grid levels and adjacent ties in the input range, independent full-argument exponential bounds, exact 10% boundaries, a nonzero sixth-order residual at the smallest tick, signed zeros, malformed rows, coordinate 63 and direct rational comparisons at T = 0.
