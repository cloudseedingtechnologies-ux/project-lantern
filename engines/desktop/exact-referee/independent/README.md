# Independent rc1 check and boundary probes

These two CPU-only programs use Python standard libraries. In a new work area set MAIN to the original Desktop rc2 Evidence.1 ZIP, NEWZIP to the separate V72.3 ZIP and REF to the Desktop exact referee source. Both archives are read only as data. The first program imports no project code. The second runs the supplied Python numerical referee after matching its SHA-256.

```sh
set -eu
umask 077
work="$(mktemp -d)"
python3 -IBS second.py "$MAIN" "$NEWZIP" "$work/replay.json"
python3 -IBS edges.py "$REF" "$work/stress.json"
cmp replay.json "$work/replay.json"
cmp stress.json "$work/stress.json"
```

CPython 3.12.14 and 3.13.5 on Codex Cloud produced identical JSON files. No native, GPU, captured observer, or model execution. The data set is synthetic. The arithmetic and source were known before these checks.

## Independent method

The signed BF16 words are decoded by exact widening through binary32. Direct rational dot products retain every nonzero query coordinate. The 618 frames are each checked for support on at most one value axis. All 64 proposed words still enter the norm. For a nonnegative score gap g below 1,200, the decimal argument is checked for exact representation, then the adjacent decimal numbers on either side of the correctly rounded 192-digit exp(−g) result bound the weight. For larger gaps, positivity and e > 2 give the interval [0,2⁻¹²⁰⁰]. This method uses Python Decimal.exp's correctly rounded contract. It avoids replaying the main referee's integer series or exponential polynomial.

The weighted numerator and denominator are enclosed separately by rational sums. The four endpoint ratios enclose the active target coordinate y. For returned axis value z and squared off-axis norm C, define P(y) = 100((z−y)²+C)−y². Then P ≤ 0 is the exact threshold condition. By convexity the interval endpoints give the maximum. The minimum occurs at 100z/99 clipped to the interval. Every return separates. No prior result table enters this decision.

For the reporting model the program rounds the score operations in sequence using binary64. Both exponential enclosure endpoints are required to give identical binary64 values. The threshold model uses the serial squared norm and error formulas under gradual underflow. This is a counterfactual applied to the earlier rc1 returns. The 864 misses at 144 indices all return zero despite a strictly nonzero target smaller than 2⁻⁵⁴⁰ in magnitude. In 720 cases a nonzero computed reference survives while its square becomes zero. In the other 144 the reference itself is zero. No real-engine failure follows from that comparison.

The raw_votes_sha256 field covers compact ASCII JSON of the ordered triples [SHA-256 of raw LF-terminated return line, exact classification, model classification]. ordered_raw_hashes_sha256 covers the ordered concatenation of the 864 raw 32-byte hashes of the missed records. Both digests agree with the separately generated serial.jsonl. No refusal is a delivery.

## Edge controls

All 65,536 BF16 words, 255 format and exponent-limit cases, 108 exponential intervals at six precisions and eleven exact-threshold controls were checked. Every finite BF16 word round-trips in value, including signed zeros regarded as numerically equal. For equal weights on 9 and 11 the proposed 11 is exactly at 10%. Moving only the score of 11 up or down by 2⁻²⁶⁶ makes the classification strict. For the far-gap tests, a positive but tiny weight at score −65,536 perturbs an otherwise constant target of 10 toward 9 or 11. Its direction alone resolves the boundary. An additional 2⁻¹⁰⁷⁴ on an inactive coordinate also flips a boundary pass. For target (6,8) and proposed (6,9), the next representable value above 9 fails while 9 and its predecessor pass.

The scorer is bounded. A precision or distinct-score HOLD is inconclusive. Accuracy of a supplied final vector does not establish request association, acquisition route, rounding history, budget coverage or proof applicability.
