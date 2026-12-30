# Meridian 1.2 grouped-reader audit

Independent, synthetic, local development probes. Parent release layout is required.
From the root of the enclosing source tree on an otherwise authorized CPU, run

```sh
(cd rapid_audit/deliver && sha256sum -c SHA256SUMS)
taskset -c 1 nice -n 17 python3 -IBS rapid_audit/deliver/verify.py
```

Codex Cloud on Linux x86-64, one low-priority CPU. CPython 3.12.14 and
3.13.5 matched the same three receipts. No external libraries, randomized
inputs or challenge records. The full reader brings its own dependencies.
The core algorithm pins are in audit.json. Check the enclosing manifest
before importing any code. The experiments use locally prepared valid packets.

## Results

- audit.json compares the scalar and grouped sums over all 4,097 score
  addresses at each of three precisions. It adds 243 mask/precision tests
  on 191 bins. A separate oracle reconstructs retained weights from Q672
  bytes and computes expected sums, tariff counts, ROM loads and bytes.
  It checks every one of the 524,800 occupancy/score-count pairs.
- calls.json records 47 generated streams and 1,902 full-cap comparisons,
  of which 1,888 took Arc12 and 14 took the common Horner route. The streams
  exercised all 12 count classes, a 7,680-byte grouped prefix with 16
  witnesses, every precision plan, 22 corrections and 12 IMPOSSIBLE results.
  All 6,451 cap comparisons matched, including 4,549 budget denials. Every
  denied result held back the words. There were 1,832 ordered projection
  comparisons. The two backends returned the same complete public records.
- boundary.json adds four comparisons with an independent exact decision
  oracle. Two genuine numerical HOLD outcomes expose an F105 limitation.
  They are not billing errors. See the table below.

These are operation credits. No inference on hardware speed, blind coverage,
model performance or real V72 qualification follows. The replay exercises
source-level logic. Arbitrary serialized objects are outside the contract.

## Why grouped charging works

Let J be the occupied site count and P the number of projected scores.
For J > 14 each 9-bit key field plus 128 modulo 512 indexes its signed
coordinate in the axis ROM. Class t stores the implicit leading count bit,
t remaining count bits and four signed (9+t)-bit sums. Advancing by 54+5t
bits therefore gives the same fields as the streaming decoder. Ordered
insertion agrees because positive counts never disappear. The scalar
debits are J score additions, J tests and 5(J−P) merge additions. Every
partial signed sum has magnitude at most 128×2,048. The grouped prefix
omits these small temporary widths in 1,780 probes. Every nonempty weight
stage dominates 19 bits, so the reported final maximum is unaffected.

One Q672 pair u,v corresponds to each score. Exact enumeration in verify.py
gives the following bounds, including leading zero limbs.

- F105 weights use 481–492 bits. Count and value coefficients need at
  most 19 bits, so no multiply invokes a wide debit. For each lane the
  sum of absolute coefficients is at most 2^18. Products and running
  sums therefore fit 510 bits. The mandatory positive denominator covers
  the weight itself in the result peak.
- F348 forms a 987–998-bit product, then shifts by 506. Those two
  operations each invoke a wide debit. The retained weight again has
  481–492 bits. The initial factor operands dominate multiplier width.
- F532 splits u at bit 424 and v at bit 248 into (a,b),(c,d).
  The peak of z=ac and cb dominates the partial products and sums.
  c has 425 bits, a at most 254, b at most 424 and d at most 248.
  z has 667–678 bits. The product, shift and mask on z incur three wide
  debits. ad fits 502 bits. cb incurs one wide debit iff operand widths
  sum to more than 511 and its shift incurs one iff cb exceeds 511 bits.
  The upper and lower retained factors fit 342 and 425 bits, respectively.
  Their signed partial sums fit 360 and 443 bits. The last five shift/add
  pairs use the normal meter, including wide debits on actual inputs.

