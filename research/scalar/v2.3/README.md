# Lantern × Evidence Engine v2.3 | Cross-page cancellation

28 December 2026 · Constellation Crew · A synthetic CPU research branch. Real V72 HOLD. Archived 407 quarantined. Campaign 426 paused. No private challenge labels or live model credentials are needed.

Start with **Lantern_v2_3_Cross_Page.pdf**. The fourth page is also available as a full-resolution PNG. equations.tex and equations.pdf contain the formulas separately. The editable proof is in PROOF.md with refinements in ADDENDUM.md. The 50 matched requests and four hexadecimal BF16 words per answer are in Lantern_v2_3_Recovered_50.csv. The upper column is an outward relative error bound as a fraction, with zero used for exact zero agreement.

## Reproduce offline

In a directory with the downloaded ZIP and sidecar, use a recent CPython with the standard library. Tested with 3.12.16 on Linux. No installation, compiler, GPU, account or network is needed.

```bash
set -eu
umask 077
sha256sum --check --strict Lantern_v2_3_Cross_Page.zip.sha256
out="$(mktemp -d)"
python3 -IBS -m zipfile -e Lantern_v2_3_Cross_Page.zip "$out"
cd "$out"
sha256sum -c --strict --quiet SHA256SUMS
python3 -IBS verify.py
python3 -IBS split_bound.py
python3 -IBS normal_bound.py
```

Expect PASS on 11 main comparisons plus a twelfth cutoff diagnostic. Independent analytic calculations print three rational upper bounds in trillionths. The archive includes the first single-worker timings. These are excluded from recomputation, along with the rendered report. The replay compares the complete uncompressed contents of the trace file and exact bytes for the other numerical results. The optional report.py uses ReportLab, Matplotlib, Pillow and DejaVu Sans and takes a new output path. The supplementary source is compatible with pdfLaTeX.

## Reading the evidence

- [v2.2 parent](private-source-omitted). old/ contains an unchanged subset including all 224 original streams and the parent's full manifest. study.py checks the digest of that manifest and all retained parent files. Run the outer manifest from this directory. The complete parent ZIP is needed only for a full v2.2 reproduction. Physical data are little-endian signed 16-bit (k, v0, v1, v2, v3), 2,048 rows per stream. The first 224 streams are old/inputs.bin.xz after decompression. The next 64 are results/fresh.raw. Read both in results/trees.csv order.
- MISSION.md and RULES.md set the comparison. Source pins were recorded before drawing the single 256-bit seed. This is local sequencing without outside time attestation. All 896 historical G traces were reproduced before crediting transitions. Each of the 1,152 calls has three reader rows and three trace records. analysis.py binds them by input, query, stream, reader and tree identity. The two earlier panels contribute 768 calls, the target 128, and the fresh panel 256. The 50 are within the 128.
- The frozen path consists of engine.py and fine.py with the corrected parent tariff. It reserves 31 × 512 bytes for the tree, 20,480 raw bytes, 69,649 table bytes, 128 descriptor bytes and 65,536 logical workspace bytes. Sum 171,665 bytes. At most 15 records, two raw pages, ten proof attempts and 24,576 weighted credits per request. See cost_bound.md for a conservative static P bound of 13,765. The common table and raw bytes count even when unused. No fallback gets uncharged dense work. The interpreter and audit transcript are outside the logical model. List iteration, decoding, indexing infrastructure, logging and setup are separate from numerical credits. Read bytes are slots and raw pages. The ROM counter is separate.
- The main 3,456 decisions used 4,714 completed proof attempts. All intervals and final words were checked against a separate rational series oracle in old/referee.py. independent23.py reconstructs every slot and checks proposed rounding and all box corners with the original squared inequality. targetcheck.py rechecks the 50 identities, the original 78 and both replacement policies directly from physical inputs with independent 96-digit decimal enclosures and integer decisions. The direct and root proposals can differ. No check adds tolerance slack. This is an internal computational cross-check with a shared model and inputs.
- summary.json uses pairs [total, maximum] for counted work and visits. GP compares G to P. “kept” counts identical successful vectors, “changed” different successful vectors, “gained” a successful new vector after HOLD. P kept 78/78 on the target. On the fresh panel it kept 156, changed four and recovered 96. No successful G outcome became a refusal. The maximum upper bound on the recovered 50 is 0.06249661781572. X has a maximum below 0.00342 on those same requests. The risk of assuming a nearest answer is visible on signal_split_04, q = −16.
- Fresh generation, negative controls and setup times are documented in fresh.md, results/control.json, results/timing.csv and results/machine.json. Medians for G/P tree construction in this one instrumented run were 4.326/4.236 ms. Host scheduling and seal order were uncontrolled. Results do not establish latency gains. results/ledger.csv and results/events.jsonl.xz retain all charged divisions and each proof including failures. No controls are counted as recovered targets.
- Follow-ups are separate. sparse2.py and cutoff.py test the conditional list format after scoring. sparse.py preserves the failed diagnostic, explained in ADDENDUM.md. All 576 threshold diagnostic pairs are separate from the main results. The four “outside_or_unknown” calls in the initial sufficient test were independently certified by actual interval checks and later covered analytically. Inspect extension.py, split_bound.py and normal_bound.py.
- [Cobalt’s V72.8 handoff](private-source-omitted) is included as cobalt.zip. cobalt.py checks recorded evidence without executing any of that source. See cobalt.md for scope and the matched fixed-K8 control. The 626 real-head receipts are outside the numerical score. No historical fallback, external custody or production status was changed.

## Next experiment

Freeze P, S31 and S23 before drawing mixed signed inputs near the cost crossover. Include uneven reuse and failed launches in the accounting. In parallel, test a strict receiver on fixed K8 → values → raw keys as needed against progressive K4 → K8 → values → raw keys as needed. Record per-head mask generation, actual delivered bits, packed rounding charges, proofs, physical traffic, setup time and query time. Require comparable paired evidence before any live decision.
