# Lantern Orbit reader kit • version 1.0.0

A small private demonstration for two-key synthetic attention on a CPU. Check your copy of the ZIP against the independently supplied SHA-256 first. Use a fresh private directory. After extraction, run the following from inside this folder on Debian 13 with standard CPython 3.12 or 3.13. No third-party packages or external data are needed.

    set -euo pipefail
    sha256sum --quiet -c SHA256SUMS
    python3 -IBS smoke.py | cmp - expected.json
    python3 -IBS delivery9/probe.py samples/orb24.bin -11 -5 --pin samples/orb24.json
    python3 -IBS delivery9/probe.py samples/orb25.bin -11 -5 --pin samples/orb25.json
    python3 -IBS delivery9/probe.py samples/orb25.bin -11 -5 --cap 19708
    python3 -IBS delivery9/probe.py samples/c04_hinge.bin 9 -2 --pin samples/c04_hinge.json
    python3 -IBS delivery9/probe.py samples/c04_hinge.bin 9 -2 --policy Sign --pin samples/c04_hinge-Sign.json

Both 24 and 25 have nearest BF16 words 8000 0003 0000 0000. The first is impossible at exactly 10%. The second passes at 19,709 credits. One credit less withholds the result. The separate historical example shows a proved negative underflow on the older Split route. Sign is an exploratory post-draw rule. It consumes additional credits without changing the represented value.

## Reading the result

Only the delivered field contains a reader answer. An impossibility or refusal has no delivered words. The offline reference field is calculated separately from the original rows. It uses wider arithmetic and is outside the online budget. The kit checks each actual delivery and cross-checks two independently written physical references. A stale query, corrupted file or inconsistent input must be rejected. The pin covers a stream, route, format, policy and packet. The returned receipt also identifies the query and budget. A brand-new observation without an independent pin has no authenticated upstream provenance.

A wire has exactly 20,480 bytes. The first 14,336 bytes are 2,048 seven-byte little-endian rows. The six 9-bit fields encode two keys then four values as ticks plus 128. Use integers from -128 to 128, with unused bits and trailing bytes zero. For a nonzero integer query (a,b) with |a|+|b| ≤ 16 use weights exp((ax+by)/512). Divide the weighted sum by 128 times the sum of all weights. Require 100 times squared Euclidean error ≤ squared norm of the target, for the actual four finite BF16 outputs.

The full Desktop Orbit archive contains the generator lock, controls, higher precision proof, separate decision records, costs and independent retesting instructions. These private examples concern the bounded synthetic problem. Real V72 remains on HOLD.
