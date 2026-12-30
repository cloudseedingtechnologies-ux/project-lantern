# A rational interval within the original proof width

This separate branch consumes a **certified** integer triplet $(l,m,h)$ in units $1/S$, with $S=2^{184}$. It requires $S≤l≤m≤h≤3S$ and $l/S≤X=\exp(|T|/2^{149})≤h/S$. The function checks syntax and order. The caller proves the last containment. The upstream exponential cost is additional.

Use the public API `checks.projective.audit(bank,T,(l,m,h))`. The seven exact bins must be in unflipped order. It returns 64 proposed BF16 words, a Boolean certification decision and the total Euclidean iteration count for all three conversions. A false decision is a refusal. Keep the words only as diagnostics in that case.

## Why a different denominator helps

Put $Q=2^{160}$. Choose the largest rational $a/b≤l/S$, the smallest $c/d≥h/S$ and the rational $p/q$ nearest to $m/S$, each with positive denominator at most $Q$. Equal distances select the smaller value. The two outward values bracket the center, since any outside choice must be farther than one of those endpoints. All three numerators are at most $3Q$. These are scalar rational projections, with no information from the bank, the candidate or its oracle verdict.

At input $x/S$, use the usual integer continued-fraction recurrence. Consecutive convergents have determinant of absolute value one by induction. For an exact convergent of allowed denominator return it in both directions. When the next denominator would exceed $Q$, write the previous two convergents as $u/v$ and $p/q$ and use $k=\lfloor(Q-v)/q\rfloor$. The pair $(u+kp)/(v+kq)$ and $p/q$ still has determinant of absolute value one. It brackets the input because the unconsumed continued-fraction tail is at least the rejected partial quotient, strictly larger than $k$. The two denominators sum to more than $Q$. Any rational strictly inside has numerator and denominator given by a positive integer linear combination of the ordered endpoint pairs, by the determinant-one inverse. Its denominator therefore exceeds $Q$. This proves optimal outward projection under the stated scalar cap. The code checks these conditions for every nonexact conversion.

For example, the pair $154/87$ has exact BF16 threshold
$$
X_* = \frac{154(11\cdot2^{133}+10)}{87(11\cdot2^{133}-10)}.
$$
Its denominator is below $Q$. Whenever the certified lower input endpoint exceeds or equals $X_*$, the best lower rational cannot be below $X_*$. In the focused regression, the old grid floor is strictly below the cutoff, while the new rational lower endpoint is strictly above. The same 64-coordinate proposal ending in BF16 word 1 passes.

## Lift the proof without expanding the degree

For $T<0$ reverse the seven bins. For $w≥0$ put $X(w)=(a+cw)/(b+dw)$. This covers the entire new interval, including the limit at infinity. A degenerate interval is harmless. Multiply numerator and denominator by $(b+dw)^6$. In bin $j$ the coefficient for control $k$ is
$$
 C_{kj}=[w^k](a+cw)^j(b+dw)^{6-j}.
$$
The center column is $p^j q^{6-j}$. All control denominators are strictly positive. The normalized output is a convex combination of the seven ratios. For a fixed rounded answer, the exact good-target condition $100\|z-y\|^2≤\|y\|^2$ is the ball $\|99y-100z\|≤10\|z\|$, hence convex. Direct squared comparisons at all seven ratios certify the answer. The projective interpolation changes the positive weights of the combination and remains valid. A center receives no separate delivery credit before the seven checks.

## Cost and scope

- Every coefficient is below $20\cdot3^6Q^6<2^{974}$, with the same width for the center. A mass is below $2^{1134}$ and a signed numerator magnitude in BF16 subnormal units is below $2^{1267}$. Each gate side fits 2,549 unsigned bits by the same $100\cdot64\cdot2^{2536}$ bound. The 2,560-bit verifier does not grow.
- The proof still requires eight dense contractions, 3,640 products and 3,120 additions, and seven vector comparisons. The seven polynomial columns require 294 products and 105 additions by multiplication of linear factors. The coded center uses 10 power products plus 5 nontrivial mixed products. Multiplication by one at the two ends can be skipped. The old dyadic center used 6 products and shifts. In the new method both coefficients in every linear factor may require full products. Accounting only for the number of products would hide this cost.
- Each conversion counts all Euclidean divmods, including the first over-cap quotient, up to 233. After 233 accepted quotients the denominator would be at least the 233rd Fibonacci number (with $F_1=F_2=1$), strictly greater than $2^{160}$. Therefore total reported iterations are at most 699. In addition allow at most three short terminal divisions to choose $k$, two convergent multiply-adds per step, two extra terminal multiply-adds per conversion, rational comparisons and control checks. This is extra work beyond the earlier fixed exponential front end.
- Euclidean operands and stored rational coordinates fit 192-bit lanes. Products and cross-comparisons fit 384 bits. In the central comparison, for ordered neighbors $a/b,c/d$ and input $x/S$, the two distance numerators $(xb-aS)d$ and $(cS-xd)b$ add to $S$. No product of three full-width independent operands is required. Six stored rational coordinates occupy 144 bytes. Euclidean operations can reuse temporary proof lanes before the dense contractions. These bounds describe a logical layout. The emulator uses Python objects.
- This representation is generally finer than a dyadic grid with the same cap. Its worst scalar spacing remains $1/Q$ next to small integer anchors. It cannot decide a side if the input bracket itself spans the threshold. No uniform completeness claim follows.

## Standalone test

From the kit root run

    python3 -IBS checks/projective.py

This tests 16,995 small denominator projections against exhaustive rational neighbors, 256 large tests, the two signs of the original $154/87$ witness, maximum bank mass, exact zero and four invalid triplets. The witness input comes from a degree-128 Taylor enclosure with remainder bounded by $2/129!$, separate from the production of any other triplet. Its iteration count can differ when the upstream triplet differs.
