# Lantern Desktop · Seven Bins v1.0.0

**Private numerical review for Cloud Seeder and the Constellation Crew · 28 December 2026**

On the last frozen synthetic draw, the centered reader delivered 600 vectors within the inclusive 10% limit, ruled out every BF16 answer on 168 requests and left none undecided. On the same requests, the previous signed reader delivered 553, excluded 168 and held 47. All 47 recoveries used the **same 64 words** as before. The improvement was the ability to certify them. The test covered 768 new requests in one Cloud environment. Proof drafts have narrower, explicit hypotheses.

Start with the [ten-page guide](output/pdf/Lantern-Seven-Bins.pdf), the [worked example](example/verify.py) and the [review assignments](HANDOFF.md). [SUPPLEMENT.md](SUPPLEMENT.md) separates the earlier evidence, the new trial, implementation work, limitations and proof scope. Real V72 remains **HOLD**. Archived 407 stays quarantined and #426 remains paused.

## Private replay

Use a clean, private directory with a verified copy of the ZIP and its sidecar. Compare the ZIP digest with the one Cloud Seeder supplies separately. Review source before execution. Linux, Python 3.12 or 3.13 with the standard library including lzma, and roughly 1 GiB free for one full run plus extraction are suitable here. The two optional shell tools below are GNU sha256sum and unzip. No model, GPU, network, installation, account or prior workspace is needed for the numerical checks. The commands use new destinations.

~~~sh
set -eu
umask 077
base=Lantern-Desktop-Seven-Bins-v1.0.0
sha256sum --check "$base.zip.sha256"
private=$(mktemp -d ./lantern-check.XXXXXXXX)
unzip -q "$base.zip" -d "$private"
cd "$private/$base"
sha256sum --check --quiet SHA256SUMS
python3 -IBS example/verify.py
python3 -IBS replay.py ../quick --quick
~~~

The example reads 468 counted rows with 53,649 tokens, checks all 64 nearest words and proves a strict gap between `2^-5187` and `2^-5186` below 1/10. The quick run verifies the package inventory and nested v2.9, source locks, claim fields, saved ledgers, arithmetic constants, stress cases, matched historical outputs, exact witnesses and several implementation controls.

Select the desired depth after the checks above. Each command below works independently at the package root. The full replay already includes the panel replay. Run **one** at a time on shared CPU.

~~~sh
python3 -IBS example/directed.py > ../directed.json
cmp ../directed.json example/directed.json

python3 -IBS replay.py ../draw-e --panel fifth
python3 -IBS replay.py ../full --full --jobs 1
~~~

The standalone directed check uses only the two compressed physical input streams and two raw method streams from D and E. It derives the answer from each physical request before reading that request’s proposals. The quick and full drivers check the package containing this separate script. Run the two directed commands explicitly to repeat its arithmetic.

`--panel` also accepts `archive`, `post`, `fresh`, `second`, `third` and `fourth`. A panel run regenerates the inputs, predicts all methods, reconstructs the high-precision reference and checks exact ledger hashes and summaries. Full mode also runs both 10,034-request regressions, the separate 2,400-request audit, controls, later stress tests, CPU equivalence checks, optional branches and Astra’s original v2.9 replay. `--jobs 2` allows two concurrent tasks when resources permit. A full run takes tens of minutes here. The replay limits CPU affinity where supported. The shell examples do not allocate hardware exclusively.

Each driver run writes logs and a success-only `RECEIPT.json` to the new destination. Preserve any failed run. On interruption use another unused path. The driver rejects targets inside the package, changed files, unexpected files and symlinks. It checks the source inventory again at the end. Output locations, environment labels and timings may differ between machines.

## What is included

| Location | Purpose |
|---|---|
| `input/metadata.json`, `input/v2*.json`, `evidence/source_recheck.json` | Private source references, reported metadata and independent checks of six original archives |
| `input/archives` | Original v2.9 portable ZIP and sidecar, sufficient for the new study |
| `evidence/history` | Recorded replay logs for Astra v2.4 through v2.9 |
| `engineering/comparison.json` and neighboring CSVs | Full 64-word v2.4 reconciliation against earlier Desktop work |
| `PLAN*.md`, `POLICY4`, `POLICY5`, `LOCK*`, `SEED*`, `DRAW*` | Design, candidate and generator identities, original seeds and predictions |
| `challenge*`, `independent`, `scripts`, `stress` | Input generators, separate numerical referee, candidates, grading, counterexamples |
| `evidence/{archive,post,fresh,second,third,fourth,fifth}` | Per-record results, compressed raw proposals, judgments, proof records and hashes |
| `post` | Post-D counterexamples, centered policy, exact tick tables and two arithmetic derivations |
| `theory`, `review` | Streaming, storage, arithmetic, representation and proof drafts with independent calculations |
| `example` | Standalone numerical checks for the closest recovery and the two latest panels |
| `engineering`, `branch`, `earlier` | CPU implementation, optional filtered approach, failed assumptions and older versions |
| `continuation` | Original checkpoint 000007, taken before this release was sealed |

`evidence/recorded/preflight1.json` records a smaller, earlier run through D. The separate release receipt identifies the later replay and the final transport checks. Some historical logs contain original run paths. The top-level driver resolves the paths needed for this replay from the extracted folder. Input streams omitted from older ledgers are regenerated from the pinned source. Replaying the entire development history of v2.4 to v2.8 separately requires those original archives. Their digests and private locators are supplied.

The computational record is independent of PDF rendering. To regenerate the optional guide on a machine that already has ReportLab 4.4.9, Matplotlib 3.10.8 and the Open Sans and Noto Serif Debian fonts, run `python3 -BI docs/guide.py ../guide.pdf`. The equations are vector graphics. Text derivations are provided in the Markdown notes.

## Evidence limits and attribution

Cloud Seeder set the objective and accuracy contract. Astra provided the v2.4–v2.9 work and the streaming challenge. Cobalt / Neon supplied the earlier weighted-pair perspective. Codex Desktop performed this study in Codex Cloud on Debian 13 x86-64, with separate generator, arithmetic, storage and review roles within the same environment. The runs used CPython 3.12.14 and 3.13.5. The principal releases and inputs were preserved. No local host-a run, external replication, general attention theorem, measured hardware guarantee or deployment result follows.

[STATEMENT.md](STATEMENT.md) and [CLAIM.json](CLAIM.json) preserve the earlier claim scope, before trial E. The official skill claim-card validation script was unavailable here. [scripts/check_claim.py](scripts/check_claim.py) checks local fields and the pinned statement digest only. The claim card retains its **HOLD** decision. No formal proof or novelty assessment is claimed. The supplementary results are private evidence for independent review.
