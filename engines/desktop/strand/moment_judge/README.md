# Independent check of the scalar count-moment bound

**Exact moments of degrees 0 through 41 uniquely determine the 257 counts of any 2,048-row stream on keys −128 through 128.** Occupied keys can differ. Two physical examples agree through degree 38 with identical per-key value sums and the same nearest signed BF16 words, yet their 10% decisions disagree. The highest possible matched degree for such a disagreement is therefore between 38 and 40 inclusive. Degrees 39 and 40 remain open here.

This is an independent numerical and mathematical audit of the synthetic scalar question. It gives a computer-assisted proof using exact integer arithmetic. No proof assistant was used. The claim assumes exact integer moments. There is no reconstruction algorithm or claim that 42 rounded moments replace counts in a working reader. With equal per-key signed sums, equal counts imply identical attention targets. Without the sums, counts alone cannot do that.

## Replay

Run from this folder on a CPU with standard Python 3.12 or 3.13.

    set -o pipefail
    sha256sum -c SHA256SUMS
    python3 -IBS check.py | cmp - receipt.json

No external project, network, accelerator or installation is required. The program reads only its three pinned data files and writes JSON to standard output. Codex Cloud on Debian 13 x86-64 produced identical receipts with CPython 3.12.14 and 3.13.5 on one CPU. The 13 negative controls include an equality mistaken for strict exclusion, an altered unexplored coefficient, a missing subtree and a one-unit change to a relative-error enclosure. Nearby strict examples must pass.

## Evidence and independence

The source package is mass_peer/general, SHA-256 of its SHA256SUMS file

    f7e2ab5a2f1b2b5761fbb83207a0ad697b4b648ad671bde6aa5b6d5974b24119

The two original data files witnesses.json and certificate.json are copied unchanged. The original upper.json digest is d6fede363919445c3680e0a16d1bdf5e92c0e67769ce4c0f3004c6cb9f6d0e04. That file summarizes the search. Its printed ratios and visit counts alone are insufficient to verify the inequalities. The original code regenerates its witnesses. This package instead includes the integer data needed to check each step directly in duals.json.xz.

The producer and checker share the mathematical approach and explicit examples. I captured suggested directions during a separate execution of the inspected, digest-pinned producer, in memory, while confirming the same upper.json object. I transformed the directions into a smaller certificate. The independent checker imports no code from the producer and does not assume that any supplied direction, optimizer, or search result is correct. It uses a direct product of conjugates for initial norms, a fresh enumeration for the small residues, exact scalar inequalities throughout, and full-length endpoint coefficient vectors. The endpoint proof needs neither orthogonality nor the producer's clipping heuristic.

## Why the histogram is unique

For the difference of the two histograms put

    p(X) = Σ p_i X^i,   i = k + 128.

The degree is at most 256 and the coefficient absolute sum is at most L = 4,096. Moment equality through degree 41 implies p is divisible by (X−1)^42, since the falling factorials span the same space as ordinary powers and translation preserves degree. Removing a possible monomial factor leaves these properties unchanged. If p is nonzero, its two endpoint coefficients are now nonzero. It has at least 43 nonzero coefficients by the Vandermonde determinant on their distinct exponents. The rest of the proof rules out such a p.

### Mandatory cyclotomic factors

Write R for a proved monic divisor and Q = p/R. The quotient has integer coefficients. Initially R = (X−1)^42. For a primitive m-th root ζ having multiplicity k in R, the divided derivative satisfies p^[k](ζ) = R^[k](ζ) Q(ζ). In ζ^k p^[k](ζ) the weights are binomial(i,k). Any polynomial of degree below k contributes zero. For k > 0, replace the weights by the monic Chebyshev polynomial on [0,256] divided by k!, with supremum 2·64^k/k!. At k = 0 the weight is one.

The checker multiplies R^[k](X^a) over the reduced residue classes a modulo m, reducing the result modulo Φ_m. It obtains a nonzero integer. Its absolute value exceeds the corresponding bound on |p^[k]| raised to the number of conjugates. A nonzero algebraic integer Q(ζ) would have absolute norm at least one. This forces Q(ζ) = 0 and contributes a factor Φ_m by cyclotomic irreducibility. The 33 strict tests yield degree 142.

### Residue and coefficient tests

For selected r and k equal to the current multiplicity, set g_j = Σ h(i) p_i over i congruent to j modulo r. The kth forward difference of each chosen h is identically one. Thus h differs from binomial(i,k) by lower degree terms. For primitive ζ of order r, Σ g_j ζ^j = ζ^k p^[k](ζ). Proving every g_j zero adds a factor Φ_r.

The checker computes the residue vector of every column X^j R. It verifies divisibility by the given scale m and all linear congruences on those columns. They hold for every integer combination. For a = g/m the absolute sum is at most floor(L max|h| / m), with the numerator decreased by one if fewer than 43 indices attain the maximum. In the latter case equality is impossible by support. Each vector sums to zero.

| r | k | m | Constraint on a | Cases up to sign |
|---:|---:|---:|---|---:|
| 17 | 0 | 289 | powers 1 to 9 vanish mod 17 | 0 |
| 19 | 0 | 361 | powers 1 to 5 vanish mod 19 | 0 |
| 11 | 1 | 161,051 | zero sum | 55 |
| 7 | 3 | 40,353,607 | powers 1 and 2 vanish mod 7 | 105 |
| 5 | 4 | 1,220,703,125 | power 1 vanishes mod 5 | 15 |
| 9 | 1 | 59,049 | triples by residue mod 3 sum to zero and agree within each triple mod 3, with class residues summing to zero mod 3 | 36 |
| 8 | 1 | 65,536 | opposite halves, parity repeats every two | 8 |
| 10 | 0 | 400 | opposite halves, alternating first half has zero sum and zero first two power sums mod 5 | 0 |

