# Refill498 independent reader and proof

**Full arithmetic budget.** Under the [draft contract](../refill/SPEC.md), every conclusive Guarded Trim32S result survives unchanged. Replacing Reserve's extra box by Refill498 also preserves every conclusive Reserve *verdict*, including when the closest word changes. Earlier delivered vectors stay valid for the new box. Byte-for-byte identity of the selected word on an earlier Reserve retry is a separate issue, illustrated below.

**Residual uncertainty.** After a completed retry, an unresolved result requires a true nearest relative error within \(2^{-495}\) of exactly \(1/10\). This is a necessary condition. It gives neither an all-input decision theorem nor a frequency estimate. Budget denials lie outside that statement.

## Reproduction

On the Cloud host with CPython 3.12.14, Linux x86-64 and standard library only, run from the package root

    taskset -c 4 nice -n 19 python3 -IBS near/refill_review/check.py records/adApex/streams.xz records/adHigher/streams.xz

The two pinned stream paths may be omitted together. During development their parent is work. The checker validates the local manifest, [38 input dependencies](inputs.sha256), two compressed pins when supplied, all expected JSON bytes and seven regression groups. All arithmetic here ran on one CPU without accelerator access. The evidence is an independent software check based on the specifications and previous audits. No candidate code or fresh panel was consulted.

[refill_ref.py](refill_ref.py) exports layout(raw, packet, rom) as a mapping of queries to ordered (centers, F, radius, mask) boxes, with the F498 box appended at every marked address. The boolean mask gives zero radius on omitted lanes. guard(sequence) applies the previous midpoint policy to the Trim32S list only. Consider vote(*box) in order from there, stop on any conclusive verdict and stop on any budget denial. Only YES delivers words. original(packet) reconstructs the padded Trim32S bytes. groups(packet) returns the ordered signed list and secondary length. parent_rom(rom) checks all bytes and reconstructs the previous paired table. A structural inverse alone cannot bind data. Call layout to enforce the raw inputs.

## Results

| Evidence | Requests | YES | IMPOSSIBLE | HOLD | Actual extra attempts |
|---|---:|---:|---:|---:|---:|
| [70 physical streams](physical.json) | 2,240 | 1,793 | 447 | 0 | 0 |
| [Earlier Apex and Higher pairs](adversarial.json) | 128 | 122 | 6 | 0 | 4 |

The verdicts and delivered words agreed with the independent Reserve replay throughout. Four guard-only holds on the supplied streams at +1 became two deliveries and two exclusions. In total 195 marked addresses reached the independent F498 computation for checking, even when they would never be read online. Across all stages 2,743 boxes and 10,972 coordinates were checked. Every nonzero signed query in the 32-address domain had a legal physical marked example. These selected controls reuse development data and are separate from fresh challenges.

[Forward serialization](forward.py) generates the public table independently using rational Taylor sums, regenerates the root and signed entries, and computes Q656 centers directly from physical rows, using wider offline intermediates. [Physical verification](proofs498.py) separately bounds \(e^{qk/512}\) by degree-246 outward Horner intervals at Q848 and a one-unit tail. The bound follows from \(64\cdot4^{247}2^{848}<247!\). It encloses physical signed sums and the positive mass using individual rows. For YES it checks the actual output-vector error. For every IMPOSSIBLE observed, a nearest word is also verified against both neighbors in each coordinate and strictly fails the exact norm criterion.

[Tests](first.log) cover all constant bytes, all 4,096 integer steps, signed division boundaries, the largest legal group sums, escapes, residue bits, empty-end walking, padding, changes to each byte of the maximum used group region and mismatched inputs. Actual narrow endpoint examples are in [controls.py](controls.py). All records and prior checks are preserved.

## Geometry and width

Let \(h(c)\) denote the bytes after a primary count octet, including its two-byte escape if needed. For \(c>0\),

\[
h(c)=\lceil(8+\operatorname{bitlength}(c))/2\rceil+2[c\ge255].
\]

One has \(h(0)=0\) and \(12h(c)\le68+c\) on every integer from 0 to 2,048. This is checked exhaustively by [bounds.py](bounds.py). Equality occurs only at 4 and 16. Consequently the exact payload maximum is \(257+(257\cdot68+2048)/12=1884\) bytes. A checked marked stream has 172 count-four groups and 85 count-sixteen groups. Another attains all eight escapes with coefficients \(2(X-1)^{13}\). Every signed sum lies between \(\pm128c\), strictly inside its b-bit range at the positive end. The complete root and group data occupy at most 2,396 bytes. The reserved packet remains 15,872 bytes.

