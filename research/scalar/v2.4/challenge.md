# Near-key challenge design

Eight blocks each give eight ordered streams and four queries. Each stream has 2,048 signed rows (k, v) with k and the four components of v in [−128, 128] integer ticks. Set r = exp(q/512). The exact output equals N/(128D) with N = sum of r^k v and D = sum of r^k over every physical row. In particular, an all-zero value still contributes to D. The panel compares 256 requests on the same inputs for each reader. It includes eight deliberate layout repeats. Treat each block as correlated data. These are designed examples with no sampling model for production data.

| Block j | Near support | Unequal and curvature support | Page shift | Difference order | Degree | Query ticks |
|---:|---:|---:|---:|---:|---:|---|
| 0 | 20 | 21 | 1 | 8 | 6 | 1, −2, 7, −16 |
| 1 | 23 | 22 | 2 | 9 | 7 | 1, −2, 7, −16 |
| 2 | 24 | 26 | 3 | 10 | 6 | 1, −2, 7, −16 |
| 3 | 25 | 27 | 7 | 11 | 7 | 1, −2, 7, −16 |
| 4 | 30 | 28 | 8 | 12 | 6 | −1, 2, −7, 16 |
| 5 | 31 | 29 | 9 | 13 | 7 | −1, 2, −7, 16 |
| 6 | 32 | 33 | 13 | 13 | 6 | −1, 2, −7, 16 |
| 7 | 34 | 35 | 15 | 12 | 7 | −1, 2, −7, 16 |

The four other families use all 257 key ticks. Each support size 20 through 35 occurs on precisely two streams and eight requests. Occupancy, degree, family and order covary. Compare policies at matched inputs. This design does not identify the causal effect of occupancy alone.

## Constructions

- **near_same and near_split** use the same 1,024 neighboring pairs (k,v), (k+1,−v), with positive first coordinate and mixed signs allowed elsewhere. In both orders N = (1−r) sum of r^k v. In the first, each page contains 64 complete pairs. In the second, the corresponding second members move forward by the declared cyclic page shift modulo 16. Every pair then spans two pages. Lower endpoints are spread over [−128,127]. An extra pair of keys shares one endpoint to achieve odd support.
- **unequal** uses 512 groups with a 1 to 3 mass ratio on each link. One lower member 3v balances three upper members −v in even blocks. In odd blocks three lower members v balance one upper member −3v. The signed numerator is 3(1−r) times the weighted sum of v over groups. D uses 1+3r or 3+r per group before multiplying by r^k. Every lower row precedes every upper row.
- **curvature** uses 512 groups with values v, −v, −v, v and offsets 0, 1, 1, 2. Starts cover a contiguous interval touching either −128 or 128 after including endpoints. The numerator acquires a factor (1−r)² and the denominator a factor (1+r)². The positive first component of each base v keeps the signal nonzero.
- **alternating** uses every adjacent link at least once and alternates orientation by (−1)^(k+j). The numerator is (1−r) times a mixed-sign polynomial. Its first component has a nonzero leading term at the lowest key. The fixed nonzero ticks make r transcendental by the transcendence of e, so a nonzero polynomial cannot vanish there.
- **opposed and edge_tick** place each adjacent pair in the first half and its exact negative in the second. The opposed numerator vanishes at every key. On edge_tick only two values change. Moving one tick of coordinate 1 from k to k+1 gives N = r^k(r−1) times the first coordinate axis. This is a paired near-zero perturbation of the exact-zero control.
- **high_order** splits signed binomial coefficients into legal row values. For order p at a = −128 or 128−p and a common vector v with first coordinate 25, the numerator is exactly r^a (r−1)^p v. The number of physical nonzero rows is at most 25 times 2^p / 128 plus p+1, leaving at least 257 rows for full-support zero-valued padding. This padding changes D. The denominator generally differs from the binomial form of the earlier v2.3 panel. Do not transfer its specific guarantee. Small-query cases stress precision and BF16 representability. A reader abstention alone implies no infeasibility.

## Seed handling and limitations

The only external input is a text seed. A family-specific block prefix and the seed are followed by an eight-byte big-endian counter. SHA-256 blocks give 16 big-endian 16-bit digits, consumed from the end with rejection of incomplete modulus tails. Fisher–Yates shuffles use those draws. The paired variants share their source digits intentionally. The generator never reads reader decisions, reference results or labels. Pre-draw checks used literal schema-only strings to inspect shapes, ranges, support sizes and matched layouts. No reader was evaluated in those checks. Retain every generated case and report every unresolved result.
