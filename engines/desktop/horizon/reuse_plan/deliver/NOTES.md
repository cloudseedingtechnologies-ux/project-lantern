# Reading the handoff

The calibrated intercept lives in the second dispatch file, dispatch100.json. To use it explicitly, pass B=54400 and optional=True to selector.prepare. The initial default of 65536 reproduces the first version. Both use exactly the eligibility conditions of Orbit v1. Re-evaluate prices and calibration separately if replacing Orbit.

## Attribution and limitations

The analytical early rejection proof is independent of the data. The intercept, activation threshold H ≥ 512 and probe length 384 are calibration choices made after examining historical costs. Shorter and longer first scans were also explored informally to estimate the cost of rejecting excess support. They were excluded from the final route selection. The only two full packet dispatch traces correspond to the two named intercepts.

At the calibrated point, 61 signed Split selections spend 12,932 credits above signed Split, 35 others spend 71,944, and two shorter ones spend 59,016. The 27 Orbit selections save between 64,526 and 1,706,963 credits apiece. An always-correct choice of cheaper reader still has overhead, so this policy improves aggregate cost but cannot provide a per-stream saving. A different order may eliminate many prefix witnesses. Every final raw input must still be checked by the selected reader.

collect.py relies on the pinned archived Orbit traces for numerical correctness. Rebuilding the original study requires its own complete manifest verification and CPU replay. This folder supplies a compact subset for routing comparisons with independently repeated sign correction costs. Python object sizes, interpreter tracing and output logs are outside the logical price.

## Testing scope

The collector, simple initial dispatch, both aggregate studies and control tests were run with CPython 3.12.14. The calibrated dispatch was rebuilt with CPython 3.13.5. The cross-check independently added all 61,499 chosen query prices and compared both dispatch ledgers under both versions. The arithmetic policy uses no randomness. Both interpreters ran in Codex Cloud on logical CPU 3 at nice priority 19. All test results refer to the same inputs.

## Permutation control for the selector

The routing rule is order independent but the probe cost depends on ordering. A small support-only unit test uses 256 fixed x positions, a single y, eight observations at each position and zero values. In cyclic order the first 384 rows show 256 pairs, while sorting by x shows only 48. Both select Split at H = 544, B = 54,400. The cyclic prefix incurs 12,932 credits and 3,072 bytes. Sorted order incurs 71,944 and 23,552. Those are selector costs only, with no additional scored reader calls.

    python3 -IBS order.py | cmp - order.json
