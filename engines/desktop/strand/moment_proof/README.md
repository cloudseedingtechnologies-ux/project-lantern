# How many count moments can fail to distinguish two answers?

**The highest matched degree is between 38 and 40 when per-key signed sums coincide, even if occupied keys can differ.** In the strongest exhibited pair, both inputs give exactly the same count moments of degrees 0 through 38 and identical nonzero rows. They also have the same closest BF16 words. One passes 10% and the other excludes every BF16 vector.

This is an exploratory post-reveal result on synthetic scalar attention. It is separate from any scored draw. There is no claim that order 39 is optimal, that a particular implementation sees only these summaries, or that the example describes the frequency of a failure.

## Reproduce

From this directory, use standard CPython 3.12 or 3.13 on a CPU. No installation, network, accelerators, or special packages are needed.

    sha256sum -c SHA256SUMS
    python3 -IBS check.py

For separate inspection, the first command below writes six physical streams into a new directory outside the package. The second repeats the upper-bound proof. Both print JSON to stdout.

    python3 -IBS proof.py --save ../fresh-wires
    python3 -IBS upper.py

Compare the output to certificate.json and upper.json. The complete integer construction is in witnesses.json. Counts are ordered by increasing key from −128 through 128. The four lane arrays are the common signed sums. Every saved stream is 20,480 bytes with 2,048 rows of five signed little-endian 16-bit ticks in [−128,128]. The checks include ten deliberate errors covering physical rows and upper-bound certificates. The verifier uses arbitrary-precision host integers outside any proposed hardware budget.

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

## Why the highest matched degree is at most 40

Suppose there are two distinct histograms of 2,048 rows on keys from −128 to 128 with identical count moments through degree 41. Form the nonzero integer difference polynomial
\(p(X)=\sum_{i=0}^{256}p_i X^i\)
after shifting keys by 128. The moment premise is equivalent to divisibility by \((X-1)^{42}\), since falling factorials span the same polynomial space. Remove any leading power of X, so p has a nonzero constant. The same divisibility remains. At least 43 coefficients must be nonzero, because the first s moments form an invertible Vandermonde system on s distinct indices for s ≤ 42. Independently, the coefficient ℓ1 norm is bounded by the sum of the two row counts, regardless of occupied support.

    L = 2 × 2048 = 4096.

The theorem verified by upper.py rules out every nonzero integer polynomial of degree at most 256, ℓ1 norm at most 4,096 and order at least 42 at 1. Once counts and per-key signed sums coincide, the attention targets are identical. This also gives a uniqueness theorem for histograms on this finite grid. Exact count moments through degree 41 suffice to determine all 257 counts. No claim is made about efficient reconstruction or numerically rounded moments.

### 1. A mandatory divisor

At every step R is a proved monic divisor of p, hence Q = p/R has integer coefficients. Write Φm for the mth cyclotomic polynomial. We use its standard irreducibility over the rationals. If R has multiplicity k at a primitive root ζ of order m, then the kth derivative divided by k! satisfies

    p^[k](ζ) = R^[k](ζ) Q(ζ).

The absolute value of the left side is at most L for k = 0 and at most L × 2 × 64^k / k! otherwise. In the sum of p_i binomial(i,k) ζ^i, any polynomial of degree below k may be subtracted from the binomial because all lower derivatives vanish. Choose the monic Chebyshev polynomial on [0,256], divided by k!, as the remainder. The absolute algebraic norm of R^[k](ζ) is the absolute determinant of multiplication by R^[k] modulo Φm. If that integer exceeds the pointwise bound raised to degree Φm, the algebraic integer Q(ζ) must be zero. Starting at (X−1)^42, the 33 forced factors in upper.json give a divisor of degree 142.

### 2. Prime residue tests and Newton's identities

Let t = i − 128. At each listed stage, Φr already divides R to order k. Form the vector g whose jth entry sums h(i) p_i over i ≡ j modulo r. Its entries total zero because the weight has degree k < 42. At a primitive rth root ζ,

    Σ g_j ζ^j = ζ^k p^[k](ζ).

Indeed h(i) agrees with binomial(i,k) up to lower-degree terms, which vanish in this sum. Proving g = 0 forces one additional factor Φr of p. All linear tests apply to R itself and every column X^j R, 0 ≤ j ≤ 256 − deg R. They extend by linearity to p = RQ.

