# Lantern CrossPage Desktop v2.4.0-rc1

Private synthetic numerical study for Cloud Seeder and the Constellation Crew. The cross-page and seven-bin research lines use separate version numbers. Real V72 is on HOLD. Archived 407 and #426 are outside this release.

## Start here

- The report in output/pdf explains the results. STATEMENT.md defines the exact test. HANDOFF.md lists review priorities. INTERPRETATION.md gives the technical reasoning, qualifications and code map.
- The recommended scalar candidate MixU passed 756 of 768 requests and proved the other 12 impossible in BF16. It preserved delivery for all 744 S31 successes and changed 45 vectors. E31 kept all 744 vectors byte-for-byte.
- A challenge of 248 previously undecided planar addresses produced 124 additional answers and 124 proofs of impossibility. A deliberately harder pair defeated even a reader given the complete 15,872-byte Band summary. The Ridge experiment repairs one to four exceptional rows. The fifth-row example still requires a hold.
- Direct evidence is in evidence/scalar, evidence/planar, evidence/quartz and evidence/edges. Each records subfolder holds the method-level saved observations. Timing trials are separate from unique inputs. HISTORY.md explains failures and custody.

## Reproduce offline

Use a private new directory on Linux, Python 3.12 with its standard library, Bash and GNU coreutils. Keep the ZIP and sidecar together. Check the ZIP against the separately supplied digest. Review sources before execution. The original archives stay nested. Nothing in replay.py installs anything. The packaged PDF is ready to read. Rebuilding the PDF alone also requires ReportLab and fonts.

```bash
umask 077
sha256sum --check --strict Lantern-CrossPage-Desktop-v2.4.0-rc1.zip.sha256
work=$(mktemp -d)
python3 -IBS -m zipfile -e Lantern-CrossPage-Desktop-v2.4.0-rc1.zip "$work"
cd "$work/Lantern-CrossPage-Desktop-v2.4.0-rc1"
python3 -IBS replay.py
python3 -IBS scripts/check_pair.py
python3 -IBS replay.py --only sample
```

For a complete deterministic rebuild run the following from the extracted directory.

```bash
python3 -IBS replay.py --full --jobs 1
```

The default reserves one replay worker. Use a higher worker count only within existing CPU reservations. Reserve roughly 2 GB of free local scratch. The full suite can take hours on one shared CPU. Each invocation starts a fresh scratch tree, prints its path and retains logs and a verification.json receipt there when the suite completes. Give --work a new absent path outside the source for longer retention. No persistent process is needed. The replay uses local files only. Avoid -O for the main replay. Supplier checks also exercise a separately isolated optimized mode.

### Shorter paths

- `python3 -IBS replay.py --list` verifies file and row bindings and lists available jobs.
- `python3 -IBS replay.py --only upstream` checks both upstream projects, including Cobalt under each interpreter mode.
- `python3 -IBS replay.py --only development prospective` rebuilds the two scalar ledgers with 27 methods, checks seals and independently audits the trace calculations.
- `python3 -IBS replay.py --only plus band ridge` regenerates the last three experiments including the failed fifth-row pair.
- `python3 -IBS replay.py --review` starts from archived events for jobs with separate audit scripts. Jobs with integrated verifiers still rerun. It is a substantial check.
- `python3 -IBS replay.py --full --jobs 1 --timing` additionally remeasures host-dependent timings after the deterministic checks. Timings are excluded from equality checks. Use a fixed assigned logical CPU for timing. The original host was shared.

The default command verifies the inventory, manifest digests, checkpoint chain, row/event joins, outcomes, words and charges, together with the 219 nested source checks. This is an integrity pass. The numerical rebuild, positive and negative controls require the explicit additional commands. The small pair checker directly reconstructs both complete Band stores, verifies the signs and compares the archived receipts. The ridge job reruns the actual repair.

## Data and attribution

Prepared in the Debian 13 Codex Cloud workspace, x86-64, CPython 3.12.14. The supplied artifacts came from the private local-user Drive connection. Three original ZIPs and sidecars are in input/archives. study/intake.py pins their exact byte digests and validates the internal manifests before a replay uses them. All project changes were made on private copies. No GPU, model execution or package changes were required.

Cloud Seeder directs the project. Astra / ChatGPT provided the Evidence Engine baseline and cross-page pre-cancellation. Cobalt / Neon provided the streaming and tight-hull branch, challenge and Lean sources. Codex Desktop in Cloud carried out this integration with separately authored checks and challenge designs. The experiments do not establish any additional execution by Codex CLI on host-a, Carbon, or other collaborators.

See CLAIM.json and the local structural receipt. External replication, expert and formal review and a physical hardware study remain open. This package contains private upstream material. Keep the folder private.
