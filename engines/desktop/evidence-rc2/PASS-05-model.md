# Lantern • A finite-grid explanation of the Build 5 order flags

**Independent CPU model, exact 1/10, no candidate execution.** I can reproduce the exact set of 112 permutation families marked unequal by the Build 5 summary. The other 78 remain identical. I can also predict all 65 published final-vector commitments, covering 65 distinct settings and 21 distinct SHA-256 values. These facts support the reduced arithmetic model. They cannot substitute for independently observed native records.

## Reproduce

Use the extracted [resume.1]([private-source]) directory as OLD and the original [Build 5 ZIP]([private-source]) as B5. Verify these two SHA-256 values first.

- Parent ZIP 1ce6408ca17d787ced2d14df8c85470f4105c0e30d0034298294f500b9090616
- Build 5 ZIP 8eea433ccb50058707c926f0caf407773152554623e68b6525f7800ee5391a3b

```sh
set -eu
umask 077
work="$(mktemp -d)"
python3 -IBS model/run.py "$OLD" "$B5" "$work/model"
python3 -IBS permutation-check/placement.py "$OLD" "$B5" "$work/placement"
diff -rq model/expected "$work/model"
diff -rq permutation-check/expected "$work/placement"
```

CPython 3.12.14 and 3.13.5 in Codex Cloud produced byte-identical outputs. The model was developed after reading the summary flags. This is a proposed explanation, with no claim of prospective blinding. Physical gaps were frozen before the comparisons. No native shares, private labels, external observation, hardware throughput or real-model claims.

## Which records are present?

The nested checkpoint 000009 and top-level CPU reports contain 42 focus settings each. At indices 28–31 the only complete **summary** hashes available in those focus tables are at 28. Its stored BF16, widened query and ordered wire digests agree. The recorded carry count is one and the denominator endpoints are 2D and 2D+130 with D = 2^112. The other three require the original records. Indices 28–29 have gap 65536−2^−113. Indices 30–31 have 65536−2^−120. Their exact Q112 floor is 2^128−1 and their ceiling is 2^128, invisible in the binary64 display. See [priority.json](model/expected/priority.json).

Combining overlapping fields yields 464 labeled settings in the historical checkpoint and 184 in the newer report. Their common 184 WIRE summary settings break down as follows. D means a producer-reported delivery, R a producer-reported refusal.

| Format | Switch | D → D | D → R | R → D | R → R |
|---|---|---:|---:|---:|---:|
| FP64 | ON | 52 | 0 | 0 | 26 |
| FP64 | OFF | 1 | 0 | 51 | 26 |
| FP32 | ON | 2 | 0 | 0 | 5 |
| FP32 | OFF | 1 | 0 | 1 | 5 |
| BF16 | ON | 2 | 0 | 0 | 5 |
| BF16 | OFF | 1 | 0 | 1 | 5 |
| Total | | 59 | 0 | 53 | 72 |

Of 12 overlapping final-vector commitments, eight agree and four differ. All 12 historical and 18 newer delivered focus values reconstruct their published 64-word widened vector SHA-256 using the reported first coordinate and positive zeros. On Build 5 the input-based prediction also matches the 18 focus and 48 inventory digests, with one shared setting. All 18 delivered focus charge triplets and all 72 inventory triplets agree. Repeated hashes can describe different request keys. No matching digest proves the original nominal vector, actual rounding history or proof provenance. The reports claim store parity. The missing WIRE and PUBLIC_STORE originals are still separate HOLDs.

## Independent model

I used the 3,708 indexed history bindings over 618 physical BF16 frames, each tested with three formats and both switch settings. Grouping by query and multiset of full (K,V) pairs gives 190 families. This grouping never removes request indices. The mathematical conditions are strict binary64 nearest-even with subnormals, full CPU features, scale one, unchanged stored values, a single active output axis, exact input representation, no skipping and no omitted charges. The original weights, inputs and claims remain immutable.

