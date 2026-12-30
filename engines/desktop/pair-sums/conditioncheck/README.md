# Independent test of the conditional record

The [earlier frozen dictionary](../limits/README.md) withheld 12 of its 36 reserved cases. The different [conditional proposal](../condition/README.md) reuses the already paid-for coordinate bins. Its retrospective 36/36 includes those 12. Here the question is what happens next, under the same 64-byte inclusive budget. This study was run separately from the implementation of the new encoder. The cases are from a related mathematical construction.

We fixed the rule and [generator](panel.py) before this check. See the [decision record](PLAN.md) and [pins](PANEL.sha256). Each of 36 new streams has 1, 2, 4 or 8 signed patterns and 1 to 64 occupied output coordinates per pattern. Binomial multiplicities cancel every major polynomial through degree six. We tested three nontrivial queries plus one exact-zero control per stream and repeated each under a second order. Do not count those repetitions again.

| Outcome | Earlier key dictionary | Conditional option | Uncapped full data |
|---|---:|---:|---:|
| Strictly wrong originals, out of 108 | 108 | 108 | 108 |
| Replacements verified to 0.5% | 36 | 102 | 108 |
| Withheld | 72 | 6 | 0 |
| Exact-zero controls retained | 36 | 36 | 36 |

The conditional result gained 66 and lost zero. The worst replacement upper endpoint was 0.2374191673445%. The 8-pattern streams at width 56 and 64 needed 68 and 66 bytes under the available encodings. Each accounted for three withheld results. The budget is a research choice. This does not prove that six cases require more than 64 bytes under different encodings. The sizes are additional to the full underlying state. On the 168 main benchmark presentations the new conditional representation would require 271 to 8,549 bytes. Zero passed the optional cap. The primary decisions never required this record there.

The checks independently group raw rows, verify the physical values where encoded, reject a changed packet, test state, witness and word identity after shuffling, then write the decisions before dense scoring. The independent Walsh-coordinate referee verifies the original and delivered words. A separate direct Taylor calculation supplies an uncapped rounded comparator. All 144 order pairs matched. The [decision file](run/decisions.json) contains both original and new choices. See [per-query evidence](run/details.json) and [summary](run/summary.json).

To recheck from the release directory, run `python3 -IBS conditioncheck/test.py`. The replay uses the standard library and passes with CPython 3.12.14 and 3.13.5. For a fresh proposal use `python3 -IB conditioncheck/test.py --propose /path/to/new-private-run` with NumPy and SciPy. All sample inputs are synthetic and generated locally. The test reads no GPU state and requires no network access.
