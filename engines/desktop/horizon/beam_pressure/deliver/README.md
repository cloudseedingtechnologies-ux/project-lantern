# Horizon 1.3 pressure audit

All probes are synthetic development tests in Codex Cloud, Linux x86-64,
one low-priority CPU. The unchanged reader and Beam source digests are
pinned in mirror.json. This folder requires the enclosing project, including
rapid_audit/deliver. From its root, after checking the release manifest, run

```sh
(cd beam_pressure/deliver && sha256sum -c SHA256SUMS)
taskset -c 1 nice -n 18 python3 -IBS beam_pressure/deliver/verify.py
```

The verifier compares seven generated JSON receipts byte-for-byte. No
packages or external inputs are required. The Python 3.12.14 originals use
a deterministic fixture list. CPython 3.13.5 reproduced every byte of all
seven outputs, as recorded in REPLAY.txt. The optional alternative is a standalone
experiment. It changes no production files or packet bytes.

## Reader comparison

| Observation | Result |
|---|---:|
| Prior full controls, including the original boundary group | 1,906 |
| Rapid vs scalar returned-record differences | 0 |
| Cap tests, including 6,478 budget denials | 10,287 |
| Existing YES words preserved | 1,891 / 1,891 |
| Previously impossible outcomes unchanged | 13 / 13 |
| Prior numerical HOLDs resolved | 1 YES, 1 IMPOSSIBLE |
| Aggregate online credits, old → new | 2,754,288 → 2,759,294 |
| Dispatch shapes examined | 2,099,200 |
| Independent unsplit Q816 folded-sum comparisons | 4,105 |

mirror.json binds each legacy wire, packet, setup fee, read count and
stream result. The comparison covers the public call records including
denials. Both accelerated and ordinary runs share the original machinery
outside the grouped low and medium kernels. Record agreement alone is
not an independent numerical truth oracle.

## Reproducing the threshold challenge

```python
import sys
sys.path.insert(0, 'beam_pressure/deliver')
from shapes import raw_shapes
import reader13 as reader

for name, raw, (a, b), expected in raw_shapes():
    obj = reader.make(raw, 1)
    rec = reader.response(obj, a, b)
    print(name, rec['decision'], expected, rec['credits'])
```

Each raw wire has 2,048 rows and a signed query of (15,1). shapes.json
lists its SHA-256. The expected answer is never supplied to the reader.
Use shapes() for integer rows. The 30 wires comprise five families times
orders 31, 32 and 33 times both perturbation signs. The one-column cases
at orders 31 and 32 overlap the legacy controls.

- **one** uses the original 900-score construction, with order 33 added.
- **four** replicates that lane with alternating signs.
- **cancel** adds three sparse columns, each nonzero at two sites which
  coincide under the query. J=901 and P=900.
- **thin** uses J=P=1,024 with three genuinely nonzero sparse columns.
- **distinct** uses J=P=1,024 and four different dense columns.

The two larger families use one site per score from −512 to 511. Their
common base was tuned by a greedy combination of shifted products of
finite differences around 10/9 of the least positive subnormal. All
integer coefficients needed to reconstruct the wires are frozen in
shapes.py. The signed perturbations change which side is feasible.

exact.py bounds each exponential by its degree-96 Taylor sum with an
absolute remainder below 1/96! for these scores. Multiplication by
96!·512^96 makes the calculation integral. It encloses the signed
numerators in units of 2^−133, accounting for the value scale 1/128.
Each coordinate has a unique nearest value in {−1,0,1} in those units.
The script compares the exact squared target norm with 100 times squared
distance to the nearest vector and bounds the difference in Q180 units.
A negative difference rules out every vector. Signed zero is preserved.
This proof uses no stored approximation from the reader.

The frozen reader gives 7 YES, 7 IMPOSSIBLE and 16 numerical HOLDs.
All 14 decisions match the oracle. Eight pairs share an F105 center but
have opposite exact answers. Their complete sums differ. The pairs occur
in all four multi-column families at orders 32 and 33. The 150 cap
comparisons matched, and the verifier rejected six changes to input,
packet, request, cap, claimed result or receipt. See pressure.json.

## A repair using the existing factor ROM

narrow.py explores two separate replacements for the lone F105 plan.
The six one-column requests on this panel already use F816 and are
outside this diagnostic. All 24 remaining wires use the full original
setup, projection, dispatch and per-lane policy. Each diagnostic runs
once from the packet with its own paid operations. There is no free retry.

| On the 24 low-plan wires | Frozen | Recentered Q243 | Truncated Q252 |
|---|---:|---:|---:|
| Correct YES | 4 | 7 | 12 |
| Correct IMPOSSIBLE | 4 | 8 | 12 |
| HOLD | 16 | 9 | 0 |
| Maximum credits | 21,914 | 23,191 | 23,430 |
| Total online credits | 434,299 | 453,645 | 467,023 |
| Total public bytes read | 86,880 | 86,880 | 145,632 |

