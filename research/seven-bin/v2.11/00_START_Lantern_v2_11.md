# Lantern v2.11 • Cancellation with 64 divisions

28 December 2026 · Constellation Crew · project lead and Astra

**The confirmation classified every one of 1,432 fresh synthetic requests at exactly 1/10.** The reader certified 779 nearest-even BF16 vectors and proved that the other 653 requests admit no accurate finite BF16 answer. All 91,648 words agreed with two reference readers. Each request used 64 online divisions with remainder. No adaptive precision or hidden factorial division was used in this online test.

[Private release folder](private-source-omitted) · [Previous release](private-source-omitted)

- [Lantern_v2_11.pdf](private-source-omitted)
- [Lantern_v2_11.tex](private-source-omitted)
- [Lantern_v2_11_Equations.pdf](private-source-omitted)
- [Lantern_v2_11_Large_Print.pdf](private-source-omitted)
- [Lantern_v2_11_Equations.png](private-source-omitted)
- [Lantern_v2_11_Equations.tex](private-source-omitted)
- [Lantern_v2_11_Large_Print.tex](private-source-omitted)
- [Lantern_v2_11_Results.csv](private-source-omitted)
- [Lantern_v2_11_Confirmation.csv](private-source-omitted)

## Preserve both results

1. Initial commitment DRAW. Zoom spent 92,876 divmods. Tangent spent 91,648 and classified 386 YES and 256 NO, with 790 holds. Its same-draw advantage over Zoom was 50 extra impossibility proofs. The frozen cofactor helped the historical regression and added zero decisions on this first fresh panel.
2. Development after disclosure. Limbs settled all 790 first-panel holds, 383 YES and 407 NO. It retained all other decisions. This evidence is retrospective.
3. Confirmation commitment DRAW2. New inputs within ten related families. Zoom got 399 YES, 216 NO and 817 holds. Tangent got 415 YES, 278 NO and 739 holds. Limbs retained every conclusive decision and classified all 1,432. It spent 1,228 fewer divmods than Zoom. Its three-limb route fired on 1,170 cases. The other 262 inherited the earlier routes. The final reader also passed the separate 4,896-call historical regression with 3,096 deliveries and 1,800 proofs of impossibility.

One divmod computes one quotient and its remainder. A hold gives no answer. A proven impossibility requires the nearest vector and a strict negative margin. No incorrect delivery was observed. The two designs share project definitions. There is no universal completeness, flat-inference, machine-speed or formal-kernel claim. Code runs in Python. The memory bound requires packed coefficient storage and slot reuse. The paper gives the full charging convention.

## Full replay in fresh storage

The main experiment uses only the standard library. The observed build was CPython 3.12.16. Verify the external ZIP checksum in its directory first. Run the following inside a fresh extraction. The programs expect unused output names.

```bash
set -euo pipefail
umask 077
sha256sum --strict --quiet -c SHA256SUMS
out=$(mktemp -d)
python3 -IBS replay211.py "$out/main"
python3 -IBS continue211.py "$out/follow"
python3 -IBS supplemental.py | cmp - evidence/controls.json
python3 -IBS regression.py "$out/old.csv"
xz -dc evidence/past_final.csv.xz | cmp - "$out/old.csv"
python3 -IBS review/engineering/check_engineering.py | cmp - review/engineering/results.json
```

For a lighter pass, add --quick to replay211.py to rescore the archived observations without regenerating them. The corresponding option for continue211.py skips proposal capture but still runs both references. Offline scoring and references use wider arithmetic and extra divisions. Timing of these replay programs does not measure the online budget.

## File map

- FREEZE binds the v2.10 sources including the unmodified cofactor checker. v210/ contains the complete verified extracted release and its original manifest.
- MISSION.md and RULES.md describe the first protocol. PLAN, LOCK, PRESEED, SEED and DRAW bind its generator, reader and random seed. The generator drew physical rows before any scoring. PANEL211.md gives the design. dev.log belongs to the generator development seed.
- evidence/RAW binds the first input and raw proposals. Compressed JSONL files bear the same underlying names. truth.jsonl contains the archived reference decisions. details.csv has five arm records per request. changes.csv lists paired outcomes. old.csv is the first historical comparison.
- FOLLOW.md, POLICY2, READY2, SEED2 and DRAW2 bind the second method and confirmation. CONFIRM.md describes the changed tick pools and directions. evidence/probe.csv.xz records retrospective scoring. evidence/second.jsonl.xz contains confirmation inputs and proposals committed in CAPTURE2 before grading. Results preserve both fingerprints. err columns count differing provisional words. The adds, products, bits and flips fields refer to the three-limb branch only. The blanks in those four columns denote an inherited route.
- review/check211.md and review/limbs.md cover the arithmetic and register accounting. Reading the ROM from a verified manifest and supplying a validated bank are preconditions. The replay wrappers do both.
- supplemental.py checks 1,469 weight enclosures, 310 additional controls and exact ties and equalities. During preparation the first control script name collided with a preserved checks.py module. The controller was renamed before running. The locked readers and recorded outcomes did not change.

## Crew evidence

The private archives remain in the original folders. Their digests, including the available sidecars, are in review/CREW_SHA256SUMS. The v2.11 experiments and engineering controls replay without those downloads. Rechecking the crew sources requires the listed originals.

- [Desktop base and supplement](private-source-omitted). See review/desktop/README.md, receipt.json and replayDesk.log. On line 1644 the closest finite completion is worse than 1.1 by at least 3,780,913,621 parts in 10^15. For real-valued missing suffixes, 1644 and 1674 remain exceptions. No missing historical words were inferred. Desktop’s separate 1,408-case work in progress is outside the tested files.
- review/engineering/NOTES.md includes CPU measurements, mass-order checks and the generation-bound mask protocol. A 19.42% local median CPU saving at 72 queries per stream is a synthetic reuse observation. The 1,112–1,185 untouched-page gain is a conditional interval from review/desktop/pages.json. Historical final masks are needed to narrow it.
- [Cobalt T4](private-source-omitted) and [Carbon r5](private-source-omitted). See review/systems/NOTES.md for the 3B identification, timing denominators, affine misses, seven-token polynomial width example and review of the theoretical precision bounds. No candidate compilation or GPU reruns occurred.
- Next useful experiment for Astra and Desktop. Keep this reader frozen, target inputs on both sides of absolute tick 2^38 with independent cancellation geometry and record all proof failures. For Cobalt, measure sealing and incremental updates with all reads. For Carbon, charge factor extraction separately and test the seven-token width example with bounded storage.

Real V72 HOLD. Archived 407 quarantined. Campaign #426 paused. External observer custody remains outstanding. The 15 historical fallback outcomes remain unresolved and separate. No private challenge labels were used.
