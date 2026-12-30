# Carry 1.0.0 historical inputs and independent checks

The original six synthetic groups contain 125 distinct physical streams and **61,499 distinct triples of raw digest and signed query**. Split delivered 59,381 accurate BF16 vectors and excluded all finite BF16 vectors for 2,118 queries. No query remained open. The recheck recovers every nearest signed word from original rows, tests every delivered vector independently, reads every scored packet interval and checks its containment and verdict. No archived reader runs.

This is a retrospective audit of existing evidence. Earlier work had already exposed these scores. Designated queries are a subset of the historical total. Streams within and across groups include deliberate relationships. There is no independent sampling, model qualification or performance claim here.

## Coverage

| Archive group | Streams | Calls | Delivered | Impossible | Numerical differences from nearest | Additional zero-sign differences |
|---|---:|---:|---:|---:|---:|---:|
| history | 68 | 30,491 | 30,096 | 395 | 0 | 33 |
| dev | 25 | 13,600 | 13,029 | 571 | 1,020 | 0 |
| fresh | 10 | 5,440 | 5,278 | 162 | 0 | 62 |
| blind | 10 | 5,440 | 5,346 | 94 | 0 | 2 |
| witness | 6 | 3,264 | 2,374 | 890 | 0 | 0 |
| quest | 6 | 3,264 | 3,258 | 6 | 0 | 2 |
| All | 125 | 61,499 | 59,381 | 2,118 | 1,020 | 99 |
| Of which designated | — | 767 | 351 | 416 | 0 | 66 |

A different nearest choice alone does not imply a failed delivery at 10%. Every one of the 1,119 differing deliveries still passes the norm condition on its actual words. All 1,020 numerical differences occur in the dev group. Eight pairs of distinct originals produced identical complete Split packets. A receiver needs the original input digest even when a new seal agrees. The 125 wires led to 117 distinct Split packets.

The test checks all 544 addresses for packet structure on every stream. Original scoring covers 113 full grids, 11 singleton selections and one selection of 16. Omitted calls are never filled in. There are 2,440 exactly zero targets, 18,171 exactly zero coordinates, 580 nearest negative-zero coordinates and no exact midpoint coordinates across 245,996 physical coordinates. The separate control suite exercises midpoints, underflow signs and equality.

| Maximum distinct key pairs J | Streams | Calls | Delivered | Impossible | Split setup estimates | Split query credits |
|---|---:|---:|---:|---:|---:|---:|
| 257 | 65 | 29,945 | 28,295 | 1,650 | 103,911,868 | 5,344,797 |
| 381 | 67 | 31,033 | 29,376 | 1,657 | 107,995,310 | 5,558,991 |
| 558 | 72 | 33,753 | 31,963 | 1,790 | 128,274,098 | 6,092,092 |
| 2,048 | 125 | 61,499 | 59,381 | 2,118 | 312,403,053 | 11,225,069 |

These rows are nested. All six quest streams exceed 558 sites. The originals include 92,949 occupied key pairs in aggregate across seals. Among them, 10,809 have zero signed sums in all four lanes. Their 89,221 physical tokens still contribute to the denominator. Retain all such keys when evaluating a new method.

## Standalone use

Use an independently supplied top-level digest. In this directory with Bash and standard Python including lzma, run

    set -euo pipefail
    sha256sum --quiet -c SHA256SUMS
    python3 -IBS controls.py | cmp - controls.json
    python3 -IBS verify.py | cmp - verified.json

The second Python command takes approximately one CPU minute on the original host. It reads the unmodified packets, build receipts and score ledgers, verifies their parent pins and recomputes the numerical evidence from scratch. No ZIP, network access or Python package installation is needed.

The optional full source check additionally requires the **original Carry archive**. Use a separate, independently verified ZIP. No extraction or source execution is performed.

    python3 -IBS source.py /absolute/path/Lantern-Desktop-Carry-v1.0.0.zip | cmp - source.json

That check verifies every original member and all 61,499 omitted full event bodies in the external archive. It joins the Carry event identifiers and signed ledger fields, compares decoded packet values to the exact Split traces and recomputes per-query prices from recorded operation counts. Its receipt is preserved even if the original ZIP is unavailable. The numerical replay alone does not reprice events.

