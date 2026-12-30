# Additional experiment • what if the same rows arrive in a different order?

The 335 recoveries in the main note use the frozen v2.2 set. This separate test uses 288 new 512-row queries. Each was checked twice, in the generated order and after a fixed permutation of intact key/value rows. All 288 pairs produced **identical BF16 output bytes**. The independent interval reader found 255 accurate and 33 inaccurate answers. These 288 are counted once, outside the main cohort.

| Maximum selected terms | Accurate outputs certified in generated order | Accurate outputs certified after shuffle | Inaccurate outputs certified in either order |
|---:|---:|---:|---:|
| 0 | 198 | 192 | 0 |
| 64 | 237 | 205 | 0 |
| 128 | 243 | 225 | 0 |
| 192 | 250 | 236 | 0 |
| 256 | 251 | 241 | 0 |
| 320 | 253 | 242 | 0 |

At 320 terms, every one of the 242 shuffled passes was also an unshuffled pass. Eleven accurate outputs lost coverage, and two were unresolved in both orders. At 128 terms the corresponding loss was 18. The shuffled run always chose the ordinary mixed route. The original always chose the paired route. The selector for new cross products also depends on first occurrence. Both changed together, so the observed loss cannot be attributed solely to a covariance estimate.

## Post hoc extension

After seeing the 320-term results, we verified the rest of the same proposal sequences. The extra rows below belong to a distinct exploratory analysis. Only the maximum selected count and the reported caps changed. No extra error slack was introduced.

| Maximum selected terms | Generated | Shuffled |
|---:|---:|---:|
| 384 | 253 | 247 |
| 448 | 255 | 250 |
| 480 | 255 | 252 |
| 512 | 255 | 255 |

All 33 wrong answers stayed withheld in each order. This extra experiment uses the positive test only. No strict negative proof is claimed on those 33. Needing the full 512-column allowance on the shuffled path is a cost warning. The exercise measures proof coverage and sensitivity, with no timing claim.

## Protocol and files

We pinned transfer.py locally before this run. This is an internal sensitivity test using the same synthetic family. It carries no claim of external preregistration, custody or representative model sampling. Four new paired streams use seeds 23301–23304 and query offsets 230–233 from the frozen initial generator. Each supplies 72 queries. The four permutations use seeds 23401–23404. Runs with identical exact inputs up to permutation must have the same exact attention vector. The checker verifies the proposed BF16 bytes match before reusing the dense verdict. Decisions precede the dense join.

The replay uses extra_mixed.gz and extra_split.gz for both tests. See results/sensitivity and results/expanded for the vote files with identity, BF16 hexadecimal words, selected path (1 for paired) and first passing count, with null for no positive proof. extension.py exposes the exact follow-up change. The cap limits the offline witness verification ladder. Generating the research proposals, selecting features and handling the 33 wrong answers all incur additional costs.

## Recommended next trial

Preselect a fixed mixed-feature dictionary and vary only the pairing rule. Then hold the pairing rule fixed and vary only the dictionary. Use matched streams, charge every search and buffering operation and retain the ordinary test when pairing fails. Compare fixed-size windows with global pairing, including a negative control in which adjacent rows have no value cancellation. Preserve exact 1/10 on the returned bytes.
