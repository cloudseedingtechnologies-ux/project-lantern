# What the rounding and sign policies cost at setup

The inherited setup ledger charges 156,065,624 credits for Factor498 on 1,551 distinct main streams. The midpoint policy adds 5,351,416. Preserving the zero sign adds another 4,614,734. These are preparation costs for all 32 signed query ticks per stream. The separate 24,576 limit applies to each submitted query.

| Scope | Seals | Factor498 | Side102 | Zero102 |
|---|---:|---:|---:|---:|
| Distinct main raw bytes | 1,551 | 156,065,624 | 161,417,040 | 166,031,774 |
| Relay or RelayGrid | 48 | 6,074,638 | 6,906,142 | 6,940,514 |
| Side | 32 | 3,601,273 | 5,162,715 | 5,400,387 |
| Fixed controls | 55 | 8,673,060 | 10,234,828 | 10,758,576 |
| All logged stream occurrences | 1,846 | 198,294,993 | 207,535,839 | 213,426,304 |

Each column already includes the base once. Add seven credits per process for initialization, independent of stream count. The scopes overlap. Relay and RelayGrid share exactly the same seal inputs. The main summary chooses one seal per distinct raw digest, following the last occurrence in the specified order. Its 13,152 calls count listed queries. Repeating a seal incurs setup costs again. The largest individual main setups were 239,202, 338,242 and 403,777. Across the complete collection the largest values were 239,342, 367,404 and 403,777. Costs describe the bounded synthetic model only. They do not predict elapsed time, hardware speed or actual Python heap size.

## How to reproduce

Run from the initialized replay directory with the expanded Port32 parent and the Factor records path. Use a new output outside the archive if redirecting.

    python3 -IBS setup5/check.py PARENT_RECORDS FACTOR_RECORDS | cmp - setup5/receipt.json

The script checks the CSV in memory and prints the JSON receipt. The optional --initial-csv mode created the archived ledger exclusively and cannot overwrite it. Standard-library CPython only. Cloud x86-64 CPU 1, nice 19 used 18.157 s elapsed on 3.12.14. A 3.13.5 replay took 18.548 s and matched the same CSV and JSON. The initial stderr log is empty. No GPU was used.

Each seal starts from its original raw bytes. Four input source digests are pinned in check.py. The earlier near/relay_cost/cost.py model supplies base accounting and independently rounded floors. The incremental model reconstructs the paired integer totals as twice the direct weighted sums. It then computes costs from branch formulas and exact operand sizes. A separate syntax-tree probe counts each executed extra operation in the frozen midpoint and sign helpers. For each address the two methods must agree on total cost, wide surcharges, branch counts and all four centers. Recomputed fields and padding must match the Factor, Side and Zero packets, including every signed address outside the submitted queries. Repeated identical inputs with identical stored packets reuse audit calculations only. The low-sign shortcut control is outside this comparison.

## Accounting rules

Use the original prices for scalar arithmetic, bit operations, binary comparisons, abs, binary max and bit length. Multiplications cost two and floor divisions eight. Other listed operations cost one. Add two for an operand above 511 magnitude bits or multiplication with summed lengths above 511. Explicit scalar truth probes such as occupancy, mask-bit tests and checking nonzero t are comparisons. Charge shifts which construct literal positive powers inside measured routines. Treat a literal negative one as a constant. Iteration and indexing including traversal direction, dispatch mode, object identity, byte layout, packing, logging and the optional numerical trace counters are structural. The sign and midpoint routines each pay for their own high walk if both call it. Query costs and validity belong to other ledgers.

Write J for the number of occupied signed keys. There are 32 signed addresses, of which M are marked. The same mask applies to every address. The midpoint geometry file counts M times the number of unmasked lanes, whereas the sign geometry file counts M. The script requires this identity. With all lanes masked, no address arithmetic runs.

