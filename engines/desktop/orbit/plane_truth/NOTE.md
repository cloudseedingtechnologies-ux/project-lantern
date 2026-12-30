# Two-dimensional offline referee

`reference(rows, q)` in `oracle.py` accepts an ordered iterable of exactly 2,048 tuples `(x, y, v0, v1, v2, v3)`. The six integer ticks must lie in [−128,128]. The query must be a tuple `(a,b)` of two integers with 1 ≤ |a|+|b| ≤ 16. Boolean, floating-point, malformed and out-of-domain inputs raise `ValueError`.

The result exposes the scalar referee's API. In particular, `closest` gives four nearest-even BF16 patterns or `None`, `feasibility` is `POSSIBLE`, `IMPOSSIBLE` or `UNDECIDED`, and `check(words)` returns a verdict and an upper relative-error bound when defined. `contains(dlo,dhi,nlo,nhi,scale)` checks unnormalized D and tick-weighted N. `contains_y` and `contains_y_at` check physical components of N/(128D). An unresolved gate is `UNCERTAIN`. An unresolved containment raises `ArithmeticError`. See `../referee/NOTE.md` for the exact arithmetic and zero conventions.

## Reduction and independence

For each original row the referee computes h = ax + by by exact integer arithmetic. Since |h| ≤ 128(|a|+|b|) ≤ 2048, the full exponential argument h/512 lies in [−4,4]. Grouping only equal h gives counts cₕ and signed value sums sₕ, with

    D = Σ cₕ exp(h/512)
    N = Σ sₕ exp(h/512).

No projection rounding is involved. The reviewed scalar module is loaded directly from the sibling source `../referee/truth.py` after checking its pinned SHA-256. The prepared groups carry the full exponent codes, so the backend uses multiplier 1. Its integer Padé enclosures, exact boundary identity, physical scaling and Euclidean gate apply unchanged. Eight recent grouped results may be reused. Raw rows are validated and projected on every call.

The controls also compute independent rational Taylor bounds through degree 160. On [0,4] the tail is below 2·4^161/161!, checked to be below 2^−320. Negative arguments use outward reciprocals. Direct row traversal supplies independent bounds without grouping. The tests check every legal query on one synthetic store, the entire integer logit range, projection collisions between distinct key pairs, exact midpoint and 10% boundary cases, and translated order-13 and order-17 exponential differences near or below the subnormal range. A first control allowed a nonzero uncertainty for inactive columns, yielding opposite signs of rounded zero. Basing the independent bound on each column's absolute tick sum resolved this ambiguity. The oracle source was unchanged.

## Replay and limits

Run sequentially from this directory on the tested Linux host.

```bash
umask 077
export TMPDIR="$PWD"
taskset -c 1 python3 -IBS controls.py
taskset -c 1 python3 -IBS -O controls.py
```

Both runs passed 10,300 checks and agreed on the ordered nearest-word digest for all 544 query pairs. Wall times were 15.18 and 13.23 seconds. Median CPU times for constructing the reference and obtaining nearest words were 11.16 and 9.91 milliseconds on this host. The synthetic sweep reused exponential enclosures and includes no producer timing. No plane method, held-out generator or scored instance was accessed.
