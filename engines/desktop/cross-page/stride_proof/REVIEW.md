# Independent review of the stride reader

The tested mode-4 implementation supports **sound conditional delivery and exclusion** for trusted packets sealed from 2,048 bounded rows. The factor search can miss a cheaper valid packet. The packed workspace below needs deterministic rereads and a staged implementation. Python object memory and timing of that proposed implementation remain unmeasured.

This review applies to the sources pinned in [controls.json](controls.json), in particular `divide.py` at `39136fb9…`, `receiver.py` at `713cdb3b…` and `numeric.py` at `cc962cf4…`. I used only public arithmetic code and new synthetic examples. The [harness](harness.py) imports numerical modules privately and binds `oblique.study.c` directly to the candidate module to isolate the experiment driver. No claim covers arbitrary malformed tree bytes, unseen performance, or the tariff. I sampled Ladder fallback behavior. The following numerical bounds address mode 4.

## What division recovers

Let \(P=\sum_k v_k X^{k_x}Y^{k_y}\) be the four-vector Laurent polynomial after summing duplicate keys and removing all-zero vectors. For \(w=(u,v)\) with \(u>0\) or \(u=0,v>0\), two points occupy the same coset modulo \(\mathbb Z w\) exactly when \(u y-v x\) and \(x\bmod u\) match, using \(y\bmod v\) for vertical strides. This follows by substituting the integer step count in the determinant equality. A line alone fails for nonprimitive strides. For instance \(1-XY^{-1}\) has zero projection on \((1,1)\) and fails division by \(1-X^2Y^{-2}\).

In increasing step order, the coefficient of \(Q=P/(1-X^uY^v)\) is the prefix sum through that point, repeated until the next occupied point. Terminal sums must vanish in every coset. Thus `split` gives the unique finite quotient when the checks pass. Its support stays on segments joining occupied keys. On any nonzero scalar component, the extreme degrees in each variable add under Laurent multiplication, since the coefficients in the other variable form a domain. Consequently \(\sum |u|\le256,\ \sum |v|\le256\) separately for every extracted chain.

Every exact divisor of this specified binomial form forces cancellation on every line parallel to its stride. Both extreme support lines therefore contain at least two points. The strict hull has opposite edges in the primitive direction, including the two directed edges for a collinear support. If the stride is \(k\) primitive steps, both edges span at least \(k\) steps. The lexicographically first point also has another occupied point at a positive multiple of \(k\). This proves completeness of the hull and gap **candidate tests for one fixed input** within the component cap. Exact prefix tests still decide divisibility and storage. Repeating greedily may lose other choices. For instance \(1-X^6\) admits lengths 1, 2, 3 and 6 separately.

The zero mask uses all of \(P\). For each primitive query ray the projected coefficient groups must vanish in all four columns. This condition is necessary as well as sufficient because \(e^{1/512}\) is transcendental and the exponents are integers. Sign and integer multiples of a query preserve the groups. The hull argument finds every possible zero direction. Mixed-radix aggregation is exact for vanishing since each signed group has magnitude at most \(2^{18}\) per column, so reduction modulo \(2^{20}\) successively forces each column to zero. Within one color, primitive vector normalization retains original signed coefficients. The two vanishing moments in `orient` select a partition. Each piece undergoes exact division, and only like factor lists are merged. Summing reconstructed pieces gives the original \(P\), including cancellations across pieces.

### Demonstrated limits

Take \(P=c\sum_{j=0}^{n-1}Y^j(X^{-65}-X^{66})\) in one channel. Gap 131 exceeds the component cap 127 and is prime. Only unit stride remains. At \((n,c)=(1,2002)\) its quotient volume is 262,262, above 262,144. At \((16,1)\) its 2,096 terms exceed 2,048. At \((3,1)\) the quotient passes both tests yet expands six terms to 393. The packet grows from 2,735 to 7,768 bytes, beyond 7,680. With silent padding keys all four tested policies fall back. Retaining the cheaper admissible original packet is worth testing separately.

