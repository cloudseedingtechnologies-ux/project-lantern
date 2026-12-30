# Lantern Duet • CPU reader kit 1.0.0

Use these private synthetic examples for independent verification. Standard CPython 3.12 or 3.13 on Debian 13. No third-party package is required. Check the archive against the external SHA-256 first. From the extracted folder in Bash

    set -euo pipefail
    sha256sum --quiet -c SHA256SUMS
    python3 -IBS smoke.py | cmp - expected.json
    python3 -IBS delivery8/binding.py | cmp - binding.json
    python3 -IBS delivery8/demo.py samples/duet08.bin 1 --pin samples/duet08.json
    python3 -IBS delivery8/demo.py samples/duet09.bin 1 --pin samples/duet09.json
    python3 -IBS delivery8/demo.py samples/duet25.bin 1 --cap 0
    python3 -IBS delivery8/demo.py samples/duet25.bin 1 --method DuetLocal

08 and 09 have the same nearest BF16 words at +1. 08 delivers 0000 0000 0000 8001. Even that nearest vector fails for 09. 24 is infeasible there. 25 certifies be10 8000 8000 0000. A zero budget yields HOLD and no words. The smoke test tries five readers, exact credit limits and 40 inadequate budgets. Its numbers are test controls outside the panel totals.

The wire is 2,048 consecutive little-endian <5h rows. Each holds a scalar key and four values, all integer ticks from −128 through 128. Query q must be a nonzero integer of magnitude at most 16. The target is Σ exp(qk/512)v divided by 128 Σ exp(qk/512). The required error test is 100 ||target−output||² ≤ ||target||², applied to the returned BF16 words. The independent reference uses wider integer intervals outside the numerical budget.

Use a pin supplied independently of a new candidate. The bundled examples assume a verified external kit digest. A freshly computed receipt records a local observation. A matching packet alone cannot identify the raw input. The binding demo includes two different streams with the same response and twenty-five negative checks. To compare new data, keep the exact original and a receiver-side digest. Never use internally regenerated pins to authenticate a transfer.

The larger Desktop Duet 1.0.0 release includes the evidence, separate challenge, timing records, proof notes, failed trials and original replay. The small kit contains the frozen readers. Keep the post-draw zero shortcuts in the larger package separate. Synthetic CPU qualification only. Real V72 remains on HOLD.
