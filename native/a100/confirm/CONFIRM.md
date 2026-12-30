# When does a second root check pay?

The fold cleared 21 extra centered requests and 23 weighted requests without opening any detail shards. Every gain came from adjacent-key cancellation. It saved zero shard reads on strided, duplex or tiny-output challenges, and **raised total verification cost**. Keep this as a selective option. A prospective routing rule would need a fresh test.

One 256-bit operating system draw followed the local program and plan freeze. This provides a reproducible commitment chain without external time attestation. The 512 requests comprise 128 synthetic streams with four correlated queries each. Their frequencies reflect the design. See PLAN.md, panel.py, freeze.json and draw.json. The ordinary and retry policies share the 171,665-byte logical model and 24,576-credit ceiling. Credits concern the reader, excluding data preparation, sealing and the offline referees. They measure neither CPU cycles nor Python memory.

| Reader | First root | Fold wins | Detail successes | HOLD | Detail credits | Retry credits | Total credits | Floor divisions |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Centered |355|0|93|64|194,176|0|704,110|828|
| Centered + retry |355|21|72|64|171,216|286,832|967,982|995|
| Weighted |352|0|96|64|197,584|0|691,645|831|
| Weighted + retry |352|23|73|64|172,330|287,654|954,045|999|

All four policies delivered the same 448 requests. Four centered and five weighted outputs changed words on retry. All passed the one-tenth test. The largest reported upper bound was below 6.661%. Per-call peak credits were 4,936 centered and 4,823 weighted.

## Why the remaining 64 cannot be returned

The frozen impossible flag is a positive diagnosis from a coordinate-zero test. It identified six cases. A separate post-score proof in physical.py covered all four axes, with counts 6, 16, 8 and 34. It reconstructed the physical integer sums, using a degree-140 exponential series on [-4,4] with tail bounded by 6/5 of the first omitted absolute term at 4. Each true vector was provably nonzero. For every HOLD its norm times 11/10 lies strictly below the smallest positive BF16 subnormal. Zero has unit relative error and any nonzero vector is too large. The same proof checked each of the 1,792 delivered vectors by squaring the error and comparing integer bounds. No original ledger was relabeled.

## Replay from the kit root with fresh paths

```bash
python3 -IBS unpack.py staged_confirm
python3 -IBS confirm/confirm.py staged_confirm/parent staged_confirm/swarm fresh_confirmation
cmp fresh_confirmation/paired.csv confirm/observed/paired.csv
cmp fresh_confirmation/summary.json confirm/observed/summary.json
python3 -IBS confirm/physical.py fresh_confirmation | cmp - confirm/physical.json
```
