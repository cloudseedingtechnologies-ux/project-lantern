# Independent cancellation panel for seven BF16 bins

This is an input generator for a synthetic stress test. I consulted the v2.10 panel, generator, report and guide. I used no new reader, scoring file, trial seed, exponential evaluation, numerical oracle or outcome filter. The serials identify inputs. They carry no reference votes. These counts describe design choices and have no population interpretation.

## Reproduction

Use Python 3.12 and its standard library. Iterate over `cases211.cases(seed)` with exactly 32 bytes. Keep the full order. Each return value is a family, a unique ASCII serial, a signed integer tick and a list of rows. A row contains an exponent, slope, list of 64 unsigned BF16 words and positive count. A separate Random instance uses the big-endian integer digest of SHA-256 over the ASCII prefix `Lantern blind 211 input v1`, one zero byte, the seed and the serial. Within each family serial index i starts at zero. Schedule index h is floor(i/2). Odd i reverses the tick sign and reflects the slope order. The two serials at each h have independent random streams.

| Family | Requests | Main construction |
| --- | ---: | --- |
| pencil | 256 | One moment polynomial moves a random subset of half steps |
| wedge | 192 | Two independent displacements with shared coordinates |
| horizon | 192 | Moving half steps and two separately compensated directions |
| normal | 192 | Interior cells with one normal direction and one or two tangents |
| codim | 160 | Interior cells with two or three intersecting tangents |
| matched | 128 | Matched Taylor coefficients of normal drift and tangent energy |
| sphere | 96 | Exact polynomial parametrization and twelfth-order perturbations |
| knots | 80 | Different signed count differences in adjacent BF16 pairs |
| ties | 72 | Zero-tick cancellation across slopes in three directions |
| sparse | 64 | Nonuniform occupied bins with nearly opposed sparse payloads |

The arrays DEEP, HIGH and LOW list pairs (k,u) for magnitude u times 2^(149−k). SMALL lists 32 direct magnitudes from 1 through 2^60. BROAD extends to 2^149. The half-step families use SMALL every fourth schedule index and the two interior-cell families every fifth. Other indices cycle through the family pools in the code. The matched pool uses eight magnitudes and the sphere pool sixteen. Repeated magnitudes allow reuse of high-precision weights on different banks.

## Centered moment construction

Write t = |T|/2^149 and X = exp(t) for the mathematical model. The generator uses integer arithmetic on t's numerator and denominator. For j from −3 to 3 let a[j,i] be the coefficient of degree i in the centered row polynomial A_j(t). Define the formal series

    L_r(t) = sum_j A_j(t) exp(jt).

Impose a[−j,i] = (−1)^(r+i) a[j,i]. For each m below r having r's parity, annihilate the moment

    sum_{j,i<=m} a[j,i] j^(m−i) m!/(m−i)!.

The other parity vanishes automatically. For quadratic rows this gives 10 equations on 11 unknowns at r = 20 and 9 on 10 at r = 19. For linear rows it gives 6 on 7 at either r = 12 or 13. The primitive integer null vectors in K are oriented to make moment r positive. The order-10 rows come from differentiating the order-12 series twice. These moment constructions share high-order spaces with the previous residue method. The new tests also vary the geometry, attainable coefficient sizes and cancellations in the error expression.

If t = u/b in lowest terms, use the seven integers b^d A_j(u/b), where d is the row degree. Put them at exponents j+3 of X. Except in matched, divide by their common gcd, then apply an input-size-dependent positive integer and binary scale. Evaluated formally, the displacement includes the factor exp(3t). The order is the first surviving Taylor term before integer scaling. It does not specify a reader's required precision.

## Raw packing

Use minimum-subnormal units and H = 2^144. Before the final lane transformation each packed bin satisfies

    N_j = (B/s) D_j + R_j,     R_j = sum_l F_l[j] v_l.

Combine directions before splitting into digits. Start at bit offset max(0, largest magnitude bit length − 8). Round each shifted remainder to an integer byte with ties toward positive infinity, clipping to [−255,255]. Subtract the represented vector and lower the offset by eight, stopping after offset zero. Each byte times 2^r is split between an exactly representable BF16 integer byte times 2^a with a at most 125, a row mass power through 144 and any excess in the row count. This allows up to 289 bits of signed displacement magnitude in the half-step cases. Insert spare mass as zero payloads. For every payload unit include one matching row B and s−2 extra zero rows at equal weight. Thus s times the payload mass gives D_j. The final transformation applies a common random permutation and sign mask, preserves positive zero, merges repeated rows and shuffles them.

