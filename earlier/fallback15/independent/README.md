# Independent review of the 15 V72.3 fallbacks

**Historical outcomes remain unresolved for both devices.** Each original device table reports 15 GPU declines counted as T2. The later V72.3-Audit tables record 15 fast CPU acceptances, 0 refinement attempts and 0 refusals per device. These are 15 matching replay cases on each of two devices. No original per-head return or accepted output vector is present in the two ZIPs examined. Keep Real V72 on HOLD.

## Reproduce

From the directory containing `independent/`, with the original ZIPs in their respective folders, run

```bash
set -o pipefail
python3 -IB independent/verify.py original/Lantern_V72_3*zip drive/Lantern_V72_4_1*zip | cmp - independent/receipt.json
```

The script accepts explicit ZIP paths in that order. A zero exit code confirms byte equality. Tested on this Linux Cloud CPU using Python 3.12.14, one process, standard library only. No archive program ran. The checker reads compressed data directly, checks the pinned outer SHA-256 values, all member CRCs and the complete root and nested SHA256SUMS before analyzing records. The two root lists cover 96 and 112 members. The 11 and 13 checkpoint lists cover 57 and 63 entries respectively. All 68 shared checkpoint files match. This establishes file consistency only.

## Which runs produced these records?

- V72.3 `results/{jag,cth}_real_llm_eval.{json,log}` record aggregates. The original report line 51 states a binary SHA-256 beginning `91e3a105`. Neither the binary nor its external CPU Build 5 header is in the original ZIP. The later ZIP includes a header under `gpu_v72_4_1/`, without a link to the original compiled bytes.
- The later report, section 2.1, and checkpoint 000013 experiment log, entry 2, describe separate auditor runs. In `audit_src/v72_3_perhead_auditor.cu`, lines 2284–2329 preserve the fast return, track refinement and emit statuses and vectors. Line 2799 adds the dump flag. The reports label the new rows `V72.3-Audit`. The original bench batches were 16 on Jag and 8 on Cth. Both audit batches are zero. All 44 files per device differ in batch, sealing time and three HBM fields. The other file fields and aggregate summaries match. The batch change concerns benchmarking and does not establish a change in qualification math.
- The raw JSONL files have no input hash, binary hash or run identifier. Their device strings identify GPU models. Only the Jag referee rows carry file and vector SHA-256 values. They match the original manifest and every Jag record. The Cth rows match every non-machine field by key, so their linkage is indirect. The 15-row extract exactly duplicates the corresponding enriched Jag rows by key. These are not additional independent observations.

## Reconstruction

Each raw file covers every expected zero-based query exactly once. The 44 unique file names and SHA-256 values, layer numbers, token counts and group dimensions come from the original capture manifest. For query h, the inferred KV head is floor(h / (H_q / H_kv)), following original source lines 2182 and 2201. The 39 other files have zero T2 entries.

| Model | Tokens | Layer | Original T2 per device | Replay query → KV on both devices |
|---|---:|---:|---:|---|
| Qwen | 32772 | 0 | 1 | 9→1 |
| SmolLM2 | 4100 | 0 | 3 | 3→1, 4→1, 12→4 |
| SmolLM2 | 4100 | 7 | 4 | 0→0, 6→2, 9→3, 14→4 |
| SmolLM2 | 8196 | 0 | 2 | 3→1, 4→1 |
| SmolLM2 | 8196 | 7 | 5 | 0→0, 6→2, 9→3, 12→4, 14→4 |

In original `gpu_v72_3/lantern_v72_3_gpu.cu`, lines 2237–2261, an accepted refinement alone increments T3. Fast acceptance and eventual refusal both increment T2 and contribute the same summary token. Error accounting excludes refusals. T3=0 rules out accepted refinements under this code, while leaving attempts unknown. The preserved counters permit 0 through 15 fast acceptances per device, with the remaining T2 entries refusals. This is an accounting bound, not a claim about which outcomes would occur on fixed inputs.

The V72.4.1 report line 45 describes the historical digest as including a few output words. For the real-LLM evaluation, lines 2226 and 2261 mix **zero output words**. The GPU path uses tier and active pages. The CPU path uses only the accepted-refinement distinction. A forward evaluation of those summary tokens reproduces `70d176984e8be4be` on both replay tables. This cannot certify the old outputs or fast success flags. The G1 test at original line 2016 is a different evaluation.

## What the numbers verify

The two replay files agree on 40,064 delivered binary64 words each, including 960 words in the 15 fallbacks. Each vector's SHA-256 over 64 little-endian binary64 values matches its Jag referee entry. Every fallback nominal value rounds to the recorded BF16 value. Exact rational checks show that the squared nominal-to-delivered distance fits the squared reported output bound and that 11 times the sum of the three recorded CPU budget terms fits the delivered norm. These checks assume the stated budget components. They cannot validate the weight or arithmetic bounds against missing inputs. For the 611 GPU rows the auditor copies the delivery into the nominal field at line 2255.

The 626 stored Jag referee verdicts are PASS at 64 bits. The replay shell script's step 3 reads verdicts and compares raw outputs. Neither ZIP supplies the 44 RKV1 files needed for an independent attention calculation. The interval hashes have no accompanying interval data to verify. The five relevant files alone total 48,266,656 bytes by the manifest. Recovering those exact files would enable a numerical check of the replay. Historical resolution still needs contemporaneous records linking original run, build, device, input identity, query and final status.

Seven synthetic, in-memory substitutions are rejected after archive checks. The cases cover missing and duplicate records, wrong layer, input hash, device, delivery flag and vector. The machine-readable receipt separates the recorded referee labels from independent mathematical verification.
