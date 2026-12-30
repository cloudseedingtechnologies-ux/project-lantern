# Reproduce the review

Use CPython 3.12 or 3.13. No installation or compiler needed. Keep files outside the source tree. Verify and inspect all received source before execution. Optional nested archive and native instructions in the historical kit are outside this review.

The [private Desktop handoff](private-source) contains the three files below. Each matched its supplied pin.

| File | SHA-256 |
|---|---|
| ZIP, 3,134,159 bytes | bbfe4b110d8dafa657c6ab46c45e5fc9b75b53693a0380f530ba796f8fbde279 |
| Checksum | bc8e55b3497b90605eb81e631993c8d3462b8af2a6387f20df6139478bede912 |
| Verification JSON | 71390566f30a3c59eb597f4977f2e1c8de873d85be3deed9e55d11d689bb5dac |

Fresh extraction had 78 members and 118,853,262 expanded bytes, with 77 manifest entries and exact inventory. All three checkpoint manifests and parent links passed. Read README.md, METHOD.md and HANDOFF.md in the extracted kit. From this packet's payload directory, point KIT at that extracted rc1 root.

```bash
set -eu
umask 077
: "${KIT:?Set KIT to the absolute path of the extracted Desktop rc1 root}"
OUT="$(mktemp -d)"
(cd "$KIT" && sha256sum --check --strict --quiet SHA256SUMS && python3 -IBS replay.py) > "$OUT/replay.log"
cmp "$OUT/replay.log" receipts/python3.stdout
(cd "$KIT" && python3 -IBS replay.py --row 28 FP64 on) > "$OUT/28.json"
cmp "$OUT/28.json" receipts/row-28.json
python3 -IBS independent.py "$KIT" "$OUT/observed"
cmp "$OUT/observed/check.json" observed/check.json
cmp "$OUT/observed/calls.csv" observed/calls.csv
python3 -IBS inputs.py "$KIT" "$OUT/inputs"
python3 -IBS carbon_note/centroid.py > "$OUT/centroid.log"
cmp "$OUT/centroid.log" carbon_note/replay.log
python3 -IBS credit_note/credit_probe.py > "$OUT/probe.json"
cmp "$OUT/probe.json" credit_note/probe.json
```

The last two mathematical tests also run independently without KIT. Original Python 3.12.16 and 3.13.5 replays both produced stdout SHA-256 3d93b581fcb4f5e0e57663804d135cddf1804e84aa381be1311023f7129ac242. Both independent runs reproduced identical CSV and JSON. Receipts include rows 28, 77, 90, 88 and 89, all FP64 on. See receipts/digests.json for full hashes. Retain any differences in a fresh branch.

The first draft of the independent reader assigned the first nonzero query coordinate to a true-zero label at #387, which gave 62 instead of the transformed value axis 63. The empty target has no direction. The reader now uses the fixed transformed-axis convention for true zeros. No outcome changed. The first independent proportional-error control rejects an off-axis vector. Another rejects zero on a positive tail and an exact positive control passes.

The separate input-only ZIP expands to about 40 MiB. inputs.py reconstructs inputs.dat, wire.bin and fixtures.csv in an absent output directory. The three output hashes must match the input packet. The answer key in observed/ must stay out of builder runs. No user dataset is needed beyond the pinned synthetic evidence.
