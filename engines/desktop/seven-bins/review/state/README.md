# Independent retained-state review

I reviewed the state agent's `theory/README.md`, `LAYOUT.md`, `SMALL.md` and their associated tests. The original claims hold under their stated model. In this Cloud session I reproduced the JSON from `state_test.py`, `small_streams.py` and `contact_cube.py` byte for byte. I did not benchmark codecs or access either new challenge.

**Stronger result.** Any deterministic one-pass reader under the following contract needs **at least 131,073 bits**, or **16,385 whole bytes**, at a common cut after 33,003 unit-count rows of a 65,536-row horizon. Even a yes/no feasibility label has this lower bound.

| Scope | Comparison |
|---|---:|
| Original delivery proof at 32,768 rows | ≥16,378 B |
| Original label proof at 32,768 rows | ≥8,868 B |
| Joint proof below at 33,003 rows | **≥16,385 B** |
| Enumeration of the algebraic state with count and status, existence only | ≤16,445 B |
| Implemented Mixed layout | 16,457 B |
| Implemented Shift layout | 16,505 B |
| Byte-aligned comparator | 16,727 B |

The 16 KiB exclusion assumes at most $2^{131072}$ distinguishable states at that layer, including any side channel such as a visible length. The stream order is unrestricted, history cannot be reread, and the query may arrive after the stream. The machine must deliver on every nonzero target whose optimum BF16 relative error $\eta$ is at most $1/10-2^{-1059}$, without ever delivering an inaccurate answer. For labels, it must say YES on those cases and never say YES on an infeasible case. Stronger coverage with a smaller gap also qualifies. A machine allowed to always abstain escapes the argument.

## 1. More prefixes

Use $A=2^{149}$, $M=2^{144}$, $U=2^{133}$, $B=MU$ and $P=2^{160}=65536M$. A row in one of seven bins has mass $2^e$ for $0\le e\le144$ and contributes this mass times 64 BF16 coordinates, each in integer minimum-subnormal units bounded by $U$. Let $D(x),N(x)$ be the polynomials of the seven mass and numerator coefficients in increasing order.

Choose $m_j\ge1$ ordinary mass-$M$ rows at slope $j$, with
\[
 16384\le\sum_{j=0}^6m_j\le K=32288 .
\]
Using values $-U,0,U$ generates independent multiples of $B$ from $-m_j B$ to $m_j B$ in each coordinate.

Another **35 rows per bin** generate every residue modulo $B=2^{277}$. At bit positions $r=8i$, $0\le i\le34$, use an eight-bit digit $a$, except at $i=34$ where five bits suffice. A row of mass $2^e$ with value $a2^{r-e}$ contributes $a2^r$. Use $e=0$ at $i=0$, $e=144$ at $i\ge19$ and either $e=r-1$ or $e=r$ for $1\le i\le18$. Each scaled digit is BF16 because it has at most eight significant bits, the shift is nonnegative and even the largest top-digit value $31\cdot2^{128}$ is below $U$. Floor division with a nonnegative residue handles negative totals.

The 18 choices encode independent mass bits. Given $0\le s_j<M$, choose $e=r$ just when bit $r-1$ is set. For every other set bit append a zero-valued row of the corresponding mass. Then
\[
 D_j^{\rm pre}=m_j M+C+s_j,\qquad
 C=1+16M+\sum_{i=1}^{18}2^{8i-1}.
\]
The mass uniquely determines $m_j,s_j$. Across seven slopes the 126 free bits are unrestricted. Among the other 882 bits allow at most 470 set bits. The number of prefix rows is at most $K+245+470=33003$. Pad to exactly 33,003 by repeatedly splitting one existing mass into equal halves with unchanged values. One ordinary mass $M$ suffices since it can split all the way to $M$ unit masses.

