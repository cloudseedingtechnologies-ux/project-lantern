# Evidence Engine applied to Lantern

The question is whether a reader can save work or bytes while preserving the required decision. In particular, matching the rounded words can still hide a change in feasibility.

| Releases | Focus |
| --- | --- |
| [3.0](v3.0/) and [3.1](v3.1/) | Baseline checks, on-demand readers, compression and cost comparisons |
| [3.2](v3.2/) and [3.3](v3.3/lantern/) | Strand, Duet, block size, residency and reuse |
| [3.4](v3.4/) to [3.7](v3.7/) | Paired reads, routing, overload and irregular workloads |
| [3.8](v3.8/desktop/) | Orbit comparison and accompanying vector controls |

From the repository root, these offline checks work with CPython 3.12 and LZMA.

```sh
(cd evidence/v3.0/lantern && python3 -IBS controls.py)
(cd evidence/v3.3/lantern && python3 -IBS replay.py)
(cd evidence/v3.8/desktop && python3 -IBS check.py)
```

This is the Lantern portion of the studies. Some historical scripts expect sibling project trees, earlier archives, job-specific directories or generated results. Cross-project measurements are context for the original studies. A timing table is specific to its stated host, pricing and workload. Files named `original.SHA256SUMS` describe upstream layouts. Use the root manifest for this snapshot.
