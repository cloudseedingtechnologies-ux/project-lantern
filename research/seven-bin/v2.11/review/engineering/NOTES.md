# Engineering checks

**Paired memory was faster at every measured prefix in both runs. The MW33 crossover moved.** These are CPU process times on 24 synthetic streams. Each prefix includes the cold table build, all stream setups, and cumulative answers with digesting. Each row below reports the percentage reduction relative to direct memory, calculated from medians of four total times. Negative numbers indicate added time.

| Queries per stream | Paired memory, archive | Paired memory, local | MW33, archive | MW33, local | Local MW33 rotations faster |
|---:|---:|---:|---:|---:|---:|
| 12 | 7.22% | 5.80% | −8.31% | −13.15% | 0/4 |
| 24 | 13.93% | 11.33% | 5.48% | −1.03% | 2/4 |
| 36 | 16.82% | 15.89% | 10.90% | 7.37% | 4/4 |
| 48 | 19.01% | 16.95% | 12.69% | 11.62% | 4/4 |
| 60 | 20.06% | 18.72% | 14.66% | 14.07% | 4/4 |
| 72 | 20.51% | 19.42% | 15.74% | 14.45% | 4/4 |

At 72 the local medians were 2.27268 s direct, 1.83139 s paired memory, 1.94425 s serialized MW33 and 2.44920 s ordinary LF33. The archived first faster MW33 sample was 24 in all rotations. The local first faster samples were 36, 24, 36 and 24. The measurements leave intervening query counts unresolved. Keep the direct path available and measure again on the intended workload. The prefixes share inputs, and neither CPU measurement establishes a GPU or deployment threshold.

The local timing file uses CPython 3.12.16 and the archived one uses 3.12.14. The checker reconstructs every summary from 384 timed records per file, excluding warmups. It verifies every rotation and all 4,608 block hashes against the compressed answer ledger. Changing a digest fails the check. Times are frozen observations. Run `reuse.py` from a reviewed extraction to collect new ones.

## Why unequal masses matter

With δ = Vᵢ + Vⱼ, the exact contraction is

    mᵢ rᵢ Vᵢ + mⱼ rⱼ Vⱼ = (mᵢ rᵢ − mⱼ rⱼ) Vᵢ + mⱼ rⱼ δ.

Apply the masses before differencing. If the representative is unknown and each value magnitude is at most 16, the per-coordinate residual charge is 16 times the sum of absolute weighted differences. Exponential uncertainty requires a separate allowance. A full-information scan evaluates both terms directly.

For a single lane with values 16 and −16, masses 3 and 1, and equal residuals 5, the contraction is 160. Differencing residuals first would predict zero. Reverse the masses and values for another pair. The two signed differences sum to zero while the contractions add to 320. This reaches the full charge. Equal products with unequal masses correctly give a zero charge.

The synthetic checks cover all 129 symbols, 1,935 cases in both orientations and 24 four-row permutations. They reject incomplete and overlapping partitions, a malformed symbol, and charges of 0 or 319 against the required 320.

## Synthetic page accounting

For one KV group, require one final receipt per expected query head, a matching generation and a valid page domain. The untouched pages are the valid pages outside the union of final touched masks. A full rescue charges the whole domain regardless of the earlier mask. Missing, duplicate, stale, provisional or out-of-range records prevent a result.

All 1,024 two-head combinations on five pages match an explicit per-page enumeration. Masks 3 and 6 leave pages 3 and 4 untouched. Declaring full rescue removes both credits. This example tests the accounting rule only. It establishes no historical page outcomes or physical memory traffic.

## Replay

The included `cpu.json` is the local sample. `reuse_timing.json` and `records.jsonl.gz` are unchanged data files from Desktop Nearest BF16 1.1.0. In this directory run

```sh
python3 -IBS check_engineering.py | cmp - results.json
```

To time another rotation set from the extracted supplement, use the extracted Pair Sums directory as `base` and a fresh output path outside both trees.

```sh
python3 -IBS reuse.py "$base" reuse_pass --time "$out/new-cpu.json"
```
