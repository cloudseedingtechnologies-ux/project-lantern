# Independent Side102 review

**Result.** The specified correction preserves the original full-budget decisions and the radius-two guarantee. It can change delivered BF16 words. For every lane accepted by the stated offline test, rounding the center gives the true nearest-even numeric value. Unknown lanes must remain unclaimed. This result assumes the correctly sealed bounded scalar model, a nonzero allowed query and the prescribed active mask.

I used [the written rule](../midpoint/SPEC.md), SHA-256 89ad6bfcf4ba75383def12ec8c42849e936ced067ad96bd87fbdf983f94d95b7, and the sealed independent reviews. I did not inspect any Side102 candidate implementation or new experiment panel. The evidence below is a reference prediction on selected controls. It supplies no measured setup cost, hardware result or new V72 qualification.

## Use and replay

From the study root, on an authorized idle core, run

    taskset -c 3 nice -n 19 python3 -IBS near/side_review/check.py

This uses CPython 3.12.14 and the standard library in the recorded Cloud Linux environment. It checks both manifests, regenerates two ledgers in fresh processes and separately recounts negative values rounded to canonical zero. Keep logs outside the sealed directory.

[side_ref.py](side_ref.py) uses only [the independent Duplex reference](../duplex_review/duplex_ref.py) and the standard library. The public functions check the entire packet, including flags, every field, both signs, slot padding, unused records and exact ROM. Bind the raw input independently since distinct streams can have the same packet.

- layout(raw, packet, rom) maps each signed q to ((centers, fraction, radius, mask), visits).
- certified(raw, packet, rom) maps q to a Boolean for all four lanes. This concerns the center's rounding even for a query that is ultimately excluded.
- routes(raw, packet, rom) returns four lane classifications per query. A zero mask proves zero. The remaining categories are away, q250, tie, q656, marked and unknown. Marked lanes use only the sufficient separation test. No independent truth label is used in this implementation.

## Exact argument

Use least BF16 units, \(U=2^{102}\), true coordinate \(Y\), Q250 ratio \(B=2^{126}N/D\), and signed floor \(x=\lfloor UB\rfloor\). The earlier [weight bound](../duplex_review/README.md) gives \(|B-Y|<2^{-110}\). Hence \(|x-UY|<1+1/256\).

**Midpoint detection.** Up to magnitude one, consecutive BF16 levels in least units are \(j2^b,(j+1)2^b\). At \(b=0\) use \(0\le j\le255\), including the subnormal transition. At \(1\le b\le125\) use \(128\le j\le255\). Their doubled midpoints are exactly \(t=(2j+1)2^b\), with \(0<t<2^{134}\). Thus \(b=\max(0,\operatorname{bitlength}(t)-9)\), and checking for residue \(2^b\) modulo \(2^{b+1}\) is necessary and sufficient. This includes the step ending at each binade boundary. Distinct fixed-point midpoints are at least U apart. The rounded doubled candidate can therefore be used with the explicit distance test \(\big||x|-tU/2\big|\le1\). Without a contact, all midpoint distances are at least two integer quanta and the true point cannot cross one. Around the origin either real sign rounds to the same zero.

**Side and ties.** At a contact the sign of N agrees with Y since the smallest midpoint is \(1/2\), far from zero. Write \(g=2^{127}|N|-tD\). Then \(g/D=2|B|-t\). Since the doubled error is strictly below \(2^{-109}\), the condition \(|g|>\lfloor D/2^{109}\rfloor\) proves the true side. Integer strictness is important. For a true tie of sign \(\sigma\), the polynomial
\[
 \sum_j (2^{127}\sigma V_j-t d_j)z^j=0,\qquad z=\exp(q/512)
\]
has rational coefficients. Shift away negative powers. The Hermite–Lindemann theorem makes z transcendental for these nonzero q, so every coefficient must vanish. The converse follows from any positive weights and forces \(g=0\). All occupied keys must have the common sign. A zero low residual alone proves nothing.

