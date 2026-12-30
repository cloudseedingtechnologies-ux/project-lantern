# Parallel lines under a shared proof budget

This post-design diagnostic is separate from the six-stream collinear test. It uses the first development contact wire, with the two control pins checked by the companion stress module. The targets obey the same exact 10% threshold.

## Run

From the package root run `python3 -IBS radial_audit/parallel/check.py work/fcontrols` and compare the JSON to check.json. Supply the contact-controls directory in place of work/fcontrols if the package uses a different path. The program uses the adjacent deliver directory and Meridian. In a fresh interpreter, `runpy.run_path('radial_audit/parallel/generate.py')['cases'](path)` yields the two translated triples of name, raw wire and queries. The separate `guard(path)` function returns the third triple.

## Two-line translation

The total number of original rows is still 2,048, concentrated at the same 733 sites on each wire. In each of the first three lanes the nonzero centered support now occupies **two** diagonals, x − y = 0 and x − y = 2. Each line holds a distinct finite-difference polynomial. Both have order 30 at the all-ones point. In lane 3 the order-77 contact remains. Translating every site by (+3,+3) multiplies every weight by the same positive number for each query. The normalized target is therefore identical.

The original Meridian preparation spends 1,400,000 on the directional search and retains two identity claims. The independent audit confirms all four deliveries meet 10%. Each has uncertainty mask 8. Two deliveries differ numerically from the nearest fourth word.

| Wire | Query | Nearest fourth word | Delivered | Credits |
|---|---|---|---|---:|
| parallel374 | (1, 2) | 3f00 | 3f01 | 19,406 |
| parallel374 | (−1, −2) | 3f01 | 3f01 | 19,405 |
| parallel365 | (1, 2) | 3f00 | 3f00 | 19,405 |
| parallel365 | (−1, −2) | 3f01 | 3f00 | 19,404 |

The midpoint distances lie in [2^−495, 2^−494). The error upper bound on each vector is below 0.390%. The translation changes the retained approximation and can flip a word when the missing relation would have fixed its side.

## Useful exact shortcut and its limit

Write t = y and c = x − y. For each distinct c, let L(c,r) be the sum of centered coefficients times t^r. If every line moment below degree d vanishes, then the degree-d homogeneous moment on a query direction (u,v) is exactly

    H_d(u,v) = (u+v)^d Σ_c L(c,d).

If the scalar sum is nonzero and d is positive, the only possible exceptional line is u+v = 0. The per-line sums give its projected identity directly. The audit recomputes these moments by integer expansion. The two translated streams have nonzero sums in all three difficult preliminary lanes. This shortcut is an algebraic observation. A proposed implementation must bill the grouping, arithmetic and any failed attempts.

The **coupled** guard uses opposite coefficients on supports differing by (1,−1) in lane 0. The two degree-30 line moments cancel in their sum. The full polynomial gains a factor corresponding to 1 − exp((u−v)/512). Its first nonzero homogeneous moment has degree 31, proportional to (u+v)^30 (u−v). Both (1,1) and (1,−1) are identity directions. A fast path declaring a unique root solely from the orders of individual lines misses one of them. The guard checks these identities plus (1,2) and (−1,−2). On the latter pair the reference again detects one flagged numerical difference. All four guard queries pass accuracy.

Each candidate call is also repeated at exact spend, one credit short and zero. The two shorter calls must hold without returning intermediate words.
