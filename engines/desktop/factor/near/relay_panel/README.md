# Relay • independent scalar attention fixtures

Codex Cloud challenge author, Python 3.12.14, one core (1), nice 19. No GPU, candidate evaluation, or held-out seed selection. Prior published synthetic constructions informed the design. All coefficient arrays and wire images here were produced anew. The generator and table were sent to the experiment lead before disclosing cases. This is a local procedural separation. See the lead's freeze receipt for actual chronology.

## Freeze and intent

The only runtime inputs besides 32 supplied seed bytes are generate.py and adjacent data.json. The generator yields 48 streams with four queries each. SHAKE-256 supplies deterministic pseudo-random ordering, orientation, signed coordinate permutations, some query choices and ordinary data. Modulo draws are for variation. The design does not claim exact uniformity. Compare readers on identical bytes. Report feasibility separately from delivery, keep every previous gain and loss, and inspect all four members of each lift together. A lift changes key occupancy without altering any mathematical target. No thresholds were chosen using a reader's outcomes.

| Stream indices | Experiment | Interpretation |
|---|---|---|
| 00–15 | Eight pairs bracketing two 10% contacts, 256 keys, one to four active coordinates | One designated query per stream, with a mirror and two exploratory ticks |
| 16–31 | Four groups of four equivalent rational functions | Ordinary mixed values followed by cancellation orders 14, 18 and 21 |
| 32–40 | Three triplets with exact ties and opposite perturbations | Conditional rounding sensitivity can differ from feasibility |
| 41–47 | New ordinary, sparse, saturated, skewed and balanced streams | Supports 1, 2, 23, 31, 65, 129 and 257 |

All failures and passes have equal physical standing. The 192 requests are correlated diagnostics. Treating these as 192 independent population samples would overstate precision. In particular, the lift quartets contribute only 16 distinct mathematical requests across 64 physical calls. The generator seed leaves the calibrated shapes fixed up to symmetries and schedules. The midpoint experiment measures correct rounding as an additional diagnostic. A non-nearest vector may still pass the contractual 10% test.

## Constructions and checks

Let X = exp(q/512), D = sum X^k, and N = sum v X^k in integer value ticks. Work in least BF16 subnormal units Y = 2^126 N/D.

* In an endpoint pair, Y = lambda L up to a shared signed permutation. Each active integer coordinate of L is 1 through 4. The designated lambda values lie within 2^(-b)/16 of 10/d ± 2^(-b) for d in {9,11}. The successive tick magnitudes are 1, 2, 3, 4, 6, 8, 12 and 16. Depths b are 141, 92, 68, 46, 32, 21, 14 and 7. L is the nearest output on both sides. It passes exactly for 10/11 ≤ lambda ≤ 10/9. Outside, even the nearest vector fails. Decimal arithmetic in calibrate.py only proposes integral coefficients. The verifier obtains intervals directly from stored rows and requires opposite sides, identical nearest words, a common contact tick, correct masks and opposite feasibility.
* A 256-row base is repeated with eight shifts. This multiplies both N and D by the same positive sum of monomials for every real query. Starting with n in {8,15,23,32}, the four supports are n, n+7, 3n and 8n. A separate coefficient-by-coefficient cross-product check proves equality even under rearrangement, translation and repeated keys. Analyze changes to total work, abstention, classification and routing against occupancy within these groups.
* Midpoint triples have m in {32,16,8} rows per key. The first two base tick sums 514 and −518 divided by m sit exactly on neighboring BF16 midpoints. A signed product of differences shifts both. The third coordinate has mean 127.75 ticks and stays tied, and the fourth vanishes. Orders 10, 22 and 43 test increasingly small shifts. The verifier requires adjacent nearest words on two lanes, the correct even words at contact and a persistent third tie.
* verify.py encloses every exponential using the degree-192 Taylor sum with common denominator 512^192 × 192!. Since |qk/512| ≤ 4, successive omitted terms shrink by at least a factor 194/4. Twice the absolute first omitted term bounds the tail. Constant per-key ratios are checked by exact cross-multiplication. Endpoints are rounded outward to 448 fractional bits in Y, then to nearest-even BF16. Signed zero is kept for a nonzero negative underflow. For the nearest vector Z the verifier bounds the sum of 200 ZY − 100 Z² − 99 Y² using integer endpoints. A nonnegative lower bound certifies feasibility, a negative upper bound excludes every BF16 vector, and an ambiguous sign aborts. This independent offline witness has no claim on the readers' credit or storage budgets. External input mode checks ledger arithmetic and SHA digests. Seed provenance and any commitment to the ledger remain the caller's responsibility.

## Reproduction

Run from this folder, in read-only mode except for fresh outputs chosen by the caller.

    sha256sum -c SHA256SUMS
    taskset -c 1 nice -n 19 python3 -IBS verify.py | cmp - verify.log
    taskset -c 1 nice -n 19 python3 -IBS controls.py | cmp - controls.log
    taskset -c 1 nice -n 19 python3 -IBS verify.py /path/to/frozen/raw-directory

The last command reads streams.json plus streams.xz and writes its receipt to standard output. For optional coefficient replay, copy calibrate.py alone to an empty private directory, run it there with the same Python flags, and byte-compare calibrated.json against data.json. The analytic proposal basis shares difference factors with earlier work. These are generic polynomial tools.

The zero-byte-seed pilot generated 48 unique physical streams and 192 decisions, with 127 feasible, 65 impossible, four exact-zero requests and 60 exact ties counted by coordinate. These numbers describe only the pilot. No candidate ran. Four deliberate in-memory errors were rejected, then the restored data passed. The initial generator's sizing error is preserved in pilot0.py and pilot0.txt. No earlier artifact was altered. No claim about general attention, throughput or real V72 follows.
