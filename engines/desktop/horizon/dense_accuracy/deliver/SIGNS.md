# A separate numerical test for loose signs

## The contact problem

The compact reader from PROOF.md marks a wider interval when the signed nearest word is unproved. A Wide warning can persist only at q ≤ 1 (then s = 0) or within one mantissa unit of a midpoint. This concerns one compact coordinate Y = 2^130 Σ Vᵢ T^rᵢ / Σ T^rᵢ, T = exp(1/512), with rᵢ the physical integer projection. The finer high cells are left alone. Symbols q and s below denote the compact mantissa and exponent, not a query or projected score.

* For q ≤ 1, compare to zero. Use b = 0 and h = 0.
* Otherwise let h equal the signed odd number 2 floor(q/16)+1 with the retained center's sign, and take b = 127−s. The unique potentially crossed midpoint is h · 2^(s+3).

The sign relative to this contact equals the sign of

    P(T) = Σᵣ gᵣ T^(r−l),       gᵣ = 2^b Vᵣ − h cᵣ,

where Vᵣ is the projected tick sum in the lane and cᵣ its count. The removed factor and true denominator are strictly positive. The minimum occupied score is l. An exact coefficient identity establishes contact. An interval touching zero otherwise carries no conclusion. This is a numerical comparison during preparation on the fixed alphabet. No future query sequence is available.

If the sign is known, store a scaled center one mantissa unit to the appropriate side of the midpoint or one signed compact unit for a tiny lane. Store the exact midpoint on an identity. The previous magnitude was either exactly the midpoint or its adjacent odd digit. Its true signed displacement was less than 1+2^−84 digits. The true value lies less than 2+2^−84 digits from the midpoint. Selecting the certified side leaves a displacement below 1+2^−84 from the new center. The BF16 unit remains 16 digits and no second midpoint can enter. For tiny lanes both signs still round to numerical zero. This preserves the accuracy proof and tightens only the signed nearest information. It stores a numeric interval cell with no answer or approval vote.

## Interval Horner

On any score interval the coefficient volume M = Σ |gᵣ| satisfies M < 2^(20+b). Indeed the absolute tick volume is at most 2^18 and |h| ≤ 511 on 2,048 rows. Use b ≥ 1 at nonzero contacts. The zero contact has h = 0. Length d = max r−l ≤ 4,096. Public ρ = floor(2^672 T) is the same Split increment, charged as two reads of at most 83 bytes. Set F = 475−b on the first pass and 672 on the second. Use w = floor(2^F T), obtained by shifting ρ down, and evaluate

    z ← floor(z w / 2^F) + 2^F gᵣ

from largest exponent to smallest starting at zero. Signed arithmetic shifts produce mathematical floors. Replacing T by its lower approximation costs at most d · exp(8) · M units at scale 2^F, by the mean value theorem on each monomial. The first multiplication is zero. Subsequent floors cost at most d · exp(8) more. Since exp(8) < 2^12,

    |z − 2^F P(T)| < 2^(45+b).

Use the strict sign only when |z| exceeds this integer error budget. The comparison itself is exact. If needed, the same polynomial gets a Q672 second pass under the shared setup budget.

All partials have magnitude below 2^(F+33+b), including the rounded operations. Thus the first pass needs at most 508-bit multiplier operands and products below 1,023 bits. In the second pass split z = aR+c and ρ = uR+v at R = 2^336 with 0 ≤ c,v < R and signed a. Then

    floor(zρ / R²) = au + floor((av + cu + floor(cv/R))/R).

The final shift must come after combining the cross terms. The largest operand a is below 2^(672+33+127−336) = 2^496 in magnitude. The other operands and all products fit. The measured meter independently checks every product and result. A 4,097-entry array of 12-byte bins occupies 49,164 scratch bytes, sufficient for one count and four signed tick sums. The pending list and page metadata from PROOF.md, a few masks and fixed-size arithmetic registers fit concurrently.

