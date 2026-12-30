# Evidence Engine applied to Lantern

[Project Lantern](../README.md) · [Reader implementations](../engines/README.md) · [Archive guide](../docs/README.md)

Can a reader use fewer bytes and still reach the same decision? Two inputs can look identical after rounding even when only one has an answer within tolerance. These studies test what information a reader needs to tell them apart.

| Releases | Focus |
| --- | --- |
| [3.0](v3.0/) and [3.1](v3.1/) | Baseline checks, on-demand readers, compression and cost comparisons |
| [3.2](v3.2/) and [3.3](v3.3/lantern/) | Strand, Duet, block size, residency and reuse |
| [3.4](v3.4/) to [3.7](v3.7/) | Paired reads, routing, overload and irregular workloads |
| [3.8](v3.8/desktop/) | Orbit comparison and accompanying vector controls |

## Run three public examples

Run from the **repository root** with CPython 3.12 and LZMA. The commands use files in this checkout. ZIPs and private sources mentioned in older instructions are unnecessary for these examples.

```sh
(cd evidence/v3.0/lantern && python3 -IBS controls.py)
(cd evidence/v3.3/lantern && python3 -IBS replay.py)
(cd evidence/v3.8/desktop && python3 -IBS check.py)
```

This is the Lantern portion of the studies. Some historical scripts expect sibling project trees, earlier archives, job-specific directories or generated results. Cross-project measurements are context for the original studies. A timing table is specific to its stated host, pricing and workload. Files named `original.SHA256SUMS` describe upstream layouts. Use the root manifest for this snapshot.
