# Earlier Lantern experiments

[Project Lantern](../README.md) · [Public replay guide](../docs/auditors.md) · [Archive guide](../docs/README.md)

Start with the two cases where Lantern accepted a wrong answer. Then see what happened when the system became more cautious and refused more requests.

| Question | What to read | What to look for |
| --- | --- | --- |
| How did two 132-token inputs expose a problem? | [Independent replay](132-token/REPORT.md) | A constant answer missed by 25%. A small positive answer was returned as zero. Both exceeded the 10% limit. |
| Could the system answer more often at the same tolerance? | [The 45 refusals](45-refusals/REPORT.md) | 15 calls were recovered in their original formats. The other 30 had no answer within tolerance in the required format. |
| Why do 607 passing controls include wrong answers? | [Auditor v1.2](auditor-1.2/README.md) | A control passes when the auditor identifies the expected outcome, including an error. |
| How can an accurate answer carry a false guarantee? | [RC1 review](review-rc1/REVIEW.md) and [public RC1 replay](../engines/desktop/evidence-rc1/README.md) | Row 28 separates the accuracy of the answer from the validity of its error bound. |

## Check the saved results

Run from the **repository root** with CPython 3.12 and its standard library, including LZMA. Keep about 60 MB free for temporary files.

```sh
python3 -IBS tools/check_history.py
```

Expect 555 recovered files to pass verification and 15 of 45 strict recoveries. The command checks the saved evidence on a CPU. The [recovery record](../docs/recovery.md) explains which parts were rerun.

## Reading an older package

Some original instructions refer to ZIPs, dashboards, private checkpoints or job logs outside this public archive. For v1.2 and RC1 use the [current commands](../docs/auditors.md). For related work on the Port32 reader, see the [original study](port32/README.md).
