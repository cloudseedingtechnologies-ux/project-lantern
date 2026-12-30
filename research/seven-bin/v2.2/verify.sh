#!/usr/bin/env bash
set -euo pipefail
umask 077
cd "$(dirname "$0")"
if [[ -f SHA256SUMS ]]; then sha256sum --check --strict --quiet SHA256SUMS;fi
dest=$(mktemp -d "${TMPDIR:-/tmp}/lantern22.XXXXXXXX")
printf 'Retaining verification output in %s\n' "$dest"
python3 -IBS dense.py
python3 -IBS poly_proof.py | cmp - poly.json
python3 -IBS fixtures.py | cmp - fixtures.json
mkdir "$dest/observations"
for script in replay explore energy lift challenge directional;do
    python3 -IBS "$script.py" "$dest/$script"
    for f in "$dest/$script"/*; do
        name=$(basename "$f")
        cmp "$f" "observations/$name"
        cp -n "$f" "$dest/observations/"
    done
done
python3 -IBS audit.py "$dest/observations" > "$dest/observations/audit.json"
diff -rq observations "$dest/observations"
printf 'PASS. Audit and all observations match byte for byte.\n'
