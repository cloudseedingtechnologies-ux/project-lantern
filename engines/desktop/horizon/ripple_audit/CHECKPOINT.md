# Ripple independent check

Completed in Codex Cloud on Linux x86-64. Two single-process standard-library replays on logical CPU 1 at nice 19, CPython 3.12.14 and 3.13.5, produced byte-identical receipts. The primary receipt SHA-256 is `5575b942b9c6726eebbe207a19d9f23b7503d82b6ac45f1b36d86cdad4332f8b`. The source inventory pins 12 files from the project tree. No preserved reader, challenge package or research data was changed.

## Reproduce

From this directory, pass the project root as the first argument to either script. It defaults to the parent. For each script the loader verifies all source hashes before executing its selected definitions. The compact arithmetic, original tariff, bank generation, selector and bulk path are original source sections. Unused imports and the unrelated mirror startup field are isolated. Both scripts use deterministic, newly constructed rows.

~~~bash
set -eo pipefail
sha256sum -c SHA256SUMS
taskset -c 1 nice -n 19 python3 -IBS audit.py .. | cmp - receipt.json
taskset -c 1 nice -n 19 python3 -IBS scratch.py .. | cmp - scratch.json
~~~

## Qualification scope

The 14 main controls cover all 65 blocks, the 321/322 high-to-medium transition, the 800/801 probe cutoff, fixed midpoint signs, cancellation, and a 512-bit folded numerator. Each medium and high fold is challenged directly, even when a preliminary F105 result would have ended the live path. The original grouped selector is then tested with full bulk equality, exact paid cap, one short and zero. An initial constant 1,024-score example took the direct shortcut. A signed fourth-coordinate variation in the reported fixture ensures the full medium path runs. At 1,024 distinct scores it spent 22,820 credits with 24,156 reserved. The separate scratch example reaches the all-factor layout on an eligible high query.

These checks exercise grouped arithmetic on compact source seals. They do not replay full batch selection, directional certificate generation, real-model inference, benchmarks or a blind panel. The principal caveat is storage lifetime. The full five-field layout with retained index and all high factors exceeds the logical scratch budget. Use one of the explicit schedules in PROOF.md and measure a native implementation before claiming real memory or throughput.
