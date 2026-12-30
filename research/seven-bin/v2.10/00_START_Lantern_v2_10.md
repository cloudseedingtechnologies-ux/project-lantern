# Lantern v2.10 | Exact BF16 rounding | 28 December 2026

**Last prospective comparison** — Split and Zoom each proved all 104,448 nearest-even words on 1,632 new adversarial requests. Each delivered 1,032 accurate vectors, proved 600 impossible in BF16 and held zero. On the same requests Wide delivered 949, proved 531 impossible and held 152. Each method uses the exact inclusive inequality 10 ||Z-Y||₂ ≤ ||Y||₂. The independent readers agreed throughout. Split and Zoom tie here.

**Cost** — Each alternate reader ran alone. Wide uses 64 paired divisions. Split and Zoom use 64 or 65. For each of those two methods, draw III used 104,448 conversions plus 1,062 extra divisions. The largest observed Zoom extras were 2,518-by-70 and 2,460-by-94 bits. Extra divisions need a separate budget category. An implementation capped at 64 total must use a compatible method such as Wide. The original tiny-query repair still requires 64 plus seven 322-by-34-bit steps on selected calls.

**Limits** — Same-session synthetic research in a fixed seven-bin model. Draw I informs Split. Draws I and II inform Zoom. Counts are separate, with 1,632 disjoint requests in each. No test was rerolled. Those three panels have the same construction families. Numerical accuracy and nearest-even rounding are different properties. Zoom's three development sign holds have separate positive cofactor proofs after scoring. The extra checker has no credit in the frozen decisions. No external validation, general flat inference result or native performance claim. Real V72 HOLD. Archived 407 quarantined. #426 paused.

## Read or download

Private project folder [Lantern v2.10](private-source-omitted). The equation sheet has a full-size PNG and an accessible large-print companion. The portable ZIP in this folder includes the sources, all proof and experiment files, the v2.9 source tree and the data to reproduce the results offline.

- [Lantern_v2_10.pdf](private-source-omitted)
- [Lantern_v2_10.tex](private-source-omitted)
- [Lantern_v2_10_Equations.pdf](private-source-omitted)
- [Lantern_v2_10_Equations.png](private-source-omitted)
- [Lantern_v2_10_Equations.tex](private-source-omitted)
- [Lantern_v2_10_Large_Print.pdf](private-source-omitted)
- [Lantern_v2_10_Large_Print.tex](private-source-omitted)
- [Lantern_v2_10_Results.csv](private-source-omitted)
- [Lantern_v2_10_Decisions.csv](private-source-omitted)
- [Lantern_v2_10_Confirmation.csv](private-source-omitted)

## Local replay with Python 3.12

Work from the directory with the ZIP and its companion SHA-256 file. CPython 3.12.16 was used. The study scripts need only the standard library. Use an absent directory for each replay. The full run uses up to four concurrent workers. These are research scripts, independent of the measured candidate budgets.

```bash
set -eu
umask 077
sha256sum --strict -c Lantern_v2_10_Portable.zip.sha256
work="$(mktemp -d)"
unzip -nq Lantern_v2_10_Portable.zip -d "$work/kit"
cd "$work/kit"
sha256sum --strict --quiet -c SHA256SUMS
python3 -IBS replay210.py "$work/quick"
python3 -IBS after.py "$work/quick" > "$work/after.json"
cmp "$work/after.json" evidence/after.json
python3 -IBS replay210.py "$work/full" --full
```

Quick mode validates the source commitments, tiny-tick integer proof, static bounds and archived inputs and captures. Full mode regenerates the cases, decisions, independent grades and comparison tables from the same three stored seeds. The supplemental check is its own command. Do not disable assertions in the input generator.

## Provenance and continuation

- [Original v2.9 release](private-source-omitted). Original ZIP SHA-256 3bafa5d6e4c130f0e8fb4f5c4ee072b726af4a9b46f459ec02caa8439d0368e9. The extracted copy is under v29. Its manifest has 179 entries. FREEZE pins the original repair (v29/post/midpoint.py, SHA-256 c8a67cd31252ab30022c67101eed97508194baa97ae54e0e71b30be9518cf32e). This is a content freeze, with no permissions changes.
- MISSION.md, RULES.md, PANEL.md and the first six pages explain the initial study. LOCK and PRESEED precede DRAW. PRIMARY pins the first ledger. POSTLOCK and DRAW2 bind Split. ZOOMLOCK and DRAW3 bind Zoom. Original claims and the supplemental development observations are kept distinct.
- smallproof/PROOF.md and smallproof/check.py give the computer-assisted all-bank rounding result for absolute ticks 1–32. Zero is exact. See review/ for the arithmetic, review notes and tests. The orientation, data layout, trace hashes and development caveats are in GUIDE.md.
- The next useful test would lock cofactor.py with its full implementation costs before drawing a different generator family, especially independent displacements on several unrelated coordinates. Keep an actual 64-division control. Do not silently promote offline proofs into the candidate.