Choose each numerator independently in $[-m_jB,m_jB-P]$. The remaining $32533=K+245$ suffix rows suffice to cancel **either one chosen prefix** plus arbitrary per-bin coordinate offsets bounded by $P$. Allocate at least $m_j$ ordinary rows to each bin and distribute the rest to reach $K$. Each required suffix numerator lies in $[-m_jB,m_jB+P]\subseteq[-m_jB,(m_j+1)B-1]$. The 35 digit rows work as before. To control the suffix mass modulo 11, independently vary the exponents on the $r=16,24$ rows through $0,\ldots,9$. All digits remain representable. These powers of two cover the ten nonzero residues modulo 11, and two can sum to any residue.

The common suffix need only cancel one prefix. Both concatenations are legal and, for $X=\exp(T/A)$ with $0\le T\le7$, their denominators satisfy
\[
 0.7P<(K+16384)M\le D(X)\le P X^6<1.1P .
\]

## 2. Separating all pairs by feasibility

A nonzero target with each magnitude strictly below $10/11$ minimum units is infeasible. For each nonzero magnitude $a$ the distance to any BF16 word is at least $\min(a,1-a)>a/10$. Squaring and summing proves the claim.

Write $\Delta N_h(x)$ for a difference of two prefix numerator polynomials. Split pairs by their differences at **$x=1$**, corresponding to tick zero. The actual separating queries below use only positive ticks 1 through 7.

### Small differences

Suppose $\max_h|\Delta N_h(1)|\le0.6P$. At all seven separating ticks,
\[
 |\Delta N_h(X)-\Delta N_h(1)|\le 2PU(X^6-1)
 \le 2PU\cdot84/A<0.003P .
\]
Consequently $|\Delta N_h(X)|<0.603P<10D/11$ for either combined denominator. The individual coefficients may be large.

Apply the seven-node lemma in `theory/README.md`. For clarity, a nonzero integer polynomial $Q$ of degree at most six yields $w^6Q(1+1/w)$ of degree $k\le6$ with nonzero integral leading coefficient. The nodes $w_i=1/(\exp(i/A)-1)$ satisfy $w_i-w_j\ge A(j-i)/(4ij)>3$ for $i<j$. If all $k+1$ selected values had magnitude below one, interpolation would bound the leading coefficient by a number strictly below $(k+1)/3^k\le1$. Hence at some tick $|Q(X)|\ge R=(X-1)^6$. Apply this to the mass difference if nonzero, choosing a sign on the selected coordinate to avoid cancellation, or to a differing numerator when the masses agree. After ordering the pair as preferred and alternate there are a coordinate $h$ and sign $s=\pm1$ with
\[
 (11sN_h-10D)_{\rm alt}-(11sN_h-10D)_{\rm pref}\le-10R .
\]
A common suffix leaves this difference unchanged.

Cancel the preferred prefix and choose the suffix mass residues so that the combined preferred numerator at each slope is $s e_h(10D_j+(-1)^j\binom6j)/11$. The residues make these integers of magnitude below $P$. Its target is $s e_h(10D+R)/(11D)$, with the signed unit passing by margin $11R/[10(10D+R)]>2^{-1059}$ because $R\ge2^{-894}$ and $D<2^{161}$. The alternate signed pivot lies strictly below $10/11$ and stays positive since $|\Delta N_h(X)|<10D_{\rm pref}/11$. Every other alternate coordinate has magnitude below $10/11$. The observation proves infeasibility.

### Large differences

Suppose $\max_h|\Delta N_h(1)|>0.6P$. Fix either ordering and let $\Delta N$ be preferred minus alternate. Choose suffix masses to cancel the **alternate** prefix and write $d=D_{\rm pref}(1)\le P$. Round each $\Delta N_h(1)/d$ to a nearest ordinary integer $Z_h$. At least one integer is nonzero. Set
\[
 p=dZ-\Delta N(1).
\]
Every coordinate is integral with magnitude at most $d/2$. If $p$ is identically zero replace it by the first unit vector. Make the combined alternate numerator equal to $p$ in bin zero and zero elsewhere. This uses legal offsets. The alternate is nonzero at every tick and each magnitude is at most $(P/2)/(0.7P)<10/11$, so it is infeasible.

