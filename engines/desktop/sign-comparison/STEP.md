# A one-line control

After inspecting the 22 missed deliveries, we noticed that one more term in the uncentered direct sum would also decide each one. This deliberately selected test is retrospective. We verified the complete [one_more.py](one_more.py) reader. The previous [expanded reader](../Lantern-Desktop-Seven-Bins-v1.0.0/post/expanded.py) is preserved. The only change in the computation is

~~~diff
- length=80 if ell<=20 else 64 if ell<=25 else 48 if ell<=34 else 40
+ length=80 if ell<=20 else 64 if ell<=25 else 48 if ell<=34 else 41 if ell<=40 else 40
~~~

## Why the change preserves a strict sign

Use the notation of [MATH.md](MATH.md). Only $35\le\ell\le40$ changes, so $41\ell\le1640$ and the previous clipping and width arguments still apply. Let $S_m$ be the unscaled direct Taylor sum, $u=2^{\ell-k}$ and $J_m=\Phi u^{m+1}/(2^{\lfloor\log_2m\rfloor}m!)$. Because $12t\le12\cdot2^{-64}$ and the next binary upper bound multiplies this by at most two, $u\le2^{-59}$. More precisely $a\le2^{k-64}$ implies $12a<2^{k-60}$ and $\ell\le k-60$, so $u\le2^{-60}$.

At degrees 40 and 41 the binary factor in the denominator is 32. For $\Phi>0$,
\[
 |S_{41}-S_{40}|+J_{41}
 \le J_{40}\frac{32+u}{41}<J_{40}.
\]
This follows by bounding the added term with $\Phi u^{41}/41!$. The old strict sign survives even if the new term points in the opposite direction. Clipping preserves the signs at both orders. If the polynomial is identically zero the reader uses its existing exact path. The original independent accuracy and exclusion tests still apply, with the same proposal. This argument is conditional on the base hypotheses and is a draft for review.

Each affected query spends 13 more products, 12 more additions and two extra clamp comparisons. The worst case is still the earlier degree-80 path. A controller must charge the branch test. No measured timing advantage is claimed for this variant.

## What happened

* E, 768 requests. The modified reader returned 600 YES and 168 NO. It changed seven inconclusive Taylor votes to positive votes. All seven requests already had a valid decision through another proof. Among the 59 eligible requests, nine were zero-polynomial identities.
* Positive edge grid, 168 requests. The one-line change converted 70 inconclusive Taylor votes to positives. It produced 22 additional deliveries with zero losses. The other 48 already had another successful test. All 168 reflected controls agreed. The absolute moment resolved 16 additional **votes** at the largest bit length, with no extra deliveries.
* The initial [comparison harness](earlier/step_rejected_identity.py) called a strict nonidentity diagnostic on a zero polynomial and stopped. The [corrected harness](step.py) checks the all-zero tuple and the exact positive outcome directly. The reader stayed unchanged. Both Python runtimes reproduced the same [record](step.json).

This control is a small integration candidate. Compare it directly with the absolute moment, the centered policy and an adaptive oracle on a held-out set with both feasible and infeasible requests. The targeted positive grid cannot assess false exclusion risk across a general distribution.
