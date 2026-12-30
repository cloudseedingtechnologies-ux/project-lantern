# Exact zero directions for two key coordinates

This independent calculation uses the synthetic integer model and 2,048 rows. The checker reads only caller-provided rows. No new study panel, generator or other implementation was used. These are mathematical arguments and reproducible Python tests. There is no Lean verification.

```python
from plane_review.sieve import zero_flags
flags = zero_flags(rows)  # rows of (x,y,v0,v1,v2,v3)
```

## Exact criterion

Sum the four integer values at each equal key into S(x,y). For nonzero q let d=(a,b) be its primitive direction with a positive, or b positive on the vertical axis. Then q=kd for a nonzero signed integer k. There are 544 signed queries and 160 directions with |a|+|b|≤16. Group S by t=ax+by into vectors C(t).

The denominator is positive. The true vector is zero exactly when every C(t) is zero. Indeed each numerator is the Laurent polynomial ∑ C(t) z^t at z=exp(k/512). This number is transcendental because z^512=e^k and e is transcendental. Multiplying by a suitable monomial removes negative exponents. A nonzero integer polynomial cannot vanish there. Thus the same flag covers both signs and every allowed multiple. At zero the inclusive relative gate accepts only zero. For a nonzero target the zero vector always fails.

## Moment filter and exact fallback

For r=0 through 16 form the four-coordinate homogeneous polynomial

    H_r(A,B) = ∑ S(x,y)(Ax+By)^r
             = ∑ᵢ binom(r,i) A^i B^(r−i) ∑ S(x,y)x^i y^(r−i).

Every true flag makes H_r(a,b)=∑ C(t)t^r zero. A nonzero constant rules out all flags. For the first nonzero vector form of positive degree r, one nonzero component bounds the number of candidate rays by r. In the chart A=1 the polynomial has at most its degree in B many distinct roots. If A=0 is also a root, the B^r term vanishes, reducing that degree by at least one. Test every surviving ray by exact fiber sums.

This test is necessary. For F=X−1+(Y−1)², H₁=A vanishes on (0,1), yet F(1,Y)≠0. If every grouped vector is zero return all directions. If all 17 forms vanish on a nonempty map, test all directions. Products of 17 factors X^b Y^(−a)−1 have zero moments through order 16. Substitution X=exp(Au), Y=exp(Bu) gives order at least 17 at u=0. A projection annihilates the product exactly when it annihilates one factor. The controls realize 0, 1 and 17 true flags in this fallback, and 16 distinct flags at degree 16. Translation and splitting coefficients into bounded rows preserve the criterion.

**Global upper bound.** A nonempty grouped map has at most 71 flags. Pick a nonzero coordinate Laurent polynomial F. For each flag d, X^b Y^(−a)−1 divides F. Choose u,v with au+bv=1. The unimodular change of monomials R=X^uY^v, T=X^bY^(−a) turns the projection into R↦z, T↦1. Its kernel (T−1) is prime because the quotient is a domain. Distinct normalized directions give distinct primes. Their product divides F. Exponent widths in each variable add under multiplication, since the leading and trailing coefficients cannot cancel in a domain. Hence ∑|a|≤256 and ∑|b|≤256. The cheapest 71 directions cost 511 in total ℓ₁ norm, while 72 cost 522. This bound need not be attained.

## Exact state count with a fixed query

A deterministic machine must recognize every zero and never call any other stream zero. Assume a single forward pass, no other input-dependent state or reread, a free position clock and unrestricted fixed transition logic. This counts persistent information only.

For A=|a|, B=|b| there are N=257(A+B)−AB projected ticks. Each fiber is a contiguous path of primitive lattice steps (b,−a). Count paths by subtracting (257−B)(257−A) edges from 257² vertices. Signs and multiples do not alter N.

A four-vector s at one projected tick requires exactly c=ceil(‖s‖∞/128) rows. Split each component independently across those rows. Thus W₀=1 and W_c=(256c+1)^4−(256(c−1)+1)^4 for c≥1 count vectors at exact cost c. The number of profiles reachable in h rows, with zero padding, is

    C_h = [z^h] G(z)^N / (1−z),   G(z)=∑ W_c z^c.

