# Conditional proof for two optional Quartz records

The proposed weight allowance 2,048, affine-factor allowance 225,281, field widths and scale screen are sufficient. The complete finite arithmetic check improves the actual weight error to **strictly below 447** Q344 units and the affine-factor error to **strictly below 48,491**. With the proposed radii unchanged, sufficient separations from the optimal 10% threshold are **\(2^{-192}\)** for no shift and **\(2^{-178}\)** for a nonzero affine shift.

These claims assume legal bounded integer rows and signed queries, correct ROM and centers, the original exact projected zero mask, a verified class match to a selected representative, signed floor arithmetic and completion of the original inclusive gate and exclusion tests under the full budget. They do not establish that two entries cover all candidates, that the priority rule picks a particular candidate, or that a new reader and its billing are implemented correctly. No held-out inputs, results or new reader code entered this check.

## Integer reconstruction

Put \(Q=2^{344}\). For each \(t\in[-2048,2048]\) initialize at the floor for \(-2048\) if negative and use \(k=t+2048\). Otherwise initialize at \(Q\) and set \(k=t\). Multiply by the floor of \(Q\exp(2^j/512)\) when bit \(j\) is set, visiting \(j=0,\dots,11\) and flooring after division by \(Q\) at every step. The exponent \(+2048\) uses bit 11 alone. The negative endpoint uses no positive bit.

All errors are one-sided. In an unrolled product, each input floor contributes less than one unit times the product of the other exact factors. Each intermediate truncation contributes less than one unit times the remaining exact factors. Every such product is below \(e^4<55\) because the positive tick sum is at most 2,048. There are at most 11 selected bits, plus possibly the negative initializer. Even \(55(2\cdot11+1)=1265\) suffices without enumeration.

[proof.py](proof.py) uses directed integer Horner arithmetic at 420 fractional bits. The positive degree-160 Taylor tail is below \(2\cdot8^{161}/161!<2^{-420}\), also covering the affine range. Negative exponents use directed reciprocals. Both endpoints give the same Q344 floor at every tick. The 13 public floors match the independent frozen Atlas helper. For the specified low-bit-first order, the largest absolute difference from the true exponential is 446.664116156539310269… units at \(t=2045\). The [receipt](proof.json) includes the exact directed decimal bounds. An alternate bit order is logged only as a diagnostic.

The additional 13 unsigned 44-byte floors use 572 bytes. Together with the specified 68,850-byte Quartz ROM they consume 69,422 of 69,649 bytes. Four existing entries take 112 bytes of slot 31. Two 184-byte refinements take another 368, leaving 32 bytes. Each refinement's physical centers use \(46+4\cdot32=174\) bytes, leaving ten bytes within that record.

## Which unresolved requests pass the scale screen

Let \(D,N\) denote the true mass and signed numerators including \(Q\), \(C=2^{126}\), \(T=CN/D\) and \(m=\|T\|_2\). Thus \(T\) uses units of the least BF16 subnormal. Write \(r=\|T\|_\infty\). Suppose the base Quartz reader completed and returned an **undecided** HOLD. A status flag alone does not suffice because the wire status also says HOLD for proved impossibility. Exclude budget denial and malformed data.

The [base half-width proof](../quartz_math/REVIEW.md) gives a conservative sufficient gap below \(10^{-10}\), verified again here. Thus a nonzero undecided target has \(0.09<\eta<0.11\), where \(\eta\) is the optimum BF16 relative error. The exact all-zero witness would already have delivered zero. Any nonzero optimum contains a word of magnitude at least one least unit. Therefore \(1\le r+\eta m\le(1+2\eta)r\). Normal rounding has relative error at most \(1/256\), and four subnormal half-steps contribute at most one in norm. Hence \(\eta\le 1/256+1/m\).

