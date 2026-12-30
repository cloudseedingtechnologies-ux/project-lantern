# Selected high-precision tail check

`audit.py` exports `verify_tail(rows, q, tree, buf, event)`. It returns True or raises ValueError for a selected, full-budget native event. It uses the unmodified Quartz reviewer, including its independent gate and negative inequality, and validates the full extended ROM, recomputed 28-byte base entry, pointer, addressed 184-byte tail, first-row key, all projected shifts, stored integer sums, scaled intervals, zero flags, physical visits and vote. Selection policy, price accounting and unselected entries are separate checks.

The ROM uses Padé bounds at 448 bits to certify the 13 additional Q344 floors. The lookup recurrence removes the largest set bit so that all smaller powers are already multiplied and floored. Signed shifts are split using floor division, including negative odd shifts. The same rule applies when scaling signed numerator fields. All physical rows must have the same projected shift, even rows with zero values.

## Radius check

In units of one Q344 integer, a signed weight has at most 11 selected positive powers and an optional initial negative power. The sum of the positive exponents is at most 4. There are at most 23 unit truncations from the entry floors and intermediate products. Each is amplified by less than exp(4)<55, since all the other factors together have positive logit at most 4 and rounding is downward. Thus E=1,265 bounds a weight error. Unshifted absolute errors are at most 2,048E and 262,144E, within 2^22 and 2^29 respectively.

The product of the two half-shift weights has real magnitude below 3,025 and Q344 error below 110E+1. For a field with absolute input sum L, the shifted error is at most

    L · [3025E + 55(110E+1)] + 1.

The last unit is the final field floor. Substitution gives 23,510,896,641 for mass and 3,009,394,769,921 for each numerator, within 2^36 and 2^43. This is an arithmetic bound under the stated weight rule and constant shift condition.

## Public controls

The synthetic harness uses independent Taylor floors, a low-to-high bit loop, grouped dot products and the Atlas vote kernels. All 4,097 signed weights matched. Seven selected events passed and 57 alterations were rejected. Results give tag, signed shift, outcome and visited slots. The suite includes both tags, a single slot-31 read, shifts ±4096, odd shifts, both negative branches, and an unequal reference query with zero shift. These are mock records. No producer or scored material was inspected.

Reproduce from the project root using isolated CPython 3.12.14 on Linux CPU 0.

```sh
umask 077
export TMPDIR="$PWD/plus_review"
taskset -c 0 python3 -IBS plus_review/checks.py > "$TMPDIR/replay.json"
cmp plus_review/results.json "$TMPDIR/replay.json"
(cd plus_review && sha256sum -c SHA256SUMS)
```
