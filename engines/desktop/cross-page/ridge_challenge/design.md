# Ridge v1 — sparse exceptions to a dominant line

The frozen `generator.py` has SHA-256 `48dce12886fcf98bd7041555100ef1048ae30532f517a6f7b7f8fb3ba0224297`.

Call `generate(seed_bytes)` for six distinct names, family labels and tuples of 2,048 rows. Use all 544 integer queries of nonzero 1-norm through 16. The designated boundary query is the indicated tangent t. No other query is required to be near ten percent.

| Family | t | Rows off the line | Projected numerator pitches | First differing projected count moment |
|---|---|---:|---|---:|
| reed | (1,0) | 1 | Eleven unit steps and two doubles | 12 |
| fir | (0,1) | 2 | Thirteen unit steps | 10 |
| pine | (1,−1) | 4 | Eleven unit steps and four doubles | 13 |

The study uses the earlier Precision panel's lattice-root calibration and right-endpoint exchanges, and the finite Euler products described in the historical bank-boundary review. The generator is self-contained. No candidate, scored outcome, emulator or private seed was consulted. All cases remain in the panel. The paired streams share signed site sums and identical exceptions, so queries and paired results are dependent.

## Exact projection

Write n = (−t₂,t₁). The dominant line has keys O+x t. Exceptions have keys O+h n, so each projects to the same local coordinate zero at q=t. Reed has only a zero-payload exception. Fir places opposite nonzero vectors at two distinct offsets. Pine uses coefficients (−1,3,−3,1) on a common nonzero vector at offsets s,2s,3s,4s with signed s. The exception numerators cancel at every query parallel to t. Elsewhere the fir contribution is a difference of distinct exponentials and the pine contribution is proportional to T(T−1)³, where T = exp(s q·n /512) differs from one.

Remove the common exponential at O. Put z = exp(||t||²/512) and let D be the projected count polynomial at z, including all exceptions. The signed numerator is P(z)v, where P is the product of (z^h−1) over the listed pitches h, shifted by minus the floor of half the total pitch. The target in least BF16 subnormal units is αv with α = 2^126 P(z)/D. Before a common signed permutation of the lanes the chosen vectors and nearest words are

| Family | v | k | Selected root |
|---|---|---|---|
| reed | (1,−2,−3,4) | (1,−2,−3,4) | smaller |
| fir | (1,−4,8,12) | (0,−1,2,3) | smaller |
| pine | (7,−4,4,4) | (3,−2,2,2) | larger |

Solve 0.99 ||v||² α² − 2(k·v) α + ||k||² = 0 for the nominal D. Each order j exchange at right endpoint e changes D by

    z^e (1−z^−h) product over m = 1 through j−1 of (1−z^−m).

Negative coefficients are reserved in the count table along with enough rows for signed sums and exceptions. Allocate the spare mass over two adjacent positions and apply positive increments in descending size. A final extra copy brackets the target. The last signed count difference has zero moments through order j−1 and nonzero jth moment. The two streams in a family differ by this single count exchange and their physical payload decomposition. Decimal arithmetic at 150 digits only chooses the integer counts. No equality or sign is inferred from that computation.

The seed controls pair order, lane permutation and signs, translations, signed exception amplitudes, transverse spacing and orientation, per-key bounded splitting and shuffling. None changes the designated optimal errors within a pair, except exchanging their stream indices. The projected local ranges before translation are within [−90,104], [−72,101] and [−154,52]. Pine translates 51 ticks along t. Additional independent coordinate translations of at most ten ticks preserve the box for every ordinary and exceptional row. The largest possible absolute exception payload is 126. At each ordinary key, if the residual lane sum is r with m rows to follow, choose its next value in [−128,128] intersected with [r−128m,r+128m]. This retains feasible residual capacity.

## Public certificate

From this directory on Linux, using CPython 3.12.14 on CPU 3 and only the standard library, run

```sh
umask 077
sha256sum -c SHA256SUMS
taskset -c 3 python3 -IBS structural.py | cmp - evidence.txt
```

The public seed is `public ridge structural v1`. The verifier reconstructs the dominant line from physical multiplicities, checks exception projections and signed contribution over the entire grid, compares paired signed fields, and identifies the first differing projected count moment. Only the six designated queries have full feasibility certificates.

After subtracting the minimum dot product, each exponent is in [0,8]. Floor Taylor terms 0 through 200 separately at scale 2^400. The constant term is exact and the positive tail is bounded by 2 × 8^201 / 201!, below one unit. Adding 201 scaled units gives an upper bound. Accumulate signed intervals directly on the decoded sites and divide outward in units of 2^−240 of the least subnormal. Each interval lies strictly inside the nearest signed integer cell near zero. Coordinatewise nearest values minimize the Euclidean error. Outward squared norms and integer square roots enclose the minimum relative error minus 0.1. The public intervals are stored in `evidence.txt` in multiples of 10^−46. Their signs are opposite across each pair, all absolute offsets below 7.51 × 10^−25. These are mathematical feasibility checks, with no evaluation of a reader.
