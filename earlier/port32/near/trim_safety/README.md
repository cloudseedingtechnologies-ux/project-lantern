# Trim32 independent packet audit

The specification preserves the Port32 box at every address. After a Port32 decision the reader can stop with identical BF16 words or the same exclusion. On the two opposing examples at query 1 the extra precision produces one delivery and one strict exclusion. This result concerns the bounded scalar experiment and the exact inclusive 10% norm test. Real V72 remains on HOLD.

I read [the format](../trim/SPEC.md), [the protocol](../paired/PROTOCOL.md) and earlier independent checkers. No implementation or results from the Trim32 producer entered this verification. Shared dependencies include the earlier Port32 verifier, test-only fixture helpers, synthetic polynomial factors, and the two physical inputs furnished by the negative-result reviewer. [inputs.sha256](inputs.sha256) lists the exact dependencies. The tests are local and retrospective.

## Independent reader

[trim_ref.py](trim_ref.py) exposes three relevant entry points.

- **layout(raw, packet, rom)** checks all 20,480 input bytes, the 15,872-byte sealed packet and the original 69,649-byte Lens/Port ROM. It returns a dictionary indexed by the 32 queries in ascending order, skipping zero. Each value is a list of one or two tuples (centers, F, radius, mask). The first item is the Port32 box. A second appears only for a marked address with positive precision gain. Centers are four signed integers. The physical units are \(2^{-133-F}\). Radius applies only to unmasked lanes. The mask forces other centers and radii to zero.
- **vote(*box)** returns the four proposed words and YES, IMPOSSIBLE or HOLD. Only a YES proposal is delivered. Test the first box, then the second only if the first yields HOLD and budget remains. This verifier has no online meter.
- **original(packet)** recovers the full Port32 packet. It checks structure and canonical widths, without authenticating the input on its own. A format must be specified out of band. In particular, a Port32 packet with suppressed extension fails under the Trim32 contract if growth was mandatory. To score a paired-ROM implementation, check its ROM equivalence and supply this independent audit with the original ROM. Bind the raw input hash, method, query and packet. Even a valid packet can describe different streams.

The reader parses sign-extension bytes from the high ends of the stored fields. It reconstructs the legacy packet, including its ordinary payload and all padding. The old independent [Port32 reader](../port_audit/port_ref.py) must accept that exact packet from the raw rows. Only then does this implementation recompute the additional digits, by a different division on the base remainder. The checker rejects any disagreement. A noncanonical representation with identical numerical content also fails.

## Why truncation preserves decisions

At a marked address use the unchanged signed sum \(V_i\), positive mass \(D\) and scale \(F\) from the designated branch. Euclidean division gives integers \(X_i,r_i\) satisfying

\[
2^{126+F}V_i=D X_i+r_i,\qquad 0\le r_i<D.
\]

For \(B=256^d\) the extended integer is exactly

\[
U_i=B X_i+\left\lfloor B r_i/D\right\rfloor .
\]

The low field lies in \([0,B-1]\). Therefore signed high bytes give \(X_i\) even for negative values. This proof uses floor division. Truncation toward zero on negative inputs would break the identity. A signed \(b\)-byte value lies in \([-256^b/2,256^b/2-1]\). The extended range fits precisely in \(b+d\) bytes.

For \(M\) fields the endpoint is \(L+M+\sum b_i+Md\) when extended, and \(L+MW\) otherwise. The verifier tries positive gains from 15 down to 1 and checks the endpoint and width limit directly. It represents the full unextended record if every positive gain fails. The bound is 512 bytes, with 15,360 padding bytes outside that record. If \(M=0\), the unextended encoding is mandatory. At least one lane of each physical mark still needs all \(W\) bytes. Indeed the Q250 maximum is at least 1/4. Even Q480 gives a maximum strictly above 1/8 by the weighting errors below. Multiplying by \(2^{8W-6}\) then gives magnitude strictly larger than \(2^{8(W-1)-1}\) before flooring, so a signed \(W-1\) byte field is insufficient for either sign. The lower branch has one additional fractional bit. With one active lane, paying for an extra length byte can never help.

