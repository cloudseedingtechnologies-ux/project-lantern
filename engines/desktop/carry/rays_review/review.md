# Independent ray reader review

## Replay and scope

Use `audit.verify(t, tree, buf, q, event, cap=24576, stats=True)` for Project, Relift and RayBank. It returns True or raises ValueError. Supply the actual cap and use `stats=False` for timing-only events. Explicit dispatch still records a result peak in timing mode. Comparisons can contribute one bit, and RayBank running offsets can contribute seven. The checker accepts returned and JSON-decoded events.

The checker assumes a bound physical packet, genuine selected labels, trusted projection identities, direction flags and ROM. It checks dispatch, record mapping, traces, gate words, verdicts, negative certificates, ROM traffic, widths and charges. The test harness uses public arithmetic adapters with the experiment entry points replaced before import. No seeding, study or scored data is used. The host build estimate is outside the verified receiver tariff.

* On an ordinary miss the checker removes the eight-byte label overlay from a dense base, subtracts dispatch once from each cumulative charge and submits the inner event to the independent Stride replay.
* For a projection hit, the checker reconstructs a contiguous virtual packet from the selected numerator bytes and the shared mass tail. If v virtual records were opened and c bytes belong to the numerator, the number of physical body records is ceil(min(c,512v)/512). The shared mass additionally opens ceil(min(2610,max(0,512v−c))/512) records starting at 26. Record 1 is always first. Even an interruption immediately after dispatch can prefetch part of the shared mass. At most 1+8+6=15 physical records are needed.
* For a bank hit, the signed tick within its primitive ray has index 2(gcd(a,b)−1) plus the sign bit of the first nonzero query axis. The dispatcher adds the multiplicities of earlier labels. A hit visits only records 1 and 16+floor(index/8), with no virtual visits. Of 544 nonzero queries, the seven largest primitive-ray multiplicities total 126. Thus the largest valid cell is 125 in record 31.
* Short budgets are independently sequenced through every dispatch operation and the reached numerical kernel. The prefix verifier distinguishes a denied operation from a paid operation whose wide supplement was denied before its result existed. No denied path may deliver words or an impossibility certificate.

## Safe charges and widths

| Policy | Redirect | Dense miss | Other base |
|---|---:|---:|---:|
| Project, Relift | 17,697 | 18,204 | 22,598 |
| RayBank | 778 | 18,239 | 22,598 |

The bounds are conservative. A base outside mode 3 adds only one comparison to the 22,597 Stride ceiling. For a dense base, lookup and two comparisons cost six. Project and Relift then charge one comparison per tested label. RayBank pays six per examined label, counting one comparison, one ROM access and one addition. Dispatch therefore costs at most 13 or 48 on dense packets. The dense inner route costs at most 18,191 including its own mode comparison.

A projected packet has one component. With a single selected label, eight records fit at most floor((4096−47)/13)=311 raw points. Its component quote is at most 35·311+208. A relift can only replace an already admissible raw list of up to 257 entries with a lower quote. The single-label case therefore costs at most 7+11,093+6,597=17,697. Multiple labels limit each body to five records or fewer, hence at most 193 raw entries. Even a relift from a larger 257-entry list cannot reach the single-label ceiling. The remaining 6,597 credits cover powers, mass stages, clipping, gates and negative tests as in the Stride review. At most 30,156 ROM bytes are touched on a projection hit.

For RayBank, the 100-bit mass code and four signed 100-bit mantissas occupy 500 bits. The final 12 hold a shift from 0 to 269. Let Q=2^344. A count sum is at most 2048(55Q+58), below 2^361. Each signed sum is bounded by 262144(55Q+58), below 2^368. A floor shift retaining 99 magnitude bits can give exactly −2^99, which fits. The unpacked mass radius is 2^261+2048·29. The numerator radius is 2^p+262144·29. Clipping uses 128 times the mass upper endpoint. The full decision verifier uses a grid search and the inclusive corner gate. It separately checks strict exclusions by minimizing distance to the BF16 lattice and tiny exclusions by the half-quantum criterion. Direct unpacking costs 32 credits, with eight left shifts, seven additions, five subtractions, four negations, four minima and four maxima. Thus 48+32+429+20+249=778. The same full-width bounds of 502 multiplication-input and 1,005 result magnitude bits from the Stride proof apply. This uses the trusted direct exponential error bound.

## A missed eighth direction

The public `eighth.py` controls show that safe certification can be incomplete for either truth value. The first nonzero homogeneous term of the background is a product of eight different linear forms. A separate term of order 13 or 14 keeps all eight projected numerators nonzero. Seven directions are stored. The omitted query q=(2,1) reaches all three dense gates and all 15 records, then holds under all three policies.

The background contains a difference along (1,−2), so it projects to zero at q. A direct signed integer projection verifies that only ticks 166+j survive, with coefficients m(−1)^j binom(r,j) in the first channel. Hence

    N = m exp(166/512) (1−exp(1/512))^r.

With D the positive mass, the target magnitude in BF16 subnormal quanta is 2^126 |N|/D. For |x|<1 the inequalities 1+x ≤ exp(x) ≤ 1+x+x²/[2(1−|x|/3)] follow from convexity and the geometric series for the Taylor tail. For a positive exponent the quadratic truncation is also a lower bound. The factor exp(1/512)−1 lies between 1/512 and 1/511. The code sums rational mass bounds over all rows and checks the conclusions by integer comparison.

| Order and multiplier | Active keys | Absolute target in least BF16 quanta | Verified truth |
|---|---:|---:|---|
| 13, 6 | 422 | [2.038787, 2.188175] | YES with words (32770,0,0,0) |
| 14, 1 | 423 | [0.000698, 0.000747] | IMPOSSIBLE |

For the odd order, the first coordinate is negative. The exact bounds L and U satisfy 9U<20<11L, proving that minus two quanta is within 10 percent. For the even order, the nonzero value is below half a quantum, so the minimum relative error is one. These are missed decisions. No unsafe delivery or false exclusion occurred.

## Controlled checks

The main suite matched 543 complete physical events, 557 gates and 408 redirects. It exercised every bank cell, an eight-slot numerator using 15 physical reads, seventh-label hits and misses, and a genuine Relift reduction. An additional decoder-only box was constructed to contain the 10/11-quantum boundary and verified to hold. It is separate from the physical controls. The budget checks include that extra box. All 1,213 reduced budgets held across the 15 active charge categories. The checks also covered 28 exact budgets, 134 timing-only runs and 306 rejected event mutations. The two eighth-ray streams add six complete held queries and their own boundary caps.

The original checks ran with isolated CPython 3.12.14 on Linux CPU 3. The first_eighth files preserve the initial impossible-only example.

```sh
umask 077
export TMPDIR="$PWD/rays_review"
taskset -c 3 python3 -IBS rays_review/checks.py > "$TMPDIR/replay.json"
cmp rays_review/results.json "$TMPDIR/replay.json"
taskset -c 3 python3 -IBS rays_review/eighth.py > "$TMPDIR/replay_eighth.json"
cmp rays_review/eighth.json "$TMPDIR/replay_eighth.json"
(cd rays_review && sha256sum -c SHA256SUMS)
```
