# Numerical cross-check of Desktop Exact Referee.1

**Verdict.** The V72.3 serial reporting formula, applied counterfactually to archived rc1 outputs, missed **864 of 1,116** wrong answers. I reproduced all 3,708 serial records and checked each raw request hash, fixture number, format, fallback flag, stored-input hash, delivered-vector hash when present, and numerical verdict. All 864 missed answers were zeros with nonzero true targets. Their relative error is exactly one. This review observed **zero native V72.3 calls**. It establishes no count of native V72.3 delivery failures.

[Private source folder](private-source-omitted) · [ZIP](private-source-omitted)

The source archive was 8,989,930 bytes. SHA-256 `6b13df177aa3444c7db0b6f6aa674562982a08ae9f4fabb64dd581ee2edd5a34` matched the supplied pin and sidecar. I checked CRCs, 108 members, 107 manifest entries and the relevant source and replay paths before the Python replay. The original full replay reproduced all 62 files in ten steps under CPython 3.12.16. Its QA matched 63 CLI votes, preserved old files and rejected all three invalid inputs. See desktop_replay.json and desktop_qa.json.

| True rc1 condition | Modeled pass | Modeled fail | No delivery |
|---|---:|---:|---:|
| Accurate | 1,584 | 0 | 0 |
| Wrong | 864 | 252 | 0 |
| Refused | 0 | 0 | 1,008 |

The miss list has 144 input indices and 864 distinct stored-input, output-format and fallback settings. There are 144 misses per setting type. Of these 864, 720 have a nonzero modeled reference whose squared norm disappears, and 144 already have an all-zero modeled reference. Removing the reporting slack changed zero historical votes. Exact reduction of the **rounded reference alone** still misses the latter 144. The ordered SHA-256 of the concatenated binary raw-line digests, retaining the newline on each source line, is `4a98fcf5a0e414e2011b67faa83ce6aec541700e303ceb392915e5930c77e01b`. See missed864.csv and referee_check.json.

## Independent method

check_referee.py imports no supplied code. It opens the pinned ZIP and follows separately pinned nested ZIPs down to the rc1 transcript. It reads the BF16 words and raw return rows directly. Dots use exact integer units of 2⁻²⁶⁶. After centering by the maximum, a nonnegative score gap g needs exp(−g). I bound exp(g) with a direct positive Taylor recurrence on a 4,096-bit fractional grid, rounding every term outward. Once m+1 ≥ 2g, the sum after term m is bounded by term m. Reciprocal endpoints then enclose exp(−g). For g ≥ 4,096, the interval [0, 2⁻⁴⁰⁹⁶] suffices. Grouping equal scores permits exact cancellation. A common value mean across score groups is preserved as an exact fraction even for equality cases.

A coordinate box for y bounds the squared norm of 99y−100z against 100‖z‖², algebraically equivalent to the exact 1/10 test. A straddling comparison is inconclusive. None remained here. Each missed target had at least one component interval excluding zero, and all components were proved smaller in magnitude than 2⁻⁵⁴⁰.

The separate host model uses signed integers in units of 2⁻¹⁰⁷⁴ for binary64, with explicit nearest-even division, multiplication, summation and integer midpoint comparisons for square roots. Both exponential endpoints had to round identically. The assumptions are separate binary64 operations in the inspected source's loop order, gradual underflow and correctly rounded exponentials. This is a source model, without evidence of actual compiler or device choices.

## Stress results for a replacement reporter

The supplied 21 cases matched across all three formats. Exact equality, either side of the 10% threshold, exact zero, nonuniform scores, coordinate 63 and signed inputs were included. stress_referee.py additionally compared the two Desktop scorers with the independent checker.

- For equal logits with three nonzero values 2⁶⁴, 2¹⁰ and −2⁶⁴, the exact output is 256/33. Zero fails. Returning 7.75 passes with relative error 1/1024. I tested all six permutations, both overall signs and both coordinates 0 and 63, with each proposal under all three formats. This yields 48 input/answer pairs, or 144 format votes. All exact decisions agreed. The modeled serial rule accepted **48 wrong votes** and rejected **48 accurate votes** on this deliberately adverse suite. Check both error directions in the corrected reporter.
- All 220 polynomial and 176 linear exponential bounds contained the independent interval across 44 chosen gaps, including small dyadic perturbations and underflow transitions. An initial trial using a shorter reference series lacked sufficient precision for strict enclosure nesting near 128. Increasing the reference series from 384 to 1,536 base terms resolved this. The historical verdicts and miss-list bytes were unchanged. Thirty coordinate-63 format checks agreed, including subnormals, non-finite numbers and signed zeros. See referee_stress.json.

## What the hardware receipts leave open

V72.3 lines 2237–2261 put both a fast CPU fallback success and a refusal into the Tier 2 category when no successful refinement is recorded. The digest mixes the same tier code in those cases. The counters permit 611–626 deliveries per machine. Both receipts attribute the 15 entries to Qwen T32772 L00 (1), SmolLM2 T4100 L00/L07 (3/4) and T8196 L00/L07 (2/5). None of the 44 original RKV files were in the V72.3 ZIP. Final delivery requires a distinct success bit, actual coordinates and proof association per original call. Keep a replacement capture separate. V72.3's synthetic fixture28_u128_edge and rc1 fixture 28 have different winner counts and signs. The common minimum gap cannot establish identity.

The evidence addresses numerical accuracy and modeled reporting only. Original campaign records and observer custody remain separate. Real V72 HOLD, 407 quarantined, #426 paused.

## Replay from this directory

Supply the private ZIP as the first argument below. Choose fresh storage and extract only after checking its pinned digest. The separate stress sweep imports just the two pinned numerical modules from the verified package.

~~~bash
set -eu
umask 077
zipfile="$1"
name=Lantern-Desktop-Exact-Referee.1
printf '%s  %s\n' 6b13df177aa3444c7db0b6f6aa674562982a08ae9f4fabb64dd581ee2edd5a34 "$zipfile" | sha256sum -c --strict -
work="$(mktemp -d)"
unzip -nq "$zipfile" -d "$work"
pkg="$work/$name"
(cd "$pkg" && sha256sum -c --strict --quiet SHA256SUMS)
python3 -IBS check_referee.py "$zipfile" "$work/missed.csv" > "$work/read.json"
cmp missed864.csv "$work/missed.csv"
cmp referee_check.json "$work/read.json"
python3 -IBS stress_referee.py "$zipfile" "$pkg" > "$work/stress.json"
cmp referee_stress.json "$work/stress.json"
python3 -IBS "$pkg/replay.py" "$work/full"
python3 -IBS "$pkg/test_package.py" "$work/qa"
~~~
