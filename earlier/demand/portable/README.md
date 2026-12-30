# Lantern Demand • small CPU kit 1.0.0

Three stores the exact grouped counts and four sums for archival use. Four reads at most four live records per request. Line102 and Branch102 are comparison readers. These are bounded research implementations. All examples are synthetic. Preserve the input rows with any group representation, since group equality says nothing about physical order.

From the kit root, using the standard library on CPython 3.12 or 3.13

    set -o pipefail
    sha256sum -c SHA256SUMS
    python3 -IBS demo.py --self-test | cmp - expected.json
    python3 -IBS demo.py samples/joint39_0.bin 1
    python3 -IBS demo.py samples/joint39_1.bin 1
    python3 -IBS demo.py samples/above.bin 1 --cap 24317

The first member of the joint pair returns 0001 0000 0000 0000, the other proves IMPOSSIBLE. Their 39 scalar count moments from degree 0 through 38 agree. The earlier member of the one-lane pair is impossible and its partner returns 0004 0000 0000 0000 at q = 16. For the final command Four runs one credit short, withholds its answer and reports HOLD. A lower cap can affect different implementations differently. All caps are numerical query credits. They exclude setup, independent verification and transport.

The input is exactly 2,048 packed little-endian <5h signed rows. The first tick is a key and the other four are values. Every tick must lie in [−128,128]. Query ticks are nonzero integers −16 through +16. Y = Σ exp(qk/512) v / (128 Σ exp(qk/512)). The output consists of four actual BF16 words. YES means the gate proves 100 ‖Y−Z‖² ≤ ‖Y‖². IMPOSSIBLE means even a nearest BF16 vector fails strictly. HOLD supplies no result. Compare signs separately from numerical accuracy. The rounding conventions have been checked on finite examples. Correct rounding on all possible inputs is not asserted.

Use parcel.Four(raw, optional_packet).ask(tick) for uninstrumented full-budget access, following demo.py for import order. For Three, parcel.verify_three(raw, packet) checks original group equality. No unauthenticated low-level packet is a valid input to a reader. Three’s variable-length inverse is an offline operation. A valid digest from a trusted copy is necessary for physical stream identity.

The complete Demand release contains the witnesses, independent references, prices, failure history and replay. This kit has only the synchronous check and eight physical examples. New high-table policies and retrospective moment studies are outside the kit. No network or GPU is required. Real V72 remains on HOLD.
