# Refill498 independent cost audit 1.0

This companion covers only the frozen Refill498 reader at SHA-256 `538b87864bfa744ce25587c4b2ad6409c50c9917f7d154f1e7a93c98d0f41ac6`. The [argument](ARGUMENT.md) gives a conservative ceiling of **19,581 of 24,576 credits** even with all earlier failed attempts and a complete final rejection. At most five summary records, one 83-byte constant, zero raw pages and four candidate attempts are needed. All marked lane multipliers use at most 509 magnitude bits and every result fits 1,023 bits. The exact largest grouped suffix is 1,884 bytes, leaving 164 bytes free in its four records.

The storage plan allocates at most 58,904 scratch bytes during construction and 40,468 during a read. These phases reuse the same 65,536 bytes within the 171,665-byte logical allocation. The bound assumes correctly sealed data, the parent structural decoding convention, the corrected arithmetic tariff and the specified finite scalar model with the inclusive 10% criterion. Output completeness for arbitrary requests remains a separate question.

## Recorded evidence

| Natural requests | Requests | YES | Strict exclusion | Unresolved | Used cold stage |
|---|---:|---:|---:|---:|---:|
| [Constructed](constructed.json) | 576 | 546 | 30 | 0 | 0 |
| [Constructed plus saved pairs and reflections](first.json) | 832 | 790 | 42 | 0 | 8 |
| [Maximum suffix and every active mask](coverage.json) | 480 | 360 | 120 | 0 | 0 |

The second row includes all of the first. Each saved pair contains two original synthetic streams. Reflecting the keys supplies four additional streams. At full budget eight natural cold calls split equally between delivery at 18,788 and exclusion at 18,881 credits. Of 832 paid traces, 824 accessed precisely one record and eight accessed five plus the ROM step. All 2,568 selected short budgets produced no delivery, with exactly the expected paid prefix. The [negative controls](negative.json) accept a genuine exclusion and reject nine independent changes, including one that exchanges a wide charge for two additions while preserving the total.

The maximum-suffix checks combine 32 signed queries and 15 nonempty active lane patterns. The 480 physical streams are distinct. Their natural calls all decided on one record. Separately forcing the cold stage gave the same verdict for each, with peak 18,422 credits before its gate and 18,692 including that gate, excluding any prior stage. Observed peak magnitude lengths were 506 bits for a multiplier input, 1,011 for its product and 1,013 for any result. Thirty further forced prefixes appear in the first two ledgers. Forced evaluations do not count as routed traffic.

[bounds.py](bounds.py) uses an independent constant enclosure and direct unsplit arithmetic offline to predict the split reader's centers and opcodes, including value-dependent wide charges. [audit.py](audit.py) also checks actual byte slices, paid operations, gate costs and physical judgments using the existing separate Port32 recount and physical checks. It temporarily instruments the meter inside its own process. The development controls in [coverage.py](coverage.py) use selected finite differences. They test accounting and arithmetic. No generalization estimate, Python heap ceiling, hardware benchmark or real-model qualification is implied.

## Replay

From an initialized project scratch tree with the paths in [inputs.sha256](inputs.sha256), use CPython 3.12 with the standard library. The original run used 3.12.14 on a single Cloud CPU core, nice 19. Choose an authorized idle core for local reproduction. Supply the two pinned compressed inputs in order for the complete replay.

```sh
taskset -c 3 nice -n 19 python3 -IBS near/refill_price/check.py --full \
  work/adApex/streams.xz work/adHigher/streams.xz
```

To reproduce only the constructed suite without those two optional files, run

```sh
taskset -c 3 nice -n 19 python3 -IBS near/refill_price/check.py
```

The wrapper checks [SHA256SUMS](SHA256SUMS), 18 input hashes and exact bytes of each selected ledger in memory. Keep output files outside this directory. Empty logs preserve standard error from the original successful runs. Adding `--full` to the second command also checks all 480 maximum-size examples. The numerical cap and payload certificate alone can be printed anywhere with `python3 -IBS near/refill_price/bounds.py` given that script. Replay after any source change requires a separately identified audit.
