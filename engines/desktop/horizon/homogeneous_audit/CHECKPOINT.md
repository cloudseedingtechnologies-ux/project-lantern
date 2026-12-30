# Independent Beam check • post-draw study

**Completed in Codex Cloud, Linux x86-64.** Single low-priority process on logical CPU 3. No real or blind records were opened. This is an exact branch audit with synthetic examples. It leaves the parent reader, policy and evidence unchanged.

The source inventory in `sources.sha256` pins ten project files, including both reviewed Horizon 1.3 modules. The script checks these digests before loading any of them. It executes contiguous original kernel definitions with isolated dependencies to avoid importing unrelated routing and dense machinery. In particular, the unused external startup field for the mirror is a placeholder. Reader selection is tested through the original choose function. The audit does not run complete model inference, the entire policy wrapper, the optimization adapter or any prior challenge.

Run in this directory, with the pinned project tree as the parent. If relocated, pass that tree as the first argument after the script name instead of `..`.

~~~bash
set -eo pipefail
sha256sum -c SHA256SUMS
taskset -c 3 nice -n 19 python3 -IBS audit.py .. | cmp - receipt.json
taskset -c 3 nice -n 19 /usr/bin/python3.13 -IBS audit.py .. | cmp - receipt.json
~~~

CPython 3.12.14 and 3.13.5 produced byte-identical receipts, SHA-256 `78658e5aa92fe0b4df982529ab0df970bd4d80ccbb7d0caac68902a6f1a8e806`. Reproduction requires only the pinned sources and standard library. No random seed is used.

| Check | Result |
|---|---|
| ROM entries and composed scores | All 273 floors and 4,097 scores checked |
| Signed product controls | 1,470 matched exact signed floors |
| Legal projected examples | 15 with exact, one-short and zero decision caps |
| Adjacent BF16 midpoints through magnitude 1 | All 16,256, plus near-contact controls |
| Fixed-lane tests | 1,440 |
| Synthetic gate samples | 134 margin, 71 exclusion, 7 overlap |
| Four-coordinate displacement corners | 3,392, including ambiguous nearest answers |
| Refinement reference checks | 120 calls plus direction and count controls |
| Scheduling | 19,965 boundary cases, all five plan variants |

The seven overlapping examples are synthetic internal states and remain unresolved. They are not seven demonstrated physical failures. The two hidden-contact families in PROOF.md are mathematical existence arguments. Actual fixed contacts and a masked nonfixed counterpart were tested on constructed projected inputs.

Any changed reader needs a new source inventory and a new audit. Keep true feasibility, delivered accuracy, signed nearest certification, scheduling denials and resource costs separate.
