# Independent systems and arithmetic review

Real V72 remains **HOLD**. External observer custody is missing. No GPU or native runs, model reruns, archive code imports or source changes. This review is separate from the v2.11 trial.

## Replay

Python 3.10 or later, standard library only. From this directory run the following commands. The first command is self-contained. The other two use an input directory holding the two original ZIPs named in `results.json`, the T4 ZIP's adjacent .sha256 file, and the detached T4 summary JSON with its original filename.

```bash
python3 -I -B check.py
python3 -I -B check.py /path/to/crew | cmp - results.json
python3 -I -B -O check.py /path/to/crew | cmp - results.json
```

The archived results come from the full run. Both interpreter modes produced identical bytes. The script checks the ZIP pins, all 20 T4 payloads, all five Carbon payloads and the T4 sidecar and detached summary. Hashes establish content identity. Hardware attribution and timing provenance remain the submitters' responsibility.

## Cobalt, V72.6 on Tesla T4

The mission title and filenames use 7B. The model field and all 20 layer filenames establish the recorded workload as **Qwen2.5-3B-Instruct**, on Tesla T4 sm_75. No 7B or 64K run appears. There are five layers (0, 8, 17, 26, 35) at each length, 16 query heads and two KV heads per layer. B=16 for the main arithmetic benchmark. All 320 JSONL rows have 128 nominal and 128 delivered components. Their 40,960 binary64 pairs match direct nearest-even BF16 rounding exactly, with a single tie at T=4,100, layer 17, head 3, coordinate 94. This comparison uses the logged nominal values. The ZIP omits the dense oracle and model inputs.

| T | S0 / S1 / T1.5 | Dense ms | Lantern ms | Ratio | Layers faster | Seal ms | Reuse threshold |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 4,100 | 17 / 62 / 1 | 2.277 | 2.637 | 0.863 | 0/5 | 8,035.864 | None |
| 8,196 | 16 / 63 / 1 | 4.316 | 3.825 | 1.128 | 3/5 | 16,362.72 | 33,331 |
| 16,388 | 11 / 66 / 3 | 9.120 | 5.994 | 1.521 | 5/5 | 37,922.92 | 12,133 |
| 32,772 | 10 / 65 / 5 | 18.312 | 11.052 | 1.657 | 5/5 | 66,207.5 | 9,119 |

Timings are five-layer means of per-file p50 GPU times. Ratio is the sum of dense p50 times divided by the sum of Lantern p50 times. The first observed aggregate win occurs at 8,196. The crossover is unsampled between the two shortest lengths. No result here times a complete decoder or the v2.11 arithmetic.

Reuse is an estimate from the displayed raw measurements, in **equivalent B=16 benchmark calls**, with a single unchanged seal per layer. For total seal cost S and summed per-call times D and L, the first strictly cheaper count is floor(S/(D−L))+1 when D>L. No incremental rebuilds, extra transfers, overlap or changing fallback mix are assumed. At 32,772 a 1,000-call workload could afford less than 7,260.448 ms of seal time per layer, requiring over 9.1189× the measured sealing throughput. A faster sealer remains untested in these files. Measure the full seal, append/update costs, distinct-query reuse and the latency distribution before deployment.

The 54 S0, 256 S1 and 10 successful T1.5 heads reconcile. The receipt reports zero refusals, T2 routes or sound violations and a maximum true relative error of 0.0581885, at T=16,388 layer 17. All logged budgets satisfy K_hi ≤ rhs_lo, subject to print precision. Before rescue, little-endian active mask unions imply 1,102 of 4,760 cold KV pages skipped. All ten T1.5 rescues retain their earlier masks but count full cold scans. Charging those scans gives 26,943/38,080 head-page skips and 915/4,800 exactly untouched KV pages on the receipt's common denominator, or **19.0625%**. These fractions have different denominators and cannot substitute for measured memory traffic.

Two separate FP64 comparisons have matching per-run digest strings across modes, even though the rollup digest fields are null. Matching digests support agreement without establishing component equality. T=32,772 L17 at B=8 routes three heads to T2 and shows 446.743 ms Taylor versus 443.435 ms v26, or 1.00746×. The B=4 scaled-query stress case routes one and shows 227.822 versus 226.245 ms, or 1.00697×. The v26 times are 48.26× and 48.90× their own dense baselines. No paired-trial uncertainty is available. Nine compiler records show no spills. Three sanitizer logs cover G1, whose two variants show the same digest, 51 BF16 checks and **zero FP64 calls**. Multi-device parity needs separate receipts.

The affine experiment has aggregate fields only. With the next-step +1 RoPE change, 3/30 are within 10% relative error, the median is 45.435%, and 0/30 satisfy either the indicated range or K4 certificate. The 710 sampled cold pages give no local-center max |t| ≤ 1 and a median of 5.2023. Retain a domain guard with fallback. These observations do not rule out other fits.

## Carbon, Wave 142.1r5

The record totals 8,980 requests with 6,412 feasibility certificates, 2,566 infeasibility certificates and two holds. The unseen contact panel reports 48 of each certificate. These are receipt sums. No original transcript, parent replay or compiler result was regenerated. Carbon's v2.9 certifier has a different contract from Lantern v2.11. A feasible vector alone does not certify all of its nearest-even coordinates.