**Higher precision.** For remaining contacts use one shared signed-address Q656 recurrence from the fixed boundary including all 256 transitions. Its component error is below \(2^{-513}\), so the same argument proves the sign when \(|G|>\lfloor D'/2^{512}\rfloor\). If either estimate lies in its unresolved interval, use only the next authorized test. An unresolved final comparison leaves the old field and conveys no nearestness guarantee. The marked F498 center differs from the true point in its own units by less than \(1+2^{-15}\), so integer distance greater than one from every midpoint also suffices there.

**Containment and preservation.** Put \(M=tU/2\) and \(y=U|Y|\). Then \(|y-M|<2+1/256\). A proved direction s makes \(s(y-M)>0\), and
\[
 |y-(M+s)|=\big||y-M|-1\big|<1+1/256<2.
\]
A proved tie is exact. A field can move by two stored quanta when it crosses a midpoint, including a negative signed floor. No neighboring midpoint is reachable. The new center therefore rounds to the true side, or to the correct even word at a true tie.

A tiny ordinary address has maximum magnitude below \(1/4\) at Q250, so no contact is possible. A large ordinary address has a Q250 lane of magnitude at least 16. Its corresponding changed center remains above 15 in magnitude. The [Factor498 proof](../factor_review/README.md) therefore preserves a full-box YES. The exact-zero case, all marked centers and all unchanged ordinary fields retain their prior behavior. This preserves full-budget verdicts and valid deliveries, without promising identical words or universal nearestness for unresolved contacts.

**Widths.** Q250 paired mass and signed sums are below \(2^{268}\) and \(2^{275}\). Thus a low product or shifted residual has magnitude below \(2^{402}\). At Q656 the corresponding bounds are \(2^{679}\) and \(2^{686}\). The shifted numerator and product are below \(2^{813}\). The high mass splits into 351- and 328-bit limbs, multiplied only by \(t<2^{134}\). The partial products fit 485 bits. Recombine before subtracting. The inherited weight recurrence uses the previous [split arithmetic](../refill_price/ARGUMENT.md). Ordinary centers have magnitude at most \(2^{235}\) and marked ones below \(2^{503}\). All fit the existing 63 signed bytes. The offline audit uses unrestricted integer arithmetic.

## A genuine false tie at low precision

With eight rows at every key from −128 through 127, let \(P(X)=\prod_{i=1}^{36}(X^{f_i}-1)\) using the [earlier finite differences](../duplex_review/fixtures_local.py). The direct Q250 weighted sums at q=1 of coefficient sequences \(X^{23}P\) and \(X^{24}P\), indexed by \(k+128\), both equal −57. Their difference \(R=X^{23}(X-1)P\) therefore disappears at Q250. At the true \(X=e^{1/512}>1\), \(R(X)>0\).

The [four_sides control](controls.py) uses lane sums \((257+r,257-r,-257-r,-257+r)\) at each key, where r is the coefficient of R. All signed ticks are legal. All four Q250 ratios are exact midpoints, yet none is physically tied. One high walk settles all four lanes.

| Lane | Original | Corrected and closest |
|---|---|---|
| 0 | 0x3e80 | 0x3e81 |
| 1 | 0x3e80 | 0x3e80 |
| 2 | 0xbe80 | 0xbe81 |
| 3 | 0xbe80 | 0xbe80 |

## Recorded checks

[Physical replay](physical.json) used 35 streams and all 32 signed requests on each. The second path reconstructs the packet with exact rational Taylor intervals through degree 208 at Q768 and a split Q656 walk. Direct Q768 means have error below \(2^{-628}\). Exact proportional coordinates use their rational value. Each closest word, enclosure and verdict was checked independently.

- All 1,120 four-lane proposals had a positive nearestness certificate on this selection. There were 720 deliveries and 400 strict exclusions, with zero verdict changes. All 14 previously nonnearest deliveries changed to the closest vector. There were zero new nonnearest deliveries.
- The tests found 224 exactly proportional lane ties, 17 low-side decisions and 20 high-side decisions requiring 12 shared address walks. Of 4,480 fields, 4,456 stayed fixed, six moved by −1, fifteen by +1 and three by +2.
- Numerical equality uses canonical positive zero. Negative inputs rounded to zero in 502 lane proposals. Of these, 28 were delivered and 474 belonged to excluded requests. No bitwise agreement with a convention that preserves negative zero is implied.
- All 27 changes to raw size, ROM, packet length, fields or padding were rejected. A packet retaining the false tie in four_sides was also among these controls.

[Boundary replay](edges.json) covered 162,560 signed F102 tests at every real midpoint through magnitude one and both adjacent quanta in each direction, plus 170 relevant F498 checks, 97,913 aligned and neighboring candidate tests and ten near-zero probes. Additional synthetic interval checks include exact strict thresholds, ambiguous low and high comparisons and deliberately inconsistent per-key signs. Those interval fixtures test the decision rule alone. No physical unresolved example was found in this selection.
