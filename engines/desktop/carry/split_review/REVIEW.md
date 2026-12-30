# Split arithmetic and packet review

**Conditional result.** On 1–38 flagged addresses, raising the precision from 496 to 522 preserves every conclusive Carry verdict. Words can change. An absolute gap of \(7.15\cdot 2^{-522}\) from 10% optimal relative error suffices to decide, so the prior \(7.261\cdot 2^{-F}\) schedule guarantee and the simpler \(2^{-519}\) gap on this branch both hold. Other counts use the old construction. The [earlier Quartz preservation argument](../carry_math/REVIEW.md) therefore continues to apply through 228 flagged addresses.

Assume legal inputs, certified Quartz fields, correct ROM, full budget, exact stipulated integer operations and correct routing. Byte 506 in every header page is 65 exactly on the revised branch. This denotes 64 high bytes per lane and 20 low bits. Zero flags retain 64. The verifier checks page prefixes, masks and ordinals, padding, payloads, signed floors, and every tail's physical enclosure. It reuses independent earlier reviews from the project tree. No producer code, scored data, cost or runtime claims enter this review.

## Accuracy and sufficient separation

Let \(X\) be the true four-vector in least subnormal units, \(m=\|X\|_2\), \(K=2^{522}\), \(h=1/K\). The [Carry screen](../carry_math/REVIEW.md) gives \(m>1/5\) and \(\|X\|_\infty<32+2^{-80}\). Put \(M=2^{672}\). Subtracting the smallest physical projection leaves the ratio unchanged. Downward rounding of the elementary factor and each recurrence step loses at most \(2/M\) additional relative mass per step because both exact quantities are at least one. Through 4,096 steps the loss fraction is at most \(8192/M\).

The true mean is a convex combination of the retained mean and the discarded mean. Both have coordinates bounded by \(2^{133}\). The crude grid error is at most \(8192 K 2^{134}/M=1/8\). The retained coordinates are consequently below 34 in magnitude. Reusing convexity bounds the grid error by \(8192 K(2^{133}+34)/M<0.063\). Signed flooring adds less than one. Radius two covers the result, with \(|\mu|+2<33K<2^{531}\) in each lane.

Let \(\eta\) be the optimum relative residual and \(g=|\eta-0.1|\). The center error plus radius per lane is below \(\lambda=3.063h\). Distance to the nearest admissible vector is 1-Lipschitz. The proposed residual at every corner is at most \(\eta m+2\lambda\), and the interval lower residual norm is at least \(\eta m-2\lambda\). The upper and lower target norms are within \(2\lambda\) of \(m\). Thus a HOLD requires \(gm\le2.2\lambda\). Already the crude 1/8 estimate yields \(gm\le6.875h\), enough when \(m\ge1\).

When \(m<1\), HOLD forces \(\eta<0.101\). A nearest word vector is nonzero with norm at most \(1.101m<\sqrt2\), hence has one unit coordinate and three zeros. Thus \(1/m\le1.101\) and \(\|X\|_1/m\le1+\sqrt3\eta<1.18\). For every box point \(X+u\), projecting onto \(X/m\) bounds the norm decrease by \(1.18\lambda\). Expanding the square and using the tangent bound for the square root bounds the increase by \(1.18\lambda+2\lambda^2/m<1.2\lambda\). This includes the point giving the upper norm. Now HOLD requires \(g\le(2+0.12)\lambda/m<7.15h\).

## Preservation even if rounding changes

Put \(H_0=2^{-496}=2^{26}h\). Both centers floor the same retained mean. Their difference in each coordinate lies in \([0,H_0-h]\), even for negative coordinates. Every new interval is nested in its predecessor. The tiny and strict exclusion tests are monotone under this inclusion. The lower residual is the distance from each interval to the nearest lattice point, and the upper magnitude can only decrease.

For a positive vote the old proposal still passes everywhere in the new box. If rounding changes, let \(y\) be the new center in a changed lane and \(k\) the old proposal there. Then \(|y-k|\ge1/2\) and \(|y|<32.5\). For \(G(y,k)=100(y-k)^2-y^2\), the derivative magnitude is at least \(2(50-32.5)=35\). Moving by \(H_0\) along that derivative stays in the old box and increases the polynomial by at least \(35H_0\). The summed old polynomial at the new center is therefore at most \(-35H_0\). Rounding to nearest cannot increase the sum there. Each new derivative has magnitude below 166, so all four lanes together increase by at most \(4(332h+396h^2)<35H_0\) on the new box. The new positive gate passes. At an old center of 0.5 and a new center of \(0.5+h\), for example, the words are 0 and 1. A companion lane of 20 makes both positive. This example concerns arithmetic centers only.

## Widths and exact squares

For mass \(T<2^{695}\) and signed sum \(|V|\le128T<2^{702}\), form \(q=\lfloor 2^{320}V/T\rfloor\), \(r=2^{320}V-qT\). The two dividends \(2^{320}V\) and \(2^{328}r\) require at most 1,022 and 1,023 magnitude bits. The second bound has no spare bit. The quotient needs at most 328 bits. Split \(T\) at 336 bits for the product with \(q\), with at most 359 bits per input. The result \(2^{328}q+\lfloor2^{328}r/T\rfloor\) is the exact signed floor.

For nearest even integer \(k\) let \(z=kK\). The positive comparison squares \(|99\mu-100z|+198\) against \(10z\) and sums by side, accepting equality. This follows from completing the square in \(G\). The negative comparison uses \(10(|\mu-z|-2)_+\) and \(|\mu|+2\) with strict inequality, plus the tiny test. Constants multiplying long quantities must use shifts and additions. Magnitudes before squaring are at most \(320K\).

Write \(B=2^{261}\) and a magnitude as \(aB+b\). Then \(a\le320B\) fits 270 bits. Compute \(u,w=\operatorname{divmod}(b^2,B)\) and \(q,r=\operatorname{divmod}(2ab+u,B)\). The square in base \(K\) is \((a^2+q,rB+w)\). Every sum must propagate the carry from its lower component before lexicographic comparison. The middle term fits 532 bits, each pairwise low sum 523, and the accumulated high component fits 541 bits because \(4(320K)^2/K<2^{541}\). Never form the full square on the bounded path.

## Interface and replay

Load [verify.py](verify.py) via Python's standard library from the intact project tree. The function `layout(rows, quartz, packet, rom)` returns the Carry mapping. Use `verify_truth(truth, item)` for physical containment. For a decoded screened tail, `gate(box)` returns proposed words and an inclusive gate boolean. The function `vote(box)` returns proposed words and YES, IMPOSSIBLE or HOLD. The latter assumes the screened nonzero witness. It directly tests the endpoint polynomials and minimizes interval distances over the local BF16 lattice with arbitrary precision.

[checks.py](checks.py) reuses earlier synthetic packet controls and rebuilds all changed payloads by direct row summation. Seven packets covered 3,808 addresses, including 384 independently refereed tails. The controls tested all 545 counts, 31 packet mutations, two cross-version rejections, 212 divisions, 721 votes, 171 low carries and 96 changed proposals on prior conclusive votes. The width stresses include off-screen arithmetic values. These controls do not establish a production input exhibiting changed words. [Results](results.json) replayed with ordinary and optimized isolated CPython 3.12.14 on Linux CPU 3, nice 19, single-threaded.

~~~sh
cd split_review
taskset -c 3 nice -n 19 python3 -IBS checks.py | cmp - results.json
taskset -c 3 nice -n 19 python3 -IBS -O checks.py | cmp - results.json
taskset -c 3 nice -n 19 sha256sum -c SHA256SUMS
~~~