Put \(S=2^{656}\). Directed Q688 Taylor accumulation to degree 96 certifies every public step. Since \(p/(512j)\le1/32\), downward error per term is less than two units by induction. The remaining positive tail is below one unit. Both endpoints force the same Q656 floor. All sixteen constants use 1,328 previous padding bytes.

The addressed weights start at \(S\) even for an empty first key. The last bound is \(S e^8<2^{668}\). With \(B=2^{328}\) the high and low parts use at most 340 and 328 bits, and the step high part at most 329 bits. Expanding \((aB+b)(cB+d)\) and applying two Euclidean floors yields exactly the contract's four-product formula. No full product is needed. The split group accumulator parts are bounded by 351 and 339 bits for mass, 358 and 346 for signed sums. Hence \(D<2^{679}\), \(|N|<2^{686}\), \(|N|\le128D\), and the first shifted numerator fits 998 magnitude bits.

Take \(p=\lfloor 2^{312}N/D\rfloor\), \(R=2^{312}N-pD\). Then \(|p|\le2^{319}\). Split D at bit 328 before multiplying by p. The largest multiplier input here has at most 351 bits. Recomposition uses at most 999 magnitude bits. Since \(0\le R<D\), the next shifted dividend needs at most 991 bits. For either sign the answer is \(2^{312}p+\lfloor2^{312}R/D\rfloor\). The marked F498 center has at most 503 magnitude bits. In the corner expression the largest squared operand is bounded by \(171\cdot2^{498}\), requiring at most 506 magnitude bits. Four squares fit below \(2^{1014}\). Thus the prescribed gate respects both the 511-bit multiplier and 1,023-bit result limits.

## Resources

The contract reserves 171,665 logical bytes, including 65,536 work bytes, 69,649 ROM bytes and 20,480 raw bytes. The new list can reuse the totals from sealing. Independent packing adds at most 257 occupancy checks, 257 escape checks and 257 pairs of bit length and addition beyond the previous root. Generating and checking the public constants is separate one-time setup. A conservative online scratch allocation fits the four additional records and root in 2,560 bytes, all 257 grouped rows in 5,140 bytes using five 32-bit slots each, and 256 signed 1,024-bit temporaries in 32,768 bytes. The latter covers the split variables, gate inputs, and a bounded four-attempt trace. These are algorithmic limits, independent of Python object sizes.

A complete retry visits five records total and reads one 83-byte ROM entry. It opens no raw pages. There are at most four attempts. For one explicit valid schedule, a conservative upper allowance follows from the corrected tariff. Charge 37 per step for four wide products, three wide additions, two internal shifts and two split operations. Charge up to \(2\cdot5(2+1)\) per occupied row for narrow additions and multiplications, plus four decoding credits per position. Allow 32 credits for direction, step lookup and splitting, 30 for recomposition, 6 for splitting D, and \(4\cdot49\) for the two-part divisions with wide allowances. Allow 128 for root scale, midpoint checks and extraction arithmetic, and 300 for each possible paired positive and negative gate. The gate allowance uses at most 44 per active positive lane plus 13 fixed, and 22 per active negative lane plus 5 fixed. In all this fits under 20,000 credits. This is a construction bound for a specified schedule. The actual candidate's ledger and denial handling require separate accounting.

## Containment

For \(t\ge1\) steps let \(\delta\) be a weight's relative downward loss. There are t public constant losses and at most \(t-1\) nontrivial product floors. Since exact unscaled weights are at least one, \(0\le\delta\le(2t-1)/S\le511/S\), and the first address has zero loss. In least BF16 units \(|v_i|\le2^{133}\). Under the exact normalized weights the unrounded mean error is

\[
|\widehat Y-Y|
=\frac{|\operatorname{Cov}(v,\delta)|}{1-E\delta}
\le2^{132}\frac{511}{S-511}.
\]

