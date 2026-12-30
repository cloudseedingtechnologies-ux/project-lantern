# Carry arithmetic review

**Conditional verdict.** A correctly routed Carry vote decides whenever \(|\eta-0.1|\ge 7.261\,2^{-F}\), where \(\eta\) is the optimal BF16 relative error. The simpler binary gap \(2^{3-F}\) works. Over the entire schedule this gives \(2^{-41}\). **Up to 228 flagged addresses, every conclusive ordinary Quartz verdict is preserved.** The last result concerns feasibility and delivery, without requiring identical words on flagged addresses. The proof does not predict losses above 228.

Assume legal rows and queries, a correct ROM, exact sealing, matched addresses, signed floors, and full budget. Unflagged queries use the [reviewed first vote](../halo_math/REVIEW.md), including its true-zero witness. Flagged entries use the four 20-bit low parts in place of the jammed fields and vote directly at the precision below. These fields alone give no guarantee of reproducing the earlier jammed proposal. This review checks the mathematical design independently of packet code and scores.

## Screen and transport

Write \(X=2^{126}N/D\) in least BF16 units, \(m=\|X\|_2\), and let \(c=p-t+125\) use the original numerator and mass drops. At \(c\le-2\) the first vote has maximum jam magnitude at most 7, giving tiny or strict exclusion on a known nonzero target. At \(c\ge5\), \(m>15\) suffices for the first positive gate. On the retained interval \(-1\le c\le4\), original center bit lengths and the [Quartz allowances](../quartz_math/REVIEW.md) give
\[
 1/5 < \|X\|_\infty < 32+2^{-80}.
\]
Indeed the precompression ratio is between \(2^{c-1}\) and \(2^{c+1}\), with additive numerator error below \(2^{-89}\) in least units and relative mass error below \(2^{-222}\).

For \(n\) flagged addresses put \(h=\max(1,\lceil n/19\rceil)\), \(W=\min(64,\lfloor128/h\rfloor)\), \(F=\min(496,8W+12)\), \(K=2^F\). Thus \(4hW\le512\). The [schedule](results.json) checks every \(0\le n\le544\), including the empty case.

| Flagged addresses | Signed high bytes per lane | Fractional bits |
|---|---:|---:|
| 1–38 | 64 | 496 |
| 39–57 | 42 | 348 |
| 58–190 | 32 down to 12 | 268 down to 108 |
| 191–209 | 11 | 100 |
| 210–228 | 10 | 92 |
| 229–544 | 9 down to 4 | 84 down to 44 |

With \(C=2^{126}\), store \(\mu=\lfloor KCV/T\rfloor\) per coordinate. The bounds below give \(|\mu|+2<33K<2^{8W+19}\). Split by signed floor division by \(2^{20}\). Store the nonnegative remainder in 20 bits and the quotient signed in \(W\) bytes. Sign-extend the quotient, shift by 20 and add the remainder.

## Accuracy and preparation widths

For \(n\le57\), take \(M=2^{672}\), \(\rho=\lfloor M e^{1/512}\rfloor\). Subtracting the actual minimum projection from all ticks does not change the ratio. The recurrence \(w_0=M,\ w_{j+1}=\lfloor w_j\rho/M\rfloor\) for \(0\le j<4096\) loses less than \(2/M\) extra relative to the exact prefix per step. Both the exact factor and every prefix exponential are at least one. All weights are downward and the fractional lost mass is below \(8192/M\). The true mean is a convex combination of the retained and discarded means, each bounded by \(2^{133}\) per coordinate. Hence
\[
 |X_i-CV_i/T|<8192\cdot2^{134}/M=2^{-525}.
\]
At \(n\ge58\) the earlier direct or two-axis Prism bound is \(672\cdot2^{134-480}\) and \(F\le268\). In both regimes the error before the final floor is at most \(2^{-29}\) grid units. Radius two suffices.

Let \(H=2^{336}\). For \(x=aH+b,\ y=cH+d\) with low limbs in \([0,H)\), compute
\[
 \lfloor xy/M\rfloor=ac+\left\lfloor{ad+bc+\lfloor bd/H\rfloor\over H}\right\rfloor .
\]
Since \(w_j<3025M<2^{684}\), the upper limbs need at most 348 bits. Even the cross sum fits 686. Use the same method to square \(\rho\), then shift the result right 192 for the Q480 tick 2. Tick 1 uses \(\rho\) shifted by 192. Directed Taylor intervals independently verify both exact floors. The 85-byte value and eleven 61-byte floors at \(-2048,4,8,\ldots,2048\) bring ROM usage to 69,606 bytes, with 43 spare.

* Accumulate signed products by multiplying each limb by the tick or grouped coefficient before restoring the shift. Mass \(T<2^{695}\), signed partial magnitudes below \(2^{702}\).
* Split \(126+F=A+B\) with \(A=\min(310,126+F)\), \(B\le312\). Use \(q=\lfloor 2^AV/T\rfloor\), \(r=2^AV-qT\), and \(\mu=2^Bq+\lfloor 2^Br/T\rfloor\). This works for negative \(V\) because \(0\le r<T\). The two dividends fit 1,012 and 1,007 magnitude bits. In the recurrence branch \(|V|\le128T\), so \(q\) needs at most 318 bits. Compute \(qT\) by splitting \(T\) at bit 336 to avoid a multiplication input over 511 bits.
* The direct and two-axis Q480 paths retain the earlier 504-bit multiplicand and 984-bit accumulation bounds. Their scaled dividend needs at most \(504+126+268=898\) bits.

