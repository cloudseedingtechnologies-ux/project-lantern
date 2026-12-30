# Independent audit of the 16 KiB exclusion

**Finding.** The [33,003-row proof](../state/README.md) survives this audit. Its stated integral exceeds $1.20099\cdot2^{131072}$. Independent discrete counting raises this factor to **1.334879**. A separate extension below gives **131,080 bits** at a different cut. All three cuts exclude a 16 KiB state even for the YES-label contract. The extra bits do not change the whole-byte lower bound of **16,385 bytes**.

These statements assume a single deterministic pass over arbitrary legal unit-count rows, at most $2^b$ states for $b$ bits including all side channels, no reread and a query revealed after the cut. YES is required for every nonzero target with best finite BF16 relative error at most $1/10-2^{-1059}$ and forbidden on infeasible inputs. The proof allows abstention elsewhere. It does not cover unconditional abstention, a known fixed tick, or a free history channel.

## What could have gone wrong

* **Word validity and mass.** Each eight-bit digit times a permitted power of two is exactly BF16. The five-bit final digit peaks at $31\cdot 2^{128}<U$. The original 18 freely encoded bits occupy positions $7,15,\dots,143$. Even when the constant plus the residue crosses a multiple of $M$, subtracting the fixed constant first recovers the ordinary row count and residue uniquely. The two freely chosen suffix exponents cover all 11 congruence classes without changing the numerator capacity.
* **Horizon.** A prefix with spare rows can split one ordinary row into $n$ pieces of the same value for any needed $n$. With $k=\lfloor\log_2 n\rfloor$, take $2^{k+1}-n$ pieces of mass $M/2^k$ and $2n-2^{k+1}$ pieces of mass $M/2^{k+1}$. This preserves both sums. Each pair receives exactly the same suffix rows in the same order. The two complete streams have 65,536 rows, independently of compression into runs.
* **Large differences.** Fix the suffix masses first. Their choice is independent of the values. The denominator $d=D_{\rm pref}(1)$ is now fixed. With $\Delta=N_{\rm pref}(1)-N_{\rm alt}(1)$, use $Z=\mathrm{round}(\Delta/d)$ and $p=dZ-\Delta$. The alternate is nonzero after replacing an all-zero $p$ by one unit. Every alternate magnitude is bounded by $(1/2)/(7/10)<10/11$. The preferred target at tick one differs from $Z$ by at most $24V/A+1/d<0.003$ in norm, including the replacement. Since $Z$ is integral, $\|Z\|\ge1$, and every coordinate is within less than one of an in-range mean, each $|Z_h|\le U$. Rounding the **integer vector** to BF16 gives relative error below 1% on the true preferred target. This argument requires no exact representation of arbitrary large integers as BF16.
* **Small differences.** The drift bound is $168U/A<0.003$. The alternate pivot stays positive in signed magnitude and below $10/11$. The remaining coordinates satisfy the latter bound as well. At positive ticks the sixth-order contact margin exceeds $2^{-1059}$.
* **Six nonnegative symbols.** The [second note](../state/NONNEGATIVE.md) is sound. In particular $31/(9\cdot34^2)<119/198^2$, and the two residual bounds $33/4+99/7<91/4$ and $33/4+33<91/2$ hold. The stronger bound here concerns compulsory *delivery* on feasible inputs. Both sides are feasible, so this example does not force distinct labels.

## Independent count and optional strengthening

Use the original notation $B=2^{277}$, $P=2^{160}$, $M=2^{144}$, $U=2^{133}$, $V=8U$, $A=2^{149}$ and $W=2B-P+1$. Compute the Eulerian numerator $E(x)$ of $\sum_{m\ge1}m^{64}x^m=E(x)/(1-x)^{65}$ by repeated $x\,d/dx$. Write $g_i=[x^i]E(x)^7$. The weighted count for seven positive row counts summing to at most $k$ is $F(k)=\sum_i g_i\binom{k-i+455}{455}$. For the original cut, use $W^{448}(F(32288)-F(16383))$ times the original mass multiplicity.

**Extension A, more mass choices per digit.** Partition the 144 low mass bits per slope into 21 blocks of width four followed by 12 of width five. For digit row $i=1,\ldots,33$ let its block of width $w$ start at bit $\ell$ and have integer value $s$. Put the least set bit of $s+1$ into this row by choosing mass $2^e$ with $e=\ell+\nu_2(s+1)$. Supply the remaining set bits by zero rows. Thus each slope has mass $mM+C+s_{\rm full}$ with $C=1+M+\sum_{\rm blocks}2^\ell$. Row 0 has mass 1 and row 34 has mass $M$. The inequalities $8i-125\le\ell\le e\le\ell+w\le\min(8i,144)$ ensure all shifted eight-bit digits remain exact and in range.

The extra-row generating polynomial per block is $p_w(z)=1+\sum_{k=1}^w\binom wk z^{k-1}$. The additional 1 accounts for $s+1=2^w$. Let $H$ be the sum of coefficients through degree 308 in $p_4^{147}p_5^{84}$. Replacing the original mass factor by $H$ and the ordinary cap by 32,369 gives the second row of the table.

**Extension B, separate prefix and suffix capacity.** Let $c_j\ge1$ be *minimal* so all 64 prefix coordinates at slope $j$ fall in $[-c_j B,c_jB-P]$. This uniquely determined shell contains at least $W^{64}(c_j^{64}-(c_j-1)^{64})$ choices. Indeed the side length is $c_jW+(c_j-1)(P-1)$ and its 64th power minus $(c_jW)^{64}$ is nondecreasing. The shell below $c_j=1$ is empty.

Use $16384\le\sum c_j\le k=31919$. Each prefix can choose $m_j\ge c_j$ ordinary rows with $\sum m_j\le p=32819$ by using zero values for the extra rows. Their masses distinguish these choices. Cancellation requires only $c_j$ ordinary rows in the selected bin. Distribute unused suffix rows to reach $k$. The denominator lower bound survives since $(16384+31919)M>0.7P$. The same two separation arguments therefore apply.

For $a=\sum c_j$, the ordinary prefix allocations number $\binom{p-a+7}7$. The weighted shell generating function is now $E(x)^7/(1-x)^{448}$. Thus a lower count is $H W^{448}(G(k,p)-G(16383,p))$, where

$$
 G(k,p)=\sum_i g_i\sum_{r=0}^7
 \binom{p-k+7}{7-r}\binom{k-i+448}{448+r}.
$$

Expand $\binom{p-a+7}7$ by Vandermonde using $p-k+7$ and $k-a$, then convolve $\binom{a-i+447}{447}$ with $\binom{k-a}r$ to obtain this formula. For $p=k$ it reduces to $F(k)$.

| Construction | Prefix | Suffix | Lower count divided by $2^{131072}$, truncated | Bits |
|---|---:|---:|---:|---:|
| Original, discrete count | 33,003 | 32,533 | 1.334879 | 131,073 |
| A | 32,922 | 32,614 | 4.047620 | 131,075 |
| A and B | 33,372 | 32,164 | 143.432503 | 131,080 |

## Replay

Run `python3 -IBS review/state_audit/checks.py` from the package root. The [receipt](receipt.json) matched under Python 3.12.14 and 3.13.5 on one Cloud CPU thread. The independent routines check 67,392 digit encodings, reconstruct 15 pairs of legal full streams and enclose their exponential targets directly with integer Taylor bounds. The six-symbol checks cover 5,320 exhaustive pairs and 48 higher-dimensional probes. No candidate, challenge scores or existing test code entered this audit. These are executable checks and mathematical arguments, without formal verification.
