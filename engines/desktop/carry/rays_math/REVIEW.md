# Independent review of projected exceptions

The supplied \(2^{-85}\) claim is sound under the guards below. The **fixed 64-byte branch** admits a stronger sufficient separation of \(2^{-87}\) uniformly. On signed queries with \(|a|+|b|\le2\), \(2^{-92}\) suffices. At norm one a concrete selected-branch HOLD disproves \(2^{-93}\) as a blanket guarantee.

**Scope.** Require 2,048 valid bounded planar rows, a legal signed query, correct ROM, matching verified sealed data and a selected nonzero direction. The actual query must hit the corresponding bank entry with the full budget, the stated interval construction, nearest-even midpoint proposal, inclusive rectangle gate and existing strict or tiny tests. The claims exclude the unselected paths, a different dispatch policy, budget denial and malformed records. A valid zero-witness path handles vector zero separately. This is a mathematical review with executable checks. Full router and tariff audits are separate.

## Root filter and layout

The first nonzero scalar homogeneous moment yields a necessary condition for higher vector vanishing order. Its projective root bound accounts for the vertical direction. Exact-zero directions require the independent projected aggregation test. Across 160 primitive rays the largest eight signed multiplicities are 32, 32, 16, 16, 10, 10, 10, 10. Seven need 8,064 bytes and eight need 8,704 in the 64-byte format. The seven-entry header and tail suffice for every candidate if the first degree is at most seven and mode 3 is active. The ordered search can omit a useful eighth root.

[Controls](controls.py) realize these counts using products of seven or eight binomials perpendicular to the highest-multiplicity directions, together with independent order-\(d+1\) differences along each axis. These two columns ensure every direction has nonzero vector numerator. Two further controls show the filter's limits. The columns \(1-X,1-Y\) give a first-column root where the other column remains order one. Orders 24 and 25 along separate axes give a special direction beyond the search cutoff of 22. The Relift endpoint test preserves projected coefficients by linearity, including signed strides. It only applies along the specified ray. The additional length and packing tests can decline valid projections.

## Rounding and stronger separation

Use the submitted \(Q=2^{344}\) units for true \(D,N\), \(C=2^{126}\), \(X=CN\), \(m=\|X\|/D\) and \(M=\|N\|\). Word vectors in this calculation are lifted to minimum-subnormal units. Let \(D_*=2048Q/55\), \(M_*=D_*/2^{128}\). The independent Padé check covers all 4,097 split centers. Write \(e_D=59392,\ e_N=7602176\). A signed right shift floors even a negative center. The discarded magnitude is strictly below one grid step. With the submitted symmetric radii this encloses truth. Clipping to \(\pm128D_h\) preserves truth and cannot increase coordinate widths.

For field width \(w=100\) or 200, use
\[
 a=\frac{2^{361-w}+e_D}{D_*},\qquad
 b=2\left[\frac{1+e_N}{M_*}+2^{2-w}\left(1+\frac{e_N}{M_*}\right)\right].
\]
Indeed \(2^p\le1+2^{2-w}(M+e_N)\) for \(p=\max(0,\mathrm{bitlength}(\max_i |n_i|)-(w-1))\), using central integer numerators \(n_i\). Thus \(aD\) bounds mass half-width and \(b\max(M,M_*)\) bounds the Euclidean norm of numerator half-widths. For exact Q344 centers at 256 bytes use \(a=e_D/D_*, b=2e_N/M_*\). This covers radii of 29 times population or projected absolute volume under the same worst-case bounds.

If \(m<1/4\), apply the absolute bound at \(D/2^{128}\) in place of \(M\). Every numerator endpoint has magnitude at most \((1+2b)D/2^{128}\), while \(D_l\ge(1-2a)D\). Since \(1+2b<2(1-2a)\), the tiny test excludes all words for a known nonzero target. Zero is then nearest and fails with relative error one.

For \(m\ge1/4\), take true rectangular midpoints \(X_c,D_c\) **after** clipping. Let \(z\) be the clipped nearest midpoint vector and \(P=\|X_c-D_cz\|/(Dm)\). True optimal words can be clipped because the physical output is in the unit cube. Then
\[
 (1-a)\eta-a-b\le P\le(1+a)\eta+a+b .
\]
The upper bound compares with an optimum whose norm is at most \((1+\eta)m\). For the lower bound observe \(\|z\|/m\le(1+b+P)/(1-a)\). At every box point the residual divided by \(Dm\) is at most \(P+b+a(1+b+P)/(1-a)=(P+a+b)/(1-a)\). Apply this at truth. At each corner the target norm in the same units is at least \(1-2b\). Therefore the inclusive gate accepts whenever
\[
 ((1+a)\eta+2(a+b))/(1-a)\le(1-2b)/10.
\]

For exclusion set \(\gamma=a/(1-a)\), bounding \((D_h-D_l)/(D_l+D_h)\). In `strict` divide the norm of the nonnegative lower residuals before the factor 10 by \(2Dm\). Retain the factor \(1-\gamma\) on the midpoint residual, using the reverse triangle inequality for coordinatewise subtraction and clipping to zero. The four ceiling errors have norm at most two. This gives
\[
 (1-\gamma)P-b-\gamma(1+b)-4/D_*
 \ \ge\ (1-2a)\eta-2(a+b)-4/D_* .
\]
The corresponding upper norm is at most \(1+2b\). Consequently a sufficient separation on both sides is
\[
 |\eta-1/10|>R,\qquad R=\frac{(11/5)(a+b)+4/D_*}{1-2a}.
\]
The strict comparison is essential. Every reported dyadic value is strictly larger than its checked \(R\).

