# Lantern rc2 resume.1

This private evidence package contains a byte-matching reconstruction of **rc2-preflight.1**, the original rc1 and four supporting archives, their available sidecars, the frozen local intake and independent results. The outer ZIP is new. The [preserved preflight ZIP](preserved-reconstruction/Lantern-Evidence-Auditor-v1.3.0-rc2-preflight.1.zip) and [historical receipt](preserved-reconstruction/RECEIPT.json) have the exact supplied hashes.

Read the [preservation receipt](preserved-reconstruction/PRESERVATION-RECEIPT.json) first. The earlier in-memory store did not survive. Same-thread source was saved before reconstruction. A digest match establishes byte identity. Continuous possession of the old memory object cannot be established.

- [Results and exact denominators](RESULTS.md)
- [Private handoff and outstanding evidence](HANDOFF.md)
- [Machine-readable verification](VERIFICATION.json)
- [Frozen intake](pinned-intake/INTAKE.md) and [route supplement](pinned-intake/ROUTES.md)
- [Latest checkpoint](.astralis/lantern-rc2/000002/CHECKPOINT.md)
- [Measured requests](reconciled/all-requests.csv) and [separately unpaired candidates](route-study/unpaired.csv)

## Replay in fresh storage

Use a private directory on a CPU host. The replay uses the standard libraries of Python 3.12 or 3.13 and Node.js 24 with BigInt and built-in modules. No package installation, network, compiler, accelerator or native capture is required. The wrapper checks the sealed inventory and refuses to reuse an existing output directory. Keep the original ZIP, its checksum and the detached verification receipt together. Start in their directory. Compare the outer digest against the separately supplied receipt first.

```sh
set -eu
umask 077
sha256sum --check --strict Lantern-rc2-resume.1.zip.sha256
work="$(mktemp -d)"
python3 -IBS -m zipfile -e Lantern-rc2-resume.1.zip "$work"
cd "$work/Lantern-rc2-resume.1"
sha256sum --check --strict --quiet SHA256SUMS
python3 -IBS verify_offline.py "$work/replay"
cat "$work/replay/REPLAY-RECEIPT.json"
```

Leave the extracted evidence unchanged. Keep the output and run log in the fresh sibling. Inspect the first logged mismatch if an invocation fails. Repeating the full block creates new storage. The Python replay verifies the entire sealed rc1 result inventory. It never calls a compiler, archived router or candidate. It also checks the supplied BF16 stream in isolation before opening any result tables, verifies both rounding controls, rechecks all five archive structures, reproduces the old ledger and compares generated evidence files byte for byte.

## Interpretation and known limits

- The frozen `sources` command expects 32-bit sizes in local ZIP headers. Three supplemental ZIPs use ZIP64 local size fields. The replay records that precise rejection and independently checks the actual size fields, CRCs, byte contents and manifests. The frozen rc1 `compare` command succeeds without this import shortcut. The [alternate verifier](audit/zip_headers.py) never rewrites the inputs.
- [FREEZE.json](pinned-intake/FREEZE.json) retains an early in-memory manifest label with no identified standalone byte object. The preserved contract, sample, request and response commitments were individually checked. The [materialized sample inventory](pinned-intake/sample/SHA256SUMS) and [publication inventory](pinned-intake/SHA256SUMS) have independently checked digests. Use those for the on-disk copies.
- [Synthetic route tests](route-study/synthetic-controls.json) exercise coverage and accounting. These control objects establish no real route binding. The exact native schema and independently held observation pins still need review once delivered. The acquisition route is distinct from the internal router path.
- [Original inputs](reports/inputs.json) include evidence-specific historical sources. No implementation source inside an input ZIP is a candidate execution instruction. Use only the offline verifier above. A candidate source pin alone supplies no measured result.
- The historical receipt describes the earlier volatile environment. The [new branch](.astralis/lantern-rc2/000002/CHECKPOINT.md) records the successful filesystem replay. The earlier failed import, failed first interpretation of Astra's feasibility witnesses and superseded source fragments remain in the private evidence. The corrected join uses feasible outputs solely as witnesses.
- No native V72 qualification, model test or throughput claim is included. Real V72 is HOLD. #426 is paused. External observer custody is unresolved.