Let \(D_*=2048Q/55\), and use the original Quartz center errors \(E_D=56\cdot2048\cdot2^{110}+1\) and \(E_N=56\cdot262144\cdot2^{110}+1\). If \(d_0,n_0\) are the base centers before 40-bit compression, the preceding inequalities imply
\[
 \tfrac12 <
 \frac{1/(1+2\cdot0.11)-CE_N/D_*}{1+E_D/D_*}
 \le r_0=\frac{C\max_i|n_{0,i}|}{d_0}
 \le\frac{1/(0.09-1/256)+CE_N/D_*}{1-E_D/D_*}<16.
\]
In particular the common numerator drop is positive. With \(p=\mathrm{bitlength}(\max|n_0|)-39\), \(d=\mathrm{bitlength}(d_0)-40\) and \(s=p-d+125\), the definition of bit length yields \(2^{s-1}<r_0<2^{s+1}\). Thus **\(-1\le s\le4\)** is necessary. The proposed \([-2,5]\) screen covers this range. Neither range predicts the verdict. The controls include a screened immediate delivery and an unscreened true exclusion.

## Field fit and class guard

Since \(310\le d\le321\), the proposed screen implies \(183\le p\le201\) and \(\max|n_0|<2^{240}\). The true numerator magnitude per coordinate is below \(2^{240}+E_N\). A stored direct refinement therefore fits 241 magnitude bits, even after allowing the new center error.

Suppose every physical key \(p_i\) satisfies \((q-q_0)\cdot p_i=\delta\). Then \(D(q)=e^{\delta/512}D(q_0)\), and likewise for every signed numerator. The same conclusion follows if all projected count and signed-sum groups agree after exactly this translation. Include counts at positions whose signed sums are zero. For the rowwise test, identical keys give one class. If all keys lie on a line and two distinct keys are \(p_0,p_1\), use \(q\cdot(p_1-p_0)\) as the class key. Noncollinear support permits no distinct queries satisfying the rowwise condition. Compute the shift from any anchor after certifying constancy. A shared unoriented primitive direction alone is insufficient.

Even if the representative itself did not pass the screen, its numerator center has magnitude below
\[
 3025(2^{240}+E_N)+2048\cdot262144<2^{252}
\]
because \(|\delta|\le4096\) and \(e^8<3025\). This fits signed 32 bytes. Unfiltered classes without a screened witness require a separate fit check. The mass center is below \(2048\cdot55Q<2^{361}\) and fits unsigned 46 bytes. Use wider signed accumulators until all terms have been summed. Individual partial signed sums need not fit the final field.

## Affine shifts

For \(\delta=0\) use the original refinement center. For a nonzero shift put \(u=\lfloor\delta/2\rfloor\) and \(v=\delta-u\). Both lie in the supported tick range even for odd negative \(\delta\). Let \(W(\cdot)\) denote the reconstructed weight and \(h=\lfloor W(u)W(v)/Q\rfloor\). If the weight error is below \(w\), the loss \(Qe^{\delta/512}-h\) lies in \([0,110w+1)\). In particular \(w=2048\) gives the proposed 225,281 bound. The exhaustive calculation over the 8,193 integer shifts places the maximum at \(\delta=4090\), with loss 48,490.104839493462808307… units.

For a signed or unsigned stored center \(A\), transform by \(\lfloor Ah/Q\rfloor\), including floor toward minus infinity for negative products. Let \(V=2048\) for mass or \(262144\) for a signed column. Then \(|A|\le55QV\), the original center error is at most \(wV\), and the transformed error is bounded by
\[
 V(3025w+55H)+1
\]
for factor allowance \(H\). The final unit covers the last floor.

| Path and bound | Mass error | Component error |
|---|---:|---:|
| Direct, proposed radii | 4,194,304 | 536,870,912 |
| Direct, \(w=447\) | 915,456 | 117,178,368 |
| Shifted, proposed radii | 68,719,476,736 | 8,796,093,022,208 |
| Shifted, \(w=2048,\ H=225281\) | 38,063,421,441 | 4,872,117,944,321 |
| Shifted, \(w=447,\ H=49171\) | 8,307,875,841 | 1,063,408,107,521 |

