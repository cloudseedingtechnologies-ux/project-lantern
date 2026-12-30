# Centered reader, proof via integer minors

The certified set has **29,855 positive ticks**, hence **59,711 signed ticks including zero**. It contains every integer through **±4,176** and all 1,520 positive ticks from the Astra list. The query is \(T/2^{149}\). The count concerns the frozen seven-bin centered reader, conditional on the parent contract, exact-path, width, rounding, clipping, sign and dispatch arguments. No reader operation changes. This is a mathematical deduction with finite integer checks, without formal proof-assistant verification.

## The two separation tests

For \(0<|T|\le2^{85}\) put \(t=|T|/2^{149}=a/q\), with odd \(a>0\), \(q=2^k\), \(64\le k\le149\) and \(6a<2^{41}\). Put \(C_d=2^{64}/(2^{64}-d)\), so \(e^{dt}\le C_d\). For a nonzero \(h\in\mathbb Z^{d+1}\) with \(\|h\|_1\le B\), we prove
\[
 \left|\sum_{j=0}^d h_j e^{jt}\right|>\lambda.
\]

1. For midpoint comparisons take \(d=6,\ B=2^{296},\ \lambda=2^{-4450}\). This gives strict separation for nonidentities. The parent guard, exact ties to even and adjacent-word lemma then imply coordinatewise nearestness.
2. Only after nearestness is established, take \(d=12,\ B=102\cdot 2^{592}\). Set \(b=\operatorname{bitlength}(6a)\) and \(m_*=\min(168,2\lfloor820/b\rfloor)\). Use
\[
 \lambda=\frac{2 B C_6}{m_*!\,2^{\lfloor\log_2m_*\rfloor}}
          \left(\frac{2^b}{q}\right)^{m_*+1}.
\]
The parent centered proof gives the bound \(B\) for nearest vectors and shows that this threshold covers twice the actual centered tail allowance after undoing \(e^{-6t}\). The strict vote therefore has the right sign when needed. The exact zero-polynomial margin passes, preserving the inclusive \(1/10\) tolerance. A negative result excludes every vector by nearestness. The zero target, slope reflection and \(T=0\) use the parent arguments.

The source dependencies are Desktop Sign Comparison, rank/README.md §§3–4, and Desktop Seven Bins, review/short_proof/README.md §2 and post/centered.py. This extension concerns the centered reader. It does not certify the integral reader, arbitrary keys, a cross-page tree or a performance claim.

## Integer rows and an explicit error charge

For the selected \(p\ge1\), write \(n=(d+1)p\),
\[
 W(u)=\prod_{j=0}^d(u-j)^p,\qquad L(u)=(u-d/2)W(u),\qquad
 G_i(u)=W(u)/(u-i).
\]
For a row \(R\), write \(l=\deg R\) and \(m\) for its minimum multiplicity at the nodes. Thus \((l,m)\) equals \((n-1,p-1)\) for \(G_i\), \((n,p)\) for \(W\), or \((n+1,p)\) for \(L\). Define
\[
 P_R(u,z)=\sum_{r=0}^{l} R^{(r)}(u) z^{l-r},\qquad
 V_R(j)=q^{l-m}P_R(j,t)=\sum_{r=m}^l R^{(r)}(j)a^{l-r}q^{r-m}.
\]
Each \(V_R(j)\) is an integer divisible by
\[
 D_R=\gcd_{0\le j\le d,\ m\le r\le l}
   \left(|R^{(r)}(j)|a^{l-r}2^{64(r-m)}\right).
\]
The leading derivative ensures \(D_R>0\).

