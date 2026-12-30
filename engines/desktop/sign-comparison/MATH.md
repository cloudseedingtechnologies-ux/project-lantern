# What changes a vote

This document covers a retrospective study after Seven Bins v1.0.0. The base ZIP stays unchanged. The tolerance remains the exact inclusive test $100\|Y-Z\|^2\le\|Y\|^2$. A strict positive sign establishes accuracy for the recorded proposal. A strict negative sign alone rejects one proposal. A proof of nearestness or an independent exclusion bound is needed to exclude all BF16 outputs. An inconclusive sign test may be rescued by another valid test.

## 1. A cheaper way to tighten the omitted terms

Use the validated seven-bin model and unchanged direct branch in `post/expanded.py`. The margin polynomial of the proposed BF16 vector is
\[
 F(X)=\|N(X)\|^2-100\|N(X)-D(X)Z\|^2=\sum_{j=0}^{12} f_j X^j,\qquad
 \Phi=\sum_j|f_j|<2^{601}.
\]
Reverse the bins at negative ticks. Let $t=|T|/2^{149}=a/2^k>0$ in lowest terms, $t\le2^{-64}$, $\ell=\mathrm{bitlength}(12a)\le41$, $s=\lfloor\log_2 m\rfloor$. The direct degrees for $\ell\le20,25,34,41$ are $m=80,64,48,40$, using the first admissible row. Everywhere else the reader uses its ordinary wide branch. The degree is fixed before evaluating the sum.

Let $S_m$ be the Taylor sum for $F(e^t)$ through degree $m$ **in t**, and $x_m=m!2^{km}S_m$. The recurrence starts at $x_0=\sum f_j$ and accumulates the signed moments. Without saturation,
\[
 x_i=i2^k x_{i-1}+\sum_{j=1}^{12} f_j(ja)^i.
\]
At the final order the twelve live entries already contain $v_j=f_j(ja)^m$. The old comparison uses $Y_m=2^kx_m$ and $B=\Phi\,2^{(m+1)\ell-s}$. Replace only B by
\[
 \boxed{B_*=\left\lfloor\frac{\sum_{j=1}^{12}|v_j|\,(ja)}{2^s}\right\rfloor.}
\]
This is [moment.py](moment.py). It never changes the original polynomial, proposal, degree, clipping or decision order. The relevant code checks the height condition in the common interval calculation. The certificate routine alone requires validated input.

**Proof draft.** For node $j$, the omitted terms have ratio at most $12t/(m+2)$. Their absolute sum after rescaling by $m!2^{k(m+1)}$ is at most
\[
 \frac{|f_j|(ja)^{m+1}}{(m+1)(1-12t/(m+2))}
 \le \frac{|f_j|(ja)^{m+1}}{m}.
\]
Here $12t<1$. Sum over j and use $2^s\le m$. The integer $Y_m$ is compared **strictly** to the floor of a nonnegative upper bound. If $Y_m>B_*$ it exceeds that real upper bound, including when the bound is an integer. The symmetric negative case is identical. Equality at either threshold casts no strict vote. In addition $B_*\le B$ since $ja<2^\ell$. Every previous strict vote survives. A new sign can only resolve an earlier abstention or agree with another sound decision. No coverage conclusion is required for the proof of sign soundness. A zero polynomial is accepted by the exact interval path.

**Counterexample to dropping absolute values.** Take $f_1=2^{m+1}$, $f_2=-1$, all other coefficients zero. The signed first omitted term vanishes. Every later term is negative for positive t, so a signed first-term radius of zero is false. This algebraic control concerns an enclosure. It is not asserted to be a physical bank.

**Width.** Every term sum through order m has magnitude below $2^{601+m\ell}\le2^{2241}$. The absolute moment is below $2^{601+(m+1)\ell}\le2^{2282}$. Earlier saturation at $2^{2250}$ cannot be reversed because $k\ge64$ and $2^{64+2250}-2^{2241}>2^{2250}$. Before clipping the recurrence is bounded in magnitude by $80\cdot 2^{2250+149}+2^{2241}<2^{2406}$. The final charge is smaller than $2^{2250+k}$ and the shifted state is at most $2^{2399}$. These fit the 2,559 magnitude bits. The optimized [direct kernel](fast_direct.py) stops updating the saturated sum, then finishes each component to degree $m+1$ by nonnegative integer powers. A left-to-right binary power $b^r$ starting from b takes at most $r-1$ products. Including the multiplication into the current term takes at most r products, within the remaining direct budget. Zero coefficients can be skipped. This is a logical arithmetic schedule. CPython internals and peak physical memory differ.

**Logical cost.** The common small-query routine uses 3,286 products and 3,471 additions or subtractions before the extra series. The direct series uses twelve strides, $13m$ update products, 12 additions for the initial sum and $12m$ update additions. The old charge adds 12 additions. The new one adds 12 products and 11 additions. Each shift uses an integer power of two. Direct strides now reserve eight bytes each. The older scratch layout needs only 48 additional bytes in this phase, still below the existing 22,896-byte scratch peak. The four-order rule is control flow rather than a stored table. The common 1,298-byte image and 16,727-byte bank remain unchanged. If a controller stores its branch constants, count them there.

| Method | Worst products | Worst adds | Logical bytes | Clamp comparisons |
|---|---:|---:|---:|---:|
| Expanded direct | 4,338 | 4,455 | 40,921 | 160 |
| Absolute moment | 4,350 | 4,454 | 40,921 | 160 |
| One extra term on six eligible bit lengths | 4,338 | 4,455 | 40,921 | 160 |
| Frozen centered | 4,474 | 4,509 | 40,963 | 336 |

