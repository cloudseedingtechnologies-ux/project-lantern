# QStride • exact public restarts for the Q656 high walk

This is a post-reveal engineering experiment on synthetic scalar attention. None of its policies was in the locked five-way test. The original Branch102 packet, low computation, BF16 rounding, 10% test, gate, failure behavior and signs remain unchanged. We replace the specified 256-transition high walk with an exact alternative. The new and earlier panels supplied the design diagnostics. In particular, small query magnitudes were overrepresented in high calls. An untouched workload remains necessary.

## What to try

Use **Tail** if public storage or startup dominates. It removes unnecessary steps without additional constants. Use **First2** if small magnitudes are common and average work at short reuse matters. **First3** won for both complete panels under the stated initialization charge. Use **Common** to reduce the worst possible walk for all 16 magnitudes. The two goals give different recommendations.

From the extracted release root on CPython 3.12 or 3.13 with the standard library, run

    python3 -IBS qstride/check.py records
    python3 -IBS qstride/check.py records --full

The first command checks the input pins, fixed powers, geometry, public-image controls, ordered prefix totals and offline wiring. The full mode also recomputes all affected paid calls on both panels, matching the stored CSV bytes and receipts in memory. Logs and outputs can be redirected to a fresh directory outside the release. Neither command regenerates elapsed times. For a new observation use

    python3 -IBS qstride/speed.py records

The metered entry point is reader.py. Construct Program('First2') once, call its bind(raw) for each stream and call the returned function with the signed query and optional cap. The optional public archive and each optional packet are checked against exact local reconstruction. An archive alone is insufficient. Only call the low-level numerical functions on validated inputs and freshly initialized public tables. The trusted directory image is fixed in slots.bin. Every required dependency except the standard library is inside the release.

## What the measurements say

The comparison includes Branch102 setup and one complete public initialization per method per panel. New has 64 streams and 2,048 requests. Prior has 1,551 streams and 13,152 requests. The query ledger includes all 84 new and 786 earlier high calls per method. Ordinary and complete-mask requests never reach the replacement code. Their existing charges and outcomes carry through without replay in this extension. The main experiment validates their original evidence independently.

| Policy | Public bytes | Public init | New total | Prior total | New public read bytes | Largest query across both |
|---|---:|---:|---:|---:|---:|---:|
| Frozen Branch102 | 1,328 | 1,316 | 8,788,238 | 114,190,955 | 164,672 | 23,418 |
| Tail | 1,328 | 1,316 | 8,697,690 | 113,890,511 | 164,672 | 23,388 |
| First1 | 22,748 | 10,761 | 8,455,453 | 109,632,797 | 643,640 | 23,380 |
| First2 | 44,168 | 20,206 | 8,261,622 | 108,645,276 | 886,568 | 23,380 |
| First3 | 65,588 | 29,651 | 8,236,357 | 108,492,943 | 902,192 | 23,348 |
| Uniform6 | 57,776 | 150,068 | 8,527,750 | 112,809,686 | 344,264 | 22,044 |
| Mixed | 68,864 | 150,364 | 8,291,667 | 108,623,339 | 909,920 | 22,708 |
| Common | 69,624 | 189,516 | 8,474,098 | 111,595,735 | 749,712 | 20,373 |

Public read bytes count the query loads only. Complete high-call costs including unchanged arithmetic declined on all 6,090 policy and request pairs. The exact centers, proof decisions and signed words all agreed. The higher public startup can still lose. New ordered prefixes at one query per stream cost Uniform6 an extra 104,662 and Common an extra 131,986. These two did not pay back until prefix seven. First2 saved 51,044 at prefix one and 158,599 at prefix four. See prefix.csv for all 32 horizons. Each horizon includes one startup. The repeated prefixes are dependent.

A separately charged offline cost matters for Common. The released public wiring is fixed, fits in its own directory, and was chosen from the grid without looking at stream contents. Its one-time greedy design estimate is 2,692,502 numerical credits. Rebuilding that design for each panel reverses Common's arithmetic savings to **losses of 2,378,362 and 97,282** on new and prior. This work is separate from reading the fixed wiring and regenerating all numerical content at each startup. The other policies need no learned wiring. See design_cost.py for the exact additions, comparisons, slot counters, products and shifts used in the estimate.

## Exact walk and limits

Let Q = 2^656, B = 2^328, a be the frozen step for the query magnitude, and

    w[0] = Q
    w[t+1] = floor(w[t] a / Q).

For the signed physical key k use t = 128+k or t = 128−k according to the query sign. Every arm returns the exact w[t] to the same two-limb accumulation. In particular w[1] = a. For inputs hB + l and uB + v the transition forms

    h u + floor((h v + l u + floor(l v / B)) / B).

Split this integer back into limbs. All intermediate limbs are below 2^340 since w[t] ≤ Q exp(8). Each multiplier operand has at most 340 bits and intermediate products have at most 680. The 511 and 1,023 limits thus hold in this replacement. All other operations are the original ones. The numerical tariff charges at most 37 per transition, six for splitting a, four per public fetch, and a further credit for each ordinary test, subtraction or small correction. The explicit finite check gets 9,472 for the original high walk in all 16 rows. A complete walk and the two-limb summation are different charge categories.

