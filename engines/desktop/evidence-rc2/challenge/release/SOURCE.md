# Source-only arithmetic challenge

Run `python3 -IBS mass.py OLD OUT` with OLD the extracted Lantern-rc2-resume.1 directory and OUT absent. This analysis uses the pinned rc1 capture and source as data. It was frozen before inspecting the surviving compiler output. Its ambiguity statement applies to the source and recorded observations alone.

## What the archive determines

The checker selects 144 Tier 1B calls from the stored BF16 words by single maximum and scaled gaps of 0, 2^128−1 or 2^128. Every difference is exact. For Q112 denominator D = 2^112, the latter two cases take the large-exponent or huge-gap branch, with exponent endpoints [0,1] in integer units. The sole maximum contributes [D,D]. The stored query, raw key packets, hot values, active and inactive progressive columns match. The mean or four-bit page in use equals the stored V exactly. The checker reproduces all six budget words and all 64 nominal and final widened words on every selected row.

The archived 407 expression on line 1140 can read the flag before or after the division function body under the C++23 sequencing rules for ordinary calls. The two operands of built-in addition impose no left-to-right choice. The function body and the outer read are indeterminately sequenced, with no guaranteed common choice across tokens. The source-only abstraction deliberately allows every per-token choice. This is an upper envelope of possible behaviors, with no assumption about probabilities or the behavior of any specific compiler.

Let e be 1 for a pre-call flag read on the maximum and 0 for a post-call read. Let n count analogous pre-call reads among the 131 other tokens. For the maximum the lower endpoint is floor(D²/(D+131)) = D−131, the upper D+e, the center D−66+e and the radius 66. Each other center is 0 or 1 with radius 1. Mass in Q112 units is D−66+e+n. All radii are independent of both choices. For a fixed mode and observed page, the only remaining channel from the centers is the exact signed scalar fed to the rounder. The W and U records are separate calls, and no equal-order assumption is made for them.

For equal signs the absolute scalar equals mass. Only positive deficits between 1 and 66 yield the observed arithmetic word. Exact 1 would produce zero charge, and an excess would double the first nonzero rounding allowance. The 397 helpers add two successors to positive, rounded sums, products and square roots, including positive sums with zero. The checker reproduces this with rational rounding and integer square roots. The observed arithmetic words are 2^−54 times (1 + (67−axis)·2^−52). All 72 equal-sign rows therefore have strictly subunit center sum.

For opposite signs the absolute scalar is (D−66+e−n)/D. Every one of the 264 pairs (e,n) gives a deficit of 65 through 197, inside the same one-sided rounding cell, with the same charge and same rounded outputs. Every integer mass offset from −66 through +66 is compatible. Even the exact scalar can coincide for different masses.

| e | n | Exact absolute scalar times D | Mass times D |
|---|---|---|---|
| 0 | 66 | D−132 | D |
| 1 | 67 | D−132 | D+2 |
| 1 | 65 | D−130 | D |
| 0 | 64 | D−130 | D−2 |

The weights feed the accumulator and a radius-only charge. The router next uses only those outputs and the independently computed progressive charge. Thus these paired histories leave every channel of the original R row unchanged. Unit mass requires exactly 66 pre-call reads in total. Each witness is constructed by choosing any n distinct nonmaxima and the stated maximum choice. Counting possible order assignments does not assign likelihoods.

## Extra cross-call test

Each opposite-sign row has an equal-sign partner with identical Q/K bytes, format and fallback setting. There are 54 distinct such groups, with repeated identities paired by capture order. In 24 pairs the last level is 0 for both, while in 48 pairs it changes from 0 to 4. If the pre-call read count were independently shown invariant under changing V and the resulting progression, the equal-sign partner would exclude unit mass in all these opposite-sign rows. No such invariance follows from the raw observations. This conditional test is independent of the basis probes.

No reassessment of delivery accuracy, no candidate certification, and no execution of archived code. The exact acceptance tolerance remains 1/10.