Weight reconstruction needs operands of at most 350 magnitude bits. The working factor \(h\) needs up to 356 bits, so it exceeds a 44-byte weight field. Factor products take at most 700 bits, mass times \(h\) at most 717 and a fitted representative numerator times \(h\) at most 608. The original wide gate and exclusion calculations fit 511-bit multiplicands and 1,023-bit results. These width bounds do not substitute for billing all additional reconstruction operations and ROM accesses.

## Margin for the original gate and strict or tiny tests

Separate the center error bounds \((c_D,c_N)\) above from the possibly larger stored radii \((r_D,r_N)\). For a lower norm threshold \(m_0\), define
\[
 a_0=c_D/D_*,\quad a=r_D/D_*,\qquad
 b_0=2Cc_N/(D_*m_0),\quad b=2Cr_N/(D_*m_0).
\]
The factors of two bound the Euclidean norm in four dimensions. Initially use \(m_0=1/4\). If \(0<m<m_0\), every coordinate endpoint in the tiny test is covered by \(1+b+b_0<2(1-a-a_0)\). Zero is nearest and fails on a verified nonzero target. All exact zeros should retain the original all-zero vote.

For \(m\ge m_0\), write \(\widehat D,\widehat N\) for the decoded midpoints, \(z\) for the nearest-even midpoint words lifted to least units, \(P=\|C\widehat N-\widehat D z\|/(Dm)\), and \(g=a/(1-a_0)\). The proof assumes symmetric radii about the computed centers, with exact zero intervals for marked coordinates permitted. If extra clipping moves a midpoint, use the conservative equal-radius proof unless the tighter midpoint error is re-established.

Comparison with a true optimizer and the triangle inequality give
\[
 (1-a_0)\eta-a_0-b_0\le P\le(1+a_0)\eta+a_0+b_0,\qquad
 \|z\|/m\le(1+b_0+P)/(1-a_0).
\]
At a corner the residual in units of \(Dm\) is at most \(P+b+g(1+b_0+P)\), while the target numerator norm in those units is at least \(1-b-b_0\). This proves delivery if the former is at most 0.1 times the latter. Separate convexity extends the vertex check over the whole box.

In the original exclusion rule, divide the norm of the lower residuals before multiplication by ten by \(2Dm\). Subtracting the numerator half-widths, relative mass penalty and four ceiling errors gives the lower bound
\[
 (1-g)P-b-g(1+b_0)-4/D_*
 \ \ge\ (1-a-a_0)\eta-(a+a_0+b+b_0)-4/D_*.
\]
The upper norm is at most \(1+b+b_0\). Use strict inequality for exclusion. [The checker](proof.py) solves both linear conditions with fractions and substitutes the endpoints back into the unsimplified expressions.

The coarse test already classifies every \(\eta>1/9\). In the remaining band an optimum is nonzero, so \(m\ge1/(1+\eta)\ge9/10\). Repeat with \(m_0=9/10\). With the proposed radii unchanged this yields the following sufficient absolute separations \(|\eta-0.1|\).

| Path | Radius-only proof | Using \(w=447\), symmetric decoded intervals |
|---|---:|---:|
| No shift | \(2^{-191}\) | \(2^{-192}\) |
| Nonzero shift | \(2^{-177}\) | \(2^{-178}\) |

The tighter cutoffs before rounding up to powers of two are below \(1.020\cdot10^{-58}\) and \(1.537\cdot10^{-54}\) respectively. These are sufficient conditions on correctly matched and fully processed refinements.

## Reproduction

The [standard](proof.json) and [optimized](proof_optimized.json) Python 3.12.14 receipts agree outside runtime metadata. Both runs passed 32,991 checks on local Linux CPU 0. Eight small deterministic checks use aggregated order-13 or order-17 differences realizable by bounded 2,048-row inputs. They cover opposite words for opposite queries, shifts of both signs including odd shifts, explicit detection of a reversed shift, interval containment, and direct true nearest-word tests. They do not estimate a success rate on held-out data.

```sh
umask 077
export TMPDIR="$PWD"
taskset -c 0 python3 -IBS proof.py
taskset -c 0 python3 -IBS -O proof.py
```
