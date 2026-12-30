# Direction records and the second negative correction

**Conditional result.** For any screened suffix entry, the modular lift is unique at both tiers. Exact projected proportionality to a nonzero integer vector of height at most 127 guarantees a successful direction representation if corrections include $-2,-1,0,1$ and the pivot is made canonical after direction recovery. The narrower correction range $-1,0,1$ fails even on legal proportional streams where the two earlier boxes leave feasibility undecided.

For an admitted record whose online assessment completes, these absolute gaps from the optimum relative error threshold suffice. Equality at a listed gap is covered.

| Extra bits $n$ | $F$ | Low bits $b$ | Any admitted record | Exact projected proportionality |
|---:|---:|---:|---:|---:|
| 16 | 172 | 128 | $2^{-162}$ | $2^{-163}$ |
| 32 | 192 | 176 | $2^{-182}$ | $2^{-183}$ |

These results assume the stipulated arithmetic, the exact projected zero mask, a correct record for the particular query, and full completion of the specified inclusive gate and strict exclusion. Routing, metering and implementation compliance require separate checks. The independent controls use newly constructed inputs. I did not inspect candidate code or challenge material.

## Two centers and the screen

Set $Q=2^{344}$, $C=2^{126}$. Let $D,N$ be the exact physical mass and signed numerators scaled by $Q$, with $U=CN/D$ in units of the least positive BF16 subnormal $2^{-133}$. Let $D_0,N_0$ be Quartz centers, $T,V$ direct centers. The original error bounds per field are

$$
 E_D=56\cdot2048\cdot 2^{110}+1,\quad E_N=56\cdot262144\cdot 2^{110}+1,
 \qquad E_T=2^{22},\quad E_V=2^{29}.
$$

The [Band note](../band_math/NOTE.md) and [Ridge proof](../ridge_math/REVIEW.md) give these hypotheses. In brief, the two axis exponentials sum to less than 56 under the query bound. Each downward Q234 floor loses less than one unit before multiplication, followed by one final floor to Q344. For a direct weight every product amplifying a lost unit is below 55, with at most 11 selected bits and one negative initializer. The direct bound $55(2\cdot11+1)<2048$ per row suffices. Thus $D\ge2048Q/55$ and $T-E_T>2^{349}$. Direct weights are positive and $|V_i|\le128T$.

With $t=\operatorname{bitlength}(D_0)-40$, $p=\max(0,\operatorname{bitlength}(\max|N_0|)-39)$, the screen gives $310\le t\le321$, $183\le p\le201$, $-127\le p-t\le-120$. Put

$$
 \mu=2^{p-n},\quad \lambda=2^{t-n},\quad
 M_i=\lfloor N_{0,i}/\mu\rfloor,\quad m=\lfloor D_0/\lambda\rfloor.
$$

Then $m\ge2^{39+n}$ and $2^{38+n}-1\le\max |M_i|\le 2^{39+n}\le m$. Negative endpoints require signed floor arithmetic. Define $v=(E_N+E_V)/\mu$ and $w=(E_D+E_T)/\lambda$. Both are below $2^{-16}$. In particular each $N_i/\mu-M_i$ has absolute value below $1+v$. The screen excludes an all-zero exact numerator because $2^{38+p}>E_N$.

## Recovery of a direction and corrections

Suppose that at every projected integer tick the four signed sums are proportional to the same primitive integer vector $d$, with height $H=\max |d_i|\le127$. Let $s$ be the first maximum absolute index, and orient $d$ so $d_s=H$. Then both $N$ and $V$ are proportional to $d$, including when some projections cancel internally. Conversely $N$ proportional to a fixed integer $d$ implies this projected condition. Each cross difference is a Laurent polynomial at $e^{1/512}$, which is transcendental. Row-by-row proportionality is unnecessary.

Pick any $k$ maximizing $|M_k|$. Then $|d_k|=H$. Otherwise the true scaled magnitude gap between $s$ and $k$ is at least $(2^{38+n}-3)/127$, far above the two approximation errors. For every $i$,

$$
 |M_i-(d_i/d_k)M_k|<2(1+v)<3.
