# Independent physical and interval checks

This note concerns only 2,048 synthetic rows with six integer ticks in [−128,128] and a nonzero signed integer query (a,b) with |a|+|b| ≤ 16. The physical target is the direct weighted average of the four values divided by 128. The exact decision applies to the returned finite BF16 words. The independent checker uses wider, unmetered integers offline.

## 1. Direct physical bounds

For score s = ax+by define w = exp(s/512). Every integer s lies in [−2,048,2,048]. The degree-300 Taylor polynomial is evaluated at s/512 with integer numerator and fixed denominator 300! 512^300. The ratio between consecutive magnitudes beyond the first omitted term is at most 4/302. Therefore the absolute tail is less than

    2 × 4^301 / 301! < 2^−1152.

The program checks the last inequality by integer comparison. Let W be the floor of that rational polynomial times 2^1152. Then |W−2^1152 w| < 2 for every score. The table is checked for positivity, finite growth and strict monotonicity. Its audit digest concatenates the 4,097 integers in signed-score order, 145 little-endian bytes per positive integer.

For each of the 61,499 requests the implementation forms exact W-weighted sums D and N over full six-field row values, merging identical whole rows only. Let X be the true target of one coordinate in units of the least BF16 magnitude 2^−133. Then |X| ≤ 2^133. Perturbing the 2,048 weights individually gives

    |D X − 2^126 N|
      ≤ 2^133 × 2 × 2,048 + 2^126 × 128 × 2 × 2,048
      = 2^146.

Since W > 2^1146 everywhere, D > 2^1157. Taking the signed floor of (N × 2^(126+960)) / D and adjoining a radius of two encloses 2^960 X. The bound covers the ratio error and the final floor. There is no floating-point step in this test.

Each endpoint is rounded independently to nearest BF16 with ties to even. A strictly negative underflow keeps its sign. Exact equality to a candidate rational value is proved when the endpoint words differ. For this exceptional branch, regroup the original rows by exact signed score. With c_s rows at s, numerator sum V_s, and unweighted total V, check

    2,048 V_s = V c_s

for every occupied score. If true, X equals 2^115 V exactly, including zero. A failed cross-product test with disagreeing endpoint words is an unresolved case and stops the audit. A lane with all its original ticks zero has value exactly zero without any exponential approximation.

## 2. Testing the actual output

For decoded words Z and endpoint intervals [l_j,h_j] at common integer scale, define

    G(X) = 100 Σ (X_j−Z_j)^2 − Σ X_j^2.

G is convex separately in each coordinate. Summing its larger value at each pair of endpoints gives a sound upper bound. A nonpositive bound certifies the returned vector, including equality. A lower bound uses 100 times the sum of squared distances from each Z_j to the respective interval minus the sum of the larger endpoint squares. A strictly positive lower bound excludes the given vector. On a proven nearest vector it excludes every finite BF16 alternative since rounding minimizes distance coordinate by coordinate.

If an equality cannot be settled by these bounds, the offline reference can clear the exact denominator and test whether all coefficients of the resulting Laurent polynomial vanish. It never guesses a sign from an unresolved interval. None of the 61,499 historical requests required this last branch. The algebraic equality controls exercise the scalar inequality directly. They do not claim to test all possible polynomial identities.

The checker compares the physical nearest words and feasibility to the archived ledger. It separately tests each nonempty delivery using that delivery's actual decoded words. This is why the 1,020 numerical departures from nearest are retained even when all 1,020 deliveries pass.

## 3. Packet reconstruction

For each original 15,872-byte Split packet, read the 544 admissible signed pairs in lexicographic order. There are twelve header pages, with up to 46 entries each. Recompute each page's count prefix, mode and storage width using the recorded preparation data. Validate every assigned address and all unused bits or bytes covered by the layout. For ordinary entries decode the four signed twenty-bit fields and their shared scale-dependent uncertainty. A positive zero mask is accepted only for a proved exact zero in the physical interval.

For flagged addresses, find the tail from the local ordinal and prefix. Recover signed high integers from their fixed byte fields. Append the twenty low bits from the header in each lane. The stored interval has radius two at the corresponding fractional precision. Check each scored physical interval against the decoded packet field using integer shifts. The archive contains 57,957 ordinary entries scored, 3,215 older carry-format tails scored and 327 split-format tails scored.

For both formats compute a nearest vector at the stored center. The original answer policy canonicalizes numerical zero to positive zero. Its signed-zero diagnostic is kept separate from the physical tie convention. After applying the positive test above, the strict lower test needs a bound on distance to every BF16 vector. The stored interval in each lane is symmetric about its center. A nearest word to the center minimizes the distance to the whole interval, because this distance is the nonnegative part of the center distance minus the radius. If every endpoint fits within half of a least subnormal, numerical zero is a nearest vector and any proved nonzero target must be excluded. Every observed decision and every delivered word agreed.

The optional full-source check compares the archived event digests, predecessor ledgers, Split bills and packet addresses to the independent decoding. It computes every bill as the dot product of the published tariff and the recorded operation counts. This verifies the consistency of reported counts and amounts. A separate instruction-level instrumentation study is needed to prove the counts capture every executed operation.

## 4. Reproducibility boundaries

The replay runs on synthetic input under ordinary CPython using standard-library integers. It checks the 68,000 packet positions structurally. Only the 61,499 scored positions are evaluated against the physical target. No unrecorded decision is counted. The fixed archive and the separately verified source manifest are the trust anchors for this subset.

The output transcript for each stream hashes every ordered input identifier, signed query, projected support, event identity, delivered vector, packet proposal and independent numerical interval. The aggregate digest also includes the original panel, pricing, stream coverage and individual transcript hashes. The canonical encoding is sorted compact JSON with one final line feed per record. It is specified by verify.py. Intermediate numerical intervals are regenerated to avoid storing large duplicate ledgers.

This is an independently coded consistency and mathematical replay on one shared Cloud host. No formal proof assistant, third-party attestation, general-model extrapolation or hardware performance claim is implied.