| r | k | h(i) | m | b | maximum mass n | cases left |
|---:|---:|---|---:|---:|---:|---:|
| 17 | 0 | 1 | 289 | 10 | 7 | 0 |
| 19 | 0 | 1 | 361 | 6 | 5 | 0 |
| 11 | 1 | t | 161,051 | 1 | 1 | 55 |
| 7 | 3 | (t³ − 12289t)/6 | 40,353,607 | 3 | 4 | 105 |
| 5 | 4 | (t⁴ − 2t³ − 16393t² + 2t)/24 − c | 1,220,703,125 | 2 | 2 | 15 |

The cubic weight is integral since t³ ≡ t mod 6. The quartic equals binomial(t+1,4) minus an integer multiple of t² and a constant c. The code centers the range by setting c to the floor of the midpoint of the extrema over all 257 indices.

For each column the checker verifies that g/m has integer entries, zero sum and zero power sums modulo r through degree b−1. Absorb the signs into two disjoint multisets of equal size n, one for the positive entries of g/m and one for the negative. Their size is at most floor(L max |h| / (2m)). When n < b, Newton's identities recover all elementary symmetric functions from the power sums modulo r. Each division uses an integer from 1 through n, below r. The multisets have the same monic polynomial and hence the same roots with multiplicity. Disjointness forces them both to be empty.

For n ≥ b the checker groups all size-n multisets by their first b−1 power sums and keeps every disjoint pair within each group. The table gives the number of cases up to sign to rule out with linear certificates.

For insight into the moduli, write p = (X−1)^42 Φr^k T, and 42−k = u(r−1)+b. The polynomial with coefficients g agrees with r^k (X−1)^(42−k) T modulo X^r−1. The equality holds at the primitive roots by the derivative formula and at one since both sides vanish. Write (X−1)^(r−1) = Φr + rB. In the expansion of the power u, all terms containing Φr vanish modulo X^r−1 since b > 0. Thus g is divisible by m = r^(k+u), and g/m as a polynomial is divisible by (X−1)^b modulo r because X^r−1 = (X−1)^r in that field.

### 3. Three composite moduli

The same derivative identity applies. The checker verifies the following necessary divisibility and linear relations on every column of the current R. In each case a = g/m is integral and its ℓ1 norm is at most floor(L max |h| / m).

**Nine.** Use h(i) = t and m = 59,049. Each triple at indices j, j+3, j+6 sums to zero and has a common residue modulo three. The three residues also sum to zero modulo three. The norm bound is eight. If all three residues vanish, a nonzero a must consist of +3 and −3 in the same triple, giving nine choices up to sign. If all three residues are nonzero the norm would be at least nine. Otherwise the residues are a permutation of 0, 1, −1. Each nonzero triple has norm at least four, forcing precisely (1,1,−2) and (−1,−1,2) up to permutation. That gives 27 further choices up to overall sign.

**Eight.** Use h(i) = t and m = 65,536. The second half of a is the negative of the first, and elements two places apart have the same parity. The usual bound on the full norm gives eight. Equality would require every occupied coefficient of p to lie where |h| is 128. Only two indices do, whereas at least 43 coefficients must be nonzero. The full norm is therefore strictly below eight, and the first half has norm at most three. Enumerating the four entries in [−3,3] under these conditions leaves eight nonzero cases up to sign.

**Ten.** Use h(i) = 1 and m = 400. Again the second half is the negative of the first. Let b_j = (−1)^j a_j for j from 0 through 4. The b_j sum to zero and their first and second power sums vanish modulo five. The common positive and negative mass of b is at most floor(L / (4m)) = 2. Newton's identities modulo five force b = 0.

### 4. Linear certificates

With p = RQ, take N to be an upper bound on the degree of p. Choose a target g_j for each coefficient Q_j, from j = 0 through N−deg R. A dual certificate supplies integer vectors U_i and an integer S > 0 with

    Σ_i R_i U_(i+j) = S g_j     for each j.

It follows that Σ p_i U_i / S = Σ Q_j g_j. The code verifies every identity and bounds the norm of this expression by L max_i ‖U_i‖ / S. The exact scalar or vector tests are as follows.

