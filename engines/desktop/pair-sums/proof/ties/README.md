# Why a rounding tie can change a spectral certificate

Consider a synthetic pair $V,-V$ with 64 independent integer coordinates uniform on $\{-16,\ldots,16\}$ for the first member. Approximate the pair by $Y,-Y$. Each decoded coordinate is one of $-15,-13,\ldots,15$. Use nearest level and clip at the endpoints. An internal even input is exactly halfway between two levels. Upper ties choose the higher level. Even ties choose the level whose zero-based code index is even.

For the first member the error $e=V-Y$ is zero at odd inputs and has magnitude one at even inputs, independent of the tie choice. The two laws have exactly the same sum of squared errors on every dataset. Yet the errors of a first member have means $-15/33$ and $+1/33$ respectively by counting the 33 inputs. The second pair member has the exact opposite error. Centering over the complete set of pairs therefore leaves its second moment unchanged.

By independence, the expectation of one 64-component outer product is

$$
(17/33-\mu^2)I+\mu^2\mathbf1\mathbf1^\top .
$$

Its largest eigenvalue is $17/33+63\mu^2$, respectively $4912/363$ and $208/363$. The ratio is $307/13$. This is an eigenvalue of an expectation. It makes no assertion about an expected largest eigenvalue, individual samples, shifted distributions or real-model performance.

The independent control also builds four finite tables of 256 pairs using seeds 71233–71236. With the same inputs and identical traces, the old-to-new largest eigenvalue ratio exceeded 11 on all four samples. The proof compares a lower Rayleigh quotient bound on the old unnormalized sum of outer products with an upper integer spectral bound on the new sum. The other half of the pair would multiply both matrices by the same factor of two.

Reproduce on a single CPU from the enclosing proof directory.

```sh
set -o pipefail
python3 -IBS ties/control.py | cmp - ties/receipt.json
```

CPython 3.12.14 and 3.13.5 produced the same receipt. This is a side-code rounding choice. It never changes the required BF16 nearest-even delivery convention.
