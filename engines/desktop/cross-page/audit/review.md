# Independent scalar audit

Tested on Linux, CPython 3.12.14, one worker pinned to CPU 2. With the original `input/old` and `input/cobalt` trees, run from the parent of `audit/`. Add `--quick` to skip scale fixtures and omit `cmp`.

```sh
umask 077
export TMPDIR="$PWD/audit"
python3 -IBS audit/check.py input > "$TMPDIR/replay.json"
cmp audit/verified.json "$TMPDIR/replay.json"
```

## What changes the interpretation

* **A valid zero HOLD.** For degree 6 and query 16, repeat the page with 127 rows (−128,1,0,0,0) and one row (128,1,0,0,0) eight times. Append the same keys with negated values. All per-key sums cancel. H-Tight sees empty value support but its lower mass endpoint is about −1,939.62 in real units. It holds after eight attempts, 15 reads and 11,138 credits. In a separate metered check `max(dl,n << 122)` on nonconstant summaries gives a root YES at 949 credits. The two extra credits use exp(4) < 64 with Q128 weights.
* **Rounding can widen.** At degree 6 and query 1, use 1,024 copies each of (±128,1,0,0,0). Both readers deliver the same correct words. H-Tight expands each end of mass and first numerator by 227,328 Q128 units versus H-Stack. It rounds the divided difference before weighting. In 15,968 legal off-knot evaluations, 128 intervals exceed the original global enclosure after matching units, all at ±128. Using `D=R*W` and `W*c` throughout with `W=∏(128−g)` restores endpoint nesting in every case. This is an arithmetic diagnostic outside scoring.
* **Knots and sentinels.** Both grids have spacing 32 and lie within ±112. All 480 knot/degree/query cases step outward safely. Zero residual can coexist with a nonzero numerator at a knot. All 64 singleton-support knot queries passed the independent referee. H checks support before multiplying by the knot product. G conservatively unions support. Empty support is (129,−129). The reader treats any reversed pair as empty. Deliberately corrupting the pair to (2,1), or falsely claiming canonical emptiness, causes a false zero on a nonconstant fixture. These malformed controls violate the trusted seal premise. Bind the record to its rows and degree.
* **Pair distances.** The prospective generator rotates the second half modulo eight. Tags 7 and 15 encode the same permutation. Actual pair counts at distances 1, 3, 7, 8, 9, 11 and 15 are 4, 9, 42, 24, 28, 15 and 6.

## Sealing budget

Cobalt counts completed peaks only. Under its dense 5,140-byte convention, the last carry can keep the old peaks, a new block and a separate merge result live. This accounts for six blocks at 16 pages and fifteen at 8,192 before auxiliary buffers. Already thirteen peaks cost 66,820 bytes.

`frontier.py` packs each height h as 257 bins. Each bin uses 8+h unsigned count bits and four 16+h signed sum fields, rounded up once to a byte boundary. Hence 128·2ʰ rows and ±128 times that count fit, including the positive extreme. Occupied heights are the bits of pages processed. Decode one left bin at a time into the live right histogram. The final root stays in that 32-bit carry.

| Logical scratch in bytes | 16 pages | 8,192 pages |
|---|---:|---:|
| Packed peaks | 10,537 | 43,947 |
| Carry, page, output record | 6,932 | 6,932 |
| 54 signed 128-bit accumulators | 864 | 864 |
| 64 reserved 512-bit slots for indices, control and temporaries | 4,096 | 4,096 |
| **Total** | **22,429** | **55,839** |

The largest packed bin uses 132 bits. Root count 1,048,576 and signed sums ±134,217,728 round-trip. Exhaustive basis bounds require at most 59 signed bits for low orders and 81 for high orders and residuals, within the 64/96-bit fields. The payload is 448/508 bytes by degree, padded to 512. All 248 records across eight small trees match Cobalt byte-for-byte. All three large roots match independent global grouping followed by the supplied encoder.

Scale is root-only. The original 20,480-byte raw store and 31-record allocation do not cover 8,192 pages. Input, retained output, referee, test harness and Python overhead are outside logical scratch. Cobalt's scale kernel skips priority and tests only zero/nonzero words. The regular reader adds 25 credits, yielding 1,024 each for zero and 1,611/1,610/1,611/1,611 for signal. All eight outputs and enclosures passed the original independent referee.

## Formal scope

Source, registry and graph agree on 55 names. The graph reports 49 without choice and four V729 entries using only Quot.sound and propext. Six gate results are exported. The hypothesis scan is a separate seventh command. GateTests follow export. No Lean execution here.

V729 lines 78–88 show integer cancellation. Lines 136–144 and 164–172 assume monotonicity and endpoint bounds. Global nesting is a premise. Lines 345–351 show a finite encoder collision. Applying it to attention needs realizable prefixes, an opposite continuation, no other prefix information and completeness on exact zeros. For nonzero q, transcendence of exp(q/512) excludes a zero of a nonzero integer Laurent polynomial. Astra's PROOF.md §5 counts 10,275 bits under these conditions. The obstruction leaves multiple records, rereading and selective HOLD open.