- For a numbered root test m, take g_j to contain the coefficients of X^j modulo Φm. The norm is the root mean square of the represented polynomial over all conjugates. Its Gram entries are sums of primitive powers divided by degree Φm, computed by divisor recursion. The verified bound below one forces Q(ζ)=0 by integrality of the algebraic norm.
- A residue test uses the signs of the hypothesized g as a linear functional on the columns. Applied to p it would equal the ℓ1 norm of g. The strict bound is smaller than that norm, a contradiction.
- The three third tests use g_j = 2 when j ≡ r modulo three and −1 otherwise. The three hex tests multiply these entries by (−1)^j. If A_r denotes the corresponding ordinary or alternating sums of the Q_j in each class, the integer expressions 3A_r − Σ A_s lie in {−1,0,1}. All three are congruent modulo three and sum to zero, hence vanish. This forces Φ3 in the ordinary case and Φ6 in the alternating case.
- The two fourth tests bound the two coordinates of Q modulo Φ4 separately below one in absolute value. Both integer coordinates vanish.
- At degree 220 put a = Q(−1) and Q(√−1) = b + c√−1. Four tests prove |a ± b| < 2 and |a ± c| < 2. If a is nonzero it must have magnitude one, so b = c = 0. But a ≡ b+c modulo two, a contradiction. Thus Φ2 divides Q.

The exact sequence matters. After the initial degree-142 divisor, apply the prime tests for 17, 19, 11 and 7. Apply the third tests, then the prime-5 test, the ninth-root test, both fourth tests and the eighth-root test. Apply the numbered test for 2, the tenth-root test, a scalar bound |Q(−1)| < 1 for another Φ2, the hex tests, then the third tests again. The four paired tests at degree 220 give another Φ2, then both fourth tests give another Φ4. The final divisor R has degree 223, is reciprocal, and has coefficient ℓ1 norm 21,600. All 238 certificate identities and strict inequalities are recomputed. The sequence and R are recorded in upper.json.

### 5. Finite integer check of the remaining endpoints

Let N be the true degree of p after removing any initial power of X, and n = N − 223. If n < 0 then divisibility fails. At n = 0 the constant integer quotient gives norm at least 21,600. For n ≥ 1, write Q* for the reversal of Q and p* for that of p. Since R is reciprocal,

    x = p + s p* = R (Q + s Q*)           for s = ±1.

The sum and difference of the two nonzero integer endpoints of Q cannot both have magnitude below two. Choose s to make the constant of Q + s Q* have magnitude at least two. Negating p if necessary, take it positive. The vector x has norm ℓ1 at most B = 2L = 8,192.

Let b_j be the coefficient vector of R (X^j + s X^(n−j)) for j < n/2. If n is even and s = +1 also include j = n/2. Then x = Σ t_j b_j with t_j integers and t₀ ≥ 2. Away from the center t_j = Q_j + s Q_(n−j). At a central index the basis already doubles the term, so take t_j = Q_j. The implementation stores one half of each vector. The inner product counts paired coordinates twice and any central coordinate once.

Orthogonalize the b_j in reverse order by exact integer operations, obtaining nonzero orthogonal u_j with C_ji = ⟨u_j,b_i⟩ zero for i > j and C_jj > 0. These identities are verified explicitly. Put q_j = ⟨u_j,u_j⟩ and d_j = B ‖u_j‖∞. Necessarily

    c_j = ⟨u_j,x⟩ = Σ_(i≤j) C_ji t_i,       |c_j| ≤ d_j.

Once the first j integers are fixed, this gives the complete closed integer interval for t_j. An empty interval ends that branch.

To reject a partial prefix of length h, choose a trial integer vector y. Orthogonality and the fact that x lies in the span of the u_j give the necessary inequality

    Σ_(j<h) c_j ⟨y,u_j⟩/q_j
       ≤ B ‖y‖∞ + Σ_(j≥h) d_j |⟨y,u_j⟩|/q_j.

The left side is rounded down termwise and the right side rounded up. A strict violation rules out every completion. The routine prune proposes y using finite dyadic projection and clipping. The separate proves function checks the displayed bound with exact integers. Failure to find a certificate only causes further branching. Any full integer assignment must be checked by its exact ℓ1 norm.

Both signs at all 33 degrees from 224 through 256 exhaust the possibilities. The replay visits 2,406 nodes in 66 trees. A strict certificate ends 2,009 nodes. The rest branch or have empty integer intervals. No complete assignment survives. A separate negative control deliberately supplies a small, feasible example to verify that the checker flags a surviving assignment.

The proof uses only exact identities and integer inequalities. Rational projection and clipping find the certificates. Their optimality is unnecessary. The numerical ratios displayed in upper.json are squared values rounded down for convenience. In each case the exact strict inequality is checked before reporting it.

## Limitations

The argument has executable certificate checks and still warrants independent review. It has not been formally verified in a proof assistant. The constructions do not establish an optimal order. No actual model or device was tested. The CPU experiment retains the inclusive 10% threshold, and real V72 stays on HOLD.
