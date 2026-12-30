# Exact regeneration of the scalar exponential tables

**Result.** For this fixed grid the 69,649-byte public image can be replaced by 1,328 bytes or generated with **zero stored exponential-table bytes**. All 16 Q656 steps, 1,913 distinct signed Q250 floors and 8,224 query-key positions agree exactly. The complete previous ROM digest also matches after reconstructing its ranks, paired sums and differences, padding and Q480 increment. This is a separate initialization design. The frozen Duplex and Sign contracts retain their original allocation.

## Use and replay

Only [compact.py](compact.py) and [indexed.py](indexed.py) are required for the recommended paired path. At setup use

    cs = compact.steps()
    for m, pairs in indexed.pairs(cs):
        # k = 1..128 in ascending order
        for k, (even, odd) in enumerate(pairs, 1):
            # even = W(m*k) + W(-m*k)
            # odd  = W(m*k) - W(-m*k)
            pass

Here \(W(t)=\lfloor2^{250}\exp(t/512)\rfloor\). Handle \(W(0)=2^{250}\) once. Use cs[m-1] for the Q656 step. For signed words, compact.rows(cs) yields (m, v) in order. Use v[128+k] at query +m and v[128-k] at −m. For minimal scratch use compact.row(m, cs[m-1]). The optional compact.step_bytes() stores 16 little-endian 83-byte fields. Authenticate a supplied blob once with compact.checked(blob) before passing the resulting tuple. Low-level functions assume correctly paired steps. A valid step from a different magnitude can have the right length and give wrong results.

The default standalone replay uses just this directory. Use the second command in the full project tree to check the pinned [specifications and earlier references](inputs.sha256) as well.

    taskset -c 4 nice -n 19 python3 -IBS check.py
    taskset -c 4 nice -n 19 python3 -IBS check.py --sources

The Cloud run used CPython 3.12.14 on Linux x86-64 and one CPU. The checks regenerate [floor certificates](finite.json), [charges](charges.json), [paired evidence](pair.json) and [indexed evidence](indexed.json) byte-for-byte. Timings are preserved separately. No new panel or producer code was used.

## Why every low word agrees

For the high steps set \(R=2^{668}\). Start at \(z=R\) and replace \(z\) by \(R+\lfloor z/(512j)\rfloor\) for \(j=50,\ldots,1\). Nested floor division by positive integers yields the exact floor of the scaled degree-50 Taylor polynomial. The scaled remaining tail is below one since \(51!>2^{210}\). Hence \(0\le Re^{1/512}-z<2\).

Let \(h_1=z\), \(h_{j+1}=\lfloor h_jz/R\rfloor\). The relative losses are at most \((3j-1)/R\) by counting j seed approximations and \(j-1\) product floors. All real powers are at most \(e^{1/32}<4/3\). Thus \(h_j\le R e^{j/512}<h_j+4j\). The endpoints give the same 656-bit fractional prefix in every case. The smallest distance from the upper bound to the next cut is 165 Q668 units at j=14. Splitting both operands at bit 334 computes the product floor as \(ac+\lfloor(ad+bc+\lfloor bd/2^{334}\rfloor)/2^{334}\rfloor\), with \(a,b\) and \(c,d\) the high and low parts. There is no full product.

Now put \(S=2^{274}\). For a step magnitude m, let a be the Q274 prefix of the verified Q656 floor and \(b=\lfloor S^2/(a+1)\rfloor\). Positive and negative steps underestimate the true scaled exponentials by less than one and two units respectively. For the negative step use \(a\le S e^{m/512}<a+1\) and \(S^2/a-S^2/(a+1)<1\). Move by one step by multiplying by a or b and shifting right by 274. Paths can reuse an earlier value at the same signed product t.

A positive product t needs at most t steps, even when the step size changes. Its absolute downward error in Q274 units is at most \((2t-1)e^{t/512}\). The first multiplication by S is exact and the remaining step and floor errors add in relative units. For product −t the absolute error is below \(3t\), since negative-direction factors and real weights are at most one. Define \(L_j=\lfloor S e^{j/512}\rfloor\). It therefore suffices to check

\[
 L_t\bmod 2^{24}\ \ge\ (2t-1)(1+\lfloor L_t/S\rfloor),\qquad
 L_{-t}\bmod 2^{24}\ \ge\ 3t .
\]

