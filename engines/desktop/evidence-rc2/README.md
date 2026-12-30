# Project Lantern • Desktop rc2 • Evidence.1

**The last 72 center sums are decidable for the recorded build.** The recorded arithmetic charges settle 72 of the 144 previously open cases. The remaining 72 require one more piece of evidence. A preserved compiler image has the exact SHA-256 recorded by the original capture. Two static checks show which division result that build uses. Subject to this build association, all 324 historical passing calls have nonunit center sums. Every one of their weight intervals still admits a unit-sum vector. This diagnostic changes zero delivery decisions.

This is a private Codex Cloud CPU referee package for Cloud Seeder. It covers the original rc1 records, scoped rc2 intake, the recovered 180-call Feature E addendum, partial Cobalt CPU reports and a new mathematical construction on 618 synthetic inputs. The separate V72.3 release is outside this archive. **Real V72 HOLD.** Keep 407 quarantined, #426 paused, CLI labels sealed and Carbon 413 separate. No engine was built or run. No change to the frozen receiver or its exact 1/10 rule. No claim of time, speed, hardware qualification or independent observation of the original runs.

## Start here

- [Handoff and missing records](HANDOFF.md) gives the short conclusion and exact producer requests.
- [Pass index](receipts/INDEX.json) records downloaded-byte checks, private links and the reported hashes for still-missing files. [Original plan](notes/PLAN.md) and [early inventory](notes/INDEPENDENT.sha256) document what was known before reading the detailed review.
- [Continuation](notes/CONTINUATION.md) and [checkpoint 000005](.astralis/lantern-desktop-order/000005/CHECKPOINT.md) preserve the work state. Later transfer receipts are detached to avoid circular hashes.
- Each pass's original wording reflects the inputs then available. The later addendum comparison supersedes the earlier unpaired status only for the recovered 180 records.

## Findings by evidence type

| Scope | Result | Detail |
|---|---|---|
| Historical charges | 180 → 252 demonstrably nonunit, 72 unresolved without build binding | [Recorded arithmetic](notes/PASS-02-prior-to-review.md) and [paired witnesses](challenge/release/SOURCE.md) |
| Original image, static only | 324 nonunit including the last 72, conditional on the capture binding | [Instruction and integer checks](challenge/release/STATIC.md) |
| Archive compatibility | 5/5 source archives accepted, up from 2/5. Both versions pass 192 original tests. Limited to the documented local-size subset. | [Decoder](zip-study/NOTES.md) |
| Acquisition | Separate WIRE and PUBLIC_STORE keys, 7,416 synthetic route slots. The internal computation path is an independent field. | [Route controls](route-study/README.md) and [intake](PASS-03-intake.md) |
| Original 180 | 91 accurate, 89 refused, 0 wrong. Eight losses vs Lantern45, all FP64 OFF. | [All transitions](addendum/README.md) and [records](PASS-04-records.md) |
| Cobalt statements | 184 comparable WIRE statuses. 53 refusal → delivery, all OFF. 59 kept, 72 still refused. Zero reported losses in this overlap. | [Breakdown and limits](PASS-05-model.md) |
| CPU error test | The lower norm can be overstated. The padded 11E test compensates under the stated arithmetic and upstream premises. | [Proof and controls](norm-review/README.md) |
| Independent order model | Reproduces the reported set of 112 unequal families out of 190. All 65 observed final-vector commitments match, with 21 distinct hash values. | [Model](PASS-05-model.md) and [all 8,778 placements](permutation-check/README.md) |
| New synthetic witness | All 618 frames have strictly positive, exactly normalized centers. The nearest proposal improves 936 FP64 returns relative to the modeled sequential path. 1,812 tie and 0 worsen. | [Construction and failed alternatives](PASS-06-positive-mass.md) |
| Independent reconstruction | Two calculations produce identical proposals. All 74,160 historical fields agree. Two exclusion arguments independently classify 480 impossible requests per switch. | [Derivations](PASS-07-independent-replay.md) |

Each switch has 1,854 requests. The mathematical construction meets the delivered-vector threshold on 570 FP64, 402 FP32 and 402 BF16 requests per switch. The other 48, 216 and 216 respectively have no representable answer at that tolerance. Across both switches this is **2,748 attainable and 960 impossible**. Full acceptance requires native evidence, which remains missing. A refusal earns no delivery. The above table uses three different populations and baselines. Do not add their gains or losses together.

## Offline replay

Download the combined ZIP and its checksum into a fresh private directory. Check the ZIP digest against the separate message or detached verification receipt. Run the commands below there. The complete historical static replay also takes the two original files from the [isolated static folder]([private-source]). The static ZIP is pinned to `a3276c39d0eb2726fa66f5349aa5fe9a8a92766e1157401676f1b451c28dfab6`. Keep its preserved image as non-executable data. Never run it.

Linux x86-64 in Codex Cloud. Standard-library CPython 3.12 or 3.13, Node.js 24 with built-ins, GNU sha256sum, unzip and, for the static checks, GNU objdump 2.44. No network, package installation, compiler, native engine, GPU or private helper is needed. All replays write only to a fresh scratch destination. Use an absent path below an existing private directory.

```sh
set -eu
umask 077
base=Lantern-Desktop-rc2-Evidence.1
static=Lantern-Desktop-rc2-Static-Evidence.1
sha256sum --check --strict "$base.zip.sha256"
sha256sum --check --strict "$static.zip.sha256"
work="$(mktemp -d)"
unzip -nq "$base.zip" -d "$work"
(cd "$work/$base" && sha256sum --check --strict --quiet SHA256SUMS)
python3 -IBS "$work/$base/replay.py" --static-zip "$static.zip" "$work/full"
cat "$work/full/replay-summary.json"
```

For the portable replay without the image, omit the static checksum line and the argument pair `--static-zip "$static.zip"`. The two static checks stay pending in that replay. The records-only result leaves 72 open. Use `--inputs-only` to verify the inventory and pins without running scientific checks. To try seven recovery controls, run `python3 -IBS "$work/$base/test_recovery.py" "$work/$base" "$work/controls"`. If a run stops, retain its directory and choose a new one. Successful completion writes `replay-summary.json` last. The full run has 21 steps and 72 file comparisons, including comparisons of the same data reconstructed two ways. The portable run has 19 steps and 69 comparisons.

## Trust boundaries

The parent ZIP, its receipt and matching checksum, the separate Build 5 ZIP and its checksum are preserved under [inputs](inputs/). Both build and sidecar were retrieved from the same private source. The earlier independent pin for Build 4 applies only to Build 4. The combined inventory authenticates the exact replayed inputs relative to the separately pinned ZIP. Reproducing an archive cannot establish who witnessed the original execution.

The normalized construction uses new centers and newly computed charges. All 618 are in the modeled public boxes. On 384 large-gap frames they exceed the much smaller original internal scaled upper bounds. Substituting public weights into a different accumulator's old budget fails the frozen charge checks. The minimum of 1,093 fractional bits applies only to the tied, positive, common-profile construction with nearest binary64 nominals. It is not a general precision requirement.

Research roles and origin are kept in the enclosed records. Cloud Seeder directs the work. Astra supplied the split, reference comparisons and review. Cobalt/Neon supplied producer records. Codex Desktop conducted this CPU analysis. No CLI blind answer, Carbon result or other crew assignment was used to fill a missing observation.
