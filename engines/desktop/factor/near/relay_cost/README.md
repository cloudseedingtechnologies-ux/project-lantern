# Audit of the direct portable relay

The pinned reader generates its constants at sealing. It stores no exponential table. It uses the **direct signed row** method and a **fresh walk for each marked query**, even when both signs at one magnitude are marked. Shared-product timings and per-magnitude amortization do not apply to this implementation.

## Replay and scope

From the root of the full archived tree run

    taskset -c 4 nice -n 19 python3 -IBS near/relay_cost/check.py

The Cloud run used CPython 3.12.14 on Linux x86-64 with a single low-priority CPU. The script verifies [local files](SHA256SUMS) and [eight upstream pins](inputs.sha256), replays the [envelope checks](bounds.json) and reproduces the [observations](audit.json) byte-for-byte. Only standard-library modules are needed. The twelve synthetic [raw controls](controls.xz) have individual [pins](controls.sha256). They are deliberately selected development examples, independent of any later challenge. The optional construction routine in [fixtures.py](fixtures.py) uses earlier development sources and is unnecessary for replay.

- [cost.measure(raw)](cost.py) returns a JSON-safe ledger for one correct 20,480-byte stream. Its caches are offline review aids. It imports no producer code.
- [query.query(packet, q, cap)](query.py) gives the original corrected numerical tariff, ordered debit behavior and observations for a validated packet. Its floor is zero and its default cap is 24,576. The public portable receiver itself exposes only the full budget. Never grant authenticity to a packet through this observer. Bind against the original raw rows with Receiver first.
- [observe.py](observe.py) separately instruments the actual pinned arithmetic using in-memory syntax trees, runs the intact portable implementation, and extracts the original corrected meter and its gate functions from the pinned source. It never runs a challenge driver.
- [audit.py](audit.py) compares each setup operation category, checks packet equality, binds marks to a direct dot-product calculation, compares words and outcomes, and challenges both debit observers with budget cuts. This audit checks accounting and resource bounds. The numerical correctness of the upstream floors is established separately in the [finite constant proof](../slim_constants/README.md).

## Measurements

| Development control | Keys | Marked | Setup | 32 queries | Costliest query |
|---|---:|---:|---:|---:|---:|
| Zero | 1 | 0 | 31,761 | 32 | 1 |
| All groups cancel | 257 | 0 | 31,761 | 32 | 1 |
| Single key | 1 | 0 | 67,501 | 2,272 | 71 |
| Full span | 257 | 0 | 133,547 | 2,864 | 91 |
| Maximum occupancy with two marks | 257 | 2 | 168,743 | 2,740 | 95 |
| Six marks, balanced | 257 | 6 | 239,299 | 2,286 | 100 |
| Six marks, three lanes masked | 256 | 6 | 239,616 | 939 | 39 |

The six balanced marks were ±5, ±6 and ±7. Its setup cost included 105,984 refinement credits. For these 32 queries the combined cost was 241,585 credits plus up to seven once per process for constant initialization. This is why quoting query costs alone would be misleading. The largest observed setup multiplier and result were 343 and 983 magnitude bits. The corresponding observed query peaks were 503 and 1,006.

The two setup ledgers agreed in every operation category on all twelve controls. The sealed packets agreed byte-for-byte. All 384 physical calls agreed on returned words, routes and outcomes, with 335 deliveries and 49 strict negatives. The 354 ordinary and 30 factor calls spent 22,844 credits in total. Their maximum was 102. None needed fallback. The observers agreed on 1,536 physical comparisons at full, just sufficient, one credit short and zero budgets. All 17 invalid raw-input and altered-packet checks rejected as intended.

To cover rare branches separately, 18 abstract boxes were tested at every cap from zero to their first sufficient cost, giving 2,671 comparisons including 258 denials on a wide surcharge. Thirteen boxes invoked fallback, with four deliveries, five strict negatives and four unresolved. These are arithmetic controls without a claim of physical realizability. A denial returns HOLD without words. The largest abstract charge was 352.

## Setup tariff

The setup estimate uses the original numerical prices. Addition, subtraction, shifts, bit masks, absolute value, binary comparisons, maximum and bit length cost one each. Multiplication costs two and floor division eight. An operation adds two for any input over 511 magnitude bits or multiplication with summed operand lengths over 511. The instrument checks every observed result against 1,023 and every multiplier input against 511. Mask probes, occupancy tests and numerical validity checks are included. Short-circuited tests are charged only when performed. The threshold −128 is a fixed literal.

