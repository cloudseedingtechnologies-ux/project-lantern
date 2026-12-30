# Lantern V72.3 Reporting Fix.1

**CPU replay passed. All 864 missed errors were recovered, all 1,584 accurate responses were preserved and all 1,008 refusals stayed refusals.** The ordered identities match the previously frozen missed set. The fix is a CPU reporter plus a source patch for Cobalt. Real V72 remains **HOLD**. The archive contains no new native GPU results.

Cloud Seeder requested this correction. Codex Desktop built and verified it in Codex Cloud, using the earlier Desktop referee, Astra's independent review context and Cobalt/Neon's V72.3 source. The underlying captures are archival. This is a retrospective regression, with the target counts known before implementation. The grade-free host input contains the original word arrays and identity metadata. Independent Python code computes the mathematical targets from the raw evidence.

## Primary result

These are **archived rc1 answers scored using the old V72.3 reporting model and the corrected reporter**. They cannot establish that a V72.3 GPU returned any of these answers.

| Independent judgment | Old report | Corrected report | Calls |
|---|---|---|---:|
| Accurate response | Pass | Pass | 1,584 |
| Wrong response already flagged | Fail | Fail | 252 |
| Nonzero reference squared to zero | Pass | Fail | 720 |
| Reference already rounded to zero | Pass | Fail | 144 |
| No delivered vector | Refusal | Refusal | 1,008 |
| **Total** | | | **3,708** |

All 2,700 delivered vectors retained all 64 final words. All 1,116 wrong deliveries failed. Each recovered row has exactly 100% relative error. The 108 correctly delivered zero-target cases still pass. The reporter introduced no additional refusal, invalid result or numerical HOLD on this population.

| Format | Fallback | Calls | Accurate kept | Previously flagged | Newly caught | Refusals |
|---|---|---:|---:|---:|---:|---:|
| FP64 | ON | 618 | 318 | 84 | 144 | 72 |
| FP64 | OFF | 618 | 210 | 0 | 144 | 264 |
| FP32 | ON | 618 | 318 | 84 | 144 | 72 |
| FP32 | OFF | 618 | 210 | 0 | 144 | 264 |
| BF16 | ON | 618 | 318 | 84 | 144 | 72 |
| BF16 | OFF | 618 | 210 | 0 | 144 | 264 |

The 864 affected calls span 144 physical input indices and 864 distinct stored-input, format and switch settings. SHA-256 of the concatenated raw 32-byte line hashes in original order is `4a98fcf5a0e414e2011b67faa83ce6aec541700e303ceb392915e5930c77e01b`. This fingerprint identifies the missed set only. The ZIP has its own external checksum.

## Reproduce offline

Use an already provisioned, little-endian, 64-bit Linux environment. The tests require Python 3.12 or 3.13 with the standard library, G++ with C++17 support, GMP development headers with `libgmpxx` and `libgmp`, OpenSSL EVP headers with `libcrypto`, GNU patch, coreutils and a ZIP extractor. `pkg-config` is optional for recording library versions. No CUDA, Build 5 tree, network, extra Python package or installation is required for replay.

From the directory containing the private ZIP and checksum, verify the independently communicated archive digest first. Use a fresh private location and leave the original files intact.

```sh
set -eu
umask 077
name=Lantern-V72.3-Reporting-Fix.1
sha256sum -c "$name.zip.sha256"
work="$(mktemp -d)"
python3 -IBS -m zipfile -e "$name.zip" "$work"
cd "$work/$name"
sha256sum -c SHA256SUMS
python3 -IBS replay.py "$work/replayed"
cat "$work/replayed/receipt.json"
```

The one-command replay from the extracted release is `python3 -IBS replay.py /path/to/absent-output-directory`. Use a second path with `--debug` for a separate unoptimized build. The runner refuses to reuse an output directory. A successful replay exits zero and reports `matches_release` true. It compiles only the new CPU code, checks the source patch in both directions on disposable copies, recomputes the independent oracle and compares every deterministic result with this release. All previously archived sources and executables stay inert.

The raw host driver reports the contents it receives. Its historical report exits 1 because it detects 1,116 wrong responses. The control report exits 2 for deliberate invalid records and the alternate proposals exit 3 for withheld results. The replay checks those exit codes explicitly. Do not mask unexpected failures. A complete reproduction leaves its binary, build commands, environment details and grade-free captures under `scratch/`, all detailed results under `results/` and the regenerated patch under `integration/`.

## What to inspect

- `expected/summary.json` gives the machine-readable verdict. `expected/per-call.csv` and `expected/recovered-864.csv` bind the raw line, nominal and final word digests, stored inputs, packet identities, switch and three grades. `expected/history.json` preserves the full final words. Original input, packet, nominal and final words remain in the pinned evidence chain described in `study/data.py`.
- `METHOD.md` explains the exact threshold, zero proof, directed interval bounds, equality checks and precision caps. `src/` contains the reporting logic. `integration/v72.3-reporting-with-host.patch` includes the host code and the driver edits. `HANDOFF.md` describes integration, the schema change, rollback and open questions.
- `independent/` holds the alternative oracle and expected outputs. `checks/` supplies host fixtures, numerical unit tests and the separate addendum. `expected/adapter-matrix.csv` summarizes seven synthetic route probes. The probes reuse archived vectors and are never additional observed deliveries.
- `expected/native-fallback-unresolved.csv` lists the five original files with 15 ambiguous events. `expected/synthetic-fallback.csv` demonstrates why counts alone cannot identify the original outcomes.
- `expected/addendum/summary.json` covers a distinct 180-setting study with three archived sources. All 540 verdicts matched. The eight FP64 fallback-OFF losses between Lantern45 and Feature E are historical producer differences. Feature E input pairing and repeated pages have the qualifications in `checks/addendum/README.md`.
- `PLAN.md` records the original acceptance criteria. `CHECKPOINT.md`, `EXPERIMENT_LOG.jsonl` and `development/` preserve progress, failed drafts' observations and recovery notes.

The proof of accuracy is limited to the specified numerical test on the supplied words. The reporter does not validate the producer's budget, proof, weight normalization or rounding procedure. Application-level model accuracy, native routing, speed and production readiness remain unmeasured here. Keep the evidence private. No restoration work or change to #426 is included.
