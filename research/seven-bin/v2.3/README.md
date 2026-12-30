# Lantern v2.3 • signed BF16 attention

Read Lantern_v2_3.pdf for the argument and the case study. Lantern_v2_3_Equations.png is the square equation sheet. Both TeX sources compile with pdfLaTeX. The separate sensitivity experiment in SENSITIVITY.md was added after the main note. Start with Lantern_v2_3_TwoWay.csv for the 385 previously deferred answers. The percentages already include the factor of 100.

## Decision

The frozen D64 payload is SHA-256 b90edc8de2ba3c9cacaa061be420a6dfc11a826a8b875518b83101c56eaae074 in the order of the 1,728 original requests. Each vector uses 64 big-endian BF16 words. All 1,343 earlier passes survive. The new certificate accepts 335 additional vectors and separately proves a strict error greater than 1/10 for the 50 remaining vectors. Those bytes must be withheld. A different candidate could still work. All decisions concern one attention head.

These are exact finite checks with proof drafts. No claim of novelty, unrestricted flat inference, generalization or measured system speed. All results are private. Real V72 remains on HOLD, 407 remains quarantined and campaign 426 remains paused. No GPU or native engine was run, no challenge labels opened and no prior artifacts replaced.

## Portable replay

Verify the sidecar in the directory that contains the downloaded ZIP. Extract into a fresh directory. Bash, unzip, GNU coreutils, diffutils and standard-library CPython 3.12 suffice. The verifier uses a private fresh scratch directory and prints the path. It leaves that directory intact.

~~~bash
set -euo pipefail
umask 077
sha256sum --strict -c Lantern_v2_3_Portable.zip.sha256
kit=$(mktemp -d)
unzip -nq Lantern_v2_3_Portable.zip -d "$kit"
(cd "$kit" && bash verify.sh)
~~~

The core replay validates the parent and the stored witnesses. It computes the adaptive and paired tests in integer arithmetic, rechecks the original BF16 answers using a dense interval implementation, compares the outcomes only after decisions are recorded, recomputes the 5,184 final trial margins, routes and 50 strict negative proofs, and verifies the additional order experiment. Development results were already known. There is no external blinding claim.

The separate [fixed QR witness](private-source-omitted) is optional. Its SHA-256 is 418ae2f04265328a58e050aa89850d7cbf57b5a1833645b0e8c010ecedea593a. Place Lantern_v2_3_Static_QR.gz alongside verify.sh and use bash verify.sh --static to add the full fixed-order QR coefficient replay. The ordinary replay scores the archived fixed-order decisions without this extra 37,716,162-byte file. This ablation has no role in the main result.

## Find the evidence

- PROTOCOL.md records the development objectives. The axis comparison retains the original projected channels and signed axis lifts as the old arm. No numerical matrix rank or minimal proof claim is made. The coefficient ladder uses selected feature counts.
- Lantern_v2_3_TwoWay.csv shows the routed first passing trial or the first strict rejection. The final three fields are the positive-only first selected counts on each path. Empty entries mean no positive pass in that arm. Receipt numbers refer to original 1-based query order. The earlier Lantern_v2_3_385.csv keeps the positive-only PASS or DEFER distinction and enclosures in units of 1e-15 relative error. Its last column counts pair channels at the last positive-only trial.
- results/combined/budgets.csv counts passes at each cap among the 335. results/cost.csv also counts work on all 50 other candidates before adding strict early stopping. results/dual.json records the strict stops. results/reject.csv binds every query and positive doubled rejection margin. Its cost is the sum of selected term counts over all attempted rungs, excluding factorization and gate overhead.
- results/first and results/static store the fixed QR experiment. results/adapt, results/assay, results/split and results/route.jsonl preserve the adaptive and pair trials. The ordinary arm checks directional and spectral gates together. A paired proposal tests both the ordinary and paired enclosures. The new feature slots and adjacent-value pairing are independent choices.
- independent contains a separate dense implementation and direct raw-row proofs. See its README files for exact methods. The negative audit projects data before taking sums of squares, so it needs neither stored scatter matrix. Its 50 strict proofs were all inconclusive under the ordinary bound on the same trials.
- controls.py verifies parity witnesses unrelated to the scored queries. It also checks saturation before adding a 513th key. The verifier is scoped to the pinned inputs. For other streams enforce all domain, width, uniqueness, multiplicity and pairing preconditions first. Use arbitrary precision or prove every intermediate safe. The signed 128-bit lanes apply only at unpack. The correction verifies 16 times the sum of absolute unshifted fitted contributions is strictly below 2^127 before decoding. Products and comparisons are unbounded integers.
- crew/combined/CREW_REVIEW.md covers Cobalt and Carbon, including the per-file ambiguity list, page bounds, static Lean scope, timing and a proposed tighter centroid bound. crew/referee/REFEREE.md and crew/fix/REPORTING_FIX.md document the historical referee and corrected reporting replay. Each includes links, pins or replay instructions for the separate private source ZIPs. Use crew/referee/check_referee.py as the companion module for crew/fix. These reviews do not authorize altering source records or running native candidates.

## Optional numerical proposals

The scripts use NumPy 2.3.5 and SciPy 1.17.0 for untrusted searches only. V22 is the extracted included parent and OUT is an empty new folder. A different solver, machine or build may generate different coefficients. Preserve any changes under a distinct name. Acceptance depends solely on exact verification of the new proposals. The main replay uses the shipped proposals and requires neither numerical package.

~~~bash
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
python3 -IB adaptive.py "$V22" "$OUT/adapt.gz" mixed old
python3 -IB contrast.py "$V22" "$OUT/contrast.gz" MAKE
python3 -IB propose.py "$V22" "$OUT/Lantern_v2_3_Static_QR.gz"
python3 -IB transfer.py "$V22" "$OUT" --make
~~~

The greedy method normalizes each candidate column in multiplicity-weighted coordinates, chooses a high-correlation residual column and refits by reorthogonalized QR. The paired fit additionally rescales the sum mode by the square root of the spectral-cap ratio clipped to [0.001,1]. That factor affects only proposal quality. The route itself uses a separate 1/100 integer ratio test. The equality case at the 10% limit belongs to PASS. MISS requires a strict separation. Any inconclusive case stays deferred.

## Continuity

The first scratch builds hit a missing covariance binding and a malformed weight invocation during proposal development. Those partial files are excluded from the evidence. Fixed QR, ordinary, mixed, paired and dual results are all retained, including mixed regressions. The routing threshold and the 320-term cap reflect exploration on the original synthetic data. A selected-column cap is not a bound on total work. The study includes up to 512 scalar signatures and matrix searches. Future evaluation should charge the whole route, including failures and the cost of replacement, at matched residency.
