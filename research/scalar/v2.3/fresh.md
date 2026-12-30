# Fresh cross-page challenge • Lantern v2.3

This is a designed synthetic panel with eight generation blocks. Each block contains eight ordered streams of 2,048 rows, four signed query ticks and two matched pairs of page layouts. Each row stores a key k and four value coordinates in integer ticks of 1/128. The query is q/4, the logit is qk/512 and the exact target is N/(128D) where D is the sum of the weights and N sums weight times each value in ticks.

The panel contains **64 ordered streams, 48 row multisets and 256 requests**. The two zero families give exactly 64 zero targets, and the other 192 targets are nonzero. Different inputs can share the same target. Keep all operational tests. No family is selected by a reader, its confidence, or an empirical outcome.

## Matched layout

A page contains 64 first members and 64 second members of pairs. The second member belonging to first-page p is placed in page p XOR d, at the same offset in the second half. The within-page version sets d to zero. Split pages always have absolute separation d because d is a power of two. Each distance occurs twice and crosses the corresponding binary tree level. Comparison by block, query and signal type keeps all (key, value) tuples exactly fixed.

| Block | m | Split distance in pages | Finite-difference order | Query ticks |
|---:|---:|---:|---:|---|
| 0 | 6 | 1 | 8 | 1, −3, 11, −16 |
| 1 | 7 | 2 | 9 | 1, −3, 11, −16 |
| 2 | 6 | 4 | 11 | 1, −3, 11, −16 |
| 3 | 7 | 8 | 10 | 1, −3, 11, −16 |
| 4 | 6 | 8 | 9 | −1, 3, −11, 16 |
| 5 | 7 | 4 | 8 | −1, 3, −11, 16 |
| 6 | 6 | 2 | 10 | −1, 3, −11, 16 |
| 7 | 7 | 1 | 11 | −1, 3, −11, 16 |

## Exact input identities

The first five families cover all 257 possible keys. For every equal-key pair, v denotes the first member's vector. All four components of v are nonzero. Let r = exp(q/512), u = j mod 4 for block j, and s = +1 for j < 4 or −1 otherwise.

- **zero_same, zero_split.** Every pair contributes v and −v at the same key. Each key's four signed sums vanish separately.
- **signal_same, signal_split.** Independent pairs cancel except for one tick s on axis u in a pair with key zero. Thus N is s times the unit vector on u.
- **neighbor.** Start with zero_split and change only the first physical key from 0 to 1. Its original first value v is unchanged. Now N = (r−1)v. Relative error for returning zero is exactly 100%. A key approximation that equates neighboring ticks without a residual proof can fail here.
- **difference.** In order p, use key a+b with b from 0 to p and multiplicity 2^(11−p) times binomial(p,b). All rows at that key carry (−1)^(p−b) v, followed by a shuffle. The low endpoint a is −128 in blocks 0 to 3 and 128−p in blocks 4 to 7. The binomial theorem gives the exact target (v/128) times ((r−1)/(r+1))^p. Even exact equal-key merging leaves genuine cancellation among distinct weights.
- **cold.** Place 2,046 cancelling rows at key h and one residual pair at −h, with h = −128 in blocks 0 to 3 and 128 in blocks 4 to 7. Then N has one nonzero component s times exp(−qh/512). At the largest query magnitude the residual lies eight logits below the heavy key.
- **mass.** All 2,048 rows have the same key. Key choices in block order are −128, 128, −127, 127, −1, 1, 0 and 64. The four value sums are exactly (262144, −262144, 1, 0). This exercises signed accumulator asymmetry and full mass in one bucket. The true vector is identical for every query in this family.

## Reproducibility and limits

The stdlib generator takes an external text seed. Its SHA-256 blocks are tagged separately by study, two-digit block ID, family and seed. It appends an eight-byte big-endian counter, consumes little-endian 16-bit words from the end, and rejects the incomplete modulus tail. Only row-construction invariants were checked before freezing. There is no supplied solver or reference label file. Queries and row orders are correlated. The panel does not estimate the frequency of duplicate keys, cancellation or error on deployed models.
