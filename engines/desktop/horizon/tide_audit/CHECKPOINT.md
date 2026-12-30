# Tide audit • sealed synthetic checkpoint

Cloud executor, Linux CPU 1, nice 19. Python 3.12.14 and 3.13.5 produced byte-identical receipts. There is no randomness, external dependency or data download. The initial audit harness needed a missing math import before its first successful receipt. Frozen project sources stayed untouched.

The audit covers the signed preparation functions of after13/tidesign.py, auxiliary numerical functions from the earlier independent Crest audit, and the genuine packet and refinement interfaces. Its source list pins the earlier audit and source inventory transitively. Keep the parent project layout, including crest_audit, beside this directory.

Run from tide_audit with the project root as the final script argument.

```sh
set -euo pipefail
sha256sum -c SHA256SUMS
taskset -c 1 nice -n 19 python3 -IBS audit.py .. | cmp - receipt.json
taskset -c 1 nice -n 19 /usr/bin/python3.13 -IBS audit.py .. | cmp - receipt.json
```

Read PROOF.md for hypotheses, debit accounting and numerical conclusions. The receipt records all endpoints, proof changes, one-credit stops, observed widths and synthetic wire identifiers. The pressure tests exercise isolated direction preparation. The contact fixtures check consumer behavior using synthetic risk inputs. No new delivery count follows.

For continuation, keep any later untouched challenge separate. Measure matched whole-reader effects including setup charges, finite support lost to capacity and actual signed contacts. Preserve real V72 HOLD, archived 407 quarantine and the pause on #426.
