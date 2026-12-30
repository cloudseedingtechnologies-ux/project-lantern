# Independent review of the filtered centered proposal

**Result.** On validated inputs and verified images, [lazy.py](../../branch/lazy.py) returns the same BF16 words and nearestness guard as [fast_center.py](../../engineering/fast_center.py) in both modes. Passing the gate certifies YES with relative error below $1/18$, including when all 64 low indices change. A false guard still leaves true nearestness unproved. The earlier [quick review](../quick/README.md) remains separate.

This proof draft uses the [wide arithmetic](../wide/README.md) and [centered route](../centered/README.md). Source hashes appear in the [receipt](receipt.json). I examined the branch, the route, the weight and contraction kernels and the rounding logic. The polar and interval machinery outside those sources is covered by the cited review. I used no challenge records, scores, candidate executions or timing data.

## Why the words agree

Use $S=2^{192}$, $H=2^{4800}$, $B=2^{1600}$, $U=2^{133}$ minimum units per one, masses $d_j$ totaling $M$, bin numerators $v_j$ and the same reflection at negative ticks. Let $L=n/d$ be the low vector, $W=n'/d'$ the centered proxy and $Y=N/D$ the true vector. The quick proof gives $\|L-Y\|_\infty<2^{-40}$ and $\min(\|L\|_2,\|Y\|_2)>512/7$ on a passing gate.

Both implementations call the same high powers with the same centered tick route and use the same normalized triple contractions. At zero both proxies are exact. The optimized square combines symmetric digit products and carries each column in radix $2^{1200}$, giving the same floor as full multiplication. In the small route $t=|T|/2^{149}\le2^{-64}$, the order-72 Taylor tail costs less than one scaled tick since $73!\,2^{64\cdot73}>2H$. Including floors costs less than 145 ticks. On the other route the order-127 reduced series and 32 squares lose fewer than $3\cdot256\cdot2^{32}<2^{42}$ ticks by the wide proof. Thus power $j$ loses less than $j(11/4)^{j-1}(2^{42}+1)$ for $1\le j\le12$. This is below $2^{53}$ through power six and $2^{62}$ through twelve. Therefore
\[
 \|W-Y\|_\infty<2U\,2^{53}/H=2^{-4613},\qquad
 \|L-W\|_\infty<g=2^{-39}.
\]

The low divmod locates an even-tie nearest index $i$. Its nonnegative slacks to the adjacent midpoints are twice their distances times $d$. Shifting by 37 tests distance strictly below $2g$. At most one midpoint qualifies because their separation is at least one. At equality or beyond, both $W$ and $Y$ remain on the low side. If a midpoint qualifies, both vectors are within $3g<1/4$ of it. Only its two adjacent words can be nearest. Endpoints outside the allowed range cannot enter this test.

For adjacent sum $m$ the normalized signed triple represents $s=2n'_h-md'$ exactly. A nonzero slack has positive sign precisely when its top digit is nonnegative. Move to the neighbor when the sign points there, or on zero slack when $i$ is odd. This yields the even-tie nearest word for $W$. The centered reader gets the same word by the wide rounding proof. Its clipped preliminary high-limb ratio differs from $W_h$ by less than $(U+1)/B$. When the low test qualifies, this places that ratio within $1/4$ of the very same midpoint, so the centered side selection tests it too. Zero rows skipped by the centered reader are exactly zero in both.

