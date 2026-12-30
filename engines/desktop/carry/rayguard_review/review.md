# RayGuard independent review

`layout(rows, quartz, packet, rom)` returns `(boxes, d)`. The verifier sums the four integers at each exact key pair, divides the first nonzero group by its signed gcd, then checks proportionality by cross multiplication against a nonzero pivot. Zero groups impose no constraint. It requires the same encoded direction on all twelve pages. No usable direction or no tail gives a zero code and `d=None`. After stripping those bytes it runs the previous Prism verifier on the complete packet. Quartz certification remains a prerequisite.

`check(boxes[q], d)` returns a Boolean for an unresolved tail, using the matching verified direction. Call policy, prices, and actual fallback activations are outside this review.

## Exclusion argument

Measure X in least BF16 subnormal units, so X = 2^126 N/D. In the narrower screen, the numerator drop p and denominator drop t satisfy p ≥ 184, t ≥ 310 and p−t ≤ −121. The old certified endpoints therefore give

    |Xᵢ| ≤ 32 (2^39+2)/(2^39−1) < 33.

In this range consecutive integer coordinates are BF16 values. The cell test places the true coordinate within half a unit of kᵢ. Equality at either endpoint still makes kᵢ a minimizer. By separability, if k fails strictly then every BF16 vector fails strictly.

Each exact key contributes a multiple of d, hence X = s d. Put u = ‖d‖², h = k·d and v = ‖k‖². A successful k would require

    99 u s² − 200 h s + 100 v ≤ 0.

If 100h² < 99uv the quadratic is positive everywhere. At equality, excluding k = 0 and d = 0, the only contact is s = 100h/(99u), rational and nonzero. A nonzero coordinate at contact is rational with absolute value below 33. But z = exp(1/512) is transcendental by the Hermite–Lindemann theorem. A rational coordinate r makes the Laurent polynomial 2^126 Nᵢ(z) − r D(z) vanish. Multiplication by z^2048 clears all negative exponents, so this polynomial must vanish identically. At z = 1 it forces r to be a multiple of 2^115, a contradiction. The inclusive gate thus permits strict exclusion even in this tangent case. These are conditional mathematical arguments.

## Synthetic controls

For d = (1,2,2,4), k = (1,3,3,5), (u,h,v) = (25,33,44). The sole contact is 4d/3. Legal order-13 finite differences give both signs of the tangent proposal, a strict exclusion and a deliverable case. The planar referee agreed on all. A fifth legal stream on direction k can deliver k. Substituting the stale direction d would falsely exclude that stream. The test deliberately bypasses the verified pairing once to demonstrate this risk.

These arithmetic controls exercise the final predicate directly with checked Q480 enclosures. Separately, complete packets with 0 and 43 tails verify direction suppression, cancellation of off-line rows at one key and the signed nibble order. All 52 byte or record mutations were rejected. Additional controls cover a zero vector, missing data, the closed cell boundary, a crossed cell, unrepresentable directions and noncollinearity. No scored inputs or producer code were used.

Reproduce from the project root on Linux x86-64 with isolated CPython 3.12.14, CPU 4 at nice 19.

```sh
taskset -c 4 nice -n 19 bash -o pipefail -c 'python3 -IBS rayguard_review/checks.py | cmp - rayguard_review/results.json'
(cd rayguard_review && sha256sum -c SHA256SUMS)
```
