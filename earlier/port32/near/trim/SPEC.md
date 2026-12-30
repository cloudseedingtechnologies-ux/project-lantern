# Trim32 candidate 1

Retrospective extension of Port32 on the identical scalar contract in ../paired/PROTOCOL.md. Synthetic, CPU, unchanged tariff and budgets. Every prior delivery and exclusion must survive with identical words and the original numerical cost. Full packets have 15,872 bytes. Only the first 512 may be used. No proposal or verdict, score, reference or later query knowledge enters sealing. The method stores interval centers, not outcomes.

## Packet

Compute the original Port32 mask, 32 flags, n, base width W, active lane order and ordinary payload. The original ROM, ordinary survey and encoding remain valid. The equivalent paired ROM and doubled survey may be used instead if specified. Use the original arithmetic for each marked row, either Q250 for W ≤ 13, or Q480 for W ≥ 14. Preserve the same signed integer floor at F = 8 W - 5 or F = 8 W - 6 respectively. Let H be 13 or 42 respectively, so the maximum scale on those same weighted sums is 8 H - 5 or 8 H - 6. The mark payload starts at byte L = 7 + (32-n) ceil(18 a / 8), a active lanes. Let M = n a be the field count. With M zero the mark payload is absent and no extension is used.

For each mark and active lane in original order let X be the original signed field. Write b for the smallest positive byte length that can hold X in signed two's complement. The available precision gain in whole bytes is

    d = max(0, min(15, H-W, floor((512-L-M-sum b)/M))).

Store d in the high nibble of the mask byte. When d=0 use the entire original Port32 record unchanged. When positive insert M bytes giving each b, then each signed extended field in b+d little-endian bytes. Each is the same signed floor at F+8d from the same sums, prior to quantization. The high b bytes read signed are exactly X. Zero-pad to the usual fixed size. Always validate against the sealed raw rows, the algorithm version and the selected ROM. No payload has meaning detached from that binding.

## Query and review

An ordinary call is unchanged. On a mark, the original numerical algorithm reads the high bytes at F. Offset arithmetic, lengths, mask extraction and rank inside the same record are structural. Keep the original gate and exclusion in the same order. Only after an inconclusive test, when d>0, read the extended integer from the resident field. Charge the calculation of F+8d and a new full gate, then exclusion when necessary. Keep the radius of 2 on active coordinates and zero on masked ones. No retry after a debit is refused. Count every attempted debit. Preserve exact-budget, one-credit-short and zero-budget tests.

## Rationale

For any real u, the Euclidean floor identity floor(floor(u 256^d)/256^d) = floor(u) applies with either sign. The largest and smallest valid signed b-byte fields expand to valid b+d-byte fields. This includes negative powers of 256 and zero. The resource calculation pays one length byte per marked lane and enough bytes to encode every low part. Extending never crosses the precision branch and does not change the proof of its enclosure. A strict impossibility statement must use the actual radius at the deciding stage. Neither additional precision nor complete coverage of the finite test panels proves that every possible legal stream will resolve. If the extended attempt is inconclusive return HOLD.
