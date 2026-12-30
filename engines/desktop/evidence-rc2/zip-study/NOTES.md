# Lantern zip-local.1

This new local header reader accepts the five pinned source archives. Frozen `sources` stopped at the first ZIP64 local size placeholder. Separate file probes showed the same rejection for grid, review and the legacy archive. Frozen `compare` already handled rc1.

| Archive | Conventional | Local ZIP64 | Root digests | Frozen probe | zip-local.1 |
|---|---:|---:|---:|---|---|
| rc1 | 78 | 0 | 77 | Pass | Pass |
| Grid | 3 | 5 | 7 | Size rejection | Pass |
| Review | 3 | 28 | 30 | Size rejection | Pass |
| Carbon 418 | 12 | 0 | 11 | Pass | Pass |
| Legacy | 3 | 40 | 42 | Size rejection | Pass |
| Total | 99 | 73 | 167 | 2/5 | 5/5 |

The paired local 32-bit size fields contain `0xffffffff`. The local extra field with ID 1 then supplies two little-endian unsigned 64-bit integers in **expanded, compressed** order. The reader validates both integer values against the ordinary central directory without narrowing them. Only the local size check at frozen line 801 changes. Reversing this single substitution restores every frozen byte.

The independent Python pass decoded all 172 local headers and checked each member against the central directory, CRC and pinned inventory. The two languages agreed on each member digest, covering 172,312,363 expanded bytes. The extra test harness verified the four supplement manifests separately. The receiver's own `sources` summary still labels those manifests as uninterpreted. See [header ledger](evidence/headers.jsonl) and [report](evidence/report.json).

Both versions passed their original 192 tests. Both `compare` runs reproduced all 3,708 rc1 rows, including the same 324 historical full passes, with `results.jsonl`, `comparison.json` and `SHA256SUMS` byte-identical to the archived files. No candidate observations participated. The 180 historical calls stay unpaired. Real V72 remains HOLD.

## Compatibility limits

The new reader passed all eight positive controls and returned the expected rejection for each of 27 negative or unsupported controls. It recognizes paired, non-streaming local escapes with exactly one 16-byte ZIP64 value field, permitting other well-formed local extra fields. It preserves ordinary descriptor handling. It checks local extra field boundaries and rejects malformed framing, partial escapes, unadvertised ZIP64 fields, duplicate fields, ZIP64 streaming and unsupported central size escapes. Two test records previously passed the frozen reader and are now outside scope, one with unadvertised ZIP64 values and one with a ZIP64 descriptor. These are policy exclusions. This work makes no general ZIP64, streaming descriptor integrity or large-file claim. Existing size caps still apply.

## Replay

Use private storage and an already verified extraction of `Lantern-rc2-resume.1` as `OLD`. Run here with Python 3.12 or 3.13 and Node.js 24. The driver uses built-in modules, pins the original sources and creates a fresh output directory. All 35 synthetic archives are reconstructed in memory using fixed bytes. The CLI processes no candidate. Only the JavaScript receiver and the local test driver run. The CLI's unexported reader is also exercised by appending a test caller in memory.

```sh
set -eu
umask 077
work="$(mktemp -d)"
python3 -IBS run.py "$OLD" "$work/replay"
for file in report.json headers.jsonl receiver-zip-local.1.cjs
do
  cmp "evidence/$file" "$work/replay/$file"
done
```

The original receiver SHA-256 is `237425693992cf62c2f406dcdbd5ed9274adc679cab1b99ec31da0e85c2e1b47`. The [separate reader](evidence/receiver-zip-local.1.cjs) SHA-256 is `762f8cac6fc6a1b645b0451ec467e1b57da443e49d694720dc2349021b4ad770`. The [replacement block](local-sizes.js.inc) and [driver](run.py) allow inspection without rerunning the study.

## Observed execution

Codex Cloud on 28 December 2026 UTC, CPU only. Node.js 24.22.3 used `--single-threaded --v8-pool-size=1`. The two released-driver invocations, `python3.13 -IBS run.py "$OLD" "$OUT13"` and `python3 -IBS run.py "$OLD" "$OUT12"`, ran sequentially in fresh storage with Python 3.13.5 and 3.12.14. All nine generated files matched byte for byte between them and the initial prototype. An independent line diff confirmed one replacement of one original line by 26 lines. The existing-directory test raised `FileExistsError` and preserved all nine earlier files. No source file was modified.
