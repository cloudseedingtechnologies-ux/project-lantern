# Atlas Refine

**Changed certificate contract.** This supplemental finite-grid comparator certifies only the four normalized physical outputs \(y_i=N_i/(128D)\). It cannot return separate unnormalized bounds on \(D,N\). It depends on knowing the complete 544-query integer alphabet at sealing time. The original All544 comparator remains frozen.

## Interface and wire format

[bench.py](bench.py) exposes `make()`, `build(rows, buf)` and `read(tree, buf, (a,b), cap=24576)`. As in [the original comparator](../atlas/NOTE.md), the store takes exactly 2,048 six-tuples of integer ticks in \([-128,128]\), the query satisfies \(1\le |a|+|b|\le16\), and the reader assumes a valid sealed tree and the matching public ROM. Module loading checks pins and uses private namespaces without changing the import path. No challenge data or study generators enter the implementation.

Each trace has `contract="normalized_y"` and four pairs in `y_box`, also exposed as `box`. Divide every endpoint by `scale` for the physical coordinate. `words` at event level is empty unless the gate accepted the actual four-word vector. `status` is YES or HOLD. `outcome` additionally distinguishes strictly proven IMPOSSIBLE. A HOLD without such proof is inconclusive.

The 69,649-byte ROM and query indexing are unchanged. A 15,872-byte packet holds 18 records in each of the first 30 slots and four in the final slot. Each record is 28 bytes. The first 27 bytes are a little-endian integer with four 54-bit digits in increasing coordinate order. The last byte is the common exponent \(E\in[52,187]\). Code zero marks an exact projected zero. Every other digit represents its signed center \(t_i=\mathrm{code}_i-2^{53}\). Thus digit \(2^{53}\) is a rounded zero for a **nonzero** target. The distinction prevents incorrect zero deliveries for extremely small values.

The setup computes all finite queries without a runtime query, BF16 proposal or decision. The reader charges one two-byte ROM address, reads one slot, opens no raw rows and computes one directed rectangle and actual nearest-even BF16 vote. A failed vote may trigger a charged negative proof. [kernel.py](kernel.py) contains the normalized arithmetic, including bit-level packing at seal time and unpacking online.

## Certified normalization

Use the original shared high/low ROM and its two-axis Q344 contraction, flooring only after each complete Q688 sum. Let \(D,N_i\) denote true sums scaled by \(S=2^{344}\) and \(d,n_i\) the corresponding integer centers. Each split weight errs by at most 29 units, independently rechecked at all 4,097 integer sites in [bounds.py](bounds.py). The absolute product error after rescaling is at most \(29(1+e^4)+29^2/S<1625\). Thus \(E_D=3328001\) and \(E_N=425984001\) bound the mass and per-column errors including the final floor. Full-key and projected zero tests are unchanged. Vanishing projected integer groups suffice for zero. Necessity follows by transcendence of \(e^{1/512}\) and integer exponents.

The physical center \(y_i^0=n_i/(128d)\) has absolute error at most
\[
\epsilon=\frac{E_N+128E_D}{128(\lfloor2048S/55\rfloor-E_D)}.
\]
This follows from \(|y_i|\le1\) and the identity \(128d(y_i-y_i^0)=(N_i-n_i)-128y_i(D-d)\). In particular \(2^{187}\epsilon<2^{-32}\).

Choose the largest exponent through 187 satisfying \(2^E\max_i|y_i^0|<2^{53}-1/2\). Exponent 52 always works. Equivalently \(2^{E-6}\max_i|n_i|\le d(2^{54}-1)-1\). Comparing bit lengths gives an upper candidate requiring at most one decrement. The all-zero center uses exponent 187. Round to
\[
 t_i=\left\lfloor\frac{2^{E-6}n_i+d}{2d}\right\rfloor.
\]
A half tie goes toward positive infinity. Strict exponent selection ensures \(|t_i|<2^{53}\), so no valid center collides with the reserved code. For every unmarked digit the decoded physical interval is
\[
 [2^{32}t_i-(2^{31}+1),\,2^{32}t_i+(2^{31}+1)]/2^{E+32}.
\]
The extra integer unit covers the entire Q344 normalization error. A marked coordinate decodes to the singleton zero.

