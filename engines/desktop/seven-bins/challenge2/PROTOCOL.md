# Lantern seven-bin blind challenge B

## Scope and order of operations

This file and the generator belong to an independent follow-up test in the Cloud CPU environment. The only scientific inputs are the seven-bin contract and the previously known numerical problem. The designer did not inspect the new method, judge, trial scores or official seeds. Construction uses Python integers and fractions. No solver outputs enter generation. No production qualification, hardware inference, GPU activity or model claims follow from this challenge.

1. Check the local SHA256SUMS and record its own digest. Freeze the methods, references, scoring rules and resource ceilings before inspecting this design or selecting one fresh 32-byte seed.
2. Use exactly that seed for the full ordered sample, including all failures. A validation failure is a failed run. Preserve evidence and investigate separately. Do not redraw the seed or silently replace any request.
3. Key the official requests by signed query tick and physical rows. Keep family names, serial numbers, construction constants and analytic witnesses away from the methods. Give each method the original request under the declared identical input contract. Compare row-level outcomes, word choices, resource use, refusals, and false claims against independent references. Separate BF16 feasibility from the correctness of a particular proposed output and from nearest-even word selection. Charge all retries and preserve every ambiguous case.
4. Report by family and overall. This is a deliberately structured challenge with correlations within families. A score here does not estimate a population frequency, speedup or universal success probability. If an improvement is inspired by these cases, label its results on them as development results.

## Interface

The self-contained file **blind.py** needs Python 3.10 or newer, with the standard library only. There is no earlier generator dependency. The separate file **stencil.py** records an early derivation, also included in blind.py. It is archival only. The functions are as follows.

- `cases(seed_bytes)` yields 1,440 tuples (family, serial, T, rows). Serials range from 0 through 1439. The input must be 32 bytes.
- `key(T, rows)` returns the SHA-256 hex digest over ASCII compact JSON [T,sorted(rows)] with no final newline.
- `validate(seed_bytes)` checks the structural domain, dimensions, count budget, merged-row property, and key uniqueness, and returns ordered key digest, family counts and diagnostics. Effective normalized-bank counts are reported separately.
- `python3 -IBS precheck.py` reproduces the structural pilot on 32 repetitions of byte 0x3c. The pilot checks raw fields, coefficient identities, physical row reconstruction, an alternative word decoder, and replay of the ordered digest. Its Python version is metadata. The pilot is excluded from scoring. No official seed is included here.

Every request gets a separate SHA-256 counter stream with a fixed domain prefix and big-endian serial. Draws for finite ranges use rejection before reduction. The decomposition routine has its own deterministic search and cannot perturb the query stream.

## Physical representation

Each row is [a,s,words,c], with a from −144 to 0, s from 0 to 6, 64 finite BF16 words of magnitude at most one and positive multiplicity c. Negative zero is omitted. Total multiplicity is at most 65,536. All seven bins are present. Let $t=|T|/2^{149}$, $X=e^t$, and reverse the slope index for negative T. In minimum BF16 subnormal units, a row with decoded vector V adds $c2^{144+a}$ to bin mass D and $c2^{144+a} V$ to its numerator N. Each bin is a coefficient of a polynomial of degree at most six. The answer is $N(X)/D(X)$ in those same units.

The encoder emits signed byte planes with common dyadic row scales and multiplicities. Residual nonnegative mass is represented by zero values using nine-bit chunks plus an exponent-zero remainder. Equal (exponent, slope, words) triples merge, then all rows shuffle. Generated coefficient arrays are reconstructed from the resulting rows with exact equality required before release. High and low midpoint banks have each $D_j<768\cdot2^{144}$, and the lifted banks fit that bound as well. Nine-bit mass chunks cost at most $7\cdot16\cdot511$ tokens, upper mass at most $7\cdot768$ including the high byte planes, and lower data planes at most $7\cdot36$. The cap is also checked directly.

## Why degree twelve matters

For a candidate vector Z the exact inclusive ten-percent condition is

$$ P_Z(X)=\|N(X)\|^2-100\|N(X)-D(X)Z\|^2\ge0. $$

The first four families use an integer sum-of-squares realization of a *chosen* signed-margin polynomial R. Let H be a strictly positive seven-coefficient polynomial with even-degree coefficients at least $2^{145}$, odd-degree coefficients about 1/64 as large, and all coefficients divisible by 20. Set $D=99H$, $N=100HZ+10F$, $m=\|Z\|^2$. Expansion gives

$$P_Z=9900(mH^2-\|F\|^2).$$

We choose F so this is exactly $9900R$, including when R is identically zero. Thus R can be a degree-twelve contact with an odd-order sign change. Its sign need not come from a squared degree-six residual. The generator checks the entire polynomial coefficient identity before generating physical rows.

