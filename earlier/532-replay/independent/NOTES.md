# Independent integer census

Rebuild from the definitions of the historical ordered grid in GATE.md. No prior implementation, floating-point norm or code for the new methods is used. The shared grid definitions and assumption of independent mass intervals and continuous value balls limit independence.

```sh
python3 -IBS audit.py > check.csv 2> check.json
cmp check.csv held.csv && cmp check.json counts.json
```

Each geometry uses A in {1,2,4,8,16} and two ordered pages, each with k in {0, ±8, ±16, ±32, ±64}, j in {0,4,12} and twice_L in {0,1,2}. The first axis is the all-ones vector normalized to length one. The second is identical or alternates signs. In the scaled inequality, the active contribution is −A along the first axis plus a scalar −10A. A page at mass m in [L,1] contributes mk along its axis and adds m(j−10) to the scalar.

For each page compute p± = max over m of m(j−10 ± k). An axis anchor w with penalty e covers the two signs exactly when w+e ≥ p+ and −w+e ≥ p−. The crossing w = (p+−p−)/2, e = (p++p−)/2 minimizes the old split certificate because moving w by any amount increases the least penalty by the absolute displacement, while the combined norm can decrease by at most that amount. The code scales w and e by four to stay integral.

The reference instead uses the original 32 plus and 32 other entries of the vector after doubling masses and stripping the common factor 99/128 from the transformed vector. At each corner, first check the remaining radius is nonnegative, then square. A convex combination of passing corners passes by convexity of norm plus scalar. The opposite direction follows because each corner is allowed and the independent radius errors can align with the residual.

All 532 rows are orthogonal. 206 have one variable mass, 326 two. Thirty touch equality and 502 are strict. Every row has two nonzero k. There are 82, 118, 144, 188 and 0 rows respectively in increasing active mass. Rows are ordered parameters, including both signs of k2. They do not represent sampled traffic frequencies.

**A strict witness.** For A=1, k1=k2=−16, j1=j2=L1=L2=0, the optimized anchor is (−4,−3), and penalties sum to 6. The bound gives 5+6−10=+1, so it withholds. At the four corners the actual margins are 1−10, 17−20, √257−20, √545−30. The largest equals −3.

**A sensitive witness.** For A=2, k1=32, k2=−16, j1=j2=L1=L2=0, the corner masses (1,0) give equality at 30−30. Enlarging only the upper bound on the first mass from 1 to 1+ε makes the worst margin at least 22ε for any ε>0. For ε=2⁻⁵⁴ nearest binary64 would hide this change. Equality cases require conservative input enclosures and exact or outward arithmetic.