This model separates integer arithmetic from physical traffic and execution time. Type and byte-length checks, address generation, sign traversal, indexing, loop mechanics, interpretation, packing, raw input transport and the optional full 15,872-byte archive equality check are structural. Their elapsed costs are unmeasured. Initialization of the fixed binary scales and masks adds at most seven credits once. No numerical gate or predicted answer is computed during setup.

Let K count occupied absolute nonzero keys, P occupied positive keys, J all occupied keys and M marked addresses. For valid inputs the ledger gives

| Phase | Credits |
|---|---:|
| Validate all 10,240 ticks | 20,480 |
| Group counts and signed sums | 10,240 |
| Mask | probes + 5 + twice masked lanes, at most 1,041 |
| Generate 16 Q656 steps | 1,309 |
| Generate direct Q250 floors | 32,768 |
| Check magnitude and step length | 96 |
| Pair groups and form shifted zero-key base | 256 − P + 10K + 5 |
| Signed survey | 16(32K + 10) |
| Mark tests | 9×32 plus 3 for each reaching the second test |
| Ordinary centers | 36(32 − M) |
| Refine once per marked sign | at most M(9,473 + 257 + 30J + 20 + 220) |

The all-masked path stops after the first three phases. On other paths 20,576 check credits are exposed separately but included once in setup. Each pair needs two weight combinations, ten multiplications and ten accumulations before the ten final per-magnitude sums and differences. One marked sign needs every transition, including empty keys. The exact four-limb update plus initialization costs 9,473 for each of the 16 possible magnitudes. The four ratios each use 29 primary credits and at most 13 wide surcharges. Bounding M by 32, J by 257 and K by 128 gives **699,315 setup credits**. This ceiling makes no assertion that all maxima are simultaneously reachable. The separate 24,576 limit applies per query.

## Packed working memory

The raw stream occupies 20,480 bytes and the sealed packet 15,872. Keep the existing 128 descriptor bytes, 65,536 work bytes and 69,649 reserved public bytes in the original 171,665-byte envelope. The direct relay uses zero stored exponential bytes. At maximum occupancy, the following conservative schedule fits the work allocation even during optional archive comparison.

| Scratch | Bytes |
|---|---:|
| 257 grouped rows, one 2-byte count and four 3-byte sums each | 3,598 |
| 128 nonzero pairs, one index byte, two 2-byte counts and eight 3-byte values each | 3,712 |
| Sixteen 83-byte high steps | 1,328 |
| Two complete 257-entry Q250 rows, 32 bytes per term | 16,448 |
| 64 wide temporaries of 128 bytes each | 8,192 |
| Mutable output packet | 15,872 |
| Optional supplied packet in addition to the sealed copy | 15,872 |
| **Total** | **65,022** |

This leaves 514 bytes. The pair key magnitude fits one unsigned byte. Counts and signed differences are at most 2,048 in magnitude and value sums and differences at most 262,144. Each signed row contains positive weights and the second copy allows the list-to-tuple conversion. The generator finishes before the paired arithmetic. Each precise walk starts after releasing the row. The 64 wide slots can reserve 5 for binary scales and masks, 5 for the zero-key base, 10 for the survey results, 4 for prior centers, 16 for the ten high and low accumulators plus running weight, step and transition, 4 for new centers and 20 for operands, recomposition and ratio temporaries. Group entries and pairs can be read in place. The signed survey uses the same slots before refinement. A query uses a single 512-byte page plus the four centers, four words, up to four pairs of terms and gate temporaries, well within the same reusable space. These are packed logical allocations. Python object lifetimes, heap overhead and the separate offline audit caches were never measured as packed memory.

## Width and containment

The Q250 terms are below \(55\cdot 2^{250}\). Their paired sum is below \(56\cdot 2^{250}\) since the smaller exponential is at most one. Doubled mass and signed totals have lengths at most 268 and 275. Ordinary shifts by 228 fit 503 bits. Ordinary centers have magnitude at most \(2^{235}\). The earlier generator proof bounds its multiplier inputs by 335 and results by 669.

