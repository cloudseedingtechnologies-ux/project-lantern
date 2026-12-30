# Auditing a delivered vector

Start in the release root with `python3 -IBS lantern.py demo`. This uses [a real synthetic input](input.json) and its [verified integer transcript](proof.json). The three queries retain one original, replace two strict misses and withhold none. [The controls](control_receipt.json) reject 23 malformed inputs or altered results. Changing one of 64 coordinates, pairing a proof with a different query and inventing a bound are included. Reordering the raw records is legal on a new input identity. The computed state, witnesses and all 64 words then agree.

## Contract for a new synthetic input

Supply canonical integer fields in JSON, with the same shapes as `input.json`. Unrecognized fields, duplicate keys, nonfinite numbers, nonintegral coordinates and booleans where integers are expected fail. Each query has its own position in the array. A key match alone is insufficient to establish that the source or result is correct.

| Object | Fields | Accepted values |
|---|---|---|
| Top level | `rows` and `queries` | 1 to 512 physical rows, at least one query |
| Row | `a` | Three integers of magnitude at most 8 |
| Row | `b` | 61 integers with sum of absolute values at most 4 |
| Row | `v` | 64 integers in [−16, 16] |
| Row | `mass` | Positive integer, total at most 1,024 |
| Query | `T` and `gain` | T in {1,2} and gain in {0,1,2,4,8,16} |
| Query | `u` and `d` | Three integers with one-norm at most 4T, and 61 integers of magnitude at most 4 |

The score is `(8 dot(a,u) + gain dot(b,d))/256`. Divide the output by 16 as in [METHOD](../METHOD.md). The original is the reconstructed D64 answer. A result string has 256 hex digits, four per BF16 word, in coordinate order. Compare all 64, including zeros. A HOLD has no returned words. The original historical word string remains available even on HOLD.

```sh
umask 077
scratch=$(mktemp -d)
python3 -IB lantern.py propose integration/input.json "$scratch/proof.json"
python3 -IBS lantern.py check integration/input.json "$scratch/proof.json"
```

New proposal generation requires an existing Python environment with NumPy and SciPy. Replay needs only the standard library. A successful process verifies the supplied transcript. Count its withheld results separately. Never replace missing evidence with an unverified value. For the older optional dictionary and the new bounded research search use the separate programs `rescue.py` and `compact128.py` with their own proof formats.

## How the combined rule works

The receiver canonicalizes the records by value, key and mass. Qualifying complete pair partitions may store a signed pair sum and four-bit representatives. Otherwise it uses the ordinary three-bit representation. A qualifying unequal-mass partition with a mismatch uses the projected rule. A single covariance uses directional checks and multiple covariance blocks use the original ladder. It chooses the route during preparation. Prior outcomes and dense truth cannot choose the route. Search proposes integer coefficients. The integer verifier recomputes the state, all tests, rounding and evidence. It can verify a proof without reproducing the floating search.

Only read a trusted copy of the input. Recreating the bank from the supplied rows is part of verifying the proof and can be expensive. The separately studied claim about avoiding raw value reads applies **after** preparation, with the complete sealed bank, pairing summary and coded table available. The state can retain enough information for the entire target. See the [rank check](../rankcheck/README.md).

## Follow one case

1. Open [cases.csv](score/cases.csv) and select the numerical identity and its `input_id`. The six fields are order or batch, stream, physical row count, draw, T and gain.
2. Match the same full key and `id` in [the output stream](run/decisions.jsonl.gz). Look up the first three fields in [the sealed states](run/states.jsonl). Check both `old_hex` and `hex` and the stream seal.
3. Connect the proof by its first element, the same identifier, in [the traces](run/traces.jsonl.gz). The multi-block arm omits a trace when no search rung was needed. All other arms carry one, even with empty support.
4. Compare both vectors against the raw reader in [per-order scores](score/rows.jsonl.gz). Endpoints in ppq are fractions times $10^{15}$. Divide by $10^{13}$ for percentages. A missing relative interval at an exact zero is intentional. Keep the exact verdict.
5. [The summary](score/summary.json) separates record, case and numerical input counts. The effective identifier combines the sorted physical rows with masses and the vector (u, gain times d). On these families T is determined by u. Distinct here refers to this input equivalence, not independent random samples.

Use `python3 -IBS replay.py --portfolio` to rebuild the full integrated result and compare evidence and scores. The lock covers uncompressed streams. For a complete new fit run `python3 -IB integration/assemble.py sources "$scratch/refit" --propose` with a new output directory. Deterministic equality of new floating fits is only established on the tested versions. Paths printed in historical checkpoints describe this Cloud run.
