# How many count moments can fail to distinguish two answers?

**The highest matched degree is between 38 and 41 when occupied keys and per-key signed sums coincide.** In the strongest exhibited pair, both inputs give exactly the same count moments of degrees 0 through 38 and identical nonzero rows. They also have the same closest BF16 words. One passes 10% and the other excludes every BF16 vector.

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

## Why the highest matched degree is at most 41

Suppose there are two distinct histograms of 2,048 rows on exactly the same occupied keys with identical count moments through degree 42. Form the nonzero integer difference polynomial
\(p(X)=\sum_{i=0}^{256}p_i X^i\)
after shifting keys by 128. The moment premise is equivalent to divisibility by \((X-1)^{43}\), since falling factorials span the same polynomial space. Remove any leading power of X, so p has a nonzero constant. The same divisibility remains. At least 44 coefficients must be nonzero, because the first s moments form an invertible Vandermonde system on s distinct indices for s ≤ 43. Thus at least 44 rows are common to the two **count** histograms. Consequently the coefficient ℓ1 norm is at most

    L = 2(2048 − 44) = 4008.

The theorem verified by upper.py rules out every nonzero integer polynomial of degree at most 256, ℓ1 norm at most 4,008 and order at least 43 at 1. Once counts and per-key signed sums coincide, the attention targets are identical. Equal support matters in the reduction to L.

### 1. A mandatory divisor

At every step R is a proved divisor with leading coefficient ±1 of p, hence Q = p/R has integer coefficients. Write Φm for the mth cyclotomic polynomial. We use its standard irreducibility over the rationals. If R has multiplicity k at a primitive root ζ of order m, then the kth derivative divided by k! satisfies

    p^[k](ζ) = R^[k](ζ) Q(ζ).

The absolute value of the left side is at most L for k = 0 and at most L × 2 × 64^k / k! otherwise. In the sum of p_i binomial(i,k) ζ^i, any polynomial of degree below k may be subtracted from the binomial because all lower derivatives vanish. Choose the monic Chebyshev polynomial on [0,256], divided by k!, as the remainder. The absolute algebraic norm of R^[k](ζ) is the absolute determinant of multiplication by R^[k] modulo Φm. If that integer exceeds the pointwise bound raised to degree Φm, the algebraic integer Q(ζ) must be zero. Starting at (X−1)^43, the 33 forced factors in upper.json give a divisor of degree 143.

### 2. Prime residue tests and Newton's identities

Let t = i − 128. At each listed stage, Φr already divides R to order k. Form the integer vector g whose jth entry sums h(i) p_i over i ≡ j modulo r. Its entries total zero because the weight has degree k < 43. At a primitive rth root ζ, we have

    Σ g_j ζ^j = ζ^k p^[k](ζ).

Indeed h(i) agrees with binomial(i,k) up to lower-degree terms, which vanish in this sum. For r = 7 the weight is integer because t³ ≡ t mod 6. Proving g = 0 forces one additional factor Φr of p. The checks apply to R itself and every column X^j R, 0 ≤ j ≤ 256 − deg R. They extend by linearity to p = RQ.

| r | k | h(i) | m | b | upper bound on positive mass n |
|---:|---:|---|---:|---:|---:|
| 11 | 1 | t | 161,051 | 2 | 1 |
| 17 | 0 | 1 | 289 | 11 | 6 |
| 19 | 0 | 1 | 361 | 7 | 5 |
| 7 | 3 | (t³ − 12289t)/6 | 40,353,607 | 4 | 4 |

For each column the script checks that g/m has integer entries, zero sum, and zero power sums modulo r in degrees 1 to b−1. Absorb the signs into two disjoint multisets of equal size n, one for the positive entries of g/m and one for the negative. Their common size is at most floor(L max |h| / (2m)). If n < b, Newton's identities recover all elementary symmetric functions from the power sums modulo r. Each division uses a nonzero integer below r. Their two monic polynomials are identical in this field, so they have the same roots with multiplicity. Disjointness forces both multisets to be empty.

