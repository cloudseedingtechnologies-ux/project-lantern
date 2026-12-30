# Public weight substitution on the synthetic rc2 grid

The modeled binary64 weight API preserves interval coverage on all 618 fixtures per variant. Replacing the internal scaled centers with these public centers while keeping the modeled budgets can break links 2 and 4. No candidate was run. PUBLIC_STORE describes how observations are acquired and has no role here.

| Variant | Format | Modeled returns | Link 2 fails | Link 4 fails | Both pass |
| --- | --- | ---: | ---: | ---: | ---: |
| Sequential | FP64 | 570 | 88 | 264 | 306 |
| Grouped | FP64 | 570 | 24 | 264 | 306 |
| Sequential | FP32 or BF16, each | 402 | 64 | 192 | 210 |
| Grouped | FP32 or BF16, each | 402 | 0 | 192 | 210 |

Every link 2 failure also fails link 4. In each mode the two variants exchange 64 passes and 64 failures. On max fixtures, sequential fails link 4 for one maximum in swap4 and for two maxima in swap4 and split. Grouped fails for two maxima in all three layouts. Among these cases only sequential one-maximum swap4 fails link 2. The 72 remaining FP64 failures span all three tail gaps for amplitudes ±2²⁰ and ±2¹⁰⁰. The 24 at gap 712 also fail link 2.

- At index 0, grouped has public dot product 1 + 2⁻⁵² and nominal 1. Link 4 allows only 131 × 2⁻¹⁰⁷⁴. Sequential passes both links.
- At index 64, both variants have absolute public dot error against nominal of 183296 × 2⁻¹⁰⁷⁴ and zero arithmetic budget. The reference target also lies outside the public dot product’s weight budget of 117761 × 2⁻¹⁰⁷⁴.
- In both variants, the sum of public radii times absolute stored values exceeds the weight budget on 492 of 618 fixtures. This sufficient-bound check is separate from rc2 link 2, which tests the actual center dot product against the reference target. Exact public mass never equals one. Clipped simplex feasibility always passes.

## Replay

Run in this directory with Node.js 24 and standard modules. Set `PARENT_DIR` to the extracted Lantern-rc2-resume.1 directory and `MODEL_DIR` to its companion numerical model output. The output directory must be fresh. The original cross-check ran under Linux on one CPU with Node.js 24.22.3.

```sh
set -eu
umask 077
work="$(mktemp -d)"
UV_THREADPOOL_SIZE=1 node --single-threaded --v8-pool-size=1 cross.cjs \
  "$PARENT_DIR" "$MODEL_DIR" "$work/new"
cmp expected/summary.json "$work/new/summary.json"
cmp expected/links.csv "$work/new/links.csv"
```

## Scope and verification

`cross.cjs` pins all four inputs by SHA-256, exposes the frozen receiver functions in memory and rechecks its fixture reference and BF16 stream. An integer path decodes BF16 directly, reconstructs exact gaps in physical order, matches model weight classes and computes the dot products using units of 2⁻¹²⁰⁷ for binary64 times BF16. Scaled weights retain their extra exponent. Both paths use the frozen target brackets. Internal scaled centers pass both integer link checks and the scaled radius bound on 618/618 per variant.

`expected/links.csv` reports links 2 and 4 before format selection. Each mode column reports the joint arithmetic result only when the model supplies a final. WITHHELD has no scored final. The per-mode totals in `expected/summary.json` count each fixture once, with fallback off. Model outputs do not vary with fallback. No index is merged by digest.

For each modeled return, the receiver scores an in-memory synthetic answer with direct rounding, positive off-axis zeros, unchanged stored V, zero representation and progress charges, and the original weight, arithmetic, pre and output budgets. Model hex words are converted into receiver byte order. Both public interval and radius encodings pass the required weight checks. Frozen link results agree with the integer comparisons on all scored answers. Links 1 and 3, accuracy, rounding, proxy, box, pre-sum and output charge all pass. The separate total budget is outside the rc2 receiver schema.

The positive control leaves proof on HOLD. Negative controls zero an output charge and collapse a tiny positive weight interval while retaining simplex feasibility. No witness or observation is supplied. A numerical failure remains a synthetic failure and numerical success leaves full evidence on HOLD. No native route, external observer, candidate execution or deployment claim follows.

