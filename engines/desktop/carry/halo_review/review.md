# Halo layout and enclosure review

`verify.py` exports `layout(rows, quartz, packet, rom)`. It returns a mapping of all 544 queries to `(header_box, tail_box_or_None, header_mask)`. It checks all packet and ROM bytes, including unused regions. For each header it compares nearest-even words to the Quartz proposal and verifies containment of every endpoint ratio from the old enclosure. Every tail is checked against the planar referee. Use `verify_truth(truth, boxes[q])` for a direct physical check of both stages. Disagreement raises `ValueError`.

The caller must supply a certified Quartz record for these rows. This review excludes Quartz provenance, reader events, prices, and verdicts. The verifier loads the existing Quartz, planar math, and planar truth reviews, including the pinned scalar truth backend. No producer, reader, or scored inputs were used.

## Arithmetic

The checker searches the ordered lattice of nonnegative magnitudes in each 20-bit field before setting the low bit for inexact inputs. In units of 2^-137, every positive adjacent BF16 midpoint through one is 8(2m+1)·2^k for adjacent significands m and m+1 on spacing 2^k in subnormal units. Its lattice rank is even. An inexact input jams to an odd endpoint of its lattice cell and cannot cross or land on such a midpoint. Exact ties remain exact.

Padé bounds certify the thirteen Q480 floors. Removing the largest set bit gives a recurrence with the lower factors already multiplied and floored. For every signed tail field μ, cross products check μT ≤ 2^(126+F)V < (μ+1)T on the grouped, unmasked sums.

At most 23 unit truncations per weight are each amplified by less than exp(4) < 55. Write E = 1265. Since D > 2048/55, |V/T| ≤ 128, |2^480 D − T| ≤ 2048E and |2^480 N − V| ≤ 128·2048E, the ratio error is below 256·55E/2^480. At F ≤ 326 the scaled error is below 0.067. Signed flooring adds less than one unit, so radius two suffices. With high-address drops p ≥ 183, t ≥ 310 and p−t ≤ −120, the old enclosure bounds |N/D| by (2^39+2)·2^p / ((2^39−1)·2^t) < 1.5·2^−120. Thus |μ| < 1.5·2^(F+6)+2 < 2^(F+7), within every specified signed width. These are conditional bounds.

## Synthetic controls

`checks.py` uses decimal exponential floors, low-to-high products, and separable finite differences split into legal ticks. Six streams reach 57, 58, 76, 77, 95 and 96 high addresses. An extreme constant stream has none. The checks passed for 3,808 headers, 459 tails and 4,097 signed weights. All 13 byte mutations were rejected. Both signs of each midpoint and offsets of ±1/3 header unit gave 97,536 matching proposals.

Results replayed byte for byte on Linux x86-64, isolated CPython 3.12.14, CPU 4 at nice 19. From the project root run

```sh
taskset -c 4 nice -n 19 bash -o pipefail -c 'python3 -IBS halo_review/checks.py | cmp - halo_review/results.json'
(cd halo_review && sha256sum -c SHA256SUMS)
```
