# Centered sign prefixes with a tighter remainder

All signs here refer to a bounded seven-bin numerical attention model. They say nothing about compression for arbitrary queries, model throughput or deployment availability.

## From a physical input to the sign test

The bank columns are the exact sums of token mass and mass times value, with BF16 values expressed in units of the least subnormal and the mass scaled by \(2^{144}\). Reflect negative queries by reversing slope order. Write \(Q=2^k\) and \(t=|T|2^{-149}=a/Q\), using the positive odd numerator \(a\) for the small route. Form the seven coefficients of \(D\) and each of the 64 polynomials \(N_i\) from that oriented bank. For the proposed 64 words, let \(Z_i\) be the decoded integer units. The threshold is the exact inclusive relative norm limit \(1/10\). Its polynomial is
\[
 F(X)=\sum_i\left(N_i(X)^2-100(N_i(X)-Z_iD(X))^2\right)=\sum_{j=0}^{12} f_j X^j.
\]
The denominator at \(X=e^t\) is strictly positive. A nonnegative sign permits the proposal. A strictly negative sign rules out every BF16 vector only when nearest is also certified. For zero target the only valid vector is zero. No strict early test decides equality. This review uses the original direct rules, routing, proposals, nearest evidence and fallback. The prefix module has no authority to create a proposal, a nearest claim or an equality.

## Direct check on every saved path

Let \(M_r=\sum_j f_j(j-6)^r\), including \(M_0=\sum_j f_j\). Removing the positive exponential factor uses the Taylor polynomial of \(e^{-6t}F(e^t)\). The scaled partial sum to degree \(n\) is
\[
 X_n=\sum_{r=0}^n \frac{n!}{r!} Q^{n-r}a^r M_r.
\]
The original recurrence updates \(X_n=nQX_{n-1}+a^nM_n\). The separate check in audit.py evaluates the displayed expression from the opposite end with unrestricted integers at every requested order. It verifies the count, sign and exact clipped state at each vote and the complete terminal certificate on fallthrough.

Write \(\Phi=\sum |f_j|\), \(b=\operatorname{bitlength}(6a)\), \(h=\lfloor\log_2 n\rfloor\), \(s=6a\). Since \(s/Q\le6\cdot 2^{-64}\), the remainder after scaling by \(n!Q^{n+1}\) has magnitude at most
\[
 R=\frac{\Phi s^{n+1}(n+2)Q}{(n+1)((n+2)Q-s)} \ \le\ \Phi s^{n+1}2^{-h}.
\]
Indeed the ratio of absolute successive terms after the first omitted one is at most \(s/(Q(n+2))\) and \((n+1)(1-s/(Q(n+2)))>n\). The checker cross-multiplies this bound against every threshold. Require \(Q|X_n|>\tau\), with a certified threshold \(\tau\ge R\). Equality is inconclusive.

## Guard policy

Keep the original direct exits. At each pending centered query check orders 40, 54 and 56 strictly below the parent terminal order. At the terminal order perform the unmodified check once. A failed stage reuses the exact running state. A positive vote may deliver. A negative vote needs nearest to exclude. Keep the original later rules when inconclusive.

The parent threshold is \(\tau_0=\Phi\,2^{(n+1)b-h}\). Only at the additional order 54 use
\[
 \delta=1-s/2^b,\quad c=\lfloor 64\delta\rfloor,\qquad
 \tau_{54}=\Phi\,2^{55b-5-c}.
\]
Because \(0<\delta\le1/2\),
\[
 (1-\delta)^{55}\le e^{-55\delta}\le 2^{-64\delta}\le 2^{-c}.
\]
Here \(64\log 2<55\), for example by \(e^{3/4}>2\). Thus \(\tau_{54}\ge R\). The correction uses only the prior stride and degree information. Compute \(c\) as \((((1\ll b)-s)\ll6)\gg b\). It never exceeds 32. At a terminal order equal to 54 the original threshold is retained.

This policy keeps every original horizon and adds at most one threshold test to the two-check schedule. No more Taylor terms can be required on the same valid inputs. That is not a per-call cost guarantee. A 54 check can fail and cost extra. Any two conclusive, valid signs must agree. A later parent HOLD may become conclusive. No conclusive parent classification can change if the inherited assumptions hold. A verifier requiring the historical full-order proof must still request that trace.

## Width and clipping

The source check is stricter than 2,560 magnitude bits. It allows at most **2,559 magnitude bits** per signed lane. With \(\Phi<2^{601}\), \(3\le b\le 41\), \(n\le m=\min(168,2\lfloor820/b\rfloor)\), each forcing term, each partial sum of its node contributions and each sum before clearing powers is below \(2^{601+mb}\le2^{2241}\) in magnitude. The state is clipped to \([-2^{2250},2^{2250}]\). Once clipping occurs, multiplying either the clipped or exact value by at least \(Q\ge2^{64}\) dominates the next forcing term. Both remain beyond the same endpoint. Induction proves the clipped state is the exact state clipped at that order. The shifted step including addition is below \(2^{2408}\), and the threshold is below \(2^{601+1640+41}\). The comparison at a clipped endpoint has magnitude at least \(2^{2314}\). Clipping cannot change its vote.

## Optional factorization

Shared uses the Guard thresholds, retaining each exact recurrence state. For \(1\le j\le6\) put \(c_j=f_{6+j}+(-1)^r f_{6-j}\). For \(r>0\),
\[
 M_r=c_1+2^r c_2+3^r c_3+2^{2r}c_4+5^r c_5+2^r 3^r c_6 .
\]
The even and odd channels update their powers by 9 and 25 with shifts and additions. The independent running product \(a^r\) multiplies this combined moment once. Since \(|M_r|\le \Phi 6^r\), the scaled moment and intermediate node terms obey the same bound as the original forcing terms. The new product has two potentially large factors. Fewer products alone do not establish lower cost.

Single and Double are diagnostic alternatives. While every quotient is exact, use \(z_r=X_r/a^r\). For Single compute
\(z_r=Q(r z_{r-1}/a)+M_r\).
For Double at even \(r\) compute
\[
 z_r=Q\frac{r((r-1)Qz_{r-2}+a M_{r-1})}{a^2}+M_r.
\]
A nonzero remainder, a large intermediate pair state, or failure to decide by 54 restarts the parent certificate with its original terminal order. Never round a quotient. Use the bound
\(\Phi\,2^{b+\lceil\log_2(6^n)\rceil-5}\)
against \(Q|z_n|\) for \(n=40,54\) strictly below terminal. This follows from dividing the remainder bound by \(a^n\), with ceilings 104 and 140 respectively. Prior even states entering a pair are less than \(2^{820}\) in magnitude. Two shifts by at most 149, factors below 64, moments below \(2^{741}\), and \(a<2^{39}\) keep intermediate arithmetic below \(2^{1140}\). Full recovery remains mandatory. Neither method is recommended as a replacement without costed division and failure handling.
