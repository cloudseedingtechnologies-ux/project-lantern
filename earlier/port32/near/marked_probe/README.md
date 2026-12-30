# Port32 can lose the distinction between a deliverable and an impossible answer

These are post-score, synthetic, four-dimensional controls. They concern the scalar cross-page model only. Both specially constructed inputs force the frozen Port32 to HOLD at q=1. One permits a valid answer and one has no valid answer. Their whole 15,872-byte summary packets agree, including the other 31 addresses. Every raw row is legal. This restricts any decision procedure that receives just this packet, the common ROM and the query. The statement makes no claim about other summaries, extra proof information, or readers that can consult the raw stream.

## Reproduction

For a standalone check from the marked_probe directory, run these commands on a fresh private copy. Python 3.12 or 3.13 with only the standard library is sufficient.

    sha256sum -c SHA256SUMS
    python3 -IBS identity.py | cmp - direct.json
    python3 -IBS higher/check.py | cmp - higher/direct.json
    python3 -IBS geometry.py | cmp - geometry.json

The first Python command derives the full packets from the four raw inputs and proves the q=1 signs from physical weights. It needs only the supplied .raw and .port files under records. The second uses the two high-precision raw files plus identity.py. The third certifies finite-sensitivity diagnostics using those same files. The following two additional replays use the sibling comparison implementations and the original scalar intake already extracted in the parent project. Set pipefail when using a shell that supports it.

    python3 -IBS verify_pair.py | cmp - proof.json
    python3 -IBS higher/judge.py | cmp - higher/results.json

For fresh artifact generation the optional --init switch creates new files in an unused workspace. Omit it when checking supplied data. The comparison code invokes the original reader and the project's independent identity and budget checks. Both direct verification scripts use independent interval arithmetic. The Python 3.12.14 and 3.13.5 replays produced the same checked outputs on Codex Cloud, Linux Debian 13, affinity CPU 3 at niceness 18. The recorded times are for offline checks only. They include diagnostics and carry no inference throughput implication.

## Exact four-stream result

Each stream is 20,480 bytes. They are sequences of 2,048 little-endian signed 16-bit tuples (k,v0,v1,v2,v3) in [-128,128]. Set x=exp(1/512). In units of the least positive BF16 value, write

    D = sum x^k
    A = 2^126 sum v x^k
    Y = A / D
    K = (1,0,0,0)
    M = ||Y||² - 100 ||Y-K||² = 200 Y0 - 100 - 99 ||Y||²

The positive denominator and independent coordinate enclosures show 1/2 < Y0 < 1 and all other magnitudes below 1/2. Hence K is the unique nearest numerical vector, ignoring signed zero variants. Each nonzero component below 1 is measured in minimum quantum units. The nearest BF16 words are (0001,0000,0000,0000). A nonnegative M accepts K. Strictly negative M excludes every BF16 vector by coordinatewise nearestness.

| Stream | Closed interval for 2^256 M | Truth | Port32 | Other 31 Port32 reads |
|---|---|---|---|---|
| mass_yes | [829775351, 829775352] | YES | HOLD | 30 YES, 1 IMPOSSIBLE |
| mass_no | [-846445666, -846445665] | IMPOSSIBLE | HOLD | 30 YES, 1 IMPOSSIBLE |
| side_yes | [229863, 229864] | YES | HOLD | 31 YES |
| side_no | [-2806912, -2806911] | IMPOSSIBLE | HOLD | 31 YES |

These are integer enclosures. Division by 2^256 gives M in squared minimum quantum units. The relative margin 1 - 100 ||Y-K||² / ||Y||² is a different quantity, recorded as relative_margin_256 in proof.json. All four q=1 calls stop at 203 credits with the uncertainty reason. No budget denial, raw opening or delivered word is counted on these calls. The mass cases use the same complete packet. The side cases have distinct packets.

### Why the packets collide

The 256 active integer keys are -128 through 127. The two mass profiles d and e differ, while the tick sums over every key and value lane are exactly the same. Both profiles have total 2,048 and count entries in [3,69]. Let Pj be the product of (x^f - 1) over the first j entries in FACT from identity.py, a reuse of the earlier Lens32 factors. With key indices starting at zero,

    sum (e_i - d_i) x^i = x^35 P32(x).

The profile difference sums to zero, with absolute sum 2,192. It moves 1,096 records. At x=exp(1/512) that product is positive and very small. The exact weighted mass therefore increases, and every numerator stays fixed. This suffices to move the physical vector across the exact 10% boundary.

The independent byte reconstruction in identity.py uses the actual Q250 floor for every ordinary product qk. It verifies four active lanes and exactly two marks at -1 and +1. The header bytes are 02 1d 00 00 80 01 00. Thirty ordinary nine-byte records and two groups of four signed 29-byte fields follow. The marked computation uses positive Q480 steps through every unit gap in increasing projected-key order. Each signed field is the floor at F=226. All 509 occupied bytes and all padding bytes match. The shared SHA-256 is

    cb5c79d75ab058bbde0a89f29e708e364a4f77f7dc7c84b6d85df776d3a4d37b

