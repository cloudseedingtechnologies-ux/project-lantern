# A short prime-root argument for the count obstruction

This is an independent replacement for the four prime-residue steps in the order-44 exclusion. The existing determinant and linear certificate arguments are unchanged. All indices i belong to 0 through 256, with t = i − 128. Let P be an integer polynomial with coefficient ℓ1 norm at most L, divisible by (X−1)^d Φr^k for a prime r and d > k. The goal is to force one additional factor Φr.

Choose a polynomial h(i) of degree k with leading coefficient 1/k!, integer at integer indices here. Put H = max |h(i)|. Define G(X) by combining coefficients of h(i) P_i modulo r in the exponent. At a primitive rth root ζ,

    G(ζ) = ζ^k P^[k](ζ) = r^k (ζ−1)^(d−k) T(ζ),

where P=(X−1)^d Φr^k T and P^[k] is the kth derivative divided by k!. The first equality follows by subtracting the lower-degree difference between h and binomial(i,k). The second uses (ζ−1) Φr′(ζ) = r ζ^(r−1). Both sides vanish at 1 by d > k. Thus the identity also holds as a congruence modulo X^r−1.

Write d−k = u(r−1)+b, 1 ≤ b ≤ r−2. For prime r there is an integer polynomial B with (X−1)^(r−1) = Φr + rB. On expanding the power u, every term containing Φr vanishes modulo X^r−1 because of the spare factor X−1. It follows that G is coefficientwise divisible by m=r^(k+u) and

    G/m ≡ (X−1)^b B^u T   modulo X^r−1.

In the field of r elements, X^r−1=(X−1)^r. The integer coefficients of G/m have zero total and give two multisets of equal size n, with each index repeated according to its positive or negative mass. Their power sums agree modulo r through degree b−1 and

    n ≤ floor(L H / (2m)).

If this bound is less than b, Newton's identities recover all n elementary symmetric functions modulo r. Division by 1 through n is legal because n < b < r. The corresponding monic polynomials have identical roots with multiplicities. The two multisets were disjoint, so both are empty. Hence G=0. Since ζ−1 is nonzero, Φr divides T, as required.

## Application at order 44

With d=44 and L=4,006, each line proves the next prime factor once the recorded starting multiplicity k is known.

| r | k | h(i) | H | m | b | upper bound on n |
|---:|---:|---|---:|---:|---:|---:|
| 7 | 3 | (t³ − 12289t)/6 | 87,392 | 40,353,607 | 5 | 4 |
| 11 | 1 | t | 128 | 161,051 | 3 | 1 |
| 17 | 0 | 1 | 1 | 289 | 12 | 6 |
| 19 | 0 | 1 | 1 | 361 | 8 | 5 |

The cubic weight is integral since t³ ≡ t modulo six and 12289 ≡ 1 modulo six. Its leading coefficient is 1/6. The integer bound on H can be checked by evaluating all 257 indices.

## Where it stops

At order 43 the rows for 11, 17 and 19 still give strict inequalities, now with b equal to 2, 11 and 7 respectively. At order 42 the rows for 17 and 19 still work with b equal to 10 and 6. For prime 7 at order 43, b becomes four, exactly the size bound. For example {0,3,5,5} and {1,1,2,2} have identical first three power sums modulo seven. Matching those residues alone cannot force another factor. At order 42, prime 11 also reaches equality with b=1. Failure of this lemma to settle a case is not a physical counterexample.

This proof uses exact integer arithmetic and ordinary prime-field polynomial identities. It does not replace the remaining independent checks for an order bound.
