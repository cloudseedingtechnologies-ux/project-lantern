# Lantern Evidence Auditor v1.3.0-rc1

**Public CPU replay · real V72 HOLD**

Run these commands from this directory inside the full GitHub checkout with CPython 3.12 or 3.13. No native build, model weights, network access or additional Python packages are required.

```sh
sha256sum --check --strict --quiet SHA256SUMS
python3 -IBS replay.py
python3 -IBS replay.py --row 28 FP64 on
```

The local manifest covers this public directory. The Python command also checks the repository manifest before loading the [independent register](../../../earlier/review-rc1/observed/) and [RC2 reconciliation](../../../earlier/rc2-resume/reconciled/). A missing file or disagreement stops the run.

## What is measured

The public reference code regenerates 618 synthetic fixtures, including intentional repeats. It checks all 3,708 requests across three return formats and both fallback settings. It recomputes format feasibility and checks the stored witnesses. A witness shows that a legal result exists. It does not imply that the router returned that value.

The original CPU capture recorded 1,584 accurate deliveries, 1,116 wrong deliveries and 1,008 refusals. Of 1,152 false proxy bounds, 36 accompanied accurate deliveries. The replay checks the public records against each other and rechecks the arithmetic wherever the numerical observations survive. Agreement across records refers to the same historical run.

## Inspect a request

Use `--row INDEX FORMAT FALLBACK` with a zero-based index from 0 to 617, `FP64`, `FP32` or `BF16`, then `on` or `off`. The receipt describes which numerical checks are available. Missing output coordinates are never filled with witness values. Try 28 for an accurate FP64 answer with a false bound, 65 for a zero control, or 77 and 90 for the transition pair.

Use `--json` to print the full summary. Use `--out` with a new directory outside the checkout to store a verification receipt.

```sh
work="$(mktemp -d)"
python3 -IBS replay.py --json --out "$work/rc1"
```

## Evidence and scope

| Public record | Use |
|---|---|
| [Methods](METHOD.md) and [results](RESULTS.md) | The original study and its interpretation. References to the private source kit describe the historical run. |
| [Summary](results/summary.json) and [mode table](results/modes.csv) | Aggregate comparisons by setting and input family |
| [Maxima](results/maxima.csv) and [accurate deliveries with false bounds](results/accurate-false-bound.csv) | Preserved numerical observations |
| [Selected detailed receipts](../../../earlier/review-rc1/receipts/) | Individual FP64 examples |
| [Public test procedure](../../../docs/auditors.md) | Reproduction limits and regression checks |

The [original kit](https://github.com/cloudseedingtechnologies-ux/project-lantern/blob/62e28311591caedcfd1e9ba7b3db9f0efe53d798/engines/desktop/evidence-rc1/README.md) required a private capture, source archives and checkpoint manifests. This checkout cannot regenerate missing output vectors or perform a complete native remeasurement. The historical 407 router stays quarantined.

CSV fractions are exact strings. Avoid spreadsheet auto-conversion. In the maxima rows, d_exp = 0 denotes d = 0. Other d_exp values are binary exponents. The first three component columns concern representation, weights and progressive decoding. The next two concern arithmetic and the output diagnostic. E_pre is the actual reported pre-output radius. `w_sum` uses the principal reconstruction. `w_sum_all_orders` is the conservative test. NA denotes an absent or inapplicable claim. HOLD denotes unresolved proof. The separate observer evidence does not confer production trust.
