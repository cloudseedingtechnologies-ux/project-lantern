# EagerReuse • a matched all-address baseline

EagerReuse constructs the same 15,872-byte signed packet as Zero102 on every valid stream in the bounded scalar model. It pays for all 32 addresses during sealing. No later query choices enter the algorithm. It retains one public 1,328-byte array of generated Q656 steps and builds the direct Q250 rows anew. There is no Q250 ROM.

## API

Put this directory and the six original Factor kit modules on the import path. Use a trusted module path. The caller may import eager and use the following entry points.

- eager.seal(raw) returns packet bytes for one validated 20,480-byte stream. There is no charge instrumentation on this timing path. It uses relay, side and compact from the kit.
- eager.charge(raw) returns the numerical setup debit excluding initialization and later queries. It imports eager_meter lazily. eager_meter.measure(raw) gives the breakdown.
- eager.INIT_CREDITS is 1,316 per process. This includes seven for fixed scales and masks and 1,309 for the generated public tuple. eager.PUBLIC_BYTES is 1,328 within the existing 69,649-byte reservation.

Use the unchanged Zero102 query logic on validated packets. Authenticate archival comparisons separately against original bytes. The kit's reference receiver rebuilds its own input, so constructing it again inside a timed loop would charge an additional seal. The scripts in this folder measure setup only.

## Why the packet is unchanged

Group all physical rows by signed key. At occupied key j let d_j be the count and v_j the signed sum of one lane. For a signed address q the low weights w_j are strictly positive. The paired computation gives D = 2 Σ d_j w_j and N = 2 Σ v_j w_j. A candidate midpoint has t > 0 and sign s from N. The equality probe runs only when

    2^127 |N| = t D.

At this probe the per-key predicate is 2^127 s v_j = t d_j for every occupied key. A successful probe proves that all v_j / d_j are the same constant. Conversely, if all ratios are identical, every weighted ratio N / D equals that constant and this equality probe must succeed. Failure at any triggered probe therefore rules out constant proportionality at all future probes on the same lane. The test result depends only on the grouped data, even if another address has a different candidate. The implementation stores one initially unknown flag per lane for this seal and never infers proportionality from a single low estimate without the keywise check. No state crosses between seals. Four lanes require four bytes under the explicit three-state layout.

The high walk depends on the grouped rows, step and orientation only. A single call yields the denominator and all four signed totals. The midpoint stage never modifies these totals. On a sign request at the same signed address, the identical totals can be used directly. The local variable is created fresh even on switching signs at the same magnitude. A marked address still uses the original precise route. Direct Q250 rows, dual signed survey, mask, fields, threshold, widths, zero handling and padding stay fixed. The address bytes and all their query costs are thus identical to Zero102 under correct sealing.

## Debit and finite resources

Take the original setup model in setup5. It includes the 20,480 input comparisons, numerical mask and occupancy tests, every transition including empty keys on each high walk, magnitude checks, actual wide surcharges and failed branches. Four-credit ROM access is charged once for each of sixteen sequential Q656 step reads in an active seal. That step is used locally at the same magnitude until both orientations finish. A fully masked seal reads none. Each exact delta-zero call adds two scalar comparisons for testing the unknown flag and reading the result. The first such call still pays every keywise check. A failed probe pays every visited occupancy test and every performed comparison, up to and including the contradiction. The meter reconstructs the original omitted probe cost at each later call for an exact contrast. The production reader performs no omitted probes. Optional audit counters, dispatch, iteration, structural indexing, byte packing and host I/O are outside the numerical tariff.

Let A indicate that the stream is active. Write C for the sum of omitted key-test costs, V for the sum of avoided second high-walk costs, and F for the number of exact delta-zero calls. Each repeated walk credit includes traversal, keywise products and potentially wide recompositions. Before charging process initialization,

    Zero102 − EagerReuse = 1,245 A + C + V − 2 F.

Since F ≤ 128 A, savings are at least 989 per active seal. Inactive seals are unchanged. With the additional 1,309 process credits, two active seals suffice for a strict total reduction. One active input with no contacts, no repeated work and a fresh process costs 64 more. This is a numerical tariff statement only.

The active prefix costs at most 133,555 − 1,245 = 132,310 before handling individual addresses. An ordinary address costs at most 36 for low centers, 4 × 20 for contact screens, 4 × (6 + 3 + 1 + 2 + 39) for resolutions including the two flag tests, 86 for remaining sign work, and 17,460 for one shared high walk. The sum is 17,866. A marked address costs at most 17,680. The four actual keywise checks together add at most 4 × (257 + 6 × 257). Thus 132,310 + 32 × 17,866 + 7,196 = **711,218** is a conservative per-stream ceiling, separate from initialization and query work.

The original 351-bit multiplier and 991-bit setup result ceilings still apply. The only added numerical operations are comparisons of small state. Adding four flag bytes to the conservative 65,022-byte base scratch bound gives 65,026 bytes. The 16,448 bytes for two direct low rows are freed before the ordinary calculation and are sufficient for the retained high totals and intermediate work. In the worst case this already allows a simultaneous extra working copy of the sixteen public steps. The unchanged total logical reserve is 171,665 bytes. Physical Python heap, gathering, traffic and timing require separate measurement.

## Retrospective verification

On 1,846 existing stream occurrences, all 59,072 signed slots and all padding bytes matched both the archived Zero102 packets and the raw-built receiver. This includes 1,603 distinct streams across main and fixed cases. On 1,551 distinct main inputs, 1,465 active seals cost less, 86 fully masked seals tied and none cost more. The overall setup totals with a single initialization were 166,031,781 for Zero102 and 161,094,541 for EagerReuse, saving 4,937,240 or 2.974%. The largest individual setup before initialization fell from 403,777 to 242,560. On the 32-stream Side panel the corresponding totals were 5,400,394 and 3,949,102, a 26.874% saving. This is retrospective evidence on correlated synthetic inputs.

| Main change before initialization | Credits saved |
|---|---:|
| Step reuse after public reads | 1,823,925 |
| Repeated equality tests omitted | 2,912,016 |
| Twelve repeated high walks omitted | 209,136 |
| Added flag comparisons | −6,528 |
| Total | 4,938,549 |

A separate observer instruments the actual ordinary-path source with the preceding audit's AST probe and the same accounting conventions. It reproduced all 11,048,746 ordinary credits over 54,833 addresses across the 1,846 logged streams. This total includes 841,158 wide surcharges counted as operations. Observed ordinary multipliers and results occupied at most 341 and 802 magnitude bits. The inherited prefix and marked routes use the original setup audit. The ten invalid-input controls were rejected. Additional isolated tests exercise both states of the constant flag.

## Replay

Run from the initialized evidence root with the two retrospective records directories, unchanged Factor kit and setup5 folder. Replace the uppercase argument names with those paths. The first program verifies its CSV in memory and prints the deterministic receipt. Its exclusive --initial-csv flag was used only by the author.

    set -o pipefail
    python3 -IBS eager6/qualify.py PORT32_RECORDS FACTOR_RECORDS KIT SETUP5/setup.csv | cmp - eager6/receipt.json
    python3 -IBS eager6/observe_eager.py PORT32_RECORDS FACTOR_RECORDS KIT SETUP5 | cmp - eager6/observer.json

These checks use standard Python on one Cloud CPU at nice 19. The two checks took 34.378 s and 17.424 s on 3.12.14, followed by 35.775 s and 16.122 s on 3.13.5. Both replays matched the CSV and JSON bytes. The two stderr logs are empty. Each time includes independent audit work and is unsuitable as a receiver benchmark. There are no model or hardware qualification claims.
