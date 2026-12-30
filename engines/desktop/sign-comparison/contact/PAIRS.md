# A second way to audit the four open signs

**After panel F · offline only · unchanged predictions**

The two numerical referees decided all 256 requests. A third check [f_check.py](f_check.py) used the physical data and the proposed words, with separate algebraic and rational sign routines. It verified **both** adjacent boundaries on all 16,384 words, including 77 ties. Its margin check certified 104 YES and 148 NO and reached a width limit on four requests. The [original record](f_check.json) keeps those four OPEN. They are internal audit gaps, with no change to any frozen score.

## Use the rounding proof twice

Use $D$ for the positive denominator polynomial, $N_i$ for a coordinate polynomial and $Z$ for the candidate in minimum BF16 units. Assume a valid nearestness proof on all 64 lanes, including ties. Suppose an index i has $Z_i=0$. Either sign $\sigma_i\in\{-1,+1\}$ gives a nonnegative adjacent midpoint slack
\[
 V_i(X)=D(X)-2\sigma_i N_i(X),\qquad X=e^{|T|/2^{149}} .
\]
All seven coefficients are integers. A successful strict adjacent comparison gives $V_i(X)>0$ at this tick. Search for a unit-valued lane j, $|Z_j|=1$, with the coefficientwise identity
\[
 99(Z_j N_j-\sigma_i N_i) = D.
\]
This relation suggests which slacks to use. A partner can be a witness for multiple lanes. A match alone says nothing about the final error. Construct the complete polynomial of degree at most 12 from the original words,
\[
 F_Z=\sum_i N_i^2-100\sum_i(N_i-D Z_i)^2.
\]
For the selected slacks require all thirteen coefficients in
\[
 \boxed{2F_Z=-99\sum_{i\ {\rm selected}} V_i^2}
\]
to match exactly. One strict slack proves $F_Z(X)<0$ because all squares are nonnegative. The nearest-word proof then rules out **every** BF16 answer. If every selected slack vanishes exactly, this identity proves equality and the supplied answer passes. Empty evidence or any failed check gives no new decision.

This uses no query-specific fitted constants, decimal cutoffs or comparison with a computed exponential for the final sign. It reuses the mathematical fact established at the adjacent boundary. The actual checker recomputes the slacks for transparency. It incurs extra work. Pair selection here is a deterministic search discovered using the family construction after the draw. It is distinct from the earlier weighted pairing work on the v2.4 architecture.

## What happened

| Zero-based F index | Prefix of physical SHA-256 | Selected zero lanes | Direct | Paired |
|---:|---|---:|---|---|
| 22 | 12e54a3a5eca | 5 | OPEN | NO |
| 84 | ee3c85288edd | 2 | OPEN | NO |
| 85 | ca805b84d616 | 3 | OPEN | NO |
| 86 | 1be22d310bfc | 1 | OPEN | NO |

[The executable check](pairs.py) tested every request without using the family or prior verdict for selection. The identity certified 96 exclusions, including all four above, and 32 exact equalities. The other 128 were decided only by the previous methods in this offline audit. The union agreed with both numerical referees on 104 YES and 152 NO. A proof of reuse on these specific requests gives no assurance of coverage on different banks.

Every one of the 128 applicable records was tested with a missing guard, a changed leading coefficient, a reversed first orientation and a deleted witness list. All **512** failed the new test. [Evidence](pairs.json) includes the zero-based row indices, complete keys, ordered witnesses and proof methods. The original readers already had the four correct NOs. No delivery gain is claimed from this second explanation.
