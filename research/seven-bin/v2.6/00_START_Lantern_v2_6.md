# Lantern v2.6 • adaptive cancellation at a fixed verification budget

27 December 2026, Pacific time · Research draft for project lead and the Constellation Crew

[Private v2.6 folder](private-source-omitted) · [Preserved v2.5 parent](private-source-omitted)

**Decision** — Real V72 HOLD. Archived 407 remains quarantined. #426 stays paused. No native candidate runs, GPU experiments, sharing changes, challenge labels or external review. These are offline, synthetic comparisons for the seven-bin cancellation branch of v2.5.

## Start with the matched comparison

At 12 front-end slots on 4,676 development cases, the planned indexed-root method certifies 3,418 versus 3,335 for the high-precision single center. It gains 427 and loses 344. The net gain of 83 depends on constructed edge cases. It loses outright at 16 slots.

The exploratory design builds an anchor from the digits of the query. At the 12-slot cap, both it and the segmented single center use 7,808 policy bytes, the same state and temporary-space limits, one interval and seven certificate margins. All three rows below compare the same requests within each row.

| Set | Inputs | BF16-feasible | Single | Composed | Gain | Loss |
|---|---:|---:|---:|---:|---:|---:|
| Development | 4,676 | 4,106 | 3,335 | 4,106 | 771 | 0 |
| Separately generated transfer | 1,200 | 908 | 884 | 908 | 24 | 0 |
| Earlier regression | 603 | 343 | 333 | 343 | 10 | 0 |

The transfer set was generated separately in the same session with the algorithm frozen before scoring. Keep these populations distinct. The 24 transfer gains came from 11 radical, 10 quadratic and 3 perturbed cases. A separate calculation rules out every BF16 vector for the remaining 292 transfer inputs. A request outside the feasible set receives no delivery credit.

**The difference is budget-dependent.** Both methods certify all 908 feasible transfer cases at 16 slots, and at 22 slots both meet every feasible case in all three populations. With separately priced factor reads at 15 slots they tie on transfer. Timings, observed memory and energy still require measurement. See COST.md and the report for exactly which operations are charged.

## What is proved on paper

The report gives a sufficient guarantee for nonzero targets in this specified seven-bin model. If any BF16 answer has relative error ≤9.999%, the 14-tick method certifies its own proposal at the original exact 10% limit. The 18-tick method has the sufficient threshold 9.9988%. Both use 100 times squared error ≤ squared target norm for acceptance. No tolerance is added or subtracted. No claim is made for unrestricted softmax, trained heads or latency.

A separate (33,31) test crosses from refusal to pass when tightening the radius to 14 ticks. A second (154,87) test excludes universal success even for a one-tick enclosing interval. These two directed examples are outside all score totals. Keep them for future regressions.

## Replay from the sealed release

Use a private location and an absent extraction directory. The reference release used CPython 3.12.16 with its standard library, including lzma.

```sh
set -eu
umask 077
sha256sum --strict -c Lantern_v2_6_Portable.zip.sha256
dst="$(mktemp -d)"
unzip -nq Lantern_v2_6_Portable.zip -d "$dst"
cd "$dst"
sha256sum --strict --quiet -c SHA256SUMS
python3 -IBS verify.py all --jobs 4
o="$(mktemp -d)"
python3 -IBS sensitivity.py "$o/separate.csv"
python3 -IBS check_cost.py "$o/separate.csv" | cmp - evidence/separate.json
```

Use quick in place of all for the manifest, population joins, independent controls, policy images, math checks and targeted examples without regenerating the 17 full decision ledgers. Paired replay is available as paired. The all run uses fresh temporary output and leaves the rows there. The separate cost test is an additional 18th ledger. The runtime creates no network traffic.

## Evidence map

- Lantern_v2_6.pdf contains the ten-page report. Lantern_v2_6_Equations is the compact formula sheet. Both have TeX sources.
- MISSION.md and PRECOMMIT bind the design and panel. POLICY pins the primary algorithm, cost and budgets. EXTENSION pins the derived design. TRANSFER binds the independent generator. These are local file commitments, without external timestamps.
- Lantern_v2_6_Results.csv has paired wins and losses by budget and family. Use family = all for totals per population. Source b means primary, r means exploratory on the same cases, t means fresh transfer and tight means the 14-tick post-check without a new single comparison. Repeated budgets are different evaluations of the same inputs. Never sum those totals as distinct cases.
- The compressed CSVs under evidence/ledger store complete proposals, even on refusal. Only a pass bit of one authorizes delivery. The exact column scores the proposal independently. Error ceilings in ppq are integer multiples of 10⁻¹⁵. The key hashes the exact tick and sorted raw rows. Margin digests bind all seven signed margins encoded as 320-byte big-endian integers. evidence/separate.csv.xz holds the separately charged case.
- checks/IMAGES.md, checks/REREAD.md and ref/REFEREE.md describe separate readers. They are independent implementations within one research session. They provide no external custody or formal kernel check.
- The prior folder carries only the v2.5 source subset used for replay. The original full release is preserved above.

## Next research question

Test a local signed correction for the final grid interval, using (154,87) as the first regression. Compare it with spending the same slots on a wider argument enclosure. Charge range conversion, state maintenance, routing and final word verification. Do not infer general flat inference or real V72 qualification from these synthetic counts.
