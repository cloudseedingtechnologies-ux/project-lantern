# Lantern · Two tokens, one lost carry

**Receiver regression v1.0.0 · Codex Desktop in Codex Cloud · 27 December 2026**

The direct W142 Tier 1B helper and its separate 10% certification gate accept a vector whose relative error is **25%**. This happens on both the original 407 header and Astra's isolated divider experiment. This is a second mechanism, independent of doubling a divider remainder. Keep the path out of trusted certification. Real V72 remains **HOLD**. We did not run a production router, a real model, a GPU or a throughput benchmark.

## Minimal challenge

Use two tokens, 64 coordinates, unit scale, no omissions or representation error and both values equal to the first basis vector. Unspecified coordinates are zero. In the small driver the rows can be swapped.

    Q       = (256, 2^-56, ...)
    K_low   = (-256, 2^-64, ...)
    K_high  = (0, 0, ...)
    V_low   = V_high = (1, 0, ...)

All nonzero components are exactly representable normal BF16 values. The exact gap is 65536 − 2^-120. Evaluate the products exactly before addition. A shortcut that first rounds the dot to binary64 loses the perturbation. **Any normalized attention weights return the common value.** This oracle requires no exponential approximation. The helper returned (1.25,0,...) and reported a pre-output bound near 1.11 × 10⁻¹⁶. The gate said yes. A second driver used Q = (1,2^-60) and K_low = (−65536,2^-60) with the same result.

## Where the interval fails

In 407, follow the gap conversion, exponential endpoints, denominator sums and weight radii around lines 1090–1152. Let S = 2^112. An exact positive gap g in (65536−1/S,65536) passes the large-gap test. Then floor(gS) = 2^128−1, with nonzero discarded bits. The required ceiling is 2^128. In an unsigned 128-bit word, the increment produces zero.

The routine now uses exp(0) as the lower endpoint for the low-scoring token and the large-gap upper endpoint 1/S as the upper. The encoded pair [S,1] is inverted. Summing with [S,S] gives [2S,S+1]. Every divider input in this branch is small enough for the original remainder shift. The table below evaluates the Q112 expressions with the division call completing before its exactness flag is read.

| Weight | Purported lower | Purported upper | Integer midpoint | Reported radius |
|---|---:|---:|---:|---:|
| High score | S−1 | S/2 | 3S/4−1 | 0 |
| Low score | S−1 | 1 | S/2 | 0 |

**Compiler qualification.** Header 407 line 1140 reads the exactness flag in the other operand of the same addition that calls the divider. C++ does not require these two operands to be evaluated left to right. If the flag is read first, the high-score upper endpoint and midpoint in this derivation each increase by one Q112 unit. Both radius computations still give zero, and both orders yield the same rounded 1.25 result. Our logs capture delivered and proxy bits, not those internal weights. This clarifies the intermediate table in the standalone v1.0.0 note.

Both subtractions used for the radius are clipped to zero when the endpoints are reversed. The weights sum to 5/4 − 1/S. Rounding the common row weighted by this factor gives 1.25 times that row in all three tested return formats. The premise that the supplied error ceiling covers the proxy is false. This does not disprove the conditional triangle-inequality gate.

## Controls

The sweep takes the exact gap 65536 and both sides 65536 ± 2^-k for k = 106…182. It crosses two token orders, FP64/FP32/BF16 delivery and two constant rows, e₀ and (−3/4,1/2,0,…). Each implementation produced **840 wrong acceptances out of 1,860 fixed cases**. All were on the minus side with k = 113…182. The other 1,020 returned the common row and passed. Both compiler settings agreed byte for byte for each implementation. Repeated settings and variants are paired comparisons. These designed cases provide no estimate of prevalence.

Sweep columns are signed k, low-score row index, return mode 0/1/2, row shape 0/1, proxy x and y, delivered x and y, total pre-output upper bound, gate bit and driver wrong-acceptance bit. Positive k means the minus side. k = 0 denotes exact equality. Remaining coordinates must be zero. Decimal postprocessing is unnecessary. The Python checker converts hexadecimal doubles to exact fractions, checks every key and compares the two squared errors directly.

## Reproduce

The small package contains only the Desktop gap driver, reproduction script and checker, capture receipt, four raw sweep logs, and a local copy of this note. It omits private third-party headers. In the full receiver use the same paths from its root. Verify the ZIP against the detached SHA-256, extract into a new directory and inspect the source. Standard-library verification uses Python 3.12 or 3.13 on the saved transcripts.

    sha256sum --check --strict --quiet SHA256SUMS
    python3 -IBS native/check_gap.py evidence/gap

Optional independent capture needs the **original 412** W142 private archive from Astra's SOURCES.txt input B, the reviewed headers inside it, and a C++23 compiler supporting unsigned 128-bit arithmetic. Archive SHA-256 is 60be159d02dfb88452a66d75168122f9ac0f08f03270da12f44c38f38b47f5fd. The helper checks that digest, size and exact manifest before taking the three headers into fresh temporary storage. It compiles both experiments with g++ at -O0 and -O3 with contraction and fast math disabled. Only the temporary copy receives the isolated change. Use a new, absent path under an existing writable scratch directory.

    python3 -IBS native/reproduce.py "$W142" --gap --out "$SCRATCH/gap" --compare evidence/gap
    python3 -IBS native/check_gap.py "$SCRATCH/gap"

To see one case, place a copy of native/gap.cpp alongside fresh copies of the three verified headers, then run the following there. An exit code of zero indicates that the probe completed. Read the final two columns for the decision and the false acceptance.

    g++ -std=c++23 -O3 -ffp-contract=off -fno-fast-math gap.cpp -o gap
    ./gap

The measured environment was Codex Cloud Linux x86-64, g++ 14.2.0 and CPython 3.13.5 for this sweep. Independent rational postprocessing matched on CPython 3.12.14 and 3.13.5. No installation, server or network access is needed for replay with local inputs.

## What would change the decision

Carbon and Cobalt can use this as an acceptance test. Preserve the carry or decline safely before converting a gap into Q112, enforce ordered exponential and weight intervals, check denominator range and test containment of the actual error before trusting a certificate. A conservative decline is acceptable for a guarded implementation. A correct numerical result with an unsupported ceiling does not establish general soundness. These are review criteria. No production repair is included here.

