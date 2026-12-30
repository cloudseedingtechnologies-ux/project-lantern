# Replay notes

Use the extracted payload as your working directory. Linux x86-64, CPython 3.12 or 3.13, standard library and g++ 14.2.0 with C++23 were used. All tests are offline. The quick comparisons below do not need the original ZIPs.

## Recheck the saved results

```bash
set -eu
umask 077
R="$(mktemp -d)"
python3 -IBS experiment/check_mix.py results/mix >"$R/mix.json"
cmp "$R/mix.json" results/mix/summary.json
python3 -IBS experiment/check_page.py results/cross >"$R/page.json"
cmp "$R/page.json" results/cross/independent.json
python3 -IBS verify_results.py
```

The native router is shared with the sender. The two Python references above are separate implementations. The page check binds each temporary variant to the same input records as the fresh, pinned original transcript. The mix check independently reconstructs the stored words and tests the delivered component, the pre-output bound and the predicted Q112 output. The drivers require all 63 other coordinates to be zero. Independent replay cannot identify a historical operator.

## Rebuild with the original sources

Read the private inputs and code before execution. Retrieve the Desktop v1.2 ZIP and sidecar and the original Carbon 412 ZIP through the links in the Desktop brief. Keep both ZIPs outside the payload. The two archive checks below use the same pinned bytes as the replay. Define AUD and W142 as absolute paths and keep the R directory created above. The supplied scripts create fresh directories.

```bash
: "${AUD:?set AUD to the Desktop 1.2 ZIP}"
: "${W142:?set W142 to the Carbon 412 ZIP}"
python3 -IBS check_zip.py "$AUD" "$R"
python3 -IBS verify_source.py "$W142" "$R/headers"
D="$R/lantern-evidence-auditor-v1.2.0"
(cd "$D" && sha256sum --strict --check --quiet SHA256SUMS)
python3 -IBS "$D/replay.py" --upstream --out "$R/full"
python3 -IBS "$D/tests/cli12.py" --out "$R/cli" --upstream "$R/full/upstream"
python3 -IBS "$D/native/route_capture.py" "$W142" --defaults --out "$R/one" --compare "$D/evidence/defaults"
python3 -IBS "$D/native/route_capture.py" "$W142" --out "$R/pairs" --compare "$D/evidence/routes"
python3 -IBS "$D/native/reproduce.py" "$W142" --out "$R/direct" --compare "$D/evidence/native"
python3 -IBS "$D/native/reproduce.py" "$W142" --gap --out "$R/gap" --compare "$D/evidence/gap"
python3 -IBS "$D/native/check_gap.py" "$R/gap"
cmp "$R/one/original-O3.txt" results/cross/original.txt
```

The first run used CPython 3.13.5. We repeated the integrated upstream command on 3.12.16 using a separate destination. The CLI tests ran on 3.13.5. Both regenerated the same 14 report hashes, six example trees and dashboard. The router diagnostic's strict exit 3 is expected for the original. No screenshot comparison was used for the original dashboard.

## Independent experiments

```bash
python3 -IBS experiment/build_mix.py "$R/headers" "$R/mix"
python3 -IBS experiment/check_mix.py "$R/mix" >"$R/fresh-mix.json"
cmp results/mix/summary.json "$R/fresh-mix.json"
python3 -IBS tail/replay_tail.py "$W142" "$R/tail"
for f in original tail_only; do cmp "$R/tail/$f.jsonl" "tail/results/$f.jsonl"; done
python3 -IBS experiment/cross.py "$R/headers" "$D" "$R/two"
python3 -IBS experiment/cross.py "$R/headers" "$D" "$R/three" --with-divider
python3 -IBS experiment/cross.py "$R/headers" "$D" "$R/four" --sum-check
for f in "$R"/{two,three,four}/*.txt; do cmp "$f" "results/cross/$(basename "$f")"; done
```

The three cross commands build throwaway header variants and run the original Desktop drivers and checkers. The four changes are diagnostic experiments. The sum check rejects the fallback if addition would exceed the available range. No part is a complete implementation for real V72. Expect different machine metadata on a different host. Preserve a transcript difference and inspect it before comparing totals.

## Additional census

This appendix checks the separate synthetic Q8 design. It does not measure model quality or production latency.

```bash
mkdir "$R/census"
cp "$D"/study/census/{census.cpp,build.sh,compare.py} "$R/census/"
(cd "$R/census" && nice -n 15 bash build.sh "$D/study/arithmetic")
cmp "$R/census/counts.csv" results/replay/counts.csv
nice -n 15 python3 -IBS "$D/study/sample.py" --out "$R/sample.jsonl"
```

The final command takes several minutes. Compare the 48 shard IDs and digests, ignoring timing and machine metadata. The 3,145,728-case compiled comparison is aggregate and the 49,152-case Python selection is partial. The multi-hour full Python trace regeneration was outside this replay.
