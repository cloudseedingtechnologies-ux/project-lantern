# Frozen Cobalt Wave 142 V71 · Cancellation probe

Use Linux x86-64, Python 3.10+ and a C++23 compiler named g++. From a writable scratch directory, pass the directory that holds the three frozen sources lantern_v71.cpp, lantern_v71_io.hpp and lantern_v71_core.hpp. The script checks embedded SHA-256 pins, copies only those sources into a fresh temporary directory, compiles the library and creates tiny synthetic stores there. It calls v71_timed_single_disk and v71_timed_single_dense using buffered pread. Timestamps are discarded.

    python3 -IBS check_cobalt.py /path/to/v71_suite > replay.csv
    cmp cobalt.csv replay.csv

## Exact reference

One 64-dimensional head, T = 544 tokens, four sink rows, four pages of 128 and a tail of 28. Every Q and K is zero, so every mathematical softmax weight is exactly 1/544. All 64 coordinates use the same V. For s = 1 or 2⁻⁶⁵, the first three rows are

- Cancellation order — s times (2⁶⁵, 544, −2⁶⁵).
- Control — s times (2⁶⁵, −2⁶⁵, 544).

All remaining rows are zero. The inputs are exactly BF16-representable. The exact output vector is s times the all-ones vector in either order. This is an exact rational oracle, independent of the floating-point dense implementation. The normalized case has maximum input magnitude 1.

## Observations

Python 3.12.16 and GCC 14.2.0. At relative tolerance 0.10 the production-style Lantern policy 0 and dense control both returned zero for every cancellation case across both scales, both dispatch choices and both logical K residency modes. Every control returned the exact vector. The 32 rows are deterministic variants of one construction. They do not estimate real-world failure rates.

The first unscaled weighted term is about 6.78 × 10¹⁶. Its binary64 spacing is 8, so adding 1 is lost. Cancellation then exposes the error. The normalized fixture reproduces the same failure without large input magnitudes. Lantern reports B_hi = 0, consistent with zero cold-page approximation error. In lantern_v71_core.hpp lines 1768–1771 this bypasses further checks. Both paths use accum_bf16_v_v71, called in lantern_v71_io.hpp at lines 919 and 1496.

This distinguishes agreement with a specific dense implementation from a guarantee on full real-valued attention. Include accumulation error in the latter contract even when B_hi = 0. An independently bounded fallback or explicit refusal is needed when that guarantee cannot be established. This probe measures numerical correctness only.
