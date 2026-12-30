# Split comparison reader

This offline, CPU-only adapter runs the Split reader from Lantern Desktop Carry 1.0.0 on bounded synthetic planar attention data. It provides a historical control. The arithmetic and original sealing algorithm are unchanged. The harness checks fidelity to the archived observations. Recompute each new physical target separately before asserting accuracy.

## Quick check

Use the bundle's independently received SHA-256 pin first. In this directory on Linux with standard CPython 3.12 or 3.13, including lzma, run

    set -euo pipefail
    sha256sum --quiet -c SHA256SUMS
    python3 -IBS verify.py | cmp - receipt.json

Six historical streams cover 3,264 calls across the complete 544-address domain. The archived data give 3,057 deliveries and 207 strict exclusions. Metered and unpriced outputs match the original four-word lists exactly, including the absence of words for a refusal. The verifier checks full packet hashes, setup estimates, metered costs, visits, format, attempted proofs and ROM bytes. It also checks seven exact caps, 14 shortened budgets, 26 invalid inputs, repeated queries and collisions with unrelated Python module names.

For c02_pivot at (−7,9), Split excludes every answer. At (7,−9), Split returns the four hexadecimal words 8001 8001 8003 0003. The opposite pairing holds on c03_pivot. In the earlier ledger, Carry had left all four cases open. The other streams are r02_nulls, d00_arc, d02_echo and tightA.

## Optional full historical checks

Use the unmodified original archive with SHA-256

    25315e749b21191d702c2909ff1ed3a3acd447b327073cb51abdea91a31b8b40

The first command rechecks the 1,048 original hashes, all 85 internal hashes of the inherited v2.2 archive and the source and fixture subset here. The second checks every Split observation on the six historical panels. Both commands read the archive without extracting over any file.

    python3 -IBS source_check.py /path/to/Lantern-Desktop-Carry-v1.0.0.zip
    python3 -IBS history_check.py /path/to/Lantern-Desktop-Carry-v1.0.0.zip | cmp - historical.json

The full replay on 125 historical streams recovered 59,381 deliveries and 2,118 strict exclusions in 61,499 requests. Every full packet, metered word, unpriced word and query debit matched. The original charges total 312,403,053 setup credits plus 11,225,069 online credits. These are comparisons against historical records. They do not increase the number of independent experiments.

The history checker also accepts --rows to stream the full ordered JSON-lines comparison on stdout, with the receipt on stderr. Write it only to a new private location. The receipt digest covers the uncompressed ordered UTF-8 record bytes. The archive is unnecessary for the quick check or standalone reader.

## API for another controlled study

Load baseline.py by its absolute path to avoid editing import paths. The original sources use generic module names and local path changes. The adapter loads these sources under a private module map and a private path list. It leaves callers' modules and search paths intact.

    import importlib.util
    from pathlib import Path
    path = Path("baseline.py").resolve()
    spec = importlib.util.spec_from_file_location("split_baseline", path)
    split = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(split)
    public = split.initialize()
    rows = [(1, 2, -48, 0, 34, -128)] * 2048
    raw = split.pack(rows)
    queries = [(3, -4), (-3, 4)]
    result = split.run(rows, queries)
    state = split.prepare_wire(raw)
    assert split.describe(state) == {k:v for k,v in result.items() if k != "calls"}
    for q, event in zip(queries, result["calls"], strict=True):
        assert split.ask(state, *q) == event
        assert split.ask_plain(state, *q) == (event["decision"], tuple(event["words"]))

Every row must be a tuple of six integer ticks in [−128,128]. Take 2,048 rows in a list or tuple. The query consists of two integers with 0 < |a| + |b| ≤ 16. Order and duplicates are preserved. The input wire stores six 9-bit unsigned fields biased by 128, least significant field first, in each seven-byte little-endian record. Pad 14,336 active bytes with 6,144 zeros to make 20,480 bytes. pack and unpack convert this representation. Both prepare_wire and run_wire require this exact canonical wire. The unpadded six-short diagnostic digest is a separate identity.

- initialize() materializes the cached 69,649-byte public image. Charge initialization separately. The original numerical estimate gives this step no credits. Tables are constant across streams.
- prepare(rows) computes one full packet from the input before seeing any queries. prepare_wire(raw) includes input decoding. Use only its own private state in calls. A packet alone is insufficient to authenticate the original rows.
- describe(state) returns setup, payload, packet, raw_reads, public_reads, route, tails, bits, logical_payload and pages_used. run(rows,queries) adds a calls list. The packet field is the SHA-256 of all 15,872 stored bytes. payload is that fixed reservation. logical_payload counts 544 eleven-byte addresses, four metadata bytes in each of 12 records, and four high fields for each flagged address. pages_used counts the twelve records and all occupied out-of-line records.
- setup is the original arithmetic estimate, combining Quartz and the Split extension, including overwritten work. raw_reads and public_reads are inherited logical seal-time byte estimates. They exclude table initialization, writes, packet manipulations, cache traffic, interpreter objects and physical memory measurements. Raw traffic is priced in passes over 14,336 active bytes. These estimates describe a compact implementation. The Python simulation uses more working memory.
- ask(state,a,b,cap=24576) returns a, b, decision, words, credits, visits, public_reads, attempts, route and bits. The decision is YES, IMPOSSIBLE or HOLD. A YES has four unsigned 16-bit BF16 encodings. Otherwise the word list is empty. IMPOSSIBLE denotes a conclusive exclusion, HOLD denotes no conclusion. Full-budget calls read two ROM bytes and one or two 512-byte summary records. No raw input is opened. Keep source digests and query coordinates bound to every observation.
- ask_plain(state,a,b) returns the decision and a tuple of words for host timing only. It executes the same reader body using the original uninstrumented numerical functions and a no-charge dispatch. Interpreter work for record decoding and tracing remains present. This path omits budget, operation and width checks. Use the original metered ask to judge every observation and price. Check output agreement after any timing run. A non-nearest delivery can still meet the Euclidean error condition.

## Provenance and limits

The 17 files in original/ are byte-for-byte copies of the inherited sources. Their digests and the historical ledger pins are recorded in sources.json. Two arithmetic dependencies come from the nested v2.2 source archive, which is independently pinned inside Carry. The verifier and fixture extraction are new. The test fixtures come only from prior archived synthetic experiments, with no newly scored data used here.

In early development, a missing atlas reference prevented the timing adapter from reaching the original query validation. The final harness carries this reference and compares both views. The archived reader and its source files were unchanged. The local smoke checks ran in the Cloud environment on one Linux CPU at low priority, using CPython 3.12.14 and 3.13.5. They establish fidelity in this experiment. Real V72 remains on HOLD.