- Tail starts at w[1] and stops at the last occupied position of the oriented stream. Even on a dense stream this costs at most 6 + 1 + 255 × 37 = 9,442.
- First1, First2 and First3 store every weight w[2] through w[256] for the stated first magnitudes. Each stored coefficient has a 43-byte upper limb and 41-byte lower limb. For those magnitudes they use one probe, at most one orientation subtraction and at most one load per occupied key. The remaining magnitudes use Tail.
- Uniform6 stores every sixth coefficient for all magnitudes. Mixed combines First2 with every twelfth coefficient elsewhere. Each block is visited backward until the last occupied position. Empty blocks are skipped. Other blocks start at their exact public anchor or at w[1], then advance until that position. With r positive anchors the conservative ceiling is 6 + 255 + 4r + 37(255−r). Occupancy probes are charged. Routing fixed by magnitude, loop bounds, array addressing and field packing use the structural convention of the main study.
- Common chooses 618 products m t where m is a query magnitude. In each of 618 rounds it favors rows with the fewest selections so far. A product scores the sum over its eligible rows of 2^(255−row hits). A tie uses first appearance in magnitude-major then position-major order. This gives each magnitude at least 141 hits. The fixed directory uses 16 × 256 entries of four bytes. Each entry contains a ten-bit slot and a signed 22-bit correction. The 618 two-limb words, directory and 16 steps together occupy 69,624 bytes. There is no second resident directory. The structural slots are expanded into final entries in place at startup.
- Two chains with the same product m t need not have the same w[t]. For Common the first occurrence supplies the stored h and l. At each other occurrence the builder proves the upper limbs equal and stores the exact difference of the low limbs. All 1,716 repeated positions needed nonzero corrections, the largest magnitude being 251,717. This is a finite verification on this grid only. Shared products without these corrections do not preserve the original calculation.
- The Common query walks positions backward from 256 to 2. A needed anchor supplies its two limbs with the signed correction. A needed non-anchor enters a pending list and marks its predecessor as needed. Reverse the pending list, then use the original recurrence in increasing order. Induction from either w[1] or an exactly restored anchor gives the desired word at every occupied key. With H available anchors the upper price is 6 + 255 × (1 + 4 + 1) + 37(255−H) + 5H ≤ **6,459**. This pays each activity test, directory fetch, slot test, anchor fetch and correction. The worst walk falls by 3,013. All query costs outside the walk remain unchanged. The non-high path is unchanged.

All variants keep the 171,665-byte logical reservation, including a 69,649-byte public partition, and the original packet. High slots take at most 257 × 84 bytes. Flags use 257 bytes and pending positions fit 255 bytes using t−1. Replace the original dense power array in working space. Iterate the result positions rather than copying data. The Python implementation is a reference. Host objects, validation copies, provenance logs and independent exact arithmetic use additional physical memory. The reported byte bounds describe a packed realization. The model counts loaded bytes and arithmetic separately.

## Verification and controls

The full-product integer oracle in finite.py computes floor(w[t] a / Q) without split limbs. Each policy was checked on 8,224 singleton positions, all dense traversals and 160 sparse patterns. The synthetic dense coefficient arrays in this oracle are arithmetic tests, not physical input streams. The archived physical comparisons reseal the actual streams, confirm their packet digests, and compare the original and modified metered programs with the exact same output gate. The meter substitution uses a private function environment and never edits or installs another module. Each policy repeats one high call per observed stage and sign at exact price, one credit short and zero. Short budgets withhold all words.

In the controls, increasing the signed correction at t = 39 for demand04, q = +2, from 26 to 27 changed the integer denominator by exactly one. With binding deliberately bypassed the resulting box, decision and words remained equal. Program rejected the changed archive. This demonstrates why checking only output does not establish computational identity. Each policy also rejected nine malformed or mismatched inputs.

## Host timing

Nine serial, rotated rounds ran under CPython 3.12.14 on low-priority CPU 3 in Codex Cloud. All 2,048 outputs were rechecked per arm and round. Exact table bytes were compared before measurement. The original Demand timing records initialization separately. This extension's cold batch includes constructing public constants and direct tables, sealing 64 streams and issuing all calls. It excludes the independent checks and arithmetic instrumentation. It starts in a live interpreter. These are local timing observations, with no GPU, production workload or hardware throughput claim.

| Policy | Median public startup ms | Median 84 high calls ms | Median cold CPU ms | Cold CPU range ms | Median cold wall ms |
|---|---:|---:|---:|---:|---:|
| Frozen | 0.035 | 39.677 | 397.971 | 392.949 to 406.462 | 398.188 |
| First2 | 0.577 | 32.976 | 393.367 | 385.034 to 395.509 | 393.898 |
| First3 | 0.758 | 32.189 | 390.339 | 387.305 to 394.854 | 390.807 |

The full-batch ranges overlap. More public traffic accompanies the lower query charges. A fresh study should choose the policy and traffic objective before drawing test data.
