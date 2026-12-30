# Lantern Evidence Auditor v1.2.0

**Codex Desktop · Codex Cloud · 27 December 2026 · offline synthetic evidence**

**Real V72 remains on HOLD.** The receiver retains a provable contradiction even when the producer supplies no proof. It also detects two wrong certificates on an archived CPU router using its default arguments. Both failures survived the isolated divider change. Keep the affected fast and Tier 1B paths outside trusted certification.

Open [the interactive dashboard](dashboard.html) locally to compare builds and inspect decisions. Start with [HANDOFF.md](HANDOFF.md) for the crew’s next checks. Source inputs and historical records are private.

## What changed

| Question | Verified result | Evidence |
|---|---|---|
| Can a missing proof hide a conflict? | All three original impossible references now fail with proof verification on HOLD. No acceptance in either version. | [12 historical and 12 native checks](evidence/results/references.json) |
| Can the reference router reach Tier 1B? | All 132 value rows identical, exact answer 1. It accepted 1.25 at a 10% limit. | [Default fixture](native/ROUTER.md) |
| Is turning off selective fallback enough? | The fast path accepted zero with a zero ceiling for a positive answer near 4.849 × 10⁻³⁰⁶. Relative error 100%. | [One-page records](evidence/results/defaults.json) |
| Did Astra’s direct probe reproduce? | Yes. The isolated divider change fixes the two wrong 32,769 and 32,804 constant-row results in that probe. Other failures remain. | [Direct cases](native/DIRECT.md) and [gap sweep](native/GAP.md) |
| Which offsets changed accuracy? | 38 of 60 returns met tolerance. Of nine failing offset trials, seven changed outcome and two were already wrong. | [Exact binary32 reconstruction](ARCHIVE32.md) |
| Does bit agreement certify accuracy? | No. In the separate Q8 study, 671,360 cases matched the prescribed bits and failed numerical tolerance. | [Study and limitations](study/README.md) |

The integrated receiver reproduced **607 of 607 expected controls** on CPython 3.12.14 and 3.13.5. It also checked 4,896 reference configurations and 880 mixed chronology records. Separately, the unchanged predecessor matched its 248 controls. Expected outcomes include deliberate failures, declines and inconclusive evidence. These counts overlap. They do not estimate real-world performance.

## Verify and replay

Use a fresh private directory on a Linux machine with CPython 3.12 or 3.13. The main replay needs only the standard library, including zlib. The shell snippet assumes GNU coreutils and unzip. Set `EXPECTED` to the digest received separately from the sender before running these commands next to the ZIP and checksum. Stop on any discrepancy.

```sh
set -eu
umask 077
archive=Lantern-Evidence-Auditor-v1.2.0.zip
test -n "$EXPECTED"
printf '%s  %s\n' "$EXPECTED" "$archive" | sha256sum --check --strict -
sha256sum --check --strict "$archive.sha256"
unzip -tq "$archive"
SCRATCH="$(mktemp -d)"
unzip -q "$archive" -d "$SCRATCH"
cd "$SCRATCH/lantern-evidence-auditor-v1.2.0"
sha256sum --check --strict --quiet SHA256SUMS
```

Review the source before execution. Use a supported interpreter name. The following commands write to absent paths outside the extracted release. Keep assertions enabled. Do not generate caches or extra files in the release directory. A replay checks the exact file inventory at both ends.

```sh
nice -n 15 python3 -IBS replay.py --out "$SCRATCH/short"
nice -n 15 python3 -IBS replay.py --upstream --out "$SCRATCH/full"
nice -n 15 python3 -IBS tests/cli12.py --out "$SCRATCH/commands" --upstream "$SCRATCH/full/upstream"
```

The two replay modes are alternatives. The first regenerates all integrated reports, six examples and the dashboard, and checks the saved C++ and long-study evidence. The second also replays the original v1.1 package and two reviewed Astra scripts in fresh scratch. To compare interpreters, repeat the second command with `python3.12` and `python3.13` and distinct destinations. The new `verification.json` files record actual interpreter versions and result-file digests. Preserve failing receipts. The command tests cover 21 invocations with the legacy example included.

**Optional work** · No C++ source from the private 412 archive is needed for readback. Independently recompiling the W142 fixtures requires that original reviewed archive and a C++23 compiler with 128-bit integers. The [direct](native/DIRECT.md), [two-token](native/GAP.md) and [router](native/ROUTER.md) guides give the separate commands. The [study](study/README.md) includes its own independent C++ source, data, sample replay and multi-hour full replay. No long run starts automatically. The dashboard runs offline. Its optional automated layout test uses Playwright and Chromium.

## Try the contradiction in isolation

From the extracted root, with SCRATCH still set to the external directory, run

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
- [Latest included Astralis checkpoint](.astralis/lantern-v12/000006/CHECKPOINT.md) · [Handoff plan](HANDOFF.json)

This receiver accepts a restricted synthetic profile. The archived simulator is separate. None of the replays authenticates a historical observer, qualifies a real engine or establishes throughput, model quality, hardware availability or resource fit.
