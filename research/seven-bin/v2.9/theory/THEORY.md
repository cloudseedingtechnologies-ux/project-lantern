# A finite exact decision schedule for all seven bins

**Scope.** This analytic result uses the bank and query bounds of the frozen Lantern v2.8 note. It is independent of any test panel. Its cost is far outside the 2,560-bit policy. It gives an upper bound only, with no lower bound on the precision needed by a better algorithm.

## 1. Which signs suffice?

After reversing slopes for a negative query, put \(t=|T|/2^{149}\), \(X=e^t\). For a nonempty validated bank, \(D(X)>0\). Measure the numerator coordinates \(N_\ell\) and output words \(Z_\ell\) in units of \(2^{-133}\). Let \(\|Q\|_1\) denote the sum of absolute polynomial coefficients. Then

\[
 \|D\|_1\le 2^{160},\qquad \|N_\ell\|_1\le 2^{293}.
\]

These follow from at most \(2^{16}\) tokens with scaled mass at most \(2^{144}\) each and scaled values bounded by \(2^{133}\). The weighted mean lies in the original coordinate range. In that range each BF16 value corresponds to an integer \(|Z_\ell|\le 2^{133}\). Use one numerical zero.

Coordinatewise nearest-even rounding minimizes the Euclidean error. Comparing adjacent scaled words \(u,v\) requires the sign of \(2N_\ell-(u+v)D\), of degree at most six and coefficient mass at most \(2^{295}\). For the resulting vector the exact acceptance polynomial is

\[
 P_Z=\sum_{\ell=1}^{64}\bigl(N_\ell^2-100(N_\ell-Z_\ell D)^2\bigr).
\]

Its degree is at most 12. By the triangle inequality and submultiplicativity under convolution,

\[
 \|P_Z\|_1\le64(2^{586}+100\cdot2^{588})
 =401\cdot2^{592}<2^{601}.
\]

Thus one family of integer polynomial sign tests suffices. If the nearest vector fails, every BF16 vector fails. If the target is zero, the same test accepts exactly the zero vector. At \(t=0\), evaluate directly at one.

## 2. A uniform separation lemma

For \(0<t\le1\) write \(t=a/b\) with integers \(1\le a\le b\le2^{149}\). Reduction is optional. Define

\[
 m=6\cdot12!\,a\left\lceil a^{12}/b\right\rceil,\qquad
 n=13m+12,\qquad H=2^{1834}.
\]

**Lemma.** Every nonzero \(P\in\mathbb Z[x]\) of degree at most 12 and \(\|P\|_1\le2^{601}\) satisfies

\[
 |P(e^{a/b})|>2^{-24000m}>2^{-H}.
\]

### Isolate one coefficient by integer derivatives

Divide by the positive gcd of the coefficients. This can only decrease the value magnitude and coefficient mass. Write the primitive polynomial as \(\sum_{j=0}^{12}c_j x^j\), padding with zeros. Set \(p=m+1\). Some \(c_i\) is nonzero modulo \(p\), since their gcd is one. The integer \(p\) is coprime to \(12!a\) because \(12!a\) divides \(m\). No primality hypothesis is needed.

For nodes \(\alpha_j=ja/b\), use the Hermite auxiliary polynomials

\[
 f(u)=\frac{\left(\prod_{k=0}^{12}(bu-ka)\right)^m
                 \prod_{k\ne i}(bu-ka)}{b^m m!},
 \qquad F(u)=\sum_{r=0}^{n} f^{(r)}(u).
\]

The numerator has degree \(n\). Its expansion at \(\alpha_j\) has integral coefficients in the variable \(b(u-\alpha_j)\), since each factor becomes \(b(u-\alpha_j)+(j-k)a\). All derivatives below order \(m\) vanish. At order \(r\ge m\), the derivative of \(f\) at this node is an integer coefficient times

\[
 b^{r-m}\,r!/m!.
\]

For \(r>m\) it is divisible by \(p\). At order \(m\) it vanishes except at node \(i\), where it is

\[
 \prod_{k\ne i}((i-k)a)^{m+1}.
\]

Every factor here is a unit modulo \(p\). Therefore \(I=\sum_j c_j F(\alpha_j)\) is a nonzero integer, even when \(p\) is composite.

### Bound the integral remainder

