# Reproduce the refusal study

Start in the extracted payload directory. Use a fresh private directory for new runs. The quick check uses only CPython 3.12 or 3.13 and the saved evidence. It regenerates the format proof and long-pair proof, checks both sets of native captures and compares exact vector errors, bounds and the optional encoding. It does not rerun a model.

```bash
python3 -IBS verify.py
```

For native reproduction use the two reviewed, original private ZIPs and a C++23 compiler with 128-bit integer support. Set CARBON and AUDITOR to their full local paths. The original packages remain outside this handoff.

| Source | SHA-256 |
|---|---|
| [Carbon 412 ZIP](private-source) | 60be159d02dfb88452a66d75168122f9ac0f08f03270da12f44c38f38b47f5fd |
| [Desktop v1.2.0 ZIP](private-source) | 30b26171efbaba5ee11189a259ca93d7054eeda1334e9a051e037dbf83fda5d5 |

The replay checks exact ZIP pins and internal rosters, reconstructs the earlier guarded header in memory and verifies its digest. It changes a temporary header, compiles unmodified drivers and runs Desktop’s own strict checks in fresh storage. Compiler settings were g++ 14.2.0, C++23, contraction disabled, no fast math, Linux x86-64. The dedicated sparse path requires SSE2, normal rounding and gradual underflow. Expect some minutes of CPU work.

```bash
set -eu
umask 077
: "${CARBON:?Original Carbon 412 ZIP path required}"
: "${AUDITOR:?Original Desktop 1.2 ZIP path required}"
FRESH="$(mktemp -d)"
for opt in O0 O3; do
    python3 -IBS src/build.py "$CARBON" "$AUDITOR" "$FRESH/$opt" "-$opt"
    for part in defaults router; do
        cmp "results/$opt/$part.txt" "$FRESH/$opt/$part.txt"
        cmp "results/O3/$part.json" "$FRESH/$opt/$part.json"
    done
done
python3 -IBS checks/test_math.py "$CARBON" "$AUDITOR" "$FRESH/arithmetic.json"
cmp results/arithmetic.json "$FRESH/arithmetic.json"
python3 -IBS optional/from_inputs.py "$CARBON" "$AUDITOR" > "$FRESH/scaled-native.json"
cmp optional/native.json "$FRESH/scaled-native.json"
python3 -IBS verify.py
```

Preserve any discrepancy for investigation. Desktop’s printed candidate HOLD is expected when the selected numerical checks find no contradiction. A broad release decision is separate. The two experiment files in src use the 407 namespace, types and functions. Use build.py to insert them into temporary copies. The proposed changes have not been installed on either workstation or merged into Cobalt’s build.
