# Proof and accounting notes

## Independent power and distance bounds

For T = exp(1/512), take the rational sum through degree 144. Add twice the next term for an upper bound, since every subsequent ratio is below 1/2. Both endpoints are rounded outwards at 1,800 fractional bits. Repeated directed products bound T^s up to 2,048. Outward reciprocals cover negative s. The referee reconstructs every floor used by the 129 fields at each precision. It verifies the 8,481 separate signed axis products directly. These reference computations use unrestricted arithmetic outside the reader.

For score s = 64h + t, group raw rows with that score. Put c_s for counts and V_s for signed value sums. The normalized coordinate in units of the smallest BF16 step is X = 2^126 Σ V_s T^s / Σ c_s T^s. The exponentials retained in the three branches come from the following independent integer formulas.

| Center | First and second factor | Product retained | Uniform relative loss, rounded up |
|---|---|---|---|
| F105 | Q243 floors | Exact Q486 product | 45 / 2^243 |
| F348 | Q496 floors | Q992 product shifted down 506 | 51 / 2^486 |
| F532 | Q672 floors | Split product at Q672 | 162 / 2^672 |

For the last row, take the unbounded product of both full factors. Subtract the product of the lowest 424 bits of the first with the lowest 248 bits of the second, and each cross-product remainder modulo 2^672. Divide by 2^672 exactly. The independent referee checked equality with the implemented sums on all 4,097 scores. Its upper bounds use the larger real endpoint and an upward-rounded relative loss. Analytical alternatives of 56, 55 and 220 in the corresponding units also suffice. For example, the Q496 factor losses at the retained product scale contribute at most (exp(4)+1)/1024 and truncation contributes at most exp(4).

For each normalized true probability p_s, let δ_s be one minus the retained fraction of weight. If 0 ≤ δ_s ≤ ρ, subtracting the two means gives the covariance of the value and δ divided by 1 − Eδ. The value's standard deviation in these units is at most 2^133 and the standard deviation of δ is at most ρ/2. Therefore the shift is bounded by 2^132 ρ/(1 − ρ) < 2^−F. Signed floor division followed by setting the low bit on an inexact quotient shifts by less than one further unit. Each center μ lies strictly within two units of 2^F X.

The physical referee builds ratio intervals directly from the raw rows. The candidate's jammed centers play no part in their calculation. It binary-searches the finite signed BF16 lattice at each endpoint, using direct ratios at projected proportionality. If X is rational, clearing negative powers in the equation above shows every projected coefficient is zero by transcendence of T. The converse is immediate. This justifies the exact-zero tests, including the distinction between a truly zero coordinate and a strict negative underflow.

For a decoded word Z in BF16 step units, the per-lane expression 99(100(X − Z)^2 − X^2) is convex with vertex at 100 Z/99. The independent upper bound uses the larger endpoint. The lower bound also checks the vertex. Summing these contributions suffices for the actual accuracy test. Use the closest vector to check impossibility. A zero target is tested directly. Exact equality is valid.

A low or final delivered word with no active guard contact is guaranteed nearest under these assumptions. Every midpoint and zero is an integer on the scaled grid. A crossing would require the integer center to be within one unit of a midpoint or zero, because the enclosure radius is strictly less than two. The adjacent-spacing test applies at a change of BF16 binade because the nearest midpoint is far more than two scaled units away from such a change. A lane skipped by an exact-ratio or exact-zero witness has the same retained and true ratio. A possible contact remains flagged unless a separate proof clears it.

## Directional sign

For a candidate mean m = Σ v_i, the unweighted coordinate is m / 2^18. The corresponding least-subnormal unit is m·2^115. Only m = 0 or an exact BF16 midpoint needs the sign rule. Center the signed values at each key using r = 2048 V − m c. Along primitive direction (u,v), put s = ux+vy, subtract the lowest occupied exponent and form R(T) = Σ r T^s after that shift. The shift factor and denominator are positive. At query (a,b) = t(u,v), evaluate at T = exp(t/512).