For an unrounded coordinate in least BF16 units, let the true normalized distribution be p and relative weight losses lie in \([0,\delta]\). Renormalizing the approximate mean changes it by the covariance of the value and the loss divided by one minus mean loss, up to sign. The standard deviations are bounded by \(2^{133}\) and \(\delta/2\). Hence the change is bounded by \(2^{132}\delta/(1-\delta)\). At Q250 the floor loss relative to the true term is at most \(64/2^{250}\). At Q656 the first multiplication by the initial scale is exact, giving at most \((2t-1)/2^{656}\) after t positive steps, at most \(511/2^{656}\) overall. Each step loses at most one scaled unit of coefficient and one of product, with all ideal growth factors at least one. The resulting mean errors are below \(2^{-111}\) and \(2^{-515}\) respectively. Flooring to F102 or F498 then permits a radius of two units at that fraction. A Q250 mark is below 16 in least BF16 units so its Q656 signed center has magnitude below \(17\cdot 2^{498}\). It fits 63 signed bytes.

The Q656 walk has weights below \(e^8 2^{656}<2^{668}\). With a 328-bit split the high weight is below \(2^{340}\) and high step below \(2^{329}\). Weighted high and low accumulators fit 351 and 339 magnitude bits for counts or 358 and 346 for signed lane sums. The recomposed positive mass D and signed numerator N are below \(2^{679}\) and \(2^{686}\) in magnitude. More sharply, a mark gives \(|N|<17D/2^{126}<2^{558}\). The shifted dividend \(v=N2^{312}\) uses at most 870 bits and its signed floor quotient k at most 191. The product with split D uses multiplier inputs at most 351 bits. Its recomposition equals kD and fits 871 bits. Mathematical floor gives \(0\le v-kD<D\), including on negative lanes. The final shifted remainder thus fits 991 bits. The two-stage result is exactly \(\lfloor N2^{624}/D\rfloor\). This bounds all setup multiplier inputs by **351** and result lengths by **991**.

## Query charges and guard geometry

Query debits follow the corrected meter exactly, including its arity adjustment, paid first attempt, secondary wide debit, and any further gate. The public q range check is outside that meter. Add three credits per valid call if separately charging one absolute value and two comparisons. The sign and magnitude used for addressing remain structural.

A nonzero mask complement means some polynomial of integer lane sums is nonzero. At \(e^{q/512}\) with integer nonzero q its value cannot vanish by transcendence, after shifting away negative powers. This justifies strict exclusion for a small unmarked box with every coordinate at most half a least BF16 unit. Otherwise the nearest rounding at ordinary center norm \(L\ge 15\) costs at most \(1+L/256\) in norm. With a box perturbation \(r=4/2^{102}\), the relative error is bounded by \((1+L/256+r)/(L-r)<1/10\). The two ordinary conditions cover valid unmarked cases outside the interval [1/4, 16) by the rounding bounds above.

For marked boxes set \(U=2^{498}\). Center nearest distance to the unit-spaced grid is at most U/2 per lane. Changing each center by at most two changes a fixed nearest proposal's squared distance upward, or the minimum squared distance downward, by at most \(2U+4\) per lane. Distance to the legal grid is 1-Lipschitz even across a tie. The squared center norm changes by at most \(68U+4\) per lane. Thus the full score change in the required direction is below \(4[100(2U+4)+68U+4]<1073U\). The factor products use operands below or equal to 22U and the accumulated result fits 1,007 bits. When the margin is inconclusive the fallback uses nearest grid values at most 17U. Its squared quantities use at most 171U in magnitude before multiplication, since \(|99x-100z|\le |x|+100|x-z|\le 67U\) for marked inputs. Ordinary fallback, if exercised on a gate-only control in the uncertain range, has smaller widths. The query-wide ceilings are **506 multiplier bits** and **1,014 result bits**.

Including mask tests and comparisons, ordinary costs at most \(21+4(18)\) and factor \(18+4(22)\). Fallback can add at most \(13+4(44)\) for the positive gate and \(5+4(22)\) for the negative one. The combined conservative ceiling is **388 credits**. A failed fallback remains unresolved unless strict exclusion was proved.

## Continuation and retained failures

The first independent low-floor enclosure crossed the exact grid at t=0. The explicit zero identity resolved it. The first syntax-tree observer used a helper name shadowed by a local variable. The initial control index had name and hash in reverse order. [Initial costs](first_cost.py), [observer](first_observer.py), [index](initial_controls.txt) and their logs are retained. These were reviewer harness issues. No receiver or prior evidence was changed. For the next comparison measure the amortized setup plus queries, separate archive-validation bytes, and report occupancy and marks with the figures. A lower setup estimate obtained by sharing marked walks would require a separately frozen implementation and replay.
