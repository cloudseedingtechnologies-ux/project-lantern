# Independent audit of Extra338 and Reserve

I checked the [extension contract](../reserve/SPEC.md) against the [prior independent reader](../trim_s_review/README.md). Only the contracts, prior checks and four optional raw streams were used. No extension producer or score table entered the computation. The two older sealed reviews remain byte-identical. These are selected synthetic streams in the bounded scalar-key model.

## Reproduction and continuation

From the package root, on the recorded Linux x86-64 host using CPython 3.12.14, run

    taskset -c 0 nice -n 19 python3 -IBS near/reserve_review/check.py --full records/adApex/streams.xz records/adHigher/streams.xz

In the working directory the raw streams live under work instead of records. Omit both paths to replay only the generated controls. Omit --full to skip the six regression groups. The reader verifies nested manifests and the two compressed file pins before decoding. The four JSON files are regenerated in memory and checked byte-for-byte when both paths are provided. The command uses one CPU and the Python standard library. Host timings in the logs are diagnostic.

[reserve_ref.py](reserve_ref.py) provides layout(raw, packet, rom, kind), original(packet, kind), verify_rom(rom, kind), parent_rom(rom, kind) and vote(*box). Supply either Extra338 or Reserve as the exact method name with its corresponding 69,649-byte paired ROM. The original function reconstructs the entire 15,872-byte Trim32S packet structurally. Full content binding also requires layout. The resulting dictionary maps every query to all available boxes in order. Each tuple contains the center vector, precision, radius and mask. Masked radii are zero.

Apply the guarded schedule only to the preceding Trim32S list. Return its first conclusive vote or budget stop unchanged. Append at most one new gate after an inconclusive fully computed F330 mark. A proof of exclusion delivers no vector. The independent checks below assume complete arithmetic budgets. The caller must charge actual attempts, including failures, and terminate on exhaustion. These checks establish neither hardware cost nor completeness over all physical streams.

## Raw-row evidence

| Set | Protocol | YES | IMPOSSIBLE | HOLD | Gate attempts |
|---|---|---:|---:|---:|---:|
| 52 controls | Extra338 | 1,239 | 425 | 0 | 1,664 |
| 52 controls | Reserve | 1,239 | 425 | 0 | 1,664 |
| Four supplied streams | Trim32S | 120 | 4 | 4 | 128 |
| Four supplied streams | Extra338 | 121 | 5 | 2 | 132 |
| Four supplied streams | Reserve | 122 | 6 | 0 | 132 |

[Core checks](physical.json) cover all 32 nonzero queries from −16 through +16. They include all spare widths 0 through 10 and a physical marked example for every absolute query magnitude under Reserve. The prior stage already resolves all these controls. I separately checked every available extension, including the 40 Extra338 and 80 Reserve boxes that the guarded schedule never visits. The containment and decision tests cover 1,864 and 1,904 boxes respectively.

[The additional raw pairs](optional.json) differ. At query +1 a four-component nearest vector with unsigned BF16 words (1,0,0,0) is common to the four records. Extra338 resolves Higher in the order YES, IMPOSSIBLE and keeps both Apex records on HOLD. Reserve reaches F400 on all four and resolves Apex in order IMPOSSIBLE, YES, with the same Higher outcomes. Both extensions preserve every prior conclusive vote and delivery. Both use four actual retries. A gain includes a newly proved impossibility. Only two of the four Reserve gains are deliveries.

The numerical witness uses outward Horner intervals at Q620 with degree 184 for each physical row, a separate direct signed numerator and mass, and exact rational division. The optional reader checks a unique physically nearest coordinate against both neighbors on each of the 128 requests. The gate margin in squared least BF16 units is \(\|Y\|^2-100\|Y-z\|^2\). For the narrow decisions, margin_480 records outward integer endpoints each divided by \(2^{480}\). A lower endpoint at least zero suffices for delivery. A negative upper endpoint at the true nearest vector proves impossibility. The narrow four intervals exclude zero. In the ledger each chosen triple gives zero-based index, proposed words, verdict. Each previous or extra triple gives precision, proposed words, verdict. A proposal alone is never evidence of delivery.

