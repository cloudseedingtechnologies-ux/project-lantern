# Blind midpoint panel

This input-only generator targets the seven-slope, 64-coordinate BF16 model in the v2.9 note. Its author consulted that note and the old ten-case midpoint construction. No policy output, scoring code, exponential evaluation, oracle, new proposal implementation or production seed informed the design.

## Reproduction

Use Python 3.12 with the standard library. Iterate over `fresh.cases(seed)` with exactly 32 bytes. A separate pseudorandom stream per family and serial is initialized from the SHA-256 digest of a fixed domain prefix, the seed and the ASCII serial. Preserve the order and all raw counts. This panel contains 1,632 purpose-built inputs and has no population interpretation.

| Family | Count | Construction |
| --- | ---: | --- |
| double | 448 | Seven double poles and a small tick schedule spanning 1 through 257, including 15, 16, 17 and 18 |
| triple | 384 | Seven triple poles and odd multiples of dyadic fractions |
| mixed | 192 | Uneven pole multiplicities up to five, sometimes omitting slopes |
| contact | 192 | Paired moving half coordinates and compensating unit anchors |
| cross | 96 | Two independently scaled residue polynomials sharing coordinates |
| far | 64 | Larger query magnitudes through the maximum tick |
| ties | 96 | Exact zero-tick ties by cancellation across slopes |
| edges | 96 | Signed neighboring raw words, with balanced and unbalanced counts |
| controls | 64 | Sparse paired signals with count noise, with or without anchors |

## Constructing a small displacement

Let the pole multiplicities be m_j at j from 0 to 6. Put M = sum m_j and Q(z) = product (z-j)^{m_j}. The polynomial h has degree d at most two, with nonnegative integer coefficients. Form the sum of the residues of

    h(z) exp(t z) / Q(z)

at all finite poles, where t = abs(T)/2^149. The regular part at j uses a truncated expansion of h(z) times all factors other than the pole at j. Multiplying the reversed Taylor coefficients by 1/i! gives the coefficient of t^i exp(jt). The code uses rational numbers here, then clears common denominators and removes common integer factors.

To see the cancellation order, expand the exponential in t. The coefficient of t^r is the coefficient of z^(-1) in the Laurent expansion of z^r h(z)/Q(z) at infinity, divided by r!. This vanishes for r < M-1-d. At equality the leading coefficient of h survives. Subsequent terms are nonnegative by the series of each (1-j/z)^(-m_j). In particular seven triple poles with constant h give order 20. The order refers to the analytic expression before rescaling. It does not measure the number of bits required by a reader.

The generator substitutes the reduced rational tick, homogenizes to the maximum local degree and divides out the integer gcd. A size check can double the tick to reduce the denominator before packing. A small odd multiplier and a binary shift vary the amplitude. These operations depend on coefficient size only.

## Vector geometry and packing

Distances here use minimum-subnormal units. The center is half an integer vector. For n odd components, with n a multiple of four, the squared half-step error is n/4. Integer anchors fill the center's squared length to 25n or one unit of squared length on either side. Odd components include several different adjacent-word pairs. Some move together or oppositely and others remain exactly tied. In the contact family two unit displacements contribute 200 plus the signed sum of the corresponding odd center numerators to the directional derivative of the normalized margin. Unit anchors absorb this even integer through signed powers of two. A final unit anchor optionally changes the derivative by two. The cross family combines two distinct analytic displacements in the same lanes.

Each signed polynomial coefficient is split into odd digits of at most eight significant bits times powers of two. Each payload row is paired with equal mass carrying twice the center. A zero payload with the same pairing supplies background weight in every slope. If D_j is the total mass, the resulting numerator is exactly the center times D_j plus the sum of the requested coefficient-direction products. Common rows are compressed. Coordinates receive shared permutations and sign changes. Negative ticks reverse the slope placement.

The edge family uses raw neighboring codes including zero, the subnormal-to-normal join, binade boundaries and the predecessor of one. Signed count differences implement a shifted power of x-1. Other lanes keep equal masses at both words even away from zero tick. The sparse controls add small count asymmetries to opposite BF16 rows.

## Development check

Run `python3 -B fresh.py` for the fixed development seed derived in `validate()`. This mode reconstructs all packed displacements from the raw BF16 words and counts. It checks integer ranges, count budgets, finite in-range words, distinct serials and distinct digests of sorted raw requests and oriented integer banks, even when the ticks are omitted from the bank digests. The development run passed with 28, 60 and 177 compressed rows at the minimum, median and maximum. These checks are about inputs only. Recheck uniqueness on the separately drawn production seed.
