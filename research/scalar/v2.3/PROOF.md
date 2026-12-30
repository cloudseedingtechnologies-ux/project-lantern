# When cancellation can be merged | Lantern × Evidence Engine 2.3

Research proof draft, 28 December 2026. The guarantees here use the bounded scalar alphabet below and correctly built records. Results are independently checked by arithmetic, without a formal kernel.

## 1. Contract and layout

A stream has 16 consecutive 128-row pages. Rows contain signed integer ticks $(k_i,v_i)\in[-128,128]^5$ and a query uses nonzero integer tick $|q|\le16$. Put $w_k=\exp(qk/512)$, $n_k=\#\{i:k_i=k\}$ and $S_k=\sum_{i:k_i=k} v_i$. Then

$$D=\sum_k n_kw_k,\quad N=\sum_k w_k S_k,\quad y=N/(128D),\quad 100\|y-z\|_2^2\le \|y\|_2^2.$$

The delivery $z$ is the actual four-word BF16 vector. At zero only zero passes. A HOLD establishes no claim about feasibility.

G uses the v2.2 physical page hierarchy and sums same-key rows within each page. P and X reassign the 31 records. At sealing, accumulate one half at a time into $257\times5$ signed 32-bit scratch words (5,140 B). Range $s=0,\ldots,7$ contains 32 keys starting at $32s-128$ with one additional key +128 in the last range. Slots $16+2s+h$ hold the eight ranges for half $h=0,1$. In each 512-byte record use a 2-byte unsigned count and four 3-byte signed sums per key. The maximum occupancy is 462 bytes and the largest signed magnitude is 262,144. Accumulation is coordinate addition. Thus the summary of any disjoint union fits by **eight** independent merges, provided the final length is at most 2,048. The merge is associative and commutative, including at the highest legal mass. A cancelled key keeps its denominator mass.

Slots 8–15 are the merged ranges. Slots 4–7 convert adjacent ranges into moments. Slots 2, 3 and 1 combine disjoint key supports by addition. All upper fields remain independent of row order for fixed degree. Merging already absolute-valued moments with overlapping supports loses information. To extend the stream within the bound, add to key counts and sums and rebuild the affected moment path. Grow beyond 2,048 only after rechecking widths and budgets. No incremental-update benchmark here.

P tries slot 1, then only on failure tries slots 8–15. X takes just the second route. This is a two-stage adaptive layout. G controls for page order and the prior traversal. We change the traversal and sealing layout while retaining the same caps. We do not require a single chronological parent to reconstruct the eight ranges.

## 2. Exactly what is lost by local cancellation

Take degree $m\in\{6,7\}$, knots $g_j=16(2j-m)$ and $\phi_j(k)=\prod_{t<j}(k-g_t)$. For each column $c_k$ of $(n_k,S_k)$ store $M_j=\sum_k c_k\phi_j(k)$ for $0\le j\le m$, and $R^\pm=\sum_k(\pm c_k\phi_{m+1}(k))_+$. The shared grid and exact linear fields are unchanged. The slots require 440 or 500 bytes.

The difference $R^+-R^-$ agrees for both groupings. If $S_{pk}$ denotes the sum on page $p$ for one coordinate, **each** sign bucket drops by exactly

$$\Delta=\frac12\sum_k |\phi_{m+1}(k)|\left(\sum_p|S_{pk}|-\left|\sum_p S_{pk}\right|\right)\ge0.$$

This follows by writing the positive part as half the sum of the signed and unsigned terms. In the count column the drop is zero. For a common residual coefficient interval $[a,b]$, the lower endpoint rises by $(b-a)\Delta$ and the upper falls by the same amount before final outward rounding. Directed rounding preserves inclusion. For a fixed candidate, any proof valid on the older root box remains valid on this one. A changed midpoint proposal can change the words, so the empirical preservation claim is tested separately.

For completeness, the Newton interpolation remainder is $\phi_{m+1}(k)f[g_0,\ldots,g_m,k]$ for $f(x)=\exp(qx/512)$, with the continuous interpretation at a knot. Its divided difference has extrema at domain endpoints. Indeed it is the integral of $f^{(m+1)}$ on simplex-weighted arguments with the usual simplex volume measure. The derivative in the last argument integrates the nonnegative last barycentric weight times $f^{(m+2)}$, which has constant sign. The integral formula follows by induction from the fundamental theorem of calculus, integrating between two last arguments and splitting their barycentric weight in the integral. The endpoints are not knots. The reader bounds their divided differences by subtracting the interpolant and dividing by the signed endpoint product. The common denominator is $32^m m!|\phi_{m+1}(128)|$. These facts justify the inherited directed integer kernel. Zero key variance admits the direct constant-weight branch.

## 3. Gate and audit

For each integer $t$ with $|t|\le2048$, the table holds $\lfloor 2^{128}\exp(t/512)\rfloor$. Add one for the upper endpoint except at zero. All 4,097 intervals are verified independently using rational series at a scaled argument, repeated squaring and directed reciprocals. Signed multiplication reverses endpoints where needed. With $D_{\min}>0$, completion of the square gives

