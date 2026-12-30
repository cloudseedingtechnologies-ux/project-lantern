# Refill panel for the scalar cross-page study

**Open after the reader freeze.** This is a constructed internal transfer, designed with access to the earlier packet rules. It is suitable for testing a specific proposed repair. It cannot estimate the prevalence of these failures in use. All data are synthetic. No new reader implementation, fresh outcome or OS seed was available to the designer during construction.

The pinned input is the pair of files generate.py and data.json. The function cases(seed_bytes) takes exactly 32 supplied bytes and returns an iterator of (name, family, raw, queries). There are 80 streams with 2,048 rows each and four distinct requested ticks per stream. The 320 calls are related. Use every stream. Never count the pilot as a separate validation set. Decimal arithmetic and numerical searching appear only in the exploratory scripts. The generator uses integer transformations, physical range checks and deterministic permutations. Small modular biases in drawing indices are acceptable here. This is a finite challenge construction.

| Family | Streams | Purpose |
|---|---:|---|
| aligned | 16 | Eight opposite-feasibility pairs chosen for matching earlier marked fields |
| general4 | 8 | Four more pairs from the full capacity pool with the same transform |
| general3 | 8 | Four pairs with a different scaled orthogonal transform |
| rotated | 16 | Eight matched pairs with four nontrivial physical columns |
| direct | 16 | Same 16 grouped input templates as rotated, in the original coordinate system |
| ordinary | 16 | Eight order controls with 1, 3, 18, 31, 32, 33, 128 or 257 keys, including ties, zero and cancellation |

Each stream has both signs at magnitude one and both signs at one other magnitude. The critical tick is +1 before any key reflection. Key translation multiplies every mass and numerator by a common positive factor. Reflection exchanges the signs of the queries. Code applies signed coordinate permutations and reorders physical rows while preserving integer grouped coefficients. Each pair in the first three families shares the numerator and changes the mass. Each four-stream block in rotated/direct uses a fixed mass, two perturbations and two representations. Its order is rotated A, rotated B, direct A, direct B. A and B are shuffled within the block. Signed permutations and key transformations are paired. Participating rows were reconstructed from grouped sums by exact integer quotient and remainder. No original complete stream was intentionally included.

## Why the geometry matters

In least positive BF16 units, define the exact vector Y by multiplying the signed tick-weighted sums by 2^126 and dividing by the positive weight mass. The nearest integer vector is Z in this subnormal range. For the chosen small target the exact margin is

    M = ||Y||² - 100 ||Y-Z||².

The independent check bounds ||Y-e0||_1 below 1/8 in the original frame. Each transform H has entries in {-1,0,1} and H^T H = s I with s=2, 3 or 4. Signed permutations preserve this identity. In each transformed coordinate the distance from the transformed e0 is less than 1/8, so the nearest vector is exactly the transformed e0. Every margin scales by s and the 10% relative-error verdict is invariant. A strictly negative nearest margin proves impossibility. A nonnegative one admits a valid BF16 answer. The argument applies to the designated small target only. It does not claim nearest-word equivariance under arbitrary rotations or at other query ticks.

The H4 transform spreads a single large coordinate across all four lanes. For each aligned template the first record carries 30 ordinary nine-byte entries and 8 marked fields of 29 bytes after a seven-byte header. The fixed F226 marked fields at q=±1 agree between the two count profiles. Their magnitudes exceed the signed capacity of 28 bytes. Every ordinary mantissa exceeds one. There is no removable sign extension, no short ordinary field and only three unused bytes. Thus neither Trim32 nor Trim32S gains width. The Reserve extension requires a complete F330 mark and is unavailable. For these templates all 15,872 packet bytes agree between opposite ground truths under those specific prior layouts. A deterministic reader restricted to this packet, its common public table and the same query must withhold a conclusive result on both inputs to remain correct. This limit does not apply to a changed summary, independent side records, the raw stream or unlimited verification.

The H2 transform pairs columns as x±z and y±w. That leaves two distinct physical scales for a difficult tiny target. It tests whether a method that already worked on the input axes can retain its guarantee after a scaled orthogonal change. The comparison must distinguish proven impossibility from an inconclusive interval.