$$

Hence at trial height $h=H$, nearest-integer rounding of $hM_i/M_k$ recovers $\operatorname{sign}(d_k)d_i$ with error before rounding below $381/|M_k|<1/2$. Recompute the first maximum absolute index from these integers and normalize the sign **before** forming corrections, the pivot ratio or its prediction. The first maximum of the rounded words can be a different index. Check every proposed direction for range, canonical sign and exact recovery. A failed attempt at a smaller height cannot rule out later heights.

Write $\alpha=d_i/d_s$ and $u=N_{0,s}/\mu-M_s\in[0,1)$. Exact proportionality gives

$$
 N_{0,i}/\mu=\alpha M_s+\alpha u+e_i,\qquad
 |e_i|\le(1+|\alpha|) E_N/\mu<1/127.
$$

The correction is $\delta_i=M_i-\lfloor\alpha M_s\rfloor$. If $|\alpha|<1$, then $|\alpha|\le1-1/127$, so $|\alpha u+e_i|<1$ and $|\delta_i|\le1$. At $\alpha=1$ the pivot term is an integer and $-1<u+e_i<2$. At $\alpha=-1$ the corresponding bound is $-2<-u+e_i<1$, allowing **$-2$**. In particular a masked zero may still have $M_i=-1$. Restore the original fields before applying a zero shortcut.

Any earlier successful correction fit must also use a proportional direction. For a candidate $a$ with canonical pivot $j$, a fit gives $|a_j M_i-a_i M_j|\le381$ and $|M_j|\ge2^{38+n}-4$. The true direction gives $|d_j M_i-d_i M_j|<255$. Elimination yields

$$
 |(d_j a_i-a_j d_i)M_j|\le127(255+381)<|M_j|.
$$

All integer cross differences vanish. A fitted multiple of the primitive direction works as well, subject to the height cap.

Four direction bytes, four two-bit corrections, the signed pivot and the low ratio bits exactly replace the four signed refined fields. Indeed $32+8+(40+n)+b=4(40+n)$. The pivot correction is always zero. The field count alone does not establish a collision-free mode marker against arbitrary old entries. Record identification and preserving the ordinary reader's original responses require separate care.

## Ratio enclosure and unique modular lift

Write $S=2^{126+F}$, $A=\lfloor S V_s/(d_s T)\rfloor$. For each of the four direct corners $(V_i+\epsilon,T+\tau)$ using $\epsilon=\pm E_V$, $\tau=\pm E_T$,

$$
 \left|\frac{S(V_i+\epsilon)}{T+\tau}-\frac{S V_i}{T}\right|
 \le \frac{S(E_V+128E_T)}{T-E_T}<2^{F-193}.
$$

This last number is $2^{-21}$ or $1/2$. Under projected proportionality $S V_i/T=d_i S V_s/(d_s T)$, so the total discrepancy from $A d_i$ is below $127+1/2$. This includes zero coordinates and negative pivot values. More generally the four-corner test guarantees enclosure for any admitted candidate because $T-E_T>0$ and the cross-multiplied inequalities are affine. A sufficient additional tolerance for imperfect proportionality is

$$
 \frac{S}{T}|V_i-(d_i/d_s)V_s|\le128-|d_i|-2^{F-193}.
$$

The lift requires **no proportionality**. Write $V_s/\mu=M_s+\xi$ and $T/\lambda=m+\zeta$, with $|\xi|<1+v$, $|\zeta|<1+w$ and $\zeta\ge-w$. The difference between the unfloored pivot and its unfloored predictor satisfies

$$
 \left|\frac{S V_s}{d_s T}-\frac{S 2^{p-t}M_s}{d_s m}\right|
 \le 2^{F+6}\frac{2+v+w}{2^{39+n}-w}
 <3\cdot 2^{F-33-n}.
$$

The right side is an integer. Taking both floors leaves a discrepancy at most this integer, respectively $3\cdot 2^{123}$ and $3\cdot 2^{127}$. Both are strictly below the corresponding half-moduli $2^{127}$ and $2^{175}$. Thus the residue has a unique nearest lift to the integer predictor, including negative inputs. Use Euclidean low bits, a signed predictor and full-width intermediate products. Signed floor and truncation toward zero differ for negative operands.

