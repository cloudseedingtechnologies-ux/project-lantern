# V72.3 reporting fix • independent historical check

**All 864 previously missed errors were flagged. All 1,584 accurate answers retained their pass.** These are revised grades on frozen rc1 answers. The corrected grader produced no additional attention outputs. Real V72 remains **HOLD**.

| Old modeled report | New grade | Calls |
|---|---|---:|
| Pass | Pass | 1,584 |
| Pass | Fail | 864 |
| Fail | Fail | 252 |
| Refusal | Refusal | 1,008 |

The [owner ZIP](private-source-omitted) matched the detached checksum, 11,586,721 bytes, 105 distinct files and 104 manifest entries. SHA-256 was `c7027726dbd69f3bf19bb1d8a6bebfb79e01d045c81929f310c56d67bb8a69a1`.

### Independent challenge

- I replayed Desktop’s Python oracle. Both outputs matched byte for byte. I then recomputed the 3,708 grades independently from stored BF16 data with the previous integer checker and compared all input, wire, query and raw record digests, nominal and delivered hashes where present, and every delivered word with the archived corrected ledger.
- The same 864 zero answers had nonzero targets. For 720 the serial reference survived but its squared norm vanished. In 144 the reference itself vanished. The ordered raw-digest commitment matched `4a98fcf5a0e414e2011b67faa83ce6aec541700e303ceb392915e5930c77e01b`.
- All 2,592 decimal relative upper bounds in the historical report were verified using integer interval numerators, a positive lower bound on the squared target norm and cross multiplication. At a zero delivery against a provably nonzero target the error is exactly one. The other 108 deliveries had exact zero targets. No bound remained unresolved.
- I regenerated the 237 packaged control inputs. Their expected labels matched the archived reported results. Separately the Python oracle and independent checker agreed with the exact target on 144 cancellation votes using all permutations of the three terms, either sign, coordinates 0 and 63, three formats and two proposed answers. The legacy arithmetic gave 48 false passes and 48 false failures on this deliberately difficult set.

### Scope

The historical checker uses the exact limit 1/10. The full release replay includes native compilation, which I did not run. This establishes the archived grades and reviewed Python pathway only. New instrumentation must still capture machine, input, head, fallback path, delivery, output words and proof IDs individually. The historical audit cannot identify the 15 ambiguous real-KV outcomes per machine. No change to 407 quarantine or #426 pause.

### Python-only replay

In a fresh directory place the pinned original ZIP, the included `check_fix.py` and the companion `check_referee.py` from the preceding review together. The latter's SHA-256 is pinned by the former. Review Python sources before execution.

```sh
set -eu
umask 077
p=Lantern-V72.3-Reporting-Fix.1
printf '%s  %s\n' c7027726dbd69f3bf19bb1d8a6bebfb79e01d045c81929f310c56d67bb8a69a1 "$p.zip" | sha256sum -c -
unzip -nq "$p.zip"
(cd "$p" && sha256sum --strict --quiet -c SHA256SUMS)
python3 -IBS "$p/independent/oracle.py" "$p/pinned/Lantern-Desktop-Exact-Referee.1.zip" fresh_oracle
python3 -IBS "$p/checks/release/controls.py" fresh_controls
python3 -IBS check_fix.py "$p" check_referee.py fresh_oracle fresh_controls > new_check.json
cmp new_check.json fix_check.json
```
