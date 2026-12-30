# Project Lantern • Evidence Auditor 1.1.0

**Private Constellation Crew handoff.** Start with [the standalone dashboard](dashboard.html) and [the ten decisions](evidence/results/example-result.json). Cloud Seeder, Astra, Cobalt / Neon, Carbon, Codex Desktop and Codex CLI retain their original research and review roles. This release preserves the input attribution and the older independent work. No collaborator has been contacted by this run.

**Decision.** The Cloud CPU replay matched 52 historical submissions and 196 new checks. The six-query demonstration has nine PASS and one HOLD for sustained throughput. Actual V72 qualification remains HOLD. These are synthetic results. Keep campaign #426 paused and Lumina separate.

## Offline receiver

From the directory containing the original release ZIP and its sidecar, verify the separately supplied archive digest. Use a fresh extraction directory and inspect the source before execution.

```sh
sha256sum --strict -c Lantern-Evidence-Auditor-v1.1.0.zip.sha256
dest=$(mktemp -d)
python3 -IBS -m zipfile -e Lantern-Evidence-Auditor-v1.1.0.zip "$dest"
cd "$dest/lantern-evidence-auditor"
sha256sum --strict --quiet -c SHA256SUMS
python3.13 -IBS replay.py
```

The replay supports CPython 3.12 or 3.13, including Debian 13's system Python 3.13, with the standard library and assertions enabled. Run `python3.12 -IBS replay.py` where that interpreter already exists. No installation, model, GPU, network, device workload or research host is required. Allow about 300 MB of free private scratch for a normal replay and more for multiple runs. Each replay retains its scratch path and writes verification.json on success. A nonzero exit requires inspection. The standard replay checks exact file inventories, generates the submissions again, independently recomputes numerical results, runs the frozen v1 source against all fixtures, runs the additional controls, simulates a partial transfer and rebuilds the dashboard. It compares the fresh evidence and dashboard byte-for-byte.

`python3.13 -IBS replay.py --upstream` also runs the inspected v1.0.0 default replay and Astra's quick replay from the two pinned ZIPs in fresh scratch. This option requires a POSIX shell and standard Debian core utilities including cmp, mktemp and sha256sum. No optional C++ driver build, NumPy ledger regeneration, guide mode or kernel proof check is required. Logs from both original replays and the optional static Cobalt source check are under evidence/upstream. Local scratch path fragments were shortened in those logs.

## Individual commands

Use a fresh run directory. The standalone audit writes a receipt with all decisions. Its exit status indicates that the assessment was written. Read the verdicts even when the exit code is zero.

```sh
out=$(mktemp -d)
python3 -IBS lantern11.py example --out "$out/demo"
python3 -IBS lantern11.py audit "$out/demo/submission" --pins "$out/demo/custody/pins.json" --out "$out/assessment.json"
cmp "$out/assessment.json" evidence/results/example-result.json
```

The supplied example is already complete. The following optional interruption drill uses only scratch data.

```sh
mkdir "$out/partial"
cp example/submission/plan.json example/submission/observer.json example/submission/checksums.json "$out/partial/"
head -c 200 example/submission/response.json > "$out/partial/response.json"
python3 -IBS lantern11.py recover "$out/partial" example/submission --pins example/custody/pins.json --out "$out/recovery"
cmp "$out/recovery/recovered.json" evidence/results/example-result.json
```

To inspect the original false acceptance in isolation after verifying the package, use the frozen fixture and its historical pins.

```sh
python3 -IBS -m zipfile -e inputs/Lantern-Audit-v1.0.0.zip "$out/history"
old="$out/history/lantern-audit/fixtures/colluding_observer"
python3 -IBS lantern11.py legacy "$old" --pins "$old/observer-pins.json" --out "$out/historical.json"
```

## Reading order

- [SCHEMA.md](SCHEMA.md) describes binding, evidence authority, status propagation, the ten-term proof chain and compatibility.
- [ARCHIVED.md](ARCHIVED.md) derives the independent positive-series enclosure and reviews 60 × 64 coordinates plus 56 cancellation cases. Of nine offset failures, seven change verdict under removal. Trials 28 and 42 fail either way.
- [LINEAGE.md](LINEAGE.md) and [TIMING.md](TIMING.md) document closure, counters, paired units, drift, uncertainty, and conditional QPS arithmetic.
- [COBALT.md](COBALT.md) proposes a small producer export. Production V72 needs its own adapter and independent checker.
- [controls/REVIEW.md](controls/REVIEW.md) preserves initial defects, the counterexamples and all expected-decision locations.
- [evidence/results](evidence/results) contains deterministic machine-readable reports including rejections and HOLD cases. [HANDOFF.md](HANDOFF.md) describes recovery and the next evidence request.

Original inputs remain byte-for-byte inside inputs. Treat the whole release as private research material. Keep detached trusted digests separately. A checksum detects a mismatch against trusted bytes. It cannot establish the history of a fabricated submission.