At h=1,024 every two different profiles are distinguishable by appending a realization of the negative of one. The other concatenation has a nonzero coefficient and hence a nonzero output. At an earlier cut no more than C₁₀₂₄ profiles are reachable. At a later cut with r rows remaining, collapse every profile costing more than r to a single dead state. One more row can lower the cost by at most one. The live and dead states total at most C_r+1≤C₁₀₂₄ by strict growth. Therefore ceil(log₂ C₁₀₂₄) is tight for the stated finite-state model. This does not provide a bounded-size transition table or a cheap rank-update algorithm.

| Direction | Ticks | Bits | Bytes | 512-byte records |
|---|---:|---:|---:|---:|
| (1,0) | 257 | 10,697 | 1,338 | 3 |
| (1,1) | 513 | 19,013 | 2,377 | 5 |
| (3,1) | 1,025 | 32,802 | 4,101 | 9 |
| (15,1) | 4,097 | 36,109 | 4,514 | 9 |
| All directions after sealing | 66,049 keys | 40,407 | 5,051 | 10 |

For the last row replace projected ticks with physical keys. A nonzero bivariate difference cannot vanish in all 160 directions by the global bound. So distinct physical profiles are distinguishable by some continuation and query. This result concerns the one-pass state during construction. A completed zero index itself fits in 160 bits. None of these lower bounds excludes a 15-record solution or applies to a method allowed to abstain on exact zeros.

`states.py` computes all 41 projection sizes. Because G=P/(1−z)^4 with P of degree four, logarithmic differentiation gives a five-term coefficient recurrence for C. A second extraction expands P^N then convolves with coefficients of (1−z)^(−4N−1). Direct shell convolution checks small instances. Bit counts use (C−1).bit_length() with exact integers.

## Practical limits and serial timing

With one query known in advance, a direct projected histogram uses at most 4,097 × 4 signed 20-bit sums, or 40,970 bytes. Each sum has magnitude ≤262,144. A simpler 32-bit-per-component layout costs 65,552 bytes before buffers. The comparison illustrates the distinction between a practical representation and an information bound.

For an unknown query a possible implementation stores at most 2,048 distinct keys in a sorted array of 16-byte entries (two signed 16-bit keys, four signed 24-bit sums). It can insert in place without reading raw rows again. A single signed 32-bit projected column reused over coordinates costs 16,388 bytes. One homogeneous degree needs at most 17 × 4 × 32 bytes of coefficients. For degree r, absolute directional sums are bounded by 2^18 · (128·16)^r ≤2^194, so signed 256-bit slots suffice. Including 1,536 bytes for the current page, 512 for output and 4,096 for fixed control and temporaries gives 57,476 logical bytes. This is a layout estimate for an alternative implementation. The Python reference uses host dictionaries and unbounded integers, and no physical memory bound was measured.

The reference evaluates up to 153 mixed moments per nonzero grouped key, then checks at most r directions on an early stop or 160 after the fallback. The direct baseline packs coordinates into one scalar with powers of 2^20. Each component of every projected sum has magnitude below this base, so scalar zero is equivalent to componentwise zero by reduction and induction. Separate uncompressed checks project all raw rows. The 16 public fixtures and six invalid inputs passed.

Median process CPU milliseconds from nine trials in rotating order, one Linux worker on CPU 2, CPython 3.12.14. Times include validation, grouping and every rejected direction. The cheaper variants stop after a nonzero total or first degree and project all remaining candidates. The timing file also retains wall times. Shared-host variability and these deliberate examples preclude a general speedup claim.

| Fixture | Direct | Direct + sum | Degree 1 | Through degree 16 |
|---|---:|---:|---:|---:|
| 2,048 keys, nonzero total | 66.26 | 2.37 | 2.11 | 2.77 |
| 2,048 keys, one slope | 112.30 | 90.04 | 9.14 | 6.78 |
| 316 keys, 16 slopes | 13.02 | 14.86 | 12.42 | 25.48 |
| 394 keys, 17 slopes | 21.15 | 17.83 | 16.66 | 52.92 |

## Replay

From the project directory, use a single CPU. The first two comparisons are deterministic. Timing is separate. The five-trial pilot preceded the added first-degree baseline.

```sh
umask 077
export TMPDIR="$PWD/plane_review"
python3 -IBS plane_review/controls.py > "$TMPDIR/controls.replay"
cmp plane_review/controls.json "$TMPDIR/controls.replay"
python3 -IBS plane_review/states.py > "$TMPDIR/states.replay"
cmp plane_review/states.json "$TMPDIR/states.replay"
python3 -IBS plane_review/controls.py --time > "$TMPDIR/timing.replay"
```
