# Independent parcel audit

**Three reaches 12,243 bits. Four reaches 16,178 bits and a 768-credit parsing surcharge.** These are attained upper bounds. I found no disagreement on authenticated packets. The most demanding separate physical control costs 24,318 of 24,576 credits. General completion and hardware performance are outside these results.

Run from the extracted release root after checking its outer manifest.

    set -o pipefail
    (cd parcel_check && sha256sum -c SHA256SUMS)
    python3 -IBS parcel_check/audit.py | cmp - parcel_check/receipt.json
    python3 -IBS parcel_check/decode.py records packNew packPost packOld | cmp - parcel_check/saved.json

Both receipts reproduced on CPython 3.12.14 and 3.13.5 in Codex Cloud, Linux x86-64, CPU 2, nice 19. The synthetic script calls the original interfaces to generate and challenge packets. The saved-packet checker uses only the standard library, no producer imports. It folds physical rows, reconstructs format-specific fields by binary string slices, and compares 1,631 packet pairs to their source bytes and 15,216 ledger entries. It independently checks schedules, masks, pages, setup and incremental credits. It uses the supplied original query charges as the baseline for these deltas. It does not independently redo all the numerical decisions.

## Three records

A key with count n has (256n+1)^4 possible signed value sums. Every integer in [−128n,128n] is realizable per lane by dividing among n rows, with the four lanes independent. Two 8-bit prefixes denote empty and escaped groups. Counts 1 through 70 get exactly (256n+1)^4 consecutive codewords of length 41+floor(5n/6). The decoder constructs canonical ranges by doubling the next available prefix at every level, never exceeding capacity. At depth 99 there remain 2,443,939,484,905,018,628,380,327,673 unused prefixes. An escape uses 100 bits including its header and covers counts 71 through 2,048, with signed sums fitting 20 bits. All lengths satisfy the same upper bound 41+floor(5n/6), including the 8-bit empty code. Summing gives 257×41+floor(5×2048/6) = **12,243 bits**. Counts 71, 9, 73 copies of 12 and 182 copies of 6 attain it including an escape. The three records have 45 spare bits.

For a sharp fixed-length information bound, write P(x) = 1 + 4362470396x + 47445570566x² + 47042923516x³ + 4228250625x⁴. Taking five finite differences gives Σ (256n+1)^4 x^n = P(x)/(1−x)^5 for n starting at zero. The exact number of possible grouped states is the coefficient of x^2048 in P(x)^257/(1−x)^1285. Integer convolution and binomial recurrence place it strictly between 2^12114 and 2^12115. Hence **12,115 bits** suffice and are necessary for a fixed-length exact group index, assuming no separate data channel. The same minimum worst-case length holds for prefix-free coding. Three therefore uses the minimum possible number of 512-byte records, with a payload within 128 bits of the information limit. This counting argument uses offline wide integers and makes no efficiency claim for global indexing.

A narrower observation also applies to exact real output. With 255 counts of 8 and two of 4, there are (2049^255·1025²)^4 distinct numerator arrays. At a fixed nonzero signed query each pair gives distinct real outputs under the common denominator. Otherwise a nonzero integer polynomial, after shifting exponents, would vanish at exp(q/512), contradicting Hermite–Lindemann. This still needs at least 11,301 fixed bits. Neither lower bound applies to arbitrary 10%-accurate BF16 answers, abstention or free rereading.

## Four records

For w = bit_length(n), w ≤ 2+n/4. Check w up to four directly, then the minimum count doubles with each new width and the inequality persists. Thus Σw ≤ 1,026. Each signed value fits w+8 bits because 128n < 2^(w+7). Each sign can list targets 2 through 127 in the payload. Target 128 uses a header flag. With J occupied keys and S ordinary scheduled targets, the precise length is

    32 + 7S + 4×257 + 32J + 5Σw ≤ 16,178.

Full occupancy with 255 counts of 8 and two of 4 attains equality, including all 252 ordinary targets. This leaves 206 bits free in the four live pages. The logical envelope still reserves the entire 15,872-byte packet. The active read surcharge is 257 width tests, two flags, J width additions and S right-parent subtractions, at most 768. A complete zero mask avoids these. Target field extraction, left-parent upper bits, sign extension, control, indexing and packing have the same structural treatment as the previous variable-width readers. Charging a numerical shift for each left parent would require revisiting the bound. For preparation, two width operations per key, one occupied width addition, two target scans, target count increments and both top probes give the recorded conservative 514+J+3C+2 upper surcharge for C total targets.

The Demand ceiling of 23,705 plus 768 gives **24,473**, leaving 103 credits. The original wider 24,179 ceiling alone would not justify this conclusion. The operational assumptions include the authenticated raw-to-packet binding and the same arithmetic, packing and width rules as Demand. Three is an archival format. Its rank decoder is outside the Four online bill.

## Physical stresses and binding

The two four-record controls simultaneously reach the page and parser ceilings. Use count 4 on the two endpoint keys and 8 everywhere else. Start all lane sums at −257n/4. Add or subtract the same polynomial coefficients for all four lanes with

    P(X) = X^−119 ∏[j=0..34] (X^(1+(j mod 14)) − 1).

At q = ±1, X = exp(q/512). The exact lane is −257/512 ± P(X)/(128D). All 35 factors share a sign, so P changes sign. Rational bounds s/(512+s) and s/(512−s) bracket the factor magnitudes. With 3/4 < D/2048 < 4/3 the checker proves the displacement is nonzero and below 2^−240. All four words switch between bf00 and bf01. Each combination costs 24,318, accepts the exact cap and withholds all words at zero and one credit short.

The 166 endpoint trials exercise both extreme ranks at every count 1 through 70 and signed escapes through 2,048. Four control streams provide eight answer tests with 16 short-budget denials. Eight malformed Three packets, 16 malformed Four packets and two valid packets for the wrong grouped state were rejected. A row permutation that preserves all groups was accepted. Both formats intentionally discard row identity and order. Archive the original wire and its hash separately. A low-level parser alone cannot bind the packet to its intended source.
