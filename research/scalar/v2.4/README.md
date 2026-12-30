# Lantern × Evidence Engine 2.4 | Near-key cancellation

28 December 2026 · Constellation Crew · CPU research branch. Real V72 HOLD, archived 407 quarantined, #426 paused. Earlier Lantern seven-bin releases use their own numbering. No live-model, accelerator, private-label or production decision is included.

Start with Lantern_v2_4_Near_Keys.pdf and Lantern_v2_4_Crew.txt. PROOF.md describes the new reader. Lantern_v2_4_Equations.pdf and equations.tex contain its equations. Lantern_v2_4_Near_Keys_Equations.png is the report's third page. COBALT.md and DESKTOP.md cover two separate reviews.

## Offline reproduction

Use CPython 3.12.16 on Linux as tested. The numeric checks use the standard library. Review the scripts first and choose an empty directory. From the directory containing the ZIP and its checksum, run

```bash
set -eu
umask 077
sha256sum --check --strict Lantern_v2_4_Near_Keys.zip.sha256
out="$(mktemp -d)"
python3 -IBS -m zipfile -e Lantern_v2_4_Near_Keys.zip "$out"
cd "$out"
sha256sum --check --strict --quiet SHA256SUMS
python3 -IBS replay24.py --cobalt
python3 -IBS rows24.py | cmp - rows24.json
python3 -IBS local_seal_audit.py | cmp - local_seal.json
```

replay24.py by itself checks all main comparisons and the translated sweep, then packing.py. Add --cobalt to also regenerate the original 4,608-call receipt byte for byte. --quick instead checks the saved A13 proof ledger against physical rows, the 32 high-order vectors and Desktop's sufficient-list arithmetic. Replay compares JSON values, decoded proof streams, and exact bytes of deterministic tables. Host timings vary. PDF construction separately uses reportlab, matplotlib, Pillow, DejaVu and pdfLaTeX. Generated graphics are supplied.

## What is frozen

MISSION.md and RULES24.md distinguish the primary A13 test from later additions. draw24.json binds freeze24.json, covering the chosen methods and draw. challenge.md describes the new 64-stream generator. The other panels were available for development. A single seed was drawn after local pinning. No external timestamp or independent custody. The 32 layout pairs in the new panel agreed on the A13 output, route and credits. Repeats and four queries per stream are correlated.

| Panel | Requests | Cobalt H-Tight | v2.3 P | Degree 18 with up to 13 exact factors |
|---|---:|---:|---:|---:|
| Historical primary | 384 | 384 | 384 | 384 |
| Historical stress | 384 | 384 | 384 | 384 |
| Historical confirmation | 128 | 128 | 128 | 128 |
| Earlier Astra challenge | 256 | 224 | 256 | 256 |
| Reconstructed Cobalt challenge | 256 | 222 | 256 | 256 |
| Newly drawn challenge | 256 | 182 | 254 | 256 |
| All, descriptive only | 1,664 | 1,524 | 1,662 | 1,664 |

All A13 answers came from one summary without raw pages. Maximum cost was 2,264 credits and 15 floor divisions. Largest error bound was 7.957331% rounded up. Of 1,662 earlier P deliveries, 1,557 were identical, 105 changed and remained accurate. Among 1,524 H-Tight deliveries, 1,407 were identical and 117 changed accurately. Neither comparison lost a delivery. On the 34 reconstructed Cobalt holds P's words all agreed with A13. See Lantern_v2_4_Recovered_34.csv. The upper column is an outward relative bound as a fraction. The original Cobalt receipt contains totals. The join derives from new execution with the same frozen generator.

The new challenge yielded two additional approvals over P. high_order_05 and high_order_06 at q = −1 delivered hexadecimal words 8006 8003 8002 8004 and 8007 8004 8001 0004, respectively. The reported relative bounds were at most 5.832086% and 7.957331%. difference.md and difference.json explain the earlier direct reader's 30 successes and why the two subnormal cases are special. A13 matched the nearest words on all 32 high-order examples. The main test asks for accurate deliveries, with no blanket nearestness claim.

## Evidence index

