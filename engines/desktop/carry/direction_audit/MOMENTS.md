# Two-moment receiver and projected replay

Run both independent sets of controls from the project root.

```sh
taskset -c 4 nice -n 19 python -B direction_audit/followup.py
```

On one Cloud CPU with Python 3.12.14, the SHA-256 of the complete JSON output including the final newline was `222eed36300de20eebe7ca128a3078b2ac47a3f1d7141e650751ba8554a84f8c`. The program uses the previous Band builder to supply synthetic priors. Both receivers assume a certified prior for the given rows. The outer study is responsible for route selection, earlier votes and costs.

## Numerical checks

Let S = 2^F, with U in least-subnormal units. The two-moment receiver checks the projected coefficient A and the four floored coordinates X against direct Q344 sums and all relevant denominator endpoints. For each coordinate, `S(U_i−α d_i)` differs from `w_i = X_i−A d_i` by at most `2 + 2|d_i| ≤ 256`. The absolute difference of their squares is bounded by `512|w_i| + 256²`. Summing these error bounds gives at most S by the checked guard. The stored `j = floor(sum(w_i²)/S)` then gives `max(0,j−1) ≤ S ||U−α d||² ≤ j+2`. The verifier also computes the four residual intervals directly and checks both squared-norm endpoints.

For a parallel nearest candidate k, all coordinates attain their extreme projected squares at common values of α. The receiver sums four signed endpoint bounds. This gives the pivot-coordinate formula after multiplication by `d_s²`. The separate replay compares against that formula, including signed zero, nearest-cell equality and strict exclusion ties.

## Lift margin

Let `h=2^(p−8n)` and `g=2^(t−8n)`. The old numerator and mass error allowances plus the direct Q344 errors are below `h/4` and `g/4` respectively. Including truncation gives `|V_s−M_s h| < 5h/4` and `|T−mg| < 5g/4`. Since `|M_s| ≤ m` and `T > 3mg/4`, the ratio error is below `4h/(mg)`. Multiplying by `2^(126+F)/d_s` gives at most `2^(F−31−8n)`, or `2^85` and `2^101`. The 40-bit range of j implies `|w_s| < 2^((F+40)/2)`, or `2^86` and `2^102`. Adding these bounds and two floor units keeps the gap strictly inside the half moduli `2^87` and `2^135`. The receiver checks the lifted value against the physical projection for every changed entry.

## Replay outcomes

The two noncollinear fixtures in [the projected notes](ORTHOGONAL.md) produce j values 32 and 8,509,882. Both receivers rejected all 736 single-bit mutations per format. Four streams exercised mixed earlier and projected tags, then the same four exercised mixtures with the two-moment tag. The independent arithmetic formulas agreed on all 11,480 projected and 16,800 two-moment inputs. These finite synthetic controls do not measure gains over earlier outcomes.
