# Exact grouped data in three or four records

This extension was developed after inspecting the outcomes. It does not change the pinned readers. Both formats retain per-key counts and the four signed sums, sufficient for every target under the scalar contract. Neither preserves physical order. Always keep the original bytes and hash. Neither changes the logical reservation of 171,665 bytes. Fewer summary records per request do not imply less total traffic or faster hardware.

## Three • a transfer representation

One key occurring n times can have any of (256n+1)⁴ different four-lane sums. For each of 257 keys in increasing order, use a one-byte zero tag for an empty group. A one-byte 01 tag followed by 12 count bits and four 20-bit two’s complement sums covers n ≥ 71. For 1 through 70 use consecutive codeword ranges of length 41 + floor(5n/6), with the four shifted sums ranked in base 256n + 1. Values are most-significant-bit first. The implementation reserves the two short tags before allocating ranges in nondecreasing length order.

At binary depth 100 the reserved measure has integer numerator 1,262,762,721,258,419,364,239,942,550,030 over 2¹⁰⁰. The leftover space is positive. Each symbol, even the escape at 71, costs at most 41 + floor(5n/6). Thus the maximum is 257·41 + floor(5·2048/6) = **12,243 bits**, or 1,531 bytes before record padding. The bound is attained. Short symbols look ahead into a zero-extended final window, but only real bits may be consumed. Empty and unused ranks, sign ranges, total mass, exact length and final padding are checked as applicable.

The exact state-count calculation in [the independent proof](parcel_check/README.md) gives a fixed-width or prefix-free lower bound of 12,115 bits for all possible grouped arrays with no hidden side channel. Three is within 128 bits of that information limit and attains the minimum three 512-byte records. These statements concern exact grouped states. They do not establish a minimum for a BF16 decision procedure, a general attention workload or a particular machine. The big integer count and variable-length archival inverse are offline operations. The Three format is never credited as a three-read online query.

## Four • a live reader

Four stores 257 explicit count-width tags and a compact representation of the Branch schedule. The first four bytes hold the mode and page count, the two masks and the two schedule lengths with separate top-target flags. Each ordinary target t has seven bits, with its upper six bits giving the left parent and a subtraction giving the right. Target 128 is a fixed triple. Each tag w = bit_length(n) occupies four bits. An occupied group stores w count bits followed by four signed sums, each with w+8 bits. Since n ≤ 2ʷ−1, every legal signed sum fits. Empty groups cost only the tag.

Let J be the number of occupied keys, S the number of ordinary scheduled powers and w_k the individual count widths. The lengths obey

    32 + 7S + 4·257 + 32J + 5 Σ w_k ≤ 16,178 bits.

Indeed w_k ≤ 2 + n_k/4, so Σ w_k ≤ 1,026. Also S ≤ 252 and J ≤ 257. The 255 counts of 8 and two of 4 attain equality. The reader visits one record for a fully masked input, or the entire used prefix rounded to 512 bytes otherwise. It uses the original charged Branch arithmetic after parsing. Under the frozen conventions, field extraction, two’s complement sign extension, index movement and structural routing are outside numerical work. Width additions, nonzero tests, top flag tests and right-parent subtractions are included. The extra online cost is 257 + J + 2 + S ≤ **768**. The independent baseline ceiling plus this surcharge is **24,473**, leaving 103. Classifying extraction of the left-parent bits as a further arithmetic shift would invalidate this budget proof. Full source validation happens at seal. The packet reader accepts only a bound image after constructing an identical one from the raw bytes. Reading a compressed section does not require a new full-sized workspace. The decoded arrays and constant-size field window fit the earlier 61,338-byte packed scratch accounting with more than 4,000 bytes of slack.

For setup use at most 514 + J + 3C + 2 extra numerical credits, where C includes the top targets. This counts the two width operations per key, occupied additions, both target passes, count increments and top probes. Read and archive verification, instrumentation and CPU object overhead are separate. See [parcels/charge.py](parcels/charge.py) and [independent parser](parcel_check/decode.py).

| Set | Branch reads | Four reads | Branch query credits | Four query credits | Seal extra upper sum |
|---|---:|---:|---:|---:|---:|
| New | 7,488 | 4,640 | 6,692,641 | 7,676,417 | 66,402 |
| Prior | 68,880 | 36,992 | 63,812,148 | 71,267,404 | 1,540,478 |
| Extra 16 | 128 | 64 | 373,485 | 385,773 | 24,560 |

Each read is 512 bytes. For the first two sets together the decrease is 45.49% in reads alongside an 11.97% increase in numerical query work. No request needed more records in these sets. The live packet is a genuine tradeoff. In a separate seven-round observation on the 64 new streams, median CPU time for setup plus 32 calls each was 416.88 ms for Branch and 903.87 ms for Four. The Three encode-and-decode diagnostic took 114.91 ms with no queries. Neither timing includes model inference.

Read consecutive chunks of 1,536 then 15,872 bytes per stream in each decompressed packets.xz under records/packNew, packOld and packPost. A second parser reconstructs both independently from the raw rows. The charge tests repeat every call at exactly its needed price, one less and zero. The 24,318-credit midpoint stress, separate from the benchmark, flips all four words when the query sign changes. The independent baseline argument establishes the analytical ceiling even on unseen inputs.
