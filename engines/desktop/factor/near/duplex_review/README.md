# Independent Duplex498 and Sign498 review

**The two layouts have identical decision coverage at full budget on correctly sealed streams. Successful words can differ.** Both keep earlier conclusive results from Guarded, Extra338, Reserve and Refill498 under the assumptions below. This result does not prove that every physical request receives a verdict. An inconclusive request remains HOLD.

The only new reader source consulted was [the design contract](../duplex/SPEC.md), SHA-256 bd75de66983d14b09326410a960e75622bdba7fe8c00ddaca993002eb507c487. The [Refill contract](../refill/SPEC.md) has SHA-256 8fce5a796ed3c92da00cb60d032fae3147dcb478af09908ff9bf873f4c208249. No new candidate implementation, output panel or pricing log was consulted. The tests below are reference predictions and can be applied independently to actual packets.

## Replay

Run from the project root in a clean copy with an authorized CPU core. The reference run used CPython 3.12.14, standard library only, CPU 3 at nice 19 in the Linux Cloud environment.

    taskset -c 3 nice -n 19 python3 -IBS near/duplex_review/check.py

The check is self-contained. It verifies the local manifest and regenerates [cases.json](cases.json) and [proof.json](proof.json) in memory. Keep additional logs outside this directory. [duplex_ref.py](duplex_ref.py) exposes layout(raw, packet, rom, kind) for kind Duplex498 or Sign498. A valid result maps each signed q to ((centers, fraction, radius, mask), visits), with 1-based record numbers. A discrepancy raises ValueError. Call table() to obtain the independently regenerated ROM. Center coordinates are integers in units of \(2^{-133-F}\). A masked lane is exactly zero. The caller must bind raw bytes separately since distinct physical streams may have the same packet.

## Findings on selected synthetic controls

[The fixtures](fixtures_local.py) use the finite differences from the Lens, Port32 and Trim safety controls, both signs, interior and endpoint holes, all 16 masks, exact group cancellation and signed limits. A further shifted family with coefficient polynomial \(x^{20}(2-x^{22})\prod_{i=1}^{35}(x^{f_i}-1)\) gives marks at −13, +13, +14, +15, +16. Its reflection puts four marks on the negative side. These exercise the second overflow record and the change of sign. The more general count argument below covers additional shapes without asserting their physical attainability.

| Quantity | Duplex498 | Sign498 |
|---|---:|---:|
| Physical streams × signed addresses | 29 × 32 | 29 × 32 |
| YES | 528 | 528 |
| Strict exclusion | 400 | 400 |
| HOLD | 0 | 0 |
| Marked | 100 | 100 |
| Second record needed | 0 | 54 |
| Delivered vector different from physical nearest | 3 | 3 |

[The replay](exercise.py) creates the two wire images from physical rows independently of the decoder's grouping and addressing. It checks each box against a direct exponential enclosure, nearest words, exact corners and the strict exclusion rule. All 89 malformed examples were rejected. They include header, sign order, centers, masked or unused bits, padding, length, ROM and input-domain changes. During initial development an outward interval straddled the exact floor at exponent zero. The reference handles that case by the identity \(\exp(0)=1\).

All six changed deliveries came from [the two earlier near-midpoint streams](../port_audit/README.md). In lane zero Duplex returned 0x3e80 and Sign returned 0x3e81 throughout these six cases. Every remaining lane was zero. The independently closest lane-zero word was

| Stream | q = −1 | q = +1 | q = +2 |
|---|---|---|---|
| mid_0 | 0x3e80 | 0x3e81 | 0x3e81 |
| mid_1 | 0x3e80 | 0x3e80 | 0x3e81 |

The Q250 rational lies just above a BF16 midpoint, and flooring at F102 places it on the tie. Nearest-even then chooses the lower word. The ordinary Port32 code preserves the Q250 side by jamming. Both answers meet the inclusive 10% criterion. The true side can differ from the Q250 side.

## Record, precision and width bounds

Duplex stores 32 slots of \(2+4\cdot63+2=256\) bytes in records 1–16. Sign stores \(a\) active lanes at ordinary stride \(\lceil18a/8\rceil\le9\). A root with \(n\) marks uses \(4+(16-n)\lceil18a/8\rceil+252\,[n>0]\le391\) bytes. Remaining marks use \(\lfloor n/2\rfloor\) extra pages since the root takes the first. The two runs start fresh. Two roots plus at most eight pages per sign give at most 18 assigned records. [The finite checker](proof_checks.py) verifies all 4,336 mask and count combinations, allowing only zero marks for a fully masked stream. Unassigned bytes and bits must be zero, including the unused packet suffix through byte 15,871.

The direct ROM uses degree 192 at scale \(2^{704}\). For \(|x|\le4\), the Taylor remainder is bounded by \(55\cdot4^{193}/193!<2^{-704}\). Directed Horner endpoints enlarged by one unit agree at Q656 for every nonzero argument on the grid. An independent rational polynomial with twice the first omitted term also gives the same floors. Right shifts produce the Q250 and Q480 constants. The complete 69,649-byte table, including parity sums, differences, ranks and padding, has digest 6e5f22d611ec3c28f723b5690540acfb2edb210d789998ffa0670413d3fdaa09.

