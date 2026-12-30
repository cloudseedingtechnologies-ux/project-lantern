# Follow-up findings | 28 December 2026

These investigations followed the frozen P/X comparison. The primary reader and the test set did not change.

## A tighter direct guarantee on signed differences

PROOF.md proves a bound below 1/200. The 32 cases are eight streams × four queries. The following two refinements use the same exact table and query credits.

1. Bound the exponential separately for each magnitude $j=|q|$. Use $e^{j/4}$ bounded above by its degree-24 Taylor sum plus its first omitted term divided by $1-j/104$. Replace $1025^{11}$ by $(1+1024/j)^{11}$. The general subnormal-safe formula yields $B\le0.003931614397$ by split_bound.py.
2. Every nonzero coordinate is in fact normal at the proposal. The binomial row structure forces every nonzero coordinate to have exactly the same cancellation ratio $\kappa=h^{-p}$. Apply the perturbation calculation separately to each one. With $U=4/3$ and $K=1025^{11}$ for $j=1$, or $U=55$ and $K=513^{11}$ for $2\le j\le16$, set $d=U2^{-128}$ and $\eta=(K+1)d/(1-d)$. Here $e^{1/4}<4/3$ by the geometric series. Each nonzero clipped midpoint has magnitude at least $(1-\eta)/(128K)>2^{-126}$ since the true magnitude is at least $1/(128K)$ and clipping toward the target cannot increase the error. A coordinate with zero input vector component remains exactly zero in the direct box.

Within each normal BF16 binade, successive positive words are $j u,(j+1)u$ with $128\le j\le255$ and spacing $u$. The largest relative error of nearest rounding on this interval is at their midpoint, $1/(2j+1)\le1/257$. Negative intervals are symmetric. Summing squared errors gives the same vector factor. The error for every direct-box target therefore satisfies

$$B_{\rm direct}\le\frac{2\eta+(1+\eta)/257}{1-\eta}<\frac{1}{256}.$$

The rational upper bounds rounded toward +∞ in trillionths are 3,901,372,983 and 3,891,260,735 respectively. Run normal_bound.py. This guarantee applies to X, the sparse direct list below, and P when it actually uses detail. The general early gate stays at exactly 1/10. No new query-side oracle or test is required. The premise includes every nonzero common vector in the stated tick range, both query signs, all legal shifts, and multiplicities $2^{11-p}\binom pj$ with $1\le p\le11$.

## A variable root format, tested after the main draw

The follow-up reader S tests a layout suggested by the three sparse families in the fresh data. The number of distinct keys is accumulated by P during sealing. A signed 16-bit key, unsigned 16-bit count and four signed 24-bit sums take exactly 16 bytes. For at most 31 distinct keys, put this sorted list in slot 1 with the count in byte 511 (zero-based). Copy the old root into slot 2, whose displaced value is exactly reconstructible by adding slots 4 and 5. Keep all other records. Above 31 use the unmodified tree. Padding makes the last byte of the ordinary root zero. The reference implementation uses a separate host copy to check reversibility. An in-place builder needs just the existing buffers.

Every reader invocation pays for the tag comparison. On sparse streams try the direct list, then the original root on failure. Dense streams use P. The list performs exactly the same arithmetic in the same order as X except for the empty-bin comparisons. Sparse work is at most $1+31\cdot45+600+500+2\cdot550=3596$ credits. Dense work is at most 13,766. Both schedules fit the limits. Since P and sparse S try the same two boxes in opposite orders, the **set of certified requests is identical** for every correctly sealed input. The first passing vector and its cost can differ. There is no universal cost ordering.

The replay shows 240 sparse first passes, 911 ordinary root passes and one full detail pass. S preserved all 997 successful G vectors and changed exactly four P vectors. It spent 1,475,012 credits compared with P's 1,698,434 on the same 1,152 requests. Every requested target would cost one more comparison under S. The displayed 13.15% aggregate saving depends on this panel mix. This is an exploratory result. It received no extra credit in the main comparison. The extra sealing work and hardware latency of packing the list are unmeasured.

### Control correction

The first supplementary script sparse.py stopped at its dispatch self-test. It classified a negative sentinel for the order-15 control as if it were a physical key count, and used the final stage as a proxy for the initial route. The real count was 16. A larger query can succeed on the initial sparse route, while query 1 must abstain. The preserved sparse2.py changes only that assertion to inspect the first attempted route against the actual count. It also checks both records were read before abstaining at query 1. The generator, solution and main run are unchanged. Use sparse2.py for replay.

### Is 31 the best switch point?

The separate locked cutoff.py diagnostic creates 36 support sizes, two row patterns, two degrees and four queries (576 paired calls). Each pattern contains 1,024 rows and either matching or negated copies. Both layouts agree on all BF16 words and every P call ends at the root. S costs less in aggregate at each support size 1 through 23. Its savings over 16 calls are 64 credits at 23, −648 at 24 and −5,568 at 31. At 32 the ordinary path returns and S pays just one extra tag comparison per request. Some individual calls already cost more at 22. These are deliberately easy roots. Harder inputs may shift the crossover. Freeze both policies before a new randomized comparison, with cold signals, alternating signs, close keys and a range of reuse counts. Do not tune on those outcomes.
