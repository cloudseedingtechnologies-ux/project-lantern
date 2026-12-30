# Project Lantern v2.5 • five anchors and signed cancellation

27 December 2026, Pacific time. Research draft for project lead and the Constellation Crew.

[Private v2.5 folder](private-source-omitted) · [Preserved v2.4](private-source-omitted)

**Decision** — Real V72 stays on HOLD. Archived 407 remains quarantined and #426 paused. No challenge labels, native candidates, GPU trials, production changes or external transfers were used.

## What changed

The acceptance condition is 100 ‖z − y‖² ≤ ‖y‖² with y the full softmax result and z the final BF16 vector. Equality passes. A zero target requires zero. Every omitted term has a charge. No refusal receives delivery credit.

* For signed cancellation, the two-center factorization meets the tolerance on 343 of 603 distinct constructed cases. All other 260 exclude every BF16 output. At the same seven fractional bits in the smooth factor, the second center adds 22 cases. Absolute Q32 covers 265. A far wider Q192 single-center control also reaches 343. Query precision, proof arithmetic, input bins and the BF16 output are separate budgets. The 603 permutations test stability only.
* The five-anchor experiment covers 95,235 prefixes on three related synthetic streams. All 476,175 prefix and anchor combinations have whole-region certificates, including 46,080 early cases. The worst certified ceiling is 9.494% rounded up. At 770 grid queries the independent dense reader matches 49,280 output words and bounds every actual relative error below 2.333%. The executable takes exact residual labels on a 1/64 grid. The continuous claim specifies an ideal contraction or a bounded exponential approximation. A physical query conversion needs a separate charge.
* The primary Q24 rule initially certified 630 of those 770 proposals. An additional 48 shared rows certify the other 140 unchanged at the sampled queries. The second route switches from a short list to a shared bank, changes 212 of 770 original vectors and certifies entire regions. These are alternative routes for the same requests.
* The shared bank takes 126,140 serialized bytes after the switch. The early list has a separate 35,328-byte capacity. Metadata, scratch, table, verifier, fallback and any retained full KV are extra. The common proof comparison fits 829 unsigned bits. Python uses wide integers.
* In the missing-sign example the general guard refuses. The 64 distinguishing bits are necessary for this family and suffice under its grammar. Its 126-bit observer answers at completed block boundaries. A separate 67-bit balanced-pair construction answers at every prefix. An unrestricted deterministic no-reread algorithm with mandatory answers needs growing storage even with two positive values.

## How to reproduce

From the folder holding the ZIP and sidecar, use an absent directory on a private system. The reference replay used CPython 3.12.16 with its standard library, a POSIX shell and GNU checksum tools.

```sh
set -eu
umask 077
sha256sum --strict -c Lantern_v2_5_Portable.zip.sha256
dst="$(mktemp -d)"
unzip -nq Lantern_v2_5_Portable.zip -d "$dst"
cd "$dst"
sha256sum --strict --quiet -c SHA256SUMS
sh verify.sh all
```

For smaller passes use one of math, cells, words or rebuild in place of all. Each call checks the manifest, prints a fresh output path and leaves the evidence there. The release logs record the four individual runs. The private temporary paths in the original logs are disposable. To replay the failed exploratory cutoff separately run the following in the extracted root.

```sh
old="$(mktemp -d)"
python3 -IBS warm50.py "$old/first"
cmp "$old/first/bounds.json" exploratory/bounds.json
cmp "$old/first/early.jsonl" exploratory/early.jsonl
```

## Where to look

- Lantern_v2_5.pdf and its TeX source contain the proof draft. Lantern_v2_5_Equations is a compact companion available as TeX, PDF and PNG.
- MISSION.md and PRECOMMIT pin the primary design and the inherited arithmetic. The parent folder holds the complete v2.4 release. The prior directory is a dependency subset.
- frozen and result contain the two separate vector ledgers. dense/READER.md and dense/COMPRESSED.md explain their direct independent reconstructions.
- checks/SCANS.md explains how the endpoint proofs apply at intermediate prefixes. The common test reads no future row. The offline certificate uses endpoint evidence.
- cancellation/RESCUE.md covers the root factorization, precision cost and the separate oracle. See cancellation/evidence/verdicts.csv for individual decisions.
- sign.py and sign.json cover the 64 lost signs. state/FINITE_STATE.md covers the every-prefix construction and the lower bound.
- REPLAY.json and logs contain the pass results. CLAIM.json pins the research statement. The exact scripts verify the finite calculations. The mathematical reductions still need outside review.

## What to challenge next

The fixed five-anchor Q24 test is the primary experiment. The compressed route was developed on these streams and the additional seeds use the same generator. The first early-list threshold j ≥ 50 left 5,490 of 46,080 combinations uncertified. Changing it to j ≥ 48 closed those gaps on the same inputs. No held-out advantage follows.

Freeze the thresholds before a new trial. Use unseen signed heads, count all guard failures, audit both sides of anchor seams and include query encoding error. Compare a second center with more bits at one center under equal total state and verification budgets. Count prefix updates, proof work and fallback reads. The next result should measure the cost of each extra certified delivery. No real-model speedup or universal flat inference has been demonstrated.
