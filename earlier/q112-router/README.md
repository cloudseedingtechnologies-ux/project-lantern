# Lantern | Can the public V72 router deliver the Q112 error?

**Yes, on the pinned Carbon Wave 142 release.** A build of the unmodified 408 source accepted and returned a negative coordinate for a strictly positive mathematical answer. The separate C++ test in independent/ also reached Tier 1B with default arguments. Nobody called the fallback directly in either test. All cases are synthetic. Qualification of any other engine, including Cobalt’s separately built V72, requires its own source identity and replay.

## Replay

The entire private source ZIP is preserved in upstream/. No credentials, installations, GPU, network, external models, live benchmark devices or profile edits are required. Review the source including the C++ archive before compiling. Work from the extracted Lantern_Q112_Router directory on a little-endian Linux x86-64 system with Python 3.12 or 3.13. Leave assertions on. The fast inspection uses the Python standard library and the captured responses.

    sha256sum --strict --quiet -c SHA256SUMS
    python3 -IBS replay.py

To compile and execute the original public CLI with a C++23 g++ compiler, use a copy on a machine with at least 1 GiB of available RAM and several hundred MiB of temporary disk. The commands write to new temporary directories only. Use the quick option first.

    python3 -IBS replay.py quick
    python3 -IBS replay.py width
    python3 -IBS replay.py trace
    python3 -IBS replay.py full

- **offline** reconstructs all 20 public inputs, recomputes exact rational reference intervals for the stored responses, checks inventories and deterministic outputs, tests the three extra cases and verifies the independent API logs. Success means the evidence, including wrong answers, matched. No C++ code runs.
- **quick** adds a fresh unmodified build and three public requests. It checks the fast baseline, the exact-null-key case and the four-entry wrong-sign case.
- **width** compares the proposed widened primitive against Python integers on 12,600 deterministic rows.
- **trace** adds read-only diagnostic prints to a temporary source copy. All nine captured binary responses must match the untouched driver. This mode is supplementary to the unmodified runs.
- **full** builds the original and all three variations and repeats the matrix, eight O0 jobs, six extra comparison jobs, two self-tests, width checks and traces. It may take several minutes. Primary O3 captures used -march=haswell. The portable replay omits that CPU-specific flag. A change to any captured byte is reported rather than averaged away. The direct C++ program has its own command below.

A compact input is included for anyone who already has a reviewed W142 executable. In a fresh writable scratch location, set DRIVER to the full path of that executable. Start this example from the extracted kit root. The decompressed request uses 16,797,040 bytes.

    repo="$PWD"
    scratch="$(mktemp -d)"
    gzip -dc "$repo/04_pair.bin.gz" > "$scratch/pair.bin"
    "$DRIVER" --eval-batch-v72 "$scratch/pair.bin" "$scratch/reply.bin"
    cmp "$scratch/reply.bin" "$repo/observed/original/04_pair.bin"

A byte match reproduces the wrong acceptance. A proposed repair should change this answer. The paired exact-real answer is positive. See REPORT.md before interpreting a difference.

### Check one response without trusting a particular output hash

    python3 -IBS check_pair.py
    python3 -IBS check_pair.py observed/wide/04_pair.bin
    python3 -IBS check_pair.py observed/guard/04_pair.bin

For a fresh run of this exact input, give the program the path to the new reply file. The format must match 408's extended V72 output. The independent checker rebuilds the exact request, uses only the bound x−x²/2 ≤ 1−exp(−x) ≤ x, and checks the entire delivered vector against the implied target interval. It does not import other local modules. The default reply is intentionally wrong, so exit 2 is expected.

| Exit | Interpretation |
|---:|---|
| 0 | Delivered vector fits tolerance on this single request |
| 1 | Input, file or format error |
| 2 | Delivered vector is definitely outside the 10% contract |
| 3 | Request withheld, no output to score |
| 4 | Inconclusive within this enclosure |

The input digest and output digest are separate. A 408 response does not carry its request hash. Record both together at execution time with the binary identity and the process return code. The checker cannot establish where a supplied reply came from. Run each example independently if your shell stops at nonzero exit codes.

### Second entry point

This C++ program uses the uncoupled default API, different sink geometry and a separate result parser. Compile in a private scratch directory. This small second experiment is not required for the other replay modes.

    repo="$PWD"
    scratch="$(mktemp -d)"
    python3 -IBS -m zipfile -e "$repo"/upstream/412*.zip "$scratch"
    cd "$scratch" || exit 1
    for opt in 0 3; do
      g++ -std=c++23 "-O$opt" -ffp-contract=off -fno-fast-math -I Lantern_W142_Carbon_V72_Research_Package "$repo/independent/threshold.cpp" -o test_api
      {
        ./test_api 32767 255
        ./test_api 32768 255
        ./test_api 32769 255
        ./test_api 32804 255
        ./test_api 32804 256
      } > "api-$opt.txt"
      cmp "api-$opt.txt" "$repo/independent/threshold.O$opt.log"
    done
    python3 -IBS "$repo/independent/oracle.py" api-3.txt

## Contents

- REPORT.md explains the mechanism, exact witnesses, limitations and suggested release tests. CREW.md is a short optional handoff.
- PLAN.md and matrix.json define the fixed matrix. cases.py builds deterministic inputs and parses the original 408 output. reference.py independently reads the K, V and Q bytes and computes the mathematical targets without using Lantern’s arithmetic.
- observed/ contains complete raw output records, compiler receipts, the unchanged original self-test and independent diagnostic trace. Each file is a full single-job response, including every delivered coordinate and each head’s five budget terms. Reconstruct input bytes with cases.wire. Source inputs are identical across paired variants.
- results/decisions.csv is the per-head ledger. Its points are rounded for reading. bounds.json contains exact rational endpoints and input hashes. mass.json checks the normalized weight intervals using exact integers. summary.json is per build. original0 is a repeated subset.
- extra/ contains the unique-maximum controls. independent/ holds the second default API experiment. These cases stay outside the primary counts.
- changes/ contains three separate diffs against the same 407 baseline and a numerical exerciser. Never stack the patches. Only wide.diff both preserves availability and repairs both observed failures here. All are experimental and no installed code was changed.
- SHA256SUMS covers all other files. The .astralis directory contains compact continuity records. Preserve hidden files when copying. This package carries source and data, no compiled executable. The upstream archive is private.

## Input identity

[Carbon Wave 142 package 412]([private source])

    60be159d02dfb88452a66d75168122f9ac0f08f03270da12f44c38f38b47f5fd

The separately preserved [initial helper study]([private source]) motivated the question. This kit uses no code from that study to reach Tier 1B. The manifest establishes internal consistency against the reported digest. It does not attest a historical run on another machine.

### Isolated reply checker controls

    python3 -IBS test_pair.py

This runs five captured replies and seven generated variations on temporary copies. It covers an error in coordinate 63, zero, a nonfinite first coordinate, wrong geometry, incompatible counters, a tolerance boundary and a partial file. The twelve outcomes stay separate from the head counts.
