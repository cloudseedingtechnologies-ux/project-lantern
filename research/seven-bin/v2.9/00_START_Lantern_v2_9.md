# Lantern v2.9 • Fixed-cost polynomial signs

Constellation Crew · 27 December 2026 Pacific · Private research checkpoint

## Read first

- [Lantern_v2_9_Large_Print.pdf](private-source-omitted) • Six short pages with one idea per page.
- [Lantern_v2_9_Equations.pdf](private-source-omitted) • The one-page sheet. [Large PNG](private-source-omitted) and [LaTeX](private-source-omitted) are also available.
- [Lantern_v2_9.pdf](private-source-omitted) • Ten-page report and proof draft.
- [Lantern_v2_9_Results.csv](private-source-omitted) • [Per-request decisions](private-source-omitted).
- [Current folder](private-source-omitted) • [Frozen predecessor folder](private-source-omitted).

## Decision

Use the shift column for the locked v2.9 result. Of 2,400 new synthetic requests, 1,524 were certified and 876 were proved impossible at the exact inclusive 1/10 limit. All 817 certificates from the stronger v2.8 method were retained. A further 707 were gained. Two separately implemented references agreed on the nearest words and feasibility. The old suite verified another 10,034 decisions against prior evidence. Keep the panels separate. Real V72 stays HOLD. Archived 407 stays quarantined and campaign 426 stays paused.

The main method works within the stated packed-data, integer-width and arithmetic ceilings. It has a different mix of operations, table traffic and division widths from the two older readers. No claim of identical latency, native performance, external review, formal kernel proof or universal completeness follows. The procedure consumes a previously built bank. General flat inference remains open.

## Reconstruction

Keep the ZIP and its checksum together. These commands start in that directory. No network calls or third-party Python packages are required. CPython 3.12.16 was used. The full replay uses two subprocess jobs at first, followed by independent scoring. It creates an absent directory and can take several minutes.

```bash
set -eu
umask 077
sha256sum --check --strict Lantern_v2_9_Portable.zip.sha256
work="$(mktemp -d)"
unzip -nq Lantern_v2_9_Portable.zip -d "$work/kit"
cd "$work/kit"
sha256sum -c --strict --quiet SHA256SUMS
python3 -IBS verify.py
python3 -IBS verify.py "$work/new"
python3 -IBS post/check.py
```

Quick verification checks freezes, ROMs, arithmetic controls, prior identities, raw bindings and the ten midpoint examples. Full mode regenerates all seven listed evidence files and compares their bytes. REPLAY.json records the clean full replay. The final command reruns separate experiments, including the scale-matched comparison. Use capture.py when regenerating raw outputs manually. The predecessor also defines a module called challenge. The initial direct runner imported that earlier module and stopped with an argument mismatch before generating a single request. Both initial output files had length zero. The wrapper binds the intended challenge.py by path. It retained the exact generator, 32-byte seed and policy.

## Evidence map

- FREEZE28 pins both parent implementations and the prior SHA256SUMS. The 127-member v2.8 package has SHA-256 28d5a9b62f82896f57f367db64c2e6f476598bc02107e6ad179714a0dfdb87e1 and is included extracted under frozen. Select it independently to roll back.
- STUDY.md and LOCK29 define the hypotheses and caps. PANEL, BEFORE_SEED, SEED, DRAW and CAPTURE bind the seeded test. The generator author worked separately from the policy author. All 2,400 distinct requests are included in original order. Input identities use the inherited canonical tick plus sorted physical rows.
- evidence/RAW binds the decompressed input and raw JSON lines. Each input row is [key, family, serial, T, physical rows, oriented bank digest, prior overlap]. Each physical row is [exponent, slope, 64 BF16 word integers, count]. Each raw line contains the same key and an object of outcomes. The last four methods record words, decision, sign, nearest guard, both signed interval endpoints and a margin-coefficient digest. Refused words are diagnostic only.
- atlas and prefix are the untouched parents. low and low_shift reuse the v2.8 polynomial generator at 963 bits. The harness instantiates the same source with the proposal scale assertion at 2^963 for those two ablations only. wide and shift use 1,936 bits. The extra scale-only controls were run afterward and appear in evidence/scale.csv. Their figures belong alongside the initial ablations in the report.
- score.py uses frozen/parent/ref/full.py and second/reader.py. The offline high-precision references never supply inputs to policy.py. review/REVIEW.md independently analyzes the arithmetic and operation counts. theory/THEORY.md describes a separate finite but impractically large upper bound. It does not certify the fixed-width method on every input.
- post/NOTES.md covers later stress tests, the failed first scale, and the experimental tiny-query proposal. The original policy withheld three feasible and five impossible cases out of ten near-midpoint controls. The separate repair passed all ten, with additional short division work. post/first_scale.py.txt preserves a failed draft. The repair needs an untouched challenge.
- Next experiment should pin that tiny-query branch as a separate candidate, enforce its division count explicitly and vary query ticks on both sides of the cutoff with independently generated near-midpoint inputs. Preserve the original branch and all holds.
