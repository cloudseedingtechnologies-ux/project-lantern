# EE 3.6 | Timing analysis independent of payloads

The reader contract is the original scalar decision, including a separate verdict and all four signed words. This directory verifies neither the words nor the numerical test. It takes only original offer times and public clock parameters. One cannot improve the numerical acceptance set by changing a schedule.

Run `python3 -IBS replay.py` in this directory. It verifies 90 comparisons to a separate tick-by-tick simulation and the 25 timing witnesses in stress.csv. The event controls exercise release and arrival ties, end flush, partial batches, timer edges, capacity rejection, a deliberate late-service control and gaps wider than the service time. The one-million-offer stress row contains only a digest and counters. This script is offline and can consume far more memory than the serving limit.

## Scope and clocks

Use nonnegative integer original offer times t(i), gaps at least two, ready times r(i) = t(i)+1 on an independent ingress lane, and deadline t(i)+2048. Opening O is 3+ceil((wire+64)/64), at most 134 on the panels in this release. Cold opening blocks the server, not intake. The server processes one closed batch at a time. At simultaneous events, release completed results before admission, then dispatch. Refuse an arrival if full. No source clock moves. A final ready event allows immediate flush when idle. The fixed service price c is one by default and five in the paid test. Each record costs two ticks unless separately repriced.

* Batch64 launches up to 64 waiting items at the earliest of the 64th ready item, 128 ticks after the oldest ready item, or end of input, subject to server availability. All n complete at start + c + 2n. The peak counts waiting only, with 384 waiting addresses and a separate 64-word output area.
* Stream384 uses up to 384 and waits at most 768 ticks before the trigger. A batch is closed at launch. Position j, counted from one, completes and releases its address at start + c + 2j. The peak counts all 704 live addresses, including unissued items in the active batch. There is one 8-byte output slot. This requires an output sink able to take each result as committed.
* Eager is the post-draw stream384 follow-up with timeout zero. It starts the largest ready prefix immediately whenever idle. The bounds for this follow-up are separate from the pre-draw plan.

For batch64, 576 bytes of pending addresses, 24 bytes of timestamps and 512 bytes of active results add to 1,112 bytes. For either streaming method, 1,056 bytes of addresses plus 8 bytes for timestamps of at most two pending chunks and one 8-byte output add to 1,072 bytes. Include another 1,216 bytes for trusted identifiers, work space and controls, plus the actual resident table. With an 8,283-byte table, totals are 10,611 and 10,571 bytes respectively. These are logical allocations for serving a pinned generation.

verify.py computes the ranks of issued items during the preceding busy period and counts eligible arrivals by binary search through the next trigger. It never accesses the online implementation. Its clock digest is SHA-256 over ordered unsigned big-endian triples (launch, finish, flag) using widths (4,4,1) bytes. Refused items carry the ready time in both fields and flag one. On-time results use flag zero and late ones use flag two. The served count and maximum credited delay exclude late results.

## Finite worst-case bounds for the two scheduled readers

Use a hypothetical unlimited queue until the first overflow. Let A(i) be the age at launch of the oldest ready item of a batch beginning at zero-based index i. An unblocked batch has age at most the timeout. A blocked successor of a full batch starts c + 2B ticks later, but the first ready time advanced by at least 2B. Age grows by at most c. A partial predecessor drains all ready items and bounds its blocked successor's age by c + 2(B−1) − 1.

**Batch64.** With O ≤ 134 and c = 1, A(i) ≤ 133 + floor(i/64). Before dispatch there are at most min(N−i,1+floor(A(i)/2)) waiting. The first possible overflow needs age ≥ 768, hence at least 635 full-batch index increments and 385 remaining offers. Through 635×64+384 = 41,024 offers no capacity rejection occurs, and latency is at most 903. Opening 134 and gaps two attain the bound and fail at offer 41,025.

**Stream384.** For c in {1,5}, opening finishes long before the earliest possible full batch. An unblocked full batch leaves no waiting item and the next ready time is at least two ticks after that launch. Hence its blocked successor has age at most 766+c. Combining the partial and full predecessor cases gives

    A(i) ≤ max(768, 766 + c floor(i/384))
    live ≤ min(N−i, 1 + floor((A(i)+c+1)/2))
    delay ≤ A(i) + c + 3.

The first release is at start+c+2. At most the ready items through start+c+1 can accumulate before that first release. Every two ticks thereafter, at least one item leaves before another can arrive until the batch drains. The j-th original offer is at least 2(j−1) ticks after the first, giving the stated delay bound. If the queue reaches its first overflow during a busy phase, the preceding estimates apply to all offers through that event.

| Fixed c | First age at which overflow is possible | Minimum preceding full batches on gap-two input | Guaranteed safe N | First failure at gaps two | Worst delay through safe N |
|---|---:|---:|---:|---:|---:|
| 1 | 1,406 | 640 | 246,464 | 246,465 | 1,411 |
| 5 | 1,402 | 128 | 49,856 | 49,857 | 1,419 |

