# Searching finite BF16 outputs for a 64-dimensional ball

Run `python3 -IBS ball.py` with Python 3.10+ and no additional packages. Inputs are exact integers or fractions. The two synthetic examples below test mathematical contracts. Neither measures a running Lantern build.

## Contract

Assume the true output y lies anywhere in a closed Euclidean ball with center c and radius r ≥ 0. Let 0 ≤ t < 1 and d = 1 − t². A single returned vector z must satisfy ‖y−z‖ ≤ t‖y‖ for every possible y, including y = 0. Completing the square gives the exact ball test

    ‖z−d c‖ + d r ≤ t‖z‖.

Equivalently the worst squared deficit must be nonpositive. Expand with y = c + e. The largest quadratic term in e occurs at length r, and the linear term is largest along d c − z. Hence

    F(z) = max_y (‖y−z‖² − t²‖y‖²)
         = ‖z−c‖² − t²‖c‖² + d r² + 2r‖z−d c‖.

For real outputs the minimizing displacement from d c points toward c with length max(t²‖c‖−r, 0), by minimizing a scalar quadratic. For c = 0 take z = 0. The real decision is r ≤ t‖c‖. The single real choice d c already achieves this feasibility threshold. The search below addresses what happens when actual returned coordinates must be representable.

## Why a short BF16 sweep suffices

For any positive u, 2r‖z−d c‖ ≤ r‖z−d c‖²/u + ru. At a global finite-grid minimizer z* choose u = ‖z*−d c‖. If u = 0, test d c directly. Otherwise the upper quadratic touches F at z*, so every minimizer of this quadratic also minimizes F. Completing its square makes each coordinate a nearest finite BF16 value to β cᵢ, with

    β = (u + rd)/(u + r) in [d, 1].

For r = 0 use β = 1. Reflect negative coordinates by sign, leave zeros at zero and sweep β upward. A coordinate changes only at adjacent BF16 midpoints divided by |cᵢ|. At simultaneous ties, either whole neighboring vector minimizes the same touching quadratic whenever the tie occurs at the optimum. No combinations of tie choices are needed. The sweep includes endpoint ties. It uses the full finite grid with subnormals, a single zero and no infinities. Hardware flushing subnormals needs a different grid. The returned deficit pair (a,s) means a + √s. All comparisons use exact rational signs and squaring.

At t = 1/10 consecutive positive BF16 midpoints have ratio at least 256/255, inherited from consecutive positive codes. Since (256/255)³ > 100/99, at most three midpoints per coordinate fit in the sweep. Thus 64 coordinates require at most 193 vectors. A heap merges crossings, updating two squared sums incrementally. This bound counts candidates, not hardware time.

## Independent coordinates

For a Cartesian product of intervals, the worst squared deficit adds across coordinates. Minimize each term separately and accept when their sum is nonpositive. A positive individual term can be offset by another coordinate. The same decomposition applies to orthogonal balls for real outputs, and to coordinate-aligned block balls for BF16. An arbitrary rotation does not preserve the BF16 grid.

## Two counterexamples

- **Uniform scaling fails.** Repeat (27, [10,16]) 32 times. This box is realizable by averaging (27,13) with (27,[7,19]) at equal weights. For z = α(27,13) and s = α − 0.99, 100 times the worst deficit per pair equals 89800s² − 1796s + 7800|s| + 99/50, always positive. The componentwise BF16 choice (27,103/8) gives scaled deficits −39/16 and −135/16 at the endpoints. Its full worst deficit is −39/50.
- **Nearest rounding fails.** For c = (75.5,…,75.5) in 64 dimensions and r = 58.25, rounding d c gives 74.5 throughout. Left minus right in the ball test is +11/400. The sweep finds 75 throughout, with gap −117/400.

The self-test also compares 1,024 exact two-dimensional decisions against exhaustive BF16 searches. It finds 501 feasible cases, one rescue over nearest rounding and zero mismatches. These are synthetic frequencies. A covering ball or box can be conservative for correlated attention outputs. Its rejection alone cannot prove that another summary would fail.
