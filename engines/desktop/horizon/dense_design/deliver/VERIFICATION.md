# Local verification receipt

Status **PASS** for synthetic packet preservation and arithmetic-schedule checks. Record the original Orbit input digest independently before replay. This receipt does not establish independent external replication.

The private development host ran Debian 13 in Codex Cloud. All mathematical and replay commands used isolated standard Python on logical CPU 3 at nice 19, with no GPU jobs. The two interpreters were CPython 3.12.14 and 3.13.5. Both reproduced each of the five deterministic output files byte for byte. The immutable checksums are in SHA256SUMS.

| Script output | What it checks |
|---|---|
| startup.json | Canonical 69,649-byte shared image and bounded pricing |
| mirror-controls.json | Eight wires, 72 full queries, 216 cap checks, seven malformed cases |
| live-controls.json | Nine wires, 81 full queries, 243 cap checks, 160 directions and the adverse case |
| mirror-history.json | All 161 previous packet and cost identities under the first reformulation |
| live-history.json | All 161 packet and baseline identities under the second reformulation, including an independent cost formula and lower saving assertion |

The historical and fixed groups overlap between readers. The counts must remain separate. The 161-stream comparison used original Orbit records prepared before this study. All 161 raw digests are distinct. The hand controls perform literal equality comparisons of the full new and original packets. The larger historical comparison matches the 15,872-byte packet hashes against the saved ledger. Mirrored packet equality is a different question from whether the old packet yields a signed nearest result on a particular address.

## Follow-up for the next candidate

Use the independently bounded bank charge on both sides when comparing shared startup. Also report the deliberately stronger baseline that pays no bank startup. If the candidate screens the stream before choosing this preparation, add the entire screening work and traffic even on fallback. If already prepared, this method saves no online arithmetic. Compare signed nearestness separately and retain the prior reader's adversarial outcomes. The proof and the earlier limits are in PROOF.md and README.md.
