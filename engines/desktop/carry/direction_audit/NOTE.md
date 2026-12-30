# Independent directional receiver

Run the controls from the project root with the standard library.

```sh
taskset -c 4 nice -n 19 python -B direction_audit/control.py
```

The replay used Python 3.12.14 on one Cloud CPU with the affinity and priority above. The SHA-256 of its complete JSON output including the final newline was `c31a59b3a78bc0e9e2ab6caec0a6b1b673909a45546a272399ede2a111326527`.

## Scope

`verify.py` loads the earlier Plus, Quartz, planar arithmetic and truth checks through `run_path`. It assumes the caller supplies the certified prior for the same physical rows. `layout(rows, prior, packet)` restores all prior bytes and checks every tagged address. It derives the zero mask from grouped projections, sums the direct Q344 weights over the 2,048 individual rows, and checks the signed coefficient and both denominator endpoints for every component. It also checks the raw sum enclosure and the normalized target with the independent truth backend.

`third(rows, q, info)` takes the entire mapping returned by `layout`. Its histogram covers the proposal, gate and any exclusion test. The enclosing study handles selection, earlier votes, access accounting and total cost.

## Controls

The full controls build genuine Band priors with the earlier builder. At each key `(j, slope*j)` for j from 0 through 13, the combined value is the direction times `(-1)^(13-j) binom(13,j)`. Coefficients are split across legal ticks. Zero rows fill the stream and the final key is `(0,1)`. Every selected suffix is exercised regardless of the outcome of earlier votes.

| Slope | Direction | Suffix | Checked additional votes |
| --- | --- | --- | --- |
| 0 | (2, −2, −1, 0) | 16 bits | 62 IMPOSSIBLE |
| 2 | (0, 12, 4, −8) | 32 bits | 22 YES |

The table gives arithmetic controls only. It makes no claim about incremental deliveries or exclusions.

Sixteen isolated fixtures populate one record at `q=(1,0)` and its five limbs. Other bytes are inert. Codes 96 and 22 use the first direction above for an exhaustive single-bit sweep of the 28 record bytes, all five suffix limbs, and three unrelated bytes at offsets 0, 15472 and 15871. The receiver rejected all 328 and 408 mutations respectively. These checks establish the behavior of these fixtures only.

A nonpivot value perturbation fails the endpoint check. A perturbation in a masked component fails the zero witness. Four hypothetical prior integers exercise all cyclic correction codes, including −2. Two synthetic boxes centered near 10/11 of a subnormal step exercise HOLD directly. The hypothetical integers and boundary boxes do not establish reachability from a certified stream.

## Bounds checked independently

Let `g=2^(t−8n)`, `h=2^(p−8n)` and `r=d_i/d_s`. Write C for the signed Quartz Q344 centers before field truncation, T and V for the direct Q344 sums, and M and m for the signed and mass fields after suffix extension. The following derivations assume the earlier center error bounds, the signed direction constraints and the checked endpoint inequalities.

* The Q344 numerator errors give `|C_i−V_i| ≤ 56·262144·2^110 + 1 + 2^29`. The endpoint inequalities give `|V_i−rV_s| ≤ 256T/2^(126+F) < 2^71`. Since `h ≥ 2^151`, the quantity `e=(C_i−rC_s)/h` has magnitude below `2^−15`. The signed correction is the floor of `frac(r M_s) + r frac(C_s/h) + e`. This argument exceeds −2. It is below 2 whenever `r<1`, since then `r≤126/127`. At `r=1` the first fraction vanishes. This justifies the range −2 through 1.
* The prior mass and numerator bounds give `|T−mg| < 2g` and `|V_s−M_s h| < 2h`. Since `|M_s| ≤ 2^(39+8n) ≤ m` and `T > mg/2`, the error in the unscaled pivot ratio is below `8h/(mg)`. Multiplication by `2^(126+F)/d_s` gives a bound below `2^(F−30−8n)` because `p−t ≤ −120`. The two floors therefore differ by at most `2^126` for two-byte limbs and `2^130` for four-byte limbs, strictly inside their respective half moduli of `2^127` and `2^175`.
