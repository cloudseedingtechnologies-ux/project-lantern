# Post-draw paid-batch clock

All four panels and their four schedules had been seen. This follow-up prices a full resident packet recheck at four extra virtual ticks per batch. It separately checks a one-tick marginal cost per serviced offer. Neither tariff represents measured device time. Conclusions concern scheduling, assuming a valid packet with the same signed words and inclusive 1/10 verdicts.

Run `python3 -IBS clock.py`, `python3 -IBS threshold.py` and `python3 -IBS compare.py` here. The offline recurrence uses offer times and the resident pin, generation and bytes. The comparison alone reads the separately emitted online service results. In clock.csv each SHA-256 digest covers the start and finish of every request in input order as two big-endian unsigned 32-bit integers. stats.csv reports the associated timing and integrity costs. flood.csv gives separate hypothetical unbounded FIFO runs.

## Paid recheck

Each offer becomes ready one tick after its original arrival. Cold opening takes 3 + ceil((wire+64)/64). For the first remaining index i, trigger at the earliest of the 32nd ready event in this batch, oldest ready plus 128, and final ready. Start at the later of the trigger and server availability. Accept up to 32 FIFO offers ready through equality. Finish after 5 + 2n ticks. The checker hashes the complete compact byte string and checks its generation and pin once at opening and once on every dispatch. A matching colocated pin assumes the containing release is trusted. This check does not guarantee memory stays unchanged between verification and use.

The 16 clocks cover 49,152 requests and 3,549 batches with 3,565 hashes of 28,817,494 total bytes. The recheck toll totals 14,196 ticks. All complete within 678 ticks and use at most 285 waiting slots. These are repeated scheduling opportunities across panels and traces.

## Proof for every 3,072-offer sequence with integer gaps at least two

Let c denote the fixed price including base dispatch. Consider 1 through 8 ticks and opening at most 139. Ready age is the start tick minus the oldest ready time. An unblocked batch has age at most 128. The first batch has age at most 138 since its first ready time is at least 1. If a preceding batch was partial, the next ready event followed its start by at least one tick. A blocked successor therefore has age at most c + 61. A preceding full batch moves the oldest index forward by 32, which advances ready time by at least 64. A blocked successor starts c + 64 ticks later and its age can increase by at most c. Induction gives the following bounds at each possible first index i.

    A[i] = 138 + c floor(i/32)
    waiting <= min(3072-i, 1 + floor(A[i]/2))
    latency <= A[i] + 1 + c + 2 min(32,3072-i)

Queue occupancy peaks just before dispatch, counting ready events at equality. The latency includes ingress. The unrestricted gap-two sequence starting at zero with opening 139 attains the maximum of each bound. The threshold script checks tightness at that opening and repeats with 128 replacing 138 for opening 129.

| Extra toll | Fixed c | Required waiting slots | Maximum latency |
|---|---:|---:|---:|
| 4 | 5 | 287 | 683 |
| 5 | 6 | 325 | 779 |
| 6 | 7 | 364 | 875 |
| 7 | 8 | 402 | 971 |

With 384 waiting and 32 active slots the largest uniform integer toll supported over this domain is six. Seven overflows even at opening 129, where the same sequence needs 397 waiting slots. The latency column assumes unrestricted buffering for an overflowing schedule. The 2,048-tick deadline has ample room when the queue fits.

The tested logical layout uses 12 groups of 32 two-byte addresses, each group with one four-byte first-ready stamp. Only the oldest group's timer is needed. A full dispatch removes one group and a partial dispatch empties the FIFO. Active output takes 32 eight-byte slots. With 1,024 working bytes, 128 control bytes and 64 binding bytes the overhead is 2,288 bytes, leaving 8,336 of 10,624 for wire. The largest tested packet uses 8,283. The timing domain alone does not certify a larger packet fits. The timing proof assumes integer clocks. Storing low-order clock bits for a pending item is safe here because its lifetime is below 2,048, and the observer records the original offer clock separately.

## Marginal service price

In a flood the latest eligible completion is 6,142 + 2,048 = 8,190. Charging three ticks per serviced offer and c per batch implies a necessary condition on k on-time outcomes for any ordering, even if other offers can be discarded freely.

    opening + 3k + c ceil(k/32) <= 8190

With the observed openings, at most 2,659 outcomes can finish at c=1, or 2,553 at c=5. These are ceilings, not claims of attainability. Even the 3,036 feasible offers in the smallest flood exceed both ceilings. The unbounded, all-admitted FIFO controls complete only 1,808–1,813 on time at c=1 and 1,613–1,616 at c=5. They cannot describe feasible deployments with 384 waiting slots. This distinction separates per-batch amortization from a per-record penalty.
