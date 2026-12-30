# Firefly independent receiver and an exploratory segmenter

Run from the control directory in the full release.

    python3 -IBS replay.py

Only the Python standard library is required. A regular replay reads the parent draw and data, checks all source fields and size decisions, verifies the saved exploratory wires and compares result.json byte for byte. The historical --record option creates new files exclusively. CHECKSUMS_BEFORE.txt records the five source digests before this investigator read the scored data. This local note does not provide outside custody.

## Independent checks of the main comparison

The receiver imports no main-experiment code. Parse the source as consecutive six-byte rows. For each row, interpret bits in order as truth (7), flag count (5), recorded certificate (1), and five predictions (7 each). Compare every field in physical order for every packet. The source pin, draw, policy and expected index root all matter. Verify every extent and digest, including the final byte. This proves preservation of the source decision projection given these inputs. A recorded certificate is data here. It does not validate the underlying solver.

For a chunk of n rows, let x count unanimous predictions different from truth and y count nonunanimous predictions. The compressed length is

    min(6n, ceil(13n / 8) + 2x + 6y).

For one 32-row page with uniform width n, add 32/n descriptor bytes to the sum of chunk lengths. The first byte gives the width and the other bytes give all but the last length. Record the largest minimizing width on ties. Check all six widths independently, with a separate synthetic tie at 155 bytes where widths 4 and 8 minimize together.

The 26 alteration controls include swapped expected identities, wrong source, malformed ordering and padding, damaged or truncated bodies, extra bytes and two stronger checks. A deliberately rehashed alternate-width packet differs from the adaptive minimum. Another freshly rehashed packet carries a changed certificate bit. Comparing actual source rows and the deterministic minimum catches these even when a fresh matching root is supplied. No signature, authenticity or independence of the expected roots is implied.

## Exploratory mixed widths

The separate EE3x format keeps the top and leaf directories unchanged in size and a page width of 32 shots. Policy 1 accepts aligned dyadic chunks. Policy 2 accepts any offset, while each chunk must still have width 1, 2, 4, 8, 16 or 32. In either format a chunk is preceded by one byte specifying both width and length.

Why one byte suffices. At each width enumerate the sparse lengths in steps of two below 6n, then add the dense fallback 6n. Concatenating these lists in width order gives 3 + 5 + 10 + 19 + 36 + 71 = 144 codes. The encoder uses arithmetic and six fixed pairs. The offline receiver enumerates the 144 pairs separately. The unused 112 codes are invalid.

Every legal partition is a path from 0 to 32. Each edge spans a valid chunk and costs its body length plus one byte. Prefix dynamic programming tests 63 aligned or 135 unrestricted edges per page, retaining the fewest bytes, then the fewest chunks, then the longest last chunk. A separate suffix calculation prices each edge directly from fields, recomputes the lower bound, and checks each selected edge attains it. The path classes contain all legal uniform layouts, so neither minimum can exceed the adaptive uniform byte count. A synthetic page in mixed.py costs 135 bytes with a uniform optimum, 134 aligned, and 133 unrestricted.

Read the exploratory section of result.json for whole archive bytes, descriptor and body totals, page-level gains and all source comparisons. Both wire sizes include the same directories as EE33. Add 32 bytes per archive if charging the separate trusted root. A processor also needs implementation space. For example, 33 byte-sized prefix charges, 33 three-byte DP entries and 32 traceback widths need 164 logical bytes plus constants and temporaries. The maximum prefix patch charge is 192. An optimal prefix costs at most 224 by using single-row dense fallback. The Python prototype uses much more memory. The exploratory comparison measures archived byte lengths and exact choices only. It does not time cache service, replace the frozen policy or prove a wider speed or memory advantage. Any service test must charge the extra planning and descriptor walks.
