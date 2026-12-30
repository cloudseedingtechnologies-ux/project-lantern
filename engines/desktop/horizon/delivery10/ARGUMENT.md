# Mathematical notes for the independent receiver

These are bounded mathematical derivations and executable checks. There is no proof-assistant certificate for the new reader. Historical independent notes in their original directories retain their own scope and vocabulary.

## Target, loss and sign

Use the original 2,048 records. Field order is x, y and four value ticks. Each integer is in [-128,128]. A tick of value means 1/128. Every legal query is one of the 544 nonzero integer pairs with Manhattan norm at most 16. For the fixed query collect rows with the *same integer score* \(s=ax+by\). Their counts are \(c_s\) and their vector sums are \(v_s\). Write \(T=e^{1/512}\) and use least BF16 units of \(2^{-133}\).

\[
d=\sum_s c_s T^s,\qquad X=2^{126}\frac{\sum_s v_s T^s}{d},\qquad
F(X,Z)=100\lVert X-Z\rVert_2^2-\lVert X\rVert_2^2.
\]

Every weight is positive. The signed tick in a row is divided by the original count-weighted mass. Cancel equal-score values in the numerator while retaining that mass. Equal coordinate pairs can be grouped before a query. Distinct pairs can coincide in score after a query. Neither operation needs approximate clustering. Dropping any nonzero score differences requires a new error charge.

Test \(F\le0\) on the actual returned vector. Equality passes, including a zero target paired with an exact zero. Componentwise projection onto the finite BF16 grid minimizes squared distance, so a strictly positive lower bound on its minimum excludes every vector. A HOLD makes no numerical assertion. The sign of zero does not affect the loss. For the separate nearest-word criterion require ties to even, negative underflow to 8000, and exact zero to 0000. A matched word with an open proof bit is still unproved.

A nonzero integer Laurent polynomial at T cannot vanish, since T is transcendental. This justifies exact-zero tests by projected coefficients in this specific integer-score model. Exact equality at a fixed target contact reduces to an integer polynomial after multiplication by the positive denominator. For strict inequalities the independent readers use directed bounds. This argument supplies no finite precision guarantee for arbitrary resolutions.

## How the stored data are used

For J distinct coordinate pairs and smaller axis occupancy M the planner selects the grouped path if \(J\le1024\) and \(HJ\le544(M+100)\). H is known batch length, before the addresses are available. The early probe for long batches is charged. The dense path prepares the finite grid and uses Horner proofs. Compare the compact approach against both the original Split and the packet-identical MirrorLive preparer. The dense and compact paths have opposite setup and query costs.

A compact entry of multiplicity c needs \(54+5\lfloor\log_2 c\rfloor\) bits in its count class. Since \(\lfloor\log_2 c\rfloor\le c-1\), the 32-byte header and data occupy at most \(32+(49J+5\cdot2048)/8\le7584\) bytes, rounded up. Up to 96 more bytes fit 15 records of 512 bytes. Six-byte directional terms and transition tables share this space. A received packet is usable only when the complete original preparation, including every source sign, reproduces it and the receipt. Supply the original wire and authenticated pin separately.

## The two decision scales

Shore first tests whether the high schedule can fit. For P live projections and a active fields including mass, the high reserve is \(7J+(6a-3)P+2900+578a\). An initial cheaper pass is allowed only with room for both. Otherwise the universal medium path costs at most \(7J+12P+3300\le22756\) before optional corrections. Medium uses the upper 62 bytes of the same bank for Q488 factors with F348 centers. In the earlier two-pass reader the common projection saving was subtracted twice. Corrected slopes are 38 and 68 in the respective schedules, plus the optional inspection. The original failed runs remain in the evidence.

For the Q816 branch put \(S=2^{816}\). With \(s=256j+i,\ 0\le i<256\), the reader builds integer \(D,V\) by multiplying a signed inner sum of Q816 factors for i by the corresponding Q816 factor for the block and flooring once per block. For each coordinate,

\[
 |X_lD-2^{126}V_l| < 2^{154}=E,\qquad 2^{821}<D<2^{833}.
\]

The 273 factors are checked independently. The gate uses signed floors throughout. At small peak magnitude below 15 subnormal units let \(u=2^{126}|V_l|\) and k be its nearest integer level after division by D. The per-coordinate product is

\[
 (10(u-kD)-u)(10(u-kD)+u).
\]

Its two factors are split into 408-bit limbs, avoiding an oversized input product. For \(L=2^{408}\), even signed unnormalized low limbs obey

\[
 \left\lfloor\frac{(La+b)(Lc+d)}{L^2}\right\rfloor
 = ac+\left\lfloor\frac{ad+bc+\lfloor bd/L\rfloor}{L}\right\rfloor .
\]

Let G be the sum of the four product floors after division by S. The distance to the nearest BF16 level changes by at most the change in the target. The same Lipschitz bound applies to the distance to the proposed fixed word. Both objectives are within \((520DE+404E^2)/S+4<2^{181}\) of G in the scaled units. The implementation uses a wider \(2^{194}\) guard. Hence sufficiently negative G certifies the proposal and sufficiently positive G excludes every vector. The structural-zero, very small and ordinary large cases have their own bounds in [the high-path audit](homogeneous_audit/PROOF.md). Read [the medium proof](homogeneous_audit/medium/PROOF.md) and [the base-64 proof](ripple_audit/PROOF.md) for the respective schedules. No Q816 assumption is applied to a medium call.

