# A second readback and a smaller representation of the moment bank

**Main finding.** On every one of 168 presentations the 6,489 moment vectors can be stored using the information in at most 512 weighted key totals. We tested two different, exact, reversible representations on the original D64 slots. Every one of 4,558,592 recovered value coordinates and all 70,859,880 regenerated moment lanes matched. This is full-information access. It cannot be credited towards a restricted proof method.

The [independent integer check](../rankcheck/README.md) establishes real full rank over the distinct keys and recovers the mass lane as well. That check needs only the keys and selected moments. The representation below uses the key list **and known multiplicities**, as already retained by the receiver. It does not use the original values to select a basis or decode the moments.

## Exact construction

At distinct scalar key j, let m be its total mass, g the gcd of its physical masses and $W_j=\sum_{i\in j}m_iV_i/g$. All 64 coordinates of W are integers of magnitude at most $16m/g$. The moment for feature f has value lanes $\sum_j g_j f(j)W_j$. Both the feature values and these sums are integers. The keys and masses determine the mass lane directly.

Choose a prime p strictly larger than every $32m/g$ and coprime to the gcds. From the scalar keys alone choose one feature per distinct key so that the matrix with entries $g_j f(i,j)$ is nonsingular modulo p. In this notation i indexes the selected feature and j the key. A nonsingular reduction also proves the original square integer matrix nonsingular over the reals. Store those selected 64-vectors modulo p. The key-dependent choices, grouping, processing order and slot IDs are reproducibly regenerated, with no stored pivot metadata. The three-byte header records the modulus. Each row uses the shortest whole number of bytes holding $p^{64}$ possible codes.

`local.py` eliminates small sign-specific blocks first. At most 13 unknowns occur together in a tested block. The final major-coordinate block handles any remainders. Earlier solved columns are subtracted before the next inversion. All packed operations use unsigned residues and enough space for a sum of at most 512 products plus one residue. The decoder reconstructs W modulo p, takes the unique signed representatives and multiplies by the gcd. The input size and value bounds ensure uniqueness. Even with rank one a bad width can be fatal. Two observations at a single key can total 32 or −5, which agree at p=37. The 67 case separates them. A prime dividing the mass scaling is skipped.

The local shortcut may refuse even when a different pivot order or prime could work. It returns no solution for 14 deficient designs. See the [counterexamples](../limitscheck/README.md). `basis.py` also keeps a slower fill-in-prone global elimination for comparison and small controls. Syntax and a valid range never authenticate the contents. Bind the source, key order, basis rule and packet to a trusted receipt.

## Costs at rest and on the shared CPU

| Value data per presentation | Minimum bytes | Median | Maximum |
|---|---:|---:|---:|
| Dense serialized D64 with mass lane | 6,748,560 | 6,748,560 | 6,748,560 |
| Selected moment residues plus three-byte header | 2,691 | 21,507 | 25,042 |
| Direct normalized aggregate vector per key | 2,624 | 20,992 | 20,992 |

The 164 presentations without a duplicated key used p=37. Four required p=67. Across all 168, the selected moments take 3,006,388 bytes, versus 2,920,380 encoding the exact normalized aggregate directly in radix $32m/g+1$. Direct storage is simpler and smaller for these data. Neither smaller representation includes the key/mass index, any coded side table, Gram, control fields, scratch space or delivery records. The full-width bank is the actual reference serialization. Most integer moments could be stored in narrower lanes. The comparison is a representation check, with no corresponding claim about total application memory, bandwidth or speed.

The median over 129 presentations of 512 physical rows was 16.99 ms to select the basis, 27.01 ms to encode already prepared moments, 27.92 ms to extract totals with the basis available and 151.69 ms to regenerate all 6,489 slots. Direct access to raw rows took 8.60 ms to aggregate, 7.81 ms to encode and 8.08 ms to decode. Building the complete state separately took 356.06 ms. Each figure is a component median from one sequential CPython 3.12.14 sweep in Codex Cloud. It is a cost indication. The basis and full D64 bank were in memory. No general latency or storage-throughput conclusion follows. The subsequent conditional width survey includes both candidate encodings and costs about 114 ms per 512-row presentation in this harness.

## Replay

```sh
set -eo pipefail
python3 -IBS rank/controls.py | cmp - rank/controls.json
python3 -IBS rank/verify.py | cmp - rank/recovery.json
```

The latter also checks all prior input seals and every conditional packet size in [the newer stress trial](../conditioncheck/README.md). CPython 3.12.14 and 3.13.5 gave identical numerical receipts. Historical [timings](timing.json) are separate. To measure again, supply a fresh output path outside the package to `rank/verify.py`.