A zero of order k at 1 gives R(T) = (1 − T)^k Q(T). If Q has total S ≠ 0 and each prefix sum lies between 0 and S, then every suffix sum does too. For 0 < T ≤ 1 the prefix summation by parts gives sign S, with strictness supplied by S times a positive power. For T ≥ 1 the suffix version gives the same sign. Thus the sign flips exactly for positive t and odd k. The audit divides in descending degree, checks every zero remainder and both prefix and suffix inequalities. It recomputes the proof from actual rows. The moment search merely locates candidate lines. A failed direction cannot license a sign.

The reader applies this sign only at a guarded center within one unit of the exact unweighted contact. The target is within three units of the same boundary. At a midpoint the nearest side therefore agrees with rounding a displacement of three signed units. At zero only the sign of the zero word changes. Each replacement is nearest in that lane, so a previously passed vector can only improve its Euclidean error.

## Logical storage

The count class t = floor(log2 c) specifies the stored count suffix length. Since t ≤ c/2 for every positive integer c, Σ t ≤ 1,024. Each signed sum has magnitude at most 128(2^(t+1)−1), fitting 9+t signed bits. The sites therefore need at most 54·1,024+5·1,024 = 60,416 bits or 7,552 bytes. The header adds 32. Sixteen relations can occupy 96 more. The maximum reaches 7,680 bytes exactly. The artificial full relation image in extremes() tests layout only and is never passed to the reader.

The 4,097 slots use 12 bytes each. Each occupied slot needs a two-byte index. At most 402 can be live when the high power bank is selected. The high compact scratch requirement is 49,164+804+10,965+4,096 = 65,029 bytes. The analogous medium and low maxima are 63,181 and 59,436. The two axis rows retire before the power cache is installed. Kernel tracing and Python object overhead are outside this constructive compact model.

The basic numerical bank occupies 40,742 logical bytes including its masks. Add 320 immutable bytes for the 160 canonical primitive pairs when using directional preparation. The bounded layouts fit the 69,649-byte public allocation. Each complete directional enumeration pays four ROM reads. Applying the proof pass to an already prepared packet requires re-reading its occupied prefix unless those data are supplied directly by fused preparation. This review checks online accesses independently. Setup reporting and compilation of public direction constants remain separate.

## Cost correction

The frozen reach.ceiling and scatter.reserve in this audit understate both two-stage prices. The initial receipt checked the original dispatch inequalities, and the main 47 sampled requests all had matching numerical invoices. That check missed a double subtraction. In particular the maxima in receipt.json are the declared reserves, not a bound on the work actually required. The later reserve.py independently recombines the stages, preserves negative controls and tests the corrected dispatch without writing to the original modules.

Projection costs at most 7J − 5P + 57, with J sites and P occupied scores. Above 14 sites the two axes use at most 14 ROM reads and each site needs one addition, a comparison and five further additions only for a repeated score. At or below 14 sites direct products add at most 56. A zero shortcut costs at most four, dispatch at most 18 and class selection at most 17. This puts common fixed costs at 96. All expressions use the charge_gate tariff, including both wide-operand and wide-product surcharges.

The independent score costs, before projection, are as follows.

| Level | Score and product | Dot products | Fixed extras | Total |
|---|---:|---:|---:|---:|
| F105 | 4P | 15P + 4 | 260 + 88 + 245 | 19P + 597 |
| F348 | 9P | 15P + 4 | 516 + 88 + 245 | 24P + 853 |
| F532 | 24P | 30P + 4 | 532 + 314 + 905 | 54P + 1,755 |

A dense lane makes at most one extra comparison at the first nonzero. Each earlier zero test displaces larger charges. A sparse lane tests P slots but executes at most N products, where 3N ≤ 2P by admission. On the shorter banks the products of each Q486 weight and a signed sum are narrow since their bit lengths total at most 492+19. The first Q243 product is narrow and the Q496 product pays both wide charges. On the long bank the two-limb arithmetic consumes at most 24 per score before dot products.

