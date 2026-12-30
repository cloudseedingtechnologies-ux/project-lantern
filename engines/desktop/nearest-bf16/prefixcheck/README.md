# What the archived eight BF16 words establish

Synthetic Lantern v2.4 expB only. The loss is relative Euclidean distance from the exact attention output. A strict win requires Desktop to beat **every** completion of the eight archived replacement words.

| Domain of remaining 56 coordinates | Desktop strictly wins | Better completion exists | Optimum ties Desktop | Some completion ties Desktop |
|---|---:|---:|---:|---:|
| Real | 48 | 2 | 0 | 2 |
| Finite BF16 | 49 | 1 | 0 | 0 |

The only exceptions have batch `two_cell`, family `paired`, and gain 16. Each entry below is the lower integer endpoint of an outward interval of width one for relative error times 10¹⁵.

| Receipt line | Rows, draw, T | Desktop | Best real completion | Best finite BF16 completion |
|---|---|---:|---:|---:|
| 1644 | 128, 4, 2 | 1239880509087 | 398834066607 | 1212563110818 |
| 1674 | 512, 1, 1 | 2003287082221 | 1424697288070 | 2220002439342 |

At 1644, putting the archive's prefix on the unchanged Desktop tail already gives [1235780355442, 1235780355443], strictly better than Desktop. These are hypothetical completions. The historical tail and the actual winner on 1644 remain unknown. Real V72 stays on HOLD.

## Proof

The program pins the input bytes and joins the v2.4 JSON, the v2.2 receipt keys and the Desktop CSV by line and full query identity. It uses only the v2.4 `new_bf16_hex` prefix and CSV `desktop_64` as outputs. No claimed errors or reconstructed tails enter. The pinned independent oracle regenerates the random inputs and verifies their fixture hashes. Archive contents are read as data only.

With score ticks tᵢ = 8 aᵢ·u + g bᵢ·r, the exact target is z = Σ mᵢ vᵢ exp(tᵢ/256) / (16 Σ mᵢ exp(tᵢ/256)). The first two rows of a two-cell query have mass 256 and all other masses are one. Subtracting the maximum tick preserves z. Taylor polynomials of degrees 127 and 128 give lower and upper bounds for exp(−x) at x ≥ 0 by the sign of the Lagrange remainder. Integer outward rounding uses scales 2²²⁴ for weights and S = 2²⁰⁰ for coordinates.

All target norm lower bounds are positive, so comparing relative errors reduces to comparing squared distances. For real tails choose z itself. For BF16 tails minimize every squared coordinate error separately. All 3,200 intervals lie strictly inside single BF16 rounding cells, checked against both neighbors and by rounding both endpoints. For two fixed coordinates x and y, their difference in squared error is (x−y)(x+y−2z). Evaluating its extrema at the interval endpoints bounds the signed gap directly. For a real tail subtract Desktop's tail loss. The stored gap is best completion loss minus Desktop loss in units of 2⁻⁴⁰⁰. Both real exceptions admit ties by moving one free coordinate away from its target by the square root of the surplus squared error.

### Why no BF16 tie is possible at 1644

For a tie, the excess squared error of any tail coordinate over its nearest value cannot exceed the total surplus over the finite optimum. Applying that bound to the whole finite grid forces 40 tail coordinates. Let F contain the 16 remaining indices, K the fixed indices, X and Y the proposed and Desktop vectors scaled by S, and Δ = X−Y. Equal losses imply

    Σᵢ mᵢ [8 (‖X‖²−‖Y‖²) − S Δ·vᵢ] exp(tᵢ/256) = 0.

Multiplication by a power of exp(1/256) gives an integer polynomial in this transcendental number. Its 256th power is e, so transcendence follows from Hermite's theorem. Every coefficient must vanish. Group by tick and sum the rows mᵢ [1, (vᵢⱼ)ⱼ∈F, Σⱼ∈K Δⱼ vᵢⱼ]. The resulting 46 × 18 matrix must annihilate a vector whose last entry is −S. The selected 18 × 18 minor has nonzero determinant modulo 3, also computed exactly by integer elimination. This rules out a tie. The free indices, selected ticks and determinant are in `results.json`.

## Replay and verification

Run in this folder with a path to the extracted Lantern-Desktop-Pair-Sums-v1.0.0 release. Use new output paths. Python 3.10 or newer and the standard library suffice.

```sh
umask 077
root=/path/to/Lantern-Desktop-Pair-Sums-v1.0.0
python3 -IBS prefixcheck.py "$root" --nearest-jsonl fresh.jsonl > fresh.json
cmp fresh.json results.json
cmp fresh.jsonl nearest50.jsonl
python3 -IBS verify.py "$root"
sha256sum -c SHA256SUMS
```

The local Linux execution used CPython 3.12.14 pinned to CPU 0. A repeat produced identical JSON. Controls cover changed words, exact ties, rank deficiency, subnormal values and ambiguous rounding. The second path uses the release oracle's dense Walsh products, inverse-series weight bounds and independent BF16 rounding. It agrees on all 3,200 reference coordinates and 200 relative-error intervals. Both methods share the input streams. The reference vectors in `nearest50.jsonl` are for scoring after submission only.
