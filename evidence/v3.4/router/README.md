# A fresh scalar router comparison

Run `python3 -IBS replay.py` in this directory under CPython 3.12. The source pin list precedes the single local random seed. The hash in results.json covers the ordered family, physical input digest, query, decisions, words, tariffs, visits and final stage for every paired trial. This freeze is local, with no third-party timestamp.

The untouched route27.py comes from Cobalt's Mission 6 package. The two unscreened pattern generators, late26.py, weighted seal and numerical referee come from Astra's v2.6 release and its pinned ancestors. tuned.py is Cobalt's row builder from audit_v26_and_bench_v27.py lines 503–575, with its two library imports. We omit the search function that selected cases known to beat late26 in the enriched original panel. Instead we draw one candidate target per stream over the 289 to 330 band. No attempt was retried or removed. Each family contributes 96 streams, each with four signed queries. Every generated input differs in physical bytes from all 2,148 prior digests in prior_digest.txt. This is a new synthetic seed using existing pattern families. Novelty relative to every private external stream is untested.

| Panel | late26 credits | route27 credits | Difference |
| --- | ---: | ---: | ---: |
| General | 250,120 | 250,120 | 0 |
| Ridge | 341,595 | 344,297 | +2,702 |
| Target range | 750,003 | 789,686 | +39,683 |
| All | 1,341,718 | 1,384,103 | +42,385 |

Both policies certified all 1,152 answers with the same BF16 words. The separate 768-bit enclosure referee checks containment, 32 corners per ordinary box and exact inclusive 1/10. No impossible or unresolved requests occurred. Four of 64 early attempts avoided an eight-shard fallback. Route27 used fewer credits 4 times, more 111 times and identical credits 1,037 times.

The unchanged Meter reports reader arithmetic. The extra sensitivity charges one unit per integer field, 115 per root plus 1,285 per complete eight-shard decode. It yields 1,636,108 vs 1,673,353. Separately priced summary traffic falls from 2,160 to 2,128 512-byte records. At equal unweighted arithmetic prices it would take more than 42,385/32 extra credits per summary read to reverse the ranking, or 37,245/32 after adding the decode fee. Byte counts here cover summary records only. Public ROM accesses are part of the arithmetic tariff. No seal generation, offline independent referee or timing claim enters these reader totals. The original study intentionally included 128 streams engineered for an early rescue. Its 29.83% saving against late26 and this cost increase describe different workloads.
