# Independent Quartz arithmetic review

The requested **\(10^{-10}\)** separation survives the proposed reduction to 234 fractional bits. A sharper sufficient separation is **\(10^{-11}\)**. The original five-field certificate still encloses the unnormalized mass and numerators. This review checks the mathematical specification with the [original Atlas format](../atlas/NOTE.md), arithmetic references, and small independent controls. It does not verify any new implementation or workload.

The claims require 2,048 legal bounded integer rows, one of the 544 legal signed queries, the verified floor table and corresponding addresses, exact signed accumulation before the final shift, correctly sealed packets, exact zero masks, the frozen nearest-even gate and strict and tiny exclusion tests, and the full online budget. There is no claim about every smaller cap, malformed records or optimal performance.

## Critical implementation guard

**Use the new numerator allowance during zero screening as well as interval decoding.** For \(q=(1,1)\) take 1,024 copies of the pair \((0,0,128,0,0,0),(1,-1,-128,0,0,0)\). Every projected logit is zero. Separate axis floors break the tie between the two products. The first numerator's integer center becomes

```text
206668327358676309924765036971693997383
```

This exceeds the old threshold 425,984,001. The old screening rule misses the projected zero, leaving mask 14. With the new directed errors the unmodified gate and exclusion functions then give a **false IMPOSSIBLE**. The correct projected witness gives mask 15 and an all-zero delivery. The [receipt](limits.json) preserves this negative control using private instances of the original numerical functions. Keeping the old radius in the kernel also fails containment.

The full-key zero shortcut and reusable primitive-ray witnesses are valid. For an unmasked true zero the center must have magnitude at most the new allowance. Aggregate integer coefficients at equal true projected logits to certify zero. Equal projection groups persist under nonzero integer rescaling and sign reversal. Conversely a nonzero Laurent polynomial in \(\exp(1/512)\) cannot vanish by transcendence. Tiny exclusion relies on knowing the vector is nonzero.

## Table, contraction and widths

Let \(P=2^{234}\), \(Q=2^{344}\) and \(F(t)=\lfloor P e^{t/512}\rfloor\). Enumerating the 8,481 products \(ax\) gives exactly 1,913 codes. The [checker](limits.py) obtains directed floors by integer Horner evaluation at 330 fractional bits, with the degree-120 positive Taylor tail bounded by \(2\cdot4^{121}/121!<2^{-330}\). Negative arguments use a directed reciprocal. All 1,913 match the independent frozen Atlas Q344 floors shifted by 110. The sorted little-endian 30-byte table digest is in the receipt.

| ROM region | Bytes |
|---|---:|
| Unsigned floors | 57,390 |
| Two-byte axis index map | 8,194 |
| Query addresses | 2,178 |
| Setup schedule | 1,088 |
| **Total** | **68,850** |
| Remaining | 799 |

Twenty-eight entries exceed the signed 30-byte range. A two-byte field can address either an index or byte offset within the floor table. The axis map is incomplete for joint logits. For instance \(15\cdot128+1=1921\) is absent. Resolve the two axis codes separately. The existing tree still holds 544 records of 28 bytes in 31 slots, accessed one slot per request.

For \(u=e^{ax/512}, v=e^{by/512}\), the floor-product error is nonnegative and strictly below \((u+v)/P\). The query diamond implies \(u+v\le 1+e^4<56\). Distribute integer multiplication across the first-axis grouped sums, accumulate all signed products at Q468, then floor once by \(2^{124}\). Since \(P^2=Q\,2^{124}\), mass and componentwise numerator errors in Q344 units are bounded by
\[
 E_D=56\cdot2048\cdot2^{110}+1,\qquad
 E_N=56\cdot262144\cdot2^{110}+1.
\]
Floor a negative sum toward minus infinity. Intermediate truncation changes the arithmetic and needs its own error accounting.

For the 64 axis-aligned queries \(F(0)=P\). The same center equals the single-axis sum shifted left 110 exactly. This shortcut allows \(E_D=2^{121}\), \(E_N=2^{128}\) without final truncation error. The uniform constants remain safe on these queries.

| Quantity | Maximum magnitude bits |
|---|---:|
| Axis floor | 240 |
| First pass mass, signed channel | 251, 258 |
| Complete Q468 mass, signed channel | 485, 492 |
| Q344 mass, signed channel endpoints | 361, 368 |
| Rectangle gap and sum of squares | 502, 1,005 |
| Exclusion penalty product and squared sum | 817, 999 |

Every signed partial sum is bounded using absolute volume 262,144 and \(uv<55\). Even the separate operand bit lengths sum to at most 498, so the contractions need no wide arithmetic surcharge. The mass shift remains in 310–321, and the common numerator shift in 0–329. A signed 40-bit floor quotient fits even at its most negative endpoint. The directed bin for quotient \(j\), drop \(p\) and error \(E\) is exactly the conservative interval \([j2^p-E,(j+1)2^p-1+E]\) for the underlying true sum. The \(-1\) uses integrality of the center.

## Sufficient separation

