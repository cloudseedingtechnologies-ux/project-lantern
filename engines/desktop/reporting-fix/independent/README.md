# Independent verdicts for the archived 3,708 requests

From this directory, set ZIP to the private Lantern-Desktop-Exact-Referee.1.zip. Check the independently supplied SHA-256 `6b13df177aa3444c7db0b6f6aa674562982a08ae9f4fabb64dd581ee2edd5a34` before use. NEW must name an absent directory under an existing private scratch directory.

```sh
set -eu
umask 077
python3 -IBS oracle.py "$ZIP" "$NEW"
cmp expected/oracle.jsonl "$NEW/oracle.jsonl"
cmp expected/summary.json "$NEW/summary.json"
```

This standalone CPU calculation uses Python standard libraries. No candidate or archived code runs. The reported totals were known beforehand. The oracle imports no other project implementation and reads no prior grades as inputs. Manifest checks hash all data, including irrelevant files. The comparison against earlier grades took place after generating the ledger.

- Each of 618 input frames, its expanded query, eight length-prefixed packets and every offset agree byte for byte with the separate archived input package. The script processes three requested formats and two fallback states per index in capture order. SHA-256 of a raw line includes its terminating LF. The output digest covers all 64 little-endian binary64 words, including signed zeros. A refusal has no output digest.
- Each BF16 word widens exactly. Dot products and coordinate bounds use rational arithmetic. For a nonnegative gap g below 1,400 set x = g/4096. Sum exp(x) through degree 36. The positive omitted tail is at most term 37 divided by (1−x/38), since all subsequent ratios are at most x/38. Round outward at scale 2¹⁹², square outward twelve times and reciprocate. Larger gaps use [0, 2⁻¹⁴⁰⁰] since e > 2. The weighted numerator and positive denominator are enclosed separately. The four endpoint ratios bound each true target coordinate.
- Bound the squared error and target norms on those intervals. Pass only for 100 times the upper error square at most the lower target square. Fail only if 100 times the lower error square exceeds the upper target square. An unresolved interval stops the run. Zero receives no absolute-error allowance.
- The legacy model uses sequential nearest-even binary64 arithmetic with gradual underflow. Correctly rounded exponentials are certified by strict containment in a single binary64 rounding cell. It reproduces the reporting expressions at V72.3 source lines 1802–1829 and 2088–2091. This compares historical answers with a later scoring model. It cannot establish native deliveries, compiler arithmetic, proof coverage or actual V72.3 performance.

CPython 3.12.14 and 3.13.5 on Codex Cloud yielded byte-identical ledgers. All 3,708 identities and judgments subsequently matched the earlier record. There are 1,584 accurate deliveries, 1,116 wrong deliveries and 1,008 refusals. The model missed 864 erroneous zero returns, 144 per format and switch combination. A nonzero serial reference squared to zero on 720 and the reference itself was zero on 144. Each affected true target excludes zero, proving relative error one. Concatenating the raw 32-byte line digests of the missed rows in physical order gives SHA-256 `4a98fcf5a0e414e2011b67faa83ce6aec541700e303ceb392915e5930c77e01b`.
