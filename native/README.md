# Native implementations and hardware studies

[Project Lantern](../README.md) · [Build requirements and missing dependencies](../docs/README.md#reproduction-boundaries) · [Other engines](../engines/README.md)

This directory follows Lantern from an early streaming error through later CPU and GPU experiments. **Real V72 remains on HOLD.** The public replay below checks a calculation from saved data. It cannot establish a GPU speedup.

## Try the V72.15 CPU check

Run from the **repository root** with CPython 3.12. No GPU or compiler is required.

```sh
python3 -IBS tools/check_v7215.py
```

The check uses five layers of recorded attention data to count how often the calculation would read the same data twice. The expected count falls from 16,076 passes to 12,752, a difference of 3,324. The calculation estimates memory traffic. It does not measure elapsed time.

| If you want to inspect… | Open |
| --- | --- |
| The original streaming failure and repair | [V60 addendum](v60-replay/Lantern_Addendum.md) |
| Changes to storage, transport and early implementations | [V62–V70 recovery guide](../docs/recovery.md#locate-the-evidence) |
| The numbers behind the V72.15 check | [Saved CPU result](v72.15/math_v72_15/v72_15_cpu_referee_receipt.json) and [verification script](../tools/check_v7215.py) |
| The proposed GPU implementation | [CUDA source](v72.15/gpu_v72_15/lantern_v72_15_d128_gpu.cu) and [Mission 9 preparation notes](v72.15/HANDOFF.md) |

Older package READMEs may refer to their original ZIPs, local checksum lists or machine paths. To verify this public checkout, run `python3 -IBS tools/verify.py --strict` from the repository root. See the [archive guide](../docs/README.md) before trying an older build.
