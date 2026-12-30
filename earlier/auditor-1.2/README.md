# Lantern Evidence Auditor v1.2.0

**Public CPU replay · original study of 27 December 2026 · real V72 HOLD**

From this directory in a clean checkout, run the checks below with CPython 3.12 or 3.13. No downloads, model files, compiler or additional Python packages are needed.

```sh
sha256sum --check --strict --quiet SHA256SUMS
python3 -IBS replay.py
```

The first command checks the local public file list. The Python command also verifies the full repository because it uses the [v1.1 results](../auditor-1.1/evidence/results/) and the [two v1.2 receipts](../132-token/results/replay/). The local file list covers this export. It is distinct from the historical distribution manifest.

The receiver retains a provable contradiction even without a submitted proof. It also detects two wrong certificates on an archived CPU router using its default arguments. Both failures survived the isolated divider change. Keep the affected fast and Tier 1B paths outside trusted certification.

## What changed

| Question | Verified result | Evidence |
|---|---|---|
| Can a missing proof hide a conflict? | All three original impossible references now fail with proof verification on HOLD. No acceptance in either version. | [12 historical and 12 native checks](evidence/results/references.json) |
| Can the reference router reach Tier 1B? | All 132 value rows identical, exact answer 1. It accepted 1.25 at a 10% limit. | [Default fixture](native/ROUTER.md) |
| Is turning off selective fallback enough? | The fast path accepted zero with a zero ceiling for a positive answer near 4.849 × 10⁻³⁰⁶. Relative error 100%. | [One-page records](evidence/results/defaults.json) |
| Did Astra’s direct probe reproduce? | Yes. The isolated divider change fixes the two wrong 32,769 and 32,804 constant-row results in that probe. Other failures remain. | [Direct cases](native/DIRECT.md) and [gap sweep](native/GAP.md) |
| Which offsets changed accuracy? | 38 of 60 returns met tolerance. Of nine failing offset trials, seven changed outcome and two were already wrong. | [Exact binary32 reconstruction](ARCHIVE32.md) |
| Does bit agreement certify accuracy? | No. In the separate Q8 study, 671,360 cases matched the prescribed bits and failed numerical tolerance. | [Study summary](study/summary.json) |

The integrated receiver reproduced **607 of 607 expected controls** on CPython 3.12.14 and 3.13.5. It also checked 4,896 reference configurations and 880 mixed chronology records. Separately, the unchanged predecessor matched its 248 controls. Expected outcomes include deliberate failures, declines and inconclusive evidence. These counts overlap. They do not estimate real-world performance.

## Inspect the results

On success, expect 607/607 controls, 4,896 reference cases and 880 chronology checks. Each original 132-token failure is checked at the unchanged 10% limit. The shifted constant case has 25% error and the positive tail has 100% error. An expected failure counts as a matched control.

To keep the regenerated reports, examples and receipt, use a new path outside the checkout. The command refuses to replace existing files.

```sh
SCRATCH="$(mktemp -d)"
python3 -IBS replay.py --json --out "$SCRATCH/replay"
python3 -IBS tests/cli12.py --out "$SCRATCH/commands"
```

- `replay/results/` contains 12 reports compared byte for byte with their published versions. The run reconstructs 60 synthetic binary32 returns and checks their digest. It also verifies six regenerated example trees in `replay/examples/`.
- `replay/verification.json` distinguishes regenerated results from the two preserved reports. The original archive provenance and long arithmetic run are historical. The replay checks 3,072 saved shards against the census and checks all 14 report hashes against both historical receipts.
- The separate CLI test checks 20 outcomes using local examples. The optional private upstream adapter, original delivery ZIP and HTML dashboard are outside the public replay. The [historical procedure](https://github.com/cloudseedingtechnologies-ux/project-lantern/blob/62e28311591caedcfd1e9ba7b3db9f0efe53d798/earlier/auditor-1.2/README.md) describes the original packaging.

## Try the contradiction in isolation

From this directory, with SCRATCH still set to the external directory, run

```sh
python3 -IBS lantern12.py example --case missing-conflict --out "$SCRATCH/problem"
python3 -IBS lantern12.py audit "$SCRATCH/problem/submission" \
  --pins "$SCRATCH/problem/custody/pins.json" --out "$SCRATCH/answer.json"
python3 -IBS lantern12.py router --out "$SCRATCH/router.json"
```

Look at `heads.q1`. The registered, observed vector is accurate. Its absolute L₂ error lies outside [1000,1000]. The actual reference check and certificate fail. Proof presence and verification stay HOLD. Acceptance is false. Supplying the valid proof in `proved-conflict` changes proof verification to PASS and leaves the contradiction visible.

| Shipped example | Demonstration | Certified numerical acceptance |
|---|---|---|
| [clean](examples/clean/result.json) | Six observed deliveries, nine gates pass and sustainability remains HOLD | Yes |
| [missing-conflict](examples/missing-conflict/result.json) | Contradictory reference without proof | No |
| [proved-conflict](examples/proved-conflict/result.json) | Contradictory reference with verified proof | No |
| [known-wrong](examples/known-wrong/result.json) | Verified proof of failure, task label still correct | No |
| [equality](examples/equality/result.json) | Boundary accepted exactly despite a 70-digit point disagreement | Yes |
| [timing-conflict](examples/timing-conflict/result.json) | Correct arithmetic, impossible completion, only five deadline credits | No |

A successful command normally means the assessment ran. Read the receipt. `--require-certified` on `audit` or `recover` returns 3 if acceptance is withheld. `router --strict` returns 3 on these archived failures. The command-line wrapper returns 2 for invalid usage or conflicts such as an existing destination. An unqualified numerical result can have a perfectly transmitted envelope.

To demonstrate recovery, remove no originals. Use the clean example and create an incomplete copy.

```sh
good=examples/clean
mkdir "$SCRATCH/partial"
cp "$good/submission/plan.json" "$SCRATCH/partial/"
python3 -IBS lantern12.py recover "$SCRATCH/partial" "$good/submission" \
  --pins "$good/custody/pins.json" --out "$SCRATCH/recovered" --require-certified
```

Inspect `interrupted.json`, `candidate.json`, `fresh/` and `recovered.json`. The originals stay unchanged. Recovery requires a complete separately anchored candidate. It never fills in missing research by inference.

## Further reading

- [Receiver contract and backward compatibility](SCHEMA.md) · [Cobalt / Neon export checks](COBALT.md) · [Independent integer oracle](ORACLE.md)
- [Ledger](LINEAGE.md) · [Chronology](LINKAGE.md) · [Clocks and counters](TIMING.md) · [Historical reconstruction](ARCHIVED.md)
- [Source receipt and reproducibility](PROVENANCE.md) · [Summary](evidence/results/summary.json) · [Named controls](evidence/results/controls.json) · [Compatibility changes](evidence/results/compatibility.json)
- [Handoff notes](HANDOFF.md) · [Public replay limits](../../docs/auditors.md)

This receiver accepts a restricted synthetic profile. The archived simulator is separate. None of the replays authenticates a historical observer, qualifies a real engine or establishes throughput, model quality, hardware availability or resource fit.
