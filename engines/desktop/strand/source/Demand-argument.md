# Why the request-time calculation works

## Model and direction of proof

One stream is 2,048 little-endian signed <5h rows. All ticks lie in [−128,128]. At signed integer q with 1 ≤ |q| ≤ 16 write d_k for the count and V_k for the four signed sums at key k. Weight each by exp(qk/512), giving positive mass D and numerator N. In units of the smallest BF16 value 2⁻¹³³ the target is Y = 2¹²⁶ N/D. The actual output Z must satisfy 100 ‖Y−Z‖² ≤ ‖Y‖². A zero target requires numerical zero. A positive claim checks actual delivered words, while a strict exclusion rules out every finite BF16 vector. A HOLD carries no numerical result.

A lane is identically zero exactly when all of its per-key sums vanish. The reverse implication uses transcendence of exp(q/512) by the Hermite–Lindemann theorem. Multiplication by an appropriate monomial gives a polynomial with integer coefficients that cannot vanish unless identically zero. The same reasoning characterizes exact equality to a specified rational constant through per-key proportionality. The argument excludes q = 0. Nearestness minimizes Euclidean error coordinate by coordinate, independently of the sign convention for zero. The referee selects ties to even and negative zero for a strictly negative underflow.

## Low and high reconstruction

The independent calculation in demand_ref checks every product qk on this finite grid. It proves by rational interval arithmetic that the signed Q250 floors from a direct walk and the balanced binary multiplication schedule agree with the exact exponential floors. This is essential. Different integer multiplication orders need not preserve a floor in general. The schedule follows each occupied power to its two half-size parents, then orders the products by increasing exponent. No query information is used at seal. Empty keys have coefficient zero. The occupied-key dot products equal the corresponding half of the doubled symmetric sums in Factor. The charge for planning and the negative-key surcharge are both exposed.

For low weights each fractional loss is in [0,δ] with δ = 64·2⁻²⁵⁰ because exp(−4) > 1/64. The change in the weighted mean is a covariance divided by one minus mean loss. In least BF16 units the value standard deviation is at most 2¹³³ and that of the loss at most δ/2. The change per lane is bounded by 2¹³² δ/(1−δ) < 2⁻¹¹⁰.

Mark a query when the largest absolute Q250 estimate lies in [1/4,16). Marked means use a Q656 exponential step, starting at 1 and moving through all 256 positions, including gaps. Reverse the resulting powers for negative q. The common shift of the exponents cancels. Each multiplication and floor loses at most two Q656 units in relative terms. The first product with the unit is exact for the given step. Thus δ ≤ 511·2⁻⁶⁵⁶ and the mean error is below 2⁻⁵¹³. The high walk can be shared between two contact checks at one address. No high state crosses queries.

To keep factors small, multiply two split words hB+l and uB+v at B = 2³²⁸. After division by B² the integer floor is hu + floor((hv + lu + floor(lv/B))/B). Split the final signed division into two Euclidean quotients with shifts of 312 each. This gives the exact floor of the scaled high ratio at F = 498. Low ordinary centers use F = 102. Before refinement the per-coordinate error is less than 1 + 1/256 in units of 2⁻ᶠ, enclosed by radius 2. The high calculation can replace low estimates near an ordinary rounding contact without changing F.

## Proportionality and signed rounding

The reader stores a flag for a common value-to-count ratio in a lane, checked by exact cross products. At a zero gap in the low mean’s midpoint test, proportionality proves the desired tie. This replaces a repeated pass over the keys. A signed midpoint t/2 near the current ordinary center is tested by comparing |N|2¹²⁷ and tD for the low integer sums. A gap larger than floor(D/2¹⁰⁹) gives a certified side. If needed, use high sums and floor(D/2⁵¹²). On a proved side set the center one quantum to that side, on a proved tie use the midpoint, and on uncertainty keep the old center. The original floor center was at most one quantum from the midpoint. Together with the proved side, the new distance is at most 1 + 1/256. An analogous one-sided proof applies to the underflow sign in a large ordinary vector. These tests preserve the gate radius. Uncertified individual signs or nearest words must be reported separately even when the output is accurate.

## Inclusive gate

Put U = 2^F and let X denote the integer vector of centers. A full mask implies zero. If max |X| + 2 ≤ U/2 and the mask is incomplete, the closest BF16 vector is zero or tied with zero and the target is nonzero, proving impossibility. If max |X| ≥ 15U, nearest rounding at the center gives per-coordinate absolute error bounded by 1/2 + |X_i/U|/256. For L = ‖X/U‖ ≥ 15 the relative error to truth is at most (1 + L/256 + 4/U)/(L − 4/U) < 1/10.

For marked lanes choose m to be the nearest even-in-a-tie integer to |X_i|/U. Set e_i = 10(|X_i|−mU). The signed test is

    A = Σ (e_i−|X_i|)(e_i+|X_i|).

Each center magnitude is below 17U. A coordinate perturbation at most 2 increases the proposal’s squared loss by at most 2U + 4. The minimum squared distance can decrease by at most that much, by the 1-Lipschitz distance to the grid. The squared norm changes by at most 68U + 4 per coordinate. Combined uncertainty is less than 4[100(2U+4)+68U+4] < 1073U. Thus A ≤ −1073U certifies the proposal, while A > 1073U proves strict impossibility.

Otherwise pay for the original interval gate. The positive test bounds ‖99Y−100Z‖² above on the input box and compares it with 100‖Z‖². Their difference is 99 times the original signed loss. A strict negative check bounds the minimum possible distance from the box to the representable grid. An undecided or underfunded computation releases no words. See demand6/kit/arithmetic.py, demand6/kit/kernels.py and the [independent ceiling](demand_ceiling/README.md). Correctness depends on valid sealed inputs, exact operation semantics, the stated numerical budget and the distinction between structural work and numerical debits.

The mathematical reasoning here is supported by finite executable checks. It is not a machine-checked proof of every implementation detail. The 15,200 matched outcomes are observations of a finite synthetic set.
