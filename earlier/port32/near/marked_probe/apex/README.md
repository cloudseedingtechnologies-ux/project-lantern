# Late precision stress cases

These two additional deterministic inputs were selected retrospectively from the wider finite search in higher/search4.py. The search did not reach its target of 2^-350. These controls preserve the strongest observed gap of each sign in that run. Their purpose is to challenge a separate revision with the input file digest fixed before opening the controls. They are related synthetic examples, not a fresh distribution. Neither replaces the earlier higher pair.

The same four-lane scalar model and exact 10% apply. At q=1 each input has unique nearest numerical output (0001,0000,0000,0000). Write M for the squared accuracy slack in minimum BF16 units, as in ../README.md. Closed integer intervals bound the true values without a floating-point sign test.

| Input | 2^360 M | Oracle | First decisive ideal floor cell | First decisive radius-two diagnostic |
|---|---|---|---:|---:|
| input0.raw | [-13674308,-13674307] | IMPOSSIBLE | 340 | 341 |
| input1.raw | [64330717,64330718] | YES | 337 | 340 |

The nine frozen readers all withhold at q=1 on both streams. The remaining 31 queries have 30 deliveries and one strict exclusion per method per stream. Their full packets are distinct. The first decisive precision counts refer to the ideal target floor, as defined in ../higher/README.md. The actual deployed raw algorithms and their arithmetic constraints remain separate.

The following commands check direct raw arithmetic, cell geometry and the original comparative replay respectively. These files use only the standard library. The last one also needs the extracted parent package.

    python3 -IBS check.py | cmp - direct.json
    python3 -IBS cells.py | cmp - cells.json
    python3 -IBS judge.py | cmp - results.json

The complete frozen generator is family.py, SHA-256 14c173d1e2f36d1abc2a79059a0c4ed4cca4d9d355369de009eb3ef1f4a637ee, with the sole data dependency ../candidate.json. The source uses the same first three integer columns as the higher family and a different fourth column built from short, finite products. These are selected hard numerical controls. No physical performance or universal limit follows.
