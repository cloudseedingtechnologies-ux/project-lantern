# Cobalt V72.8 • independent receipt audit

Run `python3 -IBS cobalt.py cobalt.zip`. The checker reads the archive without executing its code. Both external pins match. All 47 members are accounted for, including the two manifests with 45 and 9 overlapping payload checks.

## What the numbers support

The receipts report 626 heads and 64,992 head–page pairs, with 98 heads in the T ≥ 32,000 subgroup. The 6,459 checks count 49 synthetic configurations, 3 × 50 stress trials, and 10 × 626 evaluations over repeated heads. The synthetic methods charge 64 to 320 bytes per node. The real-head archive lacks raw RKV files, per-head final words and page masks. We can verify the aggregate arithmetic, while independent numerical coverage and physical memory traffic remain open.

| Mode | All modeled bytes | Reduction | T ≥ 32,000 modeled bytes | Reduction |
|---|---:|---:|---:|---:|
| Dense | 2,130,298,880 | 0% | 822,183,936 | 0% |
| Fixed K8 with K and V reads | 1,024,003,968 | 51.931441% | 352,161,792 | 57.167517% |
| Progressive K4 → K8 → V → raw K as needed | 770,166,656 | 63.847014% | 259,493,888 | 68.438463% |
| Hypothetical fixed K8, unchanged V reads and zero raw K | 791,138,176 | 62.862574% | 283,758,592 | 65.487213% |

The progressive total is 641,024 sink bytes + 4,484 × 64,992 + 4,096 × 33,616 promotions + 16,384 × (17,230 V + 3,547 raw K). Its 2.766× dense-to-progressive byte ratio is a traffic model. The last row is a sensitivity calculation only. Holding fixed K8’s 14,213 V reads constant and removing all raw K charges would shrink the apparent 11.916-point lead to 0.984 points. Those decisions may then fail certification. **Run a matched fixed K8 → V → raw K control** to isolate the value of progressive precision.

### Recovering the missing subgroup counts

Assume the same subgroup across modes and the source byte model. Intersect all 15 printed page and node rates within half a unit of the last reported decimal. Only 25,088 and 50,176 pages survive. Matching the byte rates in whole 256-byte sink rows and bounding K2 cascade promotions by the 520 total rules out the larger solution, which would require 654 promotions. The remaining solution yields 100,352 sink bytes, 5,186 progressive V reads and K8 promotions + 4 × raw K reads = 15,120. We still have **2,484 possible counter pairs** under tier nesting and complement constraints. Preserve the original counts and generation-bound masks next time.

## Verification boundary

In `benchmarks/diag_real_llm_key_geometry.cpp`, lines 80–87 use double centroids and spreads while 272–276 charge a packed 388-byte header including 128 centroid bytes and four spread bytes. The diagnostic precomputes multiple precisions and raw contributions. Verify a packed round trip with outward error charges before claiming the modeled savings. Lines 545–547 use a conservative gate margin and a separate floating comparison with 1e−8 slack. The reported progressive maximum of 0.029222 is well within 0.1, but the aggregate cannot establish the exact 1/10 inequality for every delivered vector.

The source and graph agree on ten new public theorem names and no reported choice flags among those ten. Six of the other 41 flagships report choice. The moment inversion statement covers degree two. The appendable suffix result establishes a conditional scalar separation. The skip theorem assumes an error bound and a gate inequality. These are useful mathematical components. They leave packed vector enclosures, full streaming lower bounds and device execution to separate proofs. No Lean kernel, native code or accelerator ran in this audit.
