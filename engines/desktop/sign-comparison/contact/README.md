# Contact signs for the fourteen Lantern v1.0.0 shapes

Run in this directory with BASE set to the unpacked Lantern-Desktop-Seven-Bins-v1.0.0 directory.

```sh
python3 -IBS check_shapes.py "$BASE" > replay.json
cmp shapes.json replay.json
```

Verified in Codex Cloud, Linux x86_64, CPython 3.12.14, one CPU process, standard library. The checker pins the inspected challenge5/blind.py by SHA-256 and checks its entry in SHA256SUMS. It loads only the shape tables, arithmetic imports and required math functions. It uses the release's shape construction and independently checks its outputs by differentiated polynomials, without relying on the release's moment tests. Read JSON with arbitrary-precision integers. All polynomial coefficient arrays are in ascending order.

## Exact sign certificate

For each shaped(m,i), let p_j(t) be row j, F(t) = Σ p_j(t) exp(jt) and B(x) = Σ p_j(0) x^j. The coefficient identity p_{12−j}(t) = p_j(−t) holds for every row.

| m | i | order d of F at zero | sign of F for t ≠ 0 | nonzero initial values below |
|---|---|---|---|---|
| 4 | 0…7 | 40 | negative | 12 negative |
| 5 | 0…5 | 54 | positive | 11 positive |

The checker iterates ordinary differentiation through order d. All earlier values vanish. The JSON records the first nonzero derivative, so the leading Taylor coefficient is that integer divided by d!.

For a global sign proof define G₀ = F and G_{k+1} = (D−a_k)G_k for a_k = floor(k/m), 0 ≤ k < 13m. The coefficient update for each row is p_j ↦ p'_j + (j−a_k)p_j. Each exponent is eliminated after m matching factors, and the checker verifies G_{13m} is identically zero. For each shape, G_k(0) vanishes for k < d. All values for d ≤ k < 13m have the same strict sign, recorded as G_at_zero_from_order. The integrating factor gives

    G_k(t) = exp(a_k t) [ G_k(0) + ∫₀ᵗ exp(−a_k s) G_{k+1}(s) ds ].

Starting at k = 13m−1 and descending, every G_k has that strict sign for t > 0. Reflection gives F(−t) = exp(−12t) F(t), proving the same sign for t < 0.

For B, every coefficient of B(−x) is strictly positive, covering x ≥ 0. The binomial shift B(1+y) has coefficients zero in degrees 0 and 1 and strictly positive in degrees 2 through 12. This proves a double root at 1, positive leading quadratic coefficient, and positivity for x > 1. By reflection B(x) = x^12 B(1/x) for x ≠ 0, so positivity extends to 0 < x < 1. Thus 1 is the only real zero.

The signs and orders also hold for fixed positive linear combinations within each m. These are real-variable identities for the fourteen specified input shapes. No floating-point implementation, generated physical bank or other family is certified here.