Write Y for the true mean in least BF16 units. Row ticks have magnitude at most 128 and the conversion factor is \(2^{126}\). At Q250 a weight exceeds \(2^{244}\) before flooring. Centering the exact mean difference at the approximate mean bounds each component error by \(2^{134-244}=2^{-110}\). The direct offline Q656 truth calculation similarly has error below \(2^{-516}\). For the marked Q656 recurrence the cumulative relative loss is at most \(512/2^{656}\) over all 256 steps, including empty keys. Its coordinate error is below \(2^{-513}\). Thus floor plus radius two encloses Y for both Duplex F102 and marked F498. Multiplying all true weights by the same positive factor at the boundary does not affect Y. The mask is exact since a nonzero rational Laurent polynomial cannot vanish at the transcendental number \(\exp(q/512)\) for these nonzero q.

Paired Q250 totals are below \(2^{275}\) in magnitude. The ordinary dividend after shifting 228 bits stays below \(2^{503}\). Its normalized F102 center has magnitude at most \(2^{235}\). Marked centers satisfy \(|C_i|<17\cdot2^{498}<2^{503}\) by the mark cutoff and the two approximation bounds. Both fit a signed 63-byte field. The [Refill split arithmetic](../refill_price/ARGUMENT.md) applies verbatim to each marked magnitude. With 328-bit low limbs, weights stay below \(2^{668}\), mass below \(2^{679}\) and signed sums below \(2^{686}\). Two signed quotient steps of 312 bits avoid forming the full shifted numerator. The intermediate dividends are below \(2^{998}\) and \(2^{991}\) in magnitude. The gate factors are below \(1700\cdot2^{498}+198<2^{509}\) or bounded by the same ceiling. Four squares sum to less than \(2^{1020}\). Offline reference products use unrestricted integers.

Under the corrected tariff a gate including a possible strict check costs at most 282 credits. A Sign ordinary unpack adds at most 21. There is one proposal and zero raw openings or query ROM accesses. A feasible sequential packed setup plan uses 6,168 bytes of grouped rows, 22,102 for one shared 257-pair power table at 43 bytes per limb, 5,632 for parity data, 5,760 for 160 survey integers of 36 bytes, 16,384 for 128 wide temporaries and 8,192 for control. Write fields directly to the reserved packet at their known offsets. The 64,238-byte setup and 26,624-byte query plans each fit the 65,536-byte scratch reserve within 171,665 logical bytes. Setup must separately account for survey, series generation, table accesses and center arithmetic. No host heap, candidate implementation cost or processor speed is inferred here.

## Why prior decisions survive

**Ordinary.** The [Port32 bounds](../port_audit/README.md) apply exactly to Sign. With largest Q250 magnitude below \(1/4\), its active decoded magnitudes are at most one at F3, radius two. Duplex F102 also has every upper magnitude below \(1/2\) in least units. The zero stream passes. Every other tiny target is excluded. At largest magnitude at least 16, Port32's corner ratios are at most \(3/31\) or \(5/254\) depending on its largest shift. For Duplex let \(L\ge16\) be its ordinary center norm in least units and \(d=4\cdot2^{-102}\). Nearest quantization incurs Euclidean error at most \(1+L/256\) by the half-quantum and normal binade bounds. Every corner ratio is at most \((1+L/256+d)/(L-d)<1/10\). The verdict therefore agrees even where the proposal differs.

**Marked.** Both readers use exactly the same marked box as a completed Refill498 cold attempt. For each earlier center c at F up to 408, let \(r=2\cdot2^{-F}\). The componentwise distance to Y is less than \((1+\epsilon)2^{-F}\) including signed flooring. The pre-floor bounds are \(2^{-11}\) on the early Q250 branch, \(33/256\) on the Q480 branch through F330, \(1023/[1024(1-1023/2^{480})]\) at the restricted [Extra338](../trim_s_review/EXTRA_BYTE.md), and \(1/2\) for [Reserve](../reserve_review/README.md). All are below \(1-2^{-11}\). Thus the old active box contains the ball of radius \(\delta=2^{-420}\) about the new center C within the active subspace, because
\[
 2^{-11}2^{-408}-2\cdot2^{-498}>2^{-420}.
\]

An earlier successful proposal z is valid on its whole box by convexity of \(100\|x-z\|^2-\|x\|^2\). Move from C by distance \(\delta\) directly away from z, using any active direction if they coincide. Validity there yields
\[
 \|C-z\|\le0.1\|C\|-0.9\delta.
\]
The new nearest word vector can only reduce the distance at C. Any new corner has displacement at most \(4\cdot2^{-498}\), consuming at most \(1.1\) times that displacement in slack. This is strictly less than \(0.9\delta\), proving renewed acceptance even across a rounding change.

For a strict exclusion, the new box is nested inside the old box. Distance to the scalar BF16 grid is 1-Lipschitz, so each lower distance \(\max(0,\operatorname{dist}(c_i,\mathrm{BF16})-r)\) can only increase, while each upper magnitude can only decrease. Strict distance exclusion and the separate half-quantum exclusion both persist. This proof concerns full-budget decisions. A refusal under an insufficient budget delivers no words.
