# Tiny ticks and BF16 midpoint separation

**Claim.** In the oriented seven-bin model let m = |T| be any integer from
1 through 32, A = 2^149, X = exp(m/A). For one coordinate and an interior
boundary let s be the sum of two adjacent scaled BF16 words in the allowed
range. Write p_j = 2 N_j − s D_j and p(x) = sum p_j x^j for j = 0,...,6.
Either all p_j vanish or **|p(X)| > 2^-1831**. This is a finite
computer-assisted proof for every legal bank in this tick range.

Run `python3 -IBS smallproof/check.py` from the kit directory. There are
no external dependencies. The integer basis search in `search.py` is
offline work. The checker independently validates its output. No accuracy
or reduction guarantee from the search is assumed.

## 1. Convert to a short integer vector

Let J = 14! A^14 and W_j = J sum_{i=0}^{14} (jm/A)^i / i!. These are
integers. Since jm ≤ 192, the geometric remainder bound gives

    0 ≤ W_j/J − 1 < 2·192/A < 2^-140,
    0 ≤ J X^j − W_j ≤ 2·192^15/(15 A) < 2^-36.

Set K = 2^134. In each occupied bin q_j = 2 N_j / D_j lies in [−K,K],
as does s. Empty bins contribute zero. Thus ||p||₁ ≤ 2K sum D_j ≤ 2^295.
For a sharper bound, convexity in q gives |q−s| ≤ K − sq/K on this
interval by the chord through the endpoints. Multiplication by D_j and
summation show

    ||p||₁ ≤ (K − s²/K) sum D_j − (s/K) sum p_j
           ≤ 2^294 + |sum p_j|.

Suppose |p·W| ≤ R = 2^292. Then |sum p_j| ≤ R/J + 2^295·2^-140
< S = 2^156, hence ||p||₁ ≤ H = 2^294 + S. The sums of the positive
and negative magnitudes separately bound the corresponding Euclidean
norms. Squaring and adding yields

    ||p||₂² ≤ (||p||₁² + (sum p_j)²)/2.
    ||(p,p·W)||₂² ≤ U = (H² + S²)/2 + R².

## 2. Exclude every nonzero possibility

For each m the checker constructs seven rows b_i of the integer lattice
of (p,p·W). It verifies their last entries by exact multiplication and
the determinant of their first seven columns is ±1, so the rows form
a full basis. Let D be the Gram determinant and D_i the Gram determinant
after omitting row i. Both are positive. Projecting row i orthogonally
off the other six rows gives squared length D/D_i by the Gram determinant
volume formula. If (p,p·W) = sum c_i b_i then each c_i is an integer with

    c_i² D ≤ U D_i.

The checker establishes U D_i < D for all seven rows at m = 1,...,31.
All coefficients must therefore be zero. At m = 32 it establishes the
same for the last two rows and U D_i < 4D for the first five. It tests
all 3^5 − 1 = 242 nonzero possibilities with c_i in {−1,0,1}. Every one
violates ||p||₁ ≤ H or |p·W| ≤ R. These tests use integer determinants
and comparisons throughout.

Thus nonzero p satisfies |p·W| > R. The truncation error in J units is
at most 2^295·2^-36 = 2^259. Consequently

    |p(X)| > (2^292 − 2^259) / J > 2^-1831.

## 3. Consequence for fixed weights

Any weights with |L_j/2^2240 − X^j| < 2^-2185 perturb each normalized
midpoint slack by less than 2^-1890. Nonzero slacks preserve their sign
and have approximate magnitude greater than 2^-1889. Identically zero
polynomials remain exact ties, handled by nearest-even rounding. Both
true and approximate weights are positive, so outer neighbors beyond
±1 can be ignored. This proves nearest rounding, independently of the
degree-12 feasibility test. The proof also gives exact nearest decisions
directly from W, since the error there is below the proved integer gap.

At m = 32 the first basis row supplies an arbitrary integer polynomial
with ||p||₁ < 2^295 and 0 < |p(X)| < 2^-1895. The checker verifies this
with degree 20 and a geometric tail. The polynomial need not come from
legal BF16 rows. It demonstrates why the input range matters here.
