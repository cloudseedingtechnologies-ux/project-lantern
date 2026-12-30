# What the receiver proves

This is a mathematical argument with executable checks. It is conditional on the stated physical wire, exact integer operations, approved table/packet construction and binding to the original raw rows. A single valid counterexample would matter. This is neither a machine-checked proof nor a deployed implementation.

## 1. Input and target

A stream is 2,048 little-endian signed <5h rows. Each has a key k and four value ticks v, all integers from −128 to 128 inclusive. At signed integer q with 1 ≤ |q| ≤ 16 let d_k count key k and V_k sum its value ticks. D and N are the sums of d_k and V_k weighted by exp(q k / 512). In units of the smallest positive BF16 value 2^-133 the exact target is Y = 2^126 N / D. Equivalently y = N / (128 D). All real outputs lie between −1 and 1 per coordinate. The predicate is inclusive

    100 ||Y − Z||² ≤ ||Y||²

on the actual four decoded BF16 words Z in those same units. A true zero requires a zero vector. A signed zero has no numerical effect. Among all finite BF16 vectors a coordinatewise nearest one minimizes the error. Equality of distances permits ties. The separate reference chooses the even word, positive zero for exact zero and negative zero for a negative underflow.

An exactly cancelled lane has all V_k equal to zero. Conversely, multiply the weighted numerator by a positive monomial to obtain a polynomial in exp(q/512). By the Hermite–Lindemann theorem this number is transcendental. A nonzero integer polynomial cannot vanish there. This proves the zero mask for every permitted address. For a fixed rational value the analogous per-key proportionality test is exact. No such converse is assumed at q = 0.

## 2. Enclosing the real mean

[Constant generation](near/slim_constants/README.md) constructs 16 Q656 steps from one degree-50 nested evaluation and a split integer ladder at Q668. It also regenerates the direct Q250 weight floors. The two finite tables were independently checked with directed arithmetic. See [the setup audit](near/relay_cost/README.md) for products, limb order and widths.

Suppose each positive weight suffers a fractional loss between 0 and δ. For true normalized probabilities p the change in a weighted mean equals minus the weighted covariance with loss divided by one minus mean loss. In the chosen units the value standard deviation is at most 2^133 and that of loss at most δ/2. Thus the absolute change per coordinate is at most 2^132 δ/(1−δ). At Q250 the loss is at most 64·2^-250 since the smallest exponential exceeds 1/64. The coordinate error is strictly below 2^-110.

A signed address is marked if the largest absolute Q250 mean, before taking a coordinate floor, is in [1/4,16) in these units. For a marked address use the Q656 step floor at |q|. Begin at Q = 2^656 and walk 256 times, including every gap, multiplying by the step and flooring after division by Q. Read increasing keys for positive q and decreasing for negative. The omitted common exponential shift cancels. Each step introduces at most two downward losses of 1/Q in relative terms and the first multiplication of Q is exact apart from the step itself. Hence δ ≤ 511/Q. Substitution above gives a per-coordinate error strictly below 2^-513. The rounding argument needs the 511 bound here.

Write B = 2^328. For a weight aB+b and step cB+d, the next integer is

    ac + floor((ad + bc + floor(bd/B))/B).

Accumulate high and low limbs separately. For a marked weighted signed sum N' and mass D', perform signed Euclidean division of N'·2^312 by D', followed by division of the remainder shifted by another 312 bits. Combining both quotients gives floor(N'·2^624/D'). This is a center X at F = 498 fractional bits. Ordinary centers are Q250 means floored at F = 102. The unadjusted boxes have coordinate radius below 1 + 1/256 in units of 2^-F, so the common closed radius 2 is safe. Masked lanes stay exactly zero. Proof details, including the role of large intermediate widths, are in [Refill](near/refill_price/ARGUMENT.md).

## 3. Short proof with paid fallback

Let U = 2^F. If the mask is all ones the answer is zero. For ordinary centers, if max |X_i| + 2 ≤ U/2 and the mask is incomplete, the nearest vector is zero while truth is nonzero, hence impossibility. If max |X_i| ≥ 15U, round X/U. Its norm L is at least 15. Nearest rounding has coordinate error at most 1/2 + |X_i/U|/256 over this range. In norm the relative error against truth is bounded by

    (1 + L/256 + 4/U) / (L − 4/U) < 1/10.

