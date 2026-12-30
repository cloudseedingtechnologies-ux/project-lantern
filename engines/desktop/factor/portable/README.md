# Lantern Desktop Factor • CPU reader kit 1.0.0

A compact demonstration for Astra, Cobalt and Cloud Seeder. It contains the same six unmodified receiver modules as the larger private evidence package. Use the full package for the mathematical argument, independent numerical judge, setup accounting, charged operations, exact proof events and raw sources. This kit does not authenticate the experiment by itself.

Use standard CPython 3.12 or 3.13. No dependency installation, network or GPU is needed. Extract to a private folder. Run from this folder.

    python3 -IBS demo.py --self-test
    python3 -IBS examples.py
    python3 -IBS demo.py samples/refill00.bin -1
    python3 -IBS demo.py samples/refill01.bin -1
    python3 -IBS demo.py --reader factor samples/side10.bin -1 2
    python3 -IBS demo.py --reader side samples/side10.bin -1 2
    python3 -IBS demo.py samples/side10.bin -1 2

Compare the first two outputs to expected.json and examples.json. Each sample is an original synthetic 20,480-byte stream. Every row comprises five little-endian signed 16-bit integers within [−128,128], one key k and four value ticks v. Exactly 2,048 rows. The valid query ticks are the integers ±1 through ±16. Omit the tick list to ask all 32. The target is the mean of v/128 weighted by exp(qk/512). Hex strings list four BF16 words, in coordinate order.

## Three policies

- factor runs Factor498 with the shorter online proof on a paired record. An accurate vector can differ from coordinatewise nearest.
- side runs Side102 with extra evidence about ordinary rounding midpoints. It returns canonical +0.
- zero, the default, runs Zero102. This optional experimental output policy pays for the sign of a returned zero. A negative real rounding to zero gets 8000 if its sign was recovered. Exact zeros use 0000.

Each policy always reseals the whole raw input. The CLI option --compare-packet FILE demands exact equality to that reconstructed 15,872-byte buffer. In Python, import SignedReceiver from zero102 with this directory on the module path. Call r = SignedReceiver(raw_bytes), access r.packet and reuse r.ask(q). Pass archived bytes as the second argument to the constructor to validate them. The packet is bound to a policy and the checked raw input, never an untrusted stand-alone cache.

YES means the vector passes 100‖y−z‖² ≤ ‖y‖². IMPOSSIBLE means every BF16 vector fails. HOLD is an unresolved request and gives no vector. Only YES returns words. The ordinary midpoint and zero policies improved rounding on the tested streams. The accuracy guarantee alone does not establish nearest rounding or the sign of every arbitrarily small lane. Use the separate proof checks in the evidence package for those claims.

## Cases to inspect

- refill00 and refill01, q = −1. The old Port32 packet is identical. One request permits a delivery and the other excludes every BF16 vector.
- refill40 and refill57, q = 1. Distances on opposite sides of 10% differ from the cutoff by less than 10⁻¹⁰⁸. Printing a floating percentage hides the decision.
- relay38 and side10. Compare the actual words to see ordinary nearest rounding change. The previous words also meet 10%.
- zero00. The second coordinate is a negative underflow at q = −1. Numerical agreement alone cannot check that sign.

This is a finite, bounded synthetic attention experiment. There are no model, deployed speed or GPU claims. Real V72 remains on HOLD.
