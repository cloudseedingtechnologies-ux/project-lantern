# Project Lantern · Vector cancellation v1 · 2026-12-29

Start with Lantern_Vector_Card.tex and Lantern_Vector_Proof.tex. The guarantee concerns a single returned head against its original dense target. The exact relative norm limit remains 1/10, inclusive, with a zero target accepting only zero. Real V72 stays on HOLD. Archived 407 remains quarantined and #426 paused.

## Reproduce the result

Use CPython 3.12 with the standard library. No network or GPU is required. Run from the directory containing this file with unused output paths.

    sha256sum --check --strict --quiet SHA256SUMS
    python3 -IBS replay.py ../new-vector-replay

Optional local timing run

    python3 -IBS bench.py ../new-vector-clock

The timing log records observations on shared compute. Replay checks its arithmetic and verdicts separately from deterministic output reproduction. Timings will vary. All timings cover a cohort of inputs already in memory and exclude certificate-input construction, model execution and disk I/O. Interaction construction and fallback are included. The earlier baseline uses its original assertion checks. The vector code uses exact integers and verifies reconstructed maximizing corners on the exact path. Work, memory and constant factors are different across methods.

## Navigation

* vector.py implements fast(C,pages) and exact(C,pages). The quick path is sound with an inconclusive state. The exact solver can have exponential cost. When using the staged method, run exact on unresolved. See bench.py. On negative, the sign guard fails. On positive, the reduced squared excess is provably positive. Neither is an authorization to deliver. Retain already verified successes for matching data under the same contract before imposing any operational caps on new trials.
* Inputs are C=((x1,...,xd),tau) and a list of ((g,t),width). The code multiplies by width. These unscaled (g,t) pairs are W on the new card. Use common exact integer units for the center and scaled increments. The mathematical guarantee relies on these assumptions. Use outward enclosures, never a floating threshold or fraction truncated toward acceptance.
* circle.py implements exact planar reduction. scale.py and scale.json give structured tests through 65,536 planar pages. The large example has an analytic answer, without exponential reference enumeration. The full signed matrix is unnecessary on this path.
* data.py regenerates the inherited panel and creates the fresh boundary pairs. freeze.json pins the generator, reference and two methods before the local draw in draw.json. This is a reproducibility commitment, not an external timestamp. The quick-path second triangle was motivated by known case 2709. The separate planar implementation and stress cases are supplemental checks outside that freeze. The original card source is under original/.
* exactref.py observes the frozen original functions and exact decisions. It visits all endpoints in Gray order with independent arithmetic. The shared inputs, Python interpreter, mathematical model and pseudorandom generation are common dependencies. The main run regenerates the same payloads separately and requires equality by cohort, index and SHA-256. The historical source had aggregate results only. The identity list is reconstructed from its deterministic program. Duplicates stay separate. The original self-tests also replay unchanged.
* heads.py constructs signed synthetic 64D and 128D BF16 attention examples. Positive integer weights correspond to exact logarithmic scores. The dense margin is the squared integer numerator norm minus 100 times the squared residual norm with denominator cleared. The delivered word is fixed. No trained model, real KV traffic or external custody is claimed.
* results/decisions.csv covers the 29,000 originals plus 588 physical-model controls and 768 fresh box calls. results/recovered.csv lists precisely the 1,060 prior safe holds. Each row binds cohort, index and digest of compact JSON [C,pages]. scalar_min is the smallest scalar coordinate. square_min is the smallest squared scalar minus squared spatial norm. peak_mask selects a worst corner (least significant bit is page zero), or a negative-scalar witness when the sign test fails. A blank dense_margin indicates a box test with no individual physical answer. A failed box means that the supplied bounds are insufficient.
* results/controls.json includes exact contacts and the tetrahedral limitation. results/dimensions.json and summary.json break down all trials. timing/ contains five rotating-order runs per cohort and method. The summary field fast_negative counts negative scalar guards. fast_positive counts provably positive excesses. fast_unresolved counts cases needing exact refinement.
* Preserve the distinction between the exploratory 12,000 multi-page comparison, designed attention controls, fresh boundary pairs, additional planar stress inputs and live measurements. No headline combines their rates.

For future work, improve the page summaries for the 37 accurate held BF16 controls. Reuse the observed failure witnesses to decide where to refine and measure the extra input reads. A guaranteed box test by itself cannot accept two different physical completions of the same box when one actually violates the contract.