The first box is unchanged, including radius, zero mask and rounding. With the prescribed stop order every earlier decision survives. Under the protocol's structural decoding convention this is compatible with unchanged numerical credit on decisive first attempts. This argument requires the implementation to make no new numerical charge before that gate. A budget refusal must stop immediately. No claim about a particular implementation's observed charges follows from this format audit.

## Enclosure and arithmetic

Let \(f=F+8d\) and measure \(Y\) in least positive BF16 units. The [Port32 proof](../port_audit/README.md) applies to the same moments at either scale. For Q250, every exact scaled weight exceeds \(2^{244}\). Floor error is less than one. The displacement from the weighted mean is at most 256 tick units, bounding the pre-floor coordinate error by \(2^{-110}\). For Q480, step construction loses less than \(2|q|/2^{480}\) relatively, and at most 256 steps lose less than \(8448/2^{480}\) in total. The corresponding coordinate error is below \(8448\cdot2^{-346}\). Hence the pre-floor error at scale \(f\) is bounded by

\[
\epsilon_f=
\begin{cases}
 2^{f-110}\le 2^{-11}, & W\le13,\quad W+d\le13,\\
 8448\cdot2^{f-346}\le33/256, & W\ge14,\quad W+d\le42.
\end{cases}
\]

Flooring costs less than one additional unit. Radius 2 is sufficient. The weights never need to be recomputed on another precision branch. Masked lanes have exactly zero value. If any lane is active the target is nonzero by the Laurent-polynomial argument in the Port32 proof. This distinction is required for the half-quantum exclusion.

The unscaled Q480 weight, mass and signed sum fit 492, 503 and 510 magnitude bits. The pre-floor numerator adds at most 456 bits, for 966 total. A marked center fits 335 bits by the upper Q250 marking bound and a Q480 mean below 17 in absolute value. For the verifier the base product \(X_iD\) fits 838 bits, and \(r_iB\) fits \(503+120=623\) bits. The true gate squares use operands at most 338 magnitude bits, with total including the factor of 100 below 690 bits. Step formation and weighting preserve the [earlier 511-bit operand and 1,023-bit result bounds](../port_audit/README.md). Host-side interval checks and rational test fixtures use unrestricted Python integers.

Port32's marked HOLD condition thus applies at the maximum scale actually attempted. With full budget, if an extended marked call remains unresolved, its optimum relative error differs from \(1/10\) by less than \(8\,2^{-f}\). The ratio of this sufficient uncertainty strip to the old one is \(2^{-8d}\). A larger gain in this mathematical bound gives no guarantee that every possible stream resolves.

## Reproduced collision

[The direct serializer](fixtures.py) sums physical rows as rational values and constructs both packets. [witness.json](witness.json) contains proof margins, raw hashes, packet identities and both gates. The two raw inputs have the same original packet, SHA-256
**cb5c79d75ab058bbde0a89f29e708e364a4f77f7dc7c84b6d85df776d3a4d37b**.
Both mark only queries -1 and +1. Both have \(W=29\), \(F=226\) and \(L=277\). The base lengths are (29, 19, 10, 10) twice, totaling 136 bytes. The header and ordinary payload use 277 bytes. The eight lengths and 88 additional digits in base 256 bring the total to **509 bytes**. The largest gain is 11 bytes per field, so the second gate has \(f=314\).

At \(q=1\), the unique nearest vector is \(K=(1,0,0,0)\) in least BF16 units. The original box straddles the threshold. Let \(\Delta=\|Y\|^2-100\|Y-K\|^2\). Its first-coordinate term increases throughout this box. Each other term equals \(-99 Y_i^2\). Exact interval evaluations give the following enclosures.