The [independent verifier](finite.py) uses Q352 outward Horner enclosures at degree 128. The tail is below one unit since \(129!>2^{616}\). Both endpoints force identical Q282 floors and hence identical Q274 and Q250 floors. Every required comparison above holds, with minimum residual slack 17,691 at +520 and 5,233 at −1,133. It follows that shifting by 24 gives the **exact** Q250 floor for every legitimate same-sign path ending at a required product. No claim extends to a different grid without repeating the finite checks.

A second proof of the high floors uses exact rational degree-72 sums and a tail bounded by the last included term. Its large denominator is multiplied by small integers through shifts and additions. Bitwise division avoids a giant numerator. The denominator needs at most 993 bits and a doubled remainder at most 994. The [paired replay](paircheck.py) additionally checks 320 signed mass/value moments from two legal deterministic streams, including empty positions, and all 4,112 Q656 powers by two different split positions. It rejects 1,331 altered or wrong-length step tables.

## Costs and memory

| Setup path | Numerical credits including Q656 generation |
|---|---:|
| Signed, direct row | 34,077 |
| Signed, shared products | 16,815 |
| Signed then converted to pairs each row | 20,911 |
| Pairs retained by product | 18,727 |

The 1,309 credits for the high steps are included once. Supplied steps avoid those arithmetic operations when already authenticated. Charge their actual accesses and validation separately. [Arithmetic instrumentation](charges.py) counted the executed numerical expressions with the wide surcharge. The largest observed candidate multiplier inputs were 335 bits and the largest result 669 bits. Structural indexing, compile-time binary masks, packing and bookkeeping are excluded. Forming the four scale/mask expressions at runtime adds at most five credits. These counts exclude the subsequent survey, sealing, query and Q656 weight work.

The shared path needs 956 distinct positive products and reuses 1,092 encounters. A 16-bit direct address can hold a 5-bit last-use index and a 9-bit live slot. At most 303 pairs are live. Reclaim a slot at its last encounter and use unused slots for the free list. An intentionally conservative logical packed schedule for the indexed variant uses

| Allocation | Bytes |
|---|---:|
| 303 slots, each two 35-byte states and two 32-byte outputs | 40,602 |
| 2,049 combined addresses | 4,098 |
| One output row | 8,192 |
| Sixteen Q656 steps | 1,328 |
| 12 wide temporaries | 1,536 |
| 257 grouped rows at 14 bytes | 3,598 |
| 32 Q250 mass/value vectors at five 35-byte slots | 5,600 |
| **Total** | **64,954** |

This leaves 582 of the 65,536 work bytes. A full signed row needs 32 more bytes. Finish the Q250 survey before reallocating the cache and row for a Q656 walk. A 257-entry Q656 table then uses 21,588 bytes. This is a packed schedule proof. Python object overhead and the unrestricted reference harness are outside that figure. The zero-table case still uses executable code, fixed binary scales and working memory.

## Measurements and retained negatives

[The final CPU microbenchmark](indexed_timing.json) rotates six methods for 24 rounds of 20 complete paired grids. It checks identical outputs before timing. Median process times were 642 µs for indexed generation from scratch, 608 µs with supplied steps, 682 µs for optimized packed lookup and 964 µs for plain rank lookup. The zero-table path won 16 rounds against the optimized lookup. Its mean was slightly slower at 679 µs versus 674 µs. This supports comparable observed setup times on this host. It does not establish a speedup or a full reader result. To repeat, run python3 -IBS indexed_timing.py on one CPU. Earlier [signed and paired](benchmark.json) and [dictionary](paired_timing.json) runs remain available.

The direct Q268 recurrence misses −76 and −91. Shared Q269 misses +1,736 and +1,830. Both schedules happen to agree at Q270. The order-independent proof above uses Q274. A Q666 seed misses the 15th high floor. Q667 passed and Q668 was chosen for an even split. The initial independent [degree-64 enclosure](initial.log) was inconclusive at m=11. Increasing that separate verifier's degree resolved it. The [first accounting pass](charges_initial.log) encountered a compile-time mask subtraction and was corrected to visit the numerical functions only. Neither issue changed compact.py.

**Continuation.** Verify the sealed packet bytes and charge the actual selected setup implementation before adopting an alternative allocation. No query-time ROM lookup is needed for these scalar variants. Keep the old source and published measurements under their original memory contract.
