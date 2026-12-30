# Independent time-block checks

Each reader is standalone and uses Python standard library integers. Run from the directory holding the readers. Replace the three directory arguments by the candidate data locations. All outputs should be fresh.

    python3 -IBS verify_scans.py blocks a.json
    cmp a.json verified.json
    python3 -IBS verify_live.py live b.json
    cmp b.json live_verified.json
    python3 -IBS verify_shared.py shared c.json
    cmp c.json shared_verified.json
    python3 -IBS common_gate.py b.json c.json > d.json
    cmp d.json common.json

The readers regenerate every row, reconstruct dyadic weights and omitted upper bounds with an independent scale, accumulate the triangular second moments directly, and rederive all endpoint caps. They check every prefix, earliest minimum witness, cell bound, and gate using exact comparisons. They depend on the analytical scalar envelope and residual region from the parent proof. The verification covers full query cells. Individual query words and all serialized moment bytes are outside these readers.

## Why the causal test follows

Write m for retained mass, U for the integer value sum and G for m times the unnormalized centered scatter. A rank-one positive semidefinite update makes G/m monotone under appends. Each ordered eigenvalue is monotone by the min-max principle. With H = tr(G⁸), prefix n and block end R, H_n / m_n⁸ ≤ H_R / m_R⁸. For each n the checker directly verifies

    K¹⁶ m_n⁸ H_R ≤ (‖U_n‖² m_R)⁸,

where K is represented in millionths. Thus the present-only test K¹⁶ H_n ≤ (‖U_n‖²)⁸ passes. Future endpoints appear only in an offline proof. Independent centering and tail comparisons hold at each current prefix. This is an implication for an unrounded power comparison. Rounding the trace root upward before an online comparison may require another proof.

The following simpler gate suffices for every checked live and shared row. All three tests use the current prefix and tail debit t in Q24 units.

    21¹⁶ H ≤ 5¹⁶ (‖U‖²)⁸
    ‖U‖² ≥ (48m)²
    t ≤ 1024m

Here m must be positive and the input, width and residual-region premises must hold. These inequalities yield K ≥ 4.2, mean norm at least 3 in real value units and omitted/retained mass at most 2⁻¹⁴. With the joint law bound the pre-cast error fraction is below 0.09. Including rounding and the discarded tail yields 7868186699/80253091840 < 1/10. This common rule is an exploratory corollary, distinct from the original gate.

## Widths

For the primary Q24 and live streams, m ≤ 2⁴⁰, absolute uncentered key-value moment ≤ 60·2⁴⁴, absolute second moment ≤ 2⁴⁸ and Q24 tail debit ≤ 2³⁹. For the shared case the per-row synthesized shifts are at most eight bits. Retained m ≤ 2³⁸ and the tail ledger is bounded by 2⁴⁷. Use nonnegative wide counters. On the measured shared streams the largest tail on an individual base bin is 3,520,117,637. This exceeds signed 32-bit range.

For the shared bins separately, the full-stream nonnegative retained mass M and weighted sum P of p = 60−j bound every earlier absolute centered moment by 16 max(M,P), and every second moment by 256 M. All fifteen base bins pass signed 32-bit guards. These maxima apply to the actual streams, requiring a guard for a different stream. Reversal of the key shift and anchor synthesis need wider intermediates.

G is positive semidefinite with entries bounded in absolute value by 2⁸⁸. The absolute row norms of G, G², G⁴ are at most 2⁹⁴, 2¹⁸⁸, 2³⁷⁶ respectively. Squaring and summing the 64 row norms bounds H by 2⁷⁵⁸. The 21¹⁶ comparison therefore fits 829 unsigned bits. This bound covers the simplified comparison, with arbitrary precision used in the offline verifier. The proof does not qualify compiled arithmetic or hardware throughput.
