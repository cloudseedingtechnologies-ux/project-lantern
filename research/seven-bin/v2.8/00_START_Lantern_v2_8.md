# Lantern v2.8 • Two decisions inside one grid cell

Astra and the Constellation Crew · 27 December 2026 Pacific · Private research checkpoint

## Open the equations

The links open the actual files. The PDFs zoom cleanly. No image preview in chat is required.

- [Lantern_Equations_Large_Print.pdf](private-source-omitted) • Six pages from the old rule to the new proofs.
- [Lantern_v2_7_Equations.pdf](private-source-omitted) • Original sheet, also included under parent.
- [Lantern_v2_7_Equations.png](private-source-omitted) • Previous large image.
- [Lantern_v2_8_Equations.pdf](private-source-omitted) • New one-page sheet.
- [Lantern_v2_8_Equations.png](private-source-omitted) • New large image.
- [Lantern_v2_8.pdf](private-source-omitted) • Nine-page proof draft and tests.
- [Lantern_v2_8_Results.csv](private-source-omitted) • Empty entries mean the comparison was not run on that panel.
- [v2.8 folder](private-source-omitted) • [v2.7 folder](private-source-omitted)

## Scientific decision

The four-anchor policy resolves the two v2.7 inputs with one BF16 candidate each, seven signed checks, the old precision ceiling and exact relative tolerance 1/10. The feasible input returns the smallest positive BF16 number in coordinate 63 with all other coordinates zero. The adjacent input is infeasible by the nearest-word proof on page 2. It remains a refusal in the delivery ledger.

Atlas certifies 6,661 of 6,940 feasible requests and refuses all 3,094 infeasible ones. On the 1,152 new probes it leaves 252 feasible requests unresolved. A separate wide polynomial design covers 6,940 of 6,940 on this same synthetic collection. It changes the cost mix, was refined after inspecting failures and is not the matched narrow-slot comparison. These two results should stay separate. No thresholds were relaxed.

## Reproduce from the archive

Place the original ZIP and its checksum in the same folder. Use a shell there. The research programs need Python's standard library only. The recorded version is CPython 3.12.16. Run the last command for full replay in a new destination. It uses three concurrent workers. It regenerates all seven ledgers and compares uncompressed bytes.

```bash
set -eu
umask 077
sha256sum --check --strict Lantern_v2_8_Portable.zip.sha256
work="$(mktemp -d)"
unzip -nq Lantern_v2_8_Portable.zip -d "$work/kit"
cd "$work/kit"
sha256sum -c --strict --quiet SHA256SUMS
python3 -IBS verify.py
python3 -IBS verify.py "$work/new"
```

The quick check covers the source pins, predecessor, ROMs, reference controls and ledger joins. REPLAY.json records the full pre-release replay. The two historical inputs are in evidence/pair.csv.xz. Read atlas_mask in decimal, with 127 meaning all seven and 0 meaning none. A missing delivery alone does not prove impossibility. Independent mathematical sign checks are in checks/endpoint.py. The compressed prefix ledger contains the final experimental decisions for all 10,034 inputs. The referee may consume extra precision and is excluded from online selection.

## Continuity

The previous archive had SHA-256 10753de076d69693f6161f67d5f3b5f06c064d274c897f772d508d214e228679. Its extracted contents, including all 68 internal hash entries, remain under parent. Use that directory to select v2.7. The primary implementation is engine.Atlas with checks/packed.py. See COST.md for caps and checks/ENDPOINT.md for the sharp bracket. The alternative is predicate.certify. Scientific receipts and the input order digest are in evidence.

The history directory retains the earlier harnesses and a stopped comparison that treated the zero shortcut as an ordinary route. The corrected join checks zero separately. The first polynomial allocation missed two earlier feasible cases. The circular contacts motivated identity testing. A tighter truncation allowance restored the two earlier cases. Two later high-order contacts motivated the prefix criterion. Source pins record those stages. These panels are now regression data.

Next decisive test — freeze both policies before drawing unseen nonradial contacts, compare memory traffic and work at equal cost, and obtain external replay. The seven-bin theorem does not settle general flat inference. Real V72 remains HOLD. Archived 407 stays quarantined and campaign 426 stays paused. No native or GPU work, challenge scoring, public sharing or overwrites.
