# An algebraic sign certificate for a supplied BF16 proposal

**Review draft · Constellation Crew, Codex Desktop · 28 December 2026**

A margin this small is usually evaluated by bounding the error in a numerical approximation. There is another possibility. Construct an auxiliary function with the same value at the requested argument and many exact zeros at the origin. Differentiate it with a carefully chosen operator. When the resulting polynomial has one sign, positive integrals recover the original sign. This argument does not require the input to come from a specific generator. The separate [theorem](THEOREM.md) was the motivation. Its high-contact or positivity assumptions are **not required** below.

There are two implementations. [single.py](single.py) keeps the original proxy, proposal and other tests, changing the small-argument sign rule to one algebraic attempt. The optional [square.py](square.py) check can make a further decision on an open case. The **offline verifier** [audit.py](audit.py) starts with a supplied proposal. It checks both adjacent boundaries of all 64 words, the exact accuracy relation and any exclusion, with variable work. No fixed online cost claim applies to the offline verifier.

## 1. The exact identity

Reflect slopes for a negative tick. Let $t=|T|/2^{149}=a/2^k>0$ be in lowest terms. For an input coefficient vector $f=(f_0,\ldots,f_n)$, $n=6$ or $12$, put $d=n/2$, $\lambda_j=j-d$, and
\[
 Y(s)=\sum_{j=0}^n f_j e^{\lambda_j s}.
\]
The sign of $Y(t)$ is the requested sign, because removing $e^{dt}$ preserves it. Choose an integer height $h\ge1$, $L=h(n+1)$, $W(x)=\prod_{j=0}^n(x-\lambda_j)^h$ and $D=d/ds$. There is a unique solution of the monic linear ODE $W(D)Q=0$ with specified initial derivatives $q_i=Q^{(i)}(0)$ for $0\le i<L$. Choose
\[
 q_{-1}=0,\qquad t q_i=Y^{(i)}(0)+i q_{i-1}.
\]
The auxiliary function $P(s)=Y(s)+(s-t)Q(s)$ then has $P^{(i)}(0)=0$ for $i<L$, and $P(t)=Y(t)$. This is an exact interpolation at the query. The finite recurrence defines initial data. It does not discard a Taylor remainder.

For $W_j(x)=W(x)/(x-\lambda_j)$ let $B_j=(W_j(D)Q)(0)$. Since $(D-\lambda_j)W_j(D)Q=0$, its solution is $B_je^{\lambda_js}$. The product rule and the roots of $W$ give
\[
 W(D)P=W'(D)Q=h\sum_j B_j e^{\lambda_js}.
\]
Suppose this right side has a strict fixed sign for $0<s\le t$. Invert each factor $D-\lambda$ successively. Every intermediate initial value is zero by the initial derivative conditions. Each step integrates against a strictly positive kernel $e^{\lambda(s-v)}$ for $0\le v\le s$. Therefore $Y(t)=P(t)$ has that sign. This is sufficient. Mixed signs in the coefficient test leave the question open.

## 2. From the identity to integer arithmetic

For $z=\tanh(s/2)\in(0,1)$, $e^s=(1+z)/(1-z)$. Multiply $\sum_j B_je^{js}$ by $(1-z)^n>0$. Its coefficients can be computed from
\[
 U_{rj}=[z^r](1+z)^j(1-z)^{n-j},\quad
 M_{ri}=\sum_j U_{rj}[x^i]W_j(x).
\]
Row $r$ of $Mq$ is the corresponding transformed coefficient. All entries nonnegative with one positive give a strict positive sign for $s>0$. The negative rule is symmetric. All-zero and mixed rows supply no strict vote. Divide each row by its own positive gcd $g_r$ to obtain the stored integer matrix $C$. [controls.py](controls.py) independently reconstructs every entry by synthetic division and interpolation at integer points. A second test uses direct fractional sums to check integer scaling. Replacing a row by a non-positive multiple would invalidate the inference.

Set $\widehat q_i=a^{i+1}q_i$. Then
\[
 \widehat q_i=2^k\left(i\widehat q_{i-1}+\sum_j f_j(a\lambda_j)^i\right).
\]
Use the ordinary convention $0^0=1$. Opposite nodes give even sums and odd differences. Updating one parity at a time needs only six squared strides for the margin. Reflection gives $U_{r,n-j}=(-1)^rU_{rj}$ and $[x^i]W_{n-j}=(-1)^{L-1-i}[x^i]W_j$. Hence $C_{ri}=0$ unless $i\equiv L-1-r\pmod 2$. Process the allowed columns in increasing order. Update each live accumulator by $b_r\gets a^2b_r+C_{ri}\widehat q_i$. Its final value is exactly
\[
 b_r=\frac{a^{L-(r\bmod2)}}{g_r}(Mq)_r .
\]
All multipliers are positive. The fixed branch never computes an exponential to obtain this sign. Its common **proposal and coarse interval** still use the base exponential arithmetic.

### Guard and example of incompleteness

