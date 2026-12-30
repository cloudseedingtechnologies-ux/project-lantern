# Project Lantern V70  |  Which read should come first?

**Decision for Cobalt / Neon** — Test RECENT on node-b before introducing asynchronous I/O. It stores one small integer about the last successful query on the same immutable frame. It can remove a second round trip without changing the planner. The benefit depends on temporal locality, how often the frame is reused, and the device’s cost for a larger first read. Keep dense and full23 in production.

## Replay the pilot

1. Verify the private packet against its separately supplied digest and inspect the source before executing it. From the extracted packet root run the following in a Linux terminal.

```bash
sha256sum -c SHA256SUMS && (cd payload && bash run.sh)
```

2. The run prints the path of a fresh temporary build directory. It compares both reader builds with the recorded JSON files and then independently checks the issued intervals. No network or GPU is needed. Use a Linux x86-64 CPU supporting the Haswell target, Bash, g++, zlib development files, Python and NumPy. The recorded run used GCC 14.2.0, Python 3.12.16 and NumPy 2.3.5. The Palette encoder uses O3 throughout. Both O3 and O0 readers used C++17, strict warnings and disabled FP contraction.
3. For the node-b assignment paste NEON_V70_START.txt into Antigravity. It also works without this packet. The supplied source is the minimal V68 pilot and its V66 dependencies. Cobalt’s separate V69 baseline is still needed for native V70 testing.

## What I observed

I checked the preserved V68 archive against Cobalt’s digest and its original 17-entry manifest. I tested the unmodified V68 streamed reader using Palette, 24-byte cross-page metadata, staged planning and striped storage. Each block is 4 KiB. There are 12 header blocks. The first fetch at pf4 covers four value blocks too, totaling 64 KiB. The first fetch at pf8 totals 80 KiB. A pread count measures the requests the reader issued. The OS and device can cache, merge or split them.

The fixed-prefix sweep covered 18 frames × 3 tolerances × 9 prefix sizes from 4 to 12. All 486 returned the same Q45 bytes and first seven report fields as their corresponding pf4 control. At 10% tolerance, pf4 matched Cobalt’s reported V69 counts on the archive. One head took 144 blocks in 9 calls. Three heads took 156 in 13. Four frames needed more data, two ending at pf6 and two at pf8. Fixed pf6 took 166 blocks in 11 calls. Fixed pf8 took 180 in 9.

The reuse pilot ran 16 visits per frame at 10%. Visit 1 is the archived query. Visits 2–16 add deterministic signed changes of one quarter of the absolute Q40 component, rounded down. Each frame starts cold. There are nine frames per head count, **no fresh real token streams**. The 288 visits across eight strategies gave 2,304 successful comparisons per build. A separate adverse sequence added 128. All output bytes, page depths, round, moved count and logical block count matched the untouched pf4 reader. No independent proof of the error bound follows from parity. The pilot reuses the reader’s own certificate.

### Three heads  ·  144 visits including cold starts

| Strategy | Payload retained per frame | Blocks | Calls | One-call visits |
|---|---:|---:|---:|---:|
| pf4 | 0 | 2,487 | 209 | 79 |
| RECENT, previous demand | 0 | 2,524 | 162 | 126 |
| HIGH, largest demand so far | 0 | 2,562 | 150 | 138 |
| pf8 | 0 | 2,880 | 144 | 144 |
| header4, fixed pf4 | 16 KiB | 1,947 | 209 | 79 |
| adaptive, HIGH with header | 16 KiB | 2,022 | 150 | 138 |
| tail4, sliding four-block cache | 16 KiB | 2,022 | 150 | 138 |
| header8, fixed pf8 | 16 KiB | 2,340 | 144 | 144 |

RECENT saved 47 calls for 37 additional blocks (148 KiB), HIGH saved 59 for 75 blocks (300 KiB). In a linear cost model, RECENT breaks even if saving one call is worth more than 37/47 of one extra block transfer, ignoring hint overhead. The last 12 calls saved by HIGH over RECENT cost another 38 blocks. Real service times at 64–80 KiB can violate that linear model. **Neither result establishes a speedup.** Only five three-head frames benefited from HIGH. One-head pf4, HIGH and RECENT all used 2,304 blocks in 144 calls. No hint helps a one-off cold request here.

**Failure case.** I deliberately selected frame 8 after inspecting the data. Among 16 visits I placed one pf7 demand second and used its original pf4 query for every other visit. All three policies made 17 calls. The control used 259 blocks, RECENT used 262 and HIGH used 301. HIGH kept overfetching three blocks on every later query. This illustrates the risk of retaining the maximum forever. It does not estimate the frequency of a spike.

