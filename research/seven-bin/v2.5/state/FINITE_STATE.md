# What a fixed state can certify

This note treats deterministic online attention with an error limit of exactly 1/10 on each delivered vector. Its lower bounds assume mandatory delivery on every promised input, no rereading old keys, no free side channel carrying data, and no dependence on previous emitted answers except through counted state. A free clock, known stream length and arbitrary time-dependent transitions are allowed. Queries are external inputs. These are mathematical arguments with finite test support. No formal kernel replay, priority claim or hardware claim is made.

## A positive stream passes the center test but still needs growing memory

Take equal logits and scalar BF16 values from the alphabet {a, 1}, with a = 21/32. Embed the scalar in the first coordinate if needed. At each prefix the mean c lies in [a,1] and the variance is (c−a)(1−c). Thus

    c² / variance ≥ 4a / (1−a)² = 2688/121 > (22/5)²,

where zero variance gives an automatic pass. Cross-multiplication leaves the nonnegative square ((1+a)c−2a)². Every prefix satisfies both v2.4 center screens using its exact variance. Its score residual can always be zero. For these data the affine weight approximation is exact. BF16 output rounding is harmless relative to 1/10.

Even so, let W be the maximum number of reachable states at any layer on streams of length n. We claim

    W > (361/2662) n.

At time t, record the minimum and maximum counts of ones l_s, u_s among all prefixes reaching each state s. Define the staircase F_t(j) = max{u_s | l_s ≤ j} for every integer j ≥ 0. It begins at F_0(j) = 0 and equals t for j ≥ t. Appending a common symbol to all prefixes in a state shows

    F_{t+1}(j) ≥ F_t(j),
    F_{t+1}(j) ≥ F_t(j−1)+1   for j ≥ 1.

Set D_t(j) = t−F_t(j). A deficit can increase by at most one. It can increase only at j = 0 or at a strict jump of F_t, at most W positions combined because a staircase value comes from one state. Summing over all positions and all times yields Σ_j D_n(j) ≤ nW.

At the final layer, the two extreme mean values in each state have to admit the same approximate answer. Projecting onto the first axis if necessary, with d = 1−a,

    9(an + d u_s) ≤ 11(an + d l_s).
    D_n(j) ≥ max(0, (19/33)n − (11/9)j).

The sum of this decreasing ramp over nonnegative integers strictly exceeds its integral, (361/2662)n². This proves the claim. For n = 65,536 it requires at least 8,888 states, hence at least 14 bits. Storing the exact one-count and using the free clock needs at most ⌈log₂(n+1)⌉ bits for the count. The growth order is sharp for this class. It is a storage lower bound, with no claim about the running time per update.

For comparison, allowing arbitrary signs gives a direct d-dimensional bound for n = 2m. Consider binary-vector prefixes of length m with arbitrary coordinate counts j in {0,…,m}^d. A common length-m suffix of negative binary vectors can cancel exactly one such count vector. Hence every pair of different count vectors needs distinct state at m. There are (m+1)^d possibilities. This argument allows even real-valued outputs. A BF16-only rule can additionally encounter true targets too small for any representable answer.

## A finite-state observer that survives severe cancellation

A stronger structural assumption suffices. Use keys and values +e₁ and −e₁. Every consecutive pair, aligned from the start, contains exactly one of each in either order. Requests are allowed after **each individual row**, including odd incomplete pairs. There is no upper bound on the number of rows.

Let N = 2⁶⁰. Query labels (s,u) are exact, with s in {−1,+1} and integer 1 ≤ u ≤ N. They encode q = (s/2) log(1+u/N) e₁. The true softmax is therefore given by integer weights N+u for key s e₁ and N for the other. This exact label interface has 2⁶¹ distinct queries. A rounded floating-point query or s=0 is outside the proof. In particular, adding the zero query would produce odd-prefix means tending to zero, eventually beyond BF16 relative coverage.

Store a count m of complete pairs saturated at M = 16N = 2⁶⁴, plus a phase p in {0,+1,−1} for the outstanding row. These require 65 + 2 persistent bits. A proposed invalid pair is rejected. Any number of subsequent appends can be handled using the same state.

Write m below for the true, unsaturated pair count. In oriented coordinates x = s y₁ the unrounded answer is

    x = (mu + A) / (m(2N+u) + B),
    (A,B) = (0,0), (N+u,N+u), or (−N,N)

for no outstanding row, a favored row, or an unfavored row respectively. Here mu denotes m times u. For m < M, compute this ratio directly, then return BF16 rounded to nearest with ties to even. Every denominator is below 3NM + 2N < 2¹²⁶. Thus a nonzero target has magnitude greater than 2⁻¹²⁶ and the BF16 relative rounding cost is at most 1/256. Zero returns zero. It occurs on precisely the unfavored odd prefixes with m times u = N, giving 122 triples (m,s,u) across the two signs. A nonzero target one increment away can be smaller than 2⁻¹²¹.

For m ≥ M, ignore the outstanding row for the query and round the limit x* = u/(2N+u). The relative pre-rounding gap is zero for complete pairs and otherwise

    |x*−x| / |x| = 2N(N+u) / ((2N+u) |mu+A|)
                  ≤ (N+1)/(15N) < 1/14,

because |mu+A| ≥ 15Nu and N+u ≤ (N+1)u. The limiting value lies in the normal BF16 range. After rounding, total relative error is at most

    1/14 + (1+1/14)/256 = 271/3584 < 1/10.

The observer requires no numerical logarithm. The count and phase are the only retained stream information. Intermediate numerator and denominator magnitudes are below 2¹²⁶. Normalizing the integer ratio before BF16 division requires at most 134 unsigned bits since its scaled numerator is less than 256 times the denominator. These are analytical widths, separate from the object sizes of the Python reference and the arbitrary precision used in the checker.

The mechanism is bounded imbalance. The residual from an unmatched row can change the sign early, including exactly at zero. Past a known count it is small relative to the limiting signal uniformly in the permitted queries. Center screening alone gives no such future guarantee.

## Replay

Run from this directory with CPython 3.12 and the standard library.

    python3 -IBS barrier.py > check.json
    cmp receipt.json check.json

The checker exhausts all 65,536 schedules of deterministic two-state transitions at depth four. It directly verifies the staircase inequalities for all of them. None can always return a valid real answer on the positive alphabet at depth four. A separate BF16 reader enumerates neighbors by numerical order and verifies 8,134 requests, including all exact-zero triples, both sides of saturation, and pair counts beyond 2⁹⁹⁹. Seven malformed input controls and normal rounding ties are also checked. The universal claims follow from the arguments above.