## Inclusive proposal and strict exclusion

Let \(U=2^{133}\), and use \(s\) for the record's common positive scale. A physical BF16 value is \(z/U\) with integer \(z\). For interval \([l,h]/s\) choose the nearest-even word to \((l+h)U/(2s)\) in minimum-subnormal units, clipped to the unit cube. Clipping cannot hurt on the true bounded target. For a fixed proposed \(z\), the error gap
\[
 100(Ux-sz)^2-(Ux)^2
\]
is convex in the interval numerator \(x\). Maximize over the two endpoints separately in each coordinate. Accept the actual words if and only if the sum of maxima is nonpositive. Equality is included.

For any competing clipped word \(w\), midpoint optimality and the triangle inequality give
\[
 |Ux-sw|\ge L=\max(0,\ |U(l+h)/2-sz|-U(h-l)/2).
\]
With \(H=U\max(|l|,|h|)\), strict \(100\sum L_i^2>\sum H_i^2\) excludes every word vector. When all \(2H_i\le s\), zero is nearest. This excludes all words only with a known nonzero target, guaranteed by the exact projected witness. Negative tests never grant delivery.

## A sufficient margin

With valid sealing, the full online budget and minimum relative BF16 error \(\eta\) on a nonzero physical target, **\(|\eta-0.1|\ge5\cdot10^{-16}\) suffices for a decision.** Here is the mathematical argument. [Exact rational checks](bounds.json) validate its constants. The argument is separate from machine-checked program verification.

Let \(m=\|y\|_2\), \(\rho=1/2+2^{-32}\), \(g=2^{187}\epsilon\). If \(Um<1/4\), then \(E=187\) since \(2^{187}\max_i|y_i^0|\le2^{52}+g\). All endpoints have magnitude below half a least subnormal, so the tiny exclusion works. True zero instead has a zero vote.

Otherwise \(2^Em\ge2^{52}-1/4-g\). At the cap this follows from \(Um\ge1/4\). Below the cap the next exponent fails its strict threshold, so \(2^E\max_i |y_i^0|\ge2^{52}-1/4\). The radius vector from the interval midpoint therefore has norm at most \(r m\), with
\[
 r=\frac{2\rho}{2^{52}-1/4-g}.
\]
By comparison with a best vector for \(y\), the proposal's midpoint error is at most \((\eta+r)m\). At every corner its absolute error is at most \((\eta+2r)m\), while the corner norm is at least \((1-2r)m\). The gate accepts when \(\eta\le0.1-2.2r\).

Similarly the midpoint error is at least \((\eta-r)m\). Subtracting componentwise radii loses at most another \(rm\) in norm. In physical units the exclusion lower bound has norm at least \((\eta-2r)m\), and the upper norm bound is at most \((1+2r)m\). Exclusion succeeds if \(\eta>0.1+2.2r\). The common cutoff \(2.2r\) is approximately \(4.884981311\cdot10^{-16}\).

## Setup cost, credits and logical memory

