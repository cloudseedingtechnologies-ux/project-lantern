# Separate addendum regression

The archived addendum has 30 input cases, three output formats and two fallback settings. Each of its 180 settings has three source records. Keep these 540 verdicts outside the 3,708-call replay.

| Archived source | Accurate | Wrong | Refused | Verdict differences vs prior exact referee |
|---|---:|---:|---:|---:|
| Build 1 (407) | 54 | 69 | 57 | 0 |
| Lantern45 | 99 | 0 | 81 | 0 |
| Build 4 Feature E | 91 | 0 | 89 | 0 |

The new CPU reporter retained all 244 accurate return records, flagged all 69 errors and preserved all 227 refusals. Separately, the historical Feature E results include eight FP64 fallback-OFF refusals where Lantern45 had delivered accurately. Every one is listed in the summary. The source data already contained that difference.

## Run

Use a private Linux directory. Set ZIP to the pinned Lantern-Desktop-Exact-Referee.1.zip, HOST to the freshly built replay-host, and NEW to a nonexistent output directory. Python uses the standard library. Data reach the host via /dev/stdin.

```sh
umask 077
python3 -IBS check180.py "$ZIP" "$HOST" "$NEW"
sha256sum "$NEW/votes.jsonl"
```

The expected vote ledger digest is `24ab30063179c4dd425b627002f5e4b1c41395d49c63967354d11b9051464325`. Three host JSON reports preserve the returned words. The comparison table binds the archived source, suite, case, format, switch, captured line hash, expanded wire hash, BF16 word hash, and widened final vector hash. The script rejects any missing, extra, duplicated or differently graded historical record. Its own success exit is zero after verifying the intentional nonzero host verdict exits.

## Evidence boundaries

- The decoder checks input packet identity across four archived transcripts. For the pinned layouts, compressed keys and compressed values are always all-zero blocks. Other keys are literal, and other values use all 16 bit planes. Unknown compressed blocks fail the check. Eleven fixtures repeat a single recorded cold page, up to 511 copies, between four sinks and the remaining hot tokens. The largest logical head has 65,537 tokens.
- Build 1 and Lantern45 use their original transcript rows. Feature E uses Cobalt's Build 4 comparison rows preserved in a Build 5 container. Its expanded wire commitments agree with the reconstructed bytes, conditional on that producer's input association. Those rows lack a second physical capture and do not establish native proof coverage.
- The C++ host receives only the stored input, requested mode, switch, record digest, and actual returned words or refusal. Only after all three reports exist does the script load the earlier exact grades and fixture commitments. No archived code runs.
- The initial host build was checked in Codex Cloud on Linux using Python 3.12.14 and 3.13.5. The five saved reports were byte-identical across interpreters and a preexisting output directory was rejected. These are offline numerical comparisons. Real V72 remains on HOLD.
