# Wider corrections and determinant bounds

**Conditional arithmetic result.** The proposed lift, cell allowance and determinant endpoints hold at both tiers. The sign comparison is correct for a verified nearest BF16 vector parallel to the stored direction. Completion, selection, packing and metering are outside this proof.

| Extra bits $n$ | Correction bits | $F$ | Low bits $b$ | Error in a coordinate, least units | Sufficient absolute gap from $0.1$ |
|---:|---:|---:|---:|---:|---:|
| 16 | 24 | 106 | 64 | $<2^{-25}$ | $2^{-78}$ |
| 32 | 16 | 136 | 136 | $<2^{-49}$ | $2^{-118}$ |

The gaps assume a successful nearest-cell and parallelism check and full evaluation of both tests. They include equality at the listed gap.

## Screen and lift

Use [the original two-center assumptions](REVIEW.md). Let $w=39+n$, $c=p-t+125\in[-2,5]$, $u=w-1-c$, $S=2^{1+c}$, $B=2^F$. Set $\tau=2^\ell$ for $\ell=23,15$ respectively. With $v=2^{-16}$ the Quartz bounds imply
$$
 2^w\le m<2^{w+1},\quad 2^{w-1}-1\le\max|M_i|\le2^w,\qquad
 U=S(M+\xi)/(m+\zeta),\quad -v<\xi_i,\zeta<1+v.
$$
Thus $L=\|U\|>1/9$, $\|U\|_\infty<65$. Let $d$ be a nonzero integer vector with first maximum magnitude at $s$, $0<d_s\le127$. Write $r=\|d\|^2$, $\alpha=(d\cdot U)/r$, $R=\|U-\alpha d\|^2$. For $Y=2^{126}V/T$ and $\beta=(d\cdot Y)/r$ the direct bound gives $|\beta-\alpha|\le\|Y-U\|_\infty<2^{-193}$ since $\|d\|_1\le r$.

For $\pi=S(d\cdot M)/(r m)$, the same coefficient bound gives
$$
 |\alpha-\pi|\le \|U-SM/m\|_\infty
 \le (2+2v)2^{-u}/(1-v/2^w).
$$
Hence $A=\lfloor B\beta\rfloor$ differs from $\lfloor B\pi\rfloor$ by at most $3\cdot2^{F-u}$, below the half-moduli since $F-u\le57,71$ respectively. Signed floor, Euclidean low bits and nearest lifting recover $A$ uniquely, with $|A-B\alpha|<2$.

## From corrections to nearest cells

Suppose the three nonpivot corrections satisfy $-\tau\le\delta_i<\tau$ and $M_i=\lfloor d_iM_s/d_s\rfloor+\delta_i$. Put $q=M-d M_s/d_s$. Then $q_s=0$, $|q_i|<\tau+1$. The pivot of $U-d U_s/d_s$ vanishes, so
$$
 \sqrt R\le\|U-d U_s/d_s\|<\sqrt3(\tau+4)2^{-u}/(1-v/2^w).
$$
Adding $254/B$ still leaves the bound below $2\tau 2^{-u}$, giving the coordinate errors in the table. Verify $|k_i|\le127$, $|A d_i-B k_i|\le B/2-B2^{-20}$ and $d_s k_i=d_i k_s$ for every integer coordinate. Then $k$ is nearest in least units and parallel to $d$. A signed-zero word convention is separate. If the guard fails, this proof supplies no decision.

## Endpoints and signs

For $i<j$ set $w_{ij}=d_i M_j-d_j M_i$, $e_{ij}=2(|d_i|+|d_j|)$ and
$$
 W_+=\sum_{i<j}(|w_{ij}|+e_{ij})^2,\qquad
 W_-=\sum_{i<j}(|w_{ij}|-e_{ij})_+^2 .
$$
Lagrange's identity gives $Z=rR=\sum_{i<j}(d_i U_j-d_j U_i)^2$. The corresponding true determinant equals $S(w_{ij}+d_i\xi_j-d_j\xi_i)/(m+\zeta)$. The additive error inside the parentheses has magnitude at most $e_{ij}$. Consequently
$$
 S^2 W_-/(m+2)^2\le Z\le S^2 W_+/(m-2)^2 .
$$