The recentered option abstains on eight order-33 cases and on thin_32_minus
where its sign test cannot verify the tiny lanes. Including the unchanged
six F816 calls gives 531,304, 550,650 and 564,028 credits respectively.
Each method uses the same source setup and 69,322-byte public bank. The
Q252 improvement costs more online credits and more table traffic.

Q252 retains the F105 arithmetic scale and the same 15,872-byte packet.
Each accessed medium Q496 factor is shifted right 244 once. Multiply
the factors, then shift right 18. This yields an integer Q486 weight W.
Only a small-output overlap invokes a homogeneous margin test. Both
diagnostics replay at the exact paid amount and stop one credit below.
The 18 prior low-plan controls and four additional calls exercising all
129 factors keep the same verdicts, words and uncertainty flags. These
22 controls cost 428,031 instead of 399,302 credits. The largest of the
extra calls used 23,446 credits and 9,155 public bytes. See edges.json.
This remains a research option with extra work on ordinary inputs.

### Weight enclosures

Both sets of 129 factor floors are checked against independent degree-192
Taylor intervals with |x| ≤ 4 and error at most 55·4^193/193!. For Q252,
let a,b be the two nonnegative truncated factors in real units, with b
the residue factor. Then 1 ≤ b < 1.14. Write Q=2^486. The true weight
in Q units is T. Since a ≤ ab < (W+1)/Q,

    0 ≤ T−W < 1 + Q·2^−252 (a+b+2^−252)
              < 2^−252 (W+2Q).

This also gives relative error below 112·2^−252 on [−4,4], within
the old F105 error allowance. For D the retained denominator and 2,048
tokens, a total denominator error bound is B=floor(D/2^252)+2^246+1.
The absolute signed numerator error is at most A=2^133 B after scaling
by 2^126 because every raw integer value has magnitude at most 128.

For the Q243 diagnostic, require every score ≤ 511. Here a ≤ 2.5 and
1 ≤ b < 1.14. Normalize all true weights by the same positive factor
1+5/(8·2^243), which preserves the answer. In units of 2^243 the
centered residual before dividing by that factor is between −5ab/8
and a+b+2^−243−5ab/8. Both magnitudes are below 2. Thus B=2^255
suffices. The nine remaining abstentions are preserved.

### Margin test

Write U for a signed retained lane scaled by 2^126. The nearest integer
candidate k is checked to have |k| ≤ 16 and satisfy

    2|U−kD|+2A+33B < D.

This proves unique nearest in the subnormal range. An uncertain sign
for a live zero-sized answer withholds the YES. Define

    L=10kD−9U,  R=11U−10kD
    l=9A+160B,  r=11A+160B.

Then LR=U²−100(U−kD)². Summing the four products gives a signed
score with error bounded by the sum of l|R|+r|L|+lr. A score at least
this bound is feasible. A score strictly below its negative proves
impossibility. Everything else remains HOLD. All costs, trace limits
and actual margins are preserved in narrow.json.

### Width and reserve checks

The Q252 factor widths are at most 258 and 253, so their product needs
no wide tariff. Q486 weights fit 492 bits and the
total absolute value coefficient in a lane is at most 2^18. Products
and sums fit 510 bits. After a small overlap, D < 2^503 and |U| < 16D.
The contact check ensures |L|, |R| < 22D. Their products and four-term
sum fit 1,018 bits. No multiplier exceeds 511 bits.

Let J count occupied sites, P scores, and c the denominator plus live
lanes. reserve.py checks every shape 1 ≤ P ≤ J ≤ 1,024, 2 ≤ c ≤ 5.
It tests 4,097 singleton scores and eight signed mixtures against exact
unsplit coarse products, including negative low-limb sums. The common
prefix is bounded by 7J−5P+204, including 101 witness credits, 4 lane
tests, 57 projection or direct-mode credits, 25 dispatch and 17 class
credits. Costs through the core decision are bounded as follows.

- F105 and F348 take at most (4+3c)P and (9+3c)P plus up to 4
  first-hit tests, 260 or 516 ROM credits and 331 for centers and
  decision. The last allowance covers 4×22 center credits, 10 initial
  tests, 4×36 first checks, 4×21 strict checks and 5 final comparisons.
- F816 takes at most (2+6c)P+4 plus 17 blocks at 34c, 1,368 for
  342 ROM blocks and the reader's 800-credit gate. Even charging wide
  operations throughout gives at most 90 per lane plus 4×70 for the
  margin and 60 remaining tests. A proportionality scan adds at most 20P.
- Q252 takes at most 20P+516+129+4+331+320 after the common prefix.
  The last 320 covers the supplemental margin, at most 65 per lane
  and 60 initial/final credits. The resulting pre-refinement bound is
  7J+15P+1,504 ≤ 24,032. The ordinary risk-based refinement guard
  still applies on non-overlaps.

The maximum computed frozen core bound was 24,381. The guard on
refinement and any final proportionality checks remain separate from
that bound. No claim of universal decision completeness, general
performance improvement, independent certification of all Beam
mathematics or real-model qualification is made.
