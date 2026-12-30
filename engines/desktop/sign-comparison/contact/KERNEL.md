# A sufficient sign from mixed rows

**Mathematical draft for independent review · Codex Desktop / Constellation Crew**

A sum can have a definite integral even when its terms have different signs. We can compare those integrals without evaluating an exponential. The key is that the same repeated integration needed to recover the margin also attenuates later terms. The first correction is smaller by a binomial ratio. The result below tests a **supplied** margin polynomial. Finding the vector, validating its BF16 representation and certifying nearestness are separate jobs.

## Claim and domain

Use the definitions in [LIFT.md](LIFT.md), with degree 12, positive reflected tick $T$, $t=T/2^{149}=a/2^k\le 2^{-64}$ in lowest terms, $6a<2^{41}$, and $L=13h$. The implemented policy uses $h=3$ when $k\ge115$ and $h=4$ otherwise. With $b_i$ the guarded integer accumulators of that map, form
\[
 c_i=b_i g_i a^{i\bmod2},\quad
 (g_0,\ldots,g_{12})=(1,4,2,4,3,24,4,56,5,140,6,84,1).
\]
Let $j$ be the first nonzero coefficient and $r=150-\operatorname{bitlength}(T-1)$, so $t/2\le 2^{-r}$. If
\[
 (L+j+1)|c_j|>2(j+1)\sum_{i=j+1}^{12}|c_i|\,2^{-r(i-j)},
 \tag{1}
\]
then the requested margin has **strict sign** $\operatorname{sgn}c_j$. This is sufficient only. An empty leading index, width stop or equality in (1) produces no new sign. Equality of the actual accuracy margin itself still passes. Any strict negative margin excludes just that proposal unless a separate argument certifies nearestness or proves no answer possible.

## Derivation

Write $D=d/ds$ and $W(x)=\prod_{\lambda=-6}^{6}(x-\lambda)^h$. The interpolating function $P$ of [LIFT.md](LIFT.md) agrees with the centered margin at $s=t$ and has all derivatives of order below $L$ zero at $s=0$. The exact row scaling gives $c_i=a^L(Mq)_i$, with the **same** positive factor on every row. With $z=\tanh(s/2)$ we have $e^{-6s}(1-z)^{-12}=\cosh(s/2)^{12}$. Substitution gives
\[
 a^L W(D)P(s)/h
 =\sum_{i=0}^{12}c_i\,\sinh(s/2)^i\cosh(s/2)^{12-i}.
\]
Omitting a row gcd, or the factor $a$ on odd rows, preserves unanimity but can change the result on mixed rows. The two matrices and their gcds are checked separately for both heights.

The zero initial data let us invert $W(D)$ by convolution with the $L$ kernels $e^{\lambda u}$ on $u\ge0$, using each root with its multiplicity. In their convolution $K(u)$ every simplex term lies between $e^{-6u}$ and $e^{6u}$ since the nonnegative times sum to $u$. The simplex volume gives
\[
 e^{-6u}\frac{u^{L-1}}{(L-1)!}\le K(u)\le
 e^{6u}\frac{u^{L-1}}{(L-1)!}.
\]
For $x\ge0$, $x\le\sinh x\le xe^x$ and $1\le\cosh x\le e^x$. Define
\[
 I_i=\int_0^t K(t-s)\sinh(s/2)^i\cosh(s/2)^{12-i}\,ds,\qquad
 A_i=\frac{t^L}{L!}\frac{(t/2)^i}{\binom{L+i}{i}}.
\]
The beta integral of $(t-s)^{L-1}(s/2)^i/(L-1)!$ is exactly $A_i$. The previous bounds yield $e^{-6t}A_i\le I_i\le e^{6t}A_i$. Each $I_i$ is positive. The ratio between the envelope factors is $e^{12t}<2$ by $12t<1/2$ and $e^x\le 1/(1-x)$ for $0\le x<1$. For every $i>j$,
\[
 \frac{I_i}{I_j}\le e^{12t}\left(\frac{t}{2}\right)^{i-j}
 \prod_{m=j+1}^{i}\frac{m}{L+m}
 \le 2\,2^{-r(i-j)}\frac{j+1}{L+j+1}.
\]
Keep the first ratio and bound later ones by one. Hence (1) implies $|c_j|I_j>\sum_{i>j}|c_i|I_i$. Since $a^L P(t)/h=\sum c_i I_i$, the proposed strict sign follows. The argument does not require a particular generator, a square factor or the individual coordinates used to construct the margin.