$$100\|y-z\|^2\le\|y\|^2 \iff \|99N-12800Dz\|\le1280D\|z\|.$$

The norm minus the right-hand side is convex in $(D,N)$. Each of the two D endpoints uses the farther numerator endpoint independently on each coordinate, then adds squares. This is necessary and sufficient for the full rectangle. The rectangle can exceed the physical uncertainty set. The proposal is the coordinatewise unit-clipped quotient of box midpoints rounded to nearest BF16, ties to even. The check applies directly to its exact lifted bits. It does not promise nearest rounding to the unknown physical target. The independent gate also checks all 32 corners by the original error inequality.

## 4. A sufficient guarantee independent of page order

If every $S_k=0$, the direct box has zero numerator and positive denominator. The converse uses only the standard transcendence of $e$. For nonzero $q$, $r=\exp(q/512)$ is transcendental since $r^{512}=e^q$. A nonzero integer polynomial cannot vanish there. Multiply the Laurent sum by $r^{128}$ and apply this in each coordinate. The online zero proof needs only the forward implication.

For $N\ne0$ set $a=\sum_k w_k|S_k|$ with coordinatewise absolute values, $\kappa=\|a\|/\|N\|$ and $d=55/2^{128}$. The bound $e^4<55$ follows from the series and the geometric bound in bounds23.py. Every point in the fine box satisfies

$$|D'-D|\le dD,\qquad \|N'-N\|\le d\|a\|,\qquad
\frac{\|y'-y\|}{\|y\|}\le\eta=\frac{(\kappa+1)d}{1-d}.$$

Each individual table endpoint differs by at most $2^{-128}$. Division by the smallest possible weight explains the factor 55. The quotient of midpoints is one such $y'$. Clipping decreases distance to the true $y$, which lies in the unit cube. Rounding the clipped vector changes its norm-distance by at most $(1+\eta)\|y\|/256 + 2^{-133}$, by half an ulp per coordinate including four subnormal half-steps. For every box point, by the triangle and reverse triangle inequalities when $\eta<1$,

$$\frac{\|z-y'\|}{\|y'\|}\le B=\frac{2\eta+(1+\eta)/256+2^{-133}/\|y\|}{1-\eta}.$$

As $\|a\|\ge1/55$ for a nonzero integer sum and $D\le55\cdot2048$, $\kappa\le 2^{99}$ implies $\|y\|\ge1/(55^2\,2^{18}\,2^{99})>2^{-129}$. Substitute to get $B<1/15$. Thus X passes, and P either passed its earlier gate at 1/10 or will pass X. The guarantee on X does not transfer to a different early proposal. These inequalities are for the analysis only. No condition number or oracle enters the reader.

### Follow-up after scoring

Four queries were outside or unresolved by the sufficient test. All are covered by a stronger family argument. For finite-difference order $1\le p\le11$, use $2^{11-p}\binom pj$ copies at key $a+j$ with values $(-1)^{p-j}v$, where $v$ is a common nonzero integer vector. Then $h=|(r-1)/(r+1)|$, $\kappa=h^{-p}$ and $\|y\|=\|v\|h^p/128$. Since $e^{|q|/512}\ge1+1/512$, $h\ge1/1025$. Hence $\kappa\le1025^{11}$ and $\|y\|\ge1/(128\cdot1025^{11})$. The rational bound in extension.py yields $B\le0.004347571<1/200$ for X on this entire family, including every legal shift. That improves the analysis without changing any decision. It also checks the row multiplicities and signs for all 32 generated examples.

### A genuine limit

Use the signed coefficients of $(r-1)^{15}$ at keys 0 through 15 in the first value column, splitting each coefficient into integer ticks of magnitude at most 128. Pad to 2,048 at key zero with zero values. At query 1, $D\ge2048$ and $0<y_1\le511^{-15}/(128\cdot2048)$ since $e^{1/512}\le512/511$. Even $1.1y_1<2^{-133}$, the smallest positive BF16. The zero vector has 100% error and every nonzero vector is too far away. Abstention is correct. This control is separate from every panel.

## 5. Prefix-state lower bound

Assume a fixed-size deterministic state with no prefix reread or other prefix-dependent evidence. It must certify every exact zero after a continuation and never certify zero against a nonzero target. Use a 1,024-row prefix with four rows at 253 keys and three at four more. Each of four sums per key independently takes 1,025 or 769 integer values. A suffix with precisely negated values cancels one chosen prefix, while every different array gives a nonzero polynomial in at least one coordinate at query 1. Two different arrays therefore cannot share a state. The lower bound is

$$\lceil\log_2(1025^{1012}769^{16})\rceil=10275\ \text{bits},$$

or 1,285 bytes. The separate 256-key argument in independent23.md yields a compatible weaker count. This excludes a single 512-byte chronological state under that completeness premise. It does not exclude multirecord layouts, prefix rereads or a permissive HOLD policy. It does not prove eight records optimal.
