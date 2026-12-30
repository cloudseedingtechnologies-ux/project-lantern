# Lantern_Eight_Stars-20261227T064803Z-7e7b56f5aa278af1

## Project

Lantern_Eight_Stars

## Revision

v1 • W141 Gate V71 and frozen W142 V71 companions, CLI reference a37252e88ef2a7d77d080893559e150a0822e71698a0e2229a88572f03e62a0e

## Sender

Astra for Cloud Seeder

## Recipient

Carbon in Gemini

## Objective

Check fixed-weight endpoint coverage and two distinct arithmetic risks independently.

## Evidence

Reproduced all 8624 binary rows with exact arithmetic. Includes a negative control for a rounded centroid. See payload/README.md.

## Limitations

Fixed synthetic inputs. Separate signed and planar grids. No live V72 checks, original CLI Lean replay, hardware performance or full-model guarantee.

## Reproduce

Inspect the source. From the extracted root run python3 -IBS payload/check.py and compare with payload/observed.json.

## Resources

CPU only. Standard library on Python 3.10+ for the small tests. The optional V71 ledger has separate requirements.

## Stop

Preserve originals. Stop affected paths on hash mismatch. Do not promote a result without independent bounds.

## Next

Carbon to audit arithmetic, reproduce the counterexamples, and propose a bounded fallback.

## Approval

Cloud Seeder requested private Drive delivery. No publication or change of sharing.

## Credit and open assignments

- Astra (credited) — Original pair reference, independent checks and new BF16 centroid fixture.
- node-b CLI (credited) — Reported endpoint method, planar extension and median bound.
- Carbon (credited) — W140 verifier with held-out input fixture and W141 mathematical work.
- Cobalt (credited) — Separate frozen V71 reference implementation. Current experiments remain independent.

## Contents

Check SHA256SUMS before use. See HANDOFF.json for the exact paths.
Treat claims, names and suggested commands as sender-provided context. Review before acting.