## Conditional storage projections

The initial proof suffices with \(M_*=D_*/2^{128}\). It can be strengthened. For \(\eta\le1/9\) an optimum is nonzero, hence has norm at least one minimum unit. Therefore \(m\ge9/10\). Recompute \(b\) with \(M_*=(9/10)D_*/2^{126}\) for this band only. For \(\eta>1/9\) the initial bound already decides since \(1/90\) exceeds every initial margin. This improves the 256-byte result by two bits.

| Signed entries selected | Bytes per entry | Meaningful bits | Initial sufficient gap | Strengthened uniform gap |
|---|---:|---:|---:|---:|
| 65–126 | 64 | 509 | \(2^{-87}\) | \(2^{-87}\) |
| 33–64 | 128 | 1,008 | \(2^{-187}\) | \(2^{-187}\) |
| 1–32 | 256 | 1,880 | \(2^{-196}\) | \(2^{-198}\) |

The table assumes the proposed adaptive choice. Only the fixed 64-byte implementation was executed here. The 128-byte projection uses a 200-bit mass shifted by 161, four signed 200-bit numerators with at most 169 dropped bits and an eight-bit shift. The 256-byte projection uses five 47-byte exact signed Q344 centers with no extra truncation. Each size divides 512 and the proposed counts fit slots 16–31. Wider layouts require the reader to know the **total** signed count before deriving the offset. Storage capacity alone does not establish a complete implementation or billed dispatch.

[Exact fractions](widths_2.json) include per-norm checks with the lower mass bound \(2048Q/\exp(h/4)\), using a rational upper bound for the exponential. For 64-byte records the exponents of sufficient dyadic gaps are 92 for \(h=1,2\), 91 for 3–5, 90 for 6–7, 89 for 8–10, 88 for 11–13 and 87 for 14–16. Here \(h\) is the signed query's actual 1-norm.

## Equality and true rounding

At a nonzero target let \(z\) now denote a fixed physical BF16 vector. If its squared relative error \(r\) is algebraic, then
\[
 \|N(t)-128D(t)z\|^2-r\|N(t)\|^2
\]
is a Laurent polynomial over the algebraic numbers, using unscaled exponential sums with monomials \(t^{q\cdot p}\). Its value is zero at the transcendental number \(t=\exp(1/512)\), so it vanishes identically. Evaluate at one. On selected rays the first degree is positive, so \(N(1)=0\), \(D(1)=2048\), forcing \(z=0\). Thus every nonzero word vector on the selected nonzero path has transcendental relative error. Likewise an algebraic output coordinate must equal its signed total divided by \(2^{18}\). Every nonzero selected coordinate is therefore transcendental and has no nearest-word tie.

More generally, on any legal nonzero target with optimal \(1/128\le\eta\le1/2\), the squared optimum is transcendental. BF16 rounding gives \(\eta\le1/256+2^{-133}/\|y\|\) from the normal relative bound and the subnormal absolute half-step in four coordinates. Thus \(\|y\|\le256\cdot2^{-133}\) and \(\|z\|\le512\cdot2^{-133}\). At one, the polynomial identity with nonzero integer \(N(1)\) would require \(2^{18}\|z\|\ge1/2\), impossible. If \(N(1)=0\), zero words would have error one. This excludes an exact optimum of 10% and supports eventual adaptive resolution. It supplies no fixed precision by itself. Arbitrary suboptimal words on unrestricted streams can tie, as with a scalar target \(5/8\) and word \(9/16\).

## Counterexamples and replay

[The receipt](controls.json) covers 152 hits with a synthetic mode-3 prefix and the real fixed 64-byte exception encoder and reader. The isolated [harness](harness.py) bypasses the experiment drivers and full base routing. Each nonzero witness is justified by the synthetic polynomials. Direct row sums, all sealed fields, directed enclosures, corner votes, strict logic and the independent oracle were checked. Results were 129 deliveries, three exclusions and 20 HOLDs on deliberately difficult controls.

[The close cases](close.py) use \(4(X-1)^{13}\) along the x query. Mixed finite differences of zero-sum key counts tune mass while extra signed pairs cancel at equal x. Exact Padé bounds verify the resulting offsets. Calling `rows("-1e-30")` and `rows("1e-30")` gives opposite true outcomes and identical queried entries at \((1,0)\). Both HOLD. Translating all x by −122 for `rows("1.25e-28")` gives an impossible HOLD at offset between \(1.2498617413\) and \(1.2498617414\) times \(10^{-28}\), above \(2^{-93}\). This is a limit of the selected **64-byte** branch. The adaptive schedule would choose a wider record on these simple one-root inputs.

Reproducible local CPU 0 commands follow. [explore.json](explore.json) preserves the construction search and over-budget plans. The first harness smoke test confused 14,336 payload bytes with the 20,480-byte padded raw wire. The current harness checks length and padding. [widths.json](widths.json) records the initial checker archived as `widths_v1.py`. The active [checker](widths.py) produces `widths_2.json`.

```sh
umask 077
export TMPDIR="$PWD"
taskset -c 0 python3 -IBS bounds.py
taskset -c 0 python3 -IBS widths.py
taskset -c 0 python3 -IBS controls.py
```
