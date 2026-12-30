# Physical tests and a shorter sign check

These are synthetic 64-coordinate, seven-bin observations on the frozen Desktop centered reader. The 10% relative Euclidean error limit includes equality. The scalar cross-page project uses a different model. Real V72 remains on HOLD. Archived 407 stays quarantined and #426 stays paused.

## What was checked

| Test | Calls | YES | NO | HOLD | Check |
|---|---:|---:|---:|---:|---|
| Original sweep | 59,711 | 39,807 | 19,904 | 0 | One analytic bank per signed tick |
| Later addition | 62 | 41 | 21 | 0 | Disjoint ticks plus two numerical references |
| Combined sweep | 59,773 | 39,848 | 19,925 | 0 | Includes zero and all ticks through ±4,396 |
| Additional probes | 3,887 | 2,795 | 1,092 | 0 | Ties, equality, zero, mixtures, reflections, stresses |
| Opposite signs | 108 | 54 | 54 | 0 | Two verdicts for identical weight metadata |
| Additional opposite signs | 128 | 64 | 64 | 0 | Appended ticks and next omitted magnitude |
| Internal fresh draw | 768 | 600 | 168 | 0 | Includes the proposed prefix filter |

Each NO certifies that no grid vector satisfies the 10% test. HOLD supplies no output. The combined sweep accounts for **3,825,472 proposed words** and **19,925 exact equalities**. Only YES proposals count as delivered. The analytic test uses a new order-twelve family with the prescribed coefficients checked independently. It exercises one bank per tick. The separate uniform proof rests on coefficient separation and the transfer argument in the companion proof and audit.

The first list contains 59,711 signed ticks with first positive omission 4,177. The original sweep, spot, paired and fresh ledgers retain that membership convention. The later proof list adds 31 positive magnitudes and their reflections. Both lists reach \(2^{85}\), with gaps. At the new first omission 4,397 the two signed YES cases and two signed NO cases all passed physical tests. Uniform coverage there remains open. Ticks \(T\) indicate queries \(T/2^{149}\).

These rows overlap. With ordered raw identity and signed tick as the key, the 3,887 spot checks repeat 269 from the original sweep. Two cases at ±4,177 also appear in the later 62 calls. Four paired cases there appear again in the appended stress. Across the sweep, spot, paired, extra and edge-pair records this gives 63,621 distinct physical requests before the separate fresh draw. Reflections are related by design.

## Opposite signs

All 108 matched trials hit an open 4,800-bit direct interval. The old wide reader held all 108. The prior signed reader gave 52 YES, 52 NO and four HOLD at ±65,537. Centered gave 54 YES and 54 NO with no lost classifications. For each paired tick, two inputs have identical physical exponents, slopes, counts, denominator and unique nearest BF16 vector, yet opposite correct outcomes. The physical fill uses 47,264 tokens for every case. Earlier variable-count exploratory constructions are outside these ledgers.

An adaptive parent oracle, a fixed 8,192-bit direct sign check and a separate integer evaluator agree. The last one reads only raw streams and the paired ledger. Its midpoint bounds establish the unique nearest vector. Its direct norms prove the following gap exponents for \(g=|\eta-1/10|\), where \(\eta\) is the optimal BF16 relative error. An entry \(e\) means \(2^{-e-1}<g<2^{-e}\).

| Absolute tick | YES exponent | NO exponent |
|---:|---:|---:|
| 1 | 5,800 | 5,718 |
| 127 | 5,520 | 5,453 |
| 3,823 | 5,324 | 5,266 |
| 4,176 | 5,334 | 5,269 |
| 4,177 | 5,319 | 5,261 |
| 4,397, edge study | 5,316 | 5,259 |
| 65,537 | 5,160 | 5,110 |

The additional probes include 43,520 exact midpoint words. Thirty repeated-pole probes had open direct intervals and required a strict NO from the series. The record checker rejected 28 alterations or invalid stream controls. See [probes.md](probes.md) for identities and the constructions.

## A potential reduction in work

The two-stage proposal tests the same series after 40 and 56 updates, continuing to the full original order unless a strict vote is available. Deferring direct exits and using the filter reduced the counted certificate products from 507,661 to 88,263 on a new seed of a known 768-case generator. Against the stronger baseline that already defers unnecessary checks the reduction was 67.85%. All 81 inconclusive first attempts were included. A separate arithmetic test forces fallback after both probes, with both nonzero signs and an identity. See [filter.md](filter.md) for the proof, timing, failures and limits. This shadow calculation preserves all archived outputs and leaves the reader unchanged.

## Replay

Run from this directory with isolated CPython and its standard library. The original Cloud machine used CPython 3.12.14, Linux x86-64, one CPU with affinity 3 and nice 18. Use an available CPU on another host. No GPU, network, candidate compilation, installation or archived 407 execution is required.

~~~sh
sha256sum --strict --quiet -c SHA256SUMS
python3 -IBS check.py --manifest-only
python3 -IBS exact.py | cmp - exact.json
python3 -IBS check.py
python3 -IBS check.py --full
~~~

The manifest-only command checks the recorded files, saved ledger counts and uncompressed digests. Standalone exact.py needs only raw.jsonl.xz and paired.jsonl.gz beside it. The default check adds the standalone raw calculation, additional 62 physical calls and fallback controls. Full adds all other score replays and regenerates raw inputs. It compares summaries byte for byte, including the digests of every uncompressed row. Timing measurements are outside deterministic comparisons. Original times were approximately 208 CPU seconds for the sweep, 26 for spot, 26 for paired, 15 for exact, 57 for early, 1 for extra and 45 for edge pairs. They include diagnostics.

For parent-dependent commands the directory containing bank_trials also needs the following paths.

- desktop/base/post/centered.py
- desktop/base/scripts/desktop.py, geometry.py, limbs.py, wide.py, series.py, stream.py and series.bin
- desktop/base/independent/referee.py
- desktop/base/challenge5/blind.py for the new draw
- centered_proof/result_v2/intervals.json
- edge_more/extra.json for the added ticks, or pass --extra PATH to check.py, extra.py or edge_pairs.py

The reader, table and image pins are in physical.py. The proof extension pin is in extra.py and the fresh generator pin in lock.json. A --rows NEW.gz option on the physical, spot, paired, extra, edge_pairs and early scripts writes fresh compressed ledgers in exclusive-create mode. Their summaries go to standard output, with physical.py producing sweep.json. emit.py NEW.xz reconstructs the positive raw matched streams. Their negative reflections reverse all slopes. timing.py reproduces a host-dependent diagnostic.

The 64 mixed spot banks in seed.json are internal diagnostic samples with 64 deterministic reflections. For the filter experiment, protocol.md and lock.json precede the single seed in draw.json. The known challenge generator and its earlier design were reviewed. These trials cannot establish population frequencies or deployment performance. Native validation of arithmetic, proof data and full workload costs is needed before integration.
