# Acquisition scope v1

**Result**  •  All 86 controls behaved as expected. The 3,708 paired synthetic requests had equal frozen request and answer commitments when their bytes were identical. Adding acquisition to the outer identity gave 7,416 distinct slots. Both simulations covered 618 indexed frames and six settings per frame. Native candidate observations and native proofs checked here both remain zero. Actual credit stays **HOLD**.

## Reproduce

Start in this directory. Set `OLD` to the absolute path of a verified, extracted `Lantern-rc2-resume.1` directory. The replay makes a new output directory. It reads archived measurements as data and never executes an engine.

```sh
set -eu
umask 077
work="$(mktemp -d)"
python3 -IBS acquisition.py "$OLD" "$work/replay"
node --v8-pool-size=1 crosscheck.cjs "$OLD" "$work/replay" > "$work/crosscheck.json"
cmp expected/scope-report.json "$work/replay/scope-report.json"
cmp expected/example-28.jsonl "$work/replay/example-28.jsonl"
cmp expected/crosscheck.json "$work/crosscheck.json"
```

Python 3.12.14 and 3.13.5 produced identical files in the Cloud CPU workspace. Only standard libraries were used. The separate Node.js v24.22.3 implementation recomputed both native-layout simulation sequences and the full three-record example at index 28 from the sealed tables. Its independent alternate-layout check covers kv8 at 28. Python checked 309 kv8 and 309 row8 transformed frames as an additional simulation, with zero extra measured calls.

## Why acquisition lives outside the frozen answer

The old receiver’s `answer.route` records the engine path. The archived rows contain fast with either switch (1,062 each), tier1b with fallback ON (576), and refusals with fallback ON (216) or OFF (792). Every path is kept in both simulations. A wire digest identifies packet framing and bytes. An acquisition label identifies which interface was used. Identical framing alone cannot establish that two acquisitions occurred.

1. Keep the original receiver bytes and its request `k` and answer `body` definitions. If evaluating a real branch, run the frozen intake separately for each acquisition with the same independently verified source, adapter, build and policy identifiers. Its single-run column names are unique.
2. After verifying the physical input, compute a sidecar slot from `{acquisition,k}` and an observation from `{slot,body,origin,raw_row_sha256}`. Changing origin changes the observation while retaining the requested slot. Keep the real observation and any replay as separate immutable evidence.
3. Group six typed settings per index in the order FP64, FP32, BF16 with ON then OFF. Commit the acquisition, origin, reference wire, observed physical frame, candidate bundle, all six member bindings and exact proof digest. A common proof may be referenced twice only with separate, explicitly established coverage for both acquisitions. A missing independent pin, proof or call stays HOLD. A contradictory binding fails even if a proof is missing.
4. See [the synthetic example](expected/example-28.jsonl) for exact fields. Each new digest uses SHA-256 over the ASCII domain `lantern/rc2/acquisition/1/`, one of `slot`, `observed` or `association`, LF, canonical compact JSON with sorted keys, and LF. Each sequence digest hashes the 618 binary association digests in fixture order. The original raw rc1 lines include LF. The mock proof includes LF as shown.

## Evidence and limits

The Python replay checks input pins before parsing, decodes all 4,944 native packets, matches query, stored words and packet order, checks every raw response and budget, and verifies that the requested-format encoding widens exactly to each of the 2,700 recorded 64-word final vectors. Nominal and final vectors differ on 96 calls. The 1,008 refusals have no delivered vector. All 618 indices remain distinct, including repeated tensors, giving 570 tensors and 3,420 unique settings.

The positive and negative controls include reversed input order, wrong-index repeats, altered packet boundaries, dropped requests, invalid or missing proof associations, refused calls with invented returns, changed charges, a changed last coordinate and signed-zero changes. Neither the stored words nor the nominal and final words contained negative zero, so separate synthetic controls check both signs explicitly. No refusal diagnostic is counted as a return. The [control table](expected/scope-report.json) shows observed states. FAIL on a deliberately invalid case is the expected outcome.

These synthetic envelopes intentionally exercise the difficult case of identical captures. They use the frozen synthetic bundle and local mock locks, preserve archived engine paths and re-encode the measured final words losslessly. Rounding procedures, weight records and progressive evidence are left null in this simulation. The locks are test fixtures. Their presence cannot establish observer custody or the truth of a native proof. The code accepts only this rehearsal's path vocabulary and replay origin. It is unsuitable for scoring a previously unseen native schema without a separate review of the actual observed interfaces, independent anchors, trace, proof semantics and adapter. The real receiver and its numerical tests remain separate. No Build 4, Carbon 413 or addendum result is inferred here. Real V72 remains HOLD.