For n odd entries in B and s = 2, reserve four integer unit anchors. Fill additional anchors by greedy integer squares so that the center has squared length 25n plus a chosen offset from −1, 0, 1. The squared midpoint error is n/4. Pencil alternates orders 13 and 20 by schedule. Wedge and horizon pair orders (13,12) or (20,19). In horizon two moving pairs share their first half step. For a pair moving by signed units p,q on odd entries a,b, its one-sided margin derivative at the center is 200+ap+bq. Unit anchors cancel this even number independently for both fields. A shared anchor adds cross terms and a final anchor sometimes shifts one derivative by two.

For an integer vector Z with entries from 0 through 4 and first five entries one, use B = 10Z and s = 11 or 9. The center lies strictly within its rounding cells. At this center the constant margin vanishes. With displacement R in the numerator, the margin polynomial for Z becomes

    (200−1980/s) D <Z,R> − 99 ||R||².

Normal gives one field a component along Z. Codim uses only differences of unit coordinates, including two with nonzero mutual dot product. Some inputs add a third independent field. A difficult sign can thus occur without a moving half step.

## Matched series

Set s = 11, v = e1−e2 and w = e1+e3−e4 with one-based unit vectors. Use R = 2^70 F10 v + 323 F20 w with both homogeneous integer fields left unnormalized. In centered coordinates,

    L10 = (10/7) t^10 (1 + 7t²/33 + O(t^4)),
    L20 = (5/54318264) t^20 (1 + t²/11 + O(t^4)).

Let M_j = D_j/11. Set M = H m + 2^19 (2,−5,2,2,2,−5,2). The correction has vanishing centered moments of orders zero through two. Draw m3 in [23,45] and m2 in [72,125]. Set m1 = 1287−4m2−9m3 and m0 = 3861−2(m1+m2+m3), reflected about zero. At indices −1,0,1 add (q,−p−2q,p+q) where (p,q) cycles by blocks of eight as (0,0), (1,0), (−1,0), (0,1), (0,−1), then three (0,0) blocks. Fill each spare mass exactly in radix 16.

After removing the common exponential and denominator factors, the order-20 terms cancel because

    20 × 11 × 3861 × 323 × 16 × (5/54318264) = 198 × (10/7)².

When p and q vanish the normalized mass has second-order coefficient 1/3. Together with 1/11 this matches twice 7/33. Symmetry also removes odd terms through order 23. The perturbations vary the first two mass moments while preserving total mass. The nonzero dot product of v and w retains a mixed term.

## Other mechanisms

Sphere uses U = (X−1)^3, a positive cubic S selected in the source, v = e1−e2 and a single unit vector w in the first three positions. Put p = <v,w>. The exact row sums have R = 20H (US v + U² w) and D/H = 99(2S²+2pUS+U²) + 11δ U². Substitution leaves the polynomial 4400δ H² (X−1)^12 for Z, with δ in {0,−1,1}. This supplies nonconstant rational paths including exact equality. No sign of a computed proposal enters generation.

Knots splits each bin into intervals of counts at all lane-specific cuts. Each lane's excess over half the mass is an integer multiple of a product of factors X^d−1 of total degree six, or identically zero. Endpoints include the subnormal join, binade changes and the predecessor of one. Ties uses three telescoping seven-term differences, so all displacements sum to zero at T = 0. The centers include zero, half-step surfaces and interior cells. Sparse uses two to six occupied bins, opposite small payloads, a unit change to one coordinate and a count change of at most two.

## Development check

Run `python3 -B -c 'import cases211 as c; c.validate()'` in this directory. The check uses one dedicated development seed. It verifies moment identities, reconstructs the packed displacements, checks word and count ranges, and rejects duplicate serials, sorted requests or oriented integer banks, even excluding the tick from bank identity. The run passed on 1,432 requests at 108 distinct absolute ticks. Compressed row counts had minimum 8, upper median 168 and maximum 337. Token counts had minimum 1,548, upper median 9,383 and maximum 58,201. Repeat the structural checks independently for any trial draw. The development run contains no policy evaluations or reference classifications.
