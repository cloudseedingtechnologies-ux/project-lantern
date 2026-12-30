# V66 storage study | Spend fewer blocks on exact keys

Start with the fast palette on a CPU. Use the arithmetic codec as a size reference. Both preserve all BF16 key bits on the 18 archived snapshots. Keep the V65 comparator on any page group that exceeds its old budget. One sealed group holds four 128 by 64 cold pages. Hot tokens are excluded from every count.

## What changed

In V65 the reader already needs all four K pages to score the query. Encoding those keys together lets them share a frequency model and a final partially filled block. The values still refine independently. The metadata contains the complete V65 matched-control summaries, including page means, LUTs, checksum fields and clip-aware error data. Transpose the eight bytes of every summary float by byte position and compress the summaries together with zlib. Charge the compressed summaries, complete coded K stream, a 20-byte frame and alignment before selecting any V planes.

- **Adaptive 9-bit symbol.** Store 7 fraction bits per coordinate directly. Encode sign and exponent jointly. After i words within a channel, the probability for symbol s is (H_s + 1024 n_s) / (32768 + 1024 i), where H counts occurrences in the group and n counts earlier occurrences in this channel. Reset n at each channel. The byte stream includes H. A scalar integer arithmetic decoder and the raw fractions recover every word. Keys occupy 41,386–42,985 B. With header and frame, 43,350–44,914 B fits 11 blocks.
- **Fast palette.** Keep eight low bits. Each three-bit index chooses among seven common high bytes or consumes one literal. Three 32-byte bit streams feed eight groups of 32 AVX2 lanes. A shuffle reconstructs common bytes and an escape mask directs literal patches. Total K bytes equal 32,768 + 12,288 + 7 + escape count. With summaries and frame, 48,425–49,004 B fits 12 blocks.
- **Exact value bypass.** At seal time detect at most 256 unique V rows across all 512 cold tokens. Charge an explicit 512-byte row map and compressed, byte-shuffled BF16 dictionary. Replace the progressive payload only when this complete K+V frame fits at most 16 blocks for arithmetic or 17 for palette. This heuristic activated on three SmolLM2 shallow-layer snapshots with 179, 221 and 221 unique V rows. The bypass reads all stored values and can lose when the original policy skips nearly all V. No duplicated alternative payload is retained.

## Results and boundaries

| Cold layout | 4 KiB blocks across 54 decisions | Reduction vs 1,055 |
|---|---:|---:|
| Dense cold, model | 1,728 | — |
| V65 matched old codec, model | 1,055 | — |
| Palette | 1,001 | 5.12% |
| Palette plus exact V bypass | 965 | 8.53% |
| Arithmetic | 947 | 10.24% |
| Arithmetic plus exact V bypass | 911 | 13.65% |

New counts come from aligned 4,096-byte buffered pread calls to temporary files on the local VM. A fresh read cache per decision remembers blocks within that decision. The counts describe application requests. The OS cache, readahead and backing device can change physical traffic. The two progressive routes matched all 54 archived V65 sector-2 comparator block counts after restoring its 13-block starting charge, and matched refinement counts. The V65 comparator uses the legacy 0/4/6/8/12/16 choices. The storage harness stops at that comparator’s floating proposal and tests key and block delivery. It does not establish new attention error certificates. The exact-V bypass checks the full reconstructed BF16 K and V word arrays on nine decisions. Neighboring positions and repeated tolerances are correlated.

The native microbenchmark timed only warm K unpack into a preallocated BF16 buffer. On this AMD EPYC VM, median microseconds across 108 batches were 1.24 for raw copy, 3.17 for AVX2 palette and 1,330 for arithmetic. A repeat gave 1.19, 2.90 and 1,199. The benchmark uses six alternating rounds per snapshot, with 128 raw copies, 64 palette decodes and one arithmetic decode per batch. It excludes I/O, CRCs, seal, directory decompression, attention and dictionary inflation. Raw copy is a reference and dense attention could avoid it. Byte gains alone give no latency guarantee.

## Replay

Copy the storage files and V65 inputs.npz, inputs.py, legacy.py, pilot.py, wire.py, reference.py and control.csv into a fresh writable directory. Run `bash replay_storage.sh` with GCC, Haswell-compatible AVX2, Python and NumPy. The script generates storage66.csv, fast66.csv and bench66.csv. First two reproduced byte-for-byte on the validation run. Timings vary. The code assumes trusted, disjoint fixed-size buffers and finite little-endian BF16. This replay uses V65-supported headers and stops on unsupported shapes. CRC checks are for accidental damage, with 511 one-byte alterations rejected across both paths. Both native round-trip suites passed address and undefined behavior sanitizers with leak detection disabled. Before integration add V62 identity, generation and rollback checks and a raw escape for oversized groups. A tight slab leaves little extra space for additional per-query metadata.