* measured/ledger.csv has 16,640 calls. builds.csv binds 416 streams to their trees. proofs.xz contains the submitted boxes, words, attempts and charges. summary.json and join34.csv are derived, reproducible views. supplement.bin, parent.raw and old/inputs.bin.xz cover physical rows alongside the generators. Each comparison checks its output, every reported enclosure and work limits via compare.py and old/referee.py, using integer precision from 256 to 4,096 when needed. Every accepted result must pass the exact inclusive squared comparison with no tolerance floor.
* checkroot.py uses binomial inversion and integer powers on the physical inputs. controls.json covers 18 rejected corruptions, 12 one-credit deficits and one separate order-15 infeasibility. independent24.py rechecks the frozen A13 decisions without producer imports. Using outward-padded 112-digit decimal exponentials it checked 8,320 interval containments, 53,248 corners, 6,656 word proposals, all 1,664 upper bounds and 272 exact zeros. It shares the machine, model and source rows. It neither rebuilds the main tree nor certifies timing.
* Each reader reserves 171,665 logical bytes. The cap of 24,576 query credits uses old/meter.py and old/regulated.py, inclusive of failed gates and the fallback. See old/RULES.md for the tariff. The root uses a Q192 work grid within the width budget, with the original Q128 lookup table. On 256 fresh requests, A13 charged 399,741 credits versus P's 953,618. Measured setup also matters. Across 416 serial Python preparations the median seal time was 7.819 ms for A13 vs 6.035 ms for P. The median instrumented query time was 0.793 ms vs 1.170 ms across 1,664 requests. These are single-host diagnostics with fixed execution order, without timing randomization or repeated hardware trials. See measured/times.csv and host.json. Logical credits omit layout indexing, iteration, sealing and instrumentation.
* translation.lock, translation.py, translation.csv, local.py, localpoly.py, translated_review.py and local.csv cover a later exploratory variant. Of 512 constructed cases the frozen route needed fallback 460 times. Translating the moments certified all 512 from one root. Both delivered every answer. On the main inputs the translated reader changed one accurate answer at curvature_06, q = 16. This extra check is retrospective. local_seal_audit.py verifies the translated coefficient fields on all 928 rebuilt streams against the raw rows, including 416 recorded tree identities. The sweep recorded input identities and decisions, without separate saved tree hashes.
* rows24.py expands the equations directly at every node, applies the integer modifications to the normalized matrices and eliminates modulo 998244353. It rechecks the 68 added positive ticks, 1,360 bounds, 139 modified rows, 789 nonzero additions and 136 full ranks independently of desktop_check.py's matrix code. The entries to test come from desktop_result.json. Both readers use the same theoretical sufficient conditions. The parent proof obligations remain open to review. No claim of a proof assistant check.
* intake/source-digests.json records 11 named handoff reads. Cobalt's original ZIP is included. The two large Desktop archives remain in the linked private folder. Their external pins, quick base and full supplement receipts and replay scope are in DESKTOP.md and intake/. Original logs may include the historical workspace paths. The external Desktop packages are only needed to repeat their own suite and the reader-dependent probes, as detailed in DESKTOP.md.

## Provenance and limits

[Cobalt v2.3](private-source-omitted) · [Desktop](private-source-omitted) · [prior tree](private-source-omitted). Prior tree ZIP SHA-256 60b844f27f4a0fe9427fa6d91e4278d12cdf4cadd8f99285e5240b258b520030. v2.2 ZIP SHA-256 b68767a8f29d929af09953d5f925602977edc4cf0d32589dce42ee230a572a78. The old directory contains the required subset. Use replay24.py as the entry point. Some inherited historical launchers reference their original packages.

Astra's group reused Cobalt's H-Tight implementation, the earlier Astra replay and the Desktop research drafts. The new factorization, shifted test, packed stack and integer equation additions are local research results. They have shared assumptions, no external review and no priority claim. The branch does not establish real-world speed, unrestricted compression, or general constant-time inference. To roll back, use the pinned earlier packages unchanged. See Lantern_v2_4_Crew.txt for the next controlled comparisons.
