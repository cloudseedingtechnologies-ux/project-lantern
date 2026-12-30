# An explicit finite precision ceiling for the capped seven-bin model

**Theorem.** Put $q=2^{149}$, $H=2^{1984}$ and $K=H+603$. For every integer $T$ with $0<|T|\le q$ and every nonzero integer polynomial $P(z)=\sum_{j=0}^{12}a_jz^j$ with $\sum |a_j|<2^{601}$,
\[
 \boxed{\big|P(\exp(T/q))\big|>2^{-H}.}
\]
Consequently **$K$ fractional bits for dyadic enclosures of the thirteen powers suffice**, with exact integer coefficient formation and accumulation. Below is a uniform, finite Taylor schedule. This is an existence and separation result. It does not fit the tested reader budget. No astronomical computation was attempted.

## 1. A nonzero integer from Hermite's integral

Choose $h$ with $a_h\ne0$. Define
\[
 L=2^{1969},\quad R=q|T|\,12!\,|a_h|<2^{928},\quad
 n=1+R\lceil L/R\rceil,\quad N=13n-1 .
\]
Then $L<n\le L+R$, $\gcd(n,R)=1$, and $N<14L<2^{1973}$. We only need coprimality, so no prime search is required.

At the nodes $\alpha_j=jT/q$, use
\[
 g(x)=(qx-hT)^{n-1}\prod_{j\ne h}(qx-jT)^n,\qquad
 f(x)=g(x)/(n-1)!,\qquad F(x)=\sum_{k=0}^N f^{(k)}(x).
\]
Every coefficient of $g(\alpha_i+s)$ is integral, since each factor becomes $qs+(i-j)T$. Its first possible degree is $n$ except at $i=h$, where it is $n-1$. Thus every $F(\alpha_i)$ is an integer. For $k\ge n$ the derivative multiplier $k!/(n-1)!$ is divisible by $n$. It follows that
\[
 A=\sum_i a_iF(\alpha_i)
 \equiv a_h q^{n-1}\prod_{j\ne h}((h-j)T)^n\pmod n .
\]
Each positive difference magnitude divides $12!$, so the right side is coprime to $n$. In particular $|A|\ge1$.

Since $F-F'=f$, integrating the derivative of $e^{-x}F(x)$ yields
\[
 F(0)P(e^{T/q})-A=
 \sum_i a_i\int_0^{\alpha_i}e^{\alpha_i-x}f(x)\,dx .
\]
This identity holds for either sign of $T$.

## 2. Bound the integrals and the multiplier

On any integration segment set $u=qx/T\in[0,12]$. If $k\le u\le k+1$ for $0\le k\le11$, then
\[
 \prod_{j=0}^{12}|u-j|\le(k+1)!(12-k)!\le12!.
\]
The last inequality uses $\binom{13}{k+1}\ge13$. Grouping $n-1$ full copies and the remaining 12 factors gives
\[
 |g(x)|\le q^N (12!)^{n-1}12^{12}<2^{1966n+44},
\]
because $13\cdot149+29=1966$, $12!<2^{29}$ and $12^{12}<2^{44}$. For $m\ge1$ we have $m!\ge(m/e)^m$ by integrating $\log x$ from 1 to $m$. Using $e<4$ and $n-1\ge L$ gives $(n-1)!>2^{1967(n-1)}$. Hence $|f(x)|<2^{2011-n}$. The total absolute error on the right of the integral identity is below
\[
 2^{601}\,12e^{12}\,2^{2011-n}<2^{2640-n}<1/2 .
\]
Therefore $|F(0)P(e^{T/q})|>1/2$.

The coefficient 1-norm of $g$ is at most $(13q)^N<2^{153N}$ by multiplying the linear factor norms. Each derivative at zero multiplies its coefficient by at most $N!$. Thus
\[
 |F(0)|\le N!\,\|g\|_1/(n-1)! <2^{(1973+153)N},\qquad
 1+2126N<1+2126\cdot14L<H .
\]
Combining the last two bounds gives the theorem. No minimum over an unspecified finite set or unquantified transcendence result enters this argument.

## 3. A uniform finite sign procedure

Check coefficientwise zero first. At $T=0$ simply sum the integer coefficients. Otherwise for each $j=0,\ldots,12$ set $x=jT/q$, take $K$ terms and use exact rational arithmetic,
\[
 s_j=\sum_{k=0}^{K-1}x^k/k!,\qquad b_j=\lfloor 2^K s_j\rfloor .
\]
The omitted series is bounded in absolute value by $2\cdot12^K/K!<2(48/K)^K<2^{-K}$, since $K>192$ and successive tail ratios are below one half. Thus
\[
 e^x\in[(b_j-1)2^{-K},(b_j+2)2^{-K}] .
\]
Accumulate the intervals with the sign of each integer coefficient respected. Their total width is below $3\cdot2^{601-K}<2^{-H}$. A nonidentity polynomial cannot straddle or touch zero. All endpoint comparisons reduce to integer signs.

The depth and intermediate widths are finite as well. One possible common denominator is $D=q^{K-1}(K-1)!<2^{2134K}$, since $K<2^{1985}$. Compute each numerator term as $(jT)^k q^{K-1-k}((K-1)!/k!)$ with the exact factorial quotient formed first. The sum of absolute numerator terms is at most $e^{12}D<2^{24}D$. Thus even before the floor division the scaled dividend is below $2^{2135K+24}$ in magnitude. This gives an explicit, extremely loose implementation bound. $K$ describes fractional bits of the power enclosures, **not** the full intermediate width.

## 4. Application and limitations

The checked input model has seven nonnegative integer bin masses with sum $M\le2^{160}$, coordinate numerators $|N_{j,h}|\le U d_j$, $U=2^{133}$, and vector norm bound $V=8U=2^{136}$. Use minimum BF16 units and a nonempty bank. Its denominator $D(X)>0$.

* Adjacent BF16 values have integer sum $m$ in these units. The midpoint polynomial $2N_h(X)-mD(X)$ has degree at most six and coefficient 1-norm below $5UM<2^{296}$ in the permitted range. A true midpoint tie uses the even word. Both zero encodings have the same value, with canonical zero for output. The target lies in $[-U,U]$ in each coordinate, so the search may stay there.
* For any in-range candidate $Z$, the exact 10% polynomial $\|N\|^2-100\|N-DZ\|^2$ has degree at most 12 and coefficient 1-norm at most $401V^2M^2<2^{601}$. Nonnegative means pass, including equality. Testing a vector of coordinatewise nearest words decides feasibility because it minimizes squared Euclidean distance. At a zero target only zero passes.

Together these facts give a finite complete procedure for this **capped** domain. They do not prove completeness at 4,800 bits, a practical precision requirement, or a result for arbitrary attention models. A 4,800-bit sufficient-margin proof and this worst-case separation theorem answer different questions.

Run `python3 -IBS review/ceiling/check.py` from the package root. The script checks the small integer inequalities on exponents and tests the integral's residue calculation on toy polynomial factors. It does not instantiate the giant precision schedule.