## Completed assessments

At a genuine undecided HOLD the new box uses fixed mass $2^{133+F}$ and numerators $128(A d_i\pm128)$, or a zero interval on an exact mask. In least units the midpoint is $x_i=A d_i/2^F$ on live coordinates and zero otherwise. The coordinate radii are $\rho_i=128/2^F$ or zero. Write $E=256/2^F$, $c=\|x-U\|_2\le E$ and $L=\|U\|_2>0$. Let $\eta$ be the best relative error attainable by any admissible BF16 vector, and let $z$ be nearest to $x$ in least units. The norm of its midpoint residual differs from $\eta L$ by at most $c$, by the triangle inequality for distance to the finite output set.

At every corner the residual is at most $\eta L+c+E$, and the target norm is at least $L-c-E$. The original gate uses the inclusive squared inequality. Separate convexity of $100\|u-z\|^2-\|u\|^2$ extends the gate over the box. In the exclusion test the mass is fixed, so the relative mass penalty and its ceiling vanish. The lower residual norm is

$$
 \left\| (|x_i-z_i|-\rho_i)_+ \right\|_2\ge\eta L-c-E,
$$

against upper norm at most $L+c+E$. Every other word vector has componentwise midpoint distances at least as large as those of $z$. Thus the lower bound applies to the entire output set. It follows that

$$
 (0.1-\eta)L\ge1.1(c+E)\ \Longrightarrow\ \mathrm{YES},
 \qquad
 (\eta-0.1)L>1.1(c+E)\ \Longrightarrow\ \mathrm{IMPOSSIBLE}.
$$

If $L<1/4$, each endpoint has magnitude at most $L+2E<1/2$. Zero is nearest and the exact nonzero witness justifies tiny exclusion. Otherwise $2.2E/(1/4)<1/9-1/10$ handles every $\eta>1/9$. For the remaining band a nonzero optimizer has norm at least one, so $L\ge1/(1+\eta)\ge9/10$. Then $1.1(c+E)/L\le(22/9)E<2^{10-F}$.

For exact proportionality put $r=\|U\|_\infty$. A nonzero optimizer has an entry of magnitude at least one, whence $1\le r+\eta L\le(1+2\eta)r$ and $r\ge9/11$. The vectors $U,x$ are proportional to $d$ with exact masked coordinates zero. Therefore

$$
 \frac{c}{L}=\frac{|x_s-U_s|}{r}
 \le\frac{d_s+2^{F-193}}{2^F r},\qquad
 2^F\frac{1.1(c+E)}{L}\le1.1\left(127.5\cdot\frac{11}{9}+256\cdot\frac{10}{9}\right)<512.
$$

This proves the tighter sufficient gap $2^{9-F}$. Both gaps concern feasibility. They say nothing about which of several admissible word vectors will be delivered. Preserve both earlier decisions and their actual words under the stipulated priority rule. A signed zero carries no norm error but can change a word comparison.

### Equality at the threshold

The inclusive test is the correct contract. In fact a legal nonzero target cannot have **optimal** error exactly $1/10$. Normal nearest rounding contributes relative error at most $1/256$ and four subnormal half-steps contribute at most one in least-unit norm. Thus $\eta\le1/256+1/L$. Equality to $1/10$ would force $L<11$ and an optimal word vector $z$ of norm below 13. Every BF16 value is an integer in least units. Remove the common $Q$ and form the Laurent polynomials in $X=e^{1/512}$ for the mass and signed sums. The integer identity

$$
 100\sum_i (C N_i-D z_i)^2=\sum_i(C N_i)^2
$$

would have to hold identically by transcendence. At $X=1$, the target in least units is $2^{115}\sum_{\rm rows}v$. Its norm must be at most $\|z\|/0.9<15$, forcing this whole vector to vanish. The identity then forces $z=0$, incompatible with relative error $1/10$ on a nonzero target. This argument supplies no useful uniform distance from equality, and it does not justify changing the sign of any gate inequality.

