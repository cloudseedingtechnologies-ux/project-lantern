# Lantern v2.4 · selective repair

The selection uses the historical status before inspecting replacement accuracy. Every PASS retains the original 128 bytes. Only the 50 MISS keys select new bytes from the degree-at-most-three branch. Four of those answers used degree 2 and 46 used degree 3. The combined set retains the earlier certificate routes on 1,678 rows. Keeping this set separate from a full rerun avoids attributing the newer method’s accuracy to earlier vectors.

| Set | Count | Upper endpoint of worst relative error |
|---|---:|---:|
| Selective merged historical | 1,728 | 9.9239988833359% |
| Historical replacements only | 50 | 1.5787080671835% |
| Entire new degree ladder | 2,304 records | 5.0854531968663% |
| Secondary repairs | 33 pairs | 1.0722431359049% |

Each original and permuted secondary pair has identical old bytes, new bytes, error bounds and selected new degree. The 576 secondary records represent 288 pairs and contribute no rows to the historical merge.

The merge independently checks six-field identities, input-line and BF16 hashes, original request order, prior rejection signs, branch votes and error thresholds. It uses the two supplied numerical verdict streams for the new branches and the earlier dense audit for the historical bytes. It does not regenerate softmax targets. Each ppq is 10⁻¹⁵ relative, so decimal percentages use an integer divisor of 10¹³. The lower and upper endpoints in the CSV are rigorous intervals imported unchanged apart from scale. Each payload is 64 big-endian BF16 words.

Run from the directory holding the script. Use the actual paths to the four evidence directories and a fresh output name. The fourth directory must contain both cubic_verdicts.jsonl and verdicts_v24.jsonl.

```bash
python3 -IBS merge.py ../parent main small independent recheck
cmp tables/summary.json recheck/summary.json
cmp tables/merged.jsonl recheck/merged.jsonl
cmp tables/Lantern_v2_4_Repairs.csv recheck/Lantern_v2_4_Repairs.csv
```