## Side of a rounding contact

The original sign search looks for an exact unweighted zero or normal midpoint, derives candidate directions from moments, and divides the projected polynomial by \(1-T\) using prefix sums. A constant residual has a direct identity proof. Finite sign changes can be stored instead of inferring one sign for the whole interval. A sign on a direction is useful only if a live query is on that direction and its own enclosure touches the same contact on the same lane. The live correction never borrows a neighbor's sign.

**Harbor change.** Suppose one lane has prompted a search on a primitive direction \((u,v)\). Another lane has unweighted total \(t=\sum_i v_i\), so its unweighted mean in real units is \(t/2^{18}\). An extremely small weighted value can occur even when t is nonzero. Choose a near contact code A, from zero and the signed odd nine-bit numbers 257 through 511 shifted by 0 through 9 bits. A contact has real value \(A/2^{18}\) or \(2^{115}A\) least units. Set \(N=2048\) and project onto the primitive direction with bin sums \(V_s\). For a legal nonzero signed integer radius k,

\[
 \operatorname{sgn}(X_l-2^{115}A)=
 \operatorname{sgn}\sum_s (NV_s-Ac_s)\exp(k(s-s_{\min})/512).
\]

Multiply by the positive denominator to obtain this identity. No assumption that \(\sum_s (NV_s-Ac_s)=0\) is used. A nonzero such sum rules out a structural identity. This is the only substantive change in the radial setup for Harbor. At runtime a selected contact must still match the actual uncertainty and center. No scores are rounded together.

**Bounds for a shifted code.** Adjacent codes are at most 1024 ticks apart, the first distance from zero is 257 and the physical endpoints are 512 ticks beyond the final codes. Every one of the 524,289 possible totals is checked against an independently sorted list by binary search. Hence \(|A-t|\le512\). For any subset of c rows,

\[
 \big|N V_H-cA\big|
 \le 256c(N-c)+c|t-A|\le 2^{28}+2^{20}=B.
\]

Choose all positive or all negative bins for the subset. Either signed mass is at most B. The full absolute mass is at most 2B. Each residual fits a signed four-byte integer. The block recurrence in [Tide's audit](tide_audit/PROOF.md) gives a coefficient error below \(2^{26}\) ticks at Q960. The resulting dot-product error is below \(2B\,2^{26}+129=36,169,534,507,319,425<2^{62}\). The same strict guard remains conservative. A near-zero computed sign therefore causes withholding unless an identity was proved separately.

The actual inner offsets run from 0 to 31 with \(|k|\le16\). Their factors are positive and below \(3\cdot2^{960}\), even allowing the coefficient error. The step at offset 32 is used only as a block factor. High and low partial sums are bounded by \(3B\,2^{480}<2^{510}\) and \(B\,2^{480}<2^{509}\), since the limb weights are nonnegative and either signed mass is bounded. Outer high and low limbs are below \(2^{492}\) and \(2^{480}\). Products fit 1,002 magnitude bits and cross sums fit 1,004. Signed block totals are below \(B\,2^{972}+129\). These are inside the 511-bit input and 1,023-bit result limits. The logical 56,764-byte ray layout is unchanged. Code selection is paid at up to 25 arithmetic credits per lane. Preparation can stop when its allowance runs out.

A ray term stores its first sign independently on the positive and negative half-lines using parity and orientation, then only changes for larger radii. Each non-axis half-line has at most eight radii. An axis has room for three interior changes across the two halves. A fourth change must withhold that term. The alternative stripe calculation certifies discrete positions after a possible swap and integer shear \(X=x+p y-h,\,Y=y\). Replace \((a,b)\) by \((a,b-pa)\). The omitted constant multiplies all weights by one positive common factor and cancels. Only exact, covered integer positions qualify. See [Stripe](stripe_study/deliver/PROOF.md) and [its memory accounting](stripe_study/deliver/MEMORY.md).

**Limitation.** Harbor can reuse a detected direction even if a sibling lane has nonzero total. It cannot recover a direction never proposed in the first place. The masked-lane controls preserve the difficult target coordinates while changing the two others. This removes the trigger for some signs. The loss still passes because other coordinates carry the vector norm. Treat this as a negative result about general coverage.

## Evidence boundaries

Input identities, actual words, refusals, charges, exact cutoffs and uncertainty masks live in the per-panel ledgers. The integer Taylor referee in orbit_prior uses actual physical rows independently of the prepared packet. The independent Q2048 pass builds a directed interval for \(T\) and recurs up to 4096 shifted powers. The unused-direction audit reprojects the physical rows and uses Q1280 interval Horner for each legal radius. The stripe audit uses direct Q1300 Taylor bounds on the inverse-transformed physical queries. An indeterminate comparison is an error in these referee scripts. It cannot count as a pass.

There are distinct limits on the conclusion. These are synthetic finite workloads and finite-lattice certificates. The planner is calibrated. The declared setup and logical memory prices do not bound CPython allocations. Only one bank is resident in each logical policy. An arithmetic saving does not establish memory bandwidth, real model performance, GPU throughput or completeness for arbitrary attention.
