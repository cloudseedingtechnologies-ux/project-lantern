# Replace the weak equations, keep the same reader

**Bank-independent proof draft · Project Lantern · 28 December 2026**

## Result and scope

For the fixed seven-bin model and **the centered reader in the parent archive**, the sufficient list in [range.json](range.json) has **2,905 signed ticks**, including zero. It contains every integer from −112 to 112. For each tick on this list the argument below gives accurate YES or genuine BF16 infeasibility NO for every legal bank. It relies on the parent's rounding, sign, width and dispatch arguments. It changes no query-time operation. It is a mathematical draft and exact finite verification of inequalities, with no proof assistant, external sign-off or priority claim.

The first omitted positive tick, 113, is **not** a failing example. Three test banks succeeded at each of ±113. The proof gives no estimate of the fraction of natural requests that lie on the list. A tick is an integer T representing a query $T/2^{149}$. Centered coverage does not automatically apply to the alternative integral reader.

| Step | Signed ticks including zero | First omitted positive integer |
|---|---:|---:|
| Parent centered result | 2,509 | 101 |
| Tighter constants in [MATH.md](../MATH.md) | 2,523 | 101 |
| Replace unsuccessful rows, original coefficient and area bounds | 2,861 | 109 |
| Also use nearestness and half the primitive range | **2,905** | **113** |

The last line includes 1,452 positive ticks. Identity of the list is SHA-256 `2b0bf8b05f040132bda345147868c50124b9c6a9334b3e762811448a3f464e30` over the increasing positive tick integers in unsigned 19-byte big-endian encoding. The 382 new signed ticks are counted against the 2,523 list, or 396 against the parent. No panel score changed.

## 1. A full-rank family with adjustable multiplicities

We use the parent `review/short_proof/README.md` notation. Write $t=a/q$, $q=2^k$, with $a$ odd and positive, $0<t\le 2^{-64}$. We seek a lower bound on
\[
 H=\sum_{j=0}^d h_j e^{jt},\qquad 0\ne h\in\mathbb Z^{d+1},\quad\|h\|_1\le B.
\]
Take even degree d, integer $p\ge1$, $L=(d+1)p$ and $W(u)=\prod_{j=0}^d(u-j)^p$. For any set S of s nodes, use exactly these $d+1$ rows
\[
 \{W(u)/(u-i): i\notin S\}
 \quad\cup\quad
 \{W(u)(u-d/2)^\ell:0\le \ell<s\}.
\]
A standard row has degree $N=L-1$ and minimum node multiplicity $m=p-1$. An additional row has $N=L+\ell$ and $m=p$. This one higher multiplicity is worth a whole factor q in the denominator of its integration error, while raising degree also increases the other term. We test both costs.

For each G define
\[
 f(x)=q^{N-m} t^N G(x/t)/m!,\qquad F=\sum_{r=0}^N f^{(r)},\qquad F-F'=f .
\]
These polynomials differ by row. Let $c_{jr}=[v^r]G(j+v)$. For $r<m$ the node derivatives are zero. Otherwise
\[
 f^{(r)}(jt)=c_{jr}\frac{r!}{m!} a^{N-r} q^{r-m}.
\]
Use the positive row divisor
\[
 D=\gcd_{j,r\ge m}\left\{|c_{jr}|\frac{r!}{m!}a^{N-r}\,2^{64(r-m)}\right\}.
\]
It is nonzero from the leading coefficient. Since $k\ge64$, all entries $F(jt)/D$ are integers.

**Why rank survives.** Suppose a linear combination of the scaled F vanishes at all nodes. The corresponding combination of f has zeros of multiplicity at least $p-1$ everywhere and at least p on S. Applying $F'=F-f$ repeatedly shows that the combined F vanishes to order at least p at every node and to order at least $p+1$ at deleted nodes. Thus a polynomial of degree at most $L+s-1$ has at least $L+s$ zeros counting multiplicity. It is identically zero. The combined f vanishes too. Derivative $p-1$ at each retained node isolates that node's own standard row. The remaining polynomials have distinct degrees. This proves independence, including $s=0$ and $s=d+1$. A nonzero h therefore has a nonzero integer pairing with at least one scaled row.

**Example.** At $T=101$, $a=101,k=149,p=12,d=12$. Standard indices 5 and 7 fail the bound. Keep the other 11, add W and $(u-6)W$. A putative dependent F would have 158 zeros counting multiplicity at degree at most 157. This repairs the certificate without requiring a new numerical approximation.

## 2. A smaller area with an interior anchor

Let $A(u)=\int_0^u G(v)\,dv$ and $R=(\max A-\min A)/2$ on $[0,d]$. Every root of G is at an integer node. Evaluating A at the nodes suffices and R is exactly rational. Put $A_t(u)=\int_0^u e^{-tv}G(v)\,dv$. For $0\le u\le w\le d$, integration by parts gives
\[
 A_t(w)-A_t(u)=e^{-tw}(A(w)-A(u))+
  t\int_u^w e^{-tv}(A(v)-A(u))\,dv.
\]
Its magnitude is at most $2R e^{-tu}\le 2R$. Thus the range of $A_t$ is at most $2R$. By continuity some $\rho\in[0,d]$ attains its midrange. The anchor can depend on the row and t. No numerical value for it is required.

