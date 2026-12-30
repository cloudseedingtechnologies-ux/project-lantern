# Resident schedule on the original offer clock

The independent offline recurrence needs only the ordered arrival times and the compact wire size in bytes. It ignores the served bits, signed words and verdicts. An online implementation can dispatch as soon as any trigger fires and the server is available. Future arrival times appear only in this offline checker.

Run `python3 -IBS clock.py` and `python3 -IBS tight.py` in this directory. The first checks the offer file digests against the two local manifests, predicts each start and completion and checks both output tables byte for byte. The second enumerates an upper envelope over all possible first indices and checks tightness with two explicit schedules. Neither imports the online scheduler.

## Recurrence

For 3,072 nonnegative integer offer times with adjacent gaps at least two, set ready time r[i] to original time t[i] plus one. A separate ingress lane makes offers ready even during opening. Initial server availability is zero warm or 3 + ceil((wire + 64)/64) cold. For first unscheduled index i and server availability u, compute

    trigger = min(r[min(i+31,3071)], r[i]+128)
    start = max(u, trigger)
    n = min(32, count of unscheduled r[j] <= start)
    finish = start + 1 + 2n

All n offers complete at finish. Continue at i+n with u = finish. The last ready event also supplies the end marker. Each digest in clock.csv is the SHA-256 digest of consecutive pairs of unsigned big-endian 32-bit start and finish ticks, one pair per request in original index order. clockstats.csv separately reports occupancy and latency in virtual ticks. The maximum waiting count includes all offers ready at the dispatch tick before transfer into active slots. The original ingress tick counts against latency.

## Sharp finite bound

Call a batch blocked when start exceeds trigger. Write A = start − r[i] for the oldest ready age. An unblocked batch has A at most 128 and at most 32 ready requests. Its trigger cannot be later than the 32nd ready event. Consequently it takes every ready request.

For blocked dispatches let B[i] bound A. Take B[0] = max(0, opening − 1) and use the following three cases.

1. If the preceding batch had n below 32, the next ready event was strictly after its start. The blocked dispatch starts at its finish, so its oldest age is at most 2n, hence at most 62.
2. If the preceding batch was full and unblocked, its start coincided with its last ready event. The next ready time is at least two ticks later. Its successor's age is at most 65 − 2 = 63.
3. If the preceding batch was full and blocked, the two oldest ready times differ by at least 64. The starts differ by 65. The successor's age is at most B[i−32] + 1.

Thus B[i] = 62 suffices for 1 through 31. For i at least 32 take B[i] = max(63, B[i−32]+1). Some entries represent unreachable states, which can only loosen the bound. The waiting count never peaks above its pre-dispatch maximum. For a blocked batch it is bounded by min(3072−i, 1+floor(B[i]/2)). Its largest original-clock latency is at most B[i]+2+2 min(32,3072−i). Unblocked latency is at most 194 ticks. The maximum over indices is sharp in both regimes.

| Opening regime | Ready age | Waiting | Active | Latency |
|---|---:|---:|---:|---:|
| Warm | 157 | 78 | 32 | 223 |
| Cold up to 139 ticks | 233 | 116 | 32 | 299 |

Offering at t[i] = 2i attains every column in each row at initial availability 0 and 139 respectively. The upper bound leaves at least 44 of the 160 waiting slots unused, separate from 32 active slots, and at least 1,749 ticks of the 2,048 deadline unused. This covers the single resident server tariff and finite horizon only. It makes no timing claim for longer floods, extra per-batch work, physical device execution or the correctness of any response.

## Checks on the four panels

The compact sizes give cold openings 129, 131, 130 and 134. Among the 16 cold schedules the largest waiting count is 113 and maximum latency is 294. Across the 16 warm schedules they are 78 and 223. Two auxiliary schedules isolate the distinction between admitting a ready event exactly at timeout and a new event arriving one tick later.
