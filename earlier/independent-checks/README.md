# Lantern • independent checks for the overnight handoff
27 December 2026 · CPU-only synthetic evidence · Astra

## Decision

Keep the W142 Tier 1B arithmetic outside trusted certification pending repair. The compact receiver in Auditor v1.1 matched its declared scope. Neither result qualifies real V72 throughput, a model task, production routing or a particular workstation.

## 1 · A wrong result passed the W142 arithmetic gate

For any normalized nonnegative attention weights, a constant value matrix returns its common row. With Q=e₀, scale 1, final K=−e₀, every other K=0 and every V=e₀, exact attention is e₀. The last logit is −1, the others 0. This removes any need to approximate exp for the oracle. All inputs are exactly representable. There are 64 components and e₀ starts with 1.

The C++ driver calls the original 407 Tier 1B function directly and hands the resulting budget to its separate certification function at 10% tolerance. The delivered vector equals the pre-cast result, stored and progressive V coincide, and there are no omissions. Representation, progression and output debits are zero. In this case a valid bound needs to cover the weight and arithmetic errors. This experiment exercises the helper and gate together. Whether the normal router would reach the same path is unknown.

| Tokens | Original first coordinate | Original gate | After divider change |
|---:|---:|---|---:|
| 544 | 1 | Accept | 1 |
| 32,768 | 1 | Accept | 1 |
| 32,769 | 0.00001122666354714143 | **Wrong acceptance** | 1 |
| 32,804 | 0.000011214685105610851 | **Wrong acceptance** | 1 |
| 65,536 | 0 | Decline | 1 |

At 32,804 the measured absolute and relative errors both equal approximately 0.9999887853. The reported weight and arithmetic debits are about 4.06×10⁻²⁹ and 8.47×10⁻²². The experimental change returned 1 and passed on all five rows under both optimization settings. This checks a narrow mechanism only.

With S=2¹¹², dividing S by 32804·S in Q112 must yield floor(S/32804)=158282430756457371922036834813 with a nonzero remainder. The original returns 0 and marks the division exact. During binary division a remainder of 2¹²⁷ doubles modulo 2¹²⁸ before comparison. For a valid remainder 0 ≤ r < d, comparing r ≥ d−r is equivalent to 2r ≥ d. In that branch r−(d−r) fits. Otherwise r+r < d also fits. run_q112.py tries just this change in an ephemeral copy. Accumulating 65,536 **unit** terms separately would require representing 2¹²⁸, outside unsigned 128-bit range. The last nonuniform test above has one nonunit term and is a distinct case. Test sum range, quotient ceiling and interval rounding separately before approving any replacement.

## 2 · Auditor v1.1 and extra controls

The supplied archive digest, 30,839,501 bytes, sidecar, receipt fields, 60 members, 59 manifest hashes, both nested archive hashes and all nine replay file hashes matched. The same extracted source was replayed in separate fresh output directories on CPython 3.12.16 and 3.13.5. This is local consistency against supplied pins. There is no independent historical observer for the original experiments.

All 248 expected outcomes matched on both interpreters, including deliberately failed and withheld cases. The replay rechecked 300 ceilings and returned 20 accurate, 20 inaccurate and 16 declined cancellation cases. The archived v1 colluding-observer decision survived in compatibility mode with v1.1 certificate HOLD. The 250 ms producer fallback vs 0.9 ms observed was rejected. The interrupted transfer failed and the recovered package passed numerical acceptance. Short-run sustainability remains HOLD. Time, terminal accounting, throughput and model accuracy have distinct scopes. The slow-queue control demonstrates the danger of a short observation window. The archived honest error, tighter enclosure and argmax-flip controls met expectations. Replay validates the saved calculations within the protocol, including its assumed observer roles.

independent_heads.py rebuilds the generator from its specification, simulates delivery rounding and matches all 60 returned vectors byte for byte. Separate reference arithmetic at 75 and 120 decimal digits agreed on all decisions. It found 38 correct and 22 incorrect. All nine offset trials failed. The changed trials were 0, 7, 14, 21, 35, 49 and 56. Trials 28 and 42 already failed. This is an independent high-precision cross-check, not an interval proof.

Twelve extra tests cover three proof kinds, two reference intervals, and proof present or missing. Within each pair the synthetic plan, observer and detached pins are held fixed. For [1000,1000] all three heads yield FAIL with proof, HOLD when proof is absent. Neither receives credit. The missing-proof return obscures an independently knowable contradiction. Give v1.2 a separate reference-consistency check before the proof-presence branch. A conflicting reference can then remain FAIL while proof presence is HOLD. No new false mathematical acceptance arose here. The W142 failure above belongs to a different program.

## 3 · An intermediate step from 528 to 532

