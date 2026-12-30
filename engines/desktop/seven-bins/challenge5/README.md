# Seven-bin challenge E

This directory contains a deterministic input-only stress panel for signed 64-word BF16 attention. The generator uses integer and rational operations from the Python standard library. It draws no seed, computes no exponential values, imports no verifier and emits no outcome labels.

## Reproduction

Run from the parent of this directory. The all-zero seed is a public dry run.

~~~sh
(cd challenge5 && sha256sum -c SHA256SUMS)
taskset -c 2 python3 -IBS - <<'PY'
import json, runpy
g = runpy.run_path('challenge5/blind.py')
print(json.dumps(g['validate'](bytes(32)), sort_keys=True))
PY
~~~

Supply exactly 32 bytes to cases(seed_bytes) or validate(seed_bytes). The iterator yields (family, serial, tick, rows). Each row contains the exponent, slope, 64 unsigned BF16 words and a positive multiplicity. The tick is signed with absolute value at most 2^149. A per-serial SHA-256 stream and rejection sampling determine the choices. The ordered digest hashes the concatenated binary SHA-256 digests of compact ASCII JSON encodings of [tick, sorted(rows)].

## Panel

| Serials | Count | Family | Construction |
| --- | ---: | --- | --- |
| 0–95 | 96 | hinge40 | Order-40 contact at short arguments, including the smallest positive tick magnitude |
| 96–191 | 96 | woven40 | Positive integer combinations of two distinct order-40 stencils, with wider odd numerators |
| 192–287 | 96 | fold54 | Order-54 contact with a different multiplicity and denominator schedule |
| 288–383 | 96 | joint40 | Four simultaneous ties or word contacts embedded inside an order-40 construction |
| 384–479 | 96 | staggered_words | Exact midpoints interleaved with order-13 and order-20 contacts in all 64 coordinates |
| 480–575 | 96 | signed_sums | Mixed small numerator polynomials, exact four-group cancellations and one-unit residues |
| 576–671 | 96 | reflections | Exact nonconstant boundary identities by polynomial Householder reflection |
| 672–767 | 96 | corners | All-word exact ties up to the largest adjacent pair, plus broad endpoint controls |

Write x = abs(tick)/2^149 = a/2^k in lowest terms for nonzero ticks. The wider schedule cycles the binary order of a through 16 to 49. Three of four positions require one of several odd divisors. Across families at least 312 requests have 2^16 <= a < 2^50, including at least 234 divisible by a member of {3,5,7,11,13}. The other positions may also be composite. The short schedule includes powers of two and small odd numbers such as 3, 7, 9, 15, 21, 25 and 105. The controls include both signed extrema and zero.

## Contact construction

Use X = exp(x) only as a formal variable. Reverse slopes for negative ticks. In each slope bin, mass is in units of 2^-144 and the value integer is in units of the minimum positive BF16 word. Denote the resulting mass polynomial by D and the 64 numerator polynomials by N. For a design vector Z the quadratic form used to check the construction is

    M = sum_i (N_i^2 - 100 (N_i - Z_i D)^2).

The first four families use D = 99 H and N_i = 100 Z_i H + F_i. It follows that

    M = 99 (100 ||Z||^2 H^2 - sum_i F_i^2).

Challenge E builds the square sum in a basis adapted to X close to one. This permits contact coefficients whose height would overwhelm a construction that spends the available mass on all of the diagonal terms at once.

### Shaping the leading coefficients

Start with the repeated-node exponential divided difference for nodes 0 through 12, each repeated m times. Its polynomial parts have degree m-1, and its order at x = 0 is 13m-1. The generator constructs these rational parts by partial fractions and clears denominators. Let L denote d/dx minus 6. For six distinct integer nodes J define

    C_r = L^b product_{j in J, j != r} (L^2 - j^2),   r in J.

