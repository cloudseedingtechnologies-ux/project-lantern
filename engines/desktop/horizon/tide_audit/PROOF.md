# Tide directional signs • independent audit

I found no false side, width violation, or unpaid certificate under the bounded input contract. The finite first-sign encoding recovers each of the earlier missed opportunities on the targeted wires. The proof covers signs on the finite lattice. A valid consumer still needs independent evidence that a rounding boundary is close enough to matter.

## 1. Which sign is proved

For 2048 rows with all integer keys and values in \([-128,128]\), project onto a primitive canonical direction \((u,v)\) with \(u\ge0\), \(v>0\) when \(u=0\). Set \(h=u+|v|\), \(1\le h\le16\). The score \(s=ux+vy\) has span \(d\le256h\). Test signed radii \(k=\pm1,\ldots,\pm\lfloor16/h\rfloor\). In particular \(d|k|\le4096\).

For one lane, let \(V_s,c_s\) be the tick total and count at score \(s\), \(T=\sum_s V_s\), and \(N=2048\). The difference of the weighted target from its unweighted anchor in least subnormal units is

\[
\frac{2^{126}}{N\sum_s c_s e^{k(s-s_{\min})/512}}
 \sum_s r_s e^{k(s-s_{\min})/512},
\qquad r_s=N V_s-c_sT .
\]

The prefactor is positive for either radial sign. The anchor is \(2^{115}T\). Zero and exact unweighted BF16 midpoints qualify. All residuals zero prove the identity tag. A nonzero residual vector with a computed grid label zero instead loses the entire proposed term.

The input trust boundary matters. The compact seal, inherited evidence, and uncertain notes must be regenerated together from the same raw rows. Tide does not authenticate detached evidence against that source. It tests each eligible unproved sibling directly after projection, including nonproportional lanes. It never infers the selected side from a neighbor's sign, an output word, a query record, or a reference. Only directions appearing among the first 16 distinct uncertain directions are tried. Already fixed or already proved lanes are skipped, with at most four terms per lane.

## 2. Shared two-level recurrence

Write \(Q=2^{960},\,L=2^{480}\). The signed unit seed starts at \(z_{97}=Q\) and uses \(z_i=Q\pm\lfloor z_{i+1}/(512i)\rfloor\) for \(i=96,\ldots,1\). Both signs have the same absolute error bound in Q960 ticks,

\[
\sum_{j\ge0}512^{-j}+\frac{2Q}{512^{97}97!}<2 .
\]

This covers the degree-96 Taylor tail and every floor, with the minus applied after division. For signed, unnormalized integer limbs,

\[
\left\lfloor\frac{(La+b)(Lc+d)}{L^2}\right\rfloor
= ac +\left\lfloor\frac{ad+bc+\lfloor bd/L\rfloor}{L}\right\rfloor .
\]

Integer division with nonnegative remainder proves the identity even for negative limbs. Each successive radius multiplies the previous radius by its signed unit seed, with this floor. For a given radius, the micro table \(W_i\) starts at \(Q\), then uses the radius as first power through \(i=\min(d,32)\). Blocks begin with \(B_0=Q\). If a further block exists, \(B_{j+1}=\lfloor B_j W_{32}/Q\rfloor\). The last block contains offset zero when the span is divisible by 32. With residuals indexed by shifted score, the actual lane total is

\[
A=\sum_j\left\lfloor\frac{B_j}{Q}\sum_{i=0}^{31}r_{32j+i}W_i\right\rfloor .
\]

Absent offsets contribute zero. The conceptual coefficient of offset \(m=32j+i\) is \(B_j W_i/Q\), with one final floor per block.

Expand each shared power into its expression tree, dropping exact unit factors. There are \(\ell=|k|m\le4096\) leaves. For \(b=\max(1,e^{\pm1/512}+2/Q)\), both true and stored normalized values are bounded by \(b^\ell\). The tick error satisfies

\[
E_{p+q}\le 1+b^qE_p+b^pE_q,\qquad E_1<2.
\]

Thus \(E_\ell\le(3\ell-1)b^\ell\) by induction for \(\ell>0\), and \(E_0=0\). The unfloored conceptual product satisfies the same upper bound. Every coefficient error is below \(3\cdot4096 e^8 e^{8192/Q}<2^{26}\).

For **any subset** of projected scores \(H\) containing \(c\) rows,

\[
\left|\sum_{s\in H}r_s\right|
=|(N-c)V_H-cV_{H^c}|\le256c(N-c)\le2^{28}.
\]

The total positive and absolute negative masses are each at most \(2^{28}\). There are at most 129 signed block floors. Therefore

\[
\left|A-Q\sum_s r_s e^{k(s-s_{\min})/512}\right|
<2^{55}+129<2^{62}.
\]

The strict sign guard is safe for both signs, including cancellation across blocks.

## 3. Widths and storage

Every micro exponent has magnitude at most one, so \(W_i<4Q\). The subset bound gives signed partial high and low accumulator magnitudes below \(2^{510}\) and \(2^{508}\) respectively. This sharper argument avoids losing the multiplier margin to the total absolute mass. Macro factors are below \(2^{972}\) and their high and low limbs below \(2^{492}\) and \(2^{480}\). Cross products stay below \(2^{1002}\), their sums below \(2^{1004}\), and signed partial lane totals below \(2^{28}2^{972}+129\). All multiplier inputs and arithmetic results fit the 511 and 1023 magnitude-bit limits. The 255-span endpoint control reaches 510 actual multiplier bits.