The row for c=5 has a discrete jump from age 1,401 to 1,406 at the first potentially overflowing launch. For exactly 49,152 offers at c=5, the maximum live count is 702 and delay is 1,409. For 245,760 offers at c=1 the corresponding bounds are 704 and 1,409. At 248,832 offers and gaps two, the scheduled stream loses four admissions. The preceding estimates require gaps of at least two, two-tick per-record work and the stated cold-opening bound.

## One extra source tick per 384 offers

For t(i)=2i+floor(i/384), c=1, group k has first ready time 1+769k and last ready time 767+769k. A full scheduled stream group launches at the latter time, which is exactly when its predecessor finishes. The next group arrives as the previous group's results are released. Occupancy stays at most 384. Every full-group result arrives 770 ticks after its offer. A last partial group can flush at least as early. Induction works for arbitrarily many groups. This schedule is an explicitly lighter original load, without re-timing any existing offers.

## Eager follow-up and a sharp admission limit

For c=1, define

    H(O) = 704 + sum over integers d from O through 1,406 of min(384, ceil(d/2)).

For fixed O from the table below, every sequence with gaps ≥ 2 and N ≤ H(O) completes without rejections. Among prefixes of the evenly spaced sequence t(i)=2i, the exact minimum number of refused or unsuccessful obligations is

    R_min = max(0, ceil((N−H(O))/769)).

This optimality refers to total successful **outcomes**, not a preference between answerable items and strict exclusions. It assumes the 704 live slots, the fixed opening O, distinct per-offer service with no coalescing, batch cap 384, no insertion after launch, one server and the stated issue times. It does not establish a bound on other layouts, arbitrary caching or hardware.

### Guarantee for every permitted offer sequence

At the first overflow some launch has age A ≥ 1,406. Without rejections before that event the first launch has age ≤ O−1 and the eager successor of any launch has age ≤ A+1. If a predecessor took n < 384 items, the successor's age is at most 2n, since the next ready time must exceed the launch. Consequently a launch reaching age 1,406 requires at least 1,407−O predecessors. Its j-th predecessor, counting backward from one, must have served at least min(384,ceil((1,407−j)/2)) items. Adding those predecessor minima gives H(O)−704. Another 705 live offers would be required for a first rejection. That proves the guarantee.

For every admitted item, including after overload, delay is at most 1+2×704+2 = 1,411. At the ready tick a previously active batch has already spent at least one tick of its fixed charge. The item and all active or waiting items ahead of it total at most 704. Eager FIFO needs at most two more launches to reach it. There is no extra idle time while it waits.

### Necessary bound even with full knowledge of the gap-two trace

Consider any schedule delivering N−R timely results. Unsuccessful obligations may even be deleted for free. Keep the same fixed opening, maximum group size and closed-batch API. If needed, removing unsuccessful items from a launch can only bring its remaining outputs forward, with idle time allowed before the next launch. For launch time S and I prior successful completions put d = S−2I. Then d ≥ O and successive d increase by at least one. At most ceil(d/2) arrivals are still available at launch, so batch size ≤ min(384,ceil(d/2)).

If more than 704 successful obligations remain, d must be at most 1,406+2R. Otherwise at least I+705+R offers have become ready by S+2, even accounting for the finite input length. After all R losses and I completed results at least 705 must still be live before the first next release at S+3. That violates capacity. Hence all launches before the final ≤704 obligations are bounded by distinct integers O through 1,406+2R, giving

    N−R−704 ≤ H(O)−704 + 768R.

This is the claimed lower bound. It does not require FIFO or a particular choice of unsuccessful identities.

### Attainment

On the infinite gap-two input eager launch k has d=O+k until and after saturation. The first launch has items waiting, and every busy group leaves another ready group. At d ≤ 1,406 no rejection occurs and the batch size is min(384,ceil(d/2)). At d=1,407 there are 704 live items and the arrival two ticks later is rejected before the first commit. Thereafter each pair of successive full groups brings 769 arrivals for 768 releases. Specifically at d=1,407+2j there have been j prior rejections. Exactly 704 items are live at launch, then one is rejected. At d=1,408+2j there have been j+1 rejections and 703 are live. The next arrival fits. Between the first and last releases of either group, releases occur every two ticks, before simultaneous admissions. Thus the first rejection is offer H(O)+1 and each next one is 769 offers later. Eager admission is prefix-consistent because no future ready time affects a launch.

| Opening | H(O) | First rejected ordinal | Losses at 390,144 |
|---|---:|---:|---:|
| 129 | 389,376 | 389,377 | 1 |
| 130 | 389,311 | 389,312 | 2 |
| 131 | 389,246 | 389,247 | 2 |
| 134 | 389,047 | 389,048 | 2 |

At opening 134 on one million offers the clock run achieves exactly 795 rejections and zero late results. No payload is verified by this stress test. As N grows, at least 1/769 of a perfectly saturated gap-two stream must be lost under this contract. Long-run service capacity is at most 384/769 records per tick. A permanently lossless service would need a lower arrival rate, overlapping or cheaper work, or another change to the contract.
