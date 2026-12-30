# Independent boundary generator

The frozen input recipe is `stress.py`. It uses no solver, feasibility reader or output records. From the release root run `python3 -IBS checks/stress.py` to check input shape, value ranges and uniqueness. Request identity is the SHA-256 of the signed integer tick and sorted raw row tuples in compact JSON. Only the rows and tick enter an algorithm.

| Family | Cases | Purpose |
|---|---:|---|
| stress_origin | 384 | Radial perturbations near a root at 1 |
| stress_shifted | 384 | Radial perturbations near a root at 2 |
| stress_transverse | 192 | Perturbation in an orthogonal coordinate |
| stress_equal | 96 | Exact contacts at every query or only at zero |
| stress_zero | 48 | Exact cancellation within or across bins |
| stress_tiny | 48 | Small nonzero signals after cancellation |

There are 1,152 distinct inputs and 672 reach the physical capacity of 65,536 rows. Opposite sign pairs of magnitude one are included in each group. They cancel exactly in the numerator. The rows are shuffled with a deterministic seed.

## Construction

Use units of the minimum BF16 subnormal, $2^{-133}$. Write $X=\exp(t)$ before the optional orientation reversal. Changing $(t,b)$ to $(-t,6-b)$ multiplies every weight by the same factor. Let $s$ be a signed vector on one to 63 coordinates. Let $v=s$ for a radial displacement, or let $v$ be a signed unit vector orthogonal to $s$. Set $d\in\{9,11\}$ and $m\in\{1,2,3,4\}$ for contact probes, $m=0$ for zero and tiny controls. For root $a\in\{1,2\}$ and order $1\le r\le6$ define

$$
H=K X^{b_0}+2^j(X+a)^r,\qquad
D=dH,\qquad
N=10mH s+\epsilon 2^j(X-a)^r v.
$$

Here $K\ge5$ is a padding count, $j\le-23$ and $\epsilon$ is $-1$, 0 or 1. The absolute binomial coefficients give multiplicities. Each group of $d$ rows provides a single $10m s$ contribution, one signed unit adjustment, a cancelling pair and zeros. Replacing one zero row by two at half weight changes the physical count without changing either polynomial.

## Boundary geometry

Let $y_0=10m s/d$, $z=m s$ and $\delta=\epsilon 2^j(X-a)^r/(dH)$. Then $N/D=y_0+\delta v$. Since $|X-a|<2$ and $X^{b_0}\ge e^{-6}$,

$$
|\delta|\le 2^{-23}64 e^6/45 < 1/1000.
$$

For $m>0$ the unperturbed coordinate distance to $z$ is at most $4/9$, so the displacement cannot move any coordinate past its nearest-neighbor midpoint. The squared error test has residual

$$
100\|y_0+\delta v-z\|^2-\|y_0+\delta v\|^2
=2m(990/d-100)\delta\langle s,v\rangle+99\delta^2\|v\|^2.
$$

The constant term vanishes. The first-order term flips sign between $d=9$ and $d=11$ and vanishes for transverse perturbations. This explains the need to test both signed and second-order differences. For $|t|=2^{-149}$, $a=1$, $r=6$, $j=-144$, the numerator displacement scales as $2^{-1038}$ before the denominator. The transverse squared contribution can thus be over 2,100 bits below a unit in subnormal coordinates.

For the second root the query ticks are offsets from $\lfloor2^{149}\ln2\rfloor$. A rational truncation of $2\operatorname{atanh}(1/3)$ with a geometric tail proves the floor directly. No estimate of the true output enters request generation.
