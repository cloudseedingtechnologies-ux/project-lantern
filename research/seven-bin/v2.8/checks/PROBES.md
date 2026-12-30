# Lantern v2.8 • independent probes inside a single exponential cell

Run `python3 -IBS checks/probes.py` from the kit root. The module uses only Python's standard library. The generator reads no candidate implementation, verdict, referee or stored score. Its design uses the v2.7 same-cell construction as inspiration. This is a targeted numerical stress suite with related sign and threshold pairs, unsuitable for estimating the rate of difficult inputs in a real workload.

The function `cases()` yields `(family, label, T, rows)`. Every row is `(j, b, words, count)` with 64 unsigned BF16 words. Labels identify the parameters and do not enter the numerical decision.

| Magnitude of query tick with A = 2^149 | Power | Mixed | Sum |
|---|---:|---:|---:|
| Endpoint, A | 288 | 288 | 576 |
| Dyadic, eight small-denominator fractions of A | 96 | 96 | 192 |
| Rim, A minus eight offsets from 1 through 2^132 + 1 | 96 | 96 | 192 |
| Interior, eight other fractions of A rounded downward | 96 | 96 | 192 |
| **Total** | **576** | **576** | **1,152** |

Each positive tick also appears negated with all slopes reflected and row order reversed. This transformation multiplies every weight by the same positive factor. Each sign has a pair of neighboring integer thresholds. There are 288 parameter groups, four requests per group. The endpoint tests cover every combination of polynomial family, degree 1 through 6, contact denominator 9 or 11, and depth 194, 200, 224, 250, 268 or 275. The other tests use depths 200, 250 and 275, cycling degrees and denominators. The integer depth controls the scale of a perturbation in a polynomial. It is not a measured precision requirement.

## Constructing two contacts inside one cell

Let $X=\exp(|T|/A)$ and $Q=2^{184}$. The power family uses $F(x)=x^d$. The mixed family uses $F(x)=2x^d+x^{d-1}$ for $d\ge2$, and $3x$ at degree one. For depth $s$ set

$$
m=\lfloor QX\rfloor,\qquad K=\lfloor 2^s F(X)\rfloor,\qquad k\in\{K,K+1\}.
$$

The code proves by integer arithmetic that

$$
2^s F(m/Q)<K<2^sF(X)<K+1<2^sF((m+1)/Q).
$$

The middle inequalities come from outward summation of the Taylor series for each $\exp(j|T|/A)$ on a grid of step $2^{-416}$. Round each retained term down and up by recurrence. Once the upper term is at most one tick at order at least 12, all remaining ratios are at most $6/13$, so the remaining sum is below one tick. The two outer inequalities use exact evaluation at rational grid endpoints. Since $F'\ge1$ for $x\ge1$, the roots $F^{-1}(k2^{-s})$ straddle $X$ within less than $2^{-s}$ on each side. Neither root touches a Q184 endpoint. Every valid enclosure required to cover an entire Q184 cell must contend with these roots.

## Actual BF16 rows and geometry

In minimum-subnormal units let $v,w$ be sparse signed vectors with $\langle v,w\rangle=1$. The power case has $v=w$ of unit norm. The mixed case has up to 12 active coordinates in $v$, and $w$ shares one with $v$ and has two additional transverse coordinates. Put $p\in\{9,11\}$ and $1\le\mu\le4$ integral. Groups of $p$ tokens at a common weight contain the vector $10\mu v$, one signed power or byte contribution along $w$, and $p-2$ zeros. Express the bin coefficients with weight scale $2^{144+j}$ as in the seven-bin model. The resulting mass and numerator satisfy

$$
D=pH,\qquad N=10\mu H v+(2^s F-k)w.
$$

Here $H$ is the sum of group weights after the common scaling. The highest-degree term includes at least one group at $j=0$, so $H(x)\ge2^{144}$ on the tested cell. An integer coefficient is split at bit 277. The high part becomes repeated units of BF16 magnitude 1 with $j=0$. Each byte of the low part starting at bit $i$ uses $j=\min(0,i-144)$ and an exact BF16 magnitude of the byte times $2^{\max(0,i-144)}$ in subnormal units. The last byte is limited to five significant bits. The checker decodes all 64 signed words of every input row and verifies the mass and numerator identities coefficient by coefficient. Maximum expanded request size is 3,014 tokens.

For $Y=N/D$, $Z=\mu v$ and $\delta=(2^sF-k)/(pH)$, expansion gives

$$
100\|Y-Z\|^2-\|Y\|^2
=2\mu(990/p-100)\delta\langle v,w\rangle+99\delta^2\|w\|^2.
$$

At the actual argument, $|\delta|<2^{-144}/p$. The displacement of each coordinate from $Z$ is bounded by $4/9+2^{-144}/9<1/2$, so $Z$ is uniquely nearest. The coefficient of the linear term is nonzero and the quadratic term is too small to reverse it. The paired requests therefore test opposite sides of a genuine 10% contact, even for the skew case. The generator emits no answer records.

## Reproduction pins

- Generator SHA-256 `8b30624fae08f1aa7fae7570ecd2e88a166c43ab944ec3d140bd685700817ba3`
- Ordered input SHA-256 `7bdb39858af2ac409fc1714b88bfdc1ed9e58e7ea1cdd13901f4e7853962ac83`

The second digest hashes the concatenated 32-byte SHA-256 digests of compact ASCII JSON for `[T, sorted(rows)]` in generation order. All 1,152 digests and all family-label pairs are distinct.