Integrate $F-F'=f$ from $\rho t$ to $jt$. The result is
\[
 e^{jt}e^{-\rho t}F(\rho t)-F(jt)
 =e^{jt}\frac{a^{N+1}}{m!\,q^{m+1}}\left(A_t(j)-A_t(\rho)\right).
\]
For all rows the roots of $t^NG(x/t)$ are within $dt$ of $\rho t$. The sum of absolute derivatives there is at most $N!\sum_{i=0}^N(dt)^i/i!\le C N!$, where $C=2^{64}/(2^{64}-12)$ bounds $e^{dt}$ for $d\le12$. Divide by D and pair with h. For the nonzero integer from Section 1 we have
\[
 1\le |H|U+E,\qquad
 U=\frac{C N!\,q^{N-m}}{m!D},\qquad
 E=\frac{C B\,a^{N+1}R}{m!D\,q^{m+1}} .
\]
Consequently $E+\lambda U<1$ for **every row** proves $|H|>\lambda$. The earlier, more conservative choice $\int_0^d |G|$ also works from anchor zero. This explains how a certificate using that larger area remains valid with the half-range verifier.

## 3. Why the height is smaller after rounding is certified

First apply Section 2 to the midpoint test from the parent using $d=6,p=4,S=\varnothing,B=2^{296},\lambda=2^{-4450}$. Each nonidentical tested midpoint has sufficient strict slack for the guard. An identical midpoint is exact and handled by ties to even. The parent argument that one tested neighbor suffices still applies. Therefore the proposed vector Z is coordinatewise nearest. No sign assumption about the margin was used.

Use positive reflected slopes. Let $d_j$ be the integer masses with $M_0=\sum d_j\le 2^{160}$, $N_j$ the integer numerator vectors and $x_j=N_j/d_j$ on nonempty bins. BF16 coordinates have magnitude at most one before scaling by $2^{133}$, so $\|x_j\|\le V=2^{136}$. Write $w_j=d_j e^{jt}$, $D_*=\sum w_j\le C_6M_0$, $C_6=2^{64}/(2^{64}-6)$ and $Y=\sum w_j x_j/D_*$. Since zero is an allowed vector, $\|Y-Z\|\le\|Y\|$. Consequently
\[
 \sum d_j\|x_j-Z\|^2
 \le\sum w_j\|x_j-Z\|^2
 =\sum w_j\|x_j\|^2+D_*(\|Y-Z\|^2-\|Y\|^2)
 \le D_*V^2 .
\]
The coefficient 1-norm of the squared norm of any vector polynomial with coefficients $v_j$ is at most $(\sum\|v_j\|)^2$, by the triangle and Cauchy inequalities. Weighted Cauchy now bounds the error contribution by $M_0D_*V^2$. For the actual margin polynomial this yields
\[
 \Phi\le (1+100 C_6)M_0^2V^2 <102\cdot2^{592}=B .
\]
This bound is for a nearest vector. Applying it to an arbitrary proposal would invalidate the argument.

## 4. Transfer to the actual reader

For the margin use $d=12$ and the row settings in [range.json](range.json). Here $p=12$ throughout the successful final list. Set $b=\operatorname{bitlength}(6a)$ and $m_*=\min(168,2\lfloor820/b\rfloor)$. The centered timetable in the frozen source and the exact route are checked for each tick. Use
\[
 \lambda=\frac{2B C_6}{m_*!\,2^{\lfloor\log_2 m_*\rfloor}}
 \left(\frac{2^b}{q}\right)^{m_*+1}.
\]
If the margin polynomial is nonzero the separation result puts its centered value strictly beyond twice the actual tail charge. The finite signed sum must have the correct strict vote. The original width and saturation proofs still use the broader height bound. A zero polynomial passes by the exact interval. Negative votes exclude all answers because nearestness was proved first. A zero target returns zero. Reflecting slopes proves the negative ticks, and the parent exact zero path covers the origin.

## Evidence and reproduction

* [swap.py](swap.py) keeps the previous height and integrates absolute areas. [range.py](range.py) uses the stronger margin bounds. Both are finite searches. Their midpoint checks use the conservative absolute area. Every rank test checks the simultaneous inequalities, with no floating-point logarithms. See [swap.json](swap.json) and [range.json](range.json).
* [exercise.py](exercise.py) and [its record](exercise.json) check the coverage nesting, route and all 382 additional signed ticks on three physical banks, including 382 nonzero equality passes and 24,448 ties. There were 764 YES and 382 NO. Six more controls at the first omitted tick and its negative all passed. A separate seven-example search beyond the original degree transitions also failed to elicit a HOLD. These observations are not the proof.
* Search scope is deliberately finite. Only odd parts through 255 and multiplicities 10 through 13 were searched in the final pass. The chosen added rows use powers of the center. The first failure of a sufficient inequality is not a lower bound on an implementation's capability. External checking of the parent proof obligations, the degree argument and the constants is welcome.