Since \(F'-F=-f\), integration gives

\[
 F(0)P(e^t)-I
 =\sum_j c_j e^{\alpha_j}\int_0^{\alpha_j} e^{-u} f(u)\,du.
\]

For \(0\le u\le12t\), let \(v=bu/a\in[0,12]\). If \(r\le v\le r+1\), \(0\le r\le11\), then

\[
 \prod_{k=0}^{12}|v-k|\le(r+1)!(12-r)!\le12!.
\]

The first inequality bounds the factors to the left and right separately. For the second, the ratio of successive factorial products is \((r+2)/(12-r)\), so the maximum is at an endpoint. The other twelve factors in the numerator of \(f\) are bounded by \(12a\) each. Integrating \(\log x\) from 1 to \(m\) gives \(m!\ge(m/e)^m>(m/3)^m\), using \(e<3\) from its series. Hence

\[
 |f(u)|\le (12a)^{12}\frac{(12!\,a^{13}/b)^m}{m!}
 < 2^{1836}\left(\frac{3\cdot12!\,a^{13}}{bm}\right)^m
 \le 2^{1836-m}.
\]

Here \(12a<2^{153}\). Also \(12e^{12}<2^{24}\) and \(m\ge6\cdot12!=2,874,009,600\). Thus the remainder magnitude is below \(2^{601+24+1836-m}<1/2\). Since \(|I|\ge1\), this proves \(|F(0)P(e^t)|>1/2\).

### Bound the multiplier

The coefficient mass of the numerator of \(f\) is at most \((b+12a)^n<2^{153n}\). Weight each coefficient by its derivative factorial at zero, bounded by \(n!\), and drop the denominator factor \(b^m\). This yields

\[
 |F(0)|<2^{153n}n!/m!\le 2^{153n}n^{n-m}.
\]

Since \(\lceil a^{12}/b\rceil\le a^{11}\), we have \(m\le6\cdot12!\,2^{1788}<2^{1820}\) and \(n<2^{1824}\). Consequently

\[
 \log_2(2|F(0)|)<1+153n+1824(n-m)
 =23877m+23725<24000m<H.
\]

The last inequality uses \(24000\cdot6\cdot12!=68,976,230,400,000<2^{46}\). This proves the lemma, and restoring any removed gcd preserves it.

## 3. A fixed integer schedule

Use \(K=H+640\) fractional bits and \(S=2^K\). Starting at \(h=S\), execute exactly \(K\) updates in descending order of \(k=K,\ldots,1\),

\[
 h\gets S+\left\lfloor\frac{a h}{b k}\right\rfloor.
\]

For a uniform schedule one may always use \(a=|T|,\ b=2^{149}\), including zero. Without the floors the result divided by \(S\) is the degree-\(K\) Taylor sum for \(e^t\). A loss of less than one tick in step \(k\) contributes at most \(1/(k-1)!\) ticks at the end, because subsequent factors are \(t/j\) for \(j=k-1,\ldots,1\). The total floor loss is below three ticks. The omitted tail is at most \(2/(K+1)!\le2^{1-K}\), from a geometric bound on successive terms and \((K+1)!\ge2^K\). Thus \(\widehat X=h/S\) satisfies

\[
 1\le\widehat X\le X<3,\qquad 0\le X-\widehat X<5/S.
\]

On \([1,3]\), every polynomial in Section 1 satisfies \(|P'|\le12\cdot3^{11}2^{601}<2^{623}\). Its value changes by less than \(5\cdot2^{623-K}<2^{-H}\). By the lemma, every nonzero polynomial retains its strict sign when \(t>0\). A polynomial identity remains zero. At zero the recurrence gives \(h=S\) exactly.

1. Form the seven integer weights \(h^j S^{6-j}\). Contract the bank once with these weights.
2. Round the 64 exact coordinate ratios to nearest-even BF16. The midpoint signs coincide with the true signs, including ties. A fixed search can use 15 comparisons per coordinate, padding completed searches. There are \(2\cdot\mathtt{0x3f80}+1=32,513\) distinct numerical BF16 values in \([-1,1]\).
3. Use these words in one integer margin, formed directly from the contracted numerators and denominator. Its value is \(S^{12}P_Z(\widehat X)\). Deliver exactly when this is nonnegative.

The same sign argument applies to the output selected in step 2 because the coefficient bound covers every such output. The scheme decides feasibility and constructs a nearest witness whenever one exists. The Hermite polynomials appear only in the proof.

### Width and cost

One sufficient signed lane width is \(12K+640\) bits. All recurrence states are below \(3S\), since the unrounded suffix beginning with denominators \(k,k+1,\ldots\) is bounded by the exponential series at one. The products \(ah\) need at most \(K+151\) magnitude bits and \(bk<2^{1984}\). Each weight is at most \(3^6 S^6\). The absolute sum of the expanded terms of the final margin, including both squared norms before subtraction, is at most \(401\cdot2^{592}3^{12} S^{12}<2^{621}S^{12}\). The same majorant covers the direct intermediate contractions, differences and midpoint tests.

With the unreduced denominator, forming \(bk\) is a shift. The recurrence alone uses \(K\) integer multiplications, \(K\) floor divisions and \(K\) additions. These can be scheduled at fixed widths, for example by using a fixed number of binary long-division steps per quotient. The remaining bank operations and comparisons are bounded independently of the input. This is a finite construction for the frozen finite domain. Its enormous width and loop count give no practical latency result, no completeness proof for the v2.8 policy and no result for general attention.
