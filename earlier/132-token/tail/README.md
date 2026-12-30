# Where the positive tail loses its bound

The CPU reference gave an incorrect zero **only after the upper bound also vanished** in the local sweep. A zero approximation with a positive radius still prompted refusal. These are finite observations on designed inputs.

## Paired experiment

One head, 132 rows, four sinks, a single 128-row page, one value amplitude A at row 0, all other values zero. Only score 0 differs from zero, at −g. Each coordinate is BF16-exact. The driver checks the words’ representability and score sum, uses the original sealer, and asks the default router for 10% relative error. It also reads the public weight routine with the same exact input. The exact target is A exp(−g)/(131 + exp(−g)) along the first axis.

The experimental build removes only the multiplication by 1e−308 at 407 line 876 in a temporary copy. That restores the intended absolute pad 2⁻¹⁰²². All other header bytes remain unchanged. No source repair is proposed for production here.

| Default FP64, 187 calls per build | Accurate delivery | Wrong delivery | Refused | Row 0 weight interval misses |
|---|---:|---:|---:|---:|
| Archived | 18 | 81 | 88 | 82 |
| Restored tail pad | 18 | 0 | 169 | 0 |

All 81 wrong acceptances became refusals. All 18 accurate vectors remained identical, and all 88 original refusals remained refusals. The extra original weight miss is the all-zero value control, which delivers the correct zero even when the weight enclosure fails. At g = 712 and A = 2²⁰ the revised weight radius is approximately 1.69853 × 10⁻³¹⁰ and the pre-output ceiling is approximately 1.78104 × 10⁻³⁰⁴. This is a *refusal*, with no accurate nonzero delivery recovered.

## Two observed transitions

- **Two coordinates.** Hold one score term at −708. Sweep the second over the negatives of every BF16 number in [0.5, 1), in steps of 1/256. The first 63 cases through g = 708 + 190/256 = 708.7421875 refused. All remaining 65 cases from g = 708 + 191/256 = 708.74609375 accepted zero incorrectly in the original.
- **Fine sweep.** Decompose the fractional part into six or fewer 8-bit chunks. Examine 21 successive binary64 scores around 1022.5 ln 2. With ticks of 2⁻⁴³, the weight center first reached zero at tick 6234169287547930. For five ticks the router retained a positive radius and refused. Tick 6234169287547934 still refused. Its successor 6234169287547935 had radius zero and falsely accepted. These boundaries depend on the input decomposition and arithmetic.

At 397 lines 175–183 the reduced exponent can fall below −1022 before g reaches 709. At 407 lines 891–912 the upper endpoint uses a less negative argument than the center. Once its exponential also returns zero, the original zero pad offers no protection. The absolute pad alone cannot establish global correctness for the approximation, normalization, fallback, or delivered outputs beyond this experiment.

## Reproduce

Review the driver and pinned 412 input first. Run from this directory with CPython 3.12, a C++23 compiler with 128-bit unsigned integers and a fresh output directory.

```bash
python3 -IBS replay_tail.py "$W142" replay-output
cmp results/original.jsonl replay-output/original.jsonl
cmp results/tail_only.jsonl replay-output/tail_only.jsonl
```

Set W142 to the original Carbon 412 ZIP path. Its SHA-256 and the driver and header digests are in results/summary.json. Each JSONL file includes all exact gaps, amplitudes, status codes, hexadecimal floating-point observations and independent verdicts. Status 0 is Fast and 3 is refusal. The script brackets the correctly rounded Decimal exponential with its two neighbors at 90 decimal digits, transforms the endpoints with rational arithmetic and tests the delivered value against the whole interval. Other delivered coordinates must be exactly zero. Boundary ambiguity stops the replay. This check covers only row 0 weight containment and the final delivered vector on this grid. Counts overlap the original example family and cannot be combined with Desktop’s counts.