## Implementation, cost and abstention

[Configuration](integral_reader.py) keeps the centered reader's dispatch, all words, input checks and other decision paths. Only its fine sign calculation changes. Try the height once. If the ordinary rows agree there is no need for (1). When rows mix, [integrated.py](integrated.py) recombines their scales and evaluates (1) without division. For nonnegative integer terms, flooring after each division by $2^r$ in the reverse recurrence returns exactly the floor of the right hand side. The discarded fraction before a later division cannot cross an integer boundary after that division. An integer is greater than this floor iff it is greater than the exact sum. A conservative guard bounds each multiplication and addition before it executes. Any width refusal leaves the other independently valid rules available.

Under the base counting convention the new mixed test adds at most 13 gcd-scale products, six odd-row products, 13 constant products, 12 additions, 12 right shifts and 13 stored bytes. The per-term factor $2(j+1)$ and the left factor can be held as small control constants. Sign extraction, index arithmetic, comparisons, absolute value, shifts, storage access, provisioning and validation remain separate. Accumulators are consumed in reverse and temporaries reuse retired slots. All magnitude arithmetic is guarded at 2,559 bits, with one sign bit.

| Logical upper ledger | Bytes | Products | Add/sub |
|---|---:|---:|---:|
| Supplied budget | 49,495 | 5,158 | 4,522 |
| Centered | 40,963 | 4,474 | 4,509 |
| Mixed integral | 46,992 | 4,363 | 4,226 |

The small-route product total is $3286+1045+32=4363$. The addition total is $3471+662+12+12=4157$, including a duplicated local coefficient-norm check. The common wide path has 4,018 products and 4,226 additions. Take maxima separately. The 64 ordinary word divmods are separate. The 46,992-byte layout replaces the prior 42-byte order table with 6,058 map bytes and 13 scale bytes. Retaining that order table costs another 42 bytes. No CPython heap, throughput or hardware claim follows from these figures.

## Where the test helped and where it did not

* **Historical check.** Recomputed the centered forecasts on all 17,650 mixed historical requests, checking 1,129,600 words against stored hashes. The 16,871 decisions outside the changed branch used common code. The 779 changed-branch requests ran the actual alternative. Unanimity gave 376 signs and the integral criterion gave 403 more. Other rules already handled most of those 403. The net change versus unanimity plus the common rules was recovery of 12 exclusions, with no newly delivered vector. The result matches the centered baseline at 11,730 YES, 5,920 NO, zero HOLD. The ordered baseline digest is `6484586353a7353ae50c9cead279ddeb40d3d5b68d64b295bbc37fd256227dac`. These panels include development cases. See [history_kernel.json](history_kernel.json).
* **Pressure check.** [Design](PRESSURE.md) and [outcomes](pressure.json) preserve 120 legal stress requests. A single square recovered 11 of the 12 earlier losses on history. An explicit coordinate decomposition recovered all 12 there. Yet 59 pairs have identical margin polynomials and identical nearest proposals while an exact rotation hides that decomposition on one side. The packed coordinate split obtained 61/61 plain exclusions and 0/59 mixed exclusions. The capped split obtained 6 and 0. Single and square obtained 0 and 0. Centered and integral obtained all 120. All are strict exclusions. The separate general offline check left the sign open on all 120. We retained its initial failed test in `../earlier/`. Directed numerical bounds and an explicit polynomial decomposition independently settle them. No open verdict was silently converted to a pass.
* **Original edge check.** The integral reader preserved all 168 YES and the 168 reflected YES, 72 by unanimous signs per orientation. The other 96 passed by the coarse margin. No mixed vote was needed. See [kernel.json](kernel.json).
* **Separate polynomial controls.** [Independent construction](../kernel-review/README.md) tests 78 mixed inputs using partial fractions and a direct rational Taylor enclosure. Positive 62, negative 12, open 4, wrong 0. Another 954 row tests check comparisons and width refusals. These polynomial cases need not be physical banks.
* **New panel F.** All 256 verdicts equal the centered reader and each other Desktop control, 104 YES and 152 NO. The mixed test provided seven signs where independent geometric rules also worked. That is zero incremental decisions here. The remaining 249 used three unanimous signs or bypassed the sign code. See [the complete table](../panel/results/matrix.csv).

The method is useful as a complementary mathematical check. The experiments supply no reason to replace the centered implementation for accuracy alone. They do rule out treating the tested coordinate split as invariant under exact mixing. A complete fixed-budget decision for every allowed tick and bank is still open.