## Proof of size and radius

The extension offset follows from the decoded ordinary section, then either \(MW\) bytes or \(M+\sum b_i+Md\) bytes. The checker independently infers whether extension bit 6 must be present, recomputes the exact number of added bytes, checks every unused byte and recovers the prior packet by clearing that bit and zeroing the suffix. Revalidating the prior packet also binds the active lanes, signs and lengths. Extra338 uses the same signed Q480 floor and an unsigned low byte. The [variance argument](../trim_s_review/EXTRA_BYTE.md) proves radius two under the specified marked-query limit.

For Reserve, all sixteen public increment floors in bytes 65,280 through 66,415 are verified twice. One method uses a degree-96 directed Q580 Horner enclosure. Its omitted term after scaling lies below one unit since \(2^{581-5\cdot97}<97!\). The other method sums 85 exact rational terms and bounds the remainder by twice the first omitted term. Clearing these 1,136 bytes recovers the full preceding paired table.

Set \(S=2^{560}\). Over an integer span \(t>0\) each repeated step loses at most one unit from the public increment and at most one from product flooring, with the first product exact. The normalized weights before division are at least one in real units. Relative downward losses lie in \([0,D]\) with \(D\le (2t-1)/S\le511/S\). At zero span the loss vanishes. Since the absolute input coordinate is at most \(2^{133}\) in least BF16 units, the covariance bound on the normalized mean is

\[
|\widehat Y_{560}-Y|\le 2^{132}\frac{511}{2^{560}-511}.
\]

This is below half a scaled unit even at F411. The specified F408 maximum can therefore use radius 2 after flooring. At F330 the earlier Q480 estimate has pre-floor error at most \(33/256\) by [the Lens bound](../paired/LENS.md). Adding the Q560 bound keeps the two estimates within \(1/6\) unit at that scale. Let \(X=\lfloor2^{330}\widehat Y_{480}\rfloor\), \(B=2^{8r-2}\) and \(U=\lfloor B2^{330}\widehat Y_{560}\rfloor\). Then

\[
-B/4-1 < U-BX < 5B/4 .
\]

This lies inside the signed field of \(r\) bytes, whose range is \([-2B,2B-1]\). Neither simple truncation of the extra digits nor assumed nonnegativity is safe. Reserve can cross a prior floor, so applying the guarded skip to the newly appended box would need a separate proof.

With \(h=2^{280}\), write operands as \(ah+b\) and \(ch+d\). The scaled floor is exactly \(ac+\lfloor(ad+bc+\lfloor bd/h\rfloor)/h\rfloor\). Here each half input uses at most 292 magnitude bits. The same split handles multiplication by signed grouped totals. Weights are below \(2^{572}\) since \(e^8<4096\), mass is below \(2^{583}\) and absolute accumulated tick totals are below \(2^{590}\). Scale only the completed marked sums. The marked Q250 mean has magnitude below 16, so the Q560 mean is below 17 by the two approximation bounds. Its completed signed tick sum has magnitude below \(17D_{\rm mass}/2^{126}<2^{462}\). The Reserve shift therefore uses at most \(462+126+408=996\) magnitude bits. Shifting an arbitrary intermediate sum first would lack this bound. Raw-row polynomial checks and independent direct products use unrestricted integers offline.

## Counterexamples and scope

The [first search](seek.log) examined 7,188,716 four-shift combinations with no crossing. The [second construction](signed_search.py) sorted the fractional parts of 43,680 three-shift sums and found a neighboring pair whose order switches between the two means. Taking the signed difference and its reflection yields [two controls](signed.json). With r=10 the q=+1 second lane residuals are exactly −6,444,215,867,117,727 and 302,231,461,347,873,160,794,270. The second exceeds \(2^{78}\). [The six regression groups](first.log) cover those carries, all 4,112 weight positions, ROM swaps, truncation, wrong inputs, extension flags, padding and all 704 single-bit mutations of the two example extensions.

[One future encoding](LATTICE.md) explores a gain of three precision bits. It is isolated from the specified reader, packets and scores. Any integration needs a new version identifier, independent budget review and an untouched challenge.
