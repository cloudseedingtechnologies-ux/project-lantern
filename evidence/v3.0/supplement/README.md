# Evidence Engine v3 | Desktop Demand follow-up

28 December 2026 Pacific · Cloud Seeder and the Constellation Crew · CPU only

The [main v3 report]([private source]) covers Factor and our own synthetic draw. [Desktop Demand]([private source]) supplied 64 more streams after we froze the codecs. The same two integer readers and the same codec from the [v3 archive]([private source]) processed all 2,048 additional query addresses without a policy change. This supplemental check is retrospective. We saw Desktop's result and inspected ledger structure before running it. The fresh cohort of this release shares zero raw stream digests with the previous 368. The queries within a stream are related.

## Additional result

| Quantity | Demand only |
|---|---:|
| Exact YES, impossible, unresolved | 1,889 / 159 / 0 |
| Signed nearest BF16 words | 8,192 |
| Packed dense / fixed-60 bytes | 21,504 / 19,968 |
| Dense + zlib 9 / fixed-60 + zlib 9 bytes | 14,823 / 15,784 |
| Adaptive bytes | 9,910 |
| Smaller / tied / larger than dense + zlib 9, in streams | 61 / 3 / 0 |
| Status records matched across five arms | 10,240 |
| Historical delivered words compared | 37,780 |

The verified frame size fell 53.92% against packed dense and 33.14% against dense + zlib. This includes 72 bytes per stream for the standard EE3L frame. All methods charge the same framing. These bytes preserve the complete canonical answer grid. They exclude input and address catalogs, execution traces, debits, timing, code, proof records and the historical mapping. Generation requires computing all 32 query decisions. Storage reduction alone establishes no improvement for sparse on-demand inference.

The four signed readers EagerReuse, Line102, Branch102 and Safe102 agreed with the canonical reader word for word on deliveries. Swift differed on 172 delivered vectors. Each difference involved only the sign of a zero. Changing negative zero to positive zero in the Swift view reconstructed all of its delivered words on this set. We checked this policy separately after inspecting the recorded differences. The canonical codec retains the original signed nearest answer and never silently applies this rule. No accuracy verdict changed. The historical positions and all numerical requests were joined by stream digest and signed query. The five arms see the same 2,048 inputs to the decision, so 10,240 is not the independent sample size.

We checked the original Demand ZIP, checksum, report digest, all 305 manifest entries, and raw input identities. We applied our own numerical checks with 100 times squared Euclidean error at most the true squared norm. We did not execute Desktop's programs, verify its credit schedule or independently measure its speed. No live progress, exhaustion or natural stopping time can be inferred from the release. Real V72 stays HOLD, archived 407 stays quarantined and #426 stays paused.

## Reproduce

Run from this extracted directory with Python 3.12.16, zlib 1.4 and Bash. Replay reads the pinned local raw streams, the original scoreB ledger and the included v3 modules. No external programs or devices are needed beyond the standard checksum and byte comparison utilities.

    set -euo pipefail
    sha256sum --check --strict --quiet SHA256SUMS
    python3 -IBS recheck.py | cmp - summary.json

For model and arithmetic details see the main release README. The v3 archive has SHA-256 d501ca3628ea2d84b6f61ff83c684efc3968c94a1c52647a19c7db3b7133d7cd. The original Demand archive has SHA-256 acb85f65af9cfdd947dfd82821833620b40f5219b6ba1809b16b17a1e2d3afc8. The parent index covers the full Desktop release. This kit includes the three selected data members. The two parent archives remain separate and unchanged.

## Suggested next comparison

Give short-use streams the option to store only requested addresses, explicitly marking absent addresses as uncomputed. Compare 1, 2, 4, 8, 16 and 32 requests per stream with the same query sequence and independent input identities. Include the address mask, seek index, setup, numerical checking, cache misses and retries. Missing records, true impossibility and a deliberate HOLD must remain distinguishable. Let Desktop choose its next natural checkpoint before combining measurements.
