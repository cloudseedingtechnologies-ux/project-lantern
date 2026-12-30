# An exact fallback for seven bins

This is a self-contained termination argument and an independent research referee. It assumes arbitrary integer precision with enough resources for each finite operation. It gives no practical uniform latency or small-width bound. An actual implementation must report a resource failure separately from mathematical impossibility.

Run from the extracted kit root.

    python3 -IBS ref/test_full.py | cmp - ref/FULL_TEST.json

The API `from ref.full import solve` takes `solve(rows, T)` and returns the tuple of 64 nearest-even BF16 words, whether that output passes, and the largest visited fractional exponent p. The last number measures a dyadic scale, not the number of arithmetic bits. There are much wider intermediates. No input, gate, prior referee or proposed word is imported by full.py.

## Exact decision polynomials

Let A = 2^149 and let T be an integer with |T| ≤ A. Each record (j,b,v,c) has integer j in [−144,0], integer b in [0,6], a 64-vector of finite BF16 words of magnitude at most 1 and a positive integer count c. Total count belongs to [1,65536].

Set u = |T|, X = exp(u/A). Use bin b for T positive, 6−b for T negative, and 0 for T zero. This change of orientation multiplies all weights by a common factor. Express every coordinate and candidate word in units of 2^−133, so they are integers of magnitude at most 2^133. For each bin accumulate the coefficients of D and N by summing c·2^(144+j) times (1,v). The desired vector is N(X)/D(X) and D is positive.

The only required signs are those of

- 2Nᵢ − (z₁ + z₂)D, across adjacent BF16 midpoints, and
- M = Σ Nᵢ² − 100 Σ (Nᵢ − zᵢD)², for the nearest candidate z.

For the coefficient ℓ₁ norm, ‖D‖₁ ≤ 2^160 and ‖Nᵢ‖₁ ≤ 2^293. Thus every midpoint polynomial has norm ≤ 2^295. The margin has norm ≤ 64(2^586 + 100·2^588) = 401·2^592 < 2^601. Degrees are at most twelve. We form M by evaluating the integer polynomial at 2^608 and recovering the 13 signed digits in [−2^607,2^607). The strict height bound proves uniqueness even when consecutive digits have different signs.

For T = 0 the decision reduces to an integer constant. Otherwise a sign polynomial is exactly zero at X if and only if every coefficient vanishes, as proved below. This settles exact midpoint ties by even parity and includes equality at the 10% cutoff. A zero target requires zero, including signed-zero normalization. Nearest rounding separately minimizes every squared coordinate error. A BF16 answer exists exactly when this nearest vector passes.

## Elementary separation, including exact ties

Let P be a nonzero integer polynomial of degree at most 12 and coefficient norm H < 2^601. For u > 0, divide out any initial power of X. Since X ≥ 1 it suffices to lower-bound the absolute value of the remaining polynomial. Denote it by Σ cⱼ Xʲ with c₀ nonzero and degree d. Nonzero constants need no argument. For 1 ≤ d ≤ 12 set

    C = (Ad)^(d+1)                       β = |c₀| A u d!
    n = 1 + β ceil(6C/β)                 L = (d+1)n − 1
    rⱼ = ju/A
    f(x) = (Ax)^(n−1) ∏_{j=1}^d (Ax−ju)^n / (n−1)!
    F(x) = Σ_{k=0}^L f^(k)(x).

At each rⱼ, the numerator of f in the local coordinate x−rⱼ has integer coefficients. Derivatives of orders below n−1 vanish, and orders at least n are integer multiples of n because k!/(n−1)! is. Only r₀ contributes at order n−1. Hence the integer

    J = Σ cⱼ F(rⱼ) ≡ c₀ A^(n−1) ((−u)^d d!)^n   (mod n)

is nonzero because gcd(n,β) = 1. No primality assumption is needed. Since F−F′ = f, integrate the derivative of −exp(rⱼ−x)F(x) to obtain

    exp(rⱼ)F(0) − F(rⱼ) = ∫₀^{rⱼ} exp(rⱼ−x) f(x) dx.

On the integration domain each linear factor has magnitude at most Ad. Length is at most d, and exp(rⱼ) ≤ 3^d. Thus

    |F(0) P(X) − J| ≤ H·3^d C^n / (n−1)! ≤ H·3^d C·2^(−(n−1)) < 1/2.

Indeed m! ≥ (m/e)^m by integrating log x up to m, m=n−1 ≥ 6C and e < 3. For the last inequality use 2^298 ≤ C < 2^1989, 3^d < 2^20, H < 2^601. Therefore |P(X)| > 1/(2|F(0)|). By multiplying coefficient norms of the linear factors,

    |F(0)| ≤ L! [A(d+1)]^L ≤ [L A(d+1)]^L.

Here β < 2^928, n ≤ 1+6C+β < 2^1992, L < 2^1996, and A(d+1) < 2^153. Thus the last power is below 2^(2^2008). The conservative uniform lower bound for the original nonzero polynomial is

    |P(exp(u/A))| > 2^(−2^2009).

This extremely loose estimate is used only to show mathematical termination. It does not make a 2^2010-bit scale practical.

## Directed arithmetic and stopping

At precision p take S=2^p. Choose m ≥ 1 with (m+1)! ≥ 2S. Evaluate the degree-m exponential Taylor sum at u/A by downward Horner rounding on grid 1/S. Its omitted tail is at most 2/(m+1)! ≤ 1/S. The sum of downward rounding errors in ticks is below Σ 1/j! < 3. Thus the integer approximation Z₁ has error below 4 ticks, one-sided. Build Z₀=S and Zⱼ=⌊Zⱼ₋₁ Z₁/S⌋ for j ≥ 2. The tick errors eⱼ obey

    e₁ < 4,   eⱼ ≤ 3eⱼ₋₁ + 4·3^(j−1) + 1,
    eⱼ < 4j 3^(j−1) + (3^(j−1)−1)/2 < 2^24   for 1 ≤ j ≤ 12.

For a decision polynomial, U = Σ cⱼ Zⱼ differs from S P(X) by at most E = 2^24 Σ_{j≥1}|cⱼ| < 2^625. If |U| > E its sign is certain. A zero coefficient vector is tested exactly. For midpoint checks the implementation uses the potentially looser coefficientwise budget 2E(Nᵢ) + |z₁+z₂| E(D), still below 2^625.

At each p the nominal ratio Σ Nᵢ,ⱼ Zⱼ / Σ Dⱼ Zⱼ proposes a nearest word. Check both neighboring midpoints. If a tested midpoint polynomial is identically zero the nominal expression is zero too, so the parity choice is exact. When a nonzero comparison remains undecided, double p and repeat. At the theoretical upper p = 2^2010 every nonzero test has |S P(X)| > 2E by separation. Consequently the proposed word and all required signs are certified after finitely many steps. Deciding M ≥ 0 gives a total nearest-vector feasibility test under the original exact limit.

The referee is unrestricted in precision for scoring. A practical hard cap below this mathematical bound can still produce an unresolved case. Neither a cap nor a refusal is an impossibility proof.
