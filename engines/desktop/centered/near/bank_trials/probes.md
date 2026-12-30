# Why the stress cases have opposite answers

## Model

A row holds one binary exponent \(e\) in \([-144,0]\), a slope \(j\) in \(0,\dots,6\), 64 finite BF16 words of magnitude at most one, and a positive count. Total token count is between one and 65,536. Multiply masses by \(2^{144}\) and values by \(2^{133}\). The seven masses \(d_j\) and signed numerator vectors \(n_j\) are integers. For signed \(T\), put \(X=\exp(T/2^{149})\), \(D=\sum d_j X^j\), \(N=\sum n_j X^j\), and \(Y=N/D\). Coordinates of \(Y\) and the BF16 grid are in minimum subnormal units. At negative ticks the reader reverses slope order and uses \(|T|\), a common positive rescaling.

For integer BF16 representatives \(Z\) define

\[
F=\|N\|^2-100\|N-DZ\|^2.
\]

A nonnegative sign certifies the actual words. A negative sign only proves all answers impossible when \(Z\) is nearest, or when a separate exclusion proof exists. Each calculation below uses the Euclidean norm. Exact zero requires zero. Negative zero is canonicalized to positive zero at output.

## One fixed-bank check at each signed tick

Use the three cases in physical.py. Write \(m=2^{144}+1\), \(\delta\in\{-1,0,1\}\), \(P=(X+1)^6\), \(Q=(X-1)^6\), and \(L=(X^2-1)^3\). The 64-vector \(Z\) repeats \((4,-3,2,1,-4,-2,-3,4)\) eight times. Rotate each consecutive pair by a quarter turn to make \(U\). Both squared norms equal 600 and \(Z^TU=0\). Define

\[
D=396m P+11(9m+\delta)Q,\qquad
N=(360m P+10(11m+\delta)Q)Z+40m L U.
\]

There are two physical layers. They use exponents zero and −144, with respective parameters 9 and \(9+\delta\). The routine compress partitions token positions at the signed Euclidean remainders of the coordinate sums divided by the bin count. Each coordinate therefore takes just its quotient or quotient plus one, with the desired integer total. The full count is 50,688. Two decoders verify the packed bank, also after reversing token order.

Since \(L^2=PQ\), direct expansion gives the degree-twelve identity

\[
F=4400m\delta\|Z\|^2(X-1)^{12}.
\]

The software separately verifies all thirteen coefficients. Put \(r=(X-1)/(X+1)\). Through \(|T|\le2^{85}\), \(|r|\le2^{-65}\), by the hyperbolic tangent bound. Therefore

\[
\left|Y_i-\frac{10}{11}Z_i\right|
\le (80|r|^6+160|r|^3)/396 <2^{-195}.
\]

Every coordinate is within \(4/11+2^{-195}<1/2\) of its indicated grid point and the target is nonzero. Hence this nearest word is unique. For \(T\ne0\) the sign is exactly the sign of \(\delta\). At \(T=0\) all three pass with equality. The full sweep assigns \(\delta=-1,0,1\) cyclically in increasing signed tick order. This is one full 64-coordinate certificate per tick, without claiming all bank combinations were executed.

## Separate diagnostic banks

- In d5 the normalized vector is \((10+r^5)Z/d\) with \(d=9\) or 11. It stays in the same rounding cells on the selected small ticks. At zero both reach the shell. At positive ticks 9 fails and 11 passes, reversing for negative ticks.
- In the midpoint shell, the positive magnitudes are half of six 1s, thirty 9s, sixteen 11s and twelve 13s. The odd squares sum to 6,400. The squared norm is 1,600 and 64 half-step errors have total square 16, so the limit is attained exactly. The split variant perturbs magnitudes by \(r^5/64\). The residual magnitude drops from \(1/2\) to \(1/2-|r|^5/64\) in each coordinate. The norm falls by at most \(8|r|^5/64\), giving a strict pass away from zero. The ladder uses the same mixing rule on a wider set of adjacent signed BF16 pairs including steps adjacent to binades and one.
- The maximum-mass cancellation bank has exactly \(2^{16}\) tokens of exponent zero, total scaled mass \(2^{160}\), and exactly zero numerator. Another bank realizes \(\pm2^{133}r^6\) per lane. At zero it is exactly zero. At the other chosen small ticks its magnitudes are strictly below half a quantum, making the nearest zero vector a strict miss.
- The 30 repeated-pole probes place \(10D/11\) in lane zero and an additional polynomial \(p(X)\) in lane one. The signed margin is \(-99p^2\). The coefficients of \(p\) come from the principal parts at seven triple poles, using the prescribed normalized tick, via generators.py. Every sample has a strict negative margin and nearest word one followed by 63 zeros, verified by two integer enclosures. Twenty-two of these requests are in the covered set.

## Matched proof stress with the same mass schedule

