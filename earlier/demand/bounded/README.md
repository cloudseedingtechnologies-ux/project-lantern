# How many count moments can fail to distinguish two answers?

**The highest matched degree is between 38 and 42 when occupied keys and per-key signed sums coincide.** In the strongest exhibited pair, both inputs give exactly the same count moments of degrees 0 through 38 and identical nonzero rows. They also have the same closest BF16 words. One passes 10% and the other excludes every BF16 vector.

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

## Why the highest matched degree is at most 42

Suppose there are two distinct histograms of 2,048 rows on exactly the same occupied keys with identical count moments through degree 43. Form the nonzero integer difference polynomial
\(p(X)=\sum_{i=0}^{256}p_i X^i\)
after shifting keys by 128. The moment premise is equivalent to divisibility by \((X-1)^{44}\), since falling factorials span the same polynomial space. Remove any leading power of X, so p has a nonzero constant. The same divisibility remains. At least 45 coefficients must be nonzero, because the first s moments form an invertible Vandermonde system on s distinct indices for s ≤ 44. Thus at least 45 rows are common to the two **count** histograms. Consequently the coefficient ℓ1 norm is at most

    L = 2(2048 − 45) = 4006.

The theorem verified by upper.py rules out every nonzero integer polynomial of degree at most 256, ℓ1 norm at most 4,006 and order at least 44 at 1. Once counts and per-key signed sums coincide, the attention targets are identical. Equal support matters in the reduction to L.

### 1. A mandatory divisor

At every step R is a proved monic divisor of p, hence Q = p/R has integer coefficients. Write Φm for the mth cyclotomic polynomial. We use its standard irreducibility over the rationals. If R has multiplicity k at a primitive root ζ of order m, then the kth derivative divided by k! satisfies

    p^[k](ζ) = R^[k](ζ) Q(ζ).

The absolute value of the left side is at most L for k = 0 and at most L × 2 × 64^k / k! otherwise. In the sum of p_i binomial(i,k) ζ^i, any polynomial of degree below k may be subtracted from the binomial because all lower derivatives vanish. Choose the monic Chebyshev polynomial on [0,256], divided by k!, as the remainder. The absolute algebraic norm of R^[k](ζ) is the absolute determinant of multiplication by R^[k] modulo Φm. If that integer exceeds the pointwise bound raised to degree Φm, the algebraic integer Q(ζ) must be zero. Starting at (X−1)^44, the 35 forced factors in upper.json give a divisor of degree 150.

### 2. Four prime residue checks

For prime r in 7, 11, 17 and 19, use the multiplicity k already proved for Φr. Let t = i − 128. Group the weighted coefficients h(i) p_i by residue class i modulo r, producing integer sums g_j. The choices are

| r | k | h(i) | ℓ1 bound B on g | modulus m | maximum repetitions |
|---:|---:|---|---:|---:|---:|
| 7 | 3 | (t³ − 12289t)/6 | 350,092,352 | 40,353,607 | 1 |
| 11 | 1 | t | 512,768 | 161,051 | 7 |
| 17 | 0 | 1 | 4,006 | 289 | 4 |
| 19 | 0 | 1 | 4,006 | 361 | 10 |

Each weight is integer and differs from binomial(i,k) by a polynomial of degree below k. The sum of g is zero by the order-44 premise. At a primitive rth root ζ, since p=(X−1)^44 Φr^k T for an integer polynomial T,

    G(ζ) = Σ g_j ζ^j = ζ^k p^[k](ζ) = r^k (ζ−1)^(44−k) T(ζ).

