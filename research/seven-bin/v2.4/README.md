# Project Lantern v2.4

Read 00_START_Lantern_v2_4.md, then Lantern_v2_4.pdf. The companion equation sheet and both pdfLaTeX sources are included. This package is private research. It contains earlier packages as evidence. Do not execute their archived native files. The checks here use Python standard-library arithmetic, sha256sum, cmp, unzip and a POSIX shell.

## Replay

Check the ZIP sidecar against the exact filename before extraction. Extract in an empty private folder. From the extracted project root run

```sh
sha256sum --strict --quiet -c SHA256SUMS
sh verify.sh wide
sh verify.sh prefix
sh verify.sh d64
sh verify.sh crew
```

Alternatively run sh verify.sh all. Use CPython 3.12, tested with 3.12.16. Each mode prints its private output location and leaves its own evidence in place. The checks run independently. The full calculation can take minutes. The two summaries in the preexisting D64 ledger are kept as inputs with pinned hashes. Optional discovery files fit.py, dual3.py and broad/{opt,proposal55}.py used floating-point search with SciPy and NumPy. They are unnecessary for verification and their output alone establishes no bound.

## Contents and assumptions

- **wide** recomputes the five seals and the 120 sampled outputs from the two moment families. linear.py and broad/affine_v24.py verify the 439 slabs by two exponential enclosures. broad/joint55_v24.py and envelope.py independently check the 401 joint slabs. Exact rational slopes, outward integer bounds and the true-zero guard apply. See broad/BROAD.md for the dense reader. The mathematical derivations in the note remain subject to review. They have no formal kernel receipt.
- **prefix** regenerates prefix.json and independently checks every prefix and endpoint scatter from stream seed 2412036. Run wide as well for the scalar inequalities it uses. The tested stream has an intentionally coherent mean, integer exponents at the anchor and a limited query radius. The universal quantifier over real queries concerns the mathematical map with exact contraction and BF16 rounding. The executable query interface uses integer steps of 1/64. The experiment does not give a hardware latency result or certify any untested stream.
- **d64** verifies the v2.3 and nested v2.2 packages, generates the two new moment families, independently checks all the selected proofs and delivered words, and rebuilds the exact merge. For the six-field joins, see MERGE.md and independent/INDEPENDENT.md. Use tables/merged.jsonl for the 1,728 final historical outputs and tables/summary.json for their digest. The top-level CSV is a byte copy of the one in tables. Legacy bytes are kept from pinned evidence. The merge never selects based on a dense target. D64 was explored on known data. Treat extra permutations as paired observations.
- **crew** checks the actual Cobalt archive and predecessor traces, replays the metadata counterexamples, verifies Carbon's corner records and new certificates, and rechecks Desktop's saved votes using the oracle and earlier reader. The original Fix.1 replay compiles code, so this review uses only the offline numerical part. Rerun Carbon/CARBON.md separately for optional full proposal search. Cobalt's stored PASS statuses are joins only. The native RKV source bytes are absent. Archived 407 and the private challenge are outside execution scope.
- **Discovery record.** An early reporting conversion passed a Fraction to isqrt and stopped. The corrected lower bound floors the rational before integer square root. Five degree-one fits at gain 16 were excluded because of their positivity risk. Four-term and compact schedules are retained separately. A first independent joint search used 0.38 before tightening to 0.37973. No uniqueness or priority claim is made. The same-session independent readers provide implementation diversity, with shared source data and mathematical premises.
- **Storage.** Original packages from Desktop, Carbon and Cobalt retain their bytes under short filenames in inbox. The original v2.3 ZIP carries the earlier D64 material. No changes to the previously delivered files. All outputs here belong to a new research branch. CLAIM.json records the scope and open gates.

The data model, polynomial coefficients and casts are defined by gate.py and the v2.2 fixture generators. The D64 packed 128-bit signed lanes have ample headroom on the bounded stream. With n ≤ 2²⁰, tilt below 2⁴³, value numerator at most 16 and absolute monomial sum at most 16⁴ after contraction, cold accumulated lanes stay below 2⁸³. The compact hot terms use at most two rows of multiplicity 256 and two 2⁴³ factors. Full products, Gram matrices, comparisons, root bounds, casts and charges use Python integers. These widths are not a fixed-width qualification for native code.

The captured 80-block certificate uses the full block endpoint as an upper bound for earlier scatter in that block. A future prefix is never an input to an answer. A deployment could use the current scatter for a conservative online screen or a separately proven bound on future increments.
