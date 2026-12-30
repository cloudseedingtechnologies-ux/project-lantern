# Lantern Desktop · Sign Comparison v1.0.0

**Private companion to Seven Bins v1.0.0 · 28 December 2026**

Read the [eight-page guide](Lantern-Sign-Comparison.pdf) first. Both packages belong to the [same private folder]([private-source]). This supplement requires the parent for the end-to-end replay. It preserves the earlier release and its original claims. All inputs are synthetic. Real V72 stays on HOLD. Archived 407 stays quarantined and #426 stays paused.

## Decision for the crew

Keep the centered reader as the fixed-budget research baseline. Use the adaptive reader as a numerical referee and the integral proof as a separate mathematical check. The direct alternatives merit a smaller implementation comparison. The new test supplied no delivery advantage among the Desktop alternatives. An outside holdout and an implementation cost study are still needed. None of this qualifies a running model or solves unrestricted flat inference.

| Comparison | YES | NO | HOLD | Interpretation |
|---|---:|---:|---:|---|
| E, signed | 553 | 168 | 47 | Earlier policy |
| E, centered | 600 | 168 | 0 | Frozen for E |
| E, expanded direct | 600 | 168 | 0 | Retrospective. All 47 also recovered here |
| F, Astra v2.9 | 61 | 13 | 182 | Tiny repair produced the same outcomes |
| F, centered | 104 | 152 | 0 | Preserved all earlier deliveries |
| F, integral | 104 | 152 | 0 | Same words and decisions as centered |
| F, expanded direct | 104 | 152 | 0 | Same words and decisions too |

A YES is an actual delivered vector meeting the exact inclusive 1/10 Euclidean relative-error test. An exact zero target requires exact zero. A NO requires a proof that no allowed BF16 vector meets the test. A HOLD supplies no vector, even if its internal proposal looks good. A different internal word is not by itself an inaccurate delivery.

## Replay with original inputs

Start with the two ZIPs and their matching sidecars in an otherwise clean private directory. Check the two SHA-256 values against a separately received message. The parent digest is `bd4ae4e14d2de4416adb3175d3962d29f52c0fbd3a4c82b1bfec2ff656d34d08`. Review the small source files before running. The default replay and full replay require Python 3.12 or 3.13 with the standard library, including lzma, on Linux. The shell example uses GNU sha256sum, mktemp and unzip. Use roughly 1 GiB of free space with additional room if regenerating all parent logs. The replay limits affinity to one CPU where available and requires no GPU, network or installation.

~~~sh
set -eu
umask 077
base=Lantern-Desktop-Seven-Bins-v1.0.0
add=Lantern-Desktop-Sign-Comparison-v1.0.0
d=$(mktemp -d ./lantern-independent.XXXXXXXX)
for f in "$base" "$add"; do
  sha256sum -c "$f.zip.sha256"
  unzip -q "$f.zip" -d "$d"
  (cd "$d/$f" && sha256sum -c --quiet SHA256SUMS)
done
cd "$d"
python3 -IBS "$add/verify.py" "$base" check --full
cat check/RECEIPT.json
~~~

Full mode runs 23 stages. Omitting `--full` gives 12 focused checks, including all finite rank checks, the four paired exclusions and alternative polynomial tests. Full mode also rebuilds the edge grid, reruns the searches, recomputes the standalone proof checks and recreates the complete sealed F draw from its existing seed. It compares eight F artifacts byte-for-byte, including compressed inputs, raw predictions, the reference stream, decisions and summary. The Python reports, proof streams and raw records are deterministic under the tested environment. Timestamps, measured times and paths can differ elsewhere. XZ compression can vary across library versions. Preserve any failure even when uncompressed content agrees.

For the optional all-history checks, from the same fresh parent directory after setting the shell variables above, run the following one at a time. A full base replay takes substantially longer. Output directories must be new, external to both source trees. The result of the full parent run can be reused. Omitting `--full` from the **supplement** still runs the optional history stages when requested.

~~~sh
python3 -IBS "$base/replay.py" base-full --full --jobs 1
python3 -IBS "$add/verify.py" "$base" with-history --history base-full
~~~

The standalone [rank audit](rank-audit/README.md) needs no parent to verify the supplied exact inequalities and matrix ranks. It does not check the reader or prove the mathematical transfer on its own. Open the verified supplement directory and run

~~~sh
python3 -IBS rank-audit/verify.py rank/range.json
python3 -IBS rank-audit/determinants.py rank/range.json
~~~

## Where to check each claim

