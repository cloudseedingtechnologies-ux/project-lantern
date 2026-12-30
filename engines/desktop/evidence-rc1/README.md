# Lantern Evidence Auditor v1.3.0-rc1

**Private numerical referee for Cloud Seeder · CPU simulator only · real V72 HOLD**

Start with [the results](RESULTS.md) or open [the offline table](Lantern-results.html). The table starts at the accurate answer with a false bound. [Methods](METHOD.md) gives the exact mathematical reference and assumptions. [Handoff](HANDOFF.md) records the resume point and the remaining candidate comparison.

This proposed v1.3 referee is a separate branch. It evaluates 411 A1 on Carbon’s unmodified 407 using one new capture. The preserved v1.2.0 release remains the baseline. No router patch, model qualification, throughput claim, GPU work or changes to other assignments form part of this package.

## Verify and replay

Use fresh private scratch. Check the delivered ZIP digest against the separately supplied digest and checksum before extraction. Keep the hidden `.astralis` directory. Review the source before running it. From the extracted project directory, use CPython 3.12 or 3.13, standard library only.

```sh
sha256sum --check --strict --quiet SHA256SUMS
python3 -IBS replay.py
```

The second command is the deterministic audit replay. It verifies the complete inventory, checkpoint ancestry, both input receipts, 412 and its ten internal hashes, the frozen reference and checker, and the raw capture. It decodes the wire, checks all 64 coordinates of each delivery, rebuilds the 17 files in `results/` and the HTML table in memory, and compares them byte for byte. It runs a separate reader on the same raw records. It never invokes the C++ router, compiles a binary, uses a network connection, or writes inside the kit. Keep logs outside the extracted directory since extra files fail the inventory check.

A successful replay requires the recorded failures to reproduce. Expect 3,708 requests, 2,700 deliveries, 1,008 refusals, 1,116 wrong deliveries and 36 additional accurate deliveries with false proxy bounds. The independent reader must agree on every row. A PASS on replay describes reproducibility only.

### Inspect one result

```sh
python3 -IBS replay.py --row 28 FP64 on
```

This checks the inventory and recomputes one fixture against its locked record. It prints the exact vector, proxy, active coordinate, proof identity and weight observations. Replace 28 with 14 for the constant 1.25 case, 60 for the 131-near case, 64 for positive_tail, 65 for the zero control, or 77 and 90 for the transition pair. Use FP64, FP32 or BF16, then on or off. Case numbers start at zero. A refusal returns empty vectors.

## Evidence map

| Path | Purpose |
|---|---|
| `input-verification.json`, `evidence/prior/` | Input pins, inventories, original v1.2.0 checksum and verification receipt |
| `evidence/412_*.zip` | Exact private W142 input, including 411 and the three original headers |
| `evidence/v12-original-O3.txt` | Unmodified overlapping v1.2.0 records, pinned by the previous manifest |
| `frozen/` | Exact reference per fixture, alternative brackets, preflight controls and digest commitments |
| `evidence/raw.txt`, `evidence/capture.json` | Original hex records and toolchain, flags, times, source, binary and stream digests |
| `results/index.jsonl` | One line per case binding the physical request, six returns and their evidence |
| `results/rows.csv`, `results/weights.jsonl` | Exact per-request decisions and per-token classes with endpoints, radii and Q112 order sensitivity |
| `results/maxima.csv`, `results/modes.csv`, `results/summary.json` | Tables by pattern, setting and scope |
| `results/accurate-false-bound.csv` | The 36 accurate deliveries with disproved pre-output bounds |
| `results/fallback-pairs.csv`, `results/transform-pairs.csv` | All toggle and held-out comparisons |
| `results/tail-transition.json`, `results/refusal-*` | Exact transition brackets and separate post-capture refusal diagnostics |
| `results/controls.json`, `results/record-mutations.json` | Preflight, changed records, missing evidence, wrong pairings and positive controls |
| `results/independent.txt`, `results/v12-overlap.json`, `results/duplicates.json` | Independent verdicts, prior comparisons and repeated observations |

The original transcript has 19 ASCII lines per fixture. I gives the case number, query FP32 and input BF16 words in Q/K/V order. Eight P lines give serialized packets. Six R lines give mode, fallback, API flags, status and counts, page decisions, fetch bitmap, six binary64 budget terms, progressive component, nominal vector and actual vector. W gives the observed fast weight centers and radii. Three U lines are separate Tier 1B basis probes. Numeric payloads are little-endian hexadecimal. A dash denotes an empty field. The authoritative layouts are in `probe.cpp` and `wire.py`.

CSV fractions are exact strings. Avoid spreadsheet auto-conversion. In the maxima rows, d_exp = 0 denotes d = 0. Other d_exp values are binary exponents. The first three component columns concern representation, weights and progressive decoding. The next two concern arithmetic and the output diagnostic. E_pre is the actual reported pre-output radius. `w_sum` uses the principal reconstruction. `w_sum_all_orders` is the conservative test. NA denotes an absent or inapplicable claim. HOLD denotes unresolved proof. The separate observer evidence does not confer production trust.

## Source provenance and optional reproduction

| Input | SHA-256 | Size and inventory |
|---|---|---|
| Desktop v1.2.0 | `30b26171efbaba5ee11189a259ca93d7054eeda1334e9a051e037dbf83fda5d5` | 32,491,080 bytes, 3,365 members, 3,364 hashed files |
| Carbon W142 412 | `60be159d02dfb88452a66d75168122f9ac0f08f03270da12f44c38f38b47f5fd` | 139,169 bytes, 11 members, 10 hashed files |
| 407 header inside 412 | `46e64f001c346fd21c3086558ed32000e41ce9d6f6e0af7d582b55277dc1bb17` | Unmodified source |
| 411 contract inside 412 | `ee1839a39427e5280e765de53af9f3ade551165f83db5eddfb155bdaca48a048` | A1 and the five links |

The 32 MB predecessor ZIP remains in its original location. The present kit includes its pinned comparison transcript and both original sidecars. To independently repeat the complete predecessor inventory check, provide a directory with the unchanged predecessor ZIP, both sidecars and original 412 ZIP, then run `python3 -IBS sources.py /path/to/inputs` and compare stdout to `input-verification.json`. That is the only optional source check needing the full predecessor. No script from the old releases is executed by this audit.

The single capture ran on Codex Cloud, Debian 13 x86-64, Intel Xeon Platinum 8573C as exposed to the VM, CPython 3.12.14 and g++ 14.2.0. One single-threaded CPU program made the 3,708 router calls. No random seed was used. The helper diagnostics are additional calls inside that process. Compile flags were `-std=c++23 -O3 -ffp-contract=off -fno-fast-math`. No binary is distributed. Resource availability outside this run is unknown.

For a future separately authorized native replication only, `python3 -IBS capture.py ../new-407-replica` requires an absent target directory, the supplied 412 input, a compatible little-endian x86-64 machine and a C++23 g++ toolchain. It would start a new CPU execution and preserve any difference for inspection. The current one-run assignment is complete. Use ordinary replay for the handoff. Do not run the historical shell script for this audit.

