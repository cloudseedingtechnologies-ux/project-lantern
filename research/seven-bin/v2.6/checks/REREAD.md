# Independent interval check

Run these controls from the package root with CPython 3.12 and its standard library.

    python3 -IBS checks/reread.py
    python3 -IBS checks/dense_controls.py

The first script performs 65,026 signed BF16 round-trip and midpoint checks, an exact 10% boundary test, zero and sign controls, a saturated mass test and 11 rejection controls. One example has both endpoint ratios equal to 3/5 while a mixed Bernstein coefficient fails the gate. The second script checks 400 independent synthetic dense instances against the binomial expansion and the direct squared inequality. These controls are excluded from the benchmark counts.

## API and derivation

Call `verify(rows,T,triple,words,passed)` on raw row tuples, integer T, integer (l,c,h) at scale Q = 2^160, all 64 proposal words and a Boolean. A true return means the recorded vector and verdict agree with recomputation. A false verdict can be verified. Disagreements raise an exception. The lower-level `reread(rows,T,triple)` returns the proposal and seven signed margins. Inputs to this API already have an identity. The caller is responsible for binding the correct request, method and evidence record.

For u = |T| / 2^149, enclose exp(u) independently with a directed integer Horner recurrence. In exact reals start at one, replacing a by 1 + u a/j down from j = m to 1. Rounding each step toward the corresponding interval endpoint at scale 2^p preserves containment of the polynomial. The omitted positive tail is at most 2/(m+1)! ≤ 2^−p. Add one upper unit. Test (p,m) = (320,96) first, escalating to (768,160) and (1536,256) if needed. At zero return the exact endpoint. An inconclusive bracket stops verification.

Reverse slopes for negative T. Form seven mass and value coefficients from the original rows. Integer BF16 units are 2^−133. At c, search the nonnegative BF16 magnitude codes by bisection and resolve ties by parity. Negative signs are restored and zero is canonical. For each b multiply b copies of (l + h w) and 6−b copies of Q(1+w). The seven coefficients by power of w give the contraction weights. Under X = (l+h w)/(Q(1+w)), w ≥ 0, the resulting ratio lies in the convex hull of the seven numerator/denominator ratios, including both endpoints. Coefficients of the denominator are strictly positive for a nonempty stream.

For each coefficient pair N,D and delivered vector z, the target-space ball yields exactly

    100 ‖Dz‖² − ‖99N − 100Dz‖² = 99 (‖N‖² − 100 ‖Dz − N‖²).

The left side is evaluated independently and divided by 99, checking exact divisibility. All seven margins must be nonnegative. This is sufficient for the interval and can conservatively refuse an accurate proposal.

## Widths and work

For at most 2^16 physical rows and j in [−144,0], total integer mass before contraction is at most 2^160. With Q ≤ l ≤ c ≤ h ≤ 3Q, each weight coefficient is at most 20 · 3^6 · Q^6 < 2^974. Thus D < 2^1134 and both |Nᵢ| and |Dzᵢ| are below 2^1267. Direct squared-error comparisons take at most 2549 unsigned bits since 100 · 64 · 2^2536 < 2^2549. The alternative ball needs at most 2557 signed bits by |99Nᵢ − 100Dzᵢ| < 2^1275. Both fit a 2560-bit comparison lane.

For a dense one-bracket candidate the seven coefficient columns can be built with at most 294 products and 105 additions by linear-factor multiplication. Six products and shifts give the center column. Eight 65-by-7 contractions cost 3,640 products and 3,120 additions. BF16 bisection and tie tests take at most 960 additional scaled comparisons. Direct margin evaluation uses 448 rescalings, 896 squares, seven multiplications by 100, and reductions. These are counts for the common core, excluding preprocessing and bracket construction. The separate offline reader charges no candidate credit for its exponent oracle, duplicated-column sharing, cached intervals or Python execution cost. Python uses arbitrary-size integers to check the bounds.