At 17 and 19 the positive and negative multisets have equal size at most seven and five respectively. Newton's identities determine their elementary symmetric functions over the prime field since the size is less than the characteristic. They have identical elements including multiplicity, contradicting disjointness unless empty. At 10 it suffices to enumerate the alternating first half. The other small cases use direct enumeration of every disjoint pair of multisets of allowed size.

For each nonzero pattern s = sign(a), applying the functional s to g would give m Σ |a_i|. For Q_j the corresponding coefficient f_j is computed directly on column X^j R. Each linear certificate supplies an integer vector U and scale T > 0 such that

    Σ_i R_i U_(i+j) = T f_j    for every j,
    L max |U_i| < T c.

Consequently |Σ f_j Q_j| = |Σ U_i p_i|/T < c. For a residue case the threshold c is exactly m Σ |a_i|, ruling it out. The checker also applies these inequalities to the following quotient coefficients.

- A strict bound below one on |Q(−1)| forces Φ₂. Separate bounds below one on both coordinates of Q(i) force Φ₄.
- For the three ordinary residue sums A_j of Q modulo 3, all 3 A_j − Σ A_l have magnitude below two. They are integers, sum to zero and agree modulo three. Thus all are zero, forcing Φ₃. For the alternating sums, the same argument forces Φ₆.
- Put a = Q(−1), b + ic = Q(i). Bounds below two on all |a ± b| and |a ± c| give |a| ≤ 1. If |a| = 1 then b = c = 0, contradicting a ≡ b+c modulo two. This yields another Φ₂.

All scalar identities and strict bounds in the 238 certificates pass. The exact order is in force(). The resulting reciprocal R has degree 223 and absolute sum 21,600. This handles degrees below 224 immediately.

### Complete endpoint proof

Let N be the true degree of p, with 224 ≤ N ≤ 256 and n = N−223. Because R is reciprocal, for s = ±1,

    x = p + s reverse(p) = R [Q + s reverse(Q)].

Choose s so the absolute constant term of the bracket is at least two, which is possible because the two integer endpoints of Q are nonzero. Negate p if needed. Then x has absolute sum at most 8,192 and is a sum of columns

    b_j = R (X^j + s X^(n−j))

with integer coefficients t_j and t_0 ≥ 2. Use j < n/2, plus j = n/2 for even n and positive sign. In the last case the basis includes the central factor of two, and t_j is the original central coefficient of Q.

At every prefix of length h, one or two supplied integer vectors y are expanded to all N+1 entries. The checker computes c_j = y · b_j and verifies c_j = 0 for j > h and c_h ≠ 0. Every possible continuation must satisfy

    |Σ_(j<h) c_j t_j + c_h t_h| ≤ 8,192 max |y_i|.

Exact ceiling and floor division give a closed interval of possible integers. The checker intersects the intervals, then visits **every** remaining integer in increasing order. It rejects incomplete traversals, a surviving full assignment, unverified later coordinates, unused vectors and missing degree or sign cases. All 66 trees terminate after 397 nodes using 770 vectors. No complete assignment remains. This proves the upper bound.

### How the certificate was shortened

For each linear test the tape records a label, degree, scale exponent and the middle deg R entries of U. They were rounded from the original dual scaled by a power of two. The checker recovers the exterior entries using R's unit leading and constant coefficients. It recomputes the dot product for every shift and checks the strict norm bound on all 257 entries from scratch.

In a producer pruning direction, remove the projections onto the span of all yet-undetermined columns. This yields an inequality directly on the previous split. Normalize trial vectors, round to integers, adjust the affected edge entries to annihilate later columns, then retain the strongest available lower and upper constraints at each node. A pilot at 32 bits did not resolve every branch. At 40 bits this generated a sufficient set. Only the final integer equations matter. Each tree stores N, sign, a list of half-vectors and a depth-first list of vector indices for each split. No computed cutoff or assumed number of surviving children is trusted.

### Lower witnesses and BF16 decision

Each of the three original constructions is reconstructed byte for byte, including all zero-valued rows. For common counts c_k the absolute signed sum in a lane is at most 128 c_k. Fill successive rows by signed chunks of at most 128. Only the remaining zero-valued rows differ. All six raw SHA-256s match. Repeated exact polynomial division verifies the first unequal moments at degrees 37, 38, 39 respectively.

At q = 1, in units of the smallest positive BF16, write Y = N/D with N = 2^126 times the weighted sums and D the positive weighted count. Translate all key indices by 128, which cancels in the ratio. Enclose exp(1/512) by the 100th Taylor partial sum and that sum plus one reciprocal of 100! · 512^100. The positive omitted tail is smaller than this allowance by a geometric series. Directed multiplication on a 768-bit binary grid encloses every power through 256.

All targets have nearest words 0001 0000 0000 0000. The checker uses the equivalent test ||99N−100DZ||² ≤ 100 D² at Z = (1,0,0,0). Each A passes strictly. Each B fails strictly even at the nearest BF16 point, excluding every other BF16 vector. Separate interval squaring verifies both ends of every previously reported error enclosure, including the tiny decision gap around 10%. A 10% equality would count as a pass. The moment obstruction does not rule out a sound abstention.
