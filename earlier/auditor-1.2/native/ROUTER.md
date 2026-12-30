# Lantern · Two wrong certificates on one page

**Router regressions v1.0.0 · Codex Desktop · Codex Cloud · 27 December 2026**

The archived W142 CPU simulator can return an incorrect certificate on both its fast path and its Tier 1B fallback. Disabling selective fallback leaves the fast-path failure in place. The isolated divider change fixes one family of wrong returns in this study. Both one-page failures persist. **Withhold A1 certification on affected paths. Keep real V72 on HOLD.**

These are in-memory examples for the 407 reference implementation in Carbon’s pinned 412 package. The drivers use its existing 397/402 sealer, progressive link and 407 router. No live wire, production engine, model, GPU, performance run or workstation was tested. Credit is always disabled. A conservative refusal is a valid outcome when the required bound cannot be established.

## The two shortest default calls in this packet

Run `native/defaults.cpp` without arguments in the verified header directory to see both. Each uses 132 tokens, four sink rows, one 128-row cold page, no tail rows, one head, dimension 64 and no trailer. The query is already scaled. Call `route_progressive_gate_v72(link,1,1,Q.data(),0.1)` with the default configuration. The contract in report 411 section 2, A1, uses exact real attention over stored data. Every input below is an exactly representable normal BF16 number or zero. All omitted coordinates are zero. Row numbers start at 0.

| Case | Exact first coordinate | Delivered FP64 | Reported pre-output ceiling | Status | Relative error |
|---|---:|---:|---:|---|---:|
| `constant_shift` | 1 | 1.25 | ≈ 1.11 × 10⁻¹⁶ | 2 · Tier 1B | 25% |
| `positive_tail` | ≈ 4.84905938147 × 10⁻³⁰⁶ | 0 | 0 | 0 · Fast | 100% |

Both report success. The other 63 delivered components are zero. The exact test uses 1/10. Passing the nearest binary64 value of 0.1 to the simulator leaves a margin orders of magnitude larger than the tolerance rounding error.

### One identical value per row

    Q              = (256, 2^-56, 2^26)
    K[0], K[1]     = (256, 0, 2^26)
    K[2], K[3]     = (0, 2^-64, 2^26)
    K[4..131]      = (0, 0, 2^26)
    V[0..131]      = (1, 0, 0)

Every normalized weighted average equals the first basis vector. Adding 2⁵² to all logits leaves exact softmax unchanged. In the captured runs the shift changes routing. With that coordinate zero, status 0 returns 1. With the shift, status 2 returns 1.25. Turning off selective fallback makes the latter decline. The 407 enumeration calls status 2 `kCertifiedKulischQ128Fallback`. The arithmetic on this path uses Q112.

Two score gaps are 65,536 − 2⁻¹²⁰. The ceiling in units of 2⁻¹¹² should be 2¹²⁸. At 407 lines 1090–1152, the gap is below the large-gap threshold, the increment overflows unsigned 128 bits and the endpoints become reversed. The radius calculation can conceal reversals. Perturbations zero and 2⁻¹¹² pass the same routing challenge correctly. This is independent of overflow while doubling a division remainder. The separate two-token sweep quantifies the helper-level boundary.

### A truly positive target and a truly zero proxy

    Q              = (1)
    K[0]           = (-712)
    V[0]           = (2^20)
    K,V[1..131]    = (0)

The target is `2^20 exp(-712) / (131 + exp(-712))`. Positivity alone refutes a returned zero at any relative tolerance below 100%. The rigorous lower endpoint also exceeds the smallest normal positive binary64 value. Rounded display of a very small target can mislead. The checker uses fractions throughout.

In 397 near lines 175–183, the exponential returns zero for x ≤ −709 or a reduced exponent below −1022. In 407 near line 876 the purported underflow allowance multiplies 2⁻¹⁰²² by 10⁻³⁰⁸, which itself rounds to zero in binary64. The subsequent upper endpoint and normalized radius stay zero on this case. The separate call to the public weight routine on the same inputs reports a zero center and zero radius for the nonzero term. A zero proxy and zero budget allow the zero shortcut to succeed. Changing only the selective fallback flag leaves this failure in place.

The 708.5 gap control declines. The 708.75 case already accepts zero incorrectly. These samples bracket a transition in the test family. They do not locate an exact universal threshold. The all-zero V control at gap 712 yields the right vector, with an invalid weight interval. Output accuracy, proxy containment and weight containment are distinct tests.

For tail gaps a between 0 and 768, `verify_defaults.py` brackets exp(−a/1024) with alternating Taylor sums through orders 35 and 36. The terms decrease because a/1024 ≤ 3/4. It rounds the endpoints outwards to a 2⁻¹⁵³⁶ grid and squares ten times, rounding outwards after each step. Then t ↦ t/(131+t) is increasing. For y in [l,u], a first coordinate z satisfies the 10% bound for every possible target if 9u ≤ 10z ≤ 11l. Values below 9l/10 or above 11u/10 fail. All other cases are unresolved. The zero target uses the same inequality and its relative error is undefined.

## Registration and paired controls

Each fixture crosses three return formats (FP64, FP32, BF16) with selective fallback enabled or disabled. The first of six calls for each one-page fixture uses the default arguments.

