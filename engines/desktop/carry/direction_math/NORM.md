# Two moments after a failed common ratio

The proposed moment bounds hold for any screened entry with a verified correction fit. The new decision requires a parallel nearest vector. All arithmetic below uses [the previous review's](REVIEW.md) true $U$ in least BF16 units, direct centers $V,T$, Quartz floors $M,m$, canonical direction $d$ and pivot $s$. Write

$$
 (n,F,b)=(16,132,88)\ \text{or}\ (32,164,136),\quad
 B=2^F,\quad w=39+n,\quad c=p-t+125,\quad u=w-1-c .
$$

Thus $c\in[-2,5]$ and $u\ge49,65$ respectively. The tag $384+(c+2)$ retains this scale and $40+b$ matches the old low-bit allowance. Tag discrimination, selection and billing are separate questions. No previous vote enters the proof.

## Distance from the line

Let $v=2^{-16}$. The previous bounds imply $2^w\le m<2^{w+1}$, $2^{w-1}-1\le\max|M_i|\le2^w$, and
$$
 U_i=2^{1+c}(M_i+\xi_i)/(m+\zeta),\quad -v<\xi_i,\zeta<1+v .
$$
In particular $L=\|U\|>1/9$ and $\|U\|_\infty<65$. With $a_i=d_i/d_s$, the fit gives $M_i-a_iM_s=\delta_i-\{a_iM_s\}\in(-3,1]$. Keep these signs when adding $\xi_i-a_i\xi_s$. For $a_i\ge0$ the result lies in $(-4-2v,2+2v)$, and otherwise in $(-3-2v,3+2v)$. The pivot difference vanishes. Thus for $\theta=U_s/d_s$,
$$
 \|U-\theta d\|<\sqrt3(4+2v)2^{-u}/(1-v/2^w)<7\cdot2^{-u}.
$$
Set $r=d\cdot d$, $\alpha=(d\cdot U)/r$, $e=U-\alpha d$, $R=\|e\|^2$. Orthogonal projection gives $\|e\|<7\cdot2^{-u}$ and $|\alpha-\theta|<7\cdot2^{-u}$.

## Floors, lift and residual

Write $Y=2^{126}V/T$, $\beta=(d\cdot Y)/r$, $A=\lfloor B\beta\rfloor$, $X_i=\lfloor B Y_i\rfloor$. The direct corner proof gives $\|Y-U\|_\infty<2^{-193}$. Since $\|d\|_1\le r$ for integer $d$, $|\beta-\alpha|<2^{-193}$ too. Put $\epsilon=2^{-29}$. Then
$$
 |A-B\alpha|,\ \|X-BU\|_\infty<1+\epsilon,\qquad
 |A d_i-B U_i|<7B2^{-u}+127(1+\epsilon)<B2^{-44}.
$$
The real predictor $\pi=2^{1+c}M_s/(m d_s)$ has $|\pi-\theta|\le (2+2v)2^{-u}/(1-v/2^w)<2.1\cdot2^{-u}$. Therefore $|B\beta-B\pi|<10\cdot2^{F-u}$. This integer bound survives both floors and is strictly below $2^{b-1}$ in either tier. The low bits determine $A$ uniquely.

Let $W=X-A d=B e+z$. Then $\|z\|<(2+254)(1+\epsilon)<257$. Before the last floor,
$$
 \left|\|W\|^2/B-BR\right|
 <14\cdot257\cdot2^{-u}+257^2/B<\gamma=2^{-30}.
$$
Consequently $0\le j=\lfloor\|W\|^2/B\rfloor<49\cdot2^{34}+\gamma<2^{40}$ and $j-\gamma<BR<j+1+\gamma$. The proposed interval $[\max(0,j-1),j+2]$ is safe.

## Decision and conditional separation

Check each integer $|k_i|\le127$ for $|A d_i-Bk_i|\le B/2-B2^{-44}$ and verify $d_s k_i=k_s d_i$. This proves nearest numerical values. A zero sign still requires the delivery rule. With $k$ parallel, set $G=100\|U-k\|^2-L^2$. Direct expansion gives
$$
 99d_s^2 G=r(99\alpha d_s-100k_s)^2+9801d_s^2R-100r k_s^2.
$$
Over $B\alpha\in[A-2,A+2]$ and $BR\in[\max(0,j-1),j+2]$, certify YES for maximum $\le0$, IMPOSSIBLE for minimum $>0$. **Include the interior zero of the squared term when minimizing.** Parallelism is essential. For example $U=0.399(7,2,0,0)$ has nearest $(3,1,0,0)$ and optimal relative error about $0.09957$. This illustrates geometry only.

For a checked parallel nearest $k$, put $\eta=\|U-k\|/L$ and $g=\gcd_i|d_i|$. Sufficient absolute gaps from $0.1$ are

| $n$ | Any fitted $d$ | Primitive $d$ |
|---:|---:|---:|
| 16 | $2^{-123}$ | $2^{-128}$ |
| 32 | $2^{-155}$ | $2^{-160}$ |

Indeed any tested pair differs from the truth by at most $P/B=(3+\epsilon)/B$ in $\alpha$ and $(2+\gamma)/B$ in $R$. With $H=\|d\|/L$, use $\sqrt r\,|99\alpha-100k_s/d_s|\le(100\eta+1)L$ to obtain
$$
 B|\Delta G|/L^2\le 2H(100\eta+1)P+99H^2 P^2/B+99(2+\gamma)/L^2.
$$
Globally $H<2286$ and $\eta\le1$, giving less than $2^{21}$. Outside $[0.099,0.101]$ this already decides the sign. Inside, $k\ne0$, $1/L\le1.101$ and $H\le1.101g$ because $k$ is an integer multiple of $d/g$. The bound is below 9,553 for $g\le127$ and below 314 for $g=1$. Compare with $|G|/L^2=100(\eta+0.1)|\eta-0.1|\ge19.9|\eta-0.1|$. Dividing the direction by its gcd preserves the correction fit but requires recomputing the moments.

In this narrow band an optimal parallel vector passes the cell guard automatically. Write $U=qk+e$. The relative error $|1-q|/|q|$ differs from $\eta$ by at most $(1+\eta)\|e\|/(L-\|e\|)<0.001$. Thus $q>0$. When $q<1$ the per-unit displacement lies in $(0.089,0.093)$, forcing $|k_i|\le5$ by nearest rounding. When $q>1$ it lies in $(0.108,0.114)$, forcing $|k_i|\le4$. Both leave cell margins above $0.03$. In particular a primitive direction taller than five cannot have a parallel optimum in this band.

I checked the numerical inequalities with exact fractions for both tiers and all eight scale values on Linux CPU 4, CPython 3.12.14. This is a conditional arithmetic analysis with no implementation or coverage claim.
