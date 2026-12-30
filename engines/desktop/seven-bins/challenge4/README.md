# Seven-bin challenge D

This directory is a standalone, deterministic input generator. It imports only the Python standard library. It draws no external seed, calls no candidate and emits no outcome labels. The physical inputs follow the same row convention as the earlier three generators. The Hermite residues, digit planes and sums of squares build on those ideas.

## Interface and reproduction

From the directory containing challenge4, run the following synthetic example with CPython 3.12 or 3.13 on Linux.

~~~sh
taskset -c 3 python3 -IBS - <<'PY'
import runpy
g = runpy.run_path('challenge4/blind.py')
print(g['validate'](bytes(32)))
PY
~~~

Use cases(seed_bytes) to stream (family, serial, tick, rows). Supply exactly 32 bytes. A row is a list [exponent, slope, 64 unsigned BF16 words, positive count]. The ordered digest is SHA-256 over concatenated binary request hashes. Each request hash uses compact ASCII JSON of [tick, sorted(rows)]. The per-serial streams use separate SHA-256 prefixes and integer rejection sampling. Integer arithmetic and rational elimination make generation independent of host floating point.

The 768 serials are divided as follows.

| Serials | Count | Construction |
| --- | ---: | --- |
| 0–255 | 256 | Tangency with a congruence for each bin mass |
| 256–447 | 192 | Signed degree-12 contact with a bounded Gram decomposition |
| 448–511 | 64 | Half-integral perturbations in all 64 words |
| 512–543 | 32 | Wider odd numerators and mixed midpoint scales |
| 544–575 | 32 | Curved argument contacts |
| 576–607 | 32 | Odd ticks near logs of small rational numbers |
| 608–639 | 32 | Short ticks on both sides of small cutoffs |
| 640–703 | 64 | Exact shell and nonconstant circle identities |
| 704–767 | 64 | Full 65,536-token cancellations, residues and broad controls |

## Algebra behind the construction

Let x be the absolute tick divided by 2^149 and X = exp(x). Reverse the order of slopes for negative ticks. D and N are the mass and numerator polynomials in X after multiplying each row mass by 2^144. Numerators additionally decode values in units of the smallest positive BF16 word. For integer proposals Z the polynomial of interest in these units is

    M = sum_i [N_i^2 - 100 (N_i - Z_i D)^2].

A Hermite contact uses w equally spaced nodes, multiplicity m and order L = wm - 1. After multiplying the residues by a common denominator C and evaluating at x = a/b, the primitive coefficient vector divides by the integer gcd g. The generator checks every derivative at zero through order L before use. The divided-difference mean-value theorem for repeated nodes yields

    P(exp(x)) = (C b^(m-1) / g) x^L exp(theta*x) / L!,   0 <= theta <= w-1.

This formula explains the input scales. It does not bound a particular implementation's rounding error or establish a verifier failure.

### Congruent rational tangents

Take an integer vector A, h with entries 0, 1 or 2, and a reduced fraction k/d. The center B = A + k h/d is on the relative boundary with proposed integers Z. The generator checks both M(B,1) = 0 and (100 Z - 99 B) dot h = 0 using integers. Choose each positive mass D_j so k D_j + P_j is divisible by d. Then N = B D + h P/d has integer coefficients. The projected margin is exactly

    M = -[99 (h dot h) / d^2] P^2.

For d = 132 and h dot h = 176, the factor equals 1. This keeps every individual numerator small enough to represent even when the primitive P is too large to fit in one physical lane. For example, at x = 2^-137 with w = 7 and m = 3, C = 223948800000 and g = 4. The unscaled square has base-two log magnitude about -4982.75. This is an analytic scale estimate in the integer polynomial convention above.

### Bounded Gram lift

Use D = 99 H and N_i = 100 Z_i H + F_i, where the squared norm of Z is 576. Represent 57600 H^2 - R as a sum of squares of the F_i. Each odd coefficient is shared between neighboring slopes. The remaining diagonal is split among lanes by bounded squares and exact three-square decompositions, all checked by multiplication. H puts most mass on even slopes so H(-1) stays large. The sign of each large lane is chosen to stay inside its intended rounding cell near X = 1. The code checks the coefficient identity, giving M = 99 R for this Z. For w = 13, m = 3 and x = 2^-133 the primitive contact has C = 14074925142818556471567974400000000 and g = 16. The base-two log magnitude of 99 times this contact is about -4820.48. Both signs occur by construction.

### All-word midpoint and control cases

Odd midpoint numerators let D_j absorb the parity of P_j, so each lane can carry half the primitive coefficient. A separate common leading plane uses the unit BF16 word and keeps total token counts legal. The shell uses twice-midpoint values 7, 9 and 11 with multiplicities 2, 30 and 32. Their squared norm is 6400, putting the exact 64-word tie on the relative boundary.

Curved contacts set x = u + c u^r with dyadic u. Rational elimination cancels 20 terms in the local coordinate u. The resulting tick can have a long reduced odd numerator. A separate fixed-point series ranks rational p/q by distance of log(p/q) to an odd tick. This ranking only selects inputs. Its precision is irrelevant to the validity of the rows. Controls include a polynomial rotation from (A^2 - B^2, 2 AB) with radius A^2 + B^2.

## Verification scope

The encoder reconstructs the exact intended aggregate bank for every synthesized polynomial. The public validator checks all row types and ranges, merged rows, all slopes, length and uniqueness. Its second uniqueness check removes row order, slope reversal, signed lane permutations and global tick sign before hashing the complete mass and numerator bank. Distinct inputs can still project to the same scalar margin.

Synthetic execution used CPython 3.12.14 on Linux, isolated with -IBS and pinned to CPU 3. The all-zero synthetic example reproduced 768 distinct requests and 768 distinct normalized banks. Its ordered request digest was cef4117395f53f37fc9c31a9085c6b2fa958b5f5d393eed48d8f56fb2220b44a. A separate synthetic example with bytes(range(32)) reconstructed the two leading families' projected quadratic polynomials from decoded rows, checked proportionality and orientation using integer arithmetic, and checked the zero polynomials of the shell and rotation controls. These are generator checks only. No held-out seed, verifier result or external oracle was used.