The exact rational script evaluates the 532 ordered rows in the normalized orthogonal two-axis basis. With v as midpoint residual, D as midpoint credit, uᵢ and cᵢ the uncertain increments, require D≥Σ|cᵢ|. Let fᵢ = v·uᵢ−Dcᵢ, Wⱼ=Σ|uᵢⱼ|, s=Σσᵢcᵢ and C₀=‖v‖²−D²+‖W‖². For each endpoint the squared gap is bounded by C₀+2Σσᵢfᵢ−s². Replace −s² by b²−2bs−(s−b)². Maximizing the linear terms independently and taking the nearest reachable s gives

    C₀ + 2Σ|fᵢ−bcᵢ| + b² − dist(b,S)²,   S={Σσᵢcᵢ}.

This is a convex piecewise linear function of b since b²−dist(b,S)²=max_s(2bs−s²). Try the linear sign changes and adjacent midpoints of sorted distinct S, with 0 as a degenerate fallback. The zero-shift baseline recovered 484. The reachable shift recovered 530. The remaining two rows have (A,k1,j1,2L1,k2,j2,2L2)=(1,8,12,0,±16,0,0). Each best bound is +1/5. Retaining the best compatible linear score for each s gives −15 on both and recovers all 532. This is exact for these disjoint axes. The code enumerates four signs per row to check the concept. It makes no cost or novelty claim. CLI already has a related orthogonal dynamic program. For general directions the coordinate norm upper bound may be loose and the credit state set may grow exponentially.

## 4 · A joint-centroid check for Carbon

For dᵢ=Vᵢ−c, μ=mean(dᵢ), assume ‖dᵢ‖≤r, ‖μ‖≤δ, ‖dᵢ−μ‖≤ρ simultaneously. For r=ρ=1, δ=1/4 and weights (0,1,1,2), each separate bound is 3. Yet Σwᵢdᵢ=3μ+d₄−(d₁−μ) has norm at most 11/4, attained by (−3/4,3/8,3/8,1). Thus sound separate bounds can lose joint sharpness.

Candidate generalization for independent review, restricted to continuous rows and fixed nonnegative weights. Project along the output, sort weights descending and denote projected mean by t. Each projected row lies in [a(t),b(t)] with a=max(−r,t−ρ) and b=min(r,t+ρ). The sum of the first k is bounded by min(kb,mt−(m−k)a), nondecreasing in t because a is nondecreasing and 1-Lipschitz. Choose t=min(δ,r). Starting all rows at a and filling rows in descending weight order up to b to reach total mt realizes all those prefix maxima simultaneously. Collinear rows meet all three norm constraints. Sum the prefix values against consecutive weight differences, appending a zero weight at the end. No claim about sharpness for discrete rows or interval weights.

## Reproduce

Use the read-only input links in SOURCES.txt. No original ZIPs, third-party header sources or binaries are duplicated here. Inspect original packages before running them. Use a private scratch directory. The commands assume the verified Desktop and 532 archives have been extracted and the shell is in this evidence directory. Set A to the extracted auditor directory, C to the directory containing independent/held.csv, D to the directory holding the downloaded inputs, and W to a fresh empty directory. Python 3.12 and 3.13 and a C++23 compiler were present in this environment. No installations are necessary here.

    sha256sum --strict --quiet -c SHA256SUMS
    python3 -IBS run_q112.py "$D/412_Lantern_W142_Carbon_V72_Research_Package.zip" > "$W/q112.json"
    python3 -IBS credit.py "$C/independent/held.csv" > "$W/credit.json"
    (cd "$A" && sha256sum --check --strict --quiet SHA256SUMS && python3.12 -IBS replay.py --out "$W/a12" && python3.13 -IBS replay.py --out "$W/a13")
    python3 -IBS check_auditor.py "$D/Lantern-Evidence-Auditor-v1.1.0.zip" "$D/Lantern-Evidence-Auditor-v1.1.0-verification.json" "$A" "$W/a12" "$W/a13" > "$W/auditor.json"
    python3 -IBS independent_heads.py "$W/a13/Lantern_Total_Error/numerics/returns.f32le" > "$W/heads.json"
    for f in q112 credit heads auditor; do diff -u "$f.json" "$W/$f.json"; done

The auditor sidecar must be beside the ZIP. Use absolute paths for A, C, D and W. With only one Python, pass its one replay directory to check_auditor.py and expect the version list to differ. O0.txt and O3.txt hold the original C++ probe text with columns ‘div, T, high64, low64, exact’ and ‘tier, T, ok, gate, h0, z0, weight bound, arithmetic bound’. The raw W142 probe compiler was g++ 14.2.0 with C++23, contraction off and fast math off. Keep assertions enabled. Checkpoint for continuation is the set of JSON results, the pinned source list and the SHA256SUMS inventory. Next steps are the four separate prompts supplied with the handoff.
