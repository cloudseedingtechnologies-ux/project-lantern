# Lantern • Independent grid reconstruction and Astra reconciliation

The stored BF16 input words regenerate the 1,093-bit proposal with **no reference table or recorded answer read by the generator**. Both regenerated files match byte for byte. A separate comparison checked all 20 fields of all 3,708 Astra history rows. These are synthetic results. Build 4 and Build 5 per-route observations and candidate proofs remain missing.

## Numerical reconstruction

[The generator](recheck/from_inputs.py) reads only the pinned LanternInputs ZIP, member payload/inputs.dat. It derives the winner count, signs, active coordinates, values and gaps directly from BF16 integer products. The five-profile design follows the earlier exploratory tests. This is a second calculation of known outputs. It is not a prospective blind trial.

- With one or two equal maxima, every other gap exceeds 65,535. Every true small weight lies in [0,2⁻¹⁰⁹³]. Choose one integer unit per small center and divide the remaining mass equally among the winners. These intervals enclose the true weights under the checked geometry.
- For a single tail of gap g with 131 co-maxima, set D=2⁹⁶. The first 34 positive terms of 2 atanh(1/3), each rounded down, give the lower ln 2 endpoint. Account for one lost unit per term and use 9/8 of the first omitted term for the tail. Confirm both endpoints give the same k=floor(g/ln 2). Enclose exp(−(g−k ln 2)) with outward integer Taylor bounds of orders 25 and 24. The denominator scaled by D lies strictly between 131D and 131D+1 because k>96. The numerator shift is 1093−k, at most 71 bits here. Python integers and rational arithmetic keep the later complements and charges exact.
- Both bounds must fall within a single unit cell and agree on the nearest positive numerator congruent to 2¹⁰⁹³ modulo 131. A leading tail numerator of Y fixes the winning numerator by exact complement. Radius and budget fields are reconstructed from the interval, then cast with custom nearest-even and upward integer rounding. The extra compatibility marker follows the tested family and is verified against the model in pass 06. It gives no native status.
- Replaying the range reduction at 80 bits leaves the 708+191/256 cell unresolved. The 96-bit run resolves all three. This comparison says nothing about an optimal working precision.
- [Recipes](recheck/regenerated/recipes.bin) contain five 16-byte records in little-endian Python struct layout &lt;BBHQBBBB. Fields are sorted profile ID, m, fractional bits, tail numerator, two unsigned tail endpoint distances and two unsigned winning endpoint distances. The two distances are downward then upward. The larger gives the radius. The [selector file](recheck/regenerated/selectors.bin) contains 618 one-byte IDs in index order. Decode only with the shape names and formula specified in [the report](recheck/regenerated/recipe-report.json). Strictly positive legal numerators, mass and exact re-expansion are checked. Fifteen controls reject truncation, wrong association or a zeroed tail. Never use these short codes to identify native observations or proofs.

The output profile SHA-256 is 6e408f68d202e4e5a5bb85287ba98dda3ba22e85ed108d33c63187297fd76052 and the 618-frame plan SHA-256 is 86e40169a7fa154b7abc02d67b0ec88396279048282ca3a73e91874999e31a03. Both match the separately sealed pass 06 files. The 80 coefficient bytes and 618 selector bytes exclude the algorithm, physical inputs, canonical expanded words, reports, references, proofs and all attestation overhead. This is a storage description only.

## Records and independent checks

The [Astra replay ZIP]([private-source]) was retrieved privately. Its size is 6,359,873 bytes and its SHA-256 is 037b6220a216b2ae74ff0eeef6385cd287200d0f213fb7e4b6654cae8fc21b30. The producer sidecar, Drive metadata and local bytes agreed. All 38 members passed CRC and 37 manifest entries matched. The embedded resume.1 ZIP, sidecar and detached receipt matched our copies. The saved [source subset](recheck/source/) contains eight unchanged inputs plus the complete original inventory for provenance. The replay checks only these eight against the separately pinned inventory. Its other entries refer to Astra's original archive. No Astra code is executed.

The [cross-check](recheck/reconcile.py) reconstructs all 74,160 historical fields from the parent captures, frame layout and rc1 records. It confirms 2,700 actual final-vector digests and keeps 1,008 historical refusals empty. The 324 watch keys, 252 distinct settings, 744 previous attainable OFF misses and 1,164 total attainable misses match as exact sets. All 1,164 prior recovery words match the new normalized proposal in their requested format. The one-maximum records-only study agrees with Astra on the actual 48 underlying frames, their orientation, and the 252/72 split. Different evidence from the exact observer image is described in pass 02.

Astra's later control sheet is a different set of witnesses. Per switch it has 1,374 valid scalar witnesses with 11E ≤ |z| and 480 exclusions. Among 1,374, precisely 1,278 values match the new proposal and the proposal is strictly closer to the target on 96. All those earlier witnesses pass the actual tolerance. This comparison does not infer a native route or proof.

## Two independent format guards

For nonzero magnitude A, one low score gap g and 131 zero-valued winners, let u be the requested format's smallest positive step. The target in units of u is x=(A/u) exp(−g)/(131+exp(−g)). Zero fails. An extra nonzero coordinate cannot reduce the error. Any legal answer has an integer on the active axis, so an interval [9L/10,11U/10] containing no positive integer proves exclusion. A surviving integer alone establishes no success.

Astra's adjacent 15-bit bounds for ln 2 and first-order inequality reproduce [the saved decisions](recheck/expected/exclusion-keys.csv). With the same method, adjacent dyadic brackets from 1 to 14 bits fail to exclude the last 12 FP64 cases. Our second proof uses 192/277 < ln 2 < 61/88, verified with five terms and the same geometric remainder argument. If a ≤ r = g−k ln 2 ≤ b for k=floor(88g/61), then

    max(0,(2−b)/(2+b)) ≤ exp(−r) ≤ 1/(1+a).

The lower inequality follows because (2+b)exp(−b)−(2−b) starts at zero and has derivative 1−(1+b)exp(−b) ≥ 0. Use 132 and 131 as denominator bounds respectively. At g=712, A=2⁻³⁸ and binary64, k=1027, a=9/88 and b=40/277. Our band [16448/5445,247808/63535] lies strictly between 3 and 4. Both methods exclude 48 FP64, 216 FP32 and 216 BF16 tail settings per switch and leave 168 FP64 cases for further checking. No false exclusion was found on the 648 nonzero-tail settings per switch.

## Reproduce

Use [resume.1]([private-source]) extracted as OLD, [pass 02]([private-source]) checks/centers-b as CENTERS and [pass 06]([private-source]) normalized/nearest as NEAREST. All inputs are in the combined milestone.

```sh
set -eu
umask 077
work="$(mktemp -d)"
python3 -IBS recheck/from_inputs.py "$OLD" "$work/raw"
cmp "$work/raw/profiles-1093.json" "$NEAREST/profiles-1093.json"
cmp "$work/raw/proposal-1093.jsonl" "$NEAREST/proposal-1093.jsonl"
python3 -IBS recheck/reconcile.py "$OLD" "$CENTERS" "$work/raw" "$work/join"
diff -rq recheck/regenerated "$work/raw"
diff -rq recheck/expected "$work/join"
```

Python 3.12.14 and 3.13.5 produced identical results in the Cloud CPU workspace. Early parser checks failed on a refusal marker, an absent maxima count for the separate fast helper, and a string-typed exponent in a JSON report. The released checks handle those cases explicitly and preserve all earlier inputs. The receiver, original research and existing shared files remain unchanged. No runtime custody or throughput claim. Real V72 HOLD. #426 paused. Archived 407 quarantined.
