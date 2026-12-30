# Cobalt H-Tight • technical audit and a packed sealing repair

The supplied v2.3 ZIP matched SHA-256 `af965ed2bf024beb5d4597f2540ffa1d31932747011bb53cd703271be927cc0c`. All 42 internal manifest entries matched. This review covers the original Python source, recorded evidence and the text of the four new declarations. It does not include a Lean kernel run or any accelerator measurements.

## What the 4,608 checks mean

Cobalt calls the inherited referee on each completed proof attempt for 4 methods × (896 historical + 256 designed requests). The four methods share the input generator, meter and referee. The 256-request prospective panel uses a fixed seed in source. Its eight-page cyclic permutation places the zero pairs at actual distances 1, 3, 7, 8, 9, 11 and 15. Its 34 H-Tight abstentions are all paired-neighbor inputs. The one-million-row checks are a separate experiment.

The driver imports group.py, which applies the original arity correction via regulated.py. Numerical expressions in the tight kernels use the inherited AST tariff. Routing, availability checks, layout decoding and sealing are outside its numerical units. The aggregate receipt uses preinitialized violation counts and stops if a completed attempt fails the referee. It records aggregates rather than per-call proof bytes. group.compare tests the ordinary moments and residual bucket shrinkage. It does not equate every H-Stack byte with G.

## A rounding exception to “never widens”

Use degree 6, query tick +1 and two equal halves. Place 1,024 copies of (−128, 1, 0, 0, 0) first and 1,024 copies of (+128, 1, 0, 0, 0) second. H-Tight extends **each endpoint** of the H-Stack denominator and first numerator intervals by **227,328 Q128 units**. Both proofs accept the exact BF16 value 0x3c00 = 1/128, with the other three coordinates zero. Both boxes contain the truth.

H-Tight rounds the local divided difference outward before weighting the residual buckets. The global method retains a shared rational denominator longer. The example has full support span, so the small rounding debit is visible. Preserve a claim of enclosure. To guarantee nesting, intersect with the existing global box after checking nonemptiness or retain the exact common scale, charging all added work.

The new Lean statements prove signed interval shrinkage, conditional hull containment, order preservation under outward steps and a finite encoding collision. The hull lemma assumes that the computed endpoint intervals already lie inside the global bounds. The knot lemma assumes monotonicity. The collision theorem ends at distinct finite indices with equal encodings. A suffix construction, a nonzero polynomial argument and a ban on rereading the prefix are additional ingredients of the streaming lower bound. These distinctions leave the four declarations intact.

## The million-row accounting correction

The original scale function constructs **only the final root** for two streams. It checks its own gate plus zero or nonzero word shape for four queries per stream. It omits the usual adaptive priority and traversal. The quoted 66,820 bytes are 13 completed peaks × 257 keys × five 32-bit fields. This exceeds 65,536 by 1,284 bytes before holding an incoming page histogram or merge output. At 16 pages the analogous four peaks use 20,560 bytes. The python lists do not measure packed resident memory.

The new packing.py uses a 55,769-byte histogram arena. At level j a peak has at most 2^(7+j) rows. The unsigned count needs 8+j bits and each signed value sum needs 16+j bits, including both extremes.

| Levels | Count bytes | Bytes per signed sum | Number of peaks | Bytes per key and peak |
|---|---:|---:|---:|---:|
| 0 | 1 | 2 | 1 | 9 |
| 1 through 8 | 2 | 3 | 8 | 14 |
| 9 through 12 | 3 | 4 | 4 | 19 |

All peak slots use 257 × (9 + 8 × 14 + 4 × 19) = 50,629 bytes. One 5,140-byte incoming histogram doubles as the merge destination. Each occupied level is read into that carry one key at a time. The page counter determines occupancy. The 9,767 bytes left within 65,536 can accommodate a 512-byte root, 1,280-byte page buffer and 2,304 more bytes of scalar scratch with 5,671 remaining. This is a logical layout. The host implementations of generation, allocation, hashing and independent checks are outside the arena. If only the final root matters, one full-width 5,140-byte rolling histogram already suffices. Neither design stores all 16,383 tree nodes within this scratch bound.

## Reproduction and actual outputs

Run `python3 -IBS packing.py` from the kit. Expected standard-output SHA-256 is `4bede5f41776125a58ab00b702c689811d44066f1fe9683c056123303e33f5ed`. The script observes original producer outputs during a new Python run. It separately generates both 1,048,576-row streams, folds them through a packed bytearray, checks all 512 bytes of both roots and verifies every interval and delivered word. The alternative referee uses 96-digit decimal exponentials, outward single-tick margins on a 10^90 grid and the original integer inequality at exactly one tenth. These new observations cannot establish what words were emitted in an unrecorded historical execution.

Both roots match. All eight enclosures and deliveries pass. The signal stream has one residual tick at key 97. Its largest relative-error bound is below 0.088379%. All four zero-stream answers are exactly zero. The eight scale decisions and the rounding witness do not contribute to the main 2,048-token score.
