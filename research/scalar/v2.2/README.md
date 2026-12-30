# Project Lantern × Evidence Engine v2.2
### Certified adaptive moment trees • Private research snapshot • 28 December 2026

Read **Lantern_v2_2.pdf**. Page 5 is also a full-resolution PNG, with an editable LaTeX companion. The code and original receipts are the quantitative record. This is a scalar-key synthetic study. Real V72 remains HOLD, archived 407 is quarantined and campaign 426 stays paused. No blind data, native releases, GPU runs, publication or account changes are involved.

## Replay

Use the ZIP and sidecar in a directory together. CPython 3.12.16 and the standard library suffice on the test system. Full numerical replay takes a few minutes on one CPU worker. Logs and added files must stay outside the clean extraction. No network is needed.

```bash
set -eu
umask 077
sha256sum --check --strict Lantern_v2_2.zip.sha256
out="$(mktemp -d)"
python3 -IBS -m zipfile -e Lantern_v2_2.zip "$out"
cd "$out"
sha256sum -c --strict --quiet SHA256SUMS
python3 -IBS wire.py
python3 -IBS replay.py --full --trial
```

Expect 224 exact streams and 25 replay comparisons. For a shorter review use `python3 -IBS replay.py` for seven comparisons. The full run regenerates primary, stress and group. The trial option adds the original accounting run. Local timings and machine metadata vary and are excluded from regeneration. Replay compares the decompressed JSON lines and the exact CSV/JSON bytes. A clean pre-packaging copy passed all 25 checks. The final manifest also covers the report, exact physical input file and checkpoint. The exploratory v2.1 parent is frozen at [this private handoff](private-source-omitted). Every v2.2 reader is included here.

## The answer

| Reader | Primary, 384 | Stress, 384 | New paired confirmation, 128 |
|---|---:|---:|---:|
| A · box and covariance | 47 | 48 | 0 |
| B · Newton moments | 384 | 237 | 26 |
| C · direct histogram with first-order correction | 325 | 82 | 0 |
| G · B with page-local equal-key grouping | 384 | 375 | 78 |

G's first two scores are retrospective. The other three first-panel scores were the initial objective. Each later design was frozen in a separate step after observing the preceding panel. **Keep these denominators separate.** The confirmation was designed to challenge G's scope. It is not a broad random workload. Primary and stress each use 12 matched blocks, 96 distinct streams and 72 distinct row multisets. Confirmation uses 16 constructed multisets. Queries, order and family reuse create dependence. No claim of novelty, deployment speed, general flat inference or formal verification.

All 47 additional B deliveries after the stress root needed raw page access. Only two of the 16 pages could open. B certified 48/48 with one perturbed page and 48/48 with two. Spreading identical tokens across pages reduced both to 26/48. A won eight extreme-grid comparisons missed by B. C improved from 82 to 130 stress passes when only the arithmetic cap was removed. This gain is excluded from the headline. At least one test family favors A. The B0 coarse-remainder and A2 split-covariance results are in the report.

The first two retrospective G experiments added zero and 138 certificates. On confirmation, G preserved all 26 B passes and added 52. It succeeded on all 64 same-page cases, 14 of 32 separated signal cases and none of the 32 separated exact zeros. A repeated key is a valid equality grouping. A near key requires a separate residual charge.

## Read the records

- MISSION.md and RULES.md specify the design. draw.md, STRESS.md and GROUP.md describe the experiments. The three seed files bind local source manifests. This is an ordered local procedure with no trusted timestamp, external witness or independent custody. Do not use score.py directly.
- **primary/** and **stress/** contain corrected requests.csv, streams.csv, per-attempt trace.jsonl.xz, dense.jsonl.xz, results.json, score.json and host diagnostics. In requests.csv, yes is the budgeted certificate, root/split/open_win describe its last action. Structural drops only the tariff for comparison. first_correct and held_last_accurate are retrospective referee labels on proposed words, with missing proposals excluded. No label feeds the selector. upper is a conservative display value only on actual deliveries.
- **group/** holds the extra G ledgers and all three original readers on confirmation. inputs.bin.xz decompresses to exactly 224 consecutive 20,480-byte streams in group/builds.csv order. Decode each row as five signed little-endian 16-bit integers. Divide key and values by 128, query tick by four. Ledger positions are zero-based for opened pages, one-based for heap nodes.
- **check_storage.py** rederives 768 trees using a separate leaf, merge and encoding implementation. **proof_audit.py** rederives 224 G trees, checks the exact raw squared inequality at every box vertex for available words and verifies trace joins and nested intervals. Dense holds have no delivered words. **referee.py** separately bounds the exact target from raw rows. See referee.md for exact boundaries. These checks share the generator and runtime. Their agreement does not confer external custody.
- **audit.json** counts 22,274 budgeted reader enclosures across primary, stress and group (including controls), 2,229 extra structural enclosures and 768 diagnostic dense passes. The referee audited 25,271 in total. Across the 5,120 method calls there were 2,673 certified deliveries and zero independently observed errors. This total includes controls and reused cases. No pooled success rate is inferred.
- **width.py**, **widths.md** and **controls.json** give arithmetic checks. **report.py** is optional and needs ReportLab, Matplotlib, Pillow and local DejaVu fonts. It renders with fixed layouts and an editable math source is included separately. The TeX was supplied for editing, without a TeX compilation claim.

## Integrity and preserved failures

An early test accidentally merged root 1 again. An instrumentation pass could not handle lists. Controls also caught loose constant-key boxes. These issues preceded the first seed. The first launch then stopped at an unpopulated plain-mode counter before completing the first comparison. run.py provides zero entries there. One three-way max used by A and A2 initially cost one comparison. **trial/** retains those original ledgers. **regulated.py** prices it at two, as required. The independent AST rewrite in width_tariff.py agrees that all 768 A and A2 decisions, words, schedules and completed numeric traces stayed the same. Some denied operations changed. Earlier denial can leave more unspent credits. The auxiliary corner checker initially expected proposed words for dense holds. It now explicitly checks that none were emitted. No sample, scoring rule, reader mathematics or threshold was changed to resolve these issues.

## Follow-up

For a new version, test a charged, mergeable directory of repeated keys crossing page boundaries. Vary duplicate frequency, page distance and logit perturbation independently. A valid design must count key identification, directory overflow, full backup and verification work. Keep an exact-grid control, the separated zero controls, A's extreme-key wins and blind fresh cases. Start with matched logical budgets before proposing any GPU study.
