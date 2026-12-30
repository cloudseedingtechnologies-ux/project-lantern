# Crest • independent sign audit

**Verdict.** The two-tick seed claim and the signed \(2^{62}\) withholding threshold are safe under the bounded contract. I found two missed proof opportunities and no false sign in the controls. The smaller encoding and sibling reuse below are isolated proposals. The frozen reader is unchanged.

## 1. Numerical bounds

For a primitive direction \((u,v)\), put \(h=|u|+|v|\), and let \(k\) run over the nonzero signed integers with \(|k|h\le16\). The projected exponents \(i=ux+vy\) span \(d\le256h\). Write \(Q=2^{960}\), \(R=e^{k/512}\), \(N=2048\). For a target lane with total raw ticks \(T\), define \(r_i=N V_i-c_i T\) using projected tick totals and counts. The sign of the difference from the unweighted mean is exactly the sign of

\[
\sum_i r_i R^{i-i_{\min}} .
\]

The omitted denominator and common exponential shift are positive for either sign of \(k\). The unweighted mean in subnormal units is \(T2^{115}\). This explains both the anchor exponent and the sign orientation used by the consumer.

The 96-step seed is a nested Taylor sum with signed floors. The split at 480 reconstructs the exact small-integer product. Each floor contributes less than one tick, with total propagated loss at most \(\sum_{j\ge0}32^{-j}=32/31\). The analytic tail is at most \(2Q/(32^{97}97!)\), so the total absolute error is below two Q960 ticks.

Let \(b\) be the stored step divided by \(Q\). A split multiplication computes the exact floor of the product divided by \(Q\), including its low-limb carry. After \(n\le d\) steps, seed and product errors together are bounded in ticks by

\[
Q|b^n-R^n|+\sum_{i=0}^{n-1}b^i
\le 3n\exp(n|k|/512+2n/Q)<2^{26}.
\]

Here \(n|k|/512\le8\), \(e^8<3000\), and \(e^{8192/Q}<1.01\). The direction constraint is essential. One cannot combine a span of 4096 with a multiplier of 16.

Since \(\sum |r_i|\le 2N^2\cdot128=2^{30}\), residual error is below **\(2^{56}\)** ticks. Therefore the code's strict requirement \(|n_{\rm computed}|>2^{62}\) safely identifies the side. Its internal zero label means unresolved and prevents a new certificate for that lane.

The live powers are below \(2^{972}\). The high 480-bit split leaves at most 492 magnitude bits and each residual has magnitude at most \(256c_i(N-c_i)\le2^{28}\). Multiplier operands fit 511 bits. A shifted partial sum or reconstructed residual needs at most 1002 magnitude bits, below 1023. Tests on spans 256, 512 and 4096 reached 492 operand and 1000 result bits. An independent degree-128 direct Taylor check with 1140 fractional bits and outward power recurrence checked all 32 signed seeds and 25,600 positive powers across their possible legal spans. The largest seed and power error upper bounds were 1.010956 and 4,373,412 ticks respectively.

## 2. Consumer and encoding

Each packet entry stores a two-bit lane index, a signed ten-bit odd coefficient and exponent, a primitive ray, a three-bit signed tag and an 18-bit transition area. The producer always emits tag \(+2\). Its meaning here is positive initial sign on both radial halves. Each half resets independently. A transition at magnitude 1 is counted. Oblique directions have at most eight allowable radii per half, encoded by two bytes. Prefix parity recovers the sign. Axis directions are primitive unit vectors and use at most three signed six-bit cutoffs. The generator never repeats a cutoff on one half.

The consumer tests lane risk, ray collinearity and proximity within one center tick of the signed anchor. At zero it chooses the zero sign. At a midpoint it selects the side by shifting the signed anchor by three center ticks before rounding. The shift is much smaller than the spacing between midpoints. F816 supplies contact references, while F105 and F348 supply jammed centers. Existing evidence must establish contact first. A sign by itself is insufficient to select the nearest word at arbitrary distances.