The two shorter banks need up to 22 per signed division including odd jamming. Their denominators fit 503 bits and numerators 510 bits before shifting. The largest dividend shifts by 474, and the quotient times the denominator also fits the 1,023-bit result limit because the signed quotient is between −2^481 and 2^481. The long-bank two-step division uses shifts 327 and 331. Denominator and numerator magnitudes are below 2^689 and 2^696. Shifting the numerator gives a result below 2^1,023. The first quotient times the denominator has magnitude at most 2^334 times the denominator. Each digit costs at most 30. Two digits, the final join and jamming cost at most 72 per coordinate. Add six for denominator splitting and 20 for five dot recombinations, giving 314.

The shorter gates use at most 10 to classify the center, four times 57 for rounding and both distance sums, then seven in comparisons. The high gate uses at most 26, four times 215 and 19. A two-limb square with accumulation costs at most 39 including upper mask handling. For the small branch the high per-lane estimates are 35 for rounding, 78 for the upper expression and 102 for both lower-test squares. A signed contact test on the ordinary branch fits comfortably below the corresponding small-branch totals.

Projection is paid once. Its −5P applies once, even if a second precision stage runs. The sufficient reserves are therefore

| Plan | Projection plus all selected stages | Sufficient reserve |
|---|---|---|
| F105 alone | 7J + 14P + 693 | 7J + 14P + 1,100 |
| F348 alone | 7J + 19P + 949 | 7J + 19P + 1,250 |
| F532 alone | 7J + 49P + 1,851 | 7J + 49P + 2,050 |
| F105 and F348 | 7J + 38P + 1,546 | 7J + 38P + 2,200 |
| F105 and F532 | 7J + 68P + 2,448 | 7J + 68P + 3,000 |

When an additional proportionality proof is permitted, reserve a further 20P for two multiplications and one comparison per lane and score. The corrected slopes are 58 and 88. In this dispatch order the medium cross check is unreachable. Entering the medium pair implies 7J + 49P > 22,526, so 7J + 58P cannot be at most 22,376. All 524,800 integer shapes with 1 ≤ P ≤ J ≤ 1,024 fit the corrected selection. This enumeration includes shapes for which physical existence is unnecessary.

Directional correction incurs at most one schedule comparison, 16 line tests priced at five, and four matches priced at most 64 each. At most one primitive direction per lane can match a nonzero query. Thus 337 credits suffice within its separately checked 600-credit window. When the initial spend is over 23,976 only the schedule comparison runs. Corrected reserves leave room for that single comparison. One-credit undercuts must release no intermediate word.

## Higher-order extension

The first nonzero homogeneous moment over residual coefficients determines possible lines of higher multiplicity. In tensor.form the first nonzero y degree for each x degree suffices. At fixed x degree i every later y power has larger total degree. A smaller total degree overwrites older coefficients. At equal degree the y index is unique. Horner evaluation in the candidate is checked against direct homogeneous monomials at all 160 primitive directions. A first form of degree above the limit remains undetected. The abstract sweep verifies the boundary through degree 33 and a case in which an initially observed seventh-degree contribution is displaced by a third-degree one.

The residuals have sum of magnitudes at most 2^30. Unscaled mixed moments through degree 32 fit 256 signed bits, since 2^30 times 128^32 is 2^254. Binomial coefficients need separate wider storage. The 33 coefficients fit 40 bytes each. On a legal direction, the triangle bound for each full form is at most 2^30 · 2,048^32 = 2^382, and the same absolute monomial sum bounds every partial Horner value when |u| ≥ 1. At u = 0 each step is just the next coefficient times a power of v. These multipliers remain below the arithmetic limits.

During the search one possible scratch layout uses 7,680 retained packet bytes, 7,168 for residual sites, 32,768 for powers, 8,224 for grouped values, 514 for active indices and 1,320 for wider coefficients. This leaves 7,862 bytes for counters and temporaries. Retaining the packet avoids additional per-lane reads. The factor proof retires the power and moment arrays before using a polynomial array of at most 32,776 bytes. The algorithm guards every partial prefix before compact storage. Exhausting the preparation budget preserves only completed directional proofs in the higher-order extension.