With $r=\lceil\log_2 M\rceil$, the high weak test is $|s|\le G=2^{189+r}$. For negative slack with upper digits $(-1,B-1)$, the low digit XOR $B-1$ is $|s|-1$, explaining the strict comparison. Other negative triples lie outside this small interval. Replacing the high weights by true ones changes the slack by less than $5UM2^{53}<G$. Both implementations use the same even-index and seven exact identities $2v_{jh}=m d_j$ when weak. A weak test requires midpoint distance at most $G/(2d')<2^{-4611}$, so it cannot occur on any unexamined side. This proves equality of the guards as well as the words. The zero-tick guard is true.

## Positive margin after corrections

Let $Z_0$ denote nearest rounding at $L$ for analysis, and $Z$ the **final** words. Optimality at $W$ gives
\[
 \|L-Z\|_2\le\|L-Z_0\|_2+2\|L-W\|_2
 <\|L-Z_0\|_2+16g .
\]
For $q=\|n\|_2$, $p=\|n-dZ\|_2$, the quick spacing bound now yields
\[
 p/q<\sqrt{197}/256+16g\,(7/512)<11/200 .
\]
The residual is formed after updating the index and decoding it again. Thus the quick radius remains valid for these final words. Specifically $E=2^{151}M$, $E/q<\epsilon=7\cdot2^{-50}$, and the numerator and residual coordinate perturbations are below $E$ and $2E$. The true relative error is below $(11/200+16\epsilon)/(1-8\epsilon)<1/18$. The center divided by $q^2$ exceeds $279/400$ and the radius divided by $q^2$ is below $\epsilon(16+3200\cdot11/200+25664\epsilon)<2^{-39}$. The lower endpoint exceeds $(56/81)q^2$ at scale $S^2$.

The prior polar and interval proof also implies a centered YES. The true margin $F=\|N\|_2^2-100\|N-DZ\|_2^2$ exceeds $(56/81)D^2(512/7)^2>1$. With coefficient norm below $2^{601}$ the centered lower endpoint exceeds $HF-(2^{62}+2^{64})2^{601}>0$. The two records use different scales. A failed gate delegates immediately to the unchanged centered route.

## Execution and bounds

The default evaluates higher precision on demand. The first close midpoint initializes the high weights and denominator exactly once. Eager mode initializes them before the coordinate loop. In **both** modes each close coordinate uses one extra contraction, while other coordinates skip that work. Each mode emits one proposal with at most 64 divmods and no retry after a margin test. The fixed precision levels and worst-case bound coexist with data-dependent execution. Eager mode alone does not make every coordinate follow a fixed schedule.

Using the [logical convention](../wide/COST.md), each square costs 10 products and nine additions, each ordinary four-digit multiply 16 and 15. Both power kernels compute all 13 entries. The general kernel has 126 restoration steps, 33 squares and ten multiplies. The small kernel has 71 steps, one square and ten multiplies. A restoration step costs four products and five additions, followed after the loop by two of each for the constant.

| Logical work including the gate where applicable | Products | Additions |
|---|---:|---:|
| Filtered base through endpoints without high work | 816 | 1077 |
| Extra high powers, general / small | 996 / 456 | 1079 / 516 |
| Extra high denominator, once | 18 | 18 |
| Each high numerator, slack and up to seven identities | 28 | 23 |
| **Filtered maximum, general / small** | **3622 / 3082** | **3646 / 3083** |
| **Combined upper bound including the other route** | **4480** | **4517** |

The base drops 448 identity products from the quick ledger and charges one subtraction for $M-1$. Each high dot uses 18 products, 16 additions and two carries. Each slack adds three products, three subtractions and two carries. Doubling uses a logical shift. Even charging the literal doubling in the identity check as a product adds at most 448, and charging the resolution counter adds at most 64 additions. The centered small path saves six products and additions on its square, then spends six additions initializing the direct sum and at most one extra product computing the stride bit length. The general fallback also fits the prior upper bound. Gate and fallback together leave 678 products and five additions under the stated convention.

Separate work includes the gate comparisons, up to 128 low distance tests, 64 high sign, tie and weakness tests, 448 identity comparisons and parity and control checks. The fallback retains its own preliminary side and identity checks, up to 336 clamp and two vote comparisons. Comparisons, signs, indices, shifts, exponent handling and validation are separate from arithmetic counts. The width bounds from both reviews apply, including 2,551 magnitude bits for the gate and at most 1,905 for normalized high slacks.

A possible logical schedule keeps 39 high digits of 208 bytes, nine contracted digits of 240 bytes, twenty 320-byte temporary lanes and 1,024 control bytes. Reserve another 2,048 bytes for seven low weights, masses and current inputs at 32, 24 and 40 bytes each, four 128-byte sums and six 64-byte scalars. This totals 19,744 bytes, below the fallback's 22,896. With the 16,727-byte bank and 1,398 bytes of images and table, the combined allowance remains 41,021 logical bytes. This is a storage schedule, without a physical RAM claim.

## Independent checks

The [checker](check.py) exercises all 32,512 signed BF16 boundaries at eleven perturbations each and 3,381 signed slack cases. It reconstructs two synthetic examples using unbounded integer powers. In each example all 64 coordinates repeat the stated values in minimum units.

* At $T=2^{49}$ use bin 0 masses $2^{100},1$ at 1024 and bin 1 mass $2^{100}$ at 1032. The low tie at 1028 gives index 512. **All 64 change** to 513 and the lower margin stays positive.
* At $T=2^{144}$ use two exponent-zero tokens per bin at 1024 and 1032. Every coordinate is an immutable midpoint at 1028. All 64 resolve to index 512, testing both sides and all 448 identities on the general route.

From this directory run

~~~sh
sha256sum --check SHA256SUMS
python3 -IBS check.py | cmp - receipt.json
~~~

Local Linux runs on CPU 0 with Python 3.12.14 and 3.13.5 gave identical JSON. These are exact arithmetic checks and a mathematical review, without formal verification or empirical coverage claims.
