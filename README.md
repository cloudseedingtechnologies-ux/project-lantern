# Project Lantern

**How much of an attention calculation can we skip and still guarantee an accurate answer?**

When a model reads a passage, it uses *attention* to weigh information from earlier tokens. Lantern studies when a calculation can safely skip some of that work. The hard part is telling when a small contribution could change the answer.

[See a worked example](#when-a-good-answer-comes-with-a-bad-guarantee) · [Run it yourself](#run-it-yourself) · [Explore the research](#explore-the-research)

## When a good answer comes with a bad guarantee

In [test case 28](engines/desktop/evidence-rc1/README.md), the correct value was **1**. The system returned **1.08333…**. Would you trust the answer? Would you trust its estimate of how far off it could be?

| Question | What the experiment showed | Verdict |
| --- | --- | --- |
| Was the answer within 10% of the target? | It missed by about 8.33%. | **Pass** |
| Did the reported error bound cover the target? | The internal estimate was also 1.08333…, but its claimed margin was about 1.11 × 10⁻¹⁶, far smaller than the actual gap of 0.08333…. | **Fail** |

That difference matters. A shortcut can give a good answer once while giving you a bad reason to trust it next time. In the recorded v1.3 RC1 run, **36 accurate answers came with invalid bounds**.

<details>
<summary>How the accuracy test works for a whole vector</summary>

For a reference vector $y$ and a returned vector $z$, the test is

$$10\lVert z-y\rVert_2\leq\lVert y\rVert_2.$$

In words, the distance from the answer to the target must be at most one tenth of the target’s length. If the target is zero, only zero passes. A *refusal* means the system declined to give an answer. It leaves open whether any allowed answer could have passed.

</details>

## Run it yourself

Use Git and CPython 3.12 or 3.13 with standard-library LZMA support. Once cloned, the auditors run offline on a CPU. No model downloads or extra Python packages are needed.

```sh
git clone https://github.com/cloudseedingtechnologies-ux/project-lantern.git
cd project-lantern
python3 -IBS engines/desktop/evidence-rc1/replay.py --row 28 FP64 on
```

Look for **`"accuracy": "PASS"`** and **`"proxy": "FAIL"`** in the JSON. Here `FP64` selects double precision, `on` enables the fallback calculation, and `proxy` checks the internal estimate’s error bound.

### Check both studies

Run these from the repository root. Keep logs and virtual environments outside the checkout because the auditors check the exact file list.

```sh
python3 -IBS earlier/auditor-1.2/replay.py
python3 -IBS engines/desktop/evidence-rc1/replay.py
```

| Study | What to expect |
| --- | --- |
| [v1.2](earlier/auditor-1.2/README.md) | 607 of 607 controls match. That includes reproducing two wrong answers the original system accepted. |
| [v1.3 RC1](engines/desktop/evidence-rc1/README.md) | 618 inputs regenerated. The 3,708 recorded requests include 1,584 accurate answers, 1,116 wrong answers and 1,008 refusals. |

**What a successful replay means.** The checks reproduce calculations and compare them with the published evidence. Only two complete RC1 output vectors survive in the public records. The replay checks recorded verdicts for the other requests and rechecks individual values where available. See [what each auditor verifies](docs/auditors.md).

## Explore the research

| If you want to… | Start here |
| --- | --- |
| Understand why the original system failed | [Two 132-token counterexamples](earlier/132-token/REPORT.md) |
| See which refusals could be resolved | [The investigation of 45 refusals](earlier/45-refusals/REPORT.md) |
| Study rounding and cancellation | [Numerical experiments](research/README.md) and [Compass and Mosaic](mosaic/README.md) |
| Explore how to skip work and preserve decisions | [Evidence Engine](evidence/README.md) |
| Read the implementations | [CPU and GPU engines](engines/README.md), [native code](native/) and [V72.15 CUDA source](native/v72.15/gpu_v72_15/lantern_v72_15_d128_gpu.cu) |
| Trace an older result | [Recovered studies](docs/recovery.md), [V60 failure and repair](native/v60-replay/Lantern_Addendum.md) and [earlier experiments](earlier/) |
| Check data or build requirements | [Archive guide](docs/README.md) and [evidence index](docs/evidence-index.csv) |

**Research status · Real V72 remains on HOLD.** V72.15 prepares for Mission 9. The public CPU check replays a calculation using saved Mission 8 data. GPU performance and production readiness remain unverified.

<details>
<summary>More checks from the repository root</summary>

Use CPython 3.12 for the wider archive checks.

```sh
python3 -IBS tools/verify.py --strict
python3 -IBS tools/check_auditors.py
python3 -IBS engines/check_readers.py
python3 -IBS tools/check_v7215.py
python3 -IBS tools/check_history.py
(cd mosaic && python3 -IBS check.py)
```

For the longer numerical suite, allow about 500 MB of temporary space.

```sh
(cd research && python3 -IBS smoke.py --extended)
```

Use disposable copies for historical scripts. Some write files or expect inputs from their original environments.

</details>

<details>
<summary>Archive history and privacy</summary>

The Constellation Crew assembled this public archive in two passes. The original private archive remains the record of origin. Directory names preserve competing approaches. Git history starts with the public export.

The [archive guide](docs/README.md) documents missing inputs and privacy edits. Raw model captures, credentials, sealed challenges and quarantined material remain outside this export. The [root checksum list](SHA256SUMS) covers every other tracked file.

</details>

## License

Project Lantern is licensed under the [Apache License, Version 2.0](LICENSE). See the [third-party notices](docs/THIRD_PARTY.md) for the original credits and licenses of the adapted Lean code.
