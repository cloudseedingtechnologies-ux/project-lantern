# Six Stars • Lantern research handoff

Cloud Seeder • 27 December 2026 • Local, CPU-only, Python standard library

**The exact fallback fits 256 retained search states for up to 16 uncertain signs. Direct replay of the original six remains open.** Read Lantern_Six_Stars.pdf for the short version, METHOD.md for the proofs and CLI_HANDOFF.md for the transfer to node-b.

## Reproduce from a fresh extraction

Run from inside the extracted Lantern_Six_Stars folder. Do not put generated files inside this folder. The replay checks the complete file inventory.

```bash
sha256sum --strict --quiet --check SHA256SUMS &&
python3 -IBS replay.py
```

To recompute the independent maxima at all 14,622,180 main corners, use the following instead of the second command. Python 3.12 and 3.13 are supported.

```bash
python3 -IBS replay.py --oracle
```

The default checks saved oracle witnesses, regenerates all search trees, verifies them, compares output bytes and runs supplementary controls including the full 512-prefix separation. The longer mode recomputes all main maxima from the physical coordinates. No network, external dependencies, GPU, Lean, installed crew helpers or production files are needed. Files generated during verification go into temporary storage.

## Main results

| Test family | Rows | Safe | Unsafe | Most visited prefixes |
|---|---:|---:|---:|---:|
| Prior 532 held cases | 532 | 532 | 0 | 1 |
| Prior many-page cases | 2,087 | 1,392 | 695 | 46 |
| Prior balanced stress | 72 | 36 | 36 | 172 |
| New common and mixed cases | 72 | 48 | 24 | 174 |
| Separate challenge design | 14 | 8 | 6 | 92 |
| Regular simplex | 6 | 3 | 3 | 1 |
| Structural variations | 24 | 7 | 17 | 190 |
| Final 32 cases | 32 | 18 | 14 | 18,875 |
| Total | 2,839 | 2,044 | 795 | 18,875 |

All full exact maxima matched. The full searches visited 166,823 prefixes in aggregate. Eight exceeded 256 visits. A 256-visit search still exposed four real unsafe witnesses among those eight, leaving four safe holds. The optional root screen cleared these on the development set. Eight supplemental safe examples closer to the boundary remained on HOLD after the screen and cap. Every interrupted result is checked against the full verdict. These finite, deliberately constructed and partially repeated tests provide no statistical estimate of performance on real queries.

## Files

- METHOD.md gives the guard, model conversion, two-parent deletion, exact loss construction, proof of exact fallback and cost boundaries.
- hull.py implements the two-parent test, directed separation, dense and positive-credit variants and 500 comparisons. Its materialized exhaustive demonstration is a verifier, separate from the small search. See results/hull.json.
- solver.py performs the full integer search. verify.py accepts full proofs only. screen.py is a separate optional threshold bound with a total visit cap.
- results/ledger.csv carries each main ID, exact gap, witness sign bits, decisions, counts and hashes. Use the nodes column to split results/trees.bin into consecutive proof streams, in ledger order. Each row has a tree SHA-256. The verification path is replay.py.
- results/truth.jsonl, added.jsonl and last.jsonl in that order are the independent corner labels and witnesses. The oracle breaks ties by the lowest mask. Other maximizing masks are valid.
- data/held.csv, many.csv and stress.json are preserved inputs from the earlier Lantern_532_Replay study. The four input files are read by datasets.py. Thresholds for the separate 24-profile suite were calibrated by direct corner computation before generating the three decisions per profile. Run python3 -IBS datasets.py to display regenerated thresholds.
- independent/ contains independently written code and a challenge set from this research run, on the same host. The historical CLI report supplied counts, archive identity, algorithm outline and geometries. Its higher-dimensional cases are absent.
- PLAN.md, REVISION.md, screen_notes.md and the stage digests record revisions. Prior implementations first.py, symmetric.py and scalar.py are archived for comparison. results/revisions.csv lists measured node counts for runs retained from each stage. Blank entries were outside that run. The final solver never loads these counts. These internal digests document file versions and are not an external timestamp.
- tests.py includes a mock receiver test. Its rows only exercise accounting and linkage. They carry no scientific evidence about the original 240.
- CLAIM.json records the open review gates. The .astralis folder holds a continuation snapshot, including copies of the central records. The outer SHA256SUMS covers all files except itself. Hashes establish consistency with the supplied files.

## Try a new box

Each JSON line has a nonempty unique string id, a fixed vector v0, a fixed headroom a, one row of u per uncertain sign and one scalar c for each row. Optional family is a string. Integers only. Bit i set corresponds to +1, clear to −1. The tested condition for every sign assignment is ‖v0 + Σ σ_i u_i‖₂ ≤ a + Σ σ_i c_i.

```bash
work=$(mktemp -d)
printf '%s\n' '{"id":"edge","v0":[0,0],"a":5,"u":[[3,0],[0,4]],"c":[0,0]}' > "$work/cases.jsonl"
python3 -IBS solver.py "$work/cases.jsonl" --certificates "$work/proofs" > "$work/answers.jsonl"
python3 -IBS verify.py "$work/cases.jsonl" "$work/answers.jsonl" "$work/proofs"
python3 -IBS solver.py "$work/cases.jsonl" --limit 256
python3 -IBS screen.py "$work/cases.jsonl"
```

The example touches equality. For complete evidence prefer the uncapped solver. An incomplete search with no counterexample is a HOLD. The optional screen can certify safety without solving for the actual maximum. Keep the output files outside the verified release.