This uses Cauchy-Schwarz with the standard deviation of \(\delta\) bounded by half its range. The error is below \(2^{-17}\) of one F498 unit before flooring. Adding less than one unit proves radius two. The same argument for Q250 uses relative losses at most \(64/2^{250}\) because the smallest physical weight exceeds \(1/64\). Its unrounded error is below \(2^{-111}\). Marking therefore ensures \(1/4-2^{-111}<\|Y\|\) and all relevant coordinate magnitudes below 17, including both older and newer centers.

## Conservation when nearest words differ

Write \(x\) for an old Reserve coordinate, \(h=2^{-F}\) for its unit at \(336\le F\le408\), \(x'\) for its F498 counterpart and \(u=2^{-498}\). The previous Q560 calculation has unrounded error below \(h/2048\). Thus

\[
|x-x'|\le (1+1/2048)h+(1+2^{-17})u<3h/2.
\]

Both boxes have radius two in their respective units. The fresh box lies strictly inside the old box in every active lane. Coordinatewise distance to the BF16 grid is 1-Lipschitz. The new distance lower bound is at least the old one and the new upper magnitude bound at most the old one. Both strict impossibility tests survive.

For delivery use the separable convex cost \(g_z(t)=100(t-z)^2-t^2\). The complete corner gate is equivalent to requiring the sum of its per-coordinate maxima to be nonpositive. With an unchanged word each maximum can only decrease. Suppose the new closest word \(z'\) differs from \(z\). All grid spacings in this marked range equal one. Hence \(|x'-z|\ge1/2\). At \(x'\) the magnitude of \(g'_z\) is at least \(100-34=66\). The old box contains both \(x'\pm h/2\), so its maximum is at least \(g_z(x')+33h\). Nearest rounding ensures \(g_{z'}(x')\le g_z(x')\), and throughout the new box \(|g'_{z'}|\le200(1/2+2u)+34<136\). The new maximum is at most \(g_z(x')+272u\), strictly below the old one. Summing proves preservation even on an exact midpoint. This proof applies to a completed budget. Earlier Guarded outcomes stop before substitution.

An [abstract example](bounds.json) separates verdicts from word identities. Set \(Y_1=1/2+2^{-420}\) and \(Y_2\) two dyadic units above the F380 floor of \((1000-\sqrt{199})/198\), with the remaining two lanes masked. Exact floor centers return HOLD at F226, F306 and F330. F408 certifies (0,5,0,0) and F498 certifies (1,5,0,0). Both answers independently pass. This example illustrates a limitation of the interval argument. It makes no claim of a physical input realizing the exact abstract vector.

## How close to the threshold can a full retry remain undecided?

Let \(d\) be the nearest-vector distance at \(Y\), \(L=\|Y\|\), a the active count and \(\Delta=(3+2^{-17})\sqrt{a}\,u\). Failure of the distance exclusion gives \(d\le L/10+1.1\Delta\). Indeed each physical coordinate is within \((1+2^{-17})u\) of its center and the distance bound subtracts \(2u\). The norm upper bound is at most \(L+\Delta\). If delivery fails, some corner lies farther than one tenth of its norm from the center's nearest vector. The corner norm is at least \(L-\Delta\). Its distance to that proposal is at most \(d+\Delta\) by projecting at the center and the triangle inequality. Thus

\[
|d-L/10|\le1.1\Delta.
\]

The true nearest vector cannot be zero, since then \(d=L>0.24\). Its norm is at least one, so \(1\le L+d\le1.1(L+\Delta)\). Consequently

\[
|d/L-1/10|\le \frac{1.1\Delta}{10/11-\Delta}<7.261u<2^{-495}.
\]

There is no exact physical equality for these marked nearest vectors. By Hermite-Lindemann, \(X=e^{|q|/512}\) is transcendental. Clear the common denominator to write the squared margin as an integer polynomial in X using the 257 nonnegative exponents in traversal order. At the largest occupied exponent, the top coefficient would force equality for that single key's mean. If its signed sum vanishes this forces the nearest vector to vanish, which cannot occur at equality for a nonzero target. Otherwise the key's scaled mean has norm at least \(2^{126}/2048\), and the proposal has norm below 36, ruling out 10% equality there as well. The nonzero polynomial cannot vanish. This gives no quantitative separation from zero beyond the proved necessary band.

**Next check.** Challenge the narrow band and measure actual metering against the separate execution ledger. The proof covers this bounded scalar model and a correctly sealed packet. No real-model, general inference, hardware speed or blanket all-input resolution claim follows.