For plain lifts choose $m\in[1,15]$. For coupled lifts reserve up to six coordinates. On each such lane choose $k\in[0,4]$, $b\in\{0,1\}$, $z=k+b$ and

$$ \kappa=\frac{99(2k+1)-200z}{20}, \qquad F_i=\kappa H+(2b-1)h_i. $$

Then $N_i/D=k+1/2+(2b-1)10h_i/(99H)$. Perturbations are either zero, a signed-contact stencil with known nonnegative evaluation, or a positive polynomial times a power of $X-1$. Set $m=1+\lceil\sum_i\kappa_i^2\rceil$. Fill the remaining squared norm of Z with threes and ones. Signs and positions are permuted jointly in the final numerator. Halfway ties can admit multiple equally accurate outputs. The hidden construction vector is a mathematical witness only, and is never a substitute for an independent nearest-even calculation.

To implement the lift let $M=mH^2-R-\sum_i F_i^2$ after removing the reserved lanes. Write $c_j=M_{2j+1}/2$ and $d_j=M_{2j}-|c_{j-1}|-|c_j|$ with out-of-range c values zero. Odd coefficients are even. The mass pattern keeps d nonnegative, checked exactly at generation. Then

$$ M=\sum_{j=0}^5 |c_j|(X^j+\operatorname{sgn}(c_j)X^{j+1})^2
     +\sum_{j=0}^6 d_j X^{2j}. $$

Represent each integer weight by four integer squares. The resulting 52 lanes leave room for all reserved coordinates in 64 dimensions. The bounded deterministic search uses only successful square identities. No primality assumption is needed. Exhaustion stops generation.

For $1\le X\le e$ we have $H\ge2^{145}X^6$, $|h_i|/H\le7\cdot2^{-17}$ and $|R|/H^2\le13/64$. On plain lifts $\|F\|/H\le\sqrt{15+13/64}$. On coupled lifts the remaining squared norm divided by $H^2$ is at most $2+13/64+2\cdot6\cdot6\cdot7\cdot2^{-17}<2.21$. For ordinary lanes $|N_i/D-Z_i|\le(3+10\|F_{\rm ordinary}\|/H)/99<1/2$. On reserved lanes the displayed variation about the midpoint selects the intended side or an exact tie. All these small BF16 values have unit spacing. Thus a negative R at the query excludes every BF16 answer, including when a midpoint is tied. This analytic construction is a consistency check. The official comparison should still use the independent references.

## Contact sources

For multiplicities $m_j$ consider $1/\prod_j (s-j)^{m_j}$. Its partial fraction at j supplies coefficients of $t^r e^{jt}/r!$ from the terms $(s-j)^{-r-1}$. The corresponding exponential sum vanishes through order $\sum m_j-2$ at zero and has first nonzero derivative 1. Its later Taylor coefficients are nonnegative by expanding the product at infinity as a power series in $1/s$ with nonnegative coefficients. Differentiating d times reduces the contact order by d. The code checks all zero moments and the leading nonzero moment exactly before substituting the dyadic t, clearing denominators and dividing by a positive common divisor. The full-thirteen-index variants and mixtures realize signs near extended cancellation. All changes of multiplicity or coefficient size are prescribed from construction parameters, independent of any method.

A second source draws one of two adjacent dyadic query ticks around $\log(p/q)$ with $1<p/q\le8/3$. The floor is bracketed with 128 terms of the rational atanh series and an explicit geometric tail. Integer factors $(qX-p)^r$ with a positive cofactor create high-order contacts away from zero. This family is independent of the pole construction. No numerical solver is executed.

## Panel

| Family | Count | Intended pressure |
|---|---:|---|
| lift | 288 | Degree-twelve signs around very small ticks, including 1, 15, 16 and 17 |
| coupled | 288 | Same sign challenge with 1–6 reserved BF16 halfway coordinates |
| rational | 144 | High-order contacts around log-ratios, alternating plain and coupled lifts |
| sphere | 144 | Exact ten-percent polynomial identity, with and without tied coordinates |
| high_mid | 96 | Normal-range adjacent BF16 values and high-order dyadic perturbations |
| low_mid | 96 | Small and transition-bin midpoints, with mixed signs and support |
| ratio_mid | 96 | Midpoint perturbations near log-ratios |
| zero | 96 | Exact cancellation in all seven bins |
| ties | 96 | Adjacent-word ties including bin boundaries and the neighborhood of magnitude one |
| remnant | 96 | Exact opposing pairs plus one residual of total magnitude four in scaled bank units |

The final three families use raw rows with exactly 65,536 tokens. They provide independent controls for exact zero, nonzero underflow-scale targets and nearest-even tie handling. All labels and serials are metadata for stratified analysis only.
