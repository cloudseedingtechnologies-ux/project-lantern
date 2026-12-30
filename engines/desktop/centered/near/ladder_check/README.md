# Seven-bin early-exit review

**Keep the original last check and the order-56 backup.** An additional tightened check at 54 preserves every conclusive sign on these inputs. It saves two terms on each of the 81 retries. The resulting Guard procedure never takes more terms than the original Ladder and may require one extra threshold comparison. The proof and exact arithmetic appear in [ARGUMENT.md](ARGUMENT.md). This is a retrospective review of a saved synthetic draw, with separate paired controls. Only the certificate step changes. Real V72 remains HOLD. Archived 407 remains quarantined and #426 stays paused.

## Results

On the 768 saved calls, the frozen proposal agreed with the independent adaptive oracle on all 49,152 words. Every method retained all 600 YES and 168 NO decisions. Of the 581 centered calls, 311 exited under a direct rule and 270 needed the series. The other 187 calls used the wide route. All five archived methods matched every stored route, verdict, degree, threshold count and product total.

| Policy | Terms | Checks | Product slots | Extra exact divmod calls |
|---|---:|---:|---:|---:|
| Full centered | 71,444 | 581 | 507,661 | 0 |
| Defer until direct rules fail | 38,716 | 270 | 274,522 | 0 |
| Ladder at 40 and 56 | 12,096 | 351 | 88,263 | 0 |
| Plain 40 and 54 | 12,520 | 359 | 91,239 | 0 |
| Guard at 40, tighter 54 and 56 | 11,934 | 351 | **87,129** | 0 |
| Shared with Guard thresholds | 11,934 | 351 | **36,504** | 0 |
| Single rescaling | 11,934 | 351 | 12,555 | 11,934 |
| Double rescaling | 11,934 | 351 | 18,792 | 5,967 |

Plain 54 resolved 73 of 81 retries. Guard resolved all 81. The 189 first checks were unchanged. Shared gave identical states, including the clipped value and threshold, at every Guard check.

The 108 paired physical controls gave 54 YES and 54 NO, with 108 strict signs at 40 under Guard and Shared. Ladder and Guard needed 31,644 product slots. Shared needed 13,176. Single and Double each failed exact division on 42 controls, requiring restart. Counting failed attempts, restarts and successes, Single cost 39,948 products and 4,284 divisions, versus 42,246 and 2,158 for Double. Their costs depend strongly on the input family.

**Keep the failures.** Contacts with first nonzero order 55 or 56 use 1,191 slots if a 54 check replaces 56. Guard needs 407 and Ladder 406. The order-64 control reached 168 under both policies with the exact original terminal proof. All three controls include both signs and are mathematical polynomials, without asserting any physical realization. Missing nearest evidence blocks a negative early exit. Exact threshold equality is inconclusive. The checker rejected deliberate order, state, threshold and sign changes.

## Cost interpretation

The archived count charges six strides, six squares, six odd initial multiplications, six updates per order after the first, one state product per term, and one slot per threshold. The total is 7m + 12 + c at order m with c checks. Guard operates on the same states, with shifts and subtractions at 54. Shared charges three products per term, one formation of 6a, one slot per threshold and a repeated 6a at the optional tightening. Single charges one product per attempted step plus 6a and one slot per threshold. Double charges three per two steps plus 6a, one square and threshold slots. Divisions are additional. Restart pays the entire terminal schedule.

On the 270 series calls, Shared used 58.64% fewer product slots than Ladder and 46.24% fewer estimated pairs of 64-bit words in schoolbook products (466,663 versus 868,024). It also used 117,828 additional tracked additions, subtractions and shifts. Its largest shorter multiplier input grew from 69 to 609 magnitude bits. Both reached 1,992 bits at the largest observed result. This is a trade-off.

The instrumented profile counts arithmetic on coefficients, scales, strides, recurrence values and thresholds. A product of p- and q-bit operands contributes ceil(p/64) times ceil(q/64) word pairs, using magnitude bits and zero cost for a zero operand. It includes redundant 6a validation in the Python arithmetic guards and omits scalar indexing, loop bounds, threshold-exponent arithmetic, comparisons, branch, transfer and control costs. The historical product-slot totals remove redundant checks and include a scalar slot for each threshold. No machine-level cycle model follows.

Seven rotating rounds in Cloud CPython 3.12.14 timed the selected sign kernels after an untimed warm-up. For 270 calls, median process CPU time was 18.01 ms for Ladder (17.76 to 22.50), 17.24 ms for Guard (15.25 to 25.50) and 17.12 ms for Shared (15.73 to 23.02). Single ran in 13.01 ms there but used 13.00 ms on the paired controls where Guard used 5.41 ms. The intervals overlap for the main three methods. See timing.json for all observations. Timing excludes generation, the independent reference, the wide and direct calls and the rest of the reader. There is no deployment or throughput claim.

## Replay

Use the complete extracted parent directories at ../desktop/base and ../bank_trials. Python standard library only. This review uses the original 32-byte seed in ../bank_trials/draw.json and the generator bound by the parent manifest. No draw or external service is needed.

```sh
bash replay.sh
```

The key command is `python3 -IBS audit.py`. Compare its stdout byte for byte to receipt.json. The default invocation writes nothing. The optional timing command is `python3 -IBS timing.py`. Run serially on an available CPU. My measurement used Linux x86-64, taskset CPU 4 and nice 18. The final deterministic receipt matched byte for byte under CPython 3.12.14 and 3.13.5 on the Cloud executor. Timings are outside the deterministic replay.

- source.py checks the pinned parent files, original challenge draw, protocol pins and ledger. It regenerates inputs and reconstructs mass, bank, 64-coordinate residual polynomials and saved hash bindings independently. It reuses the parent centered reader and adaptive oracle for the historical decisions. It does not execute the archived prefix implementation.
- audit.py recomputes exact Taylor sums, verifies remainders by cross multiplication, validates the 768 archived paths and performs the 108 matched controls. The parent challenge generator, reader, adaptive oracle, data and assumptions are shared. This is a separate implementation of proof validation within the same project, without external or formal validation.
- ledger.csv binds each saved and matched example to its input and proposed-word digests. The paired input hash uses the original raw row order. The saved input hash uses the trial key of tick and sorted physical rows. Columns give original rule, votes, orders, product charges, fallback and the Guard proof digest. receipt.json includes complete panel and ledger digests.
- contacts.py generates deterministic polynomial controls. widths.py checks arithmetic counts with a separate integer wrapper. The first wrapper trial accidentally counted the reference process after saturation. The final wrapper restores ordinary clipping constants before comparing with the reference.

These results assume valid input banks, correct image and inherited direct rules. No proof trace is interchangeable with another policy unless it is explicitly labeled. The proposed filters need a separately bound transcript, independent receiver, live-storage analysis and native-width implementation review before deployment.
