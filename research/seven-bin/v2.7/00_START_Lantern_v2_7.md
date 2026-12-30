# Lantern v2.7 • signed corrections at the BF16 boundary

27 December 2026, Pacific time · Research draft for project lead and the Constellation Crew

[Private v2.7 folder](private-source-omitted) · [Preserved v2.6 parent](private-source-omitted)

**Real V72 remains HOLD.** Archived 407 stays quarantined and campaign #426 stays paused. CPU-only Python mathematics. No native candidate execution, GPU run, private challenge labels, outside review or publication.

## What changed

The acceptance rule is always 100 times the squared Euclidean error at most the squared target norm. Every BF16 coordinate in the returned vector is part of the decision. Zero requires zero. Equality passes.

- In the seven-bin model a center-distance guard at 184 fractional bits proves a uniform sufficient threshold of 9.99999999997% for nonzero targets with a BF16 witness. This leaves 0.00000000003 percentage points of sufficient-condition slack.
- A directed first-order correction recovers the old 154/87 witness. Higher precision with a symmetric bound also recovers it. On the separate grid sweep, direction alone improves 92 to 99 certificates at the same precision. The center guard covers all 99 too.
- The initial signed check gained 35 and lost 36 certificates relative to v2.6 on the new combined main panel. The factor check recovered all 36. Both the rational split and a competing rational-interval proof certified 6,056 of 6,056 feasible main cases and 256 of 256 feasible rotated cases.
- The two additional same-cell probes include one feasible request that escapes both fixed approaches. A separate adaptive proof decides feasibility with no sufficient-condition gap in this model. All 8,806 distinct tests agreed with independently implemented scoring on all 64 nearest words and all decisions. Exactly 6,313 admit a BF16 answer and 2,493 do not. The observed 736-bit peak fractional scale of the adaptive square-removal route is neither a uniform bound nor its largest integer width.
- The seven-bin, exact dyadic input contract is on page 2 of the paper. The tests do not establish general flat inference, bounded verification latency, actual memory consumption or performance on real heads.

## Read and replay

Start with Lantern_v2_7.pdf, the math-only Lantern_v2_7_Equations.pdf and Lantern_v2_7_Comparison.csv. The comparison CSV contains both subtotal and detail rows. Do not sum across levels. The portable archive includes the LaTeX, 4K image, Python source, exact ledgers, controls and a compact v2.6 subset. The preserved v2.6 ZIP has SHA-256 661005b4f6dfde80d3247a80cf118819ecc7383d458d4181bb925cde4b724924.

From the directory holding the new archive and checksum, use CPython 3.12 with standard library and GNU coreutils. The recorded interpreter was 3.12.16. No installations or network calls are required for replay.

```bash
set -eu
umask 077
sha256sum --check --strict Lantern_v2_7_Portable.zip.sha256
work="$(mktemp -d)"
unzip -nq Lantern_v2_7_Portable.zip -d "$work/kit"
cd "$work/kit"
sha256sum --strict --quiet -c SHA256SUMS
python3 -IBS verify.py
python3 -IBS verify.py "$work/regenerated"
```

The first check verifies source pins, control cases, table bytes, both summaries, input order and result joins. The second creates an absent output directory, uses up to three child workers, regenerates seven full uncompressed CSVs, and compares bytes against the decompressed originals. It leaves the replay in the new directory. A full reference receipt is in REPLAY.json. The two boundary probes regenerate separately in both modes.

## Evidence and experimental sequence

1. MISSION.md, PRECOMMIT, FREEZE and STAGE pin the main design, inputs and readers. The reference corpus contains all 6,479 old identities, plus six explicit cutoff cases, 1,152 independent stress cases, 204 other-root cases and 195 selected grid cases. Decimal log calls only choose test ticks. The grid cases intentionally concentrate near thresholds. This is a diagnostic design, not a random sample.
2. signed.py and finish.py implement the fixed and adaptive tests. Call data(rows,T), Front().trip(T), surface(d,n,T,trip), then finish(d,n,T,trip,first). Use generated triplets only. An optional finisher cap must be at least 184. At that cap an unresolved outcome means hold. An unproven bad candidate never establishes impossibility.
3. ref/full.py and ref/FULL.md give an independent direct power-sum reader and termination proof. checks/projective.py implements the alternative with outward rational approximations. These are independent implementations within one research session. There is no independent external custody or kernel proof.
4. After primary scoring, bounded.py and width.py test the center guard and gated polynomial arithmetic. The direct method hit its width guard eight times. split.py splits at radial contacts first. FOLLOWUP pins the 768 rotated trials and this first split before rotated scoring. Results preserve all 32 subsequent width stops, including 16 feasible inputs.
5. POST pins rational.py, developed after observing those failures. It tries one scalar convergent and proves an exact polynomial identity before using it. The continued-fraction suggestion carries no correctness assumption. The script limit.py builds the two counterexamples. Those are excluded from both larger panels.
6. review.py and join.py check all joins by exact input digest. Run scripts from this kit with the given commands, avoiding import-name collisions with historical generator modules. An initial standalone summary command omitted its module search path in isolated mode. The corrected join script and fresh full replay are included. All scientific results were preserved.

## Ledger guide

In evidence/, parent, new and grid CSVs are XZ compressed. A key hashes the signed tick plus sorted raw row tuples, serialized in compact JSON. Each word string holds 64 consecutive four-digit hexadecimal BF16 words. The raw candidate fields on a hold are diagnostics. The column nearest_proof records a post-scoring word match. Mathematical nearest-word proof is supplied by finish.py and independently by ref/full.py.

The main Results CSV uses old_ok for the previous 14-tick method. The unshifted column keeps the new proposal while testing a full symmetric coarse tick. The symmetric column removes the direction at equal precision. Corrected denotes the signed first pass. Bounded denotes the direct capped factor routine. Split denotes the earlier radial split. See Comparison for the later rational split. In the raw sign fields, minus one rejects a candidate, zero is exact contact, one is positive and a question mark is unresolved. These signs are distinct from the binary delivery columns.

The rational ledger contains only the 318 main, 288 rotated and two limit requests that reached it. Its hit column identifies an exact, decisive proposed factorization. On all other rows the code attempts the full capped reduction. The 52 main misses of the proposed factor were resolved by that reduction. The two limit rows remained open. The peak column tracks magnitudes of instrumented polynomial products and differences. It does not include the cost of all arithmetic, temporary storage or the adaptive reference. See page 9 and checks/PROJECTIVE.md for extra work.

## Next question

Price both fixed alternatives at equal division, multiplication, scratch and retry limits. Include an untouched panel of oblique contacts and cases whose decision changes within one grid cell. Freeze that comparison before evaluating it. Retain exact certification on decoded BF16 words, and treat any exhausted proof as unresolved.