Put $G=100\|U-k\|^2-L^2$. For parallel $k$,
$$
 99r d_s^2 G=r^2(99\alpha d_s-100k_s)^2+9801d_s^2 Z-100r^2 k_s^2.
$$
Over $a\in[A-2,A+2]$, take the maximum or minimum $P_\pm$ of $|99d_s a-100 B k_s|$. Include zero for the minimum when the affine expression crosses zero. With $D_\pm=m\mp2$, compare
$$
 r^2P_\pm^2 D_\pm^2+9801d_s^2 W_\pm\,2^{2(F+c+1)}
 \quad\text{against}\quad 100r^2 k_s^2 B^2 D_\pm^2 .
$$
The upper comparison certifies YES at $\le$, the lower certifies IMPOSSIBLE at $>$. This clearing keeps the shift integral even at $c=-2$.

## Widths

Raw determinants have magnitude below $2^{w+8}$, so signed 64 or 80 bits suffice before cancellation. The predictor numerator needs at most $w+9+F+6=176,222$ magnitude bits after shifting. The denominator needs $w+17=72,88$.

View the six pair components as a vector. Since $d\wedge M=d\wedge q$,
$$
 \|d\wedge M\|\le\sqrt{3r}(\tau+1),\qquad
 \|e\|\le2\sqrt{6r},\qquad
 W_+\le(\|d\wedge M\|+\|e\|)^2<3r(\tau+4)^2<2^{2\ell+18}.
$$
The **unsigned** 64 or 48 bits can matter. Take $d=(127,127,126,127)$ and $M=h d+(0,-\tau,\tau-1,-\tau)$ with $h=\lceil(2^{w-1}+2\tau)/127\rceil$. The upper sums are 12,413,404,506,431,316,859 and 189,437,606,454,139 respectively. These are field examples with no claim of physical stream realizability.

Here $r^2<2^{32}$, $D_\pm<2^{w+2}$, and $|d_s a|<67B$ by the coordinate bound. Hence $P_\pm<2^{F+15}$. The two left terms are below $2^{2F+2w+66}$ and $2^{2F+2\ell+58}$ respectively. The right side is below $2^{2F+2w+57}$. Both sides fit 389 or 481 magnitude bits.

## Separation

Write $a_0=\|d\wedge M\|/\sqrt r\le a_*=(7/4)(\tau+1)$, $b_\pm=\sqrt{W_\pm/r}$ and $b_0=\|d\wedge(M+\xi)\|/\sqrt r$. The reverse triangle inequality gives $|b_\pm-a_0|\le\|e\|/\sqrt r<5$ and $|b_0-a_0|\le\|\xi\|<2.001$. Also $|((m+\zeta)/D_\pm)^2-1|<9/m$. The factor $S^2$ cancels against $L^2$. For $R_\pm=S^2 b_\pm^2/D_\pm^2$,
$$
 \frac{|R_\pm-R|}{L^2}
 \le\frac{7.001(2a_*+7.001)+9(a_*+5)^2/2^w}{(2^{w-1}-3)^2}
 <25 E,\qquad E=\tau\,2^{-2(w-1)} .
$$
Here $E=2^{-85},2^{-125}$ and $BE\ge2048$. An endpoint of the $\alpha$ interval differs from truth by less than $4/B$. Put $H=\sqrt r/L$ and $\eta=\|U-k\|/L$. As in [the moment calculation](NORM.md), $\sqrt r\,|99\alpha-100 k_s/d_s|\le(100\eta+1)L$, giving
$$
 |\Delta G|/L^2\le8H(100\eta+1)/B+1584 H^2/B^2+2475E .
$$
Globally $H<2286,\eta\le1$, so this is below $3400E$. Outside $[0.099,0.101]$ that already determines the sign. Inside, $k\ne0$, $L\ge1/1.101$, $H<280$ and the bound is below $2489E$. Compare $|G|/L^2\ge19.9|\eta-0.1|$. Thus $128E$ suffices. In this narrow band a parallel optimum also passes the cell guard by the same displacement argument in [NORM.md](NORM.md), since $\sqrt R<2^{-25}$ still leaves more than $0.03$ cell margin.

I checked constants by exact fractions on Linux CPU 4 with CPython 3.12.14, including both tiers and every scale code. These are arithmetic guarantees under the stated assumptions.
