# Midpoint pairs and rotating shells

This is a standalone deterministic input generator for the seven-bin model. It uses the model definition and prior generator READMEs as background. No existing Python implementation is imported or executed. The argument `base` is accepted for caller compatibility and unused. Each serial has its own SHA-256 stream keyed by the 32-byte seed. The generator emits no candidate answers or labels.

| Serials | Count | Construction |
| --- | ---: | --- |
| 0–95 | 96 | One to eight pairs straddling different rounding cells. Each pair cancels its own linear change in the projected margin. |
| 96–191 | 96 | Paired contacts with a rotating component. A signed perturbation couples a small exponential contact to a polynomial zero of order 2, 4 or 6. |
| 192–223 | 32 | Exact rotating boundaries with midpoint ties and zero, tiny, endpoint or broad ticks. |
| 224–255 | 32 | Opposing full-width vectors on reflected slopes. They cancel exactly at tick zero. |

Each block of 96 uses every reduced denominator exponent from 110 through 140 once with numerator one, once with an odd numerator of 3–16 bits and once with an odd numerator of 18–47 bits. The final three use ticks of magnitude 1, 3 and 9. A negative tick reverses all slopes. Signs of zero are immaterial.

## Algebra

Let X = exp(a/2^k) after slope reversal. A repeated-node divided difference of exp(t x) at nodes t = 0 through 6 gives a polynomial P(X) with rational coefficients at x = a/2^k. Partial fractions, clearing denominators and removing a positive gcd use integers or exact fractions. With multiplicities m, its first nonzero Taylor moment has order sum(m) − 1, checked algebraically. Its value is positive for x > 0 by the divided-difference mean-value theorem. Mixed multiplicities keep the integer coefficients small. The generator chooses orders 13–20, sometimes mixing orders within a request.

Use integer mass D = 198 H and numerators N = 200 H Z + F, all in minimum-subnormal units for values. For the design vector Z the projected margin satisfies

    M = ||N||² − 100 ||N − DZ||² = 99 (400 ||Z||² H² − ||F||²).

Each pair has Z = (0, −1) and F = (99H − P, 99H + P). At P = 0 the first lane is a midpoint and the second sits just inside the cell for −1. The other lanes supply the residual squared length in the table in generate.py. This gives M/99 = −2 Σ P_i². At short positive arguments P_i/H is tiny, so the design anticipates infeasible cases whose nearest-word decision also requires resolving the midpoint.

For the rotating version let H = K(U² + V²). Use a positive cubic U and a cubic V with a zero of order 1–3 at one. Keep F₀ = −2zH and replace a 2zH component by (2zK(U² − V²), 4zKUV). Add sP₀ to F₀ and to the first rotated component for alternating s = ±1. The resulting identity is

    M/99 = 8sz K V² P₀ − 2P₀² − 2 Σ P_i².

The signed term targets both sides of the threshold. The exact controls omit all perturbations. The code checks the full polynomial identity by expansion and reconstructs every synthesized bank from the encoded BF16 words. These are construction checks. No numerical reader, grading oracle or held-out seed was used.

## Reproduction

Run `python3 -IBS generate.py` in this directory. On Codex Cloud Linux CPU, CPython 3.12.14, the all-zero seed yielded 256 distinct requests and 256 distinct normalized banks, 14,862–53,676 tokens per request, 83,275 compressed rows total and at most 440 rows per request. The normalized key uses the absolute tick and removes slope reversal, lane signs and lane permutations. The ordered digest hashes concatenated binary SHA-256 digests of compact ASCII JSON of [tick, sorted(rows)].

    d9248ffc3142a7f914892f0f7c598c01f611450d28abba044b3490ba462aab28

Different banks can still have equivalent scalar tests or identical outputs. This is a targeted panel informed by previous public constructions. Its family counts are not population estimates. Difficulty and outcomes remain unmeasured.
