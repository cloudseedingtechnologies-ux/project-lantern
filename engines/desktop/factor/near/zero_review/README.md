# Independent Zero102 signed-word review

**A zero sign can be restored without changing the numerical result.** The signed comparison is conditional on sign evidence. Knowing the nearest numeric value alone cannot distinguish negative underflow from positive or exact zero. All claims here concern the [written specification](../zero/SPEC.md) with correct sealing. No new candidate implementation or challenge panel was inspected.

## Replay and API

From the initialized project root on an authorized idle core, run

    taskset -c 3 nice -n 19 python3 -IBS near/zero_review/check.py

The recorded Cloud run used Linux, CPython 3.12.14, one CPU and the standard library. The wrapper validates both manifests and regenerates the two receipts in memory. Keep additional logs outside this sealed directory.

[zero_ref.py](zero_ref.py) imports the pinned [Side102 reference](../side_review/side_ref.py). All public checks accept raw, packet and rom. They validate every field, both signs, mask, mark, full ROM, padding and unused packet records. Authenticate raw bytes separately.

- layout returns each q mapped to ((centers, fraction, radius, mask), visits).
- signed returns a Boolean per q for sign knowledge. Use it on delivered queries. An active unresolved ordinary contact or active marked center of magnitude at most one remains unknown.
- certified returns the separate Side102 numeric nearest-even certificate. Use both certificates for an exact signed-word claim. Neither implies that an answer was delivered.
- routes distinguishes zero, away, q250, q656 and unknown evidence per lane.

## Reference findings

[The primary ledger](receipt.json) covers 40 selected physical streams, including 35 prior controls and [five further constructions](fixtures_signed.py). Direct rational Q768 enclosures and exact constant-coordinate tests supply the independent real signs and closest words.

| Result | Count |
|---|---:|
| Signed requests | 1,280 |
| Delivered and numerically nearest | 880 |
| Strict exclusions | 400 |
| Delivered vectors disagreeing with signed reference under canonical +0 | 122 |
| Disagreements using sign of the existing center only | 5 |
| Disagreements after Zero102 | 0 |
| Zero words in deliveries | 1,724 |
| Negative zeros in deliveries | 206 |

All 880 deliveries had complete sign and numerical certificates in this selection. The seal used 28 low sign decisions and 20 high decisions across eight high-sign address requests. Some addresses also need a Side102 high midpoint calculation. A production implementation can separately test sharing the same walk. There were 33 changed fields. No ordinary, marked or excluded numerical result changed. All 20 malformed packet, ROM or input controls were rejected.

For q=1, zero_triple produces words (0xbe80, 0x8000, 0x8000, 0x8000). Its three underflow signs all require the high test. The combined control also needs a high midpoint test on the remaining lane. The false_low_sign control has an incorrectly signed Q250 estimate and a stored field moving from −1 to +1. The marked_three control retains its F498 fields and produces (5, 0x8000, 0x8000, 0x8000). Exact cancellation returns four 0x0000 words.

## Proof

Put \(U=2^F\). The earlier [Side102 proof](../side_review/README.md) gives \(|X-UY|<1+1/256\) at F102 and \(<1+2^{-15}\) at F498. Thus \(|X|\ge2\) already proves the true sign. A masked lane is exactly zero and the stored center is zero. A contact obeys \(|X|\le1\), so \(|UY|<2+1/256\). It is strictly below the least BF16 midpoint. Only ordinary large addresses are adjusted.

For the low weighted ratio \(B=2^{126}N/D\), the strict integer test \(2^{126}|N|>\lfloor D/2^{110}\rfloor\) implies \(|B|>2^{-110}\), exceeding the physical error bound. Similarly the Q656 test proves the sign when \(2^{126}|N'|>\lfloor D'/2^{513}\rfloor\). The endpoints remain conservative. After a proved correction, \(|\operatorname{sgn}(Y)-UY|<1+1/256\) in stored units. Therefore radius two still suffices. An unproved sign leaves the center unchanged. No contact affects the numerical zero word, the largest lane or the large ordinary decision. All other fields are unchanged. At query the only allowed substitution is 0x0000 to 0x8000. Its numerical value is exactly zero. Unknown signs cannot be reported as proved even when the delivered value is correct.

The prescribed low and high numerator shifts require fewer than 403 and 813 magnitude bits respectively. The offline comparison in zero_ref uses unrestricted cross multiplication and is not an online width recommendation. The packet, active mask and record visits do not grow.

## Debit correction and limits

The unchanged Factor498 code can incur a **different base charge** after the centers move. The comparison of the rounded word with zero executes only for a negative center. No sign addition occurs inside that gate for a zero word. The exact base change is the number of newly negative centers minus the number losing a negative sign. The [first equal-debit test](physical.log) failed and was retained. [Isolated physical checks](boundaries.json) show both −1 and +1 changes. A preliminary module name collision is retained in first.log and corrected with an explicit source path.

For a delivered vector with z zero words, n of them negative, the suffix costs \(4+z+n\). A nonzero physical target cannot pass with an all-zero vector. Hence \(z\le3\) and the suffix costs at most 10. Fully masked input incurs eight. With a active lanes and h negative centers, an ordinary large delivery costs \(25+16a+2h+z\le100\). The zero_triple control attains this, rising from 87 to 90 base credits plus ten. The marked shortcut costs at most 110 including the suffix on success. A marked fallback delivery costs at most \(106+189+10=305\). The strict negative check and successful suffix never execute together, so the [existing 388-credit ceiling](../factor_review/README.md) still holds.

On this selection the original base cost 61,697, the changed base 61,704 and the suffix 5,450, for **67,154 query credits**. The reference simulated every insufficient suffix budget, producing 5,244 denied comparisons and 206 denied additions with no exposed words. These counts predict query debits under the specified tariff. They do not measure candidate execution, seal work or hardware performance. Real V72 stays HOLD.