## Constant-scale vote

Round \(\mu/K\) to the nearest even-tie integer \(k\). The screen gives \(|k|\le32\), so these integers are subnormal words with sign, canonicalizing zero. For a box coordinate \(y\) in grid units,
\[
 (99y-100kK)^2-(10kK)^2=99\big(100(y-kK)^2-y^2\big).
\]
The largest absolute left factor over \(\mu\pm2\) is \(|99\mu-100kK|+198\). Sum squares and allow equality. The strict exclusion uses lower residuals \(10(|\mu-kK|-2)_+\) and upper magnitudes \(|\mu|+2\), since \(k\) minimizes the center residual. No extra denominator is needed. The four respective quantities before squaring are bounded by \(82K,320K,5K,33K\) using \(|\mu-kK|\le K/2\). Multiplicands need at most 505 bits and four-square sums at most 1,012.

The Euclidean midpoint error plus the norm of the radii is at most \(d/K\), \(d=2(3+2^{-29})\). Distance to the nearest word vector is 1-Lipschitz. Thus an unresolved address has \(g=|\eta-0.1|\le\alpha/(Km)\), \(\alpha=1.1d\), using the same residual argument as the [two-vote proof](../halo_math/REVIEW.md). Here \(m>1/5\), so \(\eta=1\) already triggers exclusion. Otherwise an optimizer is nonzero, \(m\ge1/(1+\eta)\), and \(g\le1.1\alpha/(K-\alpha)<7.261/K\).

## Why 228 flagged addresses preserve Quartz verdicts

Only \(g<10^{-4}\) needs attention. Ordinary BF16 rounding gives \(\eta\le1/256+1/m\), hence \(m<12\). Then every coordinate rounds on the unit subnormal lattice, so \(\eta m\le1\) and \(m<10.02\).

Use Q344 sums. Divide mass by \(2^t\) and numerators by \(2^t/C\). The **unpadded** real bin for mass is \([d,d+1]\) with integer endpoints and \(d+1\le2^{40}\). Each unmasked numerator bin has endpoints divisible by \(s=2^{c+1}\). Masked bins equal zero. All unpadded endpoints are interior to the old padded intervals in every unmasked coordinate, since both error allowances exceed one. The uncompressed center ratio \(X_b\), using zero on masked coordinates, lies in this unpadded box after normalization.

For a clipped word vector \(z\) in least units define \(G(Y,D,z)=100\|Y-Dz\|^2-\|Y\|^2\) in these divided units. Put \(b=4\) if \(c\ge0\), otherwise \(b=1\).

* For an old YES take its proposal \(z\). At every unpadded corner \(G<0\), since equality at an interior unmasked numerator value would violate the old gate by strict convexity along that coordinate. Integer divisibility gives \(G\le-b\). Separate convexity extends this over the unpadded box.
* For an old strict exclusion take the true optimizer \(z\). Let \(\ell_i\) be the distance between the unpadded numerator interval and \(z_i[d,d+1]\), and \(U_i\) the largest absolute numerator endpoint. The old lower residuals before the factor ten, divided by \(2\cdot2^t\), are at most \(\ell_i\). Indeed the [old bound](../atlas/NOTE.md) holds in each lane for every mass and numerator in its padded intervals, even when minimizing each lane separately. Its scaled upper bounds are at least \(U_i\). Thus \(G\ge100\sum\ell_i^2-\sum U_i^2>0\), an integer lower bound of at least \(b\) because the distances are integers and all \(U_i\) are even when \(c\ge0\). Tiny exclusion has \(\eta=1\), outside this band.

Dividing by the square of the uncompressed mass gives margin \(b\,2^{-80}\) at \(X_b\). A product of downward Q234 axis factors has relative loss below \((e^{-ax/512}+e^{-by/512})2^{-234}<56\cdot2^{-234}\). With \(D_*=37\cdot2^{344}\) below the true Q344 mass and \(u=56\cdot2^{-234}\), the final signed floor therefore gives
\[
 E=\|X-X_b\|_2\le {2C(128u+1/D_*)+12(u+1/D_*)\over1-u-1/D_*}<2^{-94}.
\]
Both choices of \(z\) have true residual norm below 2. The normalized polynomial changes by at most \(424E+99E^2<2^{-85}\). For YES an optimizer can only increase the passing margin. Finally \(100m^2(\eta+0.1)<2020\), or below 200 at \(c=-1\) since then \(m<3\). Dividing the remaining margin by this quantity gives \(g>2^{-89}\) in both cases. Hence \(F\ge92\), equivalent here to \(n\le228\), suffices.

## Replay

[check.py](check.py) checks all recurrence steps against an unrestricted integer reference, directed degree-240 Taylor bounds at 768 fractional bits, every schedule count, signed division and transport, and 714 literal-corner votes. The division stress includes off-screen signed extremes, explaining the 630-bit pre-storage quotient in the receipt. The reference can use wider intermediates than the modeled path. Both ordinary and optimized CPython 3.12.14 runs use local Linux CPU 4 at nice 19. The [receipt](results.json) contains logical arithmetic checks only. It does not certify the actual implementation, metadata, traffic or billing.

~~~sh
taskset -c 4 nice -n 19 python3 -IBS check.py | cmp - results.json
taskset -c 4 nice -n 19 python3 -IBS -O check.py | cmp - results.json
taskset -c 4 nice -n 19 sha256sum -c SHA256SUMS
~~~
