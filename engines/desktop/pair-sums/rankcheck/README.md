# How much value information does D64 retain?

All **168 stream presentations** have full row rank after combining identical scalar keys. This means the D64 slots and the key list already determine the exact weighted value total at each distinct key. Every attention target is consequently fixed for every legal query on those streams. The decoder has access to the bank. A query's selected low-rank witness alone may contain less information.

The main portfolio includes 96 different weighted row multisets and 90 different sets of scalar keys. Across its presentations, 71,232 physical row positions collapse to 71,228 key positions. Each order of seeds 372830 and 876618 loses one position. These counts include repeated streams and should not be used as independent samples. A duplicate key's constituent values need not be separately recoverable.

The decoder recovered 71,228 mass totals and 4,558,592 weighted coordinates exactly. These are readback checks on already generated synthetic data. The largest block gives the maximum number of simultaneously unknown key totals in this ordering of equations.

| Panel | Presentations | Distinct-key positions | Pure-major step | Largest block |
|---|---:|---:|---:|---:|
| First | 56 | 23,102 | 174 | 12 |
| Challenge | 64 | 26,624 | 126 | 13 |
| Unequal | 48 | 21,502 | 94 | 13 |

## Reproduce from the release root

```sh
set -eo pipefail
python3 -IBS rankcheck/check.py | cmp - rankcheck/receipt.json
python3 -IBS rankcheck/decode.py | cmp - rankcheck/decode.json
```

The first program uses the local generator `integration.assemble.portfolio` and the two local control generators. Elimination is independent of the receiver. The second also builds the ordinary 6,489 Desktop moment slots with the local `Bank` and reads the selected ones. Both use one CPU thread and the Python standard library. No proposal fitting, producer scripts or model runs are needed. In Codex Cloud the first complete CPython 3.12.14 readback took 86.1 s elapsed, including generation, bank construction, selection, solving and comparison. The rank-only check took about 3–4 s. These single runs are replay budgets on a shared CPU.

## Exact argument

At key h define the 65-component row W[h] as the sum of m[1,V] over physical rows at h. A slot with scalar feature f stores the sum of f(h) W[h]. First use only the positive and negative minor-axis lifts. Each lift is nonzero on one known support. On that support its values are a nonsingular column scaling of the major-coordinate monomials of total degree at most four. Given the keys, list each support after omitting already solved columns. When the remaining t columns have rank t, select t independent monomials. Subtract the earlier columns' contributions and solve that square block. Repeat, then finish with the pure major monomials of degree at most six.

The selected square submatrix is block triangular. Every diagonal block is nonsingular by exact integer elimination with gcd reduction. The largest block in the portfolio has just 13 unknowns. The final pure-major step accounts for 394 of the 71,228 key positions. On a new design where some unsolved minor keys remain, this procedure can be inconclusive. The checker refuses to report a deficit unless all remaining minor keys vanish.

The decoder solves the integer equations using unbounded packed integers and checks every exact division. At the end of the solve it interprets the result as 65 signed base-2^128 digits. Each key's mass is at most 1,024 and every weighted coordinate has magnitude at most 16,384, so the signed representation is unique. It compares all 65 entries to an independent grouping of the raw input. Only then does it record SHA-256 of the decoded rows in ascending lexicographic key order, with 65 signed 16-bit big-endian integers per key. It uses no paired side information or mass metadata to decode.

The full logical D64 bank is 6,489 × 65 × 16 = 6,748,560 bytes per presentation. Reading just K selected full-width slots costs 1,040 K bytes, plus keys, selection, decoding and scratch overhead. The decoder builds the full bank before its read test. It provides an information check, with no evidence of speed or bandwidth savings. A bank can avoid reading original value rows on each query and still retain as much information as their grouped totals.

## When rank fails

The unit-mass examples from `limitscheck/families.py` have rank 7 on 7, 8 and 9 scalar keys at orders 6, 7 and 8. The changing fourth coordinate is a kth finite difference. Its first nonzero moment is ±3 k! at degree k, directly checked. At orders 7 and 8 the resulting opposite targets have the same D64 observations. See the [separate side-information proof](../limitscheck/README.md).

The 12 final stress streams use an 8 by r grid of major keys with no minor support. On these grids the degree-six rank is the sum of 7−j for 0 ≤ j < min(7,r). This follows by reducing the two powers modulo their respective univariate grid polynomials and applying ordinary interpolation on each axis.

| r | Distinct keys | Rank | Nullity |
|---:|---:|---:|---:|
| 1 | 8 | 7 | 1 |
| 2 | 16 | 13 | 3 |
| 4 | 32 | 22 | 10 |
| 8 | 64 | 28 | 36 |

For each pattern h, the values are (−1)^(7−j) v[h] at mass binom(7,j). Every retained value moment vanishes by the finite difference. Reversing all signs therefore preserves D64. For the second query with u = (2,0,0), the exact weighted numerator is exp(−1/4) (exp(1/16)−1)^7 times the sum of the v[h]. The checker verifies the grid, signs, query and nonzero vector sum on all 12 streams. This proves opposite nonzero targets for this bank alone. Other side data may distinguish them. All 14 deficient controls must decline this full-rank decoder.
