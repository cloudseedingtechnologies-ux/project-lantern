# Independent review of the scalar polynomial records

## Scope and result

`verify(raw, tag, tree, table)` in `verify.py` returns `True` or raises `ValueError`. It reconstructs all 31 slots and the 69,649-byte ROM for U13, U9, A9, G9, L9, A13 and Tab32. For Mix, MixU, MixG and MixL it checks the entire root, tree bytes from 2048 onward, and ROM bytes before 30000. A separate codec check must cover tree bytes [512,2048) and the ROM suffix.

I found no invalid enclosure in these checks. Across 31 public synthetic stores, all 341 method/store records matched. The controls rejected 5,080 record and 145 ROM mutations. They checked 302 query boxes, 242 deliveries and 22 impossibility decisions on selected queries. These tests do not assess held-out performance, access accounting or hardware cost.

## Why the enclosures work

The verifier shares the offline referee's integer Padé backend. It imports no study code. Rational Newton interpolation followed by central forward differences recovers the rounded coefficients. Each integer residual is enclosed between the Q344 exponential floor minus the polynomial and that value plus one, with exact zero-code rounding. Adjacent increments follow by subtracting opposing endpoints. Taking maxima over queries gives integer site prices A and edge prices B in units of the query step. The minimum projected mass lower bound per token over all queries and keys exceeds 0.01616 for degree 9 and 0.01831 for degree 13. This rules out nonpositive denominators in the checked projection paths.

For residuals r and signed column s, any flow h gives

    Σ sᵢ rᵢ = Σ (sᵢ−hᵢ₋₁+hᵢ) rᵢ + Σ hᵢ (rᵢ₊₁−rᵢ).

The triangle inequality therefore justifies U (zero flow), G (profitable adjacent pairs), L (the cheaper of direct and center-anchored transport) and A (exact minimum). The checker maximizes s·z over |zᵢ| ≤ Aᵢ and |zᵢ₊₁−zᵢ| ≤ Bᵢ. Its concave dynamic program expands a maximum plateau and clips the potential domain. Backtracking gives z. The checker constructs an integer primal flow compatible with those potentials and requires equal objectives. A separate sparse graph solver agreed on 3,012 cases. Both ROMs satisfy |Aᵢ₊₁−Aᵢ| ≤ Bᵢ, so z = ±A certifies the direct one-sided shortcut.

## Limits and counterexamples

The minimum applies to this price envelope. Residuals for one actual query can be more constrained than the independent inequalities allow. The following synthetic projection roots use signed ticks (1,−1,1), 14 occupied sites and 5 active sites. Their stored prices were checked directly.

| Degree | Keys | U | G | L | A |
| --- | --- | ---: | ---: | ---: | ---: |
| 9 | 126, 127, 128 | 23433 | 23432 | 23433 | 9361 |
| 13 | −127, −126, −125 | 20366 | 20365 | 20366 | 3134 |

The first greedy match saves only one unit and prevents the larger second match. A smaller radius alone need not change a delivery. Mix chooses its root mode from occupied keys, active columns and low moments. Its degree-13 projection occupies exactly 511 bytes plus the mode byte. Tab32 uses the finite set of 32 query ticks to precompute unnormalized integer centers and direct radii. Its applicability depends on that finite query alphabet.

## Replay

Run from this directory on the tested Linux host. The test drivers import study modules to obtain candidate bytes and events. The two receipts agree on all 9,864 checks and the ordered tree digest. Their observed wall times were 10.73 and 14.18 seconds. Warm medians across 12 dense stores were 30.7 and 66.2 CPU milliseconds per store for all 11 tags combined. Timing varied on this host.

```bash
umask 077
export TMPDIR="$PWD"
taskset -c 1 python3 -IBS controls.py
taskset -c 1 python3 -IBS -O controls.py
taskset -c 1 python3 -IBS counterexamples.py
```