Two other controls combine horizontal and vertical order-five differences over 408 keys. Distinct colors allow Multi, Lines and Early to recover two groups of 68 terms total, with Wide falling back. Using the same color leaves only Lines and Early recovering those groups. Neither selection heuristic characterizes all decomposable inputs.

## Why the numerical decisions hold

Write \(S=2^{344}\). Independent integer Padé bounds at 384 fractional bits verify every one of 4,097 split-product centers, including the +29 shift, within 29 units of the true scaled exponential. Thus a signed quotient column with absolute sum \(L\) has error at most \(29L\). Each factor uses \(S-\mathrm{center}\pm29\). Taking all four endpoint products with floor and ceiling after rescaling handles mixed signs. Sum all pieces before using \(|N_i|\le128D\) to clamp the result. Applying this clamp to an individual summand would require a different justification.

For mass, the stored mixed moments round \(\sum x^j y^{r-j}\) to multiples of \(2^{p_r}\), \(p_r=\max(0,7r-64)\), with halfway cases rounded toward positive infinity. At \(h=|a|+|b|\), the binomial theorem bounds their total effect by
\[
\sum_r |c_r|h^r\lfloor 2^{p_r}/2\rfloor \le 2^{286}.
\]
[proof.py](proof.py) verifies signed field widths and this inequality for all 48 panels, then checks the ROM polynomial error \(E\) over all 104,496 allowed panel and integer logit pairs. The radius \(2048E+2^{286}\) encloses mass, with \(32S<d_l\le d_h<56\cdot2048S\) and \(d_h-d_l<S\). Intersecting valid boxes preserves containment. The zero path can also use unscaled mass bounds 32 and 131,072 from \(e^4<55\).

Put \(C=2^{126}\), and write \(Z\) for BF16 words lifted to units of \(2^{-133}\). Delivery requires \(100\|CN-DZ\|^2\le\|CN\|^2\). The difference between sides is separately convex in each variable. For fixed endpoint \(D\), completing squares gives the equivalent bound \(\sum_i(99CN_i-100DZ_i)^2\le100D^2\sum_i Z_i^2\). Maximizing each summand over its two endpoints yields the rectangle gate. Ties are inclusive.

For a component interval \([l,h]\) let \(d=d_l+d_h,\ t=d_h-d_l,\ A=C(l+h)\). The proposed nearest clipped midpoint word minimizes \(p=|A-dZ|\) on the allowed grid. The true result belongs to the unit cube, so words outside it cannot improve on clipping. For every competing word \(W\), the triangle inequality applied to \((2D/d)(A-dW)\) gives
\[
2|CN_i-DW|\ge \max\{0,\ p-C(h-l)-\lceil t(p+|A|)/d\rceil\}=L_i.
\]
Set \(U_i=2C\max(|l|,|h|)\). Strict exclusion follows when \(100\sum L_i^2>\sum U_i^2\). If all \(U_i\le d_l\), zero is componentwise nearest, including a tie at half the least subnormal. The exact nonzero witness is essential for this shortcut. A failed gate alone establishes no exclusion.

For \(z=(au+bv)/512\), \(\sum |z|\le8\) by the extent argument. Since \(e^{|z|}-|1-e^z|\ge1\), even directed factor endpoints have magnitude at most \(Se^{|z|}\). Each rescaling costs at most one integer unit. Hence the chain stays below \((S+48)55^2\). With quotient bound \(262144(55S+58)\), the maximum pre-shift product needs 724 magnitude bits and the 64-group sum needs 386. After clamping, the gate gap uses at most 502 bits and the sum of four squares at most 1,005. The mass contraction uses at most 361 bits for partial sums. Its binomial and query powers contribute at most 88 powers of two before multiplication by the ROM coefficient. The strict penalty numerator needs at most 840 bits using \(p\le |A|\). These analytical bounds fit 511-bit multiplicands and 1,023-bit results.

## A staged 64 KiB logical schedule

Assume read-only raw rows can be rescanned and the sealed destination is separate. The following is a construction for packed storage. The reference Python dictionaries, sorts and retained intermediate objects do not implement it.