The true small and large ordinary regimes are separated by the mark threshold, even after the optional ordinary corrections below. The fallback also handles uncertain gate-only controls.

For each marked active lane let m be the nearest-even integer to |X_i|/U and e = 10(|X_i|−mU). Evaluate

    A = Σ (e − |X_i|)(e + |X_i|).

This is 100 times squared distance to the closest BF16 grid vector minus the squared center norm, both scaled by U². Every center has magnitude below 17U. A perturbation of at most 2 changes the fixed proposal's squared error upwards by at most 2U+4 per lane. The minimum squared error can fall by at most that much, since distance to a closed set is 1-Lipschitz. The squared norm changes by at most 68U+4 per lane. The combined change is below 4[100(2U+4)+68U+4] < 1073U. This covers a change of nearest word.

- If A ≤ −1073U, deliver the proposed words.
- If A > 1073U, every vector fails.
- Otherwise pay the original interval gate. A positive proof maximizes ||99Y−100Z||² over the coordinate endpoints, and requires it to be at most 100||Z||². Subtracting the right-hand side gives precisely 99(100||Y−Z||²−||Y||²). A negative proof bounds the distance of the box to all representable vectors from below. An unresolved result, including any budget denial, delivers nothing.

The explicit fallback ensures a conclusive Duplex decision is preserved at full budget. A conclusive fast branch is itself correct. A prior impossibility and a valid delivery cannot both hold. Threshold equality remains admissible. See [factor](near/factor/SPEC.md), [separate review](near/factor_review) and [operation ceilings](near/relay_cost/bounds.json). Observed no-loss and word agreement are checked independently of the proof. No uncertified nearestness is inferred.

## 4. Midpoint and zero corrections

For a positive BF16 midpoint t/2 within one fixed-point quantum of |X|/U, compare |N|·2^127 with tD using the ordinary Q250 totals. A gap greater than floor(D/2^109) proves the side. Exact proportionality proves a tie. If undecided, repeat that comparison using a fresh Q656 walk with bound floor(D'/2^512). For a proved side choose the signed midpoint offset by one F102 unit to that side. For a proved tie choose the midpoint itself. Otherwise retain the old floor and leave the nearestness proof open. See [Side102](near/midpoint/SPEC.md).

Why does the original radius survive? The floored estimate is at most one quantum from the midpoint. Before flooring the estimate is less than two quanta above it or at most one below it, with <1/256 quantum extra error. If the side is known, the new center is one unit on that same side. Its distance to truth is at most 1 + 1/256. On an exact tie the distance vanishes. The ordinary interval proof therefore still works. A lane farther away cannot change its nearest word across the original floor uncertainty.

At an unmasked ordinary near-zero field in a large vector the second refinement tests the exact sign using Q250 then, where needed, Q656. An unproved sign retains the old center. Choosing ±1 on a proved side of zero preserves the radius by the same one-sided argument. Keep numerical words and issue a negative zero only for a rounded zero with negative center. Exact zeros stay positive. The suffix costs four comparisons per successful vector, one for each zero word and an addition for each negative zero. The core gate itself can change in cost after the center adjustment. See [Zero102](near/zero/SPEC.md) and [signed review](near/zero_review/README.md). The separate word diagnostic checks signed nearestness against raw data for every delivered result. All current answers pass. An unproved sign, or an unproved marked midpoint, must remain unknown on future inputs.

## 5. Scope of the independent computation

[The independent integer audit](review5/README.md) builds 1,152-bit directed exponential enclosures via degree 133 at reduced argument, five squarings, and reciprocal bounds. The final coordinate intervals have 1,088 fractional bits in least BF16 units. This is offline work outside the producer's 1,023-bit magnitude and 511-bit multiplication limits. It checks signed words, margin, packet centers, trace and ledger agreement from original raw bytes. It does not impose its extra precision on the candidate. Charged costs are separately checked against the actual meter and a second debit model. The study contains analytical arguments and finite program checks, with no universal claim of completion, speed or nearest rounding.
