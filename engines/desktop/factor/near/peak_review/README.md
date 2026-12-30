# Independent Peak354 and Quick99 review

**Finding.** At a full budget standalone Peak354 preserves every conclusive Quick99 verdict. With an allowed and fully computed F498 retry, both compact readers preserve the conclusive verdicts of Guarded Trim32S, Reserve and Refill498. An old successful word vector remains accurate even if a new reader returns a different vector. The proof does not establish automatic byte identity or preservation at a smaller credit limit. No such all-input comparison is claimed between standalone Peak354 and Reserve.

## Reproduction

The [compact specification](../refill/PEAK.md), prior independent audits, generated physical controls and the two supplied historical pairs were the only experimental inputs. No producer implementation, scores or new panel were consulted. From the package root, run

    taskset -c 4 nice -n 19 python3 -IBS near/peak_review/check.py records/adApex/streams.xz records/adHigher/streams.xz

The optional pair paths can both be omitted. Their development directory is work. The Cloud run used CPython 3.12.14 on Linux x86-64, one CPU, standard library only. The command verifies the manifest and [43 dependencies](inputs.sha256), regenerates six JSON records when both paths are provided and runs the [five regression groups](first.log).

[peak_ref.py](peak_ref.py) provides layout(raw, packet, rom, quick=False, cold=False), vote(*box) and verify_rom(rom). Both mode arguments are booleans. The default selects standalone Peak354. The mapping contains the first box at every q and the additional F498 box on every mark when cold is enabled, even on marks that stop after one attempt. Only YES delivers the proposed words. Denials stop immediately and deliver nothing. This is a raw-aware offline checker, with unrestricted independent physical reference arithmetic and no candidate metering.

## Development results

All queries from −16 to +16 except zero were tested independently for every stream and every method. The first 70 controls and the two earlier pairs are tabulated in [physical.json](physical.json) and [adversarial.json](adversarial.json).

| Method | YES | IMPOSSIBLE | HOLD | F498 retries |
|---|---:|---:|---:|---:|
| Quick99 | 1,901 | 445 | 22 | 0 |
| Quick99R | 1,915 | 453 | 0 | 22 |
| Peak354 | 1,915 | 453 | 0 | 0 |
| Peak354R | 1,915 | 453 | 0 | 0 |

The 22 Quick99 losses comprise 14 accurate deliveries and eight proved exclusions. The additional retry recovered all of them. In 26 of the 74 streams Peak354 used variable widths. Its 69 streams with marks all had room for Q499. The ordinary and marked boxes were checked against the [independent physical intervals](../refill_review/proofs498.py) at Q848. All 195 available cold boxes also reproduced the direct raw Q656 floor, separately for each reader.

The broader [word comparisons](transfer.json) and [earlier pair comparisons](transfer_extra.json) include two further occupancy controls, for 2,432 requests in total. Every shared delivery in the listed comparisons had exactly the same four words in this sample. The two occupancy controls are targeted additions and are excluded from the first table. These are selected synthetic tests. No general coverage rate or cost ranking follows.

## Exercising the low branch

An [initial search](low_initial.json) tested 60,488 parameter combinations in a small polynomial family. Seven reached its candidate filter and none produced the intended low branch. The wider construction [low_mark.py](low_mark.py) uses the earlier difference-product \(P_{26}\), multiplied by \(11(X^{53}-1)^2-6X^{53}\). The largest coefficient magnitude is 726, so eight signed ticks per occupied coefficient suffice. Use four columns with physical sums \(v,-v,v,-v\).

Start with eight rows at each key −128 through +127 and none at +128. The endpoint coefficients vanish. Moving four zero-valued rows from −128 to +128 keeps the signed numerators fixed and changes the denominator. The four marks at −7, −6, −5 and +5 become six marks at both signs of 5, 6 and 7. Peak354 now uses Q250 at F99, with header 860d00000e7000. Exactly four of the six marked requests are delivered. The two at absolute query 5 are impossible. [Both observations](low.json) were checked at all queries. This is a legal mode-change control for the occupancy logic.

## Inverse and dimensions

Every Q250 survey, mark, mask and jammed ordinary code is checked against raw rows. The compressed maps must have zero padding and suppress precisely unit magnitudes. Use the shorter form only when marked and strictly shorter. Given the remaining bytes, recover the mandatory precision mode before reading any marked target.