The checker uses the actual packer, unpacker and refinement code. It exercises all 256 transition masks independently on each radius-eight half, shorter oblique controls, each axis cut and both orientations, plus no-risk and wrong-direction controls. It checks signed midpoint and zero behavior at all three precisions. These are controlled interface tests. They do not imply that the production reader encountered these synthetic near-contact references.

## 3. Physical controls and missed evidence

The physical raw inputs are packed, decoded and regrouped before the original directional preparation. Their residuals come from

\[
(1-t)^m(16t^{60}-17)(3t^{60}-4)(t^{60}-2)(t^{60}-3).
\]

One coefficient has a transverse offset so the first-moment search selects the intended ray. Adding an exact nonzero anchor does not change the centered residual. An independent rational interval test signs each factor at every legal positive and negative radius.

* With \(m=3\), the previous preparer reports uncertainty. Crest correctly emits \([3,6,10]\) for horizontal zero, vertical positive midpoint and horizontal negative midpoint controls. A separate case retains a prior identity term. Exact-cost replay matches, and both a one-credit cut and no remaining budget preserve the prior seal without a partial new tag.
* With \(m=2\), the positive side has cuts \([1,3,6,10]\). The axis cannot store four. Crest reports a completed search with the lane withheld. A completion label alone is not proof availability.
* A four-coordinate wire has centered residuals \(P,-P,P,-P\) and both zero and nonzero anchors. The inherited proportional-copy branch sees an empty original proof list for the first lane. It does not propagate its unresolved candidate to later copies. The actual extension adds one certificate. Three proportional siblings remain without corresponding terms. This is a coverage gap.

**Counterfactual.** The existing consumer can encode independent first-radius signs. For positive and negative first-radius signs in that order, use \(+2\) for \((+,+)\), \(-2\) for \((-,-)\), \(+1\) for \((-,+)\), and \(-1\) for \((+,-)\). Retain only subsequent changes. The degree-two case then fits tag \(+1\) with \([3,6,10]\). A proved proportional sibling retains the cuts and negates the tag for a negative ratio. The tests recovered all four controlled side sequences using the existing consumer. These finite-radius codes make no claim about the true vanishing order. A revised producer would need to pay for identifying and copying siblings, preserve the four-per-lane and sixteen-total caps, and undergo independent validation.

## 4. Debit and storage

For \(J\) sites, \(P\le\min(1024,d+1)\) projections and \(a\le4\) lanes in one ray, coefficient construction costs at most \((8+2a)J+15a+4aP\). The radius bound costs ten. Each seed costs at most \(3+96\cdot28+6=2697\). A signed radial evaluation including change tests is bounded by \(2706+37d+15aP+17a\). This includes the two limb extractions and four-product floor on each advance and wide surcharges on signed coefficient accumulation. Counting at most 16 queued flags and all possible transition fields, the conservative single-ray ceiling is 906,326 credits. Several rays or an expensive predecessor can exhaust the shared 1,400,000-credit preparation budget. The actual meter, not this upper estimate, controls commitment. A packet scan is charged to each attempted ray. The audit assumes the inherited structural treatment of queue labels, packet fields and loop control.

A dense five-field table over 4097 possible scores would waste space. A compact layout needs a 4097-entry two-byte address map plus at most 1024 rows with a two-byte count and four signed four-byte residuals. With 512 bytes for pending metadata, 4096 for arithmetic and an extra 15,872-byte packet, this uses **47,106 scratch bytes**. After the scan the projected workspace can be reused for final packing. The earlier note trace is diagnostic. Only the first 16 pending flags are needed by the numerical extension. This is a logical layout, not a measured Python heap.

The original grouped prefix has at most \(32+(54\cdot1024+5\cdot1024)/8=7584\) bytes because \(\sum\lfloor\log_2 c_i\rfloor\le2048-J\). Sixteen six-byte entries bring it to exactly 7680 bytes at most. The bound assumes the source seal, existing proofs and note list are regenerated together from trusted original rows. A detached packet or arbitrary note list is not a valid proof source.

