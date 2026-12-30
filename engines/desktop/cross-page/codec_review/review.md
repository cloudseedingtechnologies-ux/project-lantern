# Independent review of the three-record histogram

I found no coding discrepancy on legal sealed inputs. The query decoder trusts the sealed bytes. It treats a reserved ROM entry as an escape, does not validate unused ranks or padding, and Pack3 trusts the active mask. Mix additionally trusts the direct radii in record 1. Bind those inputs independently before relying on the query path. Verifying a histogram authenticates its aggregates only. Row order and changes preserving all aggregates are intentionally invisible.

## Independent API

`verify.py` imports only the standard library. Both checks accept immutable bytes, return True on success and raise ValueError on failure.

| Check | Pack3 | Mix, MixU, MixG, MixL |
|---|---|---|
| Raw histogram | `verify(raw, tree[:1536])` | `verify(raw, tree[512:2048])` |
| Codec table | `verify_rom(rom[5676:22420])` | `verify_rom(rom[30000:46744])` |

The raw input is exactly 2,048 little-endian `<5h` records. The checker recomputes all sums, parses all 257 symbols using direct division and independent prefix enumeration, and checks the four activity bits, unused header bits and entire zero tail. The ROM check covers every prefix entry and every reciprocal. These calls exclude the common exponential table, the Mix root, unused tree records and query verdicts.

## Why the packing fits

* Empty symbols have head 16 and length 12. Counts 1 through 40 use L = 41 + floor(5n/6) bits. Four digits in radix b = 256n+1 occupy exactly b⁴ ranks, biased by 128n per coordinate. Each count takes ceil(b⁴/2^(L−12)) consecutive 12-bit heads. Heads 17 through 4089 are assigned. Six heads remain reserved. The last bucket for each count admits only ranks below b⁴.
* Heads 0 through 15 start a 19-bit count field storing n−41. Its high eight bits vanish for 41 ≤ n ≤ 2048. Each biased coordinate is in [0,256n], requiring bit_length(256n) bits. The escape length is at most 99 bits. Even after an unaligned start, one 128-bit window suffices.
* Across all counts the per-symbol bound is min(99, 41 + floor(5n/6)). With an eight-bit header this gives at most 12,251 bits, leaving 37 bits in three records. Counts 12 repeated 84 times, 8 once and 6 repeated 172 times attain it. Prefix partitioning, fixed lengths, unique radix representations and the required zero tail make this canonical.
* For T = 2^72 and I = ceil(T/b), let e = bI−T. Every checked reciprocal obeys 0 ≤ e < b and e(b⁴−1) < T. Thus for 0 ≤ r < b⁴ the correction to r/b from multiplying by I/T is strictly below 1/b. The floor is unchanged on all three successive quotient steps. This covers interior ranks as well as the tested endpoints.

## Query credits under the current AST tariff

The unpack cost is exactly 1 + 12E + 50S + 38L for empty, small and escape key counts E, S, L. The 1 is the unary minus in the key loop. Prefix lookups cost four per key and inverse lookups four per small count, already included. The maximum 12,851 is attained with 257 small occupied keys. Pack3 adds eight header credits. The direct five-column evaluation costs 35 per occupied key plus 10 for endpoints. Its maximum including unpack and header is 21,864 before the gate. Fixed-width byte loads and field access follow the study's exclusions.

| Route | Conservative full-query upper bound |
|---|---:|
| Pack3 | 21,864 + 609 = 22,473 |
| Mix mode 2 followed by packed | 3 + 295 + 609 + 21,856 + 609 = 23,372 |
| Mix mode 3 followed by packed | 3 + 1,170 + 609 + 21,856 + 609 = 24,247 |

A wide gate costs at most 429, using 38 for nearest, 10 for lift, and 21 per axis per endpoint including wide squares/adds. Nonempty and exclusion add at most 180. Root projection costs at most 60 + 5×47. The split root costs at most 60 + 42 + 2 + (33×32 + 8) + 2 for its mass polynomial and four signed columns. Mode 1 directly evaluates at most 35 keys. Mode 0 takes only the zero gate. The second evaluation uses the stored root radii and skips the Pack3 header charge.

The audit checks all 4,097 split exponential centers and all 8,224 projection centers lie between 1/56 and 56 in physical units, with projection radii below 1/4 for any stored uint32 price. Thus full-stream mass stays positive and endpoint magnitudes are below 2^362 for mass and 2^369 for numerators on the Q344 grid. The gate's unsquared products fit 511 magnitude bits, squared accumulations fit 1,023. Mix payloads use at most 507, 511 and 503 bytes before their final mode byte in modes 1, 2 and 3. These bounds concern arithmetic credits and field layouts, without a physical runtime claim.

## Reproduction and limits

On the local Linux worker, with CPU 3 and offline standard-library Python, the audit tested every count, 32,784 endpoint combinations, 12,219 ranks across all assigned small heads, all header masks, all eight alignments, malformed inputs and both ROM placements. Of 75 synthetic reader calls, 12 used an actual projection-to-packed fallback. The largest observed charge was 22,895. A separate pair of synthetic fixtures in `boundary.py` forces eight natural split-to-packed transitions, four per side of the 10% threshold. No scoring draw or development panel was used. This is a codec and accounting review, without independent certification of every numerical gate or projection.

```sh
umask 077
export TMPDIR="$PWD"
taskset -c 3 python3 -IBS -O audit.py | cmp - synthetic.json
taskset -c 3 python3 -IBS -O boundary.py
```

### Two-sided split fallback

At q = 1 let z = exp(1/512). All four coordinates have numerator N = 4 z^(−55) (z−1)^13. With a physical step B = 2^(−133), the target in B units is 2^126 N / D. The minimum positive subnormal is the nearest BF16 vector here. The upper threshold for it to pass is 10D ≤ 11·2^126 N. Holding N fixed, zero-valued rows tune D to opposite sides of that boundary, at an offset of about 2^(−75) in D. Each adjustment swaps the negative and positive terms of a polynomial z^a (z^d−1) ∏ᵢ(z^i−1) with equal row counts. The script proves each sign before importing either reader, using 81 Taylor terms and an absolute error below 82 units of 2^(−320) per weight. All four variants delivered words (1,1,1,1) for the lower denominator and certified IMPOSSIBLE for the upper. The runs cost 19,314 and 19,380 credits respectively.
