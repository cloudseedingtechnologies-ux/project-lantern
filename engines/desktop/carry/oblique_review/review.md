# Independent oblique reader audit

`audit.verify(t,tree,buf,q,event)` replays a complete query from the supplied bytes. It requires a correctly sealed packet, truthful zero flags and a certified ROM. The audit decodes the header, detail lists and variable-width moments, recomputes polynomial and factored boxes and verifies the proposed words, gate, costs by operation, logical traffic and termination. The independent grid search and 32-corner checker in `plane_math/audit.py` supply the BF16 gate. Width telemetry must match unless both fields are zero in timing mode. This is a numerical replay. Raw binding and Laurent identity are separate checks.

## Full-budget upper bounds

Each method sees one 512-byte record first. Its direction lookup, shift and bit test cost six. The positive zero path completes at 49 credits. On a nonzero query pay one comparison for direct mode or two for the other routes. The following costs use the v2.2 numerical tariff, including both wide-product and wide-shift premiums for exponential evaluation.

| Work | Credits |
|---|---:|
| Split exponential at ax+by | 23 |
| n packed entries with c columns | (23+3c)n+6c |
| Powers, both axes through degree 22 | 91 |
| Four-corner interval product | ≤44 |
| One additional Laurent factor | ≤70 |
| Final numerator clip, without or with factor | 13 or ≤189 |
| Each intersection after the first stage | 10 |
| Rectangle decision | ≤429 |
| Negative test | ≤249 |

At degree d, put F=(d+1)(d+2)/2, let c count the columns and k the nonzero budgets. The polynomial pass costs

    4(d+4) + (d+1) + (11+4c)F + 3c + 4k.

The second term charges each loop bound i+1. A split packet has c=1 and up to 128 separate four-coordinate points. A dense packet has c=5. Every increment pays again for all lower orders. The powers and the at most 18 factors are computed once. The final receiver inequality costs at most 37 basic credits per coordinate, 10 to lift the word and seven two-credit wide supplements, plus five shared credits. All possible early misses and negative tests are included.

| Reader | Direct | Split | Dense | Maximum |
|---|---:|---:|---:|---:|
| Moment | — | — | 9,508 | 9,508 |
| Factor | — | — | 10,944 | 10,944 |
| Sparse | 5,579 | 9,568 | 9,508 | 9,568 |
| Blend | 5,579 | 11,004 | 10,944 | 11,004 |
| Steps | 5,579 | 13,430 | 16,402 | 16,402 |
| Ladder | 5,579 | 15,218 | 18,190 | 18,190 |

These conservative bounds need not be attained. Largest packet lengths are 1,872 direct, 2,540 split and 7,532 dense, with at most 15 reads. The full three-stage ROM traffic bound is 1+88(128+18)+44(14+18+26)+3(66+120+276)=16,787 bytes. The reader makes at most three positive gate attempts and uses no raw rows.

## Why the negative test is sound

Let d be the sum of the two denominator endpoints and t their difference. Write A=(lo+hi)·2^126 in one numerator coordinate, Z for any BF16 word lifted to units of 2^−133, and P=|A−dZ|. The nearest clipped proposal gives the minimum p of P over unit-range BF16 words. Clipping to the unit cube cannot hurt a physical target. For a candidate at any box point, its absolute doubled residual is at least

    P − (hi−lo)·2^126 − t |Z|
    ≥ P(1−t/d) − (hi−lo)·2^126 − t |A|/d.

The mass lower endpoint is positive, so d>t and replacing P by p preserves this lower bound. The audit computes its floor as a single quotient. The receiver instead subtracts the ceiling of the loss. Clamping to zero and applying the original squared vector inequality gives a strict impossibility certificate. A failed exclusion leaves a HOLD.

Every reported IMPOSSIBLE must also pass a second check. Relax the common denominator to one independent denominator per coordinate and minimize each coordinate distance to the entire BF16 lattice. After reflection to a positive interval, the lattice neighbors on either side of lo·2^126/D_high suffice, and a zero-crossing interval has distance zero. The sum of squared minima times 100 must exceed the sum of squared maximum absolute numerators in those units.

## Widths and positive mass

The 48 ROM panels are checked for coefficient magnitude, field size and accumulated error. Each reconstructed moment at order r is bounded by L·128^r, with L equal to 2,048 or 262,144. The extrema are exact multiples of the quantization unit. The binomial theorem then bounds the sum of product magnitudes by L∑|cᵣ|(128h)^r for query norm h. Including radii, the largest computed bound needs 368 magnitude bits. The largest field needs 63 bits, so nine bytes suffice even at a seven-bit offset.

Write Q=2^344. A radius below 32Q alone would leave the lower mass questionable because the true mass can sit at the upper endpoint. The actual maximum mass radius across all degrees and norms is below 0.407Q. Thus twice the radius is below Q and all box masses lie between (2048/55−1)Q and B=(2048·55+1)Q. The same envelope covers direct lists. Clipping or the direct absolute-sum bound keeps every numerator endpoint within 128B.

Each Laurent factor has logit magnitude at most 1,024, since the directional step has coordinates of magnitude at most 64. Its outward absolute value is below 8. Outward products stay within 8^18 Q by induction. Dot products, split products, factor multiplication and pre-clipping products therefore fit the result limit. Using the mass and numerator bounds above yields at most 502 magnitude bits for multiplication inputs and 1,005 for all results. In the negative step the loss numerator can be wide, while the ratio t/d is below one. Its ceiling fits a narrow input. Both the negation and division of a wide numerator are charged.

## Controlled replay

The harness supplies only independent row grouping, public numerical constants and pinned v2.2 arithmetic to the reader. It imports no experiment data. The 18-factor controls use (1−z)^18(1+z)(1+⋯+z^(n−2)) to leave n=128 or 129 quotient keys while staying below the row limit. Synthetic padding ticks from −72 through −51 were probed to exercise second-stage exits. The final fixtures retain −72, −70 and −67 as explicit controls. They are branch tests, with no held-out interpretation.

26 controls × 6 methods × 8 queries gave 1,248 full events and 1,300 completed gates. All verified. The 65 exclusions passed the second lattice-distance proof. Both dense and split routes terminated at each of the three available stages. The maximum observed bill was 17,743. Maximum observed input and result widths were 498 and 997 bits. The checks rejected 180 altered events and passed 12 timing-mode replays.

For 46 events, instrumentation first recorded operation order and gate starts and checked that the event remained unchanged. The unmodified reader was then run at the exact successful or terminal budget and at 774 smaller budgets. Every smaller budget held without delivery or negative certificate and matched the expected operation prefix, denied operation, charged categories, ROM bytes, attempted gates and completed trace. The prefix check uses observed operation order. The independent full-budget calculation checks the category totals.

Run from the project root on one Linux CPU worker. The original run used CPython 3.12.14 pinned to CPU 2. The pilot files precede the added early-exit controls.

```sh
umask 077
export TMPDIR="$PWD/oblique_review"
python3 -IBS oblique_review/checks.py > "$TMPDIR/replay.json"
cmp oblique_review/results.json "$TMPDIR/replay.json"
```