## Provenance and failed attempts

The source factors and two mass profiles follow the earlier private work in ../marked_probe and ../lens_audit. Height limits invalidate a naive dense transform of the old witnesses. attempts.log records those failures. Even taking x and y alone exceeded the common local row capacity at seven keys. A single shifted correction left at least two offending keys in the tested set. Several two-term corrections passed the amplitude check but that alone gave no margin guarantee. The selected y correction is

    -X^9 P40(X) - X^3 P42(X) + X^16 P40(X),

where Pj is the product of X^a−1 along the first j factors from data.json. Two smaller independent columns are shifts of P34, P35 or P36. This leaves 4,906 legal choices. For 719 of them the earlier marked floor calculation matched on both mass profiles under all required sign combinations. This alignment criterion is deliberate. General4 and general3 are sampled from the wider pool excluding the already selected recipes, so additional matches are possible.

The second construction starts with the first two signed sums of the earlier side control, stored in side.json. The previous search pattern in ../marked_probe/higher/search4.py suggested using finite products to tune the remaining signed sums. pilot.py, zsearch.py and wsearch.py implement a separate bounded exploration for the new capacity constraints. Candidate amplitudes were ranked by approximate residual size. Some search branches stalled far from the threshold. Both signs and unsuccessful branches remain in the logs and search tables. From these trials the fixed book retains two third-lane choices and 61 compatible fourth-lane choices, jointly selected for difficult signs before any OS draw. This is development reuse. The exact checks below establish the actual verdicts.

The original preflight.py was replaced before scoring so the broad pool excludes the recipes actually selected for aligned. generate.py is the only scored generator. The development pilot uses 32 zero bytes. It does not select a production seed.

## Exact verification

**all_choices.py** uses integer arithmetic and checks every one of the 4,906 mass choices, all 61 high-cancellation choices and all 719 aligned recipes. It recomputes the 23,008 signed high-field comparisons and 345,120 ordinary combinations for aligned across both key offsets. A common lane sign has no effect on ordinary field equality. Signed floor comparisons include both signs explicitly. The global minimum slack in the physical coefficient cap is zero, so one should preserve the inclusive ±128 endpoints. The source does not import a candidate reader.

**witness.py** reads either supplied raw streams or the independent development pilot. It verifies designated physical margins at both signs of magnitude one for 64 calibrated streams, checks opposite feasibility at the critical sign and reconstructs prior packets for the two H4 cohorts. It also checks that every ordinary pair has exactly the same grouped input. The remaining requests require the main project's numerical referee.

The exponential check uses the common denominator 512^152 times 152 factorial. At argument t/512 with |t|≤2,048 the first discarded absolute term in common-denominator units is |t|^153/(512 × 153). All subsequent ratios are at most 4/154, so twice that term bounds the tail. The exact interval is used to check Q250 and Q480 floors and to enclose physical coordinates at scale 2^480. The stored slack intervals are in units of 2^-400, rounded outward. These are finite integer checks without a formal proof assistant.

## Offline replay

Run on one available CPU using CPython 3.12 or 3.13 and the standard library from this directory. No network or installation is needed.

    python3 -IBS check.py
    python3 -IBS check.py --parents

The first command checks the local file manifest, the pilot and the finite template checks. The second also requires the neighboring original marked_probe and lens_audit directories and reproduces the fixed recipe file from development records. The search scripts write to previously unused names and are unnecessary for normal replay. These timings and logs come from the shared Codex Cloud Debian 13 CPU, niceness 19, affinity 0. The four diagnostic outputs were also compared under CPython 3.13.5. The primary interpreter was CPython 3.12.14.

After a locked external draw, replace PATH with its exported directory containing streams.json and streams.xz.

    python3 -IBS check.py --streams PATH
    python3 -IBS witness.py PATH

The second command emits the detailed raw-row receipt to standard output. Save it under a new name outside this sealed directory. Keep the pilot, scored draw and prior research separate. Real V72 stays on HOLD, archived 407 stays quarantined and #426 remains paused.