## Independent controls

[check.py](check.py) constructs two physical streams at $q=(1,15)$ through the function `rows(kind)`, with `kind` equal to `"below"` or `"above"`. Every returned row is $(x,y,v_0,v_1,v_2,v_3)$. For each of eight signed offsets it expands a thirteenth difference in the first two lanes at keys $(a+j,0)$, splitting coefficients into ticks of magnitude at most 128. The 592 signal rows use opposite values. Another 512 rows at $(111,-85)$ contribute $-128$ to lane one, and 512 at $(126,-86)$ contribute $+128$ to that lane. Both project to $-1164$. The remaining 432 rows carry only mass. Only the last 32 mass positions can differ. Their exact projected direction is $(1,-1,0,0)$.

The signal offsets were selected by matching modular sums of integer axis weights close to an upper bin boundary. The two physical keys at tick $-1164$ have different downward product errors. The final 32 mass ticks were selected by combining small sums close to the required mass. These are intentionally constructed controls. The constants fully specify them and independent replay requires no search.

Both have $p=189$, $t=314$. Their Quartz centers obey

$$
 N_{0,0}\equiv-65307\cdot 2^{110}\pmod {2^{174}},\qquad
 -84000\cdot 2^{110}<N_{0,0}+N_{0,1}<-83000\cdot 2^{110}.
$$

For either suffix tier this gives $M_0=K-1$ and $M_1=-K-1$ for some integer $K$. The maximum rounded magnitude is at index one, the canonical pivot is index zero, and the correction for index one equals $-2$. The two physical inputs agree in their ordinary and both refined query fields, including the mask, before direction coding. At every tier each independent-coordinate box contains the fixed direct numerators and both integer masses $\lfloor11CV_0/10\rfloor\pm1$. Their optimal errors are on opposite sides of $1/10$. The direction residues differ at both tiers.

| Input | Approximate $\eta-0.1$ | Independent fixed-mass gate at both tiers |
|---|---:|---|
| below | $-3.94958523635907\cdot10^{-27}$ | YES |
| above | $+1.97979988722542\cdot10^{-27}$ | IMPOSSIBLE |

The checker verifies the signs by directed bounds on $D/(C N_{\rm first})-11/10$, where $N_{\rm first}$ is the true first numerator. It uses 460 fractional bits, degree-160 Horner on positive arguments, $2\cdot4^{161}/161!<2^{-460}$ for the tail, and directed reciprocals. Both endpoints force each required Q234 or Q344 public floor. Exact rational endpoints are in [results.json](results.json). The checks concern a single query, with no claim of matching full packets, actual selection, measured gains or blind validation.

A third stream has $p=193$, $t=316$ and projected direction $(31,-30,1,0)$. A negative thirteenth difference supplies the signal. Two extra rows at tick $-1164$ cancel in the fourth projected lane while leaving a negative Quartz residue. At both tiers the first successful height is 31, the lifted $A$ is negative, and the exact zero has $M_3=-1$. This exercises the order of mask application.

A separate legal screened example has no correction fit. Put a fourfold thirteenth difference in lane zero at ticks $0,\ldots,13$, and a translated copy in lane one at ticks $1,\ldots,14$. Use $y=0$ and zero padding. The true ratio is $e^{1/512}$. At both tiers write the rounded vector as $(a,b,0,0)$. The checker proves $b>a+3>6$ and $127(a-3)>126b$. A successful pivot must therefore be lane one. A ratio of one cannot recover $a$, and the next smaller allowed ratio is at most $126/127$, again too far away. The old representation remains necessary for this entry.

### Replay

Both runs used local Linux CPU 4, CPython 3.12.14, standard library only. The [optimized receipt](optimized.json) matches the normal run on all 1,084 checks, differing only in the optimization flag. Run in this directory.

~~~sh
taskset -c 4 nice -n 19 python3 -IBS check.py | cmp - results.json
taskset -c 4 nice -n 19 python3 -IBS -O check.py | cmp - optimized.json
sha256sum -c SHA256SUMS
~~~
