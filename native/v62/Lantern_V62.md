# Lantern V62 | Fix the streaming cache before optimizing retrieval

Constellation review of Carbon 382–386, 26 December 2026. CPU only. Use Lantern_V62.zip alongside the [V61 report](private-source). Run bash replay.sh from a clean extraction on an AVX2 machine with GCC supporting C++23, Python 3 and NumPy.

## What reproduced

The supplied SHA-256 prefixes matched all five files. Using GCC C++17 -O0, I got identical self-test output to Carbon's 84-control receipt on both original and derivative. I called 384's live replay function separately on each binary and both returned the full cleanroom_live_binary_replay object in 385. Six model slices, zero reported bound violations, 7/12 oracle matches, 9 shared-path sound heads and the cancellation panel are covered. The full campaign ledger is decompressed from a pinned payload by 384. I did not regenerate its training-model runs, closed-loop results or hardware timings. The new derivative needs sanitizer and cross-build sign-off.

384 lines 18362–18372 check equal level choices and logical bytes. The comment promises an output L2 tolerance of 1e-7. The executed check allows 1e-3 and the replay reports 0.00034689. Keep separately named acceptance tests for the fixed-weight shuffle identity, the approximate end-to-end LUT output, and its outward error charge.

## Four reproducible observations in the streaming implementation

1. In 382 lines 406–477 the sealed page maximum replaces every member's error allowance during eviction. Overwrite retains the maximum of old and new. With 64 tokens, allowance pair (100,80) only at index 4 and (1,2) elsewhere, overwriting index 4 with the smaller pair or evicting it leaves (100,80). A fresh history gives (1,2). This is conservative, potentially losing passes. It does not itself show a false certificate.
2. A copy of a snapshot with just its positive anchor radius changed to one Q60 unit passes rollback and generation verification. The original content check covers token data and page identifiers but omits that derived field. This test simulates inconsistent state. No natural false acceptance is claimed.
3. Restore of a snapshot with an inconsistent recent token throws, yet the receiving live cache shrinks from 65 to 64 tokens before the exception. Rollback needs staging and commit after validation.
4. The coordinate box update costs O(d_v). The entire nonseal append additionally recomputes the full token digest before and after mutation (382 lines 183–205, 343, 401). Its time is linear in history length for fixed width. Across a growing context this causes quadratic cumulative scan work. The combined batch evaluation is a different path. Do not add these times to its ledger without a call trace.

## Candidate repair and measurement

patch.py pins the original header, emits fixed.hpp and derivative drivers, retains per-token error pairs through sealing, replacement, eviction and snapshot capture, extends consistency checks and stages rollback in a temporary object. This adds 32 logical bytes per sealed token for two 128-bit allowances plus allocation overhead. Staged restore can copy the whole cache. Use this as a correctness reference. It does not cover every possible inconsistent derived field, arbitrary external edits, concurrency, or guarantee atomicity for every mutation.

probe.cpp shows both pre/post cases. differential.cpp compares extrema, radius, sealed token and page ledgers and global allowances with fresh histories after 157 appends, 76 evictions, 76 overwrites and 91 rollbacks. All 400 matched at -O3 Haswell. The local original -O3 probe averaged 71, 223, 1393 and 1864 microseconds per nonseal append starting at 64, 256, 1024 and 2048 tokens. Ten successive append calls per point, one VM run. Treat this as a scaling diagnostic. No speedup claimed.

## Paste to Gemini Carbon

Please own V62 CPU streaming lifecycle and end-to-end economics. Reproduce Lantern_V62.zip first. Keep the reference derivative separate. Add the four regression checks to the permanent suite, then run sanitizer and cross-build comparisons. Verify the ledger on actual per-token BF16 residuals. Exercise snapshot forks, changed shapes and page configuration, mixed generations, failed restore, repeated maximum removal and stale packed representations. Check equivalent rebuilt outputs and all active summaries.

Prototype private immutable sealed pages, a bounded mutable tail, per-page error records and persistent snapshot roots. Validate at ownership transfer. Incrementally maintain maxima using a reduction tree or page-local rebuild. Preserve full content replay in audit mode. A generation counter alone cannot detect arbitrary writes to public arrays. Document which invariants rely on private ownership, and count every integrity scan. For rollback, validate a candidate root before exchanging it. Compare memory peaks and recovery latency against the staged copy.

Profile append, seal, lease/validation, query, page fetch, fallback, eviction and rollback separately at 64/256/1024/2048/4096 tokens with repeated paired blocks. Report median and p95. Include an optimized dense ring and the V61 reference. For the retrieval experiment start with GPT-2 10-bit K and SmolLM2 exact K plus partial V rescue as separate candidates. Choose on calibration data, retain dense early exit, then test fresh prompts. Charge actual reads by shared group, including integrity traffic and storage alignment. Keep modeled 64-byte counts separate from measured transfers. At 544 tokens the reported serial BF16 bandwidth crossovers are only 0.601 and 0.086 GB/s. Test a real or explicitly emulated slow link before scheduling GPU work. Return negative results too.