Exact-target floors of all four q=1 coordinates also agree for every F from 0 to 229 inclusive. They first differ at F=230. The F=226 exact floors equal the deployed floors on both cases. Thus using an exact exponential in the same F=226 encoding would still leave an ambiguous vector at that address. The claim of equality for every address above is for the frozen encoding.

### Independent interval proofs

1. In identity.py use Q=2^704. For t=qk in [-2048,2048], bound exp(t/512) by a degree-224 Horner sum at scale Q, rounding every lower endpoint down and every upper endpoint up. For negative t the endpoints swap on multiplication. The first omitted term has magnitude at most 4^225/225! and subsequent absolute ratios are at most 4/226. Twice the first omitted magnitude is below 1/Q by the checked integer inequality. A one-unit radius covers the entire truncation error. The t=0 result is exact. Lower and upper floors agree for every required Q250 and Q480 lookup. For q=1 one instead sums the direct bounds to enclose Y and evaluates M in Q400 coordinates.
2. In evidence.py use q=1 only. Compute the first 122 terms exactly with common denominator 512^121 × 121!. Since exp(1/4)<2, an integer bound above twice |k|^122/(512×122) suffices in numerator units. Sum interval endpoints row by row, swapping for signed values, and bound ||A||² - 100||A-DK||² directly. No division enters the sign check. The two 256-bit margin enclosures agree byte for byte for each listed case.
3. verify_pair.py additionally runs the project's original independent evaluator and the original full packet checks on 4 streams × 32 addresses × 9 methods. It compares actual word delivery, signed box containment and decisions, then applies exact-, zero- and one-short-credit calls, totaling 3,456 budget controls, and rejects 180 changed-byte controls. Each initial call is in records/ledger.jsonl. These are 1,152 method events on only 128 underlying requests. All four q=1 queries are decided correctly by Beam32, Round32, Shelf32 and Swift. Root32, Deep32, Fold32, Lens32 and Port32 withhold on all four. The mass pair also collides under Root32, Fold32 and Lens32. Counting HOLD as a correct verdict here would be wrong.

## Construction and scope

The search used the known frozen method and previous finite-difference fixture. Starting from the first 32 signed differences, split the positive and negative parts into integer counts and add the same positive base to each. Keep the four grouped numerator polynomials fixed. The leading one is a finite sum of shifted products calibrated near 10/11. Adjust a smaller second component near the square root of the residual gate slack. Two still smaller components preserve all four active lanes. Distribute every integer coefficient by Euclidean quotient and remainder across the local count. The exact arrays are in candidate.json. row.py implements this deterministic conversion, and pair_seek.py records the exploratory calibration using the earlier Lens helper. The search uses approximate ordering. Only the separate integer verification establishes each verdict. The side controls instead tune a small secondary numerator on the original Lens32 row counts. Their construction is in form.py and discovery search in find.py. No data from a prospective scalar draw were consulted.

The exploratory scripts expect the current working directory to be this directory and the sibling contribution in ../lens_audit. They are unnecessary for verification. The startup error in history occurred when an outward unit was added to the exact zero-exponent result, which straddled a lookup floor. The direct verifier now uses exp(0)=1 exactly. A pilot initially imported a helper from the wrong path. The corrected version is kept for provenance. The transfer folder is a separate internally designed test, with its own SHA256SUMS and design. Nothing from that draw enters the four-stream report.

See higher/README.md for a distinct pair stressing the F330 gate and for the geometric qualification. These are synthetic constraints. There is no real-model result. V72 stays on HOLD, 407 remains quarantined and #426 stays paused.

## Single-command replay and late cases

From this directory, run the following after checking the enclosing release and SHA256SUMS.

    python3 -IBS replay.py
    python3 -IBS replay.py --full

The direct command runs every raw pair check, the cell sensitivity diagnostics and the transfer generator's zero-seed structural validation. It never draws a seed or consults transfer outcomes. Full mode additionally needs the surrounding frozen scalar project with the original upstream intake unpacked. It regenerates all nine-method outcomes and credit checks on 8 streams × 32 queries × 9 methods = 2,304 events. The test writes nothing to the project. Preserve this complete directory including its nested files.

The higher family and the two still closer late controls are separate. See apex/README.md. The matched transfer generator is input-only here. Retain its original SHA256SUMS and ../candidate.json relationship in the enclosing package. The terms public collision in its design mean the known development fixture within this project. All data remain private.

Recovery after interruption needs no reroll. Verify the source package, run the direct command first, then the full command on a fresh unpacked copy. Further work should require strict exclusions only with a valid nearest proof and preserve the distinction between uncertainty and failure. Do not merge these handpicked data into a prospective accuracy rate.
