# Lantern Desktop Carry 1.0.0

Private companion to [CrossPage Desktop 2.4.0-rc1]([private-source]). This self-contained experiment concerns synthetic attention with **two key coordinates and four value coordinates**. It follows the scalar cross-page work by Astra and Cobalt / Neon. It is distinct from the seven-bin track. Real V72 remains HOLD, archived 407 stays quarantined, #426 stays paused.

[Read the illustrated report](output/pdf/Lantern-Desktop-Carry-v1.0.0.pdf) • [Proof map](PROOF.md) • [Handoff](HANDOFF.md) • [History and limitations](HISTORY.md)

## Result

For 2,048 rows of integer ticks in [-128,128], positive weights are exp((a x + b y)/512). Divide the weighted value sum by 128 times total weight. The public query grid contains 544 nonzero integer pairs of 1-norm at most 16. A delivery passes exactly when 100 times the squared norm of the error is at most the squared target norm. Exact zero requires zero. Every decision concerns the actual decoded four BF16 words. The optimum uses a coordinatewise nearest vector. A certified proposal can differ from the optimum.

| All six panels | Deliveries | Strict exclusions | Unresolved | Online credits | Estimated setup |
|---|---:|---:|---:|---:|---:|
| Quartz | 58,957 | 1,602 | 940 | 26,574,013 | 270,048,408 |
| Wedge | 59,268 | 1,940 | 291 | 27,422,341 | 324,133,899 |
| Prism | 59,375 | 2,048 | 76 | 10,924,407 | 300,574,789 |
| Carry | 59,379 | 2,116 | 4 | 11,091,341 | 312,403,053 |
| Split | 59,381 | 2,118 | 0 | 11,225,069 | 312,403,053 |

These 61,499 calls include multiple related streams. Sum only the rows where subset is all, once per method and panel. The designated subsets overlap. There are 1,020 numerically non-nearest Split deliveries and 99 additional sign-of-zero differences. All pass the requested norm test.

**The precommitted Carry test** on 3,264 calls from six streams gained two accurate answers and two strict exclusions over Prism. Four previously unresolved calls remained open. **After unblinding**, Split settled those four with two further accurate deliveries and two strict exclusions. Split preserves every Carry answer byte for byte in this evidence. Its proof preserves the verdict for valid prior conclusive decisions under the stated assumptions, allowing word changes. Two requests from each mirror pair lie extremely close to 10%. See [the exact margins](records/qpairs/pairs.csv).

## Reproduce

Use an unmodified extraction on a Linux CPU, CPython 3.12 with standard library including lzma and zlib. No package installation, external services, GPUs or model inputs. The new scratch directory must have a writable parent and must be outside the extraction. Reserve several GiB for a full run. Verify the supplied SHA-256 against your independent receipt before extraction.

~~~sh
sha256sum -c Lantern-Desktop-Carry-v1.0.0.zip.sha256
unzip -n Lantern-Desktop-Carry-v1.0.0.zip
cd Lantern-Desktop-Carry-v1.0.0
sha256sum --quiet -c SHA256SUMS
python3 -IBS replay.py --manifest-only
python3 -IBS replay.py --out ../carry-audit
python3 -IBS replay.py --panel third --out ../carry-third
python3 -IBS replay.py --full --jobs 1 --out ../carry-full
~~~

Pick any replay command. The default checks the full inventory, including the 19-checkpoint chain, three source archives, earlier locks, all scored event ledgers, proof controls and tables. The third-panel command also regenerates the last independent challenge, its exact second reading and the repair. The full command regenerates all 25 stages. Select one of history, controls, first, second, witness or third with --panel. The default worker limit is one. Raise --jobs only on available cores. Each run creates a fresh output and refuses an existing directory. Preserve verification.json and logs. No seed is redrawn.

The original retained code and protocols have their own scope. Files in origin describe the parent release whose code this supplement reuses. Use only the top-level replay.py here. The manifest covers compressed files. A fresh run compares decompressed tables and ledgers byte for byte, as well as stored compressed packet and event streams in their archived forms. Three math controls strip their machine metadata for comparison. Timing files are preserved observations. The optional report generator uses ReportLab and Noto/DejaVu fonts and is outside the replay.

## Finding the evidence

- [comparison.csv](tables/comparison.csv) gives method metrics, [moves.csv](tables/moves.csv) pairs gains and losses, and [changes.csv](tables/changes.csv) records changed decisions. Use [sharing.csv](tables/sharing.csv) for setup comparisons.
- In records the prefixes dir, h, c and s follow the successive campaigns. The c and s ledgers contain the matched Carry and Split results. Every scored request binds raw data, stream identity, query and receipt. Use builds.jsonl.xz for build evidence where present, packets.bin.xz for wire bytes, and events.jsonl.xz for exact vote traces. Additional independent checks are in dirpairs, hadjudicate and qpairs.
- [Host timings](tables/host.csv) compare seven readers over two panels. A separate rotating paired test of Carry and Split is preserved in controls/splittimeblind.out and controls/splittimequest.out. Repeat in the scratch tree after full replay with `python3 -IBS split/benchmark.py quest work/squest` or `python3 -IBS split/benchmark.py blind work/sblind`. Every packet, delivery and price is checked after timing. Timing variation is large.
- Hardware speed, full process memory and amortization over real traces remain unmeasured. Setup estimates price logical arithmetic separately from the online limit. They exclude Python scaffolding, instrumenting, proof review, and physical memory traffic. The 171,665-byte limit is logical. Each Carry or Split query has one attempted proof, one or two summary records, no raw reads, and at most 933 observed numerical credits in this study. The limit is 24,576.
