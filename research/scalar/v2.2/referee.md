# Independent raw-row referee

This offline audit reads all original rows. It has no role in candidate selection, sealing, adaptive traversal or the online verification budget. It imports no reader implementation. All methods use the same input representation, attention specification and CPython integer arithmetic. Rechecking one input many ways does not establish new data or independent capture.

## Contract

Use `reference(rows, q)` with one to 1,048,576 integer rows of the form `(k, v0, v1, v2, v3)`. Entries range from −128 to 128. Physical keys and values are divided by 128. The nonzero integer query tick q lies between −16 and 16 and its physical value is q/4. For weight w = exp(qk/512), write D = Σw and N = Σwv using the **integer** vector v. The true target is N/(128D).

- `ref.contains(dlo, dhi, nlo, nhi, scale)` verifies the five **unscaled** sums D and N inside closed intervals whose integer endpoints are divided by a common positive integer scale. It returns false on a reversed or provably disjoint interval and raises ArithmeticError on a remaining overlap after the final precision. A reported interval containing the target does not by itself prove the generation rule.
- `ref.check(words)` takes four finite unsigned 16-bit BF16 patterns, including their sign bits, and returns a verdict and an upward floating-point error bound. It rejects nonfinite words. For an identically zero target only the zero vector passes. Both signs of zero are accepted. The relative error field for a nonzero vector against zero is None. An unresolved comparison returns UNCERTAIN. No caller should turn it into a pass.

## Integer proof

Group original rows by the exact integer logit code h = qk, accumulating their counts c and four signed integer sums s. For positive h, set x = h/2¹⁹. Since x ≤ 1/256, truncating exp(x) at degree n = floor(p/8) + 1 leaves a positive tail below 2·256⁻⁽ⁿ⁺¹⁾. The proof bounds successive terms by a geometric series. A rational Horner evaluation followed by a floor on the 2⁻ᵖ grid and a two-unit allowance encloses the result. Square outward ten times. For negative codes reciprocate the positive interval outward. Code zero gives weight one exactly. Each signed coefficient selects the appropriate two endpoints. The precision sequence is 256, 512, 1024, 2048 and 4096 bits. Each comparison uses the first sufficient enclosure.

Let Z be the delivered vector of integer words decoded in units of 2⁻¹³³. Take A = Σw·2¹²⁶s and R = Σw·(2¹²⁶s − cZ), forming each residual at the shared exponent **before** interval multiplication. Since the physical target is A/(2¹³³D) and D is positive, the exact inclusive test is

    100 ‖R‖² ≤ ‖A‖².

For each coordinate interval the lower squared endpoint is zero if the interval spans zero. Otherwise it is the smaller endpoint square. The upper bound is always the larger endpoint square. Compare opposite bounds by integer arithmetic. Only after that comparison, a floating-point upper estimate is checked against the corresponding integer ratio by squaring its exact binary fraction. No displayed value controls acceptance.

At an overlap, expand 100 ‖R‖² − ‖A‖² as a Laurent polynomial in X = exp(1/512). Pair exponent codes by their **sum** and accumulate all signed dot products, doubling off-diagonal pairs. Vanishing coefficients establish exact equality for every positive X. A nonzero coefficient alone never decides the sign. The checker continues interval refinement if needed.

## Controls

Run `python3 -IBS referee.py` and `python3 -IBS -O referee.py`. The 33 required controls cover both sides of the exact 10% boundary, signed residuals, malformed and nonfinite words, an exact zero, the last coordinate, a false numerator interval, a false denominator interval and reordered rows.

An exact equality control uses keys −128, 0, 128 with group sizes 1, 2, 2. Their respective first two value ticks are (110, 0), (110, 10), (100, 10). After dividing weights by the first weight, write t = exp(q/4), D = 1 + 2t + 2t², P = 1 + 2t and Q = 2t + 2t². The raw numerator is (100D + 10P, 10Q). The identity P² + Q² = D² proves equality for delivery (99/128, 0), padded with zeros. This tests a moving vector on the boundary rather than an equal-logit constant.