The last identity uses \((\zeta-1)\Phi_r'(\zeta)=r\zeta^{r-1}\). Write \(44-k=(r-1)u+b\) with \(0\le b<r-1\) and \(m=r^{k+u}\). Since \((X-1)^{r-1}-\Phi_r(X)\) has all coefficients divisible by r, the expression for G modulo Φr has a factor m times a polynomial divisible by \((X-1)^b\). Monic division shows that all g_j are congruent modulo m. For any common representative c, the polynomial with coefficients (g_j−c)/m is divisible by \((X-1)^b\) modulo r. Changing c adds a multiple of Φr, which also has this divisibility modulo r.

If all g_j are congruent modulo rm and unequal, their zero sum forces ℓ1 norm at least 2(r−1)m > B. Indeed if s entries equal their minimum, the deficit of those s entries below the mean is at least s(r−s)m. Hence this case gives g = 0. Otherwise, for any value repeated among the g_j, subtract it as c. The resulting polynomial modulo r is nonzero, of degree below r, and has order at least b at one. The Vandermonde argument in the prime field forces at least b+1 nonzero coefficients. Each original value can therefore occur at most r−1−b times.

The checker enumerates the necessary histograms by dynamic programming. Zero sum permits centered representatives c = t m/r with 0 ≤ t ≤ (r−1)/2 up to global sign. For each allowed value in [−B/2,B/2] congruent to c modulo m, choose its multiplicity within the stated bound. Positive and negative masses must agree and be at most B/2. The algorithm maximizes Σ g_j² over this relaxation. A value of −1 in upper.json means no solution. For 7, 11 and 17 there are none. For 19 the conservative maximum is 1,563,852.

Finally Parseval bounds the average squared magnitude over conjugates by r Σ g_j² / (r−1). If G(ζ) is nonzero, its absolute algebraic norm is at least \(r^{44+k(r-2)}\), and in particular at least \(r^{44}\). The exact arithmetic-geometric mean comparison in the checker contradicts even the latter lower bound. Thus G(ζ)=0, forcing one additional Φr for each of the four primes.

### 3. Linear certificates

With p = RQ, take N to be an upper bound on the degree of p. Choose a target g_j for each coefficient Q_j, from j = 0 through N−deg R. A dual certificate supplies integer vectors U_i and an integer S > 0 with

    Σ_i R_i U_(i+j) = S g_j     for each j.

It follows that Σ p_i U_i / S = Σ Q_j g_j. The code verifies every identity and bounds the norm of this expression by L max_i ‖U_i‖ / S. The exact scalar or vector tests are as follows.

- For a numbered root test m, take g_j to contain the coefficients of X^j modulo Φm. The norm is the root mean square of the represented polynomial over all conjugates. Its Gram entries are sums of primitive powers divided by degree Φm, computed by divisor recursion. The verified bound below one forces Q(ζ)=0 by integrality of the algebraic norm.
- The three hex tests use g_j = (−1)^j times (2 when j ≡ r modulo three and −1 otherwise), for each residue r. The scalar bound is below two. Thus if A_r is the sum of (−1)^j Q_j in that class, each integer 3A_r−Σ A_s lies in {−1,0,1}. All three are congruent modulo three and sum to zero, so all vanish. Hence Φ6 divides Q.
- The four eight tests separately bound every coordinate of Q modulo Φ8 below one in absolute value. Integer coordinates must be zero.
- After adding the forced factors, deg R = 215. For true degree N in {253,254,255,256}, Q₀ and Q_(N−215) are both nonzero integers. The dual tests bound the absolute value of their sum and their difference strictly below two. One of the two must have magnitude at least two. For degree at most 252 the final test gives |Q₀| < 1, also impossible.

The proof uses only exact identities and integer inequalities. Rational projection and clipping find the certificates. Their optimality is unnecessary. The numerical ratios displayed in upper.json are squared values rounded down for convenience. In each case the exact strict inequality is checked before reporting it.

## Limitations

The argument has executable certificate checks and still warrants independent review. It has not been formally verified in a proof assistant. The constructions do not establish an optimal order. No actual model or device was tested. The CPU experiment retains the inclusive 10% threshold, and real V72 stays on HOLD.