| Stream | Lower bound on \(2^{256}\Delta\) | Upper bound | Decision |
|---|---:|---:|---|
| First | 829,775,351 | 829,775,352 | YES |
| Second | -846,445,666 | -846,445,665 | IMPOSSIBLE |

The same two intervals follow from the independent raw-row proof below. The second case is a strict exclusion only because the nearest vector is proved. The collision shows that no method seeing only the original packet, fixed query and common ROM can **always** choose the correct one of these two decisions. An abstention is sound. Neither example is a Port32 false delivery.

## Physical and synthetic controls

[check_real.py](check_real.py) rechecks individual physical rows with independent degree-184 signed Horner intervals, directed rounding at scale \(2^{620}\), and a one-unit tail bound. The remainder estimate uses \(|qk/512|\le4\) and \(64\cdot4^{185}2^{620}<185!\). All 17 streams and all 32 queries were retained. The test checks both available boxes, including any unused second boxes, and actual final words for deliveries. For exclusions it confirms the physically unique nearest vector and strict failure. The two earlier nearest-word counterexamples remain, illustrating that passing the relative gate does not require optimal rounding.

| Evidence from [real_first.json](real_first.json) | Port32 | Trim32 |
|---|---:|---:|
| Delivery | 448 | 449 |
| Strict exclusion | 94 | 95 |
| HOLD | 2 | 0 |

Across 544 calls this checked 564 boxes and 2,256 coordinate enclosures, with two executed retries. These selected examples include previous witnesses, paired inputs, the new six-mark family, physical endpoint cases and one deterministic pseudorandom stream. They do not estimate frequencies on future streams.

[low_marks.py](low_marks.py) constructs four legal streams exercising the Q250 branch. For \(P_j=\prod_{i=1}^j(x^{f_i}-1)\) using the prior [factors](../lens_audit/lens_edge.py), place the coefficients of \(P_{27}(6(x^{26}-1)^2-x^{26})\) and \(P_{41}\) near the center of the physical key range. Use one, two, three or four copies of the first form, the second form in remaining lanes, and alternating signs. Split each coefficient across eight legal rows per key. Every stream marks exactly \(-8,-7,-6,6,7,8\) at \(W=11\). For one or two copies the precision rises from 83 to 99 bits. With three or four copies the format retains exactly the old bytes. [scan.py](scan.py) was a floating-point development search to select coefficients. Its diagnostic [log](design.log) cannot certify any result. Tests regenerate these specific cases using exact arithmetic.

[test_trim.py](test_trim.py) includes all 133 structural geometries, all gains 0 through 15, signed byte boundaries, all masks, permutations, sign reversals, low-precision growth, high-precision growth, mandatory fallback and exact analytic exclusions. Geometry-only fixtures need not represent legal physical rows. The mutation test flips one selected bit in **each** of the first 512 bytes plus three positions outside that record. All 515 changes were rejected, as were mismatched data, altered widths, nonminimal signs, suppressed or reduced growth, and ROM or length errors. Positive controls include an all-zero stream and unmodified Port32 bytes when growth is zero.

## Replay

From this directory on a compatible Linux CPU, run the following. The affinity and niceness options reflect the actual recorded tests and are optional elsewhere.

    sha256sum -c --quiet SHA256SUMS
    sha256sum -c --quiet inputs.sha256
    taskset -c 0 nice -n 18 python3 -IBS check.py

Each run verifies the manifests, reproduces three numerical files byte for byte and runs the ten independent test groups. The first pass used CPython 3.12.14. CPython 3.13.5 confirmed all ten groups and all three comparison files. See [the first test log](first.log), [the interval test log](real_first.log) and [the second interpreter log](platform13.log). The tests use one CPU, no GPU, no installation and no network. Timings and Python heap use in these logs characterize verification work only. The test-only ROM fixtures use decimal exponentials as a proposed table. The integer checker validates every ROM entry independently before use.