The shared contraction and zero checks retain [All544's setup estimate](../atlas/NOTE.md). With \(p\) distinct exceptional ray passes and \(q\) eligible entries, that estimate totals \(9{,}010{,}910+26{,}632p+q\) credits, including its old record compressor. It charges for numerical operations and logical ROM requests. Host allocation, validation, dispatch and physical serialization remain outside this estimate.

The old compressor accounted for 20 credits per query in five shifts, four absolute values, two bit-lengths, three subtractions, four maxima, one left shift and one addition. Refine replaces these 10,880 credits with an AST-metered 80 or 81 per record, including four divisions, packing the non-byte-aligned digits and any exponent decrement. `credits` reports the resulting setup estimate. `all544_plus_normalization` also gives the conservative total keeping both packing costs. The tested dense store used 43,798 normalization credits and 9,043,828 setup credits in total. Retaining both packers gives 9,054,708. Setup can reach at most 13,305,758 credits under this accounting.

The original packed scratch schedule leaves 69 of 1,024 64-byte slots for scalar arithmetic. Normalization runs after the band work, retaining four signed centers, the mass, the current 216-bit record and a few one-word temporaries. No additional query table or raw pass is required. This is logical working storage. Python object memory is larger.

The setup normalization's largest magnitude fits 416 bits. Online, an interval endpoint \(x\) satisfies \(|Ux|<2^{218}\). Comparing the midpoint proposal with zero yields \(|sz|\le 2\max |Ux|\). Square operands use at most 223 bits, gate accumulators at most 448. Even the nearest-word clipping product fits 353. The tariff charges at most 323 credits through the vote and 461 including exclusion. The full replay's largest charge was 319. The reader's online arithmetic, including signed digit decoding, is AST-metered. The independent counts in [controls.py](controls.py) agree on all 674 requests.

## Resolution and limits

[The paired certificate replay](close.json) checks true offsets using independent directed integer Padé enclosures in units of \(10^{-28}\). The first three cases below are all the near-boundary HOLDs in the original analytical controls. The final two modify only zero-valued key counts and produce byte-identical requested 28-byte records at \((1,0)\).

| Approximate \(\eta-0.1\) | True status | Frozen | Refined | Online credits |
|---:|---|---|---|---:|
| −1.0518235987 × 10⁻¹³ | Feasible | HOLD | YES | 184 |
| −2.2362884136 × 10⁻¹⁵ | Feasible | HOLD | YES | 184 |
| +9.3286998046 × 10⁻¹⁴ | Impossible | HOLD | IMPOSSIBLE | 298 |
| −3.88841749 × 10⁻¹⁸ | Feasible | HOLD | HOLD | 298 |
| +7.87137791 × 10⁻¹⁸ | Impossible | HOLD | HOLD | 298 |

One identical record cannot determine opposite true outcomes. This limitation applies to the current per-query encoding and use of that record alone. No impossibility result follows for all finite-grid methods or readers with additional information.

A separate cancellation control uses \(\prod_{j=1}^{12}(1-X^j)^3\) along a diagonal of the key grid. Its nonzero target at \((1,0)\) rounds to zero in all four centers and is correctly excluded. At \((1,-1)\) the exact witness permits the all-zero delivery. Rational singletons at the exact 10% boundary and on each side check the gate independently of physical fixture generation.

## Measurements and replay

[Four interleaved trials](timing.json) alternated execution order on one deterministic synthetic store with 2,048 distinct keys. Both implementations had one warm-up. The timing includes each reader's own runtime checks, metering and event construction. Refine also tracks arithmetic widths in the Python dispatch loop. Shared ROM creation took 5.4 ms of CPU time.

| Quantity | Frozen All544 | Atlas Refine |
|---|---:|---:|
| Median seal CPU time | 234.8 ms | 274.7 ms |
| Median CPU time for all 544 reads | 161.4 ms | 175.1 ms |
| Estimated seal credits | 9,010,910 | 9,043,828 |
| Charged credits for all 544 reads | 248,655 | 169,775 |
| Largest observed single read | 464 | 319 |

Both readers delivered identical words on this store. Refine used fewer online credits and more measured host CPU time. The reported Python timings are specific to this shared x86-64 Linux host. There is no hardware speedup claim or inference of a population success rate.

[Standard](controls_full.json) and [optimized](controls_optimized.json) Python 3.12.14 full runs agree outside timing and runtime metadata, including the ordered event digest. Each passed 66,691 checks. The 674 synthetic requests included all 544 legal queries on the dense store, 121 targeted requests and nine boundary cases. The results were 651 deliveries, 21 proven exclusions and two unresolved requests. Independent controls covered direct Q688 row sums, true output containment, all 16 gate corners, nearest-even midpoint proposals, grid ties of both signs, all 136 exponent values, 889 underfunded denials and exact operation counts. No scored stores or outputs were used.

Run from this directory with the same local CPU affinity and no external dependencies.

```sh
umask 077
export TMPDIR="$PWD"
sha256sum -c SHA256SUMS
taskset -c 0 python3 -IBS bounds.py
taskset -c 0 python3 -IBS close.py
taskset -c 0 python3 -IBS controls.py --full
taskset -c 0 python3 -IBS -O controls.py --full
taskset -c 0 python3 -IBS timing.py
```

