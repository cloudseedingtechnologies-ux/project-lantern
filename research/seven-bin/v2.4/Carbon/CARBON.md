# Carbon 142.1r3 • independent audit and new certificates

**All 2,000 nominal vectors certify at exactly 1/10** under the supplied eight-bucket model. Carbon M5 certified 1,608 using a choice of two vectors. The new integer bound closes all 392 declines using the original nominal vectors. On 159 prior successes the new test chooses the nominal vector instead of the alternate. The original M5 successes also passed their independent numerical checks.

**Source review found a separate carry error** in header 439. An exact source model predicts a false certificate with about 25% error on a new two-bucket example. No stored trial or boundary acceptance failed the independent accuracy check. Keep Real V72 **HOLD**, 407 quarantined and #426 paused. No native execution or production changes.

## Coverage

| Eight-bucket certificate on nominal vectors | Newly certified | Total |
|---|---:|---:|
| Correlated quadratic bound with absolute coefficients | 856 | 856 |
| Signed triangle packing | 1,142 | 1,998 |
| Condition one sign on trial 310 | 1 | 1,999 |
| Condition two signs on trial 1479 | 1 | 2,000 |

The method uses the eight original bucket directions and preserves dependence between numerator and denominator shifts. It is a polynomial sufficient test. Carbon’s independent exhaustive oracle already reported all 2,000 nominal vectors mathematically valid. The gain is in the method of certification. There is no inference speed measurement.

| Separate 512-case boundary batch | Count |
|---|---:|
| Prior M5 confirmations | 95 |
| Newly certified on the archived proposal | 27 |
| Newly certified on a different vector | 7 |
| **Certified total** | **129** |
| Impossible on a single allowed numerator ball | 347 |
| Impossible by an exact mixture of allowed targets | 35 |
| Nonpositive denominator allowed | 1 |

The 129 include 38 FP64, 45 FP32 and 46 BF16 cases. The seven new vectors are at zero-based indices 35, 179, 263, 273, 295, 492 and 503. The mixture proofs rule out **any single real vector** satisfying all targets in each of those 35 uncertainty sets. They concern that full uncertainty model. No claim is made that all such targets can occur in an actual attention head.

## Evidence

- The pinned ZIP contains 11 files and all 10 manifest hashes verified. The checker reproduced all 1,147,268 previously counted corners and separately checked 7,680 corners for reconstructed M3b candidates and 13,952 for the additional 34 boundary proposals. Case 12 with 64 buckets was proved directly.
- All 21 trial set intersections checked. The separate batch has losses between some intermediate tiers. See `evidence/receipt.json` and [source notes](SOURCE_NOTES.md) for missing candidate identities and method substitutions.
- See [the proof](PROOF.md) for exact guards and costs. The discovery process used these same datasets. This is a retrospective result, not held-out validation. The small random stress set gave 275 certificates with no false positives, 2,725 invalid proposals, plus eight exact edge controls.
- Machine-readable records are in `evidence/ablation.csv` and `evidence/boundary.jsonl`. Every row carries a hash of its original record. The last file contains the actual new vectors and all negative witnesses.

## Replay

Use a fresh directory beside these scripts and the owner's pinned ZIP. CPython 3.12.16 was used. Only the standard library is required.

```bash
set -eu
umask 077
python3 -IBS intake.py /path/to/carbon.zip src
python3 -IBS verify.py src evidence > recheck.json
cmp recheck.json evidence/readback.json
python3 -IBS carry.py src > carry.json
cmp carry.json evidence/carry.json
python3 -IBS variance.py src > variance.json
cmp variance.json evidence/variance.json
```

To repeat the search and full enumeration, run the following. Search uses binary64 proposal arithmetic, so the saved exact witnesses are the portable reference.

```bash
python3 -IBS audit.py src regenerated
for name in ablation.csv boundary.jsonl receipt.json modeled_only_M3b.json
do
    cmp "regenerated/$name" "evidence/$name"
done
```

ZIP SHA-256 is `d53b3933ee9448319974df8ed5890d2d33c6c80824113875b61a4dc5443c93ff`.
