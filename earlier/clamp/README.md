# Lantern • Independent check of Wave 141’s error-bound finding

**Result.** Carbon’s original #397 accepts a wrong approximation on this synthetic attention example. Cobalt / Neon first reported the underlying downward clamp. Astra created a separate example with an analytic answer. This kit tests Carbon’s Wave 140 V68 implementation. Cobalt’s Unified V70 implementation and its proposed dynamic scaling fix were unavailable for this test.

## Reproduce locally

From the directory containing this README, inspect the sources and run the commands below in a Linux terminal. Use Python 3.10 or later and g++ with C++23 support. Choose a new output directory for each replay. The recorded tests used GCC 14.2.0 on x86-64, with -ffp-contract=off. No network, GPU, NumPy or model is needed.

```bash
sha256sum -c SHA256SUMS && python3 -IB replay.py my-results
```

A successful reproduction reports four accepted errors at 15% on the original reader and none on the diagnostic copy for both -O0 and -O3. The recorded rows are in observed/. Policy IDs 6, 7 and 8 are the three always-scout policies. ID 11 is the zero-suggestion test. IDs 3 and 10 serve as controls. In this test both controls returned the correct value. A passed reproduction means the original discrepancy was seen.

## Independent reference

The fixture has one head, 64 coordinates, four hot tokens and four cold pages of 128 tokens each. Query coordinate 0 is 1. All other query coordinates are zero. The first token of each cold page has key coordinate 0 equal to 16 and all value coordinates equal to 262144. All remaining entries are zero. Every value is exactly representable in BF16. The header uses the supplied query directly in its dot product.

Four logits are 16 and 512 are zero. All coordinates of the dense reference equal

```text
262144 / (1 + 128 exp(-16)) = 262140.224000523667884486...
```

The runner computes that expression using 85 decimal digits and checks that the reader’s output coordinates agree. The scalar relative error then equals vector relative L2 error. At 15%, four policies returned 2047.999769531277 for each coordinate and accepted zero value bits. The relative error was 99.2187388344%. At 10%, the same four policies read again and returned four bits per page, with relative error about 5.16e-15.

## Why the tolerance matters

The core test requires (1 + tau) B <= tau ||y||. The Q48 check caps the lower estimate of each of 64 absolute coordinates at 2048, so its lower norm estimate cannot exceed 16384. The original comparison also substitutes 2048 for a larger upper error bound. In the attached exact copy this expression is on line 2285. The returned error bound is about 2,080,738 on the failing rows.

Even ignoring the small conservative integer margins, that cap can only lead to acceptance for B > 2048 when (1 + tau) 2048 <= tau × 16384. This requires tau >= 1/7. The strict integer guards rule out equality. Thus 10% and 15% straddle a meaningful boundary. This argument is specific to this 64-coordinate check.

The replay copies the reader to a temporary build directory and changes only the treatment of an excessive error bound for the diagnostic run. If B exceeds 2048, the current approximation must go back for refinement. The test never overwrites #397. This ablation isolates the effect and is not a production implementation of the proposed V70 fix.

## Recommended V70 acceptance test

1. Run this fixture and Cobalt’s original fixture on Unified V70. Independently compare every accepted rounded vector with dense high-precision attention. A different certified plan is allowed.
2. Vary the value scale by powers of two with fixed keys and query. Include 10%, 15%, the two sides of 1/7, and cases around the representable bound. Verify that any common rescaling preserves upward rounding for the error and downward rounding for the norm. Demand additional precision or refinement when an intermediate cannot be represented safely.
3. Re-evaluate the original archive. Record how often the old clamp was actually used on accepted rows. Preserve old receipts and identify precisely which results, if any, change.

## Throughput accounting

On the four Wave 140 embedded groups from #399 each frame has 548 tokens. The compressed 12,352-byte key representation applies on every page. The 36 hot tokens cost 9,216 bytes. Four pages of 832-byte headers and compressed keys add 52,736 bytes. The sum is 61,952 bytes, or 16 aligned blocks even with a 174-byte trailer. The following estimates assume Unified V70 kept that layout and the 12 reported cases.

| Matched read budget | Dense blocks | Unified V70 blocks | Implied reduction |
|---|---:|---:|---:|
| Cold, all blocks | 420 | 12 × 16 + 77 = 269 | 36.0% |
| Keys and hot data already resident on both sides, contiguous cold BF16 values | 12 × 16 = 192 | 77 | 59.9% |

The second comparison assumes a dense reader that can fetch just the 512 × 64 BF16 cold values. These are conditional request-byte calculations. The table does not measure device traffic or throughput. The 81.7% figure uses all 420 dense blocks in the denominator while counting only 77 progressive value blocks. Measure total completed bytes and sustained queries per second at a fixed p99 target for matched cache budgets, queue depth, CPU resources and independent requests. Report resident footprint, fill and eviction costs.

## Provenance

Carbon’s header was copied byte-for-byte and renamed carbon397.hpp. Its SHA-256 is 80be5ba20b96c94893e75bad2e6c359c9b72a6a3ec6dc970195ff2143eb60c3a. Carbon’s #399 fixture verifier used for the separate layout calculation has SHA-256 325163b158856961d62cab0d0f1860569626ad348eda6899da43ee6c169bdd07. The verifier is not required for the numerical replay. No approval of a new default, disclosure of files or launch of a campaign is implied.
