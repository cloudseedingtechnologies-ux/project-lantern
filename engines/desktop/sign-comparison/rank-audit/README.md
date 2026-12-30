# Independent finite check for the seven-bin centered reader

Run from the directory containing `verify.py` with Python 3.9 or later. Only the input file and standard library are needed. Adjust `FILE` if the data is elsewhere.

```bash
FILE=../rank/range.json
sha256sum "$FILE"
python3 -IBS verify.py "$FILE" | cmp - audit.json
```

The checked file has SHA-256 `9a6caadc622b61c879d8bfe94988dc345ca07a5539a2a92ba7796da184ee503f`. The verifier reads the `proofs` array only. Reported maxima are ceilings in millionths of the exact left side. The tick digest covers sorted distinct positive ticks in unsigned 19-byte big-endian representation. Every row was tested at each listed positive tick. The signed count assumes reflection and the separate zero argument. This check makes no claim about maximality or physical reader execution.

In the Linux workspace, CPython 3.12.14 pinned to CPU 3 produced byte-identical reports twice. The first pass took 8.127 seconds elapsed. A weak witness `{"proofs":[[1,149,1,[]]]}` failed the margin inequality. Duplicate ticks, invalid omitted nodes, even numerators, out-of-range exponents and values outside the centered branch were rejected.

## What the arithmetic checks

Each shifted expansion uses forward products of linear factors. A common denominator permits exact evaluation of the signed primitive at all nodes. Derivatives at fixed order share all factors besides their integer coefficients, so the gcd over nodes is taken first. The remaining factors then enter the gcd over orders. The reader and the search code are never imported.

For the half-range bound, let $P'=G$ and choose $u_*$ with $P(u_*)$ halfway between the maximum and minimum node values. All roots of $G$ are nodes, so $|P(u)-P(u_*)|$ on the whole interval is bounded by the half-range $w$. Use $tu_*$ as the reference point in the integration identity. Integration by parts bounds
$$
\left|\int_{u_*}^j e^{(j-u)t}G(u)\,du\right|
\le w(1+|e^{(j-u_*)t}-1|)\le w e^{dt}.
$$
For $j<u_*$ use $2-e^{-z}\le e^z$ for $z\ge0$. The derivative-sum bound at $tu_*$ follows by the same product expansion as at zero, because every root lies within $dt$ of $tu_*$. Recovering the uncentered exponential sum contributes a factor $e^{-tu_*}\le1$.

For the margin height, write $v_j$ for bin vectors of norm at most $V=2^{136}$ and use expectation with respect to the unweighted bin masses divided by total mass $A\le2^{160}$. If $Y$ is the exponentially weighted target, the likelihood ratios are between $1/C_6$ and $C_6$, so $\|Y-\mathbb E v\|\le(C_6-1)V$. Nearestness compared with zero gives $\|Z\|^2\le2\langle Y,Z\rangle$ and $\|Z\|\le2V$. Hence $\mathbb E\|v-Z\|^2\le (1+4(C_6-1))V^2$. The coefficient 1-norm of a squared vector polynomial is no larger than the square of the sum of its coefficient norms. Cauchy–Schwarz then bounds the margin height by $A^2 V^2(1+100(1+4(C_6-1)))<102\cdot2^{592}$.

## Additional exact rank control

This separate replay checks 2,904 full-rank matrices for the recorded input. For each node $j$ and row of degree $N$ it evaluates $\sum_r r![x^r]G(j+x)t^{N-r}$ by Horner's rule modulo 1,000,000,007, then uses Gaussian elimination. A nonzero determinant after reduction certifies a nonzero rational determinant since $t$ has a power-of-two denominator. The omitted row scalings are nonzero rational constants. Failure of this additional test alone would be inconclusive. The same CPU completed it in 3.994 seconds elapsed.

```bash
python3 -IBS determinants.py "$FILE" | cmp - determinants.json
```