The useful algebra is to verify an identity f=c·g·h² with exact integer coefficients, c nonzero and h a nonzero polynomial. For a nonzero rational tick, X=exp(|T|/2^149) is transcendental, so h(X)²>0 and the sign reduces to sign(c)·sign(g(X)). At T=0 evaluate at 1 directly. Handle the zero polynomial separately. Even-order interior contacts disappear, including an irreducible cubic to the fourth power. A seventh-order contact keeps one crossing factor and can still require a tight interval. For v2.11 retain full nearest-word checks and require a strict negative margin for NO. Keep unrestricted factor discovery offline. Any online identity check must charge coefficient storage, products, additions, width and the cost of obtaining the factors.

### A seven-token width counterexample

At tick T=1 place one token in each bin, with coordinate 0 equal in order to 1, 3/4, u, 2u, 3u, 4u, 5u where u=2^-133. All other coordinates vanish. The proposal is z=1/4. Indeed 1 ≤ exp(j/2^149) ≤ 2^149/(2^149−6) for j=0…6, and even perturbing those weights by 2^-900 keeps the weighted average strictly between the two BF16 midpoints. The 963-bit positive Taylor recurrence also stays in [1, exp(j/2^149)] after scaling, since it retains the unit constant and rounds positive terms, squares and products down. In u units take f=N²−100(N−zD)² with N the ascending polynomial of those values, D=1+X+…+X⁶ and z in the same units.

The independent integer trace applies the recurrence in the supplied header's primitive pseudo-remainder routine. Normalize the polynomial and derivative to positive-leading primitive form. At each cancellation with leading terms a and b, divide both by gcd(a,b), cross-multiply and subtract the aligned polynomials, then remove content immediately. The sixth cancellation reaches 2,682 bits. Products peak at **11,472 bits**, unreduced differences at 11,467 bits, and primitive coefficients after individual cancellations at 7,557 bits. A completed degree-one remainder alone reaches 3,916 bits. The final gcd is 1.

The header uses dynamic limb vectors and computes its reported width after factor extraction. The 2,462-bit reported maximum describes selected evaluation stages. This recurrence exceeds a single 2,560-bit lane and also requires additional divisions. This does not establish an incorrect sign or a lower bound on alternative algorithms. A fixed number of precision attempts does not imply fixed execution cost.

### Independent checks on the precision claims

Exact rational Taylor enclosures verify the four Farey brackets, their unit determinants and denominator limits, and the first endpoint floor split at bit 315 for exp(1). They also give 2^-1276 < Σ aⱼ exp(j) < 2^-1275 for the supplied seven coefficients. The two HOLDs demonstrate a limitation of the tested policies. A small residual alone cannot exclude a symbolic decision or a different fixed-precision method.

The following derivation checks the sufficiency of the 15 listed precision choices **for approximating each monomial with absolute error at most 2^-p**, nonzero integer coefficient vector of 1-norm below 2^601, at the listed reduced positive inputs z=u/A. It gives no bound on the actual v2.11 evaluator's total cost or on every tick at those precisions.

Let g(t)=∏(t−k) for k=0…d, N=(d+1)n−1 and φₕ=gⁿ/((t−h)(n−1)!). Define Φₕ(t,w)=Σₘ w^(N−m) φₕ⁽ᵐ⁾(t). At integer j, the first n−1 derivative orders vanish and the remaining derivatives are integers. Hence Qₕⱼ=A^(dn)Φₕ(j,z) is integral. The matrix of Φ values has diagonal degree dn in w with nonzero leading coefficients, and lower degree off-diagonal. Its determinant has degree d(d+1)n. Subtract exp(jw) times column zero from each other column. The identity

    exp(jw)Φₕ(0,w)−Φₕ(j,w) = w^(N+1) ∫₀ʲ exp((j−t)w) φₕ(t) dt

shows the same order of vanishing at zero. Thus the determinant is a nonzero monomial and some row has a nonzero integer dot product with the coefficient vector.

For t=m+v on a unit interval, 0≤v≤1, the factors away from m,m+1 have product at most (m+1)!(d−m)! ≤ d!. Bound |g| by d!v(1−v). After omitting factor h the bound is d!(1−v) if h≤m and d!v otherwise. Therefore the integral of |gⁿ/(t−h)| on that interval is at most (d!)ⁿ B(n,n+1) ≤ (d!/4)ⁿ. The last inequality holds at n=4 and the ratio of consecutive 4ⁿ B(n,n+1) terms is 2n/(2n+1). All tested n are at least four.

Consequently the absolute row residual is at most

    R = 2^601 d exp(dz) (d!/4)^n u^((d+1)n) / (A^n (n−1)!).

Bounding the coefficient 1-norm of gⁿ/(t−h) by ((d+1)!)ⁿ gives

    |Qₕ₀| ≤ H = A^(dn) ((d+1)n)! ((d+1)!)^n / (n−1)!.

The script checks R < 1/2 and H < 2^(p−602) for each entry. Thus |P(exp(z))| > 1/(2H) > 2^(601−p), exceeding the possible monomial error. Log enclosures use integer arithmetic at scale 2^144, the first 64 terms of twice the atanh series with argument at most 1/3, and a tail below one scaled unit. For factorials ≥16 the usual Stirling remainder lies between 0 and 1/(12x) in natural logs. This avoids relying on floating-point log-gamma at the largest orders.