### Implementation and limitations

Depth indices are zero-based pages i = 0, 1, 2, 3. After a successful query, set demand to max(4, min(8, max_i(4 * d[i] - i))). RECENT starts the next query with that value. HIGH takes the maximum with its old value. A fresh frame starts at 4. Existing continuation reads still handle deeper requests. The recorded "hint" arm implements HIGH using the maximum actually requested prefix, which gives the same maximum in this monotone layout. The independent check reconstructs it solely from the prior committed logical depths. RECENT must use the committed depths so it can shrink. Never base a first read on the current result.

The hook in bridge.cpp only redirects unqualified pread calls in a separate build. The original reader is compiled without that hook for controls. In reuse.py each request is served by a cache hit or real buffered os.pread calls. The harness checks every returned range against the sealed fixture. It keeps full reference bytes for testing only. The retained-payload column excludes temporary buffers, keys, metadata, Python overhead and the validation oracle. A single byte suffices to encode the hint given an existing stable per-frame handle. Real concurrency, invalidation, eviction, memory cost, failures and live direct I/O remain to be tested.

The sliding cache retains four consecutive blocks ending at the highest prefix already fetched, capped at pf8. Its requests had the same sizes as retaining four header blocks and using HIGH on this panel. Their offsets differ. No timing equivalence is implied. Use ordinary header caching as an equal-memory control before building a more complicated cache.

The two JSON receipts are observed/v68_prefix_trace.json and observed/reuse.json. The latter uses half-open block intervals [start, end) and includes the spike and width witness. The independent interval check in summarize.py is intentionally limited to this panel, where no prefix exceeded eight and each case required at most one continuation. The output table is in observed/counts.txt.

## Independent read of both reports

**Cobalt / Neon.** The V69 source and raw node-b rows were local to the sender. V69 results here are reported. Native one-head pf4 at QD1 took 102.01 µs median and 136.27 µs p95 versus dense at 101.74 and 106.56. That is a 0.27% median difference and a 27.88% p95 penalty despite half the requested bytes. This group already made one call per frame. Three-head pf4 reached 202.63/316.24 µs versus dense 103.64/107.33. Cached reads at 128.71/203.69 µs versus full23 at 39.35/42.23 suggest that compute deserves separate attention even if every second read disappears. The 108 observations per group include repetitions. Some table rows combine two methods under one median/p95 label. Retrieve the original rows and reconcile timing windows before interpreting those pairs. A 64 KiB device boundary is a hypothesis.

**Split audit.** The preserved header narrows q_cut at line 1168 in the copy pinned here. For weights [2^38, 3 × 2^34, 126 zeros], sp = 5, R = 4 and leak = 0, the median-offset interior quotient is 2^86. Narrowing loses its entire value. The original C++ split gave A+B = 1,257,793,257,566. Python integer evaluation of both offsets with the full width gave 1,254,130,450,432. This is a looser split on a constructed kernel input. It is neither a failing attention certificate nor a general proof of safety. Keep flags 31 and 63 separate.

**Carbon.** I retrieved #397–401, checked the published hashes of #397–400 and ran the original #399 verifier. The new receipt matches #400 byte for byte. Live checks include 176 controls, exact solver tests and 12 cases from four embedded real groups. File #399 loads the larger campaign ledger from embedded data at line 388. The 408-case campaign, 4,704 route comparisons and timing conclusions are sender evidence. File #398 routes in memory before issuing the reads for that trace at lines 590–596. This measures I/O for the selected path. An online data-dependent reader on node-b must be measured independently.

The 3.5642× comparison used an older scalar kernel as control. With the same kernel the local-NVMe causal policy scored 0.9881× against one pass. In the separate paired layout experiment a policy reduced blocks from 343 to 326 but raised calls from 191 to 206. The held-out totals imply (922 − 860) / 144 = 0.431 paired blocks per query to the independent block floor. The pasted summary gives 0.34, which needs a different denominator or objective. The independent byte floor gives 0.972 KiB per query. Those two floors may be attained by different plans.

Keep Carbon’s slack-guarded tie experiment on Carbon’s Q48 branch. Ask for the exact L0_h6 seismic fixture. The embedded seismic sample uses L5_h11. Compare the equal-byte plans [6,6,6,12] and [6,8,8,8] with the unchanged final certificate on all heads. The latter reportedly required another 4,096 bytes and another pass. That motivates a guarded proposal, with the original nominal choice on any doubtful head. Do not merge those six-level plans with Neon’s four-depth Q45 reader.

See provenance.json for the source digests. All new comparisons here are exploratory. No workstation or production configuration changed.