Assume the exponential sum has magnitude at most \(\lambda\). Write \(v_R=V_R\cdot h\). The identity \(\partial_uP_R=zP_R-z^{l+1}R\) gives
\[
 V_R(j)=e^{jt}V_R(0)
   -\frac{a^{l+1}}{q^{m+1}}\int_0^j e^{t(j-u)}R(u)\,du .
\]
Every row is monic with roots in \([0,d]\). Hence
\(\left|P_R(0,t)\right|\le l!\sum_{s=0}^l(dt)^s/s!\le C_d l!\).
With \(I_R=\int_0^d |R(u)|\,du\), the exact bound is
\[
 |v_R|\le Z_R=\left\lfloor C_d
  \left(\lambda l! q^{l-m}
     +\frac{B a^{l+1} I_R}{q^{m+1}}\right)\right\rfloor .
\]
Integrality permits the floor. Each \(I_R\) is a sum of absolute primitive differences over unit intervals, since every root is an integer. This proof uses the full absolute area from anchor zero, including the full anchor term for both auxiliary rows. All combinations below apply to already bounded integer pairings.

**Rank.** A dependence among the \(d+1\) standard rows would give \(P=\sum_i b_i P_{G_i}(\cdot,t)\) vanishing at all nodes. Its differential identity and the \(p-1\) zeros of \(\sum_i b_iG_i\) at each node, counted with multiplicity, force each zero of \(P\) to have multiplicity at least \(p\). But \(\deg P\le n-1\), so \(P=0\). The identity then gives \(\sum_i b_iG_i=0\), and derivative \(p-1\) at each node isolates \(b_i=0\). Thus \(v_{G_i}=0\) for all \(i\) would contradict \(h\ne0\).

## Extra divisibility of a two-row minor

