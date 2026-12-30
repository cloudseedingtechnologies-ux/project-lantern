# Exact state layouts and a measured cost tradeoff

The [state lower bound](README.md) is 16,378 whole bytes. Two practical encodings of the exact seven-bin bank nearly match that bound. They can reconstruct all seven masses, all 448 signed numerators, the count and the status byte for any legal prefix. Every nonempty prefix may therefore feed the original exact arithmetic after decoding. This comparison covers retained information. Peak scratch, update scheduling and integration with an inference reader remain separate.

## Binary contract

The byte-aligned comparator follows the field sizes in Astra’s v2.5 cancellation/RESCUE.md. A three-byte count and one status byte precede seven records. Each record has a 21-byte mass and 64 signed two’s-complement numerators of 37 bytes each. Our reconstruction uses little endian. We do not assume an existing interchange protocol.

[The two packed codecs](packed_bank.py) start with the same count and status followed by seven consecutive 161-bit masses $D_j$ and one required zero pad bit, totaling 145 bytes. Each of 64 coordinates then occupies one field of fixed width $W$. Fields start at the low bit of each byte and advance to higher bits. The layout choice is external.

Let $U=2^{133}$. The exact constraints $|N_{j,h}|\le U D_j$ and $\sum D_j\le2^{160}$ allow the signed numerator at each slope to become a nonnegative digit $a_j=N_{j,h}+U D_j$ in radix $r_j=2U D_j+1$. A zero-mass bin contributes only a zero digit.

* **Shift** uses $w_j=\lceil\log_2 r_j\rceil$ bits per digit, with slope zero least significant. If $D_j>0$ then $w_j=135+\lfloor\log_2 D_j\rfloor$. The arithmetic-geometric mean inequality gives $\prod_j\max(1,D_j)\le((2^{160}+7)/7)^7<2^{1101}$. The sum of the widths is at most $7\cdot135+1100=2045$. Use $W=2045$ and require all unused high bits to be zero.
* **Mixed** represents $\sum_j a_j\prod_{k<j}r_k$ as one unsigned integer. The product of radices is at most $((2^{294}+7)/7)^7<2^{2039}$, so $W=2039$ suffices. Packing requires six multiply-add steps per coordinate. Unpacking requires six quotient/remainder steps per coordinate, **384 divisions** for a full bank, with dividends up to 2,039 bits and divisors up to 295 bits. Shift uses masks and shifts in their place.

Thus a frame is exactly $145+8W$ bytes. One unaligned coordinate read spans at most 257 bytes. Keeping the same frame size at all cuts avoids any external allocation channel. With unlimited scratch the transition may unpack, update all exact integers and repack, making this an upper comparator for the retained state. An in-place update would need to preserve old and new radices while rewriting each axis. The current Python version materializes the decoded state.

Both packed decoders require valid lengths, digit ranges, pad bits and algebraic envelope constraints. This does not check raw stream realizability, provenance or arbitrary data damage. A change to a different valid state needs external integrity checks. The replay covers 142 deterministic stress round trips, eight malformed frames and two additional round trips for each of eight full legal streams.

## Observed cost on this Cloud executor

| Python implementation | Logical bytes | Above lower bound | Pack µs | Unpack µs |
|---|---:|---:|---:|---:|
| Byte-aligned | 16,727 | 349 | 97.4 | 135.0 |
| Shift | 16,505 | 127 | 171.9 | 211.5 |
| Mixed | 16,457 | 79 | 279.0 | 617.0 |

[Cost script](layout_cost.py) and [all process CPU samples](timings.json). CPython 3.12.14, one thread. Four generated legal banks of 65,536 physical tokens per batch repeated four times, six permutations of method order. Each entry shows the median per frame of the six batch means. The same input-envelope validation is included on all methods. Warmup, synthetic construction, test comparisons and any query arithmetic are outside these times. Python allocations and garbage collection can affect the samples.

**Recommendation.** Preserve byte alignment when speed matters. Mixed saves 270 bytes, about 1.61% of the current exact bank, at a substantial decoding cost in this trial. Shift saves 222 bytes with lower extra cost. The proof suggests that large savings in retained state would require changing at least one contract condition, such as the allowed rows, required coverage, or continuing access to history. It says nothing about the freedom to shrink scratch or fixed tables.
