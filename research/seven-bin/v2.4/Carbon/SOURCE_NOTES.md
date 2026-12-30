# Source review for Carbon 439–443

The observations below are from the archived sources and independent Python arithmetic. No C++ binary was built, linked or executed. The new witnesses are outside Carbon’s logged datasets.

## High priority • packer carry near the smallest normal binade

In 439 line 317, the test `q_lsb > -1074` suppresses normalization when rounding yields a 53-bit carry at exactly the least scaling exponent. The next normal exponent is representable. Lines 337–339 mask off the carry and instead emit the smallest normal. This affects upward and nearest rounding of some positive values and downward and nearest rounding of their negatives.

Here is a normalized two-bucket FP64 example. The exact driver input is saved in `evidence/carry.json`.

- Set \(a=2^{-27}\), \(\mu=(1-a,a)\), \(v=((1+a)2^{-1021},0)\). Use one group, one coordinate, and all radii and shifts zero.
- In units of \(u=2^{-1074}\), \(D=1\) and \(N/u=2^{53}-1/2\). The downward product is `001fffffffffffff`. The upward value should be `0020000000000000`. The current condition produces `0010000000000000`, reversing the interval.
- Lines 1498–1506 average the reversed endpoints to \(3\cdot2^{-1023}\) after rounding. The two candidate residuals in units of \(u\) are \(-2^{51}\) and \(-2^{51}+1\). The radius expression selects zero. Since \(D=1\), the resulting proposal is also \(z=3\cdot2^{-1023}\).
- The modeled vertex test now has \(F_D=87,F_v=1117,Y=0,W=100X\). It passes M4 and therefore M5. The exact relative error is \((2^{52}-1)/(2^{54}-1)\), approximately **25%**. This is a source-model prediction of a false certificate. It is not a measured native or production failure.

In a new version, normalize whenever `sig == (1ULL << 53U)`, including the equality case at −1074. Reject nonfinite, reversed or non-enclosing intervals before constructing centers and radii. In the local signed rounding test, the old branch differed on 10 of 198 cases. Removing the guard matched all 198. Native replay should check repair behavior separately, including honest refusal if the outward squared radius is too wide.

## Exact variance needs an exact count conversion

Lines 1142–1143 cast the count to binary64 before outward division. With nearest-even, \(n=2^{53}+1\) becomes \(2^{53}\). Take one coordinate, unit scale, \(2^{52}\) copies each of +1 and −1, and one zero. This summary can be formed by 52 doublings of the (+1,−1) summary, followed by one append. Then \(A=0,C=2^{53},J=nC\). Downward rounding of \(J\) gives \(2^{106}\), yielding a reported lower sigma of 1. The true squared value is \(2^{53}/(2^{53}+1)<1\). See `variance.py`. Convert counts outward on each side, or give an explicit supported cap. Check count addition before append and merge.

## Evidence and complexity

- In 440 lines 217 and 221, M3b can pass using the alternate proposal while the saved output selector prefers the nominal proposal whenever M4 passes. All 15 M3b gains over M3 fall into that case. The referee at 441 lines 551–559 checks the stored nominal vector. Our reconstructed alternate vectors passed all 7,680 corners after matching 551/551 visible alternate vectors. Preserve both outputs and per-tier proof IDs next time.
- The 2,000 trial sets are nested on this dataset. The boundary batch has four M2 passes missed by M3, at zero-based indices 5, 7, 9 and 177. At index 12 the driver records false for M2 because G exceeds 14, and substitutes M3 for M4 when G exceeds 8. Distinguish a skipped method from a negative decision. The 64-bucket pass at 12 is excluded by 441's small-case enumeration cap. The independent quadratic bound certifies it directly.
- In 439 lines 1989–2016 the pairwise Gram loop accumulates a full coordinate dot product for every group pair. Its arithmetic cost is \(O(G^2d)\) unless the products are precomputed. Lines 2175–2226 upper-bound the circle by a tangent. This is a conservative estimate, not generally the exact optimum. The small-argument polynomial switches at \(b\le 1/2\) in 1260, despite different prose in 443. The candidate uses \(H_g^2/D^2\) in 1677, consistent with 443 and different from one nearby source comment.
- The 4-mode MXCSR probe compares a selected signature for four examples. Only O0 logs are in the archive. The complete compiler and hardware parity assertions remain Carbon-reported. The displayed dynamic scaling range in 440 lines 338–344 comes from a nominal probe, not a record of every vertex.
