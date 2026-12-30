# How many count moments can fail to distinguish two answers?

**At least 38 and at most 44 is the highest matched degree under the assumptions below.** In the strongest exhibited pair, both inputs give exactly the same count moments of degrees 0 through 38 and identical nonzero rows. They also have the same closest BF16 words. One passes 10% and the other excludes every BF16 vector.

This is an exploratory post-reveal result on synthetic scalar attention. It is separate from any scored draw. There is no claim that order 39 is optimal, that a particular implementation sees only these summaries, or that the example describes the frequency of a failure.

## Reproduce

From this directory, use standard CPython 3.12 or 3.13 on a CPU. No installation, network, accelerators, or special packages are needed.

    sha256sum -c SHA256SUMS
    python3 -IBS check.py

For separate inspection, the first command below writes six physical streams into a new directory outside the package. The second repeats the upper-bound proof. Both print JSON to stdout.

    python3 -IBS proof.py --save ../fresh-wires
    python3 -IBS upper.py

Compare the output to certificate.json and upper.json. The complete integer construction is in witnesses.json. Counts are ordered by increasing key from −128 through 128. The four lane arrays are the common signed sums. Every saved stream is 20,480 bytes with 2,048 rows of five signed little-endian 16-bit ticks in [−128,128]. The checks include eight deliberate errors covering physical rows and upper-bound certificates. The verifier uses arbitrary-precision host integers outside any proposed hardware budget.

## Result at query +1

In units of the smallest positive BF16 value, the exact target for tick q is

    Y = 2^126 Σ exp(q k / 512) v / Σ exp(q k / 512).

The output Z = (1,0,0,0) in these units has words 0001 0000 0000 0000. All three pairs have a strictly feasible A and a strictly infeasible B. The numbers in the last two columns are rounded relative errors **minus** 1/10. The exact rational enclosures, including their divisors, are in certificate.json.

| First distinct moment | Highest matched | Common rows | Nonzero rows | A difference | B difference |
|---:|---:|---:|---:|---:|---:|
| 37 | 36 | 858 | 328 | −8.440 × 10^−79 | +2.300 × 10^−79 |
| 38 | 37 | 648 | 260 | −1.107 × 10^−81 | +1.423 × 10^−80 |
| 39 | 38 | 354 | 266 | −1.638 × 10^−83 | +1.111 × 10^−83 |

Both members of each pair contain every key. Only the keys of all-zero value rows change. All nonzero rows, their order and positions, each key's signed sums and sums of absolute values, and all unnormalized weighted numerators are identical. The scalar count moments are the unrounded integers Σ k^j over all rows. Thus a deterministic reader using only this information through degree 38 plus q cannot decide both order-39 cases. A sound reader may abstain on both. Per-key counts or an additional distinguishing statistic can break this obstruction.

### Construction

Write X = exp(1/512). Choose an integer polynomial P of degree at most 256 and low coefficient ℓ1 norm with a zero of order d at 1. For d = 39, its unsigned factorization up to a monomial shift and global sign is

    (X−1)^39 Φ2^13 Φ3^8 Φ4^5 Φ5^5 Φ6^2 Φ7^5 Φ8^2 Φ9^2 Φ10 Φ11^3 Φ13^2 Φ14 Φ17 Φ19.

Here Φj is the jth cyclotomic polynomial. The leading offset centers its support on the key domain. Choose the sign so P(exp(1/512)) is positive. Split the positive and negative coefficients between B and A respectively. Add the same remaining row counts to each, spreading them evenly and assigning leftover slots centrally. This leaves 354 shared rows out of 2,048 in each stream. The coefficient ℓ1 norm is 3,388. A polynomial of order d agrees under all powers of X d/dX below d at 1, exactly the desired count identities. Integer summation over both wires directly checks this.

The common numerator must be tuned far more finely than the tiny mass difference. For a candidate at Z, its squared margin in these units is

    M = Y₁² − 100(Y₁−1)² − 99(Y₂² + Y₃² + Y₄²).

Use the arithmetic mean of the two denominators in design only. Start Y₁ just above 10/11. Each further lane can reduce the positive residual by approaching sqrt(M/99) from below. Its required magnitude is then much smaller, so squaring amplifies the effective precision. To synthesize the sums, use small integer coefficient polynomials with high-order zeros at one, their translations and first differences. Greedily reduce the weighted residual while respecting the per-key capacities. An exploratory search used approximate scores to rank short cyclotomic products, then exact integer tests for candidate feasibility. The final explicit witnesses remove any dependence on search reproducibility or floating choices. An initial one-dimensional design heuristic was insufficient. Sampled order-40 count products exceeded the budget. This does not exclude higher orders.

### Directed numerical proof

