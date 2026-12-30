# Exact mass in the synthetic rc2 weight boxes · v1

For each variant, **384 of 618** public boxes allow binary64 weights summing
to exactly one. Every such solution zeros the entire tail. **None** of the
scaled boxes allow exact represented unit mass. All 618 cases in each domain
admit strictly positive *real* weights summing to one.

These counts hold separately for sequential and grouped models and for both
ways of reading each box. Each frame contains 132 positions. The first class
has gap zero and gives the maxima. The other positions form the tail.

| Maxima | Frames per variant | Public feasible | Scaled feasible | Winner grid |
| --- | ---: | ---: | ---: | --- |
| 1 | 192 | 192 | 0 | 2^-53 |
| 2 | 192 | 192 | 0 | 2^-54 |
| 131 | 234 | 0 | 0 | 2^-60 |

The supplied centers give zero exact sums in every domain. Summed as exact
reals, the sequential centers fall below one 384 times and above it 234 times.
The grouped centers fall below 192 times and above 426 times. Recomputing both
public and scaled sums matched every reported center and sign in `masses.jsonl`.

## Interpretation

* Public weights use binary64 values and the `projection_hex` fields. Scaled
  weights use a binary64 coefficient with 53 bits of precision multiplied by
  the class's fixed `2^scale_pow2`. The checked scaled coefficients are normal.
* Direct boxes use the recorded lower and upper endpoints. Radius boxes use
  the exact real center minus and plus the radius, intersected with [0, 1].
  No endpoint arithmetic is rounded back to binary64. Allowing raw symmetric
  endpoints gives the same existence counts. The only negative lower bounds
  are public tails in cases already admitting zero. The zero-tail necessity
  above assumes nonnegative weights.
* The question concerns a free choice at each position within the given
  intervals. It does not require re-centering an enclosure while preserving
  its radius, or deriving all weights from common logits. A compatible real
  point alone cannot establish the source of a box or validate a model.
  This is a synthetic diagnostic with no candidate measurements or new gate.

## Exact proof and positive controls

Write `n` for the number of maxima and `D = 2^-k` for the grid in the table.
The maximum-weight intervals have scale zero and lower endpoints at least
`2^52 D`. Thus every represented winner is a multiple of D, since binary64
spacing there is at least D and all spacings are powers of two. The sum W
of the winners and the target one are both multiples of D.

Let A and B be the sums of the lower and upper tail endpoints, counting
positions. The script checks `0 <= A <= B < D/2` exactly and verifies that
each tail upper endpoint is positive. The real choice of every tail at its
upper endpoint and every winner at `(1-B)/n` lies in its box. This proves
strictly positive real feasibility, including equal weights at tied maxima.

For any represented choice with tail sum T, if W differs from one, then
`|W + T - 1| >= D - B > B`. When W equals one the error equals T. Each
tail minimum is representable and the following winner choices sum to one.
The minimum possible absolute mass error is therefore **exactly A**.
Exact equality requires T = 0. Every strictly positive tail rules it out.

* With one or two maxima use 1 or two copies of 1/2. In the public boxes
  all tail minima are zero in both families. All scaled minima are positive.
* With 131 maxima, `2^60 = 131 × 8800927516082801 + 45`. The script checks
  that 86 copies of binary64 bits `3f7f44659e4a4271` and 45 copies of
  `3f7f44659e4a4272` fit and sum to one. A single positive tail remains.
  For example, in frame 64 the public direct minimum error is
  `116999214319 × 2^-1071` and the scaled direct minimum is
  `479228781850989 × 2^-1083`. These cases disprove the implication from
  real box feasibility to represented feasibility.
* Requiring equal represented winners leaves all existence counts unchanged.
  For 131 tied winners the closest winner totals bracket one at offsets
  `-45 D` and `+86 D`. All more distant choices do worse since `B < D/2`.
  The lower total and the representable upper tail attain **45 D − B**.
  The independent-choice minimum A in the certificates allows ties to split.

## Replay

Run from this release directory with the four original files in MODEL_DIR.
Use a fresh output directory each time. For the original workspace layout,
the following commands reproduce both files.

```sh
umask 077
MODEL_DIR=../../checks/model-a
NEW_OUT=../replay-new
python3 -I -B check.py "$MODEL_DIR" "$NEW_OUT" &&
cmp expected/counts.json "$NEW_OUT/counts.json" &&
cmp expected/certificates.jsonl "$NEW_OUT/certificates.jsonl"
```

`check.py` pins all four input SHA-256 digests, uses integer units of
`2^-95622` and creates NEW_OUT exclusively. The reports use one record per
variant and ordered class profile, giving 62 records for 1,236 frame-variant
pairs. Each record lists the frame indices and class counts with the winner
first. Per domain, `min_abs_error` is A and `tail_max` is B. Each pair
`["m", e]` means integer m times `2^e`. The supplied sign refers to the
original center sum relative to one.

Verified on the private Linux cloud CPU with CPython 3.12.14, single process,
standard library only. A fresh replay matched both expected files byte for
byte. A separate local check using binary64 unpacking and exact rational
arithmetic cross-checked all 4,944 domain decisions, witnesses, extrema and
reported sums. The packaged replay uses integer decoding only.
