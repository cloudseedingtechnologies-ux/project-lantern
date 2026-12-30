# Horizon 1.3.1 • private CPU reader kit

The extras are experimental. Harbor keeps Shore's numerical reader and adds signed contact proofs derived from the source. The alternate bank uses Ripple. Tide is the frozen predecessor for the Valley challenge. Choose one method and bank for the whole batch. These scripts use offline Python on synthetic data only.

From this directory on Debian 13 with CPython 3.12 or 3.13, check the enclosing ZIP pin first. Then run the following.

    set -euo pipefail
    sha256sum --quiet -c SHA256SUMS
    python3 -IBS smoke.py | cmp - expected.json
    python3 -IBS probe.py samples/valley13.bin -2 1 --length 14 --pin samples/valley13-Harbor-Shore.json
    python3 -IBS probe.py samples/valley16.bin -2 1 --length 14 --pin samples/valley16-Harbor-Shore.json
    python3 -IBS probe.py samples/valley04.bin 5 3 --length 14 --method Tide
    python3 -IBS probe.py samples/valley04.bin 5 3 --length 14
    python3 -IBS probe.py samples/valley04.bin 5 3 --length 14 --cap 0

Valley13 and Valley16 share the nearest words 0006 8002 0002 8002. The former qualifies at the inclusive 10% limit and the latter is strictly impossible. A reference vector shown for an impossibility or a HOLD is never a delivered answer. Tide's two zero signs differ at Valley04, with uncertainty mask 12. Harbor fixes them. The smoke test exercises exact payment, one credit short, zero, source binding, packet mutation, a changed result and a mispaired query. Check `samples/cases.json` for the exact addresses and predeclared horizon for each wire. No package installs, network, GPU or outside project data are needed.

## Contract

A 20,480-byte wire contains 2,048 consecutive seven-byte little-endian records with six 9-bit fields in order x, y, v0, v1, v2 and v3. Store signed integer ticks from -128 through 128 as tick + 128. Unused bits and trailing bytes must be zero. H is the declared batch size from 1 through 544. For each integer pair with 1 ≤ |a| + |b| ≤ 16, weight each row by exp((ax+by)/512). The target vector is the weighted sum of values divided by 128 times the sum of weights. Require 100 times squared Euclidean error at most squared target norm. Test the four actual BF16 output words. Nearest-even includes negative underflow and canonical positive zero for exact zero.

A query cap at most 24,576 covers the ordered numerical debit model. The probe also reports setup, public initialization and logical reads. The independent Taylor referee, physical reopening, negative controls and Python allocations are outside the online model. The receiver regenerates the plan from the original wire and compares the whole packet and binding. Keep the binding and the raw source authenticated through the trusted handoff. Internal hashes alone do not establish origin.

The full private evidence archive holds the experimental protocol, source commitments, per-query ledgers, failures and independent proof audits. No real-model, hardware speedup or general attention guarantee. V72 remains on HOLD.