For prime 7 the residual case n = 4 is enumerated by grouping all size-four multisets on seven residues by their three power sums. This leaves 21 disjoint pairs up to sign. Each is excluded by a linear certificate below.

For insight into the moduli, write p = (X−1)^43 Φr^k T, and 43−k = u(r−1)+b. The polynomial with coefficients g agrees with r^k (X−1)^(43−k) T modulo X^r−1. The equality holds at the primitive roots by the derivative formula and at one since both sides vanish. Write (X−1)^(r−1) = Φr + rB. In the expansion of the power u, all terms containing Φr vanish modulo X^r−1 since b > 0. Thus g is divisible by m = r^(k+u), and g/m as a polynomial is divisible by (X−1)^b modulo r because X^r−1 = (X−1)^r in that field.

### 3. The ninth roots

At the ninth-root step, use h(i) = t and group coefficients modulo nine. The same derivative identity applies because Φ9 already divides R exactly once. The checker verifies on every column that all entries of g are multiples of m = 59,049, their normalized values g/m are congruent to each other modulo three, and each triple with a common residue modulo three has sum zero. Since L × 128 < 9m, a nonzero common residue is impossible. Hence g is divisible by 3m. If nonzero, its only possible form is a pair +3m, −3m in one triple. The nine possibilities up to sign are excluded by linear certificates.

### 4. Linear certificates

With p = RQ, take N to be an upper bound on the degree of p. Choose a target g_j for each coefficient Q_j, from j = 0 through N−deg R. A dual certificate supplies integer vectors U_i and an integer S > 0 with

    Σ_i R_i U_(i+j) = S g_j     for each j.

It follows that Σ p_i U_i / S = Σ Q_j g_j. The code verifies every identity and bounds the norm of this expression by L max_i ‖U_i‖ / S. The exact scalar or vector tests are as follows.

- For a numbered root test m, take g_j to contain the coefficients of X^j modulo Φm. The norm is the root mean square of the represented polynomial over all conjugates. Its Gram entries are sums of primitive powers divided by degree Φm, computed by divisor recursion. The verified bound below one forces Q(ζ)=0 by integrality of the algebraic norm.
- A residue test uses the signs of the hypothesized g as a linear functional on the columns. Applied to p it would equal the ℓ1 norm of g. The strict bound is smaller than that norm, a contradiction.
- The three third tests use g_j = 2 when j ≡ r modulo three and −1 otherwise. The three hex tests multiply these entries by (−1)^j. If A_r denotes the corresponding ordinary or alternating sums of the Q_j in each class, the integer expressions 3A_r − Σ A_s lie in {−1,0,1}. All three are congruent modulo three and sum to zero, hence vanish. This forces Φ3 in the ordinary case and Φ6 in the alternating case.
- The four eight tests and two fourth tests separately bound each coordinate of Q modulo Φ8 and Φ4 by a number strictly below one. The second test does the same with Q(−1). Integer values must be zero.
- With deg R = 219, let E and F denote the sum and difference of the two endpoint coefficients of Q. For each true degree N from 250 through 256, both endpoints are nonzero integers. In all seven cases |F| < 2, so both endpoint signs agree. Flip the global sign if needed to obtain E ≥ 2. Except at N = 253 a direct test gives |E| < 2. At N = 253 let T be the sum of the two coefficients next to the endpoints. The verified bounds |E+2T| < 16 and |14E−2T| < 16 imply 6 < T < 7, impossible for an integer. For degree at most 249 the final bound |Q₀| < 1 contradicts the nonzero constant term.

The exact sequence of tests and forced factors is specified by run() in upper.py. Every additional factor is justified before the subsequent step. At the start of the linear proof the leading sign of R is set so its constant is +1.

The proof uses only exact identities and integer inequalities. Rational projection and clipping find the certificates. Their optimality is unnecessary. The numerical ratios displayed in upper.json are squared values rounded down for convenience. In each case the exact strict inequality is checked before reporting it.

## Limitations

The argument has executable certificate checks and still warrants independent review. It has not been formally verified in a proof assistant. The constructions do not establish an optimal order. No actual model or device was tested. The CPU experiment retains the inclusive 10% threshold, and real V72 stays on HOLD.
