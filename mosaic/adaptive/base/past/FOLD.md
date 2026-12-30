# Fold • A compact exact factorization for four translated strips

This is a **retrospective** reader designed after inspecting Breakwater geometry. It has no lookup of labels, query addresses, stream IDs, or prior results. The factorization below is exact. Evaluating its exponential factors uses verified fixed-point enclosures. The conclusion is per query. Soundness assumes an authenticated original input and a trusted preparation step. An arbitrary packet is never its own evidence of origin.

## What was tested

On a verified extraction run `python3 -IBS fold_audit.py PATH_TO_HORIZON_ROOT NEW_DIRECTORY` alongside `fold.py`. All 24 original wires are screened before opening the comparison table. The script executes Fold on every eligible stream, and uses **archived** Harbor decisions, setup and bills on the others. This particular audit does not rerun Harbor. It checks new results against Desktop’s pinned signed nearest words and truth. Independent physical replay and additional policies belong to the enclosing study.

| Item | Result |
|---|---:|
| Selected streams | 4 Shelf + 4 Shoal |
| Selected queries | 128 |
| Signed nearest deliveries | 92 |
| Strict impossibilities | 36 |
| Holds | 0 |
| Exact bill, one credit short and zero checks | 128 of 128 each |
| New signed proofs over Harbor | 83 including 24 new deliveries |
| Previously delivered but unsigned vectors changed | 55 |
| Previous certified signed words lost | 0 |
| Peak query credits | 18,373 |
| Peak query result and multiplier input widths | 850 and 426 bits |

This splice alone reaches 313 deliveries, 71 exclusions and 307 signed nearest proofs on 384 addresses. All six remaining unsigned answers are on deferred streams. Their mathematical accuracy and their nearestness are different questions. The narrower preliminary subnormal-only gate handled Shoal but declined Shelf. The final gate adds the large-vector proof below. Neither run is a blind challenge.

## 1. Structure admitted before seeing a query

Each 20,480-byte wire contains 2,048 packed rows with integer keys and four signed tick values in [−128,128]. Choose the first key axis with exactly four distinct sites. Each strip k at that axis coordinate \(j_k\) must cover the 256 consecutive sites \(x+d_k\), \(x=-128,\ldots,127\), \(d_k \in \{0,1\}\), exactly as a support. Multiple physical rows at a site contribute to a count or to one of four signed sums. Let \(P_{\sigma(k,l)}(x)\) denote these five integer columns. Only exact equality allows reusing a profile. Defer if a lane sum leaves [−32767,32767] or if the 20 columns need more than nine distinct profiles. No queries need to be known to make this decision.

Let \(u,v\) be the components on the long and short axes, with \(1\le |u|+|v| \le 16\). The five exact sums are

\[
L_i=\sum_x P_i(x)e^{ux/512},\qquad
A_l=\sum_{k=1}^4 e^{(vj_k+ud_k)/512}L_{\sigma(k,l)}.
\]

This follows by distributing the product of the two positive weights and collecting physical rows. It allows arbitrary signed and cancelling lane totals. In BF16 least-subnormal units \(2^{-133}\), \(X_l=2^{126}A_l/A_0\) for \(l=1,\ldots,4\). In particular \(|X_l|\le 2^{133}\). If a strip is rejected, defer the entire stream before attempting requests. Recomputing a packet from independently identified raw bytes is sufficient to check it. Sharing a profile or an entire response packet does not establish equal source bytes.

## 2. Integer enclosure

Write \(S=2^{816}, K=2^{408}, U=2^{126}\). For every inner or outer tick \(s=256j+i\), \(0\le i<256,\ -8\le j\le8\), let \(\alpha=e^{i/512}<2,\ \beta=e^{j/2}<55\). The 273 stored integers are exact floors \(a_i=\lfloor S\alpha\rfloor,\ b_j=\lfloor S\beta\rfloor\). The startup uses Taylor recurrence and integer products at Q960 before reduction. A separate offline rational check on every emitted address bounds the exponential by degree 224 with twice the absolute first omitted term on either side, valid since later ratios are at most \(4/226\). Both endpoints have the same Q816 floor as the installed table, with zero exponent exact. The proof relies on those verified bytes.

For a signed split \(hK+l\) and \(cK+d\), even with negative or overfull low limbs, use
\[
\left\lfloor\frac{(hK+l)(cK+d)}{S}\right\rfloor
=hc+\left\lfloor\frac{hd+lc+\lfloor ld/K\rfloor}{K}\right\rfloor .
\]
Euclidean division leaves an omitted remainder in \([0,1/K)\), insufficient to reach the next grid point. Signed floor shifts are essential. For each profile combine residues in a common j group *before* this floor, then sum all at most 17 groups. The error of \(a_i b_j/S\) from \(S\alpha\beta\) is below 57. Since \(\sum_x |P_i(x)|\le2^{18}\), the computed profile obeys \(|\hat L_i-S L_i|\le57\cdot2^{18}+17<2^{24}\). Each outer factor is itself floored once, hence its scaled error is below 58. Also \(|L_i|<55\cdot2^{18}<2^{24}\). The four strip terms, including one floor each, therefore cost under \(4(55\cdot2^{24}+58\cdot2^{24}+1)<2^{36}\) error per assembled field. This bound handles arbitrary signs.

Let \(D,V_l\) be the computed sums, with \(D\) the count field. Because \(2048/55 < A_0 < 2048\cdot55\), we have \(2^{821}<D<2^{833}\) and \(|V_l|<2^{840}\). Thus
\[
|X_lD-U V_l| < (2^{133}+2^{126})\,2^{36}<E=2^{176}.
\]
No cancellation-to-relative-error inference is made.