At $x=1$ the preferred target is $Z$ up to a possible error of norm $1/d$. At tick $T=1$ the target moves by at most $2V(X^6-1)\le24V/A$ for $V=8U$. Indeed each unnormalized weight multiplier is in $[1,X^6]$, the mean multiplier is at least one and every scaled row differs from the mean by norm at most $2V$. Thus $\|Y_{\rm pref}(X)-Z\|<0.003$. Each $|Z_h|\le U$ since it is integral and within less than one of an in-range coordinate. Every such integer is exact in the subnormal range or rounds with relative error at most $1/256$ in the normal range. Since $\|Z\|\ge1$ the preferred BF16 relative error is at most
\[
 \frac{\|Z\|/256+0.003}{\|Z\|-0.003}<0.01 .
\]
This gives opposite labels even when the two prefixes have very different numerators.

## 3. Counting

Every pair must occupy different states or their common continuation would receive identical answers. For $H=2^{126}\sum_{p=0}^{470}\binom{882}p$ and $W=2B-P+1$, the number of states is at least
\[
 H W^{448}\sum_{\substack{m_j\ge1\\16384\le\sum m_j\le K}}\prod_{j=0}^6m_j^{64}
 \ \ge\ H W^{448}\frac{(64!)^7}{455!}\left((K-7)^{455}-16384^{455}\right).
\]
First, $2m_jB-P+1\ge m_j W$. Next round each positive real $x_j$ up to $m_j$ on the shell $16384<\sum x_j\le K-7$. Each inverse cell has volume at most one and its integrand $\prod x_j^{64}$ is bounded by the discrete product. The simplex integral up to radius $a$ is $(64!)^7a^{455}/455!$ by repeated beta integration. Exact integer multiplication puts the displayed lower bound **above $1.20099\cdot 2^{131072}$**. This excludes a pure 16 KiB state.

An information-only upper comparison counts *all* algebraically admissible exact banks. At count $c$ the masses sum to at most $cM$. Each mass tuple allows at most $\prod_j(2UD_j+1)^{64}$ numerator choices. Integrate over disjoint boxes $D_j+1\le x_j<D_j+2$, using $2UD_j+1\le2U x_j$. They fit below simplex radius $cM+14$. Summing over counts by another increasing integral, including 256 status values, bounds the number of records by
\[
 \frac{256(2U)^{448}(64!)^7}{456! M}
 \left(((65536+1)M+14)^{456}-14^{456}\right)<2^{131553}.
\]
A single enumeration rank thus needs at most 16,445 bytes. No efficient encoder or scratch bound is claimed.

## 4. Original proof and code review

* The original $67M$ independent mass choices hold. The 277 binary rows reach maximum mass $134M-1$ and can lose every integer through $67M-1$. Even the top digit doubled remains in range. The alternate pivot stays positive in the original label proof by bounding its numerator against the preferred mass.
* Both codecs handle zero-mass bins, signed offsets and unused bits. Axis widths 2,045 and 2,039 are attained. Ordinary row counts $(16384,8192,\ldots,8192)$ attain the Shift limit and distributing 65,536 ordinary rows as evenly as possible attains Mixed. Low-digit extraction is inverse to radix accumulation. Algebraic validation cannot establish source provenance.
* The three arguments in `theory/SMALL.md` hold. See [the additional contact argument](NONNEGATIVE.md) for an improvement from 237 to 475 bits in its nonnegative six-symbol example. Those equal-logit arguments use different promises from the seven-bin result.
* Run `python3 -IBS review/state/check.py` from the package root. The checks cover integer bounds, a second discrete count, digit and residue probes, both branches and six-symbol examples. No new challenge data is needed. This is mathematical review with executable checks, without a proof assistant or hardware implementation.