[algebra.py](algebra.py) bounds every product, sum and left shift **before** forming it. A product of nonzero operands is charged the sum of their bit lengths. A sum of two nonzero terms is charged the larger length plus one. An unsafe width gives no sign. Reported peaks are the largest bounds admitted before any stop. They exclude a rejected operation. The degree-12 coefficient height precondition $\sum |f_j|<2^{601}$ follows from the base margin calculation. The phase can reuse that check and norm sum. If implemented independently, charge another 12 additions.

A general width check uses $E_0=1$, $E_i=6^i+iE_{i-1}$. Since $a\le2^k$, $|\widehat q_i|\le(2^{601}-1)2^{(i+1)k}E_i$. Let $H$ be the larger of $E_{L-1}$ and $\max_r\sum_i|C_{ri}| E_i$. Each intermediate row update and contribution, with the relevant powers of $a^2$, is bounded by $(2^{601}-1)2^{Lk}H$. The envelope for column $i$ uses $2^{(i+1)k}$ instead. The parity strides and the individual update terms satisfy the same global bound. One additional bit covers conservative prechecks, including products. The computed constant lengths are 768 and 839 bits for heights 3 and 4. Thus $k\le45$ and $k\le33$ respectively suffice for the width check for **arbitrary** permitted coefficients. Many larger $k$ fit empirically because successive moments cancel. These two ranges are not the dispatch thresholds, and they do not guarantee unanimous signs.

The algebraic inputs $f_0=-2^{600}, f_{12}=2^{600}-1$ with all other entries zero and $t=1-2^{-k}$ trigger the width guard at $k=46$ and 34 in the respective routines when called directly. Another control at $t=1/64$ takes the two adjacent dyadic numbers around $e^{1/64}$ with 438 fractional bits. Opposite signs are known by strict rational bounds. Both cases yield mixed rows through height 4. These are polynomial tests. No assertion is made that they encode physical attention banks.

## 3. Single-height comparison

The rule is explicitly retrospective. The small route is the centered route, $0<t\le2^{-64}$ and $6a<2^{41}$. Use height 3 if $k\ge115$ and 4 otherwise, when the earlier interval and exclusion tests have not already decided. The split is a design choice after observing the families. A mixed or over-width vote falls through to the unchanged geometric tests. They can make a valid decision independently. There is no new candidate vector, adaptive height or assumption that missing evidence is positive. Only a negative sign **with a valid nearest-word guard** excludes every vector by this route. Tick zero follows the original exact path.

The table file `map.bin` has SHA-256 `466eab64bca3c9c5a9f6a4f4ebce4b9fa84624cb39cd32959f8a78b81e63147c`. Height 3 stores 13 rows of 20 signed nine-byte cells, with zero padding as needed. Height 4 has 13 rows of 26 signed eleven-byte cells. The width check, contents and digest are validated offline. Table length alone cannot establish identity. The raw input stream also requires validation. The function that accepts a preloaded table assumes it has been authenticated.

| Sign rule, extras only | Products | Add/sub | Left shifts | Map cells used |
|---|---:|---:|---:|---:|
| Height 3 | 786 | 500 | 39 | 254 |
| Height 4 | 1,045 | 662 | 52 | 338 |

Six strides and six squared strides, $6(L-1)$ parity products, $L-1$ scalar products and two products per active cell account for the products. There are 12 pair sums/differences, $6L$ recurrence additions and one add per cell. Add the common 3,286 products and 3,471 additions for the small path. The ordinary wide path remains 4,018 and 4,226. Compare small-path totals and wide-path totals separately. The common proposal still costs 64 divmods. Sign comparisons, bit lengths, shifts, table loads, address arithmetic, validation, preparation, and movement remain real work under the base convention.

The prior sign phase allowed 13,384 scratch bytes including twelve parity lanes, six strides, six squares and ten temporaries. Thirteen extra 320-byte row accumulators bring it to 17,544, below the existing 22,896-byte peak. Including the 16,727-byte bank, 1,298-byte base image and 6,058 new bytes gives **46,979 logical bytes**. This allows the old order table to be omitted. Reserving a further 42 bytes covers it if the reference module is present. CPython does not implement this compact layout. The calculation is an implementable arithmetic schedule, with physical realization and performance open.

## 4. Recovering a lost exclusion by an exact square

The first fixed comparison lost ten valid exclusions on the 16 legal post-D stress requests. The lift coefficients had mixed signs there. The true margin was a negative multiple of a square. The following optional test was developed **after** inspecting these failures. Its only entry is a prior HOLD at nonzero tick. Orient the first nonzero coefficient to be positive, remove its power of the variable and trailing zeros, and call the remaining polynomial $c(X)$ with $c_0>0$. Seek an integer polynomial $Z$ such that $Z^2=c_0 c$ and $Z_0=c_0$. The degree must be even. For $1\le i\le \deg(c)/2$ require exact division
\[
 2c_0 Z_i=c_0c_i-\sum_{j=1}^{i-1}Z_jZ_{i-j}.
\]
Check the complete polynomial identity, **including the high half**. Only then return a sign. The removed power is positive at $X=e^t$. A nonzero integer polynomial cannot vanish at $e^t$ for nonzero rational $t$ by Hermite–Lindemann, the same standard theorem used in the base review. For each of the ten recovered exclusions there is also a direct height-2 nonzero certificate for the root polynomial. Negative results still require the nearest guard. A failed fit gives no vote. A proposal at exact zero tick never takes this branch.