A feasible packed scratch schedule for one ray uses the following bytes.

| Item | Bytes |
|---|---:|
| 4097 two-byte projection addresses | 8,194 |
| 1024 rows of one two-byte count and four signed four-byte totals or residuals | 18,432 |
| Additional packet | 15,872 |
| 33 split micro factors at 122 bytes | 4,026 |
| Live seed, radius, macro, unit and mask | 1,024 |
| Wide arithmetic and lane temporaries | 8,192 |
| Queue, terms and transition state | 1,024 |
| **Total** | **56,764** |

Rows are overwritten by residuals and reused between directions. Projected storage can be released before packing. Only the bounded direction queue and paid terms must persist, with diagnostic traces streamed separately. This layout fits 65,536 bytes under the logical model. Python dictionaries and diagnostic logs have no measured heap guarantee. The compact prefix takes at most \(32+(54\cdot1024+5\cdot1024)/8=7584\) bytes since \(\sum\lfloor\log_2 c_i\rfloor\le2048-J\) for \(J\le1024\) sites. Sixteen six-byte terms then fit 7680 bytes.

## 4. Finite sign encoding and consumer

Let \(l,r\) be the signs at \(-1,+1\). The tag equals \(l\) when the signs differ and \(2l\) otherwise. Decoding begins with the left sign, flips on the positive half for odd parity, and applies only changes on that half at magnitudes two and above. The tag describes finite signs and carries no assertion about the vanishing order. Oblique radii are at most eight, allowing a byte mask per half. The three signed six-bit axis slots still require withholding a lane with four interior changes. A completed search can issue no term.

The synthetic controls pass the real packer and refinement code. These checks supply deliberate contacts at the anchor and at offsets \(-1,+1,+2\) center ticks for F105, F348 and F816. An offset of two must leave the prior answer and risk unchanged. They check finite orientation and boundary selection only. They establish neither production contact incidence nor a new delivery.

## 5. Conservative debit bound

Let \(J\le1024\) be site count, \(P\le\min(d+1,J)\) distinct scores, \(a\le4\) active lanes, \(R=\lfloor16/h\rfloor\), \(K=1+\lfloor d/32\rfloor\). A four-lane ray costs at most

\[
4+(8+2a)J+15a+5aP+4+10+2\cdot1350+74(R-1)
+2R[20+37(31+K-1)+15aP+34aK+11a]+a(3+8+5\cdot14).
\]

A seed costs \(96\cdot14+6\), a floor product at most 31 and a split at most six. The block total adds at most three beyond the product. Each sign uses at most 14 oblique changes or three axis changes. The maximum with full support and all four lanes is 606,568. The trusted candidate search considers any direction at most once per lane, so 16 queued directions cost at most \(16\cdot4\cdot6=384\) more. Each attempted ray incurs one scan rounded to 512 bytes. The inherited meter treats address iteration and packet structure as control operations. The ceiling covers an isolated ray. Prior preparation and all attempted rays share 1,400,000 credits and can exhaust it. Only fully paid terms may survive.

## 6. Reproduced controls

The independent interval routine evaluates a direct degree-128 Taylor polynomial at \(k/512\), adds a rigorous tail bound, then propagates outward powers at 1140 bits. The trace records actual Tide split operands. At 26 spans and 420 signed radial evaluations it checked 131,492 coefficients, 25,632 distinct signed radius and offset pairs, and all 8,193 effective exponents from −4096 to 4096. The largest coefficient error upper bound was 7,369,241 ticks at \(h=1,k=16,m=256\). The largest seed error upper bound was 0.570556 tick. Maximum observed arithmetic width was 1000 bits.

Eleven raw synthetic wires use shifted coefficients of

\[
(1-t)^m(16t^{60}-17)(3t^{60}-4)(t^{60}-2)(t^{60}-3)
\]

and independently signed factors at \(t=e^{k/512}\). A transverse offset steers the candidate search. A late first factor \(5t^{60}-6\) yields four interior axis changes at 2, 3, 6, 10 and remains withheld. Axis, vertical, both diagonals, midpoint signs, zero, prior identity, and a nonboundary neighbor were exercised. For the diagonals the inherited preparation already supplied evidence, so the new ray producer was separately invoked to test its interface. The controls include 608 signed reference evaluations, 6,912 synthetic consumer calls, and all four nonzero tags.

| Four-sibling wire | Crest added terms | Crest credits | Tide added terms | Tide credits |
|---|---:|---:|---:|---:|
| Degree two | 0 | 377,007 | 4 | 91,946 |
| Degree three | 1 | 379,404 | 4 | 96,606 |

These incremental fees exclude identical earlier preparation. A one-credit cut retained exactly three complete sibling terms. No remaining credit retained only the predecessor. Six additional pressure wires have 256 to 1024 sites through span 4096.

All controls use synthetic inputs. No held-out panel, hardware throughput, end-to-end model accuracy, or general completeness claim follows. The test harness loads pinned numerical source sections with explicit dependencies and reuses the earlier independent Crest reference and controls. It does not test production startup or the full router.