* **Causal attribution.** [Plan](PLAN.md), [earlier proof](MATH.md), [one-term control](STEP.md), [physical construction](PROBES.md) and [edge decisions](records/edges.csv). The 168 positive development examples and their 168 reflections have shared structure. The direct extra term, absolute moment and centered calculation each saved 22 deliveries after expanded direct. Only the signs differ on another 64 of the 86 new absolute-moment votes. Every arithmetic mechanism has its own cost.
* **A uniform sufficient list.** [Row replacement proof and model](rank/README.md), [1,452 positive witnesses](rank/range.json), [second implementation](rank-audit/verify.py) and [determinants](rank-audit/determinants.py). For the same centered code, 2,905 signed ticks including zero, a gain of 396 against the parent and 382 against the intermediate tighter bound. A proof draft under the given assumptions, with 29,040 exactly checked inequalities. Every tick from −112 to 112 is included. Tick 113 is unclassified by this argument. All six controls at ±113 succeeded.
* **Separate sign arguments.** [Analytic family result](contact/THEOREM.md), [single-height certificate](contact/LIFT.md), [integral test](contact/KERNEL.md), [independent mixed controls](kernel-review/README.md) and [stress cases](contact/pressure.json). The centered and integral methods agree on the 120 retrospective stress cases. The coordinate split lost all 59 mixed exclusions. Across 17,650 historical records all centered baseline predictions were recomputed. Only the 779 affected calls were rerun through the changed sign routine. The unchanged branches reused the baseline results.
* **F, one new internal draw.** [Plan](panel/PLAN.md), [design](panel/DESIGN.md), [control of inputs and seed](panel/DRAW), [typed evidence](panel/draw.json), [complete decision table](panel/results/matrix.csv), [summary](panel/results/result.json). The designer's validation note describes the zero-seed development run. Only the saved nonzero seed was used for scoring. We locked the candidate policies and independently written generator before that draw, then recorded raw outputs before grading. No generator family labels selected the reader. Internal chronology has no external timestamp. Earlier aggregate results were known. Ordered keys were unique and no overlap appeared among the comparison keys tested. The method does not identify every possible mathematical equivalence. CPython 3.12 and 3.13 agreed byte-for-byte.
* **Four open signs.** [Original offline attempt](contact/f_check.json), [paired identity](contact/PAIRS.md) and [new witnesses](contact/pairs.json). The third audit verified 32,768 adjacent boundaries, including 77 ties. It left four margins open on the first pass. The later identity resolves precisely those four as exclusions. It is a retrospective proof, with 512 rejected corruptions. The independent numerical readers already agreed on the 256 cases.
* **Reproducibility.** `earlier/` contains nonpassing harnesses. Do not use those for normal replay. `continuation/` is an embedded copy of checkpoint 000011, captured before packaging and transport. Its records and paths document that stage. The accompanying transfer receipt supersedes the packaging TODO there. The earlier official claim-card validator was unavailable, so the parent reports a local field and digest check separately. All reported numerical checks use their own executable evidence.

## Costs, scope and timing

The original source used one 64-word BF16 output under an exact inclusive Euclidean tolerance. It supplies a visible, deterministic intermediate record even on abstention. `matched-check.json` checks 3,312 records including refusals for optimized direct, absolute moment and centered. `matched12.json` and `matched13.json` store rotated measurements. `contact/cpu12.json` and `contact/cpu13.json` compare five implementations including the checked and optimized centered readers, the two lift methods, and the variable-resource adaptive oracle.

| Median milliseconds per call, Python 3.13.5 | F query | F + build | Stress query | Stress + build |
|---|---:|---:|---:|---:|
| Checked centered | 2.302 | 5.223 | 2.664 | 5.417 |
| Integral | 2.102 | 4.925 | 2.726 | 5.604 |
| Optimized centered | **1.211** | **3.993** | 1.724 | 4.409 |
| Adaptive numerical reference | 1.901 | 4.819 | **1.345** | **4.091** |

One CPU per process in a shared Codex Cloud Linux environment. Each time is the median of ten rotated batch means over the 96-request hash-selected F sample or 120 stress requests. Prebuilt and combined columns differ by common counted-row construction. Provisioning and build-only measurements are separate. Physical cost of validation, uncompressed tokens, I/O, persistent storage, hardware and real fallback is outside the table. The integral routine has no corresponding optimized implementation here. Timing order by workload held in Python 3.12.14 too. The adaptive reference can use wider arithmetic. No equal-hardware conclusion follows.

For a fresh optional CPU measurement use `python3 -IBS "$add/contact/time_kernel.py" "$base"` from the sibling directory. Such timing is never a replay pass criterion. The already rendered PDF needs no Python packages. Optional regeneration with `python3 -BI guide.py ../NEW.pdf` inside the supplement uses ReportLab 4.4.9, Matplotlib 3.10.8 and Open Sans and Noto Serif at the listed Linux font paths. Put any new output outside the checked archive.
