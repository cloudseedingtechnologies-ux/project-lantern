# Factor498 independent audit at threshold 1073

**Result.** On correctly sealed Duplex498 packets and a full budget, Factor498 preserves the original gate's YES, strict exclusion and HOLD outcomes, including every delivered BF16 word. This is a proof about the specified four-lane scalar model. A shorter budget can terminate during the additional work. Real V72 remains HOLD. Archived 407 and #426 are outside this audit.

The reference was built from [the gate specification](../factor/SPEC.md) and the earlier [packet proof](../duplex_review/README.md). I then inspected the candidate gate and short kernels to derive the debit formulas. No new reader implementation or challenge panel was inspected. [The input manifest](inputs.sha256) pins all external replay sources.

## Run and reuse

From an initialized study copy, with the recorded idle core authorized, run

    taskset -c 3 nice -n 19 python3 -IBS near/factor_review/check.py

The run used Linux Cloud CPU, CPython 3.12.14 and the standard library. The wrapper checks both manifests and regenerates [the gate ledger](results.json) and [rounding receipt](rounding.json) in memory. Keep new logs outside this sealed directory.

[factor_ref.py](factor_ref.py) is independent of the candidate and of the meter. Use audit(box, event, abs(q)) with a decoded Duplex box and a JSON-roundtripped completed call. Omitting the last argument checks the visit count and legal address range. Binding the actual request then stays with the caller. Either form raises ValueError on a discrepancy and returns True on success. The checks cover the exact typed schema, proposal and delivered words, evidence, centers, radius, mask, fractions, fallback and strict stages, units, costs and visit structure. predict(box, address) builds the expected event. Physical input authentication, sealing and raw target verification remain independent requirements.

[candidate_probe.py](candidate_probe.py) executes only the extracted gate with the original kernel bodies, AST instrument, corrected arity wrapper and inherited arithmetic. The probe records paid operations and widths. This checks the charged numerical path in isolation. It does not test the reader's packet addressing. The independent oracle uses a BF16 binary search, direct squared residuals, literal corner maximization and branch counts.

## Evidence and exact contacts

| Selected tests | Calls | Peak credits | Outcome |
|---|---:|---:|---|
| Boxes from 29 earlier physical controls | 928 | 102 | 528 YES, 400 strict exclusions |
| Synthetic shapes | 2,242 | 360 | All matched, including 32 HOLD |
| Exact thresholds and adjacent units | 384 | 364 | All matched |
| Additional budget controls | 16 | 360 | All matched |

The first group cost 35,510 credits. Other groups are separate synthetic or repeated exercises. They are not added to a physical discovery total. The peak observed widths were 503 bits for a multiplier input, 1,005 for a product and 1,006 for a result. The 28 selected cases with every short budget produced 4,906 denials. Each paid exactly the proper operation prefix, withheld all words and returned HOLD. Exact-cost runs reproduced the full event. All 20 altered receipts were rejected, including a same-total exchange of one wide surcharge for two additions.

Set \(U=2^{498},T=2^{249}\). [The contact file](contacts.py) supplies two integer quadruples \((a,b,c,d)\) with \(99(a^2+b^2+c^2+d^2)-2aT-U=\pm1073\). The center \((U+aT,bT,cT,dT)\) has nearest magnitudes \((1,0,0,0)\). Direct substitution gives \(A=\pm1073U\). Changing the last integer center by \(j=\pm1\) adds exactly \(99(2jdT+j^2)\). The test repeats both signs, all 16 coordinate sign patterns and four rotations. These are gate fixtures without a claim of physical reachability.

| Center | First verdict | Final verdict | Total credits at positive signs |
|---|---|---|---:|
| Negative threshold, last unit −1 | YES | YES | 93 |
| Negative threshold exactly | YES | YES | 93 |
| Negative threshold, last unit +1 | MORE | YES | 261 |
| Positive threshold, last unit −1 | MORE | IMPOSSIBLE | 354 |
| Positive threshold exactly | MORE | IMPOSSIBLE | 354 |
| Positive threshold, last unit +1 | IMPOSSIBLE | IMPOSSIBLE | 94 |

## Rounding and ordinary shortcuts