For a full signed floor \(X\), the minimal signed width \(b\) is \(1+\lfloor\operatorname{bitlength}(m)/8\rfloor\), with \(m=X\) if \(X\ge0\) and \(m=-1-X\) otherwise. Removing j whole low octets by signed floor division therefore leaves minimal width \(\max(1,b-j)\). The reader computes all maximal widths and checks the optimal variable choice, including one length octet per field. Those length octets encode actual stored octet counts. For each decoded y it requires \(y2^{8j}\le X<(y+1)2^{8j}\). [The independent encoder](render.py) instead computes true rational floors separately at tested candidate widths and tries the largest first, preferring the fixed stream on ties. The tests exercise all 128 positive (mark count, active count) pairs, both extreme ordinary occupancies and both precision policies. A wrong mode, short or surplus payload, nonminimal length, changed sign, group-count swap, or mismatched raw input is rejected when inconsistent with the contract. Identical bytes on different methods can be valid on coincident branches, so keep method and ROM identification external.

## Arithmetic limits and enclosure

The mandated public prefix is exact since \(\lfloor\lfloor2^{656}t\rfloor/2^{157}\rfloor=\lfloor2^{499}t\rfloor\). A separate rational enclosure establishes all 16 Q499 constants directly. All 4,112 powers across the permitted spans were verified. Q499 starts at the first occupied projected key, in contrast to the F498 cold step at the extreme public address. This distinction affects the integer trace even when final words agree.

For Q499, every weight is below \(2^{499} e^8<2^{511}\), the step below \(2^{500}\), and their product below \(2^{1011}\). The mass is below \(2^{522}\), a signed tick total below \(2^{529}\), and the largest left shift by \(126+354\) gives at most 1,009 magnitude bits. For Q250 the analogous limits are 256 weight bits, 267 mass bits, 274 tick-total bits and 499 shifted bits. Signed active means have magnitude strictly below 16 at Q250 by marking. The Q499 centers are below 17 in unscaled magnitude by the approximation bounds. Thus F99 fits 13 bytes and F354 fits 45. All shorter widths follow by signed truncation. The earlier [gate and cold bounds](../refill_review/README.md) apply.

The variance bound in that review gives Q499 unrounded error below \(511\cdot2^{132}/(2^{499}-511)\), using at most 256 downward steps. Multiplying by \(2^{354}\) gives strictly less than \(1/16\). For Q250 the bound \(64\cdot2^{132}/(2^{250}-64)\) at F99 gives less than \(1/4096\) of a unit. Both floor errors are below one unit. All active radii two therefore enclose the physical output. A completed but unresolved single compact mark at F needs physical nearest relative error within \(2^{3-F}\) of \(1/10\). This follows from the prior distance argument with pre-floor loss \(1/16\), at most four active lanes and \(F\ge19\). It is a necessary condition, with no assumption on challenge frequencies.

## Verdict preservation

The following rule applies to two marked precision levels. Let h be the coarse unit and u the finer one. Assume \(u/h\le1/128\), coarse pre-floor error below \(h/6\), and fine pre-floor error below \(u/16\). The centers then differ by at most \((7/6)h+(17/16)u\) in each coordinate, leaving a margin strictly above \(h/2\) from the fine center to each coarse endpoint. The new interval is nested. The strict negative tests based on grid distance and maximum magnitudes survive.

For the positive corner test, when a nearest word changes, evaluate the old per-lane cost \(g_z(t)=100(t-z)^2-t^2\) at the fine center. Its absolute slope there is at least 66 since the old word is at least half a unit away and marked coordinates have magnitude below 17. Convexity gives an increase of at least \(33h\) toward one old endpoint. The fine word has no larger cost at that center, and on the entire fine interval the new absolute slope is below 136. The maximum increase there is below \(272u<33h\). Unchanged lanes follow by containment. Taking the sum of per-lane maxima proves delivery survives. See [the detailed derivation](../refill_review/README.md).

When Peak uses Q250 its first record matches Quick. Otherwise \(F_{\rm Peak}\ge106\) and \(F_{\rm Quick}\le99\). These satisfy the rule. For the two R methods, whenever a mark needs the cold attempt, the F498 level is at least 90 bits finer than every preceding Q250, Q480, Q499 or Q560 level used here. All the error bounds meet the same hypotheses. Thus the cold vote preserves any conclusive earlier marked verdict. If the compact reader stops earlier on that mark, it cannot prove the opposite verdict by soundness. Ordinary addresses share the same Port32 gate. [The exact inequalities](transfer.py) are checked separately from the observed results. Any budget refusal is outside the full-computation theorem.

**Continuation.** A worthwhile next check is a genuine physical change of the selected word or a standalone Peak hold on an earlier Reserve delivery. Keep such witnesses separate from any frozen panel and charge every attempted gate under the original tariff.
