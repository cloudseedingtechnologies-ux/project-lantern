# Lantern · input-only handoff for candidate builders

This material contains the original synthetic Desktop rc1 inputs. There are no answer vectors or adjudication labels. This is a known regression set. Hold back fresh cases separately. This pack grants no permission to launch or transfer anything.

## Read the bytes

1. Verify the outer archive against the independent pin. In payload run `sha256sum --check --strict --quiet SHA256SUMS`.
2. Read inputs.dat as a little-endian uint32 count 618 followed by 618 fixed records of 33,920 bytes each, in fixture order 0 through 617. Each record is BF16, little endian, row-major. The first 64 values are Q, followed by 132 × 64 K and 132 × 64 V. Widen Q exactly to FP32 by placing the BF16 word in the high 16 bits. The full datastream SHA-256 is 28d5fe342103d3d2841617ff0396c8736a5c300c6229b290c7df155b71b51167.
3. Use fixtures.csv for the index, hashes of that BF16 record, widened Q and original framed packets, plus byte offset and framed length in wire.bin. Each frame contains eight packets, each preceded by a little-endian uint32 byte length, even when empty. There are no other fields. If an adapter uses a different wire format, retain both wire digests, decode back to the stored words and establish exact equality before pairing. Explicitly record unsupported inputs.
4. One head, dimension 64, four sinks, one cold page of 128, T=132, scale 1, no trailer. For each fixture request FP64 on, FP64 off, FP32 on, FP32 off, BF16 on, BF16 off. The switch controls selective fallback only. Call tolerance is binary64 0.1. The referee uses the exact fraction 1/10. Preserve repeats. There are 570 distinct stored tensors. Require all 3,708 request identities, even if the underlying tensors repeat.

## Evidence expected for any separately authorized candidate evaluation

- Freeze the source archive, source files, adapter, compiler, flags, build, policy, observer and runtime settings before looking at outcomes. Keep each branch separate. No recompilation of archived 407 for this handoff. No GPU, live system, #426 or changes to a source of record.
- Join on fixture index, stored SHA-256, mode and switch. Include query and packet digests, the implementation-specific route and raw status, input and output formats, rounding and subnormal settings, proof ID and bytes or explicit absence. Record native ordered weight endpoints, sums, carry decisions, midpoint/radius and applicable component evidence at their actual precision. A different implementation needs its own proof semantics.
- Record complete nominal y and actually returned z after any shrink and rounding. Preserve raw bits for all 64 coordinates and a lossless widening to binary64 little endian. Include the four pre-output budget terms, claimed E_pre and output diagnostic separately. Mark empty output on refusal. A missing row is incomplete. Keep raw logs and hashes. No scoring an answer from a helper or a reference as a delivery.
- Report both claim accuracy and full proof quality. Keep explicit failures, missing proofs and refusals distinct. Preserve changed vectors and lost coverage. Never silently substitute a mode, setting or shared-exponent output. Real V72 remains HOLD.
