# Qualification record • counterexamples and limitations

The replay evaluates expected decisions declared in the sources. It writes all expected and actual results before comparing the output tree with the frozen receipts. A discrepancy stops verification and leaves the scratch directory available. The counts below refer to test records. The 60 and 56 numerical outcomes are separate censuses.

| Group | Checks | Expected decisions and evidence |
|---|---:|---|
| Integration and recovery | 82 | src/controls.py and evidence/results/controls.json → integrated |
| Independent arithmetic edge cases | 16 | src/archived.py and controls.json → archived |
| Fallback inventory | 43 | src/lineage.py and controls.json → lineage |
| Timing and paired units | 52 | src/timing.py and controls.json → timing |
| Compatibility | 52 | Each frozen fixture/result.json in the original ZIP and evidence/results/legacy.json |
| Historical phase probes | 3 | src/legacy.py and evidence/results/legacy-timing.json |

## Findings retained from development

1. **Historical false acceptance.** A fabricated v1 output hash, matching witness and replacement pins preserve an apparent qualifying point. The v1.1 compatibility view has no replayable proof for it. Numerical and certificate verdicts stay HOLD. A new profile test changes the return while retaining the old observer pins and detects the conflict. If all external authorities are unreliable a perfectly coherent synthetic history is indistinguishable from its original. That limit remains.
2. **Initial false rejection.** The first budget validation required each term to reach a rounded-up 24-fractional-bit reference ceiling. A valid, tighter dense fallback bound computed on a 48-bit grid failed. The released check squares the proposed nonnegative bound and compares with the exact squared term. The integrated controls reproduce both the strict improvement and its acceptance.
3. **Initial false acceptances.** Direct and finite proofs ignored an impossible [1000,1000] observer interval. The receiver now checks the actual-input interval on both paths. The draft also allowed a finite delta to exceed the signed input range and accepted extraneous consumer fields. Both inputs are rejected now.
4. **Manifest format.** The first strict extraction stopped on Astra’s leading ./ in manifest paths. Removing exactly one optional leading ./ for comparison fixed it. Membership, duplicate and byte checks remain exact. Both source ZIPs are unchanged.
5. **Expected inconclusive results.** Missing evidence, a straddling interval, a loose sufficient gate, an unresolved reference ceiling, a missing zero record, incomplete coverage, repeated session IDs and censored work are each exercised. A valid tighter proof can resolve the reference case independently. The synthetic complete example intentionally holds sustained throughput.
6. **A computation can be faithful and wrong.** In the integrated omission control both active rows are zero. The omitted row is all ones. The producer correctly returns zero under its prescribed FP path, while the full reference is 1/7 in each coordinate. The captured direct proof of failure verifies. Downstream ties are checked separately. Another case gives the correct vector verdict but flips argmax.
7. **Historical timing.** Across 1,000 0-Dense records, v1 permits 0, 250 or 1,550 ms of labelled activity with the same ranking. Producer-only labels are insufficient. A new independently observed synthetic trace rejects the 250 ms vs 0.9 ms discrepancy.

No unexpected decisions remained in the final registered controls. The controls were designed for this finite implementation. Both interpreters ran on the same Cloud environment. Passing them does not establish a general absence of bugs or independently authenticate a historical machine.

