# Independent checks of the bounded Orbit reader

**Result.** The numerical gate accepted 174 accurate answers and excluded 35 impossible ones in 245 method calls. Six calls exhausted the numerical budget. Thirty were outside the packet capacity. The remaining comparisons agreed with a separate integer calculation of the complete arithmetic invoice, power approximation, signed center, gate and delivered errors. The 209 successful comparisons count repeated evaluations of 49 physical settings. They are development controls.

## Verification

From the directory containing this file, use a verified private copy of the release and a Linux CPU with standard Python 3.12 or 3.13.

    set -euo pipefail
    sha256sum --quiet -c SHA256SUMS
    python3 -IBS check.py | cmp - receipt.json

The script reads four sibling source files by digest, then builds its own 22 synthetic wires from fixed constants. It reads no study data and requires no seed, external service, accelerator or extra module. It accepts the released layout or the private development directory. The checks use explicit exceptions even with optimization enabled. A CPython 3.12.14 normal run and a 3.13.5 optimized run on the shared Codex Cloud CPU, pinned to logical CPU 1 at nice 19, matched the same receipt. These checks were local to the study.

## The nearest word and a valid answer are different claims

The flip fixture uses a signed integer polynomial

    P(T) = ∏ (1 − T^u)
    u = (1,1,2,3,3,5,4,7,1,2,5,1,3,4,7,11,1,13,2,1,5,3,1,2,5,1,4,3,7,6,9,8,2).

For T = exp(1/512), the true perturbation T^−128 P(T) is negative because all 33 factors are negative. For T = exp(−1/512) it is positive. Construct the first lane around a midpoint of 64.25 ticks. Perturb this lane and a zero lane with the polynomial, and a second zero lane with its negative. All coefficients fit after distributing them across 2,048 bounded rows at 132 sites. The fourth lane is zero. The positive query's retained Q248 weighted perturbation is **+191** in the second lane, the opposite of the true sign.

| Query | Nearest and Orbit | Direct, Near and Relay | Orbit credits | Far credits |
|---|---|---|---:|---:|
| (1,0) | 3f00 8000 0000 0000 | 3f01 0000 8000 0000 | 10,526 | 7,870 |
| (−1,0) | 3f01 0000 8000 0000 | 3f00 8000 0000 0000 | 10,300 | 7,641 |

All five readers pass the exact 10% accuracy test in both rows. Each low-only output in that table changes one numerical word and two zero signs. Orbit recomputes at higher precision after observing a contact. For the two queries this costs more than taking the high path immediately. The cases were designed to find a disagreement. Their incidence does not estimate its frequency in a workload. The exploratory construction used a short greedy sequence of integer factor lengths to keep coefficient sums small. The receipt fixes the sequence, so neither the search nor the floating-point estimates used in its design take part in the proof.

An untriggered signed guard at F108 has a useful guarantee. The true coordinate scaled by 2^108 differs from the stored integer by strictly less than two. All midpoint boundaries and zero are integers on this scale. A crossing therefore requires distance at most one from a boundary to the center. The local spacing detects these neighbors, and no midpoint lies within two units of a change of BF16 binade. An exactly zero projected lane can return positive zero directly. The high path has no analogous final guard. Across the hand controls it matched the physical nearest words. That observation gives no universal guarantee for a near-contact high answer.

## Additional checks

- With the first 15 factors and zero anchor, moving only denominator ballast changes the 10% verdict without changing the nearest words. At (1,0), both poly15-0 and poly15-104 have nearest words 0000 8002 0002 0000. The former is feasible. The latter is strictly impossible. Both negative queries reverse the signs and retain that verdict difference.
- Tests include exact cancellation between distinct sites projecting to the same score, denominator-only rows, opposite signs, ties with both parities, tiny exclusions, and 350 additional arithmetic probes of the boundary gates. The probes include 34 intentional HOLD outcomes. These integer probes can lie outside the set of realizable physical centers.
- Strict381 at (15,1) needs 24,288 credits on Orbit and certifies an exclusion. Tie274 at (15,1) completes both precision stages in 22,896 credits. A 22 by 22 square uses 484 sites but only 337 projected scores at (15,1), reaching 22,506 credits. On spread558, the request (0,1) costs 6,549 on Orbit. The two dense projections exhaust 24,576 and correctly suppress all words. Near still delivers valid answers for both dense projections. At 559 and 2,048 sites the packet is unsupported.
- Every completed metered call repeated at its exact price, and 418 short-cap controls suppressed output and intermediate predictions. Thirty-four contract tests rejected altered fields, malformed wires, stale pins, same-packet input reversal and invalid requests. An imported method is associated with a receiver handle. The trusted in-process seal is an implementation precondition. An unpriced timing answer has no authority to bypass the cap.