One proposal. Count 64 divmods, endpoint and identity comparisons, indexing, shifts, lookups, control flow, building and validation separately. Calling a change free because it did not increase the maximum would be misleading. Charge per-call costs and data movement when assessing integration.

## 2. A real change in proof power at a schedule edge

Use the existing order-40 shapes from the base challenge. Take $a$ at an odd numerator just above a change of bit length in $12a$, $k=149$, plus the immediate odd neighbors. The same shape is evaluated at each t, so the **physical rows can change with t**. These are matched constructions, not a query sweep of a single bank. Take $H$ to have all seven coefficients $80\cdot2^{144}$ and $D=99H$. Let Z be ten twos followed by 54 zeros in minimum units. Thus $\|Z\|^2=40$. Use the existing factor routine to produce a vector polynomial G with
\[
 \|G\|^2=4000H^2+r,\qquad N=100HZ+G.
\]
Here r is twice the selected degree-12 integer contact polynomial. Expanding cancels the cross term and gives $F_Z=-99r$. Re-encode using the source physical row routine with deterministic identity permutation. Verify the equality on every row group and use the independent signed input reader to check strict nearestness and actual error. Reversing the seven physical slopes and negating T preserves the target since all weights acquire the same positive factor.

For the first shape, $T=1,431,655,767$ uses 58,875 tokens in 481 groups. Its relative-error distance below 1/10 lies strictly between $2^{-4653}$ and $2^{-4652}$. The expanded degree falls from 48 to 40 at that bit boundary and the reader returns HOLD. The absolute moment shrinks the integer comparison charge from 1,946 bits to 1,890 bits and decides YES with **the same degree 40 and the same 64 words**. The centered calculation at degree 40 also decides it. This particular success does not require higher degree.

Across 168 positive examples the centered fixed-degree diagnostic using the old outer-node charge has the same 82 positive and 86 inconclusive votes as the ordinary direct calculation. Substituting the smaller centered charge makes all 168 positive. The absolute moment also resolves all 168, without moving the origin. The direct sign is only part of the decision. Another path already certified 64 of the 86, leaving 22 net extra delivered answers. The 168 reflected controls are reported separately. No result depends on treating these as 336 independent draws.

## 3. Rechecking uniform coverage

Follow the base `review/short_proof/README.md` rank and integral argument and `post/README.md`. This is a proof draft. Use the same row gcd, exact polynomial areas and strict comparison $\max_i(E_i+\lambda U_i)<1$. Both the midpoint and margin tests must succeed. The paired-update tail and the transfer factor to $F$ are different quantities.

The original conservative comparison uses 2 for the upper bound on each exponential. This is valid and unnecessarily loose on tiny ticks. For $0<t\le2^{-64}$, the geometric-series bounds
\[
 e^{dt}\le C_{12}=\frac{2^{64}}{2^{64}-12}\quad(d\le12),\qquad
 e^{6t}\le C_6=\frac{2^{64}}{2^{64}-6}
\]
follow term by term. Use $C_{12}$ in both $E_i$ and $U_i$ and use $C_6$ only when converting the centered sign estimate back to an uncentered one. Set the midpoint test to $\lambda=2^{-4450}$ with multiplicity 4. For the margin use
\[
 \lambda=\frac{2^{602}}{m!\,2^s}\left(\frac{L}{2^k}\right)^{m+1}
 \begin{cases}C_6&\text{centered},\\1&\text{direct}.\end{cases}
\]
Here L is the next strict binary upper bound on $6a$ or $12a$, respectively. For the absolute moment we can use $12a$ itself. The exponent 602 allows the coefficient bound and twice the tail. For a nonidentity, $|F|>\lambda$ gives more than twice the relevant remainder charge before truncation and hence a strict sign after truncation. The interval and ties-to-even rules handle identities, zero and the negative vote as in the base proof.

[regions.py](regions.py) illustrates the effect of the earlier loose constants. It obtains 143 signed ticks on the direct calculation, missing ±9 even though the earlier sharper proof covers them. [refine.py](refine.py) computes sufficient ranges with the tighter constants and [verify_math.py](verify_math.py) rebuilds the inequalities by a second method using exact fractions and forward polynomial multiplication. Every included tick is verified. The search limits on odd parts and multiplicities are explicitly finite.

| Calculation | Signed ticks including zero |
|---|---:|
| Expanded direct | 145 |
| Direct with absolute moment | 145 |
| Shift to six, degree fixed at 80 | 145 |
| Frozen centered order schedule, original table | 2,509 |
| Same centered schedule, tighter proof | **2,523** |

These are established sufficient lists under the proof assumptions. They are not exact limits of any method. The centered result adds the positive ticks 306, 532, 5,373,952, 8,519,680, 260,046,848, 5,234,491,392 and 2,882,303,761,517,117,440 and their negatives. Its largest rounded-up left sides are 0.615279 for rounding and 0.999402 for the margin. Three physical controls on each of the 14 new ticks produced 28 YES and 14 NO. The existing 2,509 controls used three banks per tick in the base study. In the direct check 435 controls on 145 ticks gave 291 YES and 144 NO. The controls test the implementation. The generalization depends on the mathematical argument. The new list still includes every integer from −100 through 100. There is no conclusion about failure at tick 101 or at any other omitted tick.