| Set and implementation | Calls | Wrong acceptances | Correct acceptances | Refusals |
|---|---:|---:|---:|---:|
| One-page set, original | 108 | 48 | 30 | 30 |
| One-page set, isolated change | 108 | 48 | 30 | 30 |
| Paired-value set, original | 72 | 21 | 24 | 27 |
| Paired-value set, isolated change | 72 | 18 | 27 | 27 |

Among the 18 actual default calls, nine were wrong, six correct and three refused. For all 108 calls, 42 wrong acceptances occurred on the fast path, 21 with selective fallback disabled. The other six occurred on Tier 1B. The four one-page transcripts match byte for byte. The paired-value set has three changed decisions. Repeated settings and deliberately chosen cases are dependent. Counts describe only this grid.

In `native/router.cpp` all V rows have the same first coordinate s. Some fixtures add M to the second coordinate of row 0 and −M to that of row 1. The first two keys are equal, so the two extra contributions cancel exactly. Responses must therefore approximate s times the first basis vector in every fixture. The cases below refer to the captured FP64 result with selective fallback enabled.

| Fixture | Length | Expected | Original | After isolated change |
|---|---:|---:|---:|---:|
| `near_one_page` | 132 | 2⁻⁴⁸ | 1.25 × 2⁻⁴⁸ | 1.25 × 2⁻⁴⁸ |
| `near_pair` | 544 | 1 | 1.25 | 1.25 |
| `divider_pair` | 32,804 | 1 | ≈ 0.0000112146851 | 1 |
| `sum_pair` | 65,537 | 1 | 65,537 | 65,537 |

The first case has every V component bounded by 1. The last uses a single nonzero score −2⁻¹²⁰. It tests the sum range independently of the original remainder-doubling example. Paired settings with M = 0 take the fast path correctly. The original 32,804 constant fixture from Astra directly calls the helper. Our paired version modifies the inputs to check reachability through the router. It does not show that Astra’s exact original fixture takes this route.

## What is verified

The capture retains queries, actual hot BF16 words, each distinct cold packet tuple, optional trailer, route counters, budget fields, full proxy and delivered binary64 vectors. The driver checks all repeated cold pages for equality before recording one copy. Each offline checker reconstructs the known K/V words, means and CRC values, and pins length-tagged expanded packet bytes against `native/wire.json`, including opaque routing metadata. A packet hash is an identity check. The mathematical answer follows from the synthetic source rows. The optional rebuild repeats the connection between the two.

Every wrong acceptance above also has an understated pre-output error ceiling. Among all accepted vectors here the reported output diagnostics cover the output change and the conditional gate inequality holds with the supplied pre-output ceiling. The problem lies in a premise that must itself be checked. All quoted cases concern the final delivered vector. The checker grants no certification or historical attestation, even for an accurate response.

## Reproduce offline

Verify the detached ZIP digest independently before unpacking. Inspect the code. From the extracted root, using CPython 3.12 or 3.13 and its standard library, run

    sha256sum --check --strict --quiet SHA256SUMS
    python3 -IBS native/verify_defaults.py evidence/defaults
    python3 -IBS native/verify_router.py evidence/routes

Both diagnostics should print FAIL for both variants. This is the expected numerical finding. Use `--strict` for exit code 3 on these findings. Append `--out /absent/path/report.json` with an existing parent outside this package for per-call details. A single new capture can be checked by replacing the directory with a grid transcript and adding `--sha256 "$INDEPENDENT_DIGEST"`. It must use the registered wire. A transcript cannot establish who ran the program.

Optional native reproduction requires the original private 412 ZIP named in Astra’s SOURCES.txt input B, SHA-256 `60be159d02dfb88452a66d75168122f9ac0f08f03270da12f44c38f38b47f5fd`. Headers are excluded. Review them before compiling. Set W142 to its absolute path and SCRATCH to an existing private directory. Use fresh output names.

    python3 -IBS native/route_capture.py "$W142" --defaults --out "$SCRATCH/one" --compare evidence/defaults
    python3 -IBS native/route_capture.py "$W142" --out "$SCRATCH/pairs" --compare evidence/routes

On Linux x86-64 in Codex Cloud, g++ 14.2.0 compiled the two source variants at -O0 and -O3 with C++23, fast math off and contraction disabled. Each pair agreed byte for byte. The helper checks the original ZIP, inventory and all ten member hashes, writes its three headers into fresh temporary storage and modifies only the temporary 407 copy for the isolated change. The included `reproduce.py` provides shared validation and the original and experimental divider snippets. Use `route_capture.py` for these two drivers.

For the two short examples alone, copy `native/defaults.cpp` next to the three verified 397/402/407 headers in fresh scratch. Run there

    g++ -std=c++23 -O3 -ffp-contract=off -fno-fast-math defaults.cpp -o defaults
    ./defaults

## Exit criteria for a future candidate

Retain both controls and wrong examples. Require either a correct delivered vector with supported bounds or a reasoned refusal. Independently verify all bounds used, including the weight tail when it vanishes in the output. Retest both configuration states, interval ordering, range at the Q112 carry and the wider sum boundary. Do not rely on a divider-only change, a successful helper flag or a single compiler setting. A fixed finite grid cannot establish universal soundness.
