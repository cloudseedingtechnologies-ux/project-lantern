# A 128-term verifier with a guarded proposer

Use this **only** to test a per-fit support limit. The [wider receiver](../integration/README.md) remains the first choice among these stored-moment policies when a larger fit is allowed. The full-data comparator was faster in the separate [CPU comparison](../COSTS.md).

## What changed

The first [128-term experiment](../cap/README.md) found 12 shorter proofs on the original 6,912 case IDs. It withheld two results on new data. The proposed search in [guarded.py](guarded.py) restricts the multi-block generator itself to 128, checks for zero length and zero variance before using a directional hint, and only retries suitable paired streams. The limit applies to each proposed fit and each verified certificate. Neither total memory nor total attempted terms nor the number of inspected candidate columns is limited to 128. A fit can consider 6,489 features. The [geometry and exchange formula](../cap/README.md) are heuristics for locating coefficients. Neither selects an answer on its own.

Use the same 10% Euclidean test for a kept output, a strict miss for any change, and an additional 0.5% test for a replacement. Both apply to actual BF16 words. The program reruns the integer checker on all attempts and the selected proof. It withholds an unsupported answer. With valid but unproductive search hints, a refusal is a normal outcome. An invalid transcript is an error.

## Two subsequent corrections on already visible data

These are distinct from the frozen results. The two originals were just outside tolerance. Both replacement proofs now fit. The earlier wider solutions were more accurate and used fewer attempted terms.

| Row seed, draw, T, gain | Original error ≈ | New error upper | Fits | Final terms | Attempted terms | Distinct fitted indices |
|---|---:|---:|---:|---:|---:|---:|
| 1988211, 0, 2, 16 | 10.016885% | 0.29921% | 4 | 128 | 512 | 442 |
| 1988223, 5, 1, 16 | 10.012063% | 0.28969% | 21 | 128 | 2,688 | 452 |

[Independent proof replay](independent.json) regenerates both sources, checks the proof of a miss and checks all returned coordinates with a separate full-data interval. [Twenty altered records](guards.json) were rejected across these two and two degenerate controls. The zero-orientation and zero-variance controls both ended in HOLD. See [the separate checks](../capcheck/directions.json).

## Last committed test

The [plan](PLAN.md), [program pins](../receipts/LIVE.sha256) and [closed records](test/lock.json) precede scoring. Across 24 related but previously unused row seeds there are 288 distinct high-gain inputs with a second order each. All 288 matched between orders, including retry witnesses. Every shared answer matched across methods. The two attempts to join the data before the final independent score stopped on a presentation key in the unweighted reader's metadata. The final [judge](judge_high.py) validates the key separately and checks each reader's exact schema. No proposal, seed, threshold or policy was changed.

| Policy | Original retained | Corrected | Withheld | Accurate lost | Peak terms | Delivered terms | Attempted terms |
|---|---:|---:|---:|---:|---:|---:|---:|
| Wider | 153 | 135 | 0 | 0 | 212 | 12,284 | 12,284 |
| Guarded 128 | 153 | 132 | 3 | 0 | 128 | 11,682 | 21,410 |

Both worst replacement errors are bounded by 0.25647%. Of four unique cases that triggered retry, one succeeded by direction and three exhausted the search. The guarded rule's `last_terms` of 12,066 includes three final attempts of 128 with no delivery. A HOLD contributes zero delivered terms. All three withheld originals were wrong and close to the boundary. Each cost 3,200 attempted terms. The gains on the two earlier cases did not eliminate the need for a wider option.

| Seed, draw, T | Original error ≈ | Wider terms | Wider error upper |
|---|---:|---:|---:|
| 4801251, 0, 2 | 10.003695% | 186 | 0.17971% |
| 4801251, 2, 2 | 10.003458% | 186 | 0.14741% |
| 4801264, 5, 1 | 10.000328% | 212 | 0.15638% |

[Per-case data](high.json) uses fractional error in units of 10⁻¹⁵, with entries [action, last terms, attempted terms, returned upper endpoint or null]. The [full closed records](test/records.jsonl.gz) include keys, seals, both methods' proofs and output words. The integer [charge and return check](judge_high.py) imports independent proof readers and a separate dense oracle. The earlier two cases are excluded here. This exercise tests the fixed proposer. No lower bound on the necessary number of proof terms follows from its refusals.

**Cost.** [Process-clock traces](test/timing.json) include both orders, 48 builds per method, 576 queries per method. A single fixed-order sweep took 21.795 s to seal and 53.280 s to answer on the wider path. Rebuilding from scratch for the guarded path took 23.590 s to seal, 92.583 s to propose and 37.475 s to recheck. Wide always ran first. Its answer step includes the native checks. The guarded path explicitly replays all attempts and the selected proof. File I/O, input generation and subsequent independent dense scoring are outside these intervals. These unequal timing envelopes and the shared Cloud CPU make this a work record only.

## Run from the release root

```bash
python3 -IBS compact128.py demo
python3 -IBS compact128.py check live/input.json live/proof.json
python3 -IBS replay.py --guarded
```

The first two commands demonstrate the second recovered case, with one correction, 128 selected and 2,688 attempted terms. The third replays the two positive controls, two refusals, changed records and complete final study. The optional following commands use NumPy and SciPy for a new search. The integer proofs are replayable without those packages.

```bash
umask 077
scratch=$(mktemp -d)
python3 -IB compact128.py propose live/input.json "$scratch/packet.json"
python3 -IBS compact128.py check live/input.json "$scratch/packet.json"
python3 -IB live/sweep.py --propose "$scratch/test"
python3 -IBS live/judge_high.py "$scratch/test"
```

The judge checks a new folder's own lock. For comparison to the historical experiment, also compare its uncompressed digest with `test/lock.json` and compare its report to `high.json`. Keep all fresh output outside the package.