| Simultaneous allocation during reduction | Bytes |
|---|---:|
| 2,048 work records at 14 bytes | 28,672 |
| Completed quotient terms at 13 bytes | 26,624 |
| Counts and factor lists before merge | 4,659 |
| Two hull stacks of 258 two-byte indices | 1,032 |
| 128 four-byte candidate triples | 512 |
| Raw-row assignment bitmap | 256 |
| Scalar state, 48 slots of 64 bytes | 3,072 |
| **Total** | **64,827** |

[The packed prototype](inplace.py) implements the critical in-place division. Heapsort, then preflight terminal sums, term count and volume. On failure the sorted input is intact. On success a second sweep compacts gap descriptors into consumed slots. Each uses 18 key bits, 8 bits for length minus one and four signed 20-bit values. Expand from the end, safe since each descriptor yields at least one record.

A strict hull has Manhattan perimeter at most 1,024. Directed primitive edge directions are distinct. At most 144 have length at most 8 and at most 113 remaining edges can have length at least 9. This also bounds hulls of sorted prefixes. Store each candidate as two signed 10-bit directions and a 9-bit length. Keep one 127-bit snapshot of permissible strides for the current direction when updating the quotient.

For a group with \(M\) input support points and \(k\) factors, substitute \(X=z,Y=z^{257}\) in a nonzero column. Exponents are distinct and all factor steps remain nonzero. The resulting Laurent polynomial vanishes to order at least \(k\) at one. Applying \(z\,d/dz\) repeatedly gives a Vandermonde system proving \(k<M\). Thus \(\sum(k+1)\le2048\) across disjoint input groups. Each line take removes at least five points, with at most one remainder per color and 192 colors. Hence \(g\le563\) groups and \(3g+2\sum k\le4659\) header bytes.

Compute the global zero mask and baseline first, retaining only totals and counters. Count active colors by repeated lexicographic scans before processing. Rebuild one color at a time, scanning sorted projected lines and marking all assigned rows of selected keys in the bitmap. Rebuild the remainder after each take. Use on-demand ordered enumeration for the small direction list. Perform cancellation tests by sorting and scanning. Of the 48 scratch slots, eight hold policy state and counters, four hold the query mask, stride mask and active step list, eight hold staged records and colors, eight hold projection and prefix accumulators, eight hold hull and sorting indices and twelve remain for local arithmetic. Each slot accommodates eight 64-bit counters or one 512-bit quantity. Refuse the alternative before appending any terms beyond 2,048. Reuse the released work buffer for merge cursors over sorted groups. Accumulate equal keys in signed 31-bit temporaries before checking merged volume and byte limits. Recompute the baseline if selected.

Mass contraction then needs just 23 running values for a single \(y\) and 276 totals, easily fitting 24 bytes each. The same arrangement can service Ladder sequentially by column, with its quotient in the work array, a separate 7,680-byte output staging area, up to 160 candidate directions and scalar counters for failed divisions. This schedule trades additional passes for memory. Only the packed division stage has been prototyped here.

## Replay and receipts

From this directory on the local x86-64 Linux CPU with CPU 0 selected, Python 3.12.14, no third-party dependencies, run

```sh
umask 077
export TMPDIR="$PWD"
taskset -c 0 python3 -IBS controls.py
taskset -c 0 python3 -IBS -O controls.py
```

Both [standard](controls.json) and [optimized](controls_optimized.json) receipts agree outside runtime metadata. Each run counted 35,136 explicit checks alongside the ROM and analytical checks. The 729 small signed supports cover 8,736 division comparisons with a rectangular recurrence and the packed prototype. All 102 admissible divisions occurred among the candidates. Fifteen synthetic stores, four policies and eleven queries gave 660 events. Independent re-expansion recovered all 45 mode-4 numerators. All 12,420 mass fields and 412 nonzero mode-4 box reconstructions matched. Across both routes, all 714 boxes passed independent containment and proposal checks. The plane oracle confirmed 624 deliveries, 12 strict and 24 tiny exclusions. These observations do not establish universal decisiveness.