- In [admission.py](model/admission.py) every unscaled dot product and its two-word sum are checked in exact arithmetic. [mass_bridge.py](model/mass_bridge.py) recalculates the shared shift and errors of the two-word differences, then checks the induced exponential argument brackets. For the 384 large-gap inputs the upper exponential contribution underflows to η = 2^−1074 on conversion to a positive upper binary64 value. The scaled weight itself remains positive.
- [enclose.py](model/enclose.py) brackets ln 2 by 128 terms of 2 atanh(1/3) with a geometric tail. It verifies the range index using both endpoints. Alternating Taylor polynomials of degrees 80 and 81 with outward integer operations on a 320-bit fixed grid enclose the reduced exponential. The 39 different scaled weight boxes cover 81,576 token positions per variant. For m winners the true denominator is between m and m+2^−1014 because every positive gap is at least 708+190/256. Each bracket is also checked with its own center and radius. Large-gap target error from the winning sign is at most 2·131·2^−65535, covered by 2^−2048. Tail targets use the ratio x exp(−g)/(131+exp(−g)). I intersect-check against the frozen target and then use the wider hull.
- [dyadic.py](model/dyadic.py) simulates the required rounded operations with rational arithmetic, including product residuals for values with significand 3/2. The reduced code handles a single support axis and collapses very small products to zero with positive error. It checks full charge coverage. [mass_bridge.py](model/mass_bridge.py) independently verifies the exact scaled weight sum against the target, the radius-weighted error, and the arithmetic difference from the nominal. [masses.jsonl](model/expected/masses.jsonl) uses lists of [exact coefficient, base-two exponent] terms.
- A positive target in [a,b] is feasible if the smallest format value z at least 9b/10 satisfies 10z ≤ 11a. To prove exclusion, round 9a/10 upward and check 10z > 11b. A negative target uses the sign-reflected test. An exact zero target requires zero. The cells separate on every input. The fast prediction also checks the delivered value and full charges. Results for the unavailable downstream branch assume sound refusal on impossible requests. Negative zeros have equal numerical value, while all digest checks use the stated signs.

### What the order explains

A separately derived integer calculation covers all 132 single-maximum and 8,646 double-maximum placements. Adding η after a large partial denominator advances the upper endpoint one whole spacing. Grouping just those η terms and adding their exact sum once preserves a strictly positive tail. For original, swap and split layouts the FP64 deficits from one in units of 2^−53 change from (132,128,2) to (2,2,2) with one winner and from (128,126,64) to (0,0,0) with two. [Independent proof and counterexample](permutation-check/README.md).

The grouped alternative improves the FP64 answer on 640 of the 1,236 settings, leaves 596 equal, keeps the other formats unchanged and changes zero predicted decisions. Across all 8,778 placements the deficit improves on 8,770 and ties on eight. The method only addresses these tiny contributions. Ordinary positive additions can still be order sensitive.

**Exact center mass stays a separate diagnostic.** Every weight box admits mass one in the reals. Across 618 frames the sequential scaled centers are below one on 384 and above on 234. The public binary64 centers give the same signs. The grouped variant changes those counts to 192 below and 426 above. At two winners the grouped scaled winners alone sum to one and the positive tails make the exact sum strictly larger. In both models the public projection has 50,112 positive-radius zero centers. The public weight API and PUBLIC_STORE acquisition are different concepts. No historical label or frozen gate was changed.

### Conditional arithmetic versus observed claims

The independently attainable counts per switch are 570 FP64, 402 FP32 and 402 BF16. Across two switches, 2,748 are attainable and 960 are impossible. Both numerical variants reach that ceiling on the finite model. For the actual runs this is a conditional inference only. If both producer counts are correct, refer to the exact same identities and every reported acceptance is accurate, the newer run saturates the ceiling. Every earlier accurate delivery must then be retained. The implied additional OFF counts would be 360, 192 and 192. Only 53 changes have paired status fragments. The older rc1-to-saturation table is separate in [prediction.json](model/expected/prediction.json). Its 1,584 retained, 468 corrected, 648 wrong-to-refused, 696 refusal-to-accurate and 312 persistent refusal counts are mathematical implications under those assumptions.

The [fragment ledger](model/expected/receipt-fragments.jsonl), [common pairs](model/expected/fragment-transitions.csv), [scope report](model/expected/receipt-review.json) and [conditional grid](model/expected/conditional-grid.csv) preserve these differences. Every predicted grid row carries native status HOLD. None is a candidate observation or a measurement of speed. The 180-call addendum stays separate. Real V72 HOLD. Archived 407 quarantined. #426 paused.