## 3. Decision

For each coordinate set \(p=U|V_l|\), \(n=\lfloor p/D\rfloor\), \(h=\max(0,\operatorname{bitlen}(n)-8)\), \(r=\lfloor n/2^h\rfloor\), \(k=Dr2^h\). The consecutive levels bracketing the approximate magnitude are \(k/D\) and \((k+D2^h)/D\). Compare \(2(p-k)-D2^h\) against zero, resolving ties by even parity. Carry into a new binade is automatic under encoding \(128h+r\). If \(p\le E\) or the absolute doubled gap is at most \(2E\), the lane is flagged uncertain. Otherwise its sign and nearest BF16 word are certified. At a power-of-two edge the previous level spacing can halve, yet its midpoint remains at least 1/2 least unit away from the lower bracket endpoint and \(E/D<2^{-645}\).

If the approximate maximum \(m=\max_l p_l/D\ge15\), every proposed coordinate has rounding error at most \(\max(1/2,m/256)\) on the approximation. Hence the true Euclidean error is bounded by \(2(\max(1/2,m/256)+E/D)\), strictly below \((m-E/D)/10\le\|X\|_2/10\). This establishes accuracy even with an uncertainty flag, in which case no signed-nearest vector claim is made.

For smaller m, stop if any lane is uncertain. All spacings are now one. With k updated to the chosen nearest level times D, \(e=p-k\), evaluate
\[
G=\sum_l\left\lfloor(10e_l-p_l)(10e_l+p_l)/S\right\rfloor .
\]
True magnitudes times D differ by less than E, so the true scaled quadratic objective \(D^2(100\|X-z\|^2-\|X\|^2)/S\) differs from G by at most \((520DE+404E^2)/S+4<2^{204}\). This uses \(|e_l|\le D/2,\ p_l<15D\). A value \(G\le-2^{214}\) proves delivery. A value \(G\ge2^{214}\) proves no BF16 vector can pass because componentwise nearest minimizes squared Euclidean error. Otherwise withhold. The threshold is exactly \(1/10\) inclusive, with no tolerance padding. The implementation voluntarily abstains around the boundary, including unproved zero.

## 4. Resources and billing

The debit schedule follows Desktop’s numerical prices, including the wide surcharge, with explicit counters. Fixed field extraction, structural parsing, index and address computations, and offline qualification are excluded. No raw input is opened during a query. The screen always reads the original 20,480 bytes. Rejected wires pay the subsequent archived setup reads and credits as well. A query reads its actual packet length and unique bank chunks. These bytes describe logical reads, without allocation overhead, hardware cache lines, internal scratch traffic, integrity checks or external evidence storage. Failed short-budget replays are audit controls, separate from an ordinary policy call.

* The packet needs \(64+512n\le4672\) bytes for n profiles and at most ten 512-byte visits. The axis and 20 profile indices are embedded. One routing choice per stream is structural metadata. The bank is 28,119 bytes plus 151 bytes of named numerical constants. Startup costs 14,042 credits per selected stream, with 966-bit peak result and 486-bit peak multiplier input. The ROM is charged at four per public chunk and at most 342 unique chunks. Deferred Harbor uses its own bank, sequentially.
* A compact preparation schedule can retain 14,336 packed input bytes, \(4\cdot257\cdot5\cdot4=20,560\) signed table bytes, up to 4,672 profile bytes, 2,048 bytes for occupancy and 8,192 temporary bytes. No simultaneous ROM cache is required in this phase. Bank construction can update 273 entries of 121 bytes in place and retain 8 KiB for temporary fields. Query scratch can use 28,119 bytes of cached bank records with 342 flag bytes, a 4,672-byte packet and 128 numerical registers of 128 bytes each. Each separate phase is below 65,536 logical bytes. These are compact schedules, not a bound on Python object memory.
* Profile partial limbs are below \(2^{427}\) in magnitude. Outer high limbs are below \(2^{414}\) for a factor and \(2^{432}\) for a profile. Products and cross sums fit 850 magnitude bits. Before encoding, \(p<2^{966}\) and \(h\le126\). The level product splits D before multiplying by an eight-bit significand, and shifted gaps fit 970 bits. Small-gate factors are at most \(20D\), so high limbs fit 430 bits and totals fit 862. No multiplier input needs over 511 bits, and no arithmetic result needs over 1,023 bits. The active meter rejects breaches.
* Per query, projection costs at most \(5\cdot256\), inner profile accumulation \(6\cdot9\cdot256\), group flushes \(34\cdot9\cdot17\), the four final shifts \(4(7+31+6+5(6+31+3))\), bank lookups \(4(273+69)\). Each split costs at most six and each shifted product at most 31. The rounding pass including sign and risk checks costs at most 100 per coordinate, plus 30 for shared tests. Small loss terms cost at most 64 per coordinate, leaving the gate comfortably within 800. The combined ceiling is 23,450, below 24,576. The measured maximum on this panel is lower.
* Cold bills on all 24 streams use a fresh selected public start on each stream. Add 1,360,118 setup, 738,880 public starts and 6,671,161 query credits for 8,770,159 versus 10,369,137 archived Harbor. The 16 deferred streams **all cost more** due to screening. Logical reads total 13,032,470 versus 13,663,804 bytes. Rounding each Fold packet to complete records would add 57,344 bytes. These results do not establish wall-clock speed, cross-panel generalization, or any new native qualification.

