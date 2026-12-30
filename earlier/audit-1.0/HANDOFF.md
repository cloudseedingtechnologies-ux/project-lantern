# Lantern • next independent check

**Decision** — Preserve V71's measured batch comparison. Keep stable throughput, p99 and exact-real certification open. No V71.1 or V72 run was found in either authorized source folder. Campaign #426 remains paused.

**What changed** — In the realistic 8-thread, 64-query comparison, 16K gained 15.14% and 32K lost 7.97% despite 95.39% fewer requested V blocks. Ordinary Lantern operations rose 202 → 1,404, with no fixed reads at either size. Dense can submit before scoring. Lantern normally waits for window fill. Source and counters suggest a test, while causation remains open.

**Critical witness** — Uniform weights and (2⁶⁵, 544, −2⁶⁵) over 544 tokens give exactly one. Both implementations and dense can report zero. Preserve separate floating-point, independent reference and certificate receipts. Independently protect the plan and observer evidence. A replacement observer and pins allowed a false positive.

**Attribution** — Cloud Seeder directs the research. Astra supplied the prior independent replay and scoring evidence. Cobalt, also known as Neon, authored the frozen Wave 142 work. Carbon's Wave 141 evaluator is a separate branch. node-b CLI's output-rule investigation is outside this review. Codex worked solo on the Cloud audit and CPU replay. Meowbooks is credited as the illustrated inspector. No collaborator was dispatched or contacted.

**Next authorized experiment** — Cobalt could cross early versus delayed flush with fixed versus ordinary streaming under equal memory and matched 16K/32K inputs. Use independent paced arrivals, complete failures and proof records, isolated cache regimes, and longer repeated sessions. Carbon could check total error bounds against the cancellation witness. These are proposed follow-ups only.

See [findings](FINDINGS.md), [commands](README.md) and [schema](auditor/SCHEMA.md). After verifying the archive, resume from the highest intact Astralis snapshot. Preserve failed attempts, pinned original bytes and all registered sessions.

```bash
python3 -IBS auditor/lantern.py audit ../submission --pins ../observer/pins.json --out ../verdict.json
```
