# Exact storage for scalar-key aggregates

There are K = 257 labelled keys. Each row contributes one key and four independent integer coordinates in [−128,128]. The row count n is known. A histogram stores the count and four signed sums at each key, discarding row order. A signed array discards the counts too.

| Rows | Complete histogram | All signed arrays | Signed arrays at the best fixed counts |
|---:|---:|---:|---:|
| 1,024 | 10,832 bits | 10,697 bits | 10,275 bits |
| 2,048 | 12,115 bits | 11,811 bits | 11,303 bits |

These are exact fixed-width minima. With N distinct objects, fewer than ⌈log₂ N⌉ bits cannot be injective. Enumerating the objects in a fixed order and storing the rank attains this width with unrestricted computation. The widths make no allowance for efficient indexing, updates, scratch memory, or byte alignment.

## Realizability and counting by marked positions

At a key of count c, each sum in [−128c,128c] is realizable. Use as many signed 128s as fit, then any nonzero signed remainder, then zeros. Do this independently for all four coordinates and align their c entries into rows. A vector s therefore needs a minimum of m(s) = ⌈maxᵢ |sᵢ| / 128⌉ rows. A signed array fits n rows exactly when the sum of these minima is at most n. Remaining rows can be zeros at any key.

Give each key an abstract list of c positions. A zero coordinate is absent. A nonzero coordinate sᵢ marks position r = ⌈|sᵢ|/128⌉ with a token consisting of its sign and |sᵢ| − 128(r−1), giving 256 choices. Multiple coordinates can mark the same position. This is a bijective description of the sums given c. The final marked position, or 0 for an empty list of marks, is m(s).

For j distinct marked positions in increasing order, assign each of four coordinates either 0 (absent) or one of 1,…,j. Require each positive label to occur. Weight each assignment by 256 raised to the number of present coordinates. Summing gives the five weights for j = 0,…,4.

    1     4362470400     60532981760     155021475840     103079215104

Let L[J] count weighted layouts totalling J marks over the K labelled keys. Start with L[0] = 1 and convolve with the five weights once per key. Two placement rules finish the count.

* **Complete histogram.** A key with j marks has j+1 gaps for unmarked positions, including a trailing gap. Distributing n−J positions across K+J gaps determines all counts and all marked positions. Thus H(n) = Σⱼ L[j] binom(n+K−1, n−j).
* **Signed array.** End each list at its final mark, so there are j gaps at that key. One global slack variable absorbs all unused rows. Distributing n−J across J+1 gaps gives S(n) = Σⱼ L[j] binom(n, j).

Both sums stop at min(n,4K). With counts fixed in advance, the number is ∏ₖ (256cₖ+1)⁴. Shifting one row from a larger count to a smaller one increases this product whenever their difference exceeds one. At n = 1,024 the optimum uses 253 counts of four and four counts of three. Varying the counts increases the signed-array width by 422 bits.

## Exact-zero certification after 1,024 rows

Fix any legal nonzero integer query q. Let x = exp(q/512). It is transcendental because algebraicity would imply algebraicity of x^512 = e^q and hence of e, contradicting the classical transcendence of e. A coordinate of the numerator is Σₖ sₖ x^k. Multiplication by x^128 turns it into an integer polynomial, so the coordinate vanishes exactly when every coefficient vanishes. The denominator is strictly positive.

Consider deterministic processing of 2,048 unrestricted rows. At the midpoint only the saved state may carry information about the first 1,024 rows. There are no rereads, external prefix-dependent bits, or other side channels. The final procedure must certify every exact zero and never certify a nonzero as zero. It may abstain on nonzeros.

Choose one prefix for each realizable signed array S. Append the same 1,024-row continuation to two prefixes S and T, formed by negating the values of the chosen prefix for S. The first total is zero. For T ≠ S, the second signed array T−S is nonzero, so its numerator is nonzero. Equal midpoint states would force identical decisions. Thus **at least 10,697 bits** are necessary. Ranking S suffices at this cut. Even at other cuts the same width suffices for abstract state transitions if the position is free and computation unrestricted. Before halfway the feasible arrays form a subset of those at halfway. After halfway, with r rows left, keep only arrays of minimum cost at most r, merging the others into a single impossible state. There are at most S(r)+1 ≤ S(1024) states because S increases strictly.

This argument also applies to a total relative-error guarantee below 100% that requires exact zero on zero targets, whenever such outputs exist. It does not establish feasibility of that guarantee in BF16. The histogram bound alone concerns lossless recovery of the full aggregates. Neither result rules out approximate summaries with abstention on zeros, probabilistic error, absolute tolerances, restricted inputs, or access to additional data. A bound on all retained information cannot be applied separately to one node of a tree with accessible descendants.

## Reproduction

On the local Linux worker, the offline standard-library calculation used one process pinned to CPU 3. From this directory run

```sh
umask 077
export TMPDIR="$PWD"
taskset -c 3 python3 -IBS count.py | cmp - counts.json
```

The JSON gives exact counts in hexadecimal. Widths use integer `(N−1).bit_length()`. For an independent arithmetic check, the script builds H by direct per-key convolution with (256c+1)⁴ using five rolling forward differences. To check S, constrain every key except the first to have no excess rows beyond its minimum. This picks one histogram per signed array. For j specified keys with excess, removing one row from each count without changing any sums gives exactly H(n−j) choices. Inclusion–exclusion gives S(n) = Σⱼ (−1)^j binom(K−1,j) H(n−j). Both full-size integer checks agree with marked positions. An exhaustive two-key, two-row check with four coordinates in [−1,1] also agrees, giving 7,811 histograms and 7,649 signed arrays.
