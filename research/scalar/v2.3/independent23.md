# Separate reconstruction and the cost of zero detection

## What the checks establish

`independent23.py` takes the physical rows, grid degree and a 15,872-byte tree. It imports only the standard library. Each upper slot is reconstructed directly from all rows in that slot's key range. The reconstruction expands the Newton basis into ordinary powers of the key. For the last product, it computes the signed sum and the sum of absolute values after grouping by exact key. Half their sum and half their difference recover the two sign buckets. Histograms for the two chronological halves and the whole stream are generated separately. Every byte, including padding, must agree. The inputs and schema are shared assumptions.

For a 2,048-row stream the total count of any key fits in 12 unsigned bits. Each of four signed sums lies between −262,144 and 262,144 and fits in 20 signed bits. The 14-byte record uses 16 and 24 bits respectively. The largest shard uses 33 × 14 = 462 bytes. For either grid all knot distances are at most 240. The magnitude of an order-j component is at most 2¹⁸ × 240ʲ. Orders 0 to 4 fit the signed 64-bit lanes. Orders 5 through 8 fit the signed 96-bit lanes. The largest moment slot occupies 500 bytes.

`gate_check(box, words, ok)` is appropriate for the frozen midpoint quotient proposal. It checks the unit-clipped proposal against both adjacent BF16 words, including even ties, followed by all 32 vertices in the original squared-error inequality. A nonpositive lower denominator requires abstention. This test assumes the enclosure itself contains the truth. Independent raw-row enclosures must check that premise. This offline code runs outside the reader's online credit model.

Run `python3 -IBS independent23.py` for 514 extreme-key and degree combinations, 62 slot mutations, a same-data rearrangement, positive and negative gate controls, and the state count below. In the rearrangement the first 15 slots remain identical while the 16 half-shards can change.

## A lower bound for one chronological summary

Suppose a deterministic reader must certify zero for **every** continuation with exact zero target and may never certify zero against any nonzero target. It can use its entire retained state and the suffix, but cannot reread the prefix or consult any other prefix-dependent evidence.

Use 256 distinct consecutive integer keys, four rows per key, in the 1,024-token prefix. The four value sums at each key are independent integers in [−512, 512]. Every combination is attainable by distributing the component sums over the four bounded vectors. This gives 1025¹⁰²⁴ distinguishable arrays. To separate two different arrays, append the same 1,024-token suffix, obtained by negating the first prefix's values and preserving its keys. The first full stream is exactly zero. For the other, at query tick 1, at least one numerator after multiplying by a positive common exponential is a nonzero integer polynomial evaluated at exp(1/512). By the standard transcendence of e, exp(1/512) cannot be algebraic, since its 512th power is e. Thus this output is nonzero, and zero incurs 100% error.

Equal retained states would force identical decisions on both streams. A fixed-size state therefore needs at least 10,242 bits or 1,281 bytes. This argument assumes completeness only for exact-zero targets. It does not apply if the reader can abstain on zero, revisit the prefix, or access additional retained records beyond the state being counted. A 512-byte node alone cannot meet that stronger chronological contract. The key-sharded tree pays for multiple records and never needs that premise.
