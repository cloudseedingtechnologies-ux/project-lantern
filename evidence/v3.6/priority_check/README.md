# Preserving the original cold schedule at the optimal admission count

Run `python3 -IBS replay.py` here. This post-draw check independently reconstructs all six rows of results/priority.csv. It uses the frozen fresh draw, producer CSVs, table lengths and its own rank equations. It never imports the production reader, generator or online timing code. It recomputes the signed slot encoding and question order, original cold masks, active occupancy, batch positions, timestamps, loss identities and every full success digest. These are scheduling and binding checks, conditional on the signed records. The first checker draft compared a 390,144-offer old-mask count with the entire million-offer denominator and failed the aggregate assertion. The preserved draft is before_horizon_mask.py.txt. The corrected checker slices that denominator at the endpoint.

## Model

Original demand is exactly t(i)=2i, zero based. Use one-based offer ordinals throughout the formulas below. The ordinal r is ready at tick 2r−1. The number N of offers is agreed before admission. O is the cold opening in 129 through 134. v3.5 uses 160 waiting and a separate 32 active slots. The candidate is eager streamed output, 384 per group, Q ∈ {704,736} live slots, price 1+2n. Release an item before admitting at the same tick. Admit before launching. A queue slot holds one address until that item's commit. No extra time, numerical tolerance or delivery credit is granted.

At Q=736 the ring is 1,104 bytes. Include 64 for trusted identifiers, 1,024 working, 128 for control and fixed counters, 8 for two timestamps and 8 for one output. At the historical maximum 8,283-byte wire size the total is 10,619. No loss list or success mask is required by the policy. The observer reconstructs these offline.

## Rejection phases

The original cold dispatches occur at O+65k while substantial demand remains, since at least 32 requests are waiting and every service period supplies at least another 32. Before the first refusal the stock there is ceil((O+k)/2). Just before batch k=321−O the 161st waiting arrival is rejected. Its ordinal is

    n0 = 32(321−O) + 161 = 10433 − 32O.

Every two full service periods bring 65 arrivals and release 64 waiting slots. From that phase the same overflow repeats at n0+65j. An earlier end cannot introduce a new refusal. Every admitted old item is timely. The worst wait for the next five launches plus the active completion is below 2,048 ticks.

The proof in clock/README.md for eager output extends to either Q by replacing 704 with Q and 1,406 with 2Q−2. In particular let

    H(Q,O) = Q + sum_{d=O}^{2Q−2} min(384, ceil(d/2)).
    z(j) = H(Q,O) + 1 + 769j.

The ordinary eager policy loses exactly the z(j) through N. Its bound is also necessary. With R losses the launch offset d=S−2I, S the launch time and I the number already served, increases by at least one per batch. Whenever more than Q successes remain, d≤2Q−2+2R or the stock before the next commit exceeds Q. Each integer offset contributes at most min(384,ceil(d/2)) outcomes. Thus N−R ≤ H(Q,O)+768R and R ≥ max(0,ceil((N−H)/769)). This counts all timely obligations. It does not optimize the number of YES over NO outcomes.

## Shift theorem

First restrict z(j) to those no larger than N. For each such z refuse w=z−((z−n0) mod 65). The old policy refused every w. Windows [z−64,z] are disjoint, so each z accounts for exactly one w. At the critical saturated launch S, the ordinary overflow z is ready at S+2. Its replacement w becomes ready in [S−126,S+2]. During [ready(w),ready(z)) the admission count is down one when w differs from z. Outside these intervals the counts agree.

Each affected launch is surrounded by full groups lasting 769 ticks. Only S can be in its window. Before S the previous dispatch is already committed to its members. At S the ordinary occupancy is Q and the adjusted occupancy is Q or Q−1, both at least 384. Therefore the same full group size is available. Induction preserves the launch times, sizes and sequence of commit times. Occupancy can only decrease in the early-refusal intervals. At any position in successful order, the shifted offer is at least as late as its ordinary counterpart and is ready by its launch. Its delay cannot increase. The 736-case worst admitted delay is at most 1+2×736+2=1,475. The shift attains the minimum R and loses none of the original v3.5 cold successes at that same N.

## Counterexamples to broader claims

The horizon matters. For Q=736 and O=131, z=413,855 and w=413,791. A blind shift at w loses one unnecessary item if demand stops at 413,854 instead. In controls.csv all eight cap and opening pairs cover all 65 phase offsets since 769 and 65 are coprime. Each has an explicit endpoint where premature refusal is suboptimal. No guarantee for arbitrary gaps, altered prices or unknown end times is implied.

The predecessor is specifically the v3.5 cold schedule. If the ordinary eager trial reaches the minimum refusal count but rejects an old success, protecting both their full sets would require more successes than the bound allows. The new shift may replace an ordinary eager success to protect the earlier commitment. All longer traces are repeated demand on already checked numerical grids.
