# Frozen synthetic challenge design

A generation block is the two-digit suffix of a stream name. The generator takes a seed string, uses a separate deterministic integer sequence per block and family tag, and emits all rows unconditionally. It neither imports a certifier nor selects for success. The release records the scoring seed separately. Two development seeds checked structure only. There are no embedded scores.

**Sample unit.** The twelve blocks 00–11 each supply eight streams and four queries per stream. That gives 96 ordered streams and 384 requests. The construction includes 72 underlying token multisets by design, assuming no accidental duplication. Query repeats and row permutations do not provide extra independent samples. Compare methods on the same requests. For sensitivity estimates retain or omit whole matched blocks together. This panel is designed to compare mechanisms. It cannot estimate production success rates.

Each stream has 16 pages of 128 ordered tokens. A token is the integer tuple `(k, v0, v1, v2, v3)` with all components in [−128,128]. Divide components by 128 to recover the actual scalar key and four signed values. Divide query tick q by four. Thus the exponent is qk/512. The shared grid in integer units is g(b) = 16(2b−m), b = 0,…,m. Even blocks use m = 6 and odd blocks m = 7. Every block's four queries cover absolute ticks 1, 4, 8 or 12, and 16. Absolute tick 12 replaces 8 only in blocks 04–07. Signs balance for every degree and magnitude. All eight streams in the same block see the same ordered queries.

| Family | Inputs and intended contrast |
|---|---|
| parity | The first value coordinate implements the v2.1 cancellation witness exactly. The within-page bin counts the one bits of the low m position bits. Multiply a fixed four-coordinate direction by the parity sign (−1)^(m−b) and the signed page amplitude. The first amplitude is 2 and the other fifteen are a permutation of seven positive and eight negative units. The residual sum is one. At q = 4 the first coordinate is tanh(1/8)^m / 32. |
| grid | Sample bins uniformly and draw four independent signed integer values with full range. The finite sample can cancel strongly. |
| jitter | Keep the grid stream's values and order. Move each key by ±1, ±2 or ±3 ticks. Its closest grid point stays fixed. |
| local | Use uniform bins, small per-coordinate biases and bounded signed noise. In a uniformly placed contiguous run of d pages, shift keys by 5–15 ticks with random signs. Here d = 1, 2, 3 for the three successive four-block groups. |
| scatter | Permute the local stream exactly. In destination page p, row t takes source page t mod 16 and row 8p + floor(t/16). Each destination page then contains exactly 8d perturbed tokens. |
| smooth | Use four 512-token regimes in random order. Noisy integer states with persistence 7/8 give short-range dependence. Values have linear, absolute-value and offset components. Keys may land between grid points. |
| shuffle | Apply a Fisher–Yates permutation to the smooth stream. |
| broad | Draw a clipped sum of three centered uniforms for each key. Values combine broad signed noise with weak linear and sign effects. |

**Paired invariants.** Within a block, local and scatter have exactly the same target for each query, as do smooth and shuffle. Different numbers of openings or abstentions on those pairs measure sensitivity to row locality. Grid and jitter share values with different true keys, so their targets may differ. The broad and smooth models are synthetic integer-grid proxies for irregular scalar scores. The only exact exponential-polynomial grid assumption is where the data actually obey it. No model capture, GPU measurement or claim about real attention rates follows.

Most quantities use inclusive discrete uniforms. The fixed code is the exact distribution specification. It reads the UTF-8 domain prefix and a big-endian eight-byte counter, splits SHA-256 outputs into unsigned little-endian 16-bit words and consumes them from last to first. Out-of-range tails are discarded before taking a remainder. The generator uses no floating point and no global random state.
