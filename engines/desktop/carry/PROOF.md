# From normalized means to a bounded integer comparison

For a physical output y let X = 2^133 y. The grid below the first normal binade has step one in X. A proposed BF16 vector maps to lattice points Z in these units. The identity

\[
 \|99X-100Z\|^2-100\|Z\|^2=99(100\|X-Z\|^2-\|X\|^2)
\]

makes a rectangular interval gate exact for a fixed proposal. Maximize the square of each affine term at its worse endpoint. Require the sum to be at most the right radius squared. For a strict exclusion lower-bound the distance of each interval to all grid points and upper-bound the target norm. An additional tiny-vector test relies on a proved nonzero target. Uncertainty gives HOLD. An exclusion is a proof of infeasibility and supplies no answer. Equality passes. No unsigned approximation to a difference of almost equal floating numbers decides a label.

## Review path

1. [Quartz](quartz_math/REVIEW.md) and [first vote](halo_math/REVIEW.md) cover the ordinary ratio, the two extreme cases and grouping. Group after projection. Exact lane cancellations can be detected by the coefficients of a polynomial at a transcendental argument. A direction with repeated keys and a zero weighted lane needs its own accounting.
2. [Carry](carry_math/REVIEW.md) screens by position. There are 12 header records with at most 46 addresses each and 19 extra records. For n flagged addresses let h = max(1,ceil(n/19)), W = min(64,floor(128/h)) and F = min(496,8W+12). Four previously jammed header fields now carry 20 low bits each on a flagged query. Together with the W-byte signed high quotient they represent a floor, including for negative numbers. The inclusion bound holds even if the retained proposals change. Check [the independent packet verifier](carry_review/verify.py).
3. [Split](split_review/REVIEW.md) revises only n between 1 and 38. Use compressed quotient and remainder information already inside the physical envelope. Read F = 522 with format code 65 and the same 64 high bytes. The signed two-stage floor shifts by 320 and 328. The squared comparisons use two limbs with explicit carries, high terms and low terms. Recompute from [independent code](split_review/verify.py) and [boundary controls](split_review/checks.py). Neither format grants an untrusted packet the authority to assert its own correctness.
4. With correct ROM, correct normalized grouping, legal inputs, matching packet, stipulated arithmetic and full budget, the sufficient gap from 10% is 2^-41 across the schedule. On the revised branch it tightens to 2^-519. The preservation proof gives verdict monotonicity from Carry to Split. It does not require word equality. From Quartz to Carry the argument covers at most 228 flagged addresses. The observed word matches over tested calls are stronger empirically and weaker in scope.
5. [Exact tagged margins](records/qpairs/pairs.csv) have denominator 10^200. Signed negative numbers refer to best attainable relative error minus 1/10. See [the raw-based second calculation](carry/quest_truth.py) and [receipt](records/qpairs/receipt.json). Signed zeros are preserved in the comparisons of recorded words. Use arbitrary-precision integer arithmetic when reading the CSV.

These are mathematical arguments backed by executable checks and independent CPU readings. Formal proof checking, compiler verification and cross-machine testing are separate tasks. All result and proof claims are restricted to their stated input domains.