## Python API

From this directory, a standalone example is

    python3 -IBS - <<'PY'
    import sys
    sys.path.insert(0, ".")
    import cohort
    metadata = cohort.metadata()
    n = 0
    for panel, name, family, rows, calls in cohort.cases():
        m = metadata[panel, name]
        n += len(calls)
        print(m["group"], panel, name, m["sites"], m["setup"], len(calls))
    print(n)
    PY

- cohort.cases() yields the original panel, name, family, tuple of 2,048 six-int row tuples and a list of call dictionaries. a and b are signed integers. index starts at one. target is the original designation. decision is YES, IMPOSSIBLE or HOLD. words contains four unsigned BF16 codes on delivery or an empty list otherwise. feasible is POSSIBLE or IMPOSSIBLE and nearest always contains four unsigned codes. credits, visits, public_reads, attempts, bits and route are the recorded online bill and flags. public_reads counts bytes. event and prior_event are SHA-256 digests of the historical event records. carry_decision, carry_words and carry_credits are the earlier comparator.
- cohort.metadata() maps (panel, name) to group, panel, name, family, raw, packet, seal, method_packets, method_estimates, setup, raw_reads, public_reads, sites, zero_sites, zero_rows, span_x, span_y, queries, targets, route, tails, tail_bits, quartz and extra. raw and packet are SHA-256 digests of the entire padded 20,480-byte wire and the 15,872-byte packet. seal hashes the Split preparation record without its trailing line feed. targets is an ordered list of signed pairs. route is the setup route. The historical group dev has directory sdev and its original source key is controls.
- cohort.wires() yields (panel, name, raw_bytes, packet_bytes) in identical order. cohort.unpack(raw_bytes) validates the range, unused high bits and padding before decoding. Raw rows use six consecutive little-endian nine-bit fields containing the tick plus 128, seven bytes per row. A SHA of twelve-byte expanded rows is a different identifier.
- The cases, wires and metadata functions accept a single optional group string. Group order follows the original tables. The reader retains original order within each stream. Consume complete iterators when checking coverage. verified.json includes per-stream summaries and a digest of ordered per-call evidence based on the exact transcript in verify.py.

The setup field includes Quartz plus incremental Split work. The historical logical read model charges 14,336 active bytes per full raw pass and omits unused padding. raw_reads and public_reads in metadata sum the Quartz and extra Split **setup** charges only. Across all streams those amount to 73,988,096 original bytes and 192,800,118 public bytes. Online work reads 65,041 records of 512 bytes plus 122,998 public bytes for a total of 33,423,990 bytes. Published estimates exclude a separately priced common ROM startup. Check the pricing convention before joining a newer cost table. No traffic measurement on physical hardware is asserted.

## Source and reproduction

The external archive is 82,582,010 bytes, 1,049 members and 1,048 internal hashes. Its SHA-256 is

    25315e749b21191d702c2909ff1ed3a3acd447b327073cb51abdea91a31b8b40

The source manifest SHA-256 is ef926c1ed3a7d995ce5d5163737f02d8895862c7146f191e141fd86356c705bb. The original verification receipt SHA-256 is 3cdfcf88b3b8254b35b6d3169730496c642ec1b98f2951b7c675d306df99ba90.

The bound directory includes 50 original compressed record files or group receipts, the original manifest renamed Carry.SHA256SUMS, the verification receipt and the original sidecar. The unmodified record paths are exactly those returned by cohort.members(). To regenerate the bound data, use an unused folder, verify all three pins, copy those 50 files under their original relative paths, copy the top manifest under its new name and preserve the two sidecars unchanged. Verify source.py against that copy and the original ZIP. The shell command checks the top inventory. The loader also checks the explicit original pins before accepting derived data. An internally self-consistent archive alone cannot establish provenance.

See [the derivation](METHOD.md) for the physical and packet checks. This handoff belongs to the private synthetic project. Leave real V72 on HOLD, 407 quarantined and #426 paused.