Write \(D,N\) for the true Q344 mass and vector, \(C=2^{126}\), \(L=\|N\|\), \(m=CL/D\). Thus \(m\) is the target norm in least-positive-BF16 units. Set
\[
 D_*=2048Q/55,\quad L_*=D_*/(4C),\quad
 e=E_D/D_*,\quad f=E_N/L_*,\quad s=2^{-40}.
\]
The relative mass half-width is at most \(a=s(1+e)+e\). For \(m\ge1/4\), the norm of the four numerator half-widths relative to \(L\) is at most \(b=4s(1+f)+2f\). This follows from the top powers of two in the central mass and largest absolute central numerator. The Euclidean norm of four equal half-widths is one full width. Marked zeros only reduce it. For \(0<m<1/4\) replace \(L\) by \(D/(4C)\) in the absolute bound, using zero discarded width when the drop is zero. Then \(1+2b<2(1-2a)\) proves all endpoints below half a least unit. The exact nonzero witness makes the tiny exclusion valid. At true zero the mask gives the exact zero vote.

The original Atlas full-width constants still work because \(2a<2^{-38}\), \(b<2^{-37}\). Independently recomputing the original sufficient margins gives \(6.403\cdot10^{-11}\) for acceptance and \(5.530\cdot10^{-11}\) for rejection, both rounded up.

For a sharper bound consider the actual midpoints \(D_c,N_c\). Let \(z\) be the midpoint nearest BF16 vector in least units and \(p=\|CN_c-D_cz\|/(Dm)\). Clipping competitors into the unit cube can only help on the true target. If \(\eta\) denotes optimal relative error, then
\[
 (1-a)\eta-a-b\le p\le(1+a)\eta+a+b.
\]
For the upper bound compare with an optimum of norm at most \((1+\eta)m\). For the lower bound use \(\|z\|/m\le(1+b+p)/(1-a)\). The residual at every rectangle point, divided by \(Dm\), is at most \(p+b+a(1+b+p)/(1-a)=(p+a+b)/(1-a)\). Apply this at the true point.

At the vertices the target numerator norm divided by \(Dm\) is at least \(1-2b\). The inclusive gate accepts if \(((1+a)\eta+2(a+b))/(1-a)\le0.1(1-2b)\). In the strict exclusion rule let \(\gamma=a/(1-a)\). The norm of the nonnegative lower residuals before the factor 10, divided by \(2Dm\), is bounded below by
\[
 (1-\gamma)p-b-\gamma(1+b)-4/D_*
 \ \ge\ (1-2a)\eta-2(a+b)-4/D_*.
\]
Here \(1-\gamma\) retains the relative penalty on the midpoint error. The four ceilings add at most two units in norm. The corresponding upper norm is at most \(1+2b\). Both sides are therefore decided whenever
\[
 |\eta-0.1|>R,\qquad R=\frac{2.2(a+b)+4/D_*}{1-2a}.
\]
The direct bound gives \(R\approx1.000444172\cdot10^{-11}\). This number alone would not justify rounding the guarantee down to \(10^{-11}\).

### Why exactly \(10^{-11}\) works

Only the band \(0.095\le\eta\le1/2\) needs refinement. A nonzero optimal word vector has norm at least one least unit, hence \(m\ge2/3\). The BF16 normal relative rounding bound and subnormal absolute half-step give \(\eta\le1/256+1/m\). Consequently \(m\le1/(0.095-1/256)\).

Let \(K,J\) be the largest powers of two at most the central mass and largest absolute central numerator, respectively. In this band both shifts are positive. Put \(A=K/D,\ B=J/L\). Then actual half-width ratios satisfy \(a'+b'\le s(A+4B)+e+2f\), with \(A\le1+e,\ B\le1+f\).

Suppose \(A+4B>5-1/64\). Then \(A>1-1/64-4f\) and \(B>1-(1/64+e)/4\). In the dominant central coordinate the corresponding true magnitude divided by \(L\) is at least \(B-f\). A candidate placing the power of two \(CJ/K\) in that coordinate with matching sign and zero elsewhere has norm relative to the target \(v=B/A\). The rational bounds give \(1/2<CJ/K<16\), so this is a valid subnormal word. Its squared relative error is at most
\[
 (1-v)^2+2v(1-B+f)<0.008189<0.095^2 .
\]
This contradicts optimality. Hence \(A+4B\le5-1/64\). Use \(s(5-1/64)+e+2f\) for \(a+b\) in the numerator of \(R\), keeping the conservative \(a\) in the denominator. The result is below \(9.974\cdot10^{-12}\), proving the stronger claim. The same comparison passes for the one-axis constants.

## Accounting and limitations

For the unchanged Atlas traversal with two ROM fetches per weight, the replacement saves ten arithmetic credits per 148,289 axis lookups, four per 699,040 second-pass products with their additions, and two per 2,720 final shifts. The resulting setup estimate is **4,726,420** plus 26,632 per distinct witness pass and one per eligible query. Logical ROM traffic is 4,746,336 bytes including setup schedule reads. This estimate retains the original exclusions for host management and physical addressing, gives no one-axis discount and excludes fixed table construction. Another traversal or a changed number of exceptional passes changes the total. The old one-slot query tariff remains bounded by 472 credits through the vote and 726 with exclusion under the specified arithmetic.

The compressed bins can still straddle the decision boundary. The checker constructs one such arithmetic bin and observes HOLD. That control establishes interval ambiguity only, without claiming a physical input realizing the bin. No new implementation, generator, scored workload or performance run was inspected.

## Replay

The [standard](limits.json) and [optimized](limits_optimized.json) receipts each passed 13,485 checks on local Linux CPU 0 with Python 3.12.14. They agree outside runtime metadata. From this directory run

```sh
umask 077
export TMPDIR="$PWD"
taskset -c 0 python3 -IBS limits.py
taskset -c 0 python3 -IBS -O limits.py
```