## Independent arithmetic

The checker builds rational degree-256 Taylor intervals on nonnegative exponents with twice the first omitted term, taking outward reciprocals for negative arguments. The ratio after the first omitted term is bounded by 4/258. Scale by 2^1024. The script tests all 4,097 possible scores. It recomputes the full products, subtracts the exact omitted pieces on the high path and checks that both formulas are downward approximations. The largest certified upper bounds on relative loss are 91 / 2^248 and 162 / 2^672. These are upper bounds rounded outward. The signed means computed from physical rows use separate independent endpoint sums for each lane and special handling for exact proportionality.

Let the retained weight fraction be 1−δ with 0 ≤ δ ≤ ρ. Under true normalized weights, the standard deviation of a physical value in least-subnormal units is at most 2^133. That of δ is at most ρ/2. The ratio perturbation is thus bounded by 2^132 ρ/(1−ρ). For each path this is strictly below one center quantum. The jammed integer division adds less than one further quantum. Every reported box was tested for strict containment. To recalculate the gate, enumerate all 16 box vertices for the convex acceptance expression and separately bound nearest distance for exclusion. BF16 words in the independent calculation come from binary search over the actual finite lattice.

For the exact fixture with a constant target of 5 ticks, the *supplied* test vector 4.5 ticks has exactly 10% error. Moving that test word down by one step fails. A nearest vector has another property in this physical model. For nonzero target X in least-subnormal units its distance is at most 1 + ‖X‖/256. Equality at 10% would force ‖X‖ ≤ 2560/246, a nonzero nearest word vector Z, and ‖Z‖ < 12. Set A(T) = 2^126 Σ V_s T^s and D(T) = Σ c_s T^s using signed projected sums and counts. Equality would force the Laurent polynomial 100 ‖A−ZD‖²−‖A‖² to vanish at the transcendental number exp(1/512), hence identically. At twice the largest occupied score, if V_s is zero its coefficient is 100 c_s² ‖Z‖² > 0. Otherwise ‖2^126 V_s‖ ≥ 2^126 and ‖c_s Z‖ < 24,576, again making that coefficient positive. This proves equality is impossible for a nearest nonzero target on this model. The exact-zero target still requires the inclusive gate.

## Independent accounting

The checker counts numerical prices by formulas from independent unbounded products, signs and operand lengths. It includes floor-digit recovery, limb carries, comparisons, mask decisions, both attempted passes and the actual distinct ROM blocks. It compares these results with the original metered execution. This check does not reprice user-facing hashing, Python heap use, wire indexing, or the inherited tariff itself.

For J sites and P scores the common projection costs 11J−5P. On the high path, score decomposition and the two-limb product cost at most 24P. Ten dots cost at most 30P+4 because each first nonzero lane can incur a comparison and each skipped zero costs less than the displaced operations. Add 532 for public loads, 314 for merges and centers, 849 for the gate and six for optional dispatch. This gives 11J+49P+1,705, within the declared 1,706 reserve. The worst 381-site reserve is 24,566. The low path adds at most 20P+4 plus 260 public credits, four centers at up to 16 each, and a conservative 515 for rounding and the gate. With two passes this is below 11J+69P+2,600. The Direct fallback can recompute an exact-zero projection. Its initial work is at most 25J+4 plus four zero checks, loads, centers and the low gate. The exceptional projection costs 11J−5P plus at most 4P tests. The combined upper bound 36J+900 fits even at J=558.

The packet uses two header bytes and 110 bits per site, rounded up to a byte. At J=558 the 7,675 bytes need 15 visits. A compact high layout uses 4,097 slots of 12 bytes, up to 1,116 live-score bytes, 10,965 public-cache bytes and 4,096 temporary bytes, totaling 65,341. The Direct exceptional pass retires the low cache and can keep at most 7,680 bytes of summary instead. The loaded block map and decoded fields can reference the same bytes. These counts describe a possible packed layout. Python containers, audit traces and host timings are outside the compact layout calculation.

The first exploratory tie fixture used a signed remainder with unintended precedence and exercised two projected scores. The released tie fixture uses explicit parentheses and one projected score at (1,1). No reader or parent inputs were edited. This study qualifies no hardware or real model.
