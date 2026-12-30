# A directional correction to a compressed attention certificate

The original 64 BF16 words stay fixed. A trial proposes a sparse integer coefficient vector. The checker recomputes the residual, moment correction, remainder charge and exact 10% inequalities for those coefficients. It never uses a floating score to declare PASS or strict MISS.

## Why changing the fit is safe

For positive row multiplicities \(m_i\), write \(n=\sum_i m_i\), \(M=\operatorname{diag}(m)\), \(U=V^\top m\), \(C=2^{85}\), \(S=2^{133}\) and \(K=99S\). Use \(P_i\) for the fixed polynomial integer approximations to \(C\exp(s_i)\) and \(D=m^\top P\). The baseline approximation \(q\) supplies a moment \(V_q=V^\top M q\) and original delivered words \(Z/S\). Neither is changed by search.

For a selected feature matrix \(F\), take any integer \(\theta\) admitted by the checker. Put \(f=q+2^{35}F\theta,\ r=P-f,\ a=m^\top r\). The nominal center is

\[
 B=K(nV^\top M f+aU)-1600nDZ.
\]

Expanding \(B\) gives the useful affine identity

\[
 B=B_0+K\, 2^{35}\sum_j\theta_jY_j,\quad
 B_0=K(n V_q+(D-m^\top q)U)-1600nDZ,\quad
 Y_j=nV^\top M F_j-(m^\top F_j)U .
\]

Every \(Y_j\) is recovered from the original packed moment of one selected column. No new value feature or stored value row is needed by search. The exact identity holds even when the fitting step deliberately departs from ordinary least squares.

With \(V_c=V-\mathbf1 U^\top/n\), the unknown term in the weighted score numerator remains \(KnV_c^\top M(r+e)+(m^\top e)(KU-1600nZ)\) where \(|e_i|\le3{,}206{,}557\). Adding it to \(B\) cancels the fit exactly. Compare the resulting norm to \(160n(D+m^\top e)\|Z\|\). The bound \(D>nE\) is checked. This is equivalent to \(100\|y-z\|^2\le\|y\|^2\) by completing the square as in Cobalt's sheet. The exact guards, outward rounding, paired projections and two-moment resolvent are derived in the adjacent proof directory. They apply to any admissible proposal, including the new ones. A strict failure of the accuracy inequality is a MISS. If no guard suffices, the result stays HOLD. A MISS preserves the inaccurate original for diagnosis.

## Generating proposals

Keep Cobalt's original consecutive equal-mass pairs and its switch using the original eighth-power caps. Recompute sharper caps for use after the switch. The fused version in caps.py reuses the three exact matrix squarings. It updates the three caps only after computing the original switch.

Let \(A\) denote the weighted, centered row transform. For an unsplit query it multiplies by \(\sqrt M\) then projects out \(\sqrt{m/n}\). For a split query, each pair contributes its weighted difference and a weighted sum multiplied by \(\sqrt{L_+/L_-}\). Center only the sum channel. When \(L_+=0\), the positive semidefinite sum Gram vanishes, so \(V_c^\top M\) annihilates that channel. Search can omit the sum. Exact checking always reconstructs the original residual.

Use \(d_j=AF_j/\|AF_j\|\), ignoring numerically null features. For a selected orthonormal basis \(Q\), and the remaining transformed residual \(t\) initially \(A(P-q)/C\), choose the largest

\[
 \frac{|d_j^\top t|^2}{1-\|Q^\top d_j\|^2}.
\]

This is orthogonal least squares. In exact arithmetic the ratio is the decrease in residual energy after refitting with one additional feature. The floating routine refreshes its denominator by subtracting squared projections, discards near-zero candidates and reorthogonalizes twice. It stores the QR factorization \((d_j)_{j\in I}=Q T\), updates the response \(w=Q^\top A(P-q)/C\), and can propose coefficients

\[
 \theta_j=\operatorname{round}_{\rm even}\left(2^{50}(T^{-1}w)_j/\|AF_j\|\right).
\]

The coefficient quantization and every conditioning error are charged by recomputing \(r\) in Python integers. No theorem here depends on an approximate QR result being correct.

## Moving the center

Normalize by \(R=160nD\|Z\|\) when nonzero. Define the selected moment matrix \(H\), one row per selected feature, by

\[
 H=T^{-\top}\left(\frac{KC\,Y_j^\top}{R\|AF_j\|}\right)_{j\in I}.
\]

The triangular recurrence in trigger.py generates only the new row at each pivot. Before integer rounding, the normalized center is \(b=B_0/R+H^\top w\). A perturbation \(v\) to \(w\) changes the center by \(H^\top v\). In exact orthonormal coordinates the new residual energy is \(\|t\|^2+\|v\|^2\). Its first derivative at zero vanishes. The squared center's first derivative in direction \(v\) is \(2(Hb)^\top v\).

This provides a reason to try \(v=-\gamma\|t\|\,Hb/\|Hb\|\) for PASS. Reverse the sign when \(\|b\|>1\) to seek a strict MISS. The method tries \(\gamma=3/8,3/4\) in order, first allowing the ordinary fit to win. It skips the correction when \(Hb=0\) or the two paired channels both have positive caps. When \(R=0\), floating scheduling abstains and only an exact guard can decide. The perturbation is a heuristic. It is applied to the response before the triangular solve and discarded immediately afterward. A failed exact attempt resumes the unmodified search state. No extra correction coefficient, feature or latent value estimate is sent to the receiver.

## Accounting and scope

All 1,728 calls try zero support first. The trigger starts when a scalar uncertainty estimate is at most 1.15 in normalized units. A floating proxy with slack 0.00001 schedules integer verification, and the hard cap forces an attempt even if the proxy would wait. A proof failure, a duplicate or out-of-domain column, or a mismatch of the query identity cannot issue positive credit in the verifier. The reported cap is the number of *selected columns*. The receiver also reports every attempted prefix and all attempted coefficients. Candidate discovery still uses a much larger sparse dictionary, QR storage, floating projections, spectra and additional reads of selected moments. These costs are logged separately.

The parameters and alternatives were explored on this same fixed cohort. No statistical generalization, optimality, independent model, GPU or throughput claim follows. Exact replay uses the Desktop integer arithmetic and a fresh traversal of all inputs. It is independent of the QR path and floating library versions. It shares the Desktop arithmetic implementation, so it does not replace an independently implemented arithmetic or dense-reference check.