1. The inherited prefix is at most 133,555 including all range checks, grouping, constant construction and mark tests. It pays another 36 per ordinary address for four low center divisions with shifts, or at most 17,680 per marked address for high refinement and four ratios.
2. One extra high walk costs 9,473 for setup and 256 transitions at each of the 16 magnitudes, plus 257 occupancy probes and 30J for the five paired limb accumulations. Recomposition costs ten, plus two for each of up to five wide additions. The maximum is 17,460. This is per invocation, for one orientation only. Every empty key still incurs its transition where applicable.
3. Each ordinary lane costs 6, 8, 12 or 20 for midpoint detection, depending on early exits. A contact pays six for sign and low difference, three for the first guard and at most one for equality. A keywise equality check costs up to 257 + 6J, stopping at the first contradiction. A high difference costs 11 basic credits and up to six wide fees, followed by a three-credit guard with up to three wide fees, a sign comparison with at most one wide fee and four final credits for placing the center. These last steps total at most 39. The low sign and tie paths are cheaper. At most one extra walk is needed per address. Thus the Side increment per ordinary address is at most 4 × 20 + 4 × (6 + 3 + 1 + 257 + 6 × 257 + 39) + 17,460 = 24,932.
4. The Zero increment first pays nine for the magnitude test. Up to four lanes then pay three for the mask test and up to two more for the magnitude check. At least one lane is large on the path reaching these checks. Thus at most three lanes enter the sign proof, each paying up to four for the low check, twelve for the high check and three for the final sign. This allows all wide fees and at most one additional walk. The maximum increment is 9 + 4 × 5 + 3 × (4 + 12 + 3) + 17,460 = 17,546.
5. The worst conservative setup bounds are 699,315 for Factor, 932,531 for Side and 1,494,003 for Zero, before the seven shared initialization credits. Each bound charges the larger of the marked and ordinary ceilings at all 32 addresses. It need not be attainable.

## Arithmetic and space

Let the low survey mass and signed numerator use at most 268 and 275 magnitude bits respectively. The midpoint integer t is below 2^134. A low difference involves operands of at most 402 bits after shifting or multiplication. In the high walk, inherited weights are below 2^668, mass below 2^679 and signed totals below 2^686. The mass is at least 2^667 since there are 2,048 positive weights of at least 2^656. The product t times the mass uses two multiplications split at bit 328, with largest multiplier input at most 351 bits. Products before shifting have at most 485 bits. The high difference compares two nonnegative values below 2^813. Shifted sign numerators use at most 812 bits. The whole setup retains the inherited 351 multiplier and 991 result bounds. The largest observed extra arithmetic operands for multiplication and results occupied 341 and 802 magnitude bits.

The 65,022-byte base scratch ceiling still suffices. During generation reserve two Q250 rows totaling 16,448 bytes. The routines release the current row before traversing signed addresses. After that point the same allocation can hold an additional 64 double-width slots totaling 8,192 bytes. Even retaining a 16-slot walk, five returned totals, four fields, four saved contact scalars and 20 expression temporaries together uses 49 of these extra slots. Midpoint and sign runs are sequential. The 13 diagnostic counters, each at most 128, also fit if retained. This schedule keeps the inherited 65,536-byte work reservation, 128-byte descriptor, 15,872-byte packet, 20,480-byte raw store and 69,649-byte public reservation. No extra persistent state is needed. The total reservation stays 171,665 bytes.

## Potential next experiment

On distinct main streams, the exact keywise tests account for 3,005,952 credits, while 30 midpoint walks cost 522,824 and 196 additional sign walks cost 3,415,152. Twelve addresses repeated a midpoint walk during sign recovery in side10 and side11, six each. Sharing only these totals could avoid 209,136 gross credits before cache expenses. Also consider remembering the first keywise proportionality result per lane within a stream. The equality branch has exact low delta zero. If a constant ratio exists across all keys, it must equal that same signed low weighted ratio since every weight is positive. Failure therefore rules out any constant ratio, and success identifies it for every subsequent contact. Both changes require separate testing and accounting. They are excluded from the frozen results.
