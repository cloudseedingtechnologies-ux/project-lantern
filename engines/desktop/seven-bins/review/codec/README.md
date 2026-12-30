# Independent audit of the composition frame

**Result.** The supplied frame uses **16,445 bytes**, the minimum whole-byte capacity for a fixed-length encoding of the full integer envelope accepted by `expand`, with all counts and 256 statuses. That envelope needs exactly **131,553 bits**. The supplied layout uses at most 131,557 meaningful bits. Four bits can be saved with a different count header, without changing the byte total.

This is an offline serialization result. The envelope includes algebraically valid states that need not be reachable by any raw BF16 input. The lower bound here does not transfer to a reader allowed to identify different banks that have the same relevant answers.

## 1. Correctness and range

Write $M=2^{144}$, $U=2^{133}$, $N=65536$, $n$ for count, $D_j$ for masses and $a$ for one signed numerator. Then $0\le a+UD_j\le 2^{134}D_j$. Retaining the low 134 bits in original coordinate order takes 60,032 bits. Each high digit lies in $[0,D_j]$. Stable sorting followed by 64 differences and the final gap back to $D_j$ produces 65 nonnegative parts summing to $D_j$. Seven blocks concatenate to 455 parts with sum at most $nM$.

Let $s_i$ be successive partial sums and $h_i=s_i+i-1$. The $h_i$ are strictly increasing positions in $[0,nM+454]$. The zero-based colexicographic rank is $\sum_{i=1}^{455}\binom{h_i}{i}$. At iteration $i$ the code holds $i!$ times that partial rank. Therefore a complete rank lies below $\binom{nM+455}{455}$. The maximum occurs when all mass is in the first part. The boundary test reaches it with one full positive bin and six empty bins.

Unranking chooses the largest $h$ below the previous position with $\binom h i$ at most the residual. Pascal’s identity makes the next residual strictly smaller than $\binom h{i-1}$. Thus dividing the scaled remainder by $i$ is exact, and the reconstructed partial sums are nondecreasing. A zero residual leaves the minimal remaining positions, hence zero remaining partial sums.

The floating root only suggests a starting index. At each legal positive residual, $n_{\rm scaled}<(2^{160}+455)^i<2^{160i+1}$, so the binary exponent passed to `ldexp` is at most 160 for $i\ge2$. The leading fraction lies in $[1/2,1)$. Integer Newton updates stay positive. The neighboring falling-product formulas are exact. At the zero-product boundary $h=i-1$ the next product is $i!$. The algorithm accepts only an exact integer bracket or reverts to monotone bisection. It has variable work and uses arbitrary-width integers.

Each order is a Lehmer rank below $64!$. Combining seven ranks uses 2,072 bits. Reversing the radices restores the indices. The tie check enforces increasing original indices within every equal-digit run. Final validation excludes a high digit equal to its mass with nonzero low bits. The two current count ranges are disjoint and have inclusive widths 64,513 and 1,024. Adding the count/status headers gives 131,552 and 131,557 bits at their respective maxima.

## 2. Why one fewer byte is impossible

For each count $n\ge1$, integrate over $x_j\ge0$ with $n\le\sum x_j\le nM-7$. Set $D_j=\lfloor x_j\rfloor+1$. Then $n\le\sum D_j\le nM$. Each inverse cell has volume at most one. The number of signed numerator vectors for that tuple is $\prod_j(2UD_j+1)^{64}$, at least $(2U)^{448}\prod_j x_j^{64}$ throughout the cell. Integration gives a lower bound on the number of distinct envelope states.

The simplex integral of $\prod x_j^{64}$ up to radius $b$ is $(64!)^7 b^{455}/455!$. Sum the shells over counts, using the increasing integral from 1 to $N$ for the outer term and $N^{456}$ as an upper bound on the inner sum. Including all statuses gives at least

$$
 \frac{256(2U)^{448}(64!)^7}{456!\, M}
 \left[(NM-7)^{456}-(M-7)^{456}-456MN^{456}\right]
 >1.226581\cdot2^{131552}.
$$

Since $131552=8\cdot16444$, this rules out the smaller fixed-length frame even with an entirely different encoding.

## 3. Matching the exact bit bound

For an optional count header, assign codes in descending count order, emitting the code most significant bit first. Use 7 bits for the top 20 counts, 8 through 19 bits for successive groups of 100 counts, then 20 bits for counts 64,316 through zero. Use consecutive codes starting at zero for the first group. Whenever the length increases, double the next unused code. The resulting prefix intervals occupy 1,047,157 of 1,048,576 depth-20 leaves with no overlap.

For each of these 14 classes with code length $h$ and highest count $n_h$, exact integer evaluation gives

$$
 h+8+60032+2072+\left\lceil\log_2\binom{n_h M+455}{455}\right\rceil=131553.
$$

Monotonicity covers every lower count in the class. Use the same payload and zero-fill the remaining rank field. This establishes a matching constructive upper bound. The independent test exhausts all 65,537 count codes. It leaves the existing binary format untouched. The four-bit saving matters only where bit-level concatenation is useful.

## 4. Cost and tests

The maximum composition rank needs 69,434 bits, and the factorial-scaled residual can use 72,801 bits. A frame-wide integer can occupy 131,557 meaningful bits. The implementation also stores 455 parts, coordinates, permutation work lists and large temporary products. These sizes exceed a 2,560-bit arithmetic lane.

Peak traced Python allocations for the same dense envelope example, with input created before tracing and returned output included, were as follows.

| Layout | Frame B | Pack peak B | Unpack peak B |
|---|---:|---:|---:|
| Shift | 16,505 | 35,668 | 42,032 |
| Mixed | 16,457 | 35,432 | 41,832 |
| Composition | 16,445 | 128,908 | 135,720 |

[Allocation samples](memory.json) use CPython 3.12.14 on one Cloud CPU thread after warmup. They do not measure total process memory or bound a worst case. Composition saves only 12 bytes per frame over Mixed. Keep it outside the online reader unless its cost is separately justified.

I reviewed the supplied `frame_test.py` reference formulas and controls without invoking its separate query dependencies. The [independent checks](check.py) directly exercised the pinned codec and its validation helper. Nine frames matched a separate binomial and permutation calculation, including both sides of the count switch, descending permutations, stable ties and extrema. All 2,742 digit checks and 10 malformed-frame controls passed. A changed status bit in an otherwise valid frame survives decoding, so external integrity checks remain necessary.

From the package root run `python3 -IBS review/codec/check.py`. The [receipt](receipt.json) matched under Python 3.12.14 and 3.13.5. Run `python3 -IBS review/codec/memory.py` separately for variable allocation samples.