For an unsigned integer \(x\) shifted by \(s\), write \(q=\lfloor x/2^s\rfloor\). Adding \(2^{s-1}-1+(q\bmod2)\) before shifting increments precisely above a midpoint or at a midpoint with odd q. At F102 the shift is \(102+\max(0,\operatorname{bitlength}(x)-110)\). The encoded significand carry reaches the next binade, and the sign bit is added only for nonzero words. At F498 every magnitude is below 17 in least BF16 units. The legal grid spacing there is exactly one. [An unmetered arithmetic check](rounding.py) exercised all 16,256 adjacent nonnegative BF16 pairs through magnitude one at the tie and both neighboring center integers, under both signs. All 97,536 ordinary and 102 relevant marked tests agreed.

F102 packets use radius two at scale \(V=2^{102}\). A fully masked stream returns four zeros. Otherwise the authenticated active mask and nonzero query imply a nonzero target by the [earlier transcendence proof](../port_audit/README.md). If \(H+2\le V/2\) zero is nearest throughout the box, including ties. Zero cannot satisfy 10% for a nonzero target. The old positive check fails on the active nontrivial box and its tiny test excludes.

If \(H\ge15V\), let \(L=\|X\|/V\ge15\). Half a least quantum plus the coordinate magnitude divided by 256 bounds each BF16 rounding error. The Euclidean error at the center is at most \(1+L/256\) and any point moves by at most \(4/V\). Thus
\[
 \frac{1+L/256+4/V}{L-4/V}\le
 \frac{1+15/256+4/V}{15-4/V}<0.1.
\]
The original corner test accepts the same words. The Q250 mark split places every physical ordinary address below \(1/4\) or at least 16 before flooring. Intermediate synthetic calls use paid fallback.

## Why the marked shortcut is equivalent

Use magnitudes \(x_i=|X_i|\), nearest magnitudes \(z_i=m_iU\), \(d_i=|x_i-z_i|\le U/2\), \(e_i=10(x_i-z_i)\). Reflection preserves the norm. Sum only over active lanes. The factor center score is exactly \(A=\sum(e_i-x_i)(e_i+x_i)=\sum(100d_i^2-x_i^2)\). At any point p,
\[
 (99p-100z)^2-100z^2=99\,[100(p-z)^2-p^2].
\]
The original positive test is equivalent to the maximum of the fixed-word score being nonpositive. Convexity gives each scalar maximum at an endpoint. It is \(A+\sum_i(4|10e_i-x_i|+396)\) after summation. This exceeds A by at most \(1072U+1584<1073U\), since \(|e_i|\le5U\) and \(x_i<17U\). Thus \(A\le-1073U\) already forces the old YES.

For any alternative BF16 vector the coordinate distance is bounded below by \(\max(0,d_i-2)\) on the box. The old strict score
\[
 L=\sum_i(100\max(0,d_i-2)^2-(x_i+2)^2)
\]
therefore certifies impossibility if positive, even if the nearest word changes. As \(d_i^2-\max(0,d_i-2)^2\le4d_i\), the change \(A-L\) is bounded by \(4(200U+68U+4)<1073U\). Hence \(A>1073U\) forces the old exclusion. The remaining band reruns the original tests in order. A direct exclusion never counts as a delivery and a failed positive test alone never proves impossibility.

## Widths and charged arithmetic

Under the corrected tariff each elementary operation costs one except multiplication two, with two more for an input wider than 511 magnitude bits or a product operand-length sum above 511. The four-input ordinary maximum counts as three extrema. Structural indexing is outside this arithmetic charge.

* Ordinary all-zero and tiny calls cost 1 and 11 credits. A large ordinary route costs 21 plus 16 per active lane, one more for each negative center and one more for each negative nonzero word. Its maximum is 93. An intermediate ordinary route spends 13 before fallback.
* The factor route pays 13 common base units, one additional comparison unless the first inequality succeeds, and 16 per active lane plus the same two sign-dependent charges. A product and its accumulation can each add a wide surcharge per active lane. Both final comparisons can be wide. The bound is \(14+4(16+2+4)+4=106\).
* The earlier [gate debit](../refill_price/ARGUMENT.md) allows 189 for positive and 93 for strict negative, including all wide charges. The total is at most **388** with both stages paid. Two attempts, one record, zero raw openings and no query ROM fetches suffice.

Each factor input is below \(22U<2^{503}\). Individual absolute products are at most \(289U^2\), and every partial sum is at most \(1156U^2<2^{1007}\). The threshold uses 509 magnitude bits. Ordinary centers need at most 236 bits. The inherited tests keep multiplier operands within 509 bits and accumulated squares below \(2^{1020}\). These are logical ceilings, without a claim of hardware speed.

[A separate bound](SUGGESTION.md) is a mathematical suggestion for a later design. All candidate tests and costs here retain threshold 1073.