For m = 4 use J = {1,...,6} and b = 1. For m = 5 omit one element from {0,...,6} and use b = 0. Apply each operator, divide its integer coefficient array by its gcd and take a weighted sum. FOUR and FIVE contain the weights. They were designed by prescribing positive even coefficients of the leading polynomial after division by (X-1)^2, solving the six-dimensional rational system and rounding scaled coefficients. The selection checks concerned diagonal room and coefficient size alone.

The largest derivative orders are 11 and 10, leaving contact orders 40 and 54. The generator explicitly checks every moment through the first nonzero moment. At x = a/2^k the integer polynomial R is obtained by clearing the dyadic denominator, dividing the coefficient gcd and doubling if odd-index parity requires it. In woven40 two such primitive polynomials are combined before the parity check. Their formal leading coefficients share an orientation.

As an estimate of scale, take a = 1 and k = 149 for the eight individual quartic-multiplicity shapes, or k = 111 for the six quintic-multiplicity shapes. If m_L denotes the first nonzero moment, g the gcd after denominator clearing and v the parity multiplier, the magnitude of the leading Taylor term of the projected quadratic is

    99 v |m_L| / (g L! 2^(k (L-m+1))).

Here L is the contact order. Integer bit lengths place the base-two logarithm of that term between -5542 and -5538 for the first set and between -5615 and -5609 for the second. These are formal leading terms. They do not bound the full remainder, runtime or implementation errors.

### Integer square decomposition

For joint40 first reserve four F coordinates for midpoint construction. Subtract those squares from 100 ||Z||^2 H^2 + R. Write the remaining polynomial V as

    V = A + B X^2 (X-1) + (X-1)^2 Q,
    A = V(1),   B = V'(1).

Two squares realize the linear coupling by quotient and remainder of B/2 against 2^157. Their constant and diagonal costs are subtracted exactly. In the remaining basis X^j (X-1), each odd coefficient of Q specifies an adjacent cross term. Its half is split into two products by choosing integers with sum just above twice the square root and accounting for their product residual. Each diagonal remainder is decomposed into bounded or greedy squares followed by a four-square search. The search has a finite cap and verifies every successful identity by multiplication. Exhaustion or an invalid decomposition raises an error. No replacement draw is made.

The generator checks polynomial equality before encoding, and reconstructs every synthesized physical bank after signed lane permutations and row compression. Thus the first four families realize the identity M = -99 R for their respective design vectors. This assertion is algebraic and contains no classification of the resulting requests.

### Additional constructions

The midpoint families choose twice the midpoint from the exact sum of adjacent decoded words. A separate contact can be added to each coordinate. The dense signed controls cancel in groups with factors 1, 3, 5 and -9. The reflection construction uses a 64-vector v of cubic polynomials and H = v dot v. The identity

    ||2 v (v dot Z) - H Z||^2 = H^2 ||Z||^2

produces exact boundaries with varying directions. The generator verifies the coefficient identity directly.

## Dry runs and scope

CPython 3.12.14 on Linux, isolated with -IBS and pinned to CPU 2, produced 768 distinct requests and 768 distinct normalized banks on the all-zero seed. The normalized hash uses absolute tick, slope reversal for negative ticks, and sorted numerator vectors with one canonical sign per vector. It preserves absolute masses. There were 597 distinct signed ticks, 72 with 0 < abs(tick) <= 16, 318 wider reduced numerators and 290 wider numerators with a checked small factor. Token counts ranged from 7 through 65,536. The panel contained 286,572 compressed rows and at most 504 per request. The ordered digest was f2a95c5ec63207bd035efcf0817d74e048818bb71db8480c066536e45eba83d4.

A separate development check with the public seed bytes(range(32)) regenerated all 768 requests. It decoded the physical rows of the first four families by a separate BF16 expression, tracked sign and coordinate permutations, expanded the quadratic by direct products, and checked all 384 projected identities. No held-out seed or external data was used. Python 3.13 compatibility is intended but was not executed here.

The panel is designed for structural diversity. Repeated ticks and equivalent scalar projections are possible. The panel does not estimate a population rate, and the exact arithmetic checks do not guarantee that any implementation will struggle with a particular request.