Multiply numerator and denominator by X^128. For t in 0 through 256, the positive exponential exp(t/512) is enclosed by its Taylor polynomial through degree 192 and that polynomial plus twice term 193. After the first omitted term the ratio is at most 1/388. The common scale 193! × 512^193 gives integer endpoints. Use the lower endpoint for positive summands and upper for negative summands in the lower sum. Reverse for the upper sum. The mass is strictly positive. Each first component lies strictly between 1/2 and 3/2, each other component strictly between −1/2 and 1/2. Their signs and any exact zeros are checked separately. Coordinatewise nearest BF16 minimizes squared ℓ2 error. The checker compares interval bounds on squared energy against 100 times the squared error, retaining the positive mass as a common factor. Integer square roots give the displayed enclosures. Printing decimal percentages would lose both signs.

## Why the highest matched degree is at most 44

The upper theorem concerns any **nonzero** integer polynomial p of degree at most 256 and coefficient ℓ1 norm at most 4,096. Its zero at 1 has multiplicity at most 45. Apply this to the difference of any two count histograms on these keys. If counts were identical at every key, fixed per-key signed sums would also imply identical targets. Here different decisions require different counts. The theorem makes no assertion about histograms paired with different signed sums.

Suppose (X−1)^46 divides p. Remove any leading power of X so the constant is nonzero. Throughout, R is an explicitly verified monic divisor and Q = p/R has integer coefficients. The proof uses the standard irreducibility of cyclotomic polynomials over the rationals and the product of algebraic conjugates as the norm.

1. **Derivative bounds.** Start R = (X−1)^46. At a primitive mth root ζ where R has multiplicity k, the kth derivative divided by k! satisfies p^[k](ζ) = R^[k](ζ) Q(ζ). Its absolute value is at most L × 2 × 64^k / k! for k positive, where L = 4,096. For k zero the bound is L. To see this, in Σ p_i binomial(i,k) ζ^i subtract any polynomial of degree below k from the binomial. The lower weighted moments vanish. Use the monic Chebyshev polynomial on [0,256], divided by k!, as the remainder. The absolute algebraic norm of R^[k](ζ) is the absolute determinant of multiplication by R^[k] modulo Φm. If that integer exceeds the pointwise upper bound raised to degree Φm, the algebraic integer Q(ζ) must be zero. Repeat these tests to obtain a degree-171 divisor. All 39 additions are in upper.json.
2. **The seventeenth root.** A primitive seventeenth root η has |Norm(η−1)| = 17. The coefficient sum of p is zero. Combine coefficients by exponent modulo 17. Positive and negative masses are each at most L/2, so the sum of the squared aggregates is at most L²/2. Discrete Parseval gives mean squared magnitude over the sixteen conjugates at most 17 L² / 32. The geometric mean cannot exceed the arithmetic mean. Since 17^92 > (17 L² / 32)^16, the factor (X−1)^46 forces Φ17 as well. This factor can be included after the first five dual tests since it is coprime to the other factors.
3. **Dual tests.** For a proposed additional factor Φm, write g_j for the coordinates of X^j mod Φm. Construct integer vectors U_i and S > 0 satisfying Σ R_i U_(i+j) = S g_j for every j from 0 through 256−deg R. The program verifies all these equalities. Thus Σ p_i U_i / S is precisely the coordinate vector of Q modulo Φm. Give a vector u the norm whose square is the average of |Σ u_i ζ^i|² over primitive mth roots. Its Gram entries are sums of primitive powers divided by degree Φm, computed by divisor recursion. The checker proves L max_i ‖U_i‖ < S by squaring. The triangle inequality forces the norm of the remainder below one. Hence the absolute algebraic norm of Q(ζ) is below one by the geometric mean bound. Integrality forces Q(ζ) = 0.
4. **Three projections.** One extra Φ3 is obtained with g_j = 2 if j ≡ r modulo three and −1 otherwise. For each r in 0,1,2 the scalar dual bound is L max_i |U_i| < 2S. This bounds the integer 3A_r − Σ A_s strictly between −2 and 2, where A_r sums coefficients of Q in that residue class. The three integers are congruent modulo three and sum to zero. They all vanish. Hence Φ3 divides Q.
5. **Contradiction.** After the indicated extra factors, deg R = 205. A final scalar dual with g₀ = 1 and every other g_j = 0 gives |Q(0)| < 1. The integer Q(0) must vanish, contradicting p(0) ≠ 0.

The dual design uses rational arithmetic and clipping to find certificates. Its optimality is irrelevant. Only the exact equalities and strict inequalities in prove_form establish a certificate. The recorded parts-per-million values are displays of squared ratios rounded down. The proof tests their full integer cross-products before reporting them.

## Limitations

This is a mathematical argument with executable certificate checks. It has not been formally verified in a proof assistant. The constructions do not establish an optimal order. No actual model or device was tested. The CPU experiment retains the inclusive 10% threshold, and real V72 stays on HOLD.
