# Independent integer reference

Run `python3 -B -m second.selftest` from the kit directory. The reference needs
only the standard library. It imports no policy, other referee, labels, table
image, or case generator. It is an offline calculator with adaptive precision.
Its costs and convergence do not establish a fixed resource bound.

## Contract

`second.reader.check(T, rows, proposed)` accepts rows of the form
`(exponent, slope, words, multiplicity)`. Each vector contains 64 unsigned
BF16 words, including either zero encoding. Both input and proposal values must
be finite and in the closed interval [-1,1]. The return tuple contains

1. The 64 nearest-even words, with all zero answers encoded as positive zero.
2. Whether some BF16 answer passes.
3. Whether the supplied answer passes, independently of its rounding.
4. The greatest fractional precision used for the exponential endpoints.
   This is 0 for the exact T = 0 path. At positive precision the squaring
   calculation uses 2p + 17 internal fractional bits.
5. All 13 signed integer coefficients of the supplied answer's margin,
   constant term first, including zero coefficients.

Inputs accumulate in units of 2^-144 and decoded values in units of 2^-133.
Only negative ticks reverse the seven slope indices. At zero the bank still
has seven bins even though evaluation is at 1. Rows must have legal integer
parameters, with positive total multiplicity at most 65536.

## Exponential enclosure

Set t = |T| / 2^149, n = p + 5, R = 2^n and u = t/R. The tangent inequality
1 + a ≤ exp(a) at a = u and -u gives

    (1 + u)^R ≤ exp(t) ≤ (1 - u)^(-R).

Round the two bases outward to the dyadic grid with spacing δ = 2^-(p+n+12).
Square each n times with directed rounding on this grid. Positivity preserves
containment. Finally round outward to the p-bit grid. All operations are
integer divisions, shifts, products and sums.

For convergence, the ideal upper-to-lower ratio is (1-u²)^(-R), with logarithm
at most 2/R since u ≤ 1/R. Every unrounded intermediate is at least 1, so a
single rounding changes it by a factor between 1-δ and 1+δ. The accumulated
factor is bounded between (1-δ)^(2R-1) and (1+δ)^(2R-1), counting the base
and all squarings. Rδ tends to zero. Hence both final endpoints converge to
exp(t), including the last rounding. Precision starts at 192 and doubles
when a comparison is ambiguous.

## Rounding and exact signs

Horner interval arithmetic multiplies the current lower bound by the upper
endpoint of X if negative, and by the lower endpoint otherwise. The upper
bound uses the opposite rule. The denominator gains exactly p bits at every
step and we retain the full numerator. For N and D the common degree is six.
All D bounds are positive. Division with the denominator chosen by numerator
sign therefore bounds the target ratio.

With y the absolute target measured in minimum subnormals, its spacing in
these units is 2^s for s = max(0, bit_length(floor(y)) - 8). Division by that
spacing gives the integer part b of the significand. The lower raw code is
128s + b. Compare twice the remainder to the divisor and increment for a
strictly greater remainder or a tie with odd b. This includes carries at
binade boundaries. Restore the sign except at zero. Clamping the outer bounds
to [-1,1] is valid because the exact target is a weighted average.

Equal rounded interval endpoints settle a coordinate by monotonicity. For
nonzero T the Hermite–Lindemann theorem gives transcendence of X, since t
is a nonzero rational. A true tie at rational midpoint h then implies
N - hD is identically zero. Cross multiplication against any occupied bin
detects a constant ratio exactly. All other ambiguous coordinates eventually
separate from the finite set of midpoints. At T = 0 evaluate exactly at X = 1.

For each coordinate, accumulate polynomial squares of N and 10(N-DZ),
subtracting the second from the first. Include both off-diagonal products.
Repeated pairs of numerator and decoded proposal may share work. This gives

    P = sum_i [N_i² - 100(N_i - D Z_i)²].

A nonnegative lower bound passes and a strictly negative upper bound fails.
The zero polynomial passes immediately. For nonzero T every other polynomial
has nonzero value by the same transcendence theorem, so shrinking intervals
settle the sign. At zero, even isolated roots pass by exact evaluation. The
nearest vector minimizes squared Euclidean error coordinate by coordinate.
Thus its sign decides existence, including at a zero target. The supplied
answer is scored in its own right.

## Checks

The self-test traverses every unsigned 16-bit pattern and all legal adjacent
midpoints with both signs. It checks rejection, canonical zero, reflections,
exact margin equality, zero targets, and cancellation down to a fourth-order
root near X = 1. A rational series independently checks selected exponential
bounds. Seeded dense banks use binary search for exact rounding at zero and
13 distinct integer evaluations to identify all coefficients of each
degree-at-most-12 proposal margin.
