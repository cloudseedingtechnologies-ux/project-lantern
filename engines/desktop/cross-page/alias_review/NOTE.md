# Independent whole-packet alias check

**Confirmed.** Two distinct legal inputs produce the same 15,872-byte Band packet under the specified format and have opposite optimal BF16 feasibility at \(q=(1,0)\). The [verifier](verify.py) uses only the Python standard library and the two pinned raw input files. No producer code, saved packet or external verdict is loaded. Both transformed inputs and both packets are built in memory.

| Input | Approximate \(\eta-0.1\) | Nearest words | Feasibility |
|---|---:|---|---|
| lower | −1.381346804421159 × 10⁻³⁴ | (1, 1, 1, 1) | Possible |
| upper | +9.239228829854376 × 10⁻³⁴ | (1, 1, 1, 1) | Impossible |

Both full packets have SHA-256

```text
0721c7dff83bcd9dff192023360ea16b33dedd0de463a40833ed916ea2548738
```

The equality was checked by direct comparison and a count of unequal bytes. That count was zero. The transformed raw wires differ at 41 byte positions. [The receipt](independent.json) includes all source, transformed and packet digests.

## Reconstruction

The two 20,480-byte inputs each contain 2,048 seven-byte rows of six biased nine-bit integers followed by zero padding. Set every y to zero and give the first row with four zero values y equal to one. For both inputs this is zero-based row 268 at x equal to −124. All x and value ticks are preserved. At least two different x ticks occur on y equal to zero, proving noncollinearity.

For all 544 queries in increasing \((a,b)\) order, evaluate both Q234 axis floors per row, multiply exactly, sum the mass and four signed channels, then floor by \(2^{124}\). Group signed coefficients at each projected integer for the exact zero flags. A second calculation uses the exceptional row's count adjustment and the signed polynomial below. All centers match on each input. Across inputs 512 mass centers differ and all signed numerator vectors agree.

Both streams have 62 eligible queries, the 31 with \(a=-1\) and the 31 with \(a=1\). All receive 16-bit suffixes. The verifier re-decodes every top field, tier code and low field and checks every unused byte. The target query has ordinal 303, code 79 and suffix index 46. Its extra ten bytes occupy offsets 4092–4095 and 4600–4605 inclusive.

## Independent truth

Write \(z=e^{1/512}\). Each first-query channel has numerator \(4z^{-55}(z-1)^{13}\), checked coefficient by coefficient. Multiplying both sums by \(z^{128}\) gives positive expressions for direct interval evaluation. The verifier encloses \(z\) by a degree-96 rational series with a geometric remainder. It separately checks the result by summing all signed rows using degree-100 directed exponentials at 640 fractional bits. Both approaches enclose each coordinate strictly between one half and one in least-subnormal units, making four positive least subnormals the unique optimum. Both methods agree on the floor and ceiling of \((\eta-0.1)10^{120}\).

Any always-sound reader relying solely on this packet, the same fixed public information and this query must leave the pair unresolved. Reading more slots of the identical packet cannot distinguish the two. This conclusion concerns this exact encoding. It places no such restriction on readers with raw access, distinguishing side information or a changed encoding.

## Replay

[Standard](independent.json) and [optimized](independent_optimized.json) runs on local Linux x86-64 CPU 1 under Python 3.12.14 agreed outside runtime metadata. Each passed 27,059 checks. Both original wire hashes were checked before and after. From this directory run

```sh
umask 077
export TMPDIR="$PWD"
taskset -c 1 python3 -IBS verify.py
taskset -c 1 python3 -IBS -O verify.py
```

The archived first pass used one truth calculation and recorded the denominator exponent under `root_denominator`. The current receipt separately states the denominator and its exponent. A serialization retry during that change was corrected before both final runs.
