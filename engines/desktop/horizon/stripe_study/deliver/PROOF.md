# Stripe 1.0 proof and accounting

## Target relation

There are 2,048 source rows. Combine equal coordinates once. At a site
\((X_i,Y_i)\), let \(c_i>0\) be its count and \(v_i\) one signed sum of
raw integer ticks. A raw tick represents \(1/128\). Reorder the two
axes if necessary so at most eight distinct values of \(X\) occur.
For the oriented query \((a,b)\) put \(s_i=aX_i+bY_i\).

The setup has no query, reference result, challenge identity or family
as input. For each nonconstant lane it computes \(m=\sum_i v_i\). Its
unweighted mean is \(m/2^{18}\). An exact midpoint test on that mean
would omit several interesting cases. Take the nearest magnitude among
zero and the normal BF16 midpoints with integer codes
\(A=\pm h 2^e,\ h\in\{257,259,\ldots,511\},\ 0\le e\le9\), in units of
\(2^{-18}\). The nonzero sign matches \(m\). A choice among equally
near anchors does not affect soundness. The live stage must separately
identify the very same contact.

For \(r_i=2048v_i-Ac_i\),

\[
 y-\frac{A}{2^{18}}=
 \frac{\sum_i r_i \exp(s_i/512)}
 {2^{18}\sum_i c_i\exp(s_i/512)},\qquad
 \sum_i |r_i|\le2048(128\cdot2048)+2^{18}\cdot2048=2^{30}.
\]

The denominator is positive. Only the sign of the top expression is
needed. The integer codes of these midpoints are distinct from an
encoded BF16 word.

## Two-stage evaluation

Let \(Q=2^{816}\), and let \(k=8\) for Shore or \(k=6\) for Ripple.
For any integer tick \(s=2^k g+i,\ 0\le i<2^k\), the public factors
are the exact floors of \(Q C_g\) and \(Q B_i\) with
\(C_g=\exp(2^k g/512)\) and \(B_i=\exp(i/512)\).
The separate audit checks every one of the 273 or 129 factors by
a degree-320 Taylor enclosure. For absolute argument at most four
the unscaled error is at most \(55\,4^{321}/321!\). At argument zero
the factor is exactly \(Q\). The rational proof uses an integer scale
\(321!\,512^{320}\) before outward conversion to Q1300. This reference
work is outside the packet and runtime.

For each fixed stripe \(x\) and each \(b=-1,+1\), decompose \(bY_i\)
as above. Compute