The parent challenge E supplied the useful idea of shaping repeated exponential contacts, then realizing an integer residual by a sum of polynomial squares. These probes use a new exact interpolation constraint and a lower-order perturbation with the opposite decisive sign. The case design is retrospective.

Let \(u=a/2^k\) and \(X=e^u\). At each \(j=0,\ldots,12\) write \(r_i=1/(j-i)\) for \(i\ne j\). Let \(s=-d\sum r_i\), \(v=d\sum r_i^2\), and \(w=-2d\sum r_i^3\). For multiplicity four take the coefficient polynomial

\[
P_j(u)=\left(\prod r_i\right)^4\big(s^3+3sv+w+3(s^2+v)u+3su^2+u^3\big).
\]

For multiplicity three use \((\prod r_i)^3(s^2+v+2su+u^2)\). These are the repeated-pole exponential divided-difference formulas up to positive scale. All arrays are cleared to primitive integers. The exact moment of order \(h\) of \(\sum_j P_j(u)e^{ju}\) at zero is

\[
\sum_{j,r\le h} P_{j,r}{h\choose r}r!j^{h-r}.
\]

The multiplicity-three array has first nonzero moment at 38, positive. On the multiplicity-four array apply the odd powers \(1,3,5,7,9,11\) of the operator \(d/du-6\). Divide their \(u=0\) polynomials in \(X\) by \((X-1)^2\). The quotients are palindromic. Solve the six-dimensional exact rational system for leading quotient \(1+X^2+\cdots+X^{10}\), up to positive scale. The resulting array has first nonzero moment at 40, negative. Both statements are checked on all lower moments. The simple diagonal choice leaves room for the square construction.

At a given \(a,k\), clear positive common scales separately after evaluating the two coefficient arrays. Call the resulting integer polynomials \(R_{40},R_{38}\). The two target polynomials are \(f=R_{40}\) and \(f=R_{40}+R_{38}\). In each tested pair \(\|R_{38}\|_\infty<2^{-160}\|R_{40}\|_\infty\). This coefficient comparison alone says nothing about the sign. The independent numerical readers establish both signs at the actual tick.

Take \(H=2^{150}\sum_{j=0}^6 X^j\) and \(Z=(1,0,\ldots,0)\). Choose polynomials \(G_i\) of degree at most six with

\[
\sum_iG_i^2=100H^2+2f,\qquad N=100HZ+G,\qquad D=99H.
\]

Then \(F=-198f\). The decomposition in lift.py separates the value and first derivative at one, with basis \(1,X^j(X-1)\). Deterministic integer quotient and remainder splits represent odd cross terms in pairs. The remaining diagonal terms are sums of integer squares. The routine checks every resulting coefficient exactly. Its search limits make this a finite construction for these inputs.

To encode the resulting numerators, assign one row to each bit \(b=0,\dots,277\) of each slope. Its scaled mass is \(2^{\max(0,b-133)}\), and each coordinate is zero or the signed BF16 power \(2^{\min(133,b)}\) in minimum units. The zero fill that brings the mass to \(99\cdot2^{150}\) is deterministic. All 54 positive streams share the same 47,264-token layout. Negative cases reflect all slopes. Across both members of each pair, the query, exponent, slope, count, denominator and nearest vector are identical. The signed values differ.

## Independent checks of the tiny gaps

The adaptive parent oracle first solves each physical bank. The additional code in spot.py directly evaluates each nonnegative oriented term of \(e^{j|T|/2^{149}}\), \(j\le12\), on a grid of \(2^{8192}\) through degree 145. All nonzero arguments here are \(<2^{-59}\). Loss at each multiplication and downward division is less than two grid units including propagated loss, so the accumulated underestimation plus the tail is below 291. This verifies the signed polynomial, the complete 4,800-bit interval, all proposed words via the physical referee, and the final clipped series certificate via an unclipped 13-term basis. The threshold and sign claims are compared using integers.

As a separate check, exact.py reads only the raw rows and paired ledger. It computes each of the seven physical exponentials with denominator \((n+1)!(2^{149})^{n+1}\). The discarded positive tail is at most twice the first omitted term, by geometric comparison. At degree 55 the direct, unexpanded intervals for \(D,N\) put coordinate zero strictly between half and one and a half minimum units. Every other coordinate lies strictly between minus half and half. Thus the minimizer is uniquely known. Direct interval squares of the two norms then certify the verdict and the gap. For \(g=|\eta-1/10|\) with \(\eta=\|N-DZ\|/\|N\|\), an exponent \(e\) is reported only after proving

\[
 2^{-e-1}<g<2^{-e}
\]

by comparing the ratio of squared norms against both squared rational endpoints. The first degree resolving both claims was 39 on every positive verdict and 38 on every negative verdict in this panel. These are method-specific degree counts on exact large integers. They are distinct from the width and order needed by the bounded centered algorithm.
