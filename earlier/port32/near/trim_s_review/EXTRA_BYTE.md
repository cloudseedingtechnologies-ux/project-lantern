# A sufficient extra-byte guarantee on the Q480 branch

Independent auxiliary check. The Trim32S wire and schedule are unchanged. The separate Extra338 specification uses the conservative condition that every marked query has absolute value at most two.

## Proof

Set \(S=2^{480}\), \(p=|q|\), and let \(t\) denote the integer distance from the first occupied projected key. The physical span is at most 256. The positive step is built by \(p\) floor products with the public Q480 increment. It inherits \(p\) increment errors and at most \(p-1\) additional floor errors. The first product starts at \(S\) and is exact. Repeating this step \(t\) times likewise introduces at most \(t-1\) additional floor errors. Every ideal weight is at least one. Relative errors therefore lie in \([0,D]\), where

\[
D=\frac{2pt-1}{S}\quad(t\ge1).
\]

Use \(D=0\) when the span is zero. For a bound on all rows take the largest distance. For a single physical coordinate \(v\) in least BF16 units, \(|v|\le2^{133}\). Under the exact normalized weights let \(E\) denote expectation and let \(0\le \delta\le D\) be the relative downward loss of the row weight. The true and numerical means are \(E[v]\) and \(E[v(1-\delta)]/(1-E[\delta])\). Thus

\[
|\widehat Y-Y|
=\frac{|\operatorname{Cov}(v,\delta)|}{1-E[\delta]}
\le\frac{2^{132}D}{1-D}.
\]

The inequality uses Cauchy-Schwarz with \(\operatorname{sd}(v)\le2^{133}\) and \(\operatorname{sd}(\delta)\le D/2\). The latter follows by centering at \(D/2\). At \(p\le2\) this gives

\[
2^{338}|\widehat Y-Y|
\le\frac{1023}{1024(1-1023/S)}<1.
\]

Flooring then adds less than one unit, so radius 2 suffices. The old F330 integer is exactly the signed high part of the F338 integer. The shifted numerator fits 974 magnitude bits by \(510+126+338\). The signed field fits 43 bytes because the Q480 mean has magnitude below 17 in the marked regime. No changed weight arithmetic is necessary.

## Stronger sufficient table

For fixed \(p\) write \(W_t\) for the computed nonnegative weight in Q480 units. The ratio \(W_t/(S e^{pt/512})\) cannot increase with \(t\), since the numerical step is at most the exact step and each product rounds down. To use the variance proof it therefore suffices at the last occupied span to check

\[
(2^{470}+1)\left(1-W_t/(S e^{pt/512})\right)<1.
\]

[extra_byte.py](extra_byte.py) checks all 4,112 combinations of \(p=1,\ldots,16\) and \(t=0,\ldots,256\). The upper and lower Taylor bounds settle this comparison in each case. The largest passing span for each \(p\), in increasing order, is

    256 256 256 256 239 209 165 134 115 109 96 90 85 77 71 65

At full span the upper bounds for the first four relative losses, in units of \(2^{-480}\), are 222, 335, 450 and 795. Both sign directions use the same absolute-query proof. A larger span fails this sufficient variance criterion. It need not imply an incorrect numerical answer.

The integer proof uses Q498 Horner bounds of degree 192 for \(e^x\) with \(0\le x\le8\). It separately uses a Q500 forward recurrence at the last passing span, first omitted span if any, and span 256. In each case the omitted tail is below one unit since \(e^8<2^{12}\) and \(193!\ge2^{1104}\) by multiplying the greatest lower powers of two of all factors. The largest observed multiplier input and product were 509 and 972 bits. The [proof receipt](extra_first.json) contains the exact public increment, all cutoffs, endpoint bounds and widths. No changed dispatch on these larger spans was benchmarked.