A lane omitted by class 2 costs zero. Class 1 spends P tests and processes
at most 2P/3 terms by its dispatch condition. Class 0 tests up to the
first hit and then processes the suffix. Each lane thus costs at most
3P+1 for F105/F348 or 6P+1 for F532. Including denominator, weight setup
and score split gives slopes of 19, 24 and 54 per bin. ROM loads are
bounded by 65, 129 and 133 blocks, respectively. Four credits per block
plus the four lane constants give 264, 520 and 536.

The fast path applies only at the public 24,576 ceiling. For a prefix
that reaches the grouped arithmetic, allow 101 for a missed witness scan,
4 header tests, 57 for projection-mode selection and at most two sets
of seven ROM blocks, 18 dispatch credits and 17 class credits. The first
14 sites can instead use direct multiplies within the same allowance.
The non-slope total is 197. A retry follows F105. Its first stage needs
at most 400 more credits, allowing 4×22 for centers, 10 initial tests,
4×36 for rounding and small-error checks, 4×21 for strict checks and 5
for final tests. Ordinary large outputs skip both small-error passes.
The proportionality guard adds at most 20P. audit.py checks the sum of
these charges through the last grouped debit against every selected
reserve. The maximum upper bound is 24,043. Remaining operations use
the original meter. Smaller caps always execute the scalar order.

The equivalence claim concerns complete returned records and charged
ROM blocks. Internal memo dictionaries, temporary widths and the timing
of grouped debits differ. Independent arithmetic here tests the debit
model and retained weights, leaving the shared ROM generation and
general approximation theorem to their separate checks.

## Exact threshold pair

Each wire has 2,048 rows, 900 sites and 900 scores for q=(15,1).
The score support is −450 through 449. A sparse combination of shifted
finite differences was tuned on synthetic data to approach the upper
boundary for the first positive subnormal. The frozen TERMS and REPEAT
lists reproduce it with integer arithmetic. The signed order-32
perturbation preserves every count while changing the true side. A
larger order-31 perturbation supplies positive and negative controls.
These are deliberately constructed cases, outside any holdout.

In minimum subnormal units let Y=2^126 Σ vᵢ exp(sᵢ/512) / Σ exp(sᵢ/512).
The remaining lanes vanish. At each score the Taylor polynomial of degree
96, scaled by 96!·512^96, is an integer. The unscaled remainder is below
3/97! < 1/96! since |s| < 512. The script sums signed errors outward,
proves 1/2 < Y < 3/2 and 11Y > 10, then brackets 9Y−10 in units of
2^−160. Since 1 is the nearest BF16 value, a positive residual proves
impossibility and a nonpositive residual certifies word 1. The order-32
residual intervals are [−20449037671315103, −20449037671315102] and
[20438521536937557, 20438521536937558]. The F105 centers match exactly.
Their unreduced sums and original wires differ.

| Order | Side | Exact | Unchanged reader | Separate F348 diagnostic |
|---|---|---|---|---|
| 32 | − | YES | HOLD at 11,223 | YES at 15,843 |
| 32 | + | IMPOSSIBLE | HOLD at 11,223 | IMPOSSIBLE at 15,919 |
| 31 | − | YES | YES at 11,170 | YES at 15,844 |
| 31 | + | IMPOSSIBLE | IMPOSSIBLE at 11,222 | IMPOSSIBLE at 15,919 |

The diagnostic selects one F348 evaluation *in place of* a lone F105
stage. It pays the prefix, projection, original dispatch, lane selection,
additional sparse check, ROM, arithmetic and decision. No second evaluation
is free. The packet and setup match the reader. None of these four cases
required post-decision refinement. The original reader is unchanged.

For A ≤ 2 lanes with nonzero class potential, the F348 per-bin slope
drops to 12+3A. The resulting core bound including the sparse check is
7J+(7+3A)P+1,250+9 ≤ 21,739. This retains room for separately budgeted
witness refinement. Any general policy must also pay selection on misses,
check cutoffs and contact handling, and test untouched inputs before
adoption. The controls demonstrate a real additional cost. They do not
establish broad non-regression.