The new pass has a separate ceiling of 1,400,000 additional preparation credits per wire above Wide. It traverses all eligible compact cells regardless of the later query sequence. Only non-tiny aggregate cells pass its amplitude screen. The model charges extra raw reads, plan lookups, preparation arithmetic and sign checks. Updates are committed as complete 11-byte numeric cells. If a debit fails, completed changes remain valid and no warning is removed from the attempted cell. The reader and its 24,576-credit online cap do not change. A failure to prove a sign does not invalidate a previously proved numerical delivery.

## PairedSign

This secondary comparison projects once per canonical primitive direction (u,v). For (a,b) = k(u,v), evaluate at β = T^|k| on primitive coefficients. When k < 0 reverse the coefficient order. This changes the scaling by a positive monomial. The support width d now satisfies |k|d ≤ 4,096. Build the lower Q672 increment by repeated multiplication with a floor after each product. Since T^16 < 2, its loss is below 4|k| units. Shifting down to a lower scale needs one further unit. Allowing this loss in the polynomial argument gives the conservative comparison threshold 2^(48+b). The same partial-width argument applies with β^d ≤ exp(8).

* Reuse between two lanes on the same orientation and scale requires exactly equal or opposite signed ticks after projection and matching midpoint signs after applying the same factor.
* Reuse across opposite orientations for the same lane requires every centered coefficient to match its reversal up to one common sign. Check the center coefficient too, including the case where an odd reflection would require it to vanish. Only a previously completed strict sign or exact coefficient identity may supply the reused result.

At most one pair of opposite queries exists for a given primitive direction and magnitude. A small temporary cache holds at most eight signed lane relations for that pair. The masks, projection and grouping indices remain within scratch. Test and failed-reuse arithmetic is charged. The empirical benefit is largest on structured repeated directions. The construction does not certify an arbitrary continuous radius.

## Supplementary Line diagnostic

In a near-zero lane suppose every physical row carrying nonzero signed value lies on an affine line (x₀,y₀)+t(u,v). Verify this identity on actual integer keys with a primitive integer step. A dense denominator may still involve every key. Only its positivity matters for the sign. The numerator factors as

    T^(a x₀ + b y₀) Σₜ Vₜ T^(k t),             k = au+bv.

Thus all queries with the same k share a sign. The optional diagnostic uses this only for nonzero |k| ≤ 16, exact zero contacts, at least 12 pending cells and at least six relevant addresses in that lane. Every integer point on the line has integer t since the step is primitive. Verify both coordinates explicitly. The additional 513-entry temporary array is released before the planar projection stage. Spend at most 600,000 credits on this specialization and debit its actual cost against the same 1,400,000 total extra budget before PairedSign. The diagnostic is specific to this support property.

## Synthetic counterexamples

The dense stress study uses P(t) = ∏ⱼ (1−t^uⱼ) with each positive integer step chosen greedily for low coefficient volume. The product is embedded on 2,048 distinct physical sites. For orders 59 and 60 use per-score sums (257 cᵣ + pᵣ)/4, choosing counts that make them integers. For orders 83 and 84 embed the signed coefficients directly. Include the opposite lane, a unit anchor and an exact zero. At queries (6k,k), k = ±1 or ±2, each factor is negative for k positive and positive for k negative. The physical Taylor comparison independently checks the resulting signed nearest words at these contacts and all other requests. These are constructed development controls.

The switchback study multiplies an order-40 product by three factors (1−2 t^u) with u in {90,120,180}. At (3k,k) for k = −1,−2,−3,−4 the three sign changes follow from 354 < 512 ln(2) < 355. The included rational series bounds ln(2) as twice the odd-power series for atanh(1/3). A distinct family embeds an order-45 product on each of three signed-support lines, surrounded by rows carrying only an anchor. Each wire has 1,610 occupied sites. It deliberately saturates the extra preparation budget of both direct Horner and PairedSign. In those cases report warnings and signed-word differences, even when the full four-lane numerical contract holds.
