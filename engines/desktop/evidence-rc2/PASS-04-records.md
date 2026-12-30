# Desktop • pass 04 • recovered addendum and independent CPU controls

Use a fresh private folder. This is a model and data audit. No engine or GPU is run. Authoritative byte inputs are the already verified [parent resume.1]([private-source]) and [Cobalt Build 5]([private-source]) ZIPs. Set OLD to the extracted parent and B5 to the original ZIP. The parent digest is 1ce6408ca17d787ced2d14df8c85470f4105c0e30d0034298294f500b9090616 and the observed Build 5 digest is 8eea433ccb50058707c926f0caf407773152554623e68b6525f7800ee5391a3b. All 112 Build 5 root records and 50 entries across its ten local checkpoint manifests verified. Only the CPU evidence is in scope.

The 180-call JSONL in checkpoint 000008 has independent SHA-256 925c0c6a08ce0a58955687a0d5917102bdd403eab20cbb3369b1548848f8c478. It records the earlier Feature E addendum. The 180-call reports in the top-level CPU folder concern a different build. Do not infer an additional set of 180 raw calls from those totals.

```sh
set -eu
umask 077
work="$(mktemp -d)"
python3 -IBS addendum/compare.py "$OLD" "$B5" "$work/legacy"
python3 -IBS build5-math/check.py "$B5" "$work/unit"
python3 -IBS norm-review/norm.py "$B5" "$work/norm"
diff -r addendum/expected "$work/legacy"
diff -r build5-math/expected "$work/unit"
diff -r norm-review/expected "$work/norm"
```

The 180 commitments agree, with 8 lost FP64 fallback-OFF deliveries relative to Lantern45 and 2 nonidentical accurate returns. All 2,324 saved product and 144 scaled exponential controls pass. The subnormal lower norm can be overstated. Under the stated IEEE assumptions, including valid upstream terms, extra upward rounding protects the default 11E comparison. The ablation and sign counterexamples are mathematical controls only. See each README and its local evidence.

Unresolved work includes native route bindings and the original candidate-side transcripts. No independently witnessed execution. Real V72 HOLD, 407 quarantined, #426 paused.
