# Lantern engines and numerical referees

[Project Lantern](../README.md) · [Native implementations](../native/README.md) · [Public auditor commands](../docs/auditors.md)

## Run the five offline readers

The portable examples are already in this checkout. Older instructions about unpacking a ZIP refer to the original release. Run this command from the **repository root**.

```sh
python3 -IBS engines/check_readers.py
```

The command checks 209 original manifest entries across four kits and compares seven outputs byte for byte, including Factor's two examples and Duet's input binding check. All passed with CPython 3.12.16. The portable readers use the standard library, including lzma. The small binary samples and compressed JSON fixtures are synthetic test inputs. No network, GPU or model weights are required.

For missing reports and relocated Port32 studies, see the [archive guide](../docs/README.md#when-an-old-link-leads-nowhere).

| Directory | What to open |
| --- | --- |
| [Factor 1.0](desktop/factor/portable/README.md) | Receiver examples and verification costs |
| [Strand 1.0](desktop/strand/portable/README.md) | Try the two offset inputs with identical nearest words and opposite feasibility |
| [Duet 1.0](desktop/duet/portable/README.md) | Paired queries and binding distinct raw inputs to shared results |
| [Orbit 1.0](desktop/orbit/portable/README.md) | Two-dimensional queries and an independent referee |
| [Horizon 1.3.1](desktop/horizon/portable/README.md) | Reader comparisons including unresolved cases |
| [Lantern1164](cpu/Lantern1164/payload/REPORT.md) and [Lantern14](cpu/Lantern14/payload/REPORT.md) | CPU recovery studies, C++ engines and wire format |
| [Carbon](carbon/) | Selected Waves 140–142.1r5 headers, drivers, formal sources and receipts |
| [CUDA](cuda/) | V72.2 Build 5, 72.3, 72.4, 72.4.1 with separate I/O experiments, 72.11, 72.12, 72.12.1 and 72.14 |

The other Desktop directories preserve the evidence auditors (rc1 and rc2), exact referee, V72.3 reporting fix, pair sums, nearest BF16, cross-page and carry studies, centered methods, seven-bin and sign comparisons. The historical V72.3 source and the later [reporting correction](desktop/reporting-fix/) remain separate. The original reporting path can miss underflow errors. Use the exact referee when reviewing archived answers.

The numerical limit is 10% where applicable. HOLD means insufficient evidence. A proved impossibility is a separate outcome. **Real V72 remains HOLD.**

## CPU build checks

These commands passed on 64-bit Linux with GCC 14.2, GMP C++ headers and libraries, and x86 MXCSR support. Run from `engines/`. The second engine uses the wire header of the first. The first two commands only build the binaries. The two Carbon tests reported 24/24 controls and a four-mode PASS respectively.

```sh
set -eu
out=$(mktemp -d)
g++ -std=c++20 -O1 -ffp-contract=off cpu/Lantern1164/payload/engine.cpp -lgmpxx -lgmp -o "$out/engine1164"
g++ -std=c++20 -O1 -ffp-contract=off -I cpu/Lantern1164/payload cpu/Lantern14/payload/engine.cpp -lgmpxx -lgmp -o "$out/engine14"
g++ -std=c++23 -O1 -ffp-contract=off -fno-fast-math carbon/440*.cpp -o "$out/r3"
"$out/r3" --selftest "$out/r3.json"
cat "$out/r3.json"
g++ -std=c++23 -O1 -ffp-contract=off -fno-fast-math carbon/450*.cpp -o "$out/r5"
"$out/r5" --mxcsr-4mode
```

## Scope and gaps

- Treat the larger directories as source snapshots. Full archived campaigns can require omitted parent ZIPs, captured traces, intermediate ledgers, external tools and original layouts. Only the portable tests and CPU checks above were verified here. CUDA execution, Lean kernel checks and hardware performance remain separate.
- The Build 5 router header `cuda/72.2/src/lantern_v72_2_build5.hpp` includes `lantern_v72_io.hpp`, absent from this export. Recover the matching historical header and verify it against its original release before rebuilding the router. Do not substitute a different wire format.
- Carbon 413, 414 and 419 require an excluded quarantined header. Driver 422 requires excluded 421. Keep these as historical sources only. The 440 and 450 tests above are independent. Archived 407 stays quarantined and campaign 426 stays paused.
- Local paths, host names and private storage references were removed or replaced with placeholders such as `./external/`, `LOCAL-RUN` and `PRIVATE-REFERENCE`. See [source edits](source-edits.csv) for original and exported digests. Historical receipts describe the original files. Original portable-kit checksums are preserved.