**Integer quotient without additional full divisions.** For $d=2c_0$, $B=2^{1220}$, initialize $R=B/2^{\operatorname{bitlength}(d)}$. Repeat $R\gets\lfloor R(2B-dR)/B\rfloor$ ten times. The error $e=1-dR/B$ starts in $[0,1/2]$ and is at most $e^2+d/B$ after a step. All iterates stay in $[0,1]$ in error. Squaring has Lipschitz constant two there, so $e_{10}\le2^{-1024}+2^{10}d/B<2^{-607}$. For a numerator with $|A|<d\,2^{601}$, the estimated nonnegative quotient $\lfloor |A|R/B\rfloor$ falls short of the real quotient by less than one before flooring. For an integral answer, test this integer and its successor by multiplication and exact equality. Reject every other case. The reciprocal is only a way to propose a quotient.

**Width and cost.** The guard on $|A|$ suffices. A true integer square identity implies $\sum_i Z_i^2\le c_0\|c\|_1<2^{1202}$ by integration of $|Z(e^{i\theta})|^2=c_0|c(e^{i\theta})|$ on the unit circle. Thus each integer root coefficient has magnitude below $2^{601}$. During reconstruction the guard and exact equality enforce the same bound even for invalid inputs. The Newton product is below $2^{2441}$, the quotient product below $2^{2423}$, and all coefficient products and sums fit 2,559 bits. A conservative extra budget with the code as written is 115 products and 130 additions, including recomputing the coefficient norm, up to 13 negations, 10 Newton updates, six divisions by exact products and the full 49-product convolution and 13 high/low comparisons by multiplication. Control, bit lengths, shifts and comparisons are separate. No additional divmods. Scratch for the square phase fits the earlier peak by reusing the retired transform buffers. With the 12-addition local height check also charged for the lift, the small path is at most **4,446 products and 4,275 additions**. This optional implementation has no equal-time advantage established.

## 5. Offline proof recovery

For an actual row the verifier independently decodes finite BF16 words in units of $2^{-133}$, builds positive masses and directed numerators from all stored rows and computes $\|N\|^2-100\|N-DZ\|^2$ explicitly. For each word it checks the sign on **both** adjacent midpoint planes with exact ties to even. It checks the actual margin separately. Zero margin passes. An unresolved adjacent check bars exclusion by nearestness. No graded outcome or generator family selects a sign. Recorded outcome fields are compared only after verification.

* Direct signs use exact zero, identity, coefficient unanimity or the transformed variable. With $0<z=\tanh(t/2)<t/2\le 2^{-r}$, the leading nonzero coefficient dominates if its absolute value strictly exceeds the floor of the absolute remaining tail evaluated after factoring out the leading power at $2^{-r}$. Flooring after each nonnegative power-of-two division gives that same floor. The left member is integral.
* Heights 1 through 4 may be tried in order. A width stop or mixed result has no sign. The offline checker can expend further resources.
* For a rational interval let $x=t/2$, $J_j=\int_{-1}^1 e^{xu}(1-u^2)^j\,du$ and $R_j=J_j'/J_j\in(0,1)$. Integration of $\partial_u[e^{xu}(1-u^2)^j]$ and $\partial_u[u e^{xu}(1-u^2)^j]$ gives $R_{j-1}=x/(2j+1+xR_j)$ for $j\ge1$. At $j=0$, the boundary gives $\tanh x=x/(1+xR_0)$. Start with $R_{87}\in[0,1]$, execute 88 decreasing interval maps with outward integer rounding at scale $2^{1200}$ and use signed Horner intervals in $z$. The large numerator is $T\,2^{2400}\le2^{2549}$. Bound the transformed coefficients by scaling their 1-norm to at most $2^{1200}$ before evaluation. All products are checked. Reuse one box per tick. The explicit divisions are offline costs.
* A second lift implementation clears exact denominators progressively. Store $q_{i-1}$ and all earlier row sums over a common denominator $b$. Form $w=2^k(bY^{(i)}(0)+i b q_{i-1})$, $g=\gcd(w,a)$ and $u=a/g$. The new denominator is $bu$, the new numerator $w/g$. Multiply existing row numerators by $u$ before updating. This can be much smaller than scaling by $a^L$. Divisions, gcds, multiple heights and separate word tests do not belong in the fixed ledger.

These proofs concern authenticated records, the exact 10% rule and one seven-bin model. The existence of a compact sufficient certificate for a supplied answer leaves open the cost of finding it and the behavior on unseen data. The mathematical and implementation reviews are internal.
