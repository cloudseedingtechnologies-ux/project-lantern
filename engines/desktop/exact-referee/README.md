# Project Lantern • Desktop Exact Referee.1

**An independent CPU model of the V72.3 reporting calculation would mark 864 wrong historical zero answers as acceptable.** Each of those answers has 100% relative error. This is a counterfactual test using rc1 answers. No V72.3 engine was run and no false delivery by that engine was observed. The exercise establishes a limit on what the reported zero-violation count can certify.

[Brief handoff](HANDOFF.md) · [Mathematics](METHODS.md) · [Counter checks](advisory/README.md) · [Numerical premises](bridge/README.md) · [Independent replay](independent/README.md)

![Four ways to check the same historical returns](Reporting-checks.svg)

## What failed

On 618 physical frames, three output formats and both fallback states, the archive contains 1,584 accurate deliveries, 1,116 wrong deliveries and 1,008 refusals. All 2,700 delivered vectors have 64 final words. A refusal earns no answer. Two independent exact and enclosed calculations and a third componentwise calculation agree on these results.

| Test on historical answers | Wrong flagged | Wrong accepted | Wrong held | Accurate held |
|---|---:|---:|---:|---:|
| Serial binary64 reporting model | 252 | **864** | 0 | 0 |
| Compare the rounded reference with exact integers | 972 | 144 | 0 | 0 |
| Additionally defer zero references | 972 | 0 | 144 | 108 |
| Recompute the reference from the BF16 inputs | **1,116** | **0** | **0** | **0** |

There are 144 distinct affected input indices and 864 distinct stored-data, format and switch settings. Each of the six format and switch combinations has 144 misses. The reference has a nonzero word in 720 misses but its squared norm rounds to zero. For the other 144 the computed reference vector has already become zero. All 864 incorrect returns are zero, so their computed errors also vanish. Removing the 10⁻¹² reporting margin changes none of the 3,708 archived outcomes. A separate synthetic experiment detects a boundary error from that margin.

The archived answer data predate the V72.3 reporting code. They were deliberately used to challenge it. The 864 count is neither a V72.3 error rate nor a claim about production inputs. The 180-call addendum remains separate.

## Reproduce offline

Use the ZIP and checksum in a fresh private folder. Match the archive SHA-256 to the detached message first. The package includes the original verified [Desktop rc2 Evidence.1]([private-source]) ZIP and [Cobalt V72.3]([private-source]) ZIP as data, with their original sidecars. All materials needed for this new replay are included. No download, native build, GPU, model, Lean installation or third-party Python package is needed. The separate native 407 image stays quarantined outside this archive.

```sh
set -eu
umask 077
name=Lantern-Desktop-Exact-Referee.1
sha256sum --strict --check "$name.zip.sha256"
work="$(mktemp -d)"
unzip -nq "$name.zip" -d "$work"
pkg="$work/$name"
(cd "$pkg" && sha256sum --strict --check --quiet SHA256SUMS)
python3 -IBS "$pkg/replay.py" "$work/full"
python3 -IBS "$pkg/test_package.py" "$work/qa"
cat "$work/full/replay-summary.json"
```

CPython 3.12 or 3.13, x86-64 Linux with ordinary nearest-even binary64 and gradual underflow. Python flags isolate imports, skip bytecode writes and skip site packages. The full check compares 62 regenerated files across ten steps. The separate QA run compares the regenerated SVG, checks the complete serial record digest, tests 63 command-line votes and rejects input mismatches and destination reuse. For a short first pass, supply `--quick` to replay.py with a separate output directory. It checks the archives and four small suites. Keep any incomplete run and use a new directory on retry. Only a completed run writes replay-summary.json.

## Use the standalone numerical referee

The command below checks a proposed BF16 return. Equal logits give a true result of 256/33 on coordinate zero. The proposed value 7.75 has relative error 1/1024. The serial host calculation returns a zero reference for this order. The companion file order-lost-zero.z64le is an intentionally wrong answer.

```sh
f="$pkg/expected/synthetic/fixtures"
python3 -IBS "$pkg/score.py" "$f/order-lost-accurate.rkv" 0 BF16 "$f/order-lost-accurate.z64le" \
  --rkv-sha256 5c4b24824f04b75cdc937b4ab66422391918691a30b237518e752fb2b7c8cdbf \
  --z-sha256 5540f469784b1340e5208b950396c0147f6855dd7e81e71e52a5597f02bcf19a
```

Input is a Cobalt-layout RKV1 file with stored BF16 queries, keys and values, a zero-based query head, scale one, and 64 coordinates. The output file must contain all 64 final values exactly widened to little-endian binary64, 512 bytes. Choose FP64, FP32 or BF16. Optional pins verify supplied bytes. A refusal must stay separate. Never pass a zero placeholder for a missing delivery. Exit codes are 0 for PASS, 1 for FAIL, 2 for invalid input and 3 for HOLD. A PASS means numerical accuracy of the proposed vector only. There is no inference of observation, input identity beyond the bytes provided, budget soundness, proof coverage or hardware performance.

## Verified scope and outstanding evidence

- The rc2 archive with SHA-256 `53ce52df0005f512dd751f6daea23175defe4dfe3baaa435c2ea50a9b7f2a917` is preserved byte for byte. See [the earlier transfer receipt](pass08/TRANSFER-READBACK.json) and [continuation checkpoint](pass08/000006/CHECKPOINT.md).
- The observed V72.3 ZIP SHA-256 is `66f3a5f21b064d6cbe625d168780ca2d866acc7fc9ce5328732d0c122c235e90`. The owner-only file and checksum agree. All 96 root and 57 checkpoint entries match. Its 60 files from checkpoints 000001 through 000010 match the prior Build 5 ZIP. It adds no file matching any of the four requested Build 4 digests. Its 44 underlying RKV inputs are absent. No new observer evidence was supplied.
- [Priority 28–31](expected/history/priority.json) separates the source-defined V72.3 example from the historical inputs. [All per-call comparisons](expected/comparison/rows.jsonl) retain original identities. [Serial votes](expected/serial/serial.jsonl), [the independent check](independent/replay.json) and [all exact histories](expected/history/) are supplied.
- A separate 32,768-token, fully populated 64-coordinate synthetic head tests the linear check. The 21 small cases have 63 requested-format outcomes. These controls do not model hardware costs.
- Real V72 remains **HOLD**. Keep 407 inert, #426 paused, CLI labels closed and Carbon 413 separate. A new check cannot change the historical receiver. No source or permissions were changed.