\[
 H_{x,b}=\sum_g\left\lfloor
 \frac{\lfloor Q C_g\rfloor
  \sum_{i:\ X_i=x,\ g_i=g}r_i\lfloor Q B_{i'}\rfloor}{Q}
 \right\rfloor ,
\]

where \(i'\) denotes the fine tick of site \(i\).
Write \(H^*_{x,b}=Q\sum_{X_i=x} r_i\exp(bY_i/512)\) and
\(L_x=\sum_{X_i=x}|r_i|\).
There are at most five occupied coarse blocks for this transform.
The coarse factor is at most \(e^{1/4}\), and the fine factor is below
\(e^{1/2}\). Their sum is below three. Before the final floor, replacing
both factors by their fixed-point floors costs at most their sum per
unit coefficient. Consequently

\[
 |H_{x,b}-H^*_{x,b}|<3L_x+5<2^{33}.
\]

If all stripes have the same strict sign beyond that radius, positivity
of the remaining weights proves the sign at every legal slope. Otherwise
evaluate every integer \(a\) from −15 to +15 using the factor pair of
\(a x\) to obtain \(W_x=\lfloor\lfloor QC_g\rfloor\lfloor QB_i\rfloor/Q\rfloor\).
Then \(0<W_x/Q<55\) and \(|W_x-Q\exp(a x/512)|<58\).
For \(P=\sum_x\lfloor H_{x,b}W_x/Q\rfloor\),

\[
 \left|P-Q\sum_i r_i\exp(s_i/512)\right|
 \le 55(3\cdot2^{30}+8\cdot5)+116\cdot2^{30}+8
 <2^{39}.
\]

Here \(|H^*_{x,b}|/Q\le2L_x\) also covers negative signed sums. A
strict bound away from zero certifies the sign. Inside the radius,
test the exact identity \(\sum_{i:s_i=s} r_i=0\) at every occupied
score. If it fails, record unknown. No interpolation or presumed zero
is used. Ticks with \(|b|\ne1\) remain outside the certificate.

## Integer operations

The split base is \(B=2^{408}\). With signed limbs \(H,L\), the floor of
\((HB+L)(uB+v)/B^2\) equals

\[
 Hu+\left\lfloor
 \frac{Hv+Lu+\lfloor Lv/B\rfloor}{B}\right\rfloor .
\]

This also holds for unnormalized negative \(L\) because right shift
is floor division. The site coefficient bound gives a 31-bit magnitude.
Each fine-factor upper limb has at most 409 bits, and the two accumulated
limbs have magnitude below \(2^{439}\). Coarse upper limbs have at most
414 bits. Splitting the transformed stripe sums gives upper limbs below
\(2^{440}\) in magnitude. A conservative bound on every setup multiplier
operand is 441 bits and on the partial products, carries and final sums
is 880 bits. The exact identity scan adds signed integers of total
absolute mass at most \(2^{30}\). These bounds leave room below 511
operand bits and 1,023 result bits. The normal rounding step uses only
small scalar products and shifts of a midpoint code. Even subtracting
opposite-signed endpoints fits 951 bits.

## Wire representation

The original compact header, direction claims and site bytes remain
byte-identical. The extra relation starts after the original occupied
site prefix. One byte contains a format marker, possible coordinate
swap and the four-lane mask. In ascending lane order each record has
a signed ten-bit odd integer and a four-bit exponent in two bytes.
The row for negative \(b\) then the row for positive \(b\) each start
with a two-bit initial state and a five-bit change count. Each additional
byte carries a five-bit tick offset from −15 and the next state. States
are zero for exact identity, one for positive, two for unknown and
three for negative. These are signs relative to the anchor. The payload
contains no BF16 word, quality verdict, cap or query identifier.

At most 96 bytes including all prior six-byte direction records are
allowed. Whole records are appended only while they fit. A charged
out-of-budget setup leaves the complete old packet intact. Existing
site decoding and old proof interpretation are unchanged. Untrusted
bytes are accepted only after rebuilding the packet from the independent
wire, expected reader and horizon and matching the entire binding.
The in-process adapter is deliberately scoped to trusted compact plans
whose smaller axis has at most eight sites.

## Live use and pricing

The original reader determines feasibility and performs its existing
repairs first. A stripe relation can act only on a remaining uncertainty
bit of a delivered answer. At precision \(f\) compare the stage's
contact coordinate in least-subnormal units against
\(A\,2^{115+f}\) within one integer tick. For F105 and F348 the existing
stage enclosure is two ticks, so a matched zero or midpoint is much
closer than the radius to another choice. F816 returns an actual
contact center, or zero for the signed-underflow test. Its live guard
separately checks the adjacent midpoint or zero in the denominator
scale. The proof therefore depends on the frozen stage enclosures.

A zero anchor determines the sign of zero. At a nonzero midpoint the
true signed side selects the adjacent word. The code calls the original
round-to-even routine at the midpoint displaced by three fine ticks in
that direction, or at the exact midpoint for an identity. This is far
less than one spacing. A nearest-coordinate replacement cannot increase
the Euclidean error. There is no decision promotion or change to the
10% threshold. An unsupported or uncertain relation does nothing.

The live guard reserves 512 credits. One cap comparison and three
orientation or tick operations suffice before the lane loop. Each of
four lanes needs at most 30 ordered cut comparisons. Even counting
wide shifts, contact checks and rounding, the lane costs at most 100
credits. The largest stressed four-lane kernel cost in controls.json is
301. No work is appended at a saturated cap. A partial debit elsewhere
returns HOLD with no words. Reduced caps never move the scheduling
threshold. Packet visits use the new occupied prefix; ROM traffic
does not increase online.

The inherited tariff applies to numerical operations. Wire field
placement, structural sign extension, indexing, traversal and branch
masks follow the existing convention. Axis membership, coefficient
arithmetic, occupied blocks, comparisons, initialization of live
accumulators, change detection and a write debit per candidate byte
are charged. Each cold source scan records the original occupied prefix
rounded up to 512 bytes. All public blocks are charged on first local
use even if a later step stops. The source-only adapter accepts the
remaining preparation budget through stripe_core.make_relation.
Measured costs include failures in the explicit cutoff controls.