For two rows \(R,S\) with degrees \(l\le l'\), the differential identity gives
\[
 P_R(j,z)=e^{jz}P_R(0,z)+O(z^{l+1})
\]
as a formal power series at zero, and likewise for \(S\). Thus
\[
 P_R(0,z)P_S(j,z)-P_S(0,z)P_R(j,z)
\]
has zero coefficients through degree \(l\). This is exact coefficient cancellation. In the scaled minor \(V_R(0)V_S(j)-V_S(0)V_R(j)\), each remaining term has an \(a\)-power of degree \(l+l'-r-s\ge l+1\), where \(r,s\) are the derivative orders. The \(q\)-power is nonnegative because terms below the minimum multiplicities vanish at every node. Each derivative at an integer node carries its factorial. Therefore the minor is divisible by
\[
 a^{l+1} K_{l'-1}(a),\qquad
 K_e(a)=\gcd_{r,s\ge0,\ r+s\le e}
          \left(r!s!a^{e-r-s}\right).
\]
Here \(K_e\mid K_{e+1}\). For \(r+s\le e\) there is an extra factor \(a\). For \(r+s=e+1\) reduce a positive derivative order by one to obtain a divisor already in the previous family.

Put
\[
 M=a^{n+1}K_n,\qquad T_0=a^n K_{n-1}.
\]
The \(W,L\) minor is divisible by \(M\). The \(W,G_i\) and \(L,G_i\) minors are divisible by \(T_0\), which divides \(M\). Pairing each identity with \(h\) preserves these congruences. The symbol \(T_0\) denotes the transfer modulus and is independent of the tick notation \(T\).

## How a certificate is checked

Let \(Z=\max_i Z_{G_i}\), \(G=\gcd_i D_{G_i}\), \(c_0=V_W(0)\), \(c_1=V_L(0)\), \(D_0=D_W\), \(D_1=D_L\). For any set of known-zero auxiliary pairings with corresponding anchors \(c_j\), the standard pairings are multiples of
\[
 J=\operatorname{lcm}\left(G,\frac{T_0}{\gcd(T_0,\{c_j\})}\right).
\]
Indeed \(T_0\mid c_jv_{G_i}\) for each such anchor. With no known-zero auxiliary the formula gives \(J=G\). Each accepted case checks \(Z<J\), which forces all standard pairings to vanish.

* An empty witness uses no auxiliary. A singleton \([-1]\) or \([-2]\) uses \(W\) or \(L\) respectively and checks \(Z_R<D_R\).
* For a two-row certificate set
\[
 X=v_W/D_0,\quad Y=v_L/D_1,\quad
 x=\lfloor Z_W/D_0\rfloor,\quad y=\lfloor Z_L/D_1\rfloor,\quad
 A=c_0D_1,\quad B'=c_1D_0,\quad N=M/\gcd(A,B',M).
\]
The minor gives \(AY\equiv B'X\pmod M\). Whenever \(M\mid rA+sB'\), both \(A(rX+sY)\) and \(B'(rX+sY)\) are multiples of \(M\). Bézout's identity yields \(N\mid rX+sY\).
* The four-integer witness \([r,s,t',u]\) satisfies this divisibility condition on both coefficient pairs, and \(|ru-st'|=N\). Check \(|r|x+|s|y<N\) and \(|t'|x+|u|y<N\). Then each pairing combination vanishes, so \(X=Y=0\).
* The refinement appends a fifth entry 0. Retain both congruences and the determinant, now allowing
\[
 rX+sY=Ni,\quad t'X+uY=Nj,\qquad
 |i|\le\left\lfloor\frac{|r|x+|s|y}{N}\right\rfloor,\quad
 |j|\le\left\lfloor\frac{|t'|x+|u|y}{N}\right\rfloor.
\]
For every nonzero pair in this finite rectangle recover \((X,Y)=\operatorname{sgn}(ru-st')(ui-sj,rj-t'i)\). Discard it if either coordinate exceeds its own absolute bound. The search can omit one of each pair of opposite signs because all remaining tests are invariant under simultaneous sign reversal. Both verification scripts check both signs.
* For the remaining possibilities let \(D_g=D_{G_0}\), \(c_g=V_{G_0}(0)\), \(g=\gcd(c_0D_g,T_0)\). The integer \(z=v_{G_0}/D_g\) must satisfy
\[
 c_0D_g z\equiv c_gD_0 X\pmod {T_0},\qquad |z|\le\lfloor Z/D_g\rfloor.
\]
If the right side is not a multiple of \(g\), discard the candidate. Otherwise divide by \(g\), invert the coefficient modulo \(T_0/g\) and reject if the least absolute residue exceeds \(\lfloor Z/D_g\rfloor\). The search uses the equivalent necessary residue bound before division by \(g\). When every nonzero pair is excluded, \(X=Y=0\), and \(Z<J\) finishes the proof.

All acceptances are exact. The search's multiplicities, Euclidean coefficient selection, cap of 8,192 rectangle points and stopping at the first miss in each odd family are heuristics. They impose no mathematical limit on the reader.

## Direct examples

**Tick 127.** At \(k=149\), the midpoint case has \(p=4\) and \(Z=0\). At \(d=12,p=12\) the \(W\) row alone has
\[
 Z_W=40062021274444070858
   < D_W=3798933223453179089311081059069106732400640000 .
\]
Thus \(v_W=0\). Here \(T_0=127^{156}\) and \(\gcd(T_0,c_0)=127\). Every standard pairing is a multiple of \(127^{155}\), yet \(Z<2^{209}<127^{155}\).

**Tick 3823.** The \(d=6,p=4\) midpoint case uses \(W\). At \(d=12,p=8\), \(M=N=3823^{105}\), \(T_0=3823^{104}\) and \(Z<2^{850}<T_0\). The two quotient radii are 0 and 2. The four nonzero signed cases give residue distances at least \(2^{1235}\), compared with an admissible upper bound below \(2^{734}\). Therefore both auxiliary pairings vanish. The transfer has \(\gcd(c_0,T_0)=1\), forcing every standard pairing to vanish.

The complete integer matrices, exact bounds, congruence coefficients and residue values for both examples are in direct_records/127.json.gz and direct_records/3823.json.gz. Each matrix row vector is stored as a list of signed hexadecimal integers. Other integers are decimal JSON numbers.
