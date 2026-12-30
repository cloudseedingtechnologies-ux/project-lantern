# Evidence Engine v3.7 | Irregular workloads

Private CPU study by Cloud Seeder and the Constellation Crew · 28 December 2026

Open Evidence_Engine_v3_7.pdf first. The reproducible totals are in results/summary.json. Numerical tolerance is exactly 1/10. The historical source is the unmodified v3.6 tree at base/ (source ZIP digest b3193bc9f63668600c515a0cb08fa93f2e6e788e4410249f380f67aeda1528a2) plus its supplemental Standby script and receipt. Original location [private source] . The parent and the two million-offer signatures were replayed at intake. All 325 parent hashes passed. This directory is an additive version.

## Offline replay

Verify the digest separately when available. Use CPython 3.12.16 or a compatible runtime. Only standard libraries are needed for the experiments. From a private directory containing the archive and checksum run

    set -eu
    umask 077
    sha256sum --strict --check Evidence_Engine_v3_7.zip.sha256
    work=$(mktemp -d)
    python3 -IBS -m zipfile -e Evidence_Engine_v3_7.zip "$work"
    cd "$work/Evidence_Engine_v3_7"
    sha256sum --strict --quiet -c SHA256SUMS
    python3 -IBS replay.py

The default verifies 13 tasks, using up to three CPU workers. Expect several minutes. Use --serial for one worker, --quick for a reduced review, or --ancestry to also replay the previous release and its separate Standby study. Keep new files out of the extraction. Recorded clocks are inputs to the summary. Run python3 -IBS meter.py with stdout redirected outside the tree for new samples. Optional paper.py takes a new PDF path and requires ReportLab plus IBM Plex Sans and DejaVu in the listed system paths. Its figures are static. The release uses deterministic PDF metadata.

## What to examine

- PLAN.md, traces.py, fresh/ and METHOD.md explain the policy, local pre-draw pins, precise clocks, numerical references and the no-loss proof. No local digest provides external timestamping. Timing units do not promise CPU latency. Numeric panel generation is separate from serving. Twelve schedules repeatedly address the generated data.
- lab.py and lookup.py implement selected index residency. results/index.csv prices the layouts. experiment.py checks the main ledger against a second event clock. results/requests.csv combines the individual files. Flag compressed_reads=1 identifies live reads from the packed bytes. Other arms simulate time and score protected words offline. A lost result includes a lost correct exclusion. The fields older35 and lost35 apply to the two-tick rows only.
- For strict chronological replies choose immediate against v3.6. The follow-up terminal option preserves those commitments and adds three independently ticketed results on the main schedules. See results/follow.csv and results/ends.csv. For the v3.5 incumbent use results/earlier.csv separately. A simultaneous union is impossible under the prescribed tariff.
- rescue.py and RECOVERY.md identify exactly when old slots can be used again. results/slots.csv splits the original adverse sensitivity and a holdout of new arrivals over the same numerical panels. follow.py includes subsequent FIFO and simple deadline controls. Never add gains on overlapping tests or across service prices.
- firefly/README.md and runs.csv document 135 synthetic retrieval runs. Use policy fund for chronological delivery. trim.csv is an exploratory traffic reduction. shots/README.md and results.csv document a 128-panel Bell simulation with a missing-outcome audit. The trusted reveal must be the original outcome. transfer/README.md, metrics.csv and observables.csv report exact Steane examples and a negative pairing control.
- history/ preserves superseded drafts. clock-draft wrote a provisional tick marker into a noncontiguous array, corrected before scoring. missing-import stopped before calculating anything. early-trigger drafts failed the alternative v3.5 agreement check because a newly full group could launch before its last arrival. The corrected version pins that trigger to its actual time. No numerical seeds were replaced. Parent logs are included for convenience.

Real V72 remains HOLD, archived 407 stays quarantined and #426 paused. No blind labels, native benchmarks, production edits, external claims or new physical quantum measurements. Preserve the losers alongside the winners. Suggested next study is a preregistered comparison of chronological slot reuse, measured CPU service and real archive rows, with a separately provisioned random audit for any missing original shots.
