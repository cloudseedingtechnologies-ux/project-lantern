# Mosaic decision archive v1

## Purpose

The archive reproduces an **ordered decision ledger** for one policy. The numerical reader and referee must judge the true target before any decision is credited. Neither the archive nor an entry called proof supplies those underlying computations. Keep original input wires, numerical evidence, policy source, packet construction records and any separate custody evidence.

In particular, two rows may have identical rounded words and opposite feasibility. The dictionary indexes the raw stream digest, preserving distinct inputs even when prepared packets coincide. Every request retains both signed query components, its explicit state, risk, costs, exact returned bytes and a 32-byte proof reference. There is no assumption that labels, nearest words, delivery and a full rounding proof are interchangeable.

## Use

From an interpreter able to import this directory, with the declared source list available, a producer can run

    import codec
    expected = codec.commit(rows)
    blob = codec.encode(rows)

Keep the expected bytes in a separate trusted record or reproduce them independently. At the receiving end use

    restored = codec.decode(blob, expected)
    if restored != independently_rebuilt_rows:
        raise ArithmeticError("decision mismatch")

The comparison at the end is available in the research replay and can detect a mistaken upstream commitment. The transport check alone requires the trusted 32-byte commitment. If that commitment comes from the same source as the untrusted archive, the receiver has no independent guarantee about source identity. This study replays equality to the original ledger in memory. It does not establish external custody.

The input is a nonempty list of dictionaries. One UTF-8 policy string applies to all rows, at most 65,535 encoded bytes. Each raw wire maps to one prepared packet. The wire, packet and proof fields contain 64 lowercase hexadecimal digits each. Queries a,b are integers of combined absolute magnitude 1 through 16. v, reads and visits are nonnegative integers bounded by 24,576, 4,294,967,295 and 15 respectively. The risk mask lies in 0 through 15. YES carries four finite lowercase BF16 words separated by single spaces. HOLD and IMPOSSIBLE carry an empty string. Zero signs are explicit. Duplicate rows are valid. Input order is preserved. The implementation targets small trusted research panels up to one million rows with a 128 MiB payload bound. It materializes the entire ledger and is not a streaming or memory-bounded production reader.

## Representation and costs

All six methods have a common 9-byte header (MDC1, mode, 32-bit count), a 32-byte SHA-256 trailer covering header and payload, and a separately charged 32-byte reference pin. The pin covers the exact canonical JSONL after the ASCII domain string Mosaic/decisions/1 and one null byte. Each record uses sorted keys, no whitespace between fields, ASCII escapes and a final line feed. Numeric multibyte fields use big-endian order.

| Method | Payload |
|---|---|
| jsonl | Canonical records |
| fixed | Two-byte policy length, UTF-8 policy, then 114 bytes per row. Two 32-byte stream hashes, two signed query bytes, one state and risk byte, eight word bytes including empty padding, 2+4+1 charge bytes and 32 proof bytes. |
| jsonl_deflate | zlib level 9 over canonical records |
| fixed_deflate | zlib level 9 over fixed payload |
| columns | Policy, first-use wire and packet dictionary, stream indices, ten transposed metadata columns, eight bytes per YES and all proof hashes |
| mosaic | Same dictionary and proofs as columns. Only the indices, metadata and YES words are compressed together with zlib level 9. |

For D distinct raw streams, N requests, Y deliveries and L policy bytes, the uncompressed columns method costs

    73 + (2 + L) + (4 + 64 D) + ((w + 10) N + 8 Y) + 32 N

where w is 1, 2 or 4 bytes for D at most 256, at most 65,536 or above. Mosaic replaces the parenthesized metadata term by the exact compressed byte count. It may lose against general compression when many proof references coincide or packet hashes repeat across distinct streams. Its purpose is to retain full evidence references while separating them from the compressed section. Proof digests generally impose a substantial floor. A missing evidence object cannot be reconstructed from its digest.

In each row the high nibble of the tag selects HOLD, YES or IMPOSSIBLE in that order. The low nibble is the risk mask. For valid rows, pulling dictionary entries by index restores both stream digests. The byte transpose is a permutation. YES tags determine precisely where every returned word belongs. All record positions have independent proof references. The decoder checks lengths, prefix order of the dictionary, legal values and the expected canonical commitment before returning anything. This gives exact list round-trip, including duplicate positions and signed zeros. The incoming archive can also be checked bytewise against the separate stored archive digest when exact transport bytes matter.

## Checks and timings

Run `python3 -IBS codec.py` to check 22 deterministic negative cases plus a valid round trip. The controls include re-encoded changes to raw identity, packet, proof, policy, signed zero, query, status, order and charges. Every such altered valid archive has its own freshly computed trailer. Malformed inputs exercise nonfinite words, oversized counts, invalid masks and noninteger query types.

`codec.run(rows)` additionally validates exact output equality and byte stability for all six methods. The returned metrics contain the full size including the separate pin, a Mosaic byte ledger, pin hex, archive digest, zlib version and a timing subobject. Comparisons are within one runtime. Different zlib versions can produce different compressed bytes for equal rows.

Each method is warmed and then measured six times in rotating order. Nanosecond elapsed samples and medians include input validation and framing on encode, and envelope validation, reconstruction, schema checks and commitment verification on decode. JSON readers also check for exact canonical spelling. Issuing the independent commitment is timed separately once per round for equal accounting across methods. Add the common commitment time to encode and decode medians for a modeled serial estimate. Direct test comparisons, disk I/O, scientific proof generation, archive signing, storage of original evidence, compression workspace and network costs are outside these in-memory timings. Archive bytes and elapsed costs are separate from the numerical query tariff.
