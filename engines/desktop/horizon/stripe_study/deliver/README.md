# Stripe 1.0 • post-draw contact study

A standalone source-only extension to frozen Shore and Ripple, tested on
the **15 small-axis streams** of the already unsealed Summit draw. The
other nine streams are outside this study. The 186 calls are shared
between the readers. Do not add their results as independent samples.
The two bank implementations produced identical relation packets.

## What changed

| On the same 186 calls | Shore | Ripple |
|---|---:|---:|
| Delivered answers | 117 | 117 |
| Independently proved impossible | 69 | 69 |
| Nearest signed BF16 vectors certified before | 94 | 95 |
| Nearest signed BF16 vectors certified after | 117 | 117 |
| Newly resolved calls | 23 | 22 |
| Newly resolved lanes | 54 | 52 |
| Calls with changed signed words | 16 | 17 |
| Signed zeros corrected | 23 | 26 |
| Magnitudes changed | 0 | 0 |
| Extra online credits, total | 575 | 552 |
| Extra online credits, maximum | 30 | 30 |
| Total query credits after | 2,536,878 | 2,602,520 |
| Extra preparation credits, total | 747,072 | 749,894 |
| Extra preparation credits, maximum | 145,733 | 146,473 |
| Maximum prior plus new relation fee | 306,745 | 308,389 |
| Maximum online credits | 21,623 | 21,968 |
| Extra source bytes scanned in preparation | 124,928 | 124,928 |
| Extra public bytes read in preparation | 369,165 | 146,066 |

The original source setup cost was 1,180,853 credits per reader over
these streams. Startup and bank sizes are inherited unchanged. Query
packet visits and public table reads are unchanged on this panel.
The added work improves signed rounding certification. All original
feasibility decisions stand. Real V72 remains outside scope.

The repairs occurred on sky18 and sky19. The largest new relation was
27 bytes. Including prior direction records, the peak was 57 of 96
bytes. The largest occupied prefix grew to 7,606 of 7,680 bytes. Every
packet remains 15,872 bytes long.

See PROOF.md for the integer bounds, wire format and rounding rule.
See MEMORY.md for scratch sizing and the measured Python allocations.

## Replay

Use the enclosing release tree. Check its manifest first. From its root

```sh
(cd stripe_study/deliver && sha256sum -c SHA256SUMS)
taskset -c 1 nice -n 19 python3 -IBS stripe_study/deliver/verify.py
```

Choose a free authorized CPU if core 1 is reserved. The code requires
only the standard library, the frozen release sources and work/fsky,
work/qsky, work/rvsky. The three receipts and their input files are
checked by digest. No generator or source label is used to predict
the answer. The source eligibility metadata is rechecked against
each selected physical wire.

CPython 3.12.14 generated the original receipts in Codex Cloud on
Linux x86-64. A fresh process for each script under CPython 3.13.5
regenerated all nine deterministic receipts byte-for-byte. REPLAY.txt
lists the output hashes. The two optional allocation measurements are
runtime-dependent and are excluded from that comparison.

## Integration interface

```python
import sys
sys.path.insert(0, 'stripe_study/deliver')
import stripe

# A valid compact Shore or Ripple source with its smaller axis <= 8.
engine = 'Shore'
plan = stripe.make(raw, H, engine)
pin = stripe.receipt(plan)
record = stripe.response(plan, a, b)
proof = stripe.verify(raw, H, plan.state.packet, pin, a, b, 24576, record, engine)
```

For a prepared object from the matching frozen constructor, use
`plan, bill = stripe.prepare(obj, engine)`. Its trusted call is
`stripe.ask(plan, a, b, cap=24576, rapid=False)`.
For a joint prior-plus-new 1,400,000-credit limit, use the explicitly
budgeted lower-level call

```python
seal, bill = stripe.c.make_relation(old_seal, engine, 1_400_000 - prior_relation_fee)
```

The standalone adapter caps the additional proof. The joint-budget
check is separate. Both yielded identical packets for every selected
stream. In a joint scheduler, carry the returned fee and byte counters
even after a setup limit. Rebuild and compare the corresponding packet
before accepting externally supplied records.

## Independent controls and costs

- **stripe_oracle.json** uses direct integer projection and rational
  exponential intervals on raw rows. It checks nearest signed words,
  exact zeros, ties and the inclusive squared 10% gate.
- **certify.json** checks 3,658 individual legal-tick signs per reader,
  including 930 midpoint relations and four exact identities. Zero
  relation disagreements were observed. All original site bytes and
  old claims survived. The proof scope is 62 integer directions per
  participating lane, after a possible axis swap.
- **online.json** includes per-call output, claims, fee, cap cuts and a
  digest of the complete record. There were 627 Shore and 624 Ripple
  cutoff checks. Ordinary and accelerated public records matched.
- **duplex.json** adds 12 synthetic controls after inspecting this draw.
  A split along a direction perpendicular to the query changes physical
  support without changing its projected sums. Four variants set one
  lane to an exact tie. Both readers resolved six prior incomplete
  calls, changing nine nonzero magnitudes on Shore and eight on Ripple.
  All 12 agree with independent truth. The largest extra fee was 113.
- **contact_grid.json** checks all 2,560 signed normal midpoint anchors
  across 53,760 side, tie and matched-center combinations for F105,
  F348 and F816. The comparison derives the adjacent words directly
  from the BF16 exponent and significand. This isolates the rounding
  kernel from the upstream stage.
- **controls.json** tests occupied relation capacity, interrupted
  preparation, setup cutoffs, preservation of fixed lanes, mismatched
  bindings, unknown symbols, unsupported directions and mismatched
  anchors. It also checks every one of 114 cap levels for one
  nontrivial correction per reader.
- **triage.json** is a separate source-only scheduling estimate after
  the draw. A one-credit comparison skips setup when the worst shape
  already offers high precision. For Shore, 34J+5,790 fits at J ≤ 552.
  For Ripple, 36J+13,015 fits at J ≤ 321 and the block probe runs.
  Applying these skips on this panel preserves all observed decisions
  and signed words while reducing added setup to 388,342 and 466,682
  credits respectively. High precision can still have a contact.
  These skips could lose proof coverage on different wires. The main
  adapter retains the broader eligibility rule.

## Limits and next check

The reader design followed inspection of these cases. No blind claim,
model result or hardware speedup follows. The relation covers only
the chosen anchor on each participating lane and directions with
one oriented component equal to ±1. A valid but different contact,
overflowing payload, inconclusive sign, spent setup allowance or
late query can leave uncertainty in place. Existing exclusions and
refusals cannot be promoted by a stripe record.

For the next trial, freeze the source-screening rule alongside the
reader and compare full setup, screening, and the single-cache variant
on untouched small-axis inputs with both transpositions, several
nonzero normal contacts and adversarial near-identities.
