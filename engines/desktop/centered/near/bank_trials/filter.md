# A bounded prefix filter for the centered sign certificate

The numerical idea is to reuse the current series state whenever a check is inconclusive. The frozen reader and images remain unchanged. The filter is a separate, unbounded-integer Python prototype of this specific calculation. It receives the frozen reader's true sign polynomial and nearest flag in a replay. No integration, hardware, memory traffic, deployed latency or global resource result follows.

## Policy

1. Preserve the wide route, the 64-word rounding proposal and the original direct interval checks.
2. Defer the centered certificate until after the existing margin, tiny, nearest and distance rules. If a direct rule decides, the sign certificate is unnecessary for the verdict.
3. Otherwise use the original centered recurrence. At orders 40 and 56, if strictly before the final order, apply its remainder test at the current order. An affirmative sign may deliver the proposed words. A negative sign may exclude only when the nearest flag is true.
4. If the test is inconclusive, keep the accumulated state and continue. At the original order perform the entire original check and preserve the original subsequent rules. A terminal order equal to an intermediate check is only examined once.

Deferral changes which proof data are available. A receiver requiring a complete frozen final-order trace must continue to request the frozen algorithm. For a new proof format record the order, the recurrence value, the threshold, the signed vote and the nearest evidence. Keep the policy identifier separate from the frozen one.

## Why an early vote is sufficient

For a nonzero small tick set \(t=a/2^k>0\), \(b=\operatorname{bitlength}(6a)\), and \(m_*=\min(168,2\lfloor820/b\rfloor)\). Its sign polynomial after reflection is \(F(X)=\sum_{j=0}^{12} f_jX^j\). Multiplication by \(e^{-6t}\) preserves its sign. Let \(\Phi=\sum|f_j|<2^{601}\). At degree \(m\le m_*\) the exact scaled Taylor sum obeys

\[
s_0=\sum f_j,\qquad
s_r=r2^k s_{r-1}+\sum_{j=0}^{12} f_j ((j-6)a)^r.
\]

The reader uses the parity decomposition and clips each step at \(\pm 2^{2250}\). The forcing term has magnitude below \(2^{601+m_*b}\le2^{2241}\). After saturation, both the clipped and exact recurrence remain beyond that endpoint with the same sign. Intermediate products and sums in the recurrence fit 2,560 magnitude bits. More explicitly \(r\le168\), \(k\le149\), and the shifted product of a clipped state has at most 2,408 bits including room for the addition. The threshold below is strictly smaller than \(2^{2250+k}\). Final comparison is thus unchanged by clipping. This derives a mathematical bound for the proposed operations. Any implementation must still check its actual width and layout.

Since \(t\le2^{-64}\), \(y=2^{b-k}\le 2^{-61}\) bounds the absolute exponents. The magnitude of the first omitted term is at most \(\Phi y^{m+1}/(m+1)!\). All subsequent ratios are at most \(y/(m+2)\). With \(h=\lfloor\log_2 m\rfloor\), \(2^h\le m<(m+1)(1-y/(m+2))\). Consequently a sufficient strict comparison is

\[
 |2^k s_m|>\Phi\,2^{(m+1)b-h}.
\]

The sign then agrees with the actual polynomial. Equality in this intermediate test is inconclusive. The original 10% test includes equality. For identically zero coefficients there is no strict early vote. If only the sign is negative and nearest is unavailable, no new impossibility decision is made. This argument assumes a valid input bank, the verified image, correct formation of the coefficients and all of the original direct-rule preconditions. It does not expand the uniform tick set.

## A fresh draw from an existing generator

The earlier paired study motivated order 40. Challenge E already included order-54 contacts, motivating the 56 backup. The source and protocol were hashed before one internal 32-byte OS draw. All 768 requests were used. The study uses a known synthetic generator and a new seed. No external or population-level independence is implied.

- The old coverage set contains 343 of these requests. None of the draw hits the later 31 newly added magnitudes.
- Of the 768 calls, 187 took the original wide route, 311 centered calls ended under a direct rule and 270 needed the sign calculation.
- All five approaches returned 600 YES, 168 NO, zero HOLD. Every proposed 64-word vector matched the adaptive oracle. Both kinds of conclusive result were preserved. There were zero classification gains or losses.
- Of the 270 required sign calculations, 189 stopped at 40. The other 81, all in the fold54 family, continued to 56. The second check resolved them. Full fallback after both attempts was tested separately with mathematical coefficients. No legal case in this particular draw required it.

| Policy | Terms | Checks | Certificate products | Median CPU ms |
|---|---:|---:|---:|---:|
| Full original schedule | 71,444 | 581 | 507,661 | 212.07 |
| Defer direct exits | 38,716 | 270 | 274,522 | 120.73 |
| One check at 40 | 20,448 | 351 | 146,727 | 56.63 |
| One check at 56 | 15,058 | 270 | 108,916 | 45.57 |
| Two checks at 40 and 56 | 12,096 | 351 | 88,263 | 34.97 |

Each executed centered certificate costs 18 initial products for the six strides, six odd terms and six squared strides, then \(m\) products for state updates, \(6(m-1)\) products for the powers and one scalar multiplication per threshold. This gives \(7m+12+c\) for \(c\) checks. Every unsuccessful attempt is counted. A skipped certificate costs zero here. The total excludes the rest of the reader, all additions, shifts, comparisons, branches, and proof transport. Smaller and wider integer products have the same count. The checks column counts threshold evaluations, not primitive comparisons. The primary filter used 82.61% fewer such products than Full, 67.85% fewer than Defer and 18.96% fewer than the single 56 alternative. A single 40 check increased the count by one over Defer on each of its 81 misses. The two-stage policy reduced this count on 270 rows and tied Defer on 498.

Five process-CPU rounds used a rotating order after a warm-up. Each timed block covers the same 581 centered-route inputs and uses the common shadow implementation. Inputs, direct checks, generation, proof auditing, the 187 wide calls and validation of counts were outside the clock. The shadow implementation omits the native lane assertions from every variant. Comparing these numbers to full-reader throughput would be misleading. The saved measurements are single-host diagnostics. The count comparisons are deterministic.

## Negative controls and limits

In fallback.py a multiplicity-five 13-node divided difference has its first nonzero moment at degree 64. The program checks all 65 moments, evaluates at \(t=2^{-90}\), and tests both signs. Both intermediate checks were inconclusive. The final state, threshold and sign at 168 matched the frozen implementation, including clipping. An identity and a negative sign without nearest also continued to the original order. Additional tests exercised positive and negative early exits, and the case where 40 was already final. These are mathematical coefficient controls, without a claim of physical realizability.

The paired study checks that a 4,800-bit interval can straddle zero yet the true answer can lie on either side of the threshold. It does not invalidate other interval methods. The paired and pole cases are development controls for choosing order 40. The supplementary edge pairs all resolve at 40. They are selected from the same design family. Any deployment review would still need an independent implementation, exact proof-packet binding, lane and live-memory accounting, and a full comparison including the ordinary reader work.
