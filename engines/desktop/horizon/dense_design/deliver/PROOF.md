# Exact preparation and its resource bound

All statements use the frozen Orbit wire and the original Split preparer's programming model. The first and second axis may swap. The short occupied axis remains second. All outputs are returned to the original signed order before the unchanged extension. Numerical comparisons, signed operators, divisions and public loads incur their existing prices. Fixed-field wire extraction, address decoding, loop control, fixed indexing and externally verifying a receipt are structural. Estimate the unchanged extension exactly as in the original implementation. The new portion uses an upper schedule for every row, occupied band and actual lookup, including discarded work. An arithmetic price is distinct from wall time.

## First contraction

Let W(t) denote the exact canonical Q234 floor of exp(t/512). Its magnitude is strictly below 2^240 for |t| ≤ 2,048. For a fixed first tick a group the rows by second coordinate k. Write

    H_k = Σ_(i with y_i=k) W(a x_i) (1,v_i1,v_i2,v_i3,v_i4).

Use chunks of at most 128 rows within a band. Set B = 2^255. The nonnegative biased tick fields in the raw wire are at most 256. Concatenate two fields at a time with zeros between them. For a raw pair u,v the operand is (u+128) + B (v+128). For either field the weighted sum in a chunk is strictly less than 128 · 256 · 2^240 = B. Thus a low mask and a high shift recover both exact sums with no cross-carry. Accumulate each separately over chunks and subtract 128 times the whole band mass from each lane only at the end. The packed operand uses at most 264 bits. Its product uses at most 504 bits and its accumulated temporary stays below 2^510. There is no wide charge. Keeping a 129th row in the same packed accumulation would invalidate this simple bound. A single band may contain all 2,048 rows.

## Second contraction

For k > 0 let E_k = H_k + H_−k and O_k = H_k − H_−k. An absent band is the all-zero vector. For a positive second tick j write c = W(jk)+W(−jk), d = W(jk)−W(−jk). Compute the five exact integer sums

    U = 2 W(0) H_0 + Σ c E_k
    V = Σ d O_k.

Then U+V equals twice the original positive-tick vector of sums. U−V equals twice the original negative-tick vector. Every product for both signs is included. The two combinations are even in every coordinate. The shift by 125 after addition or subtraction therefore agrees exactly with the original arithmetic right shift by 124, including on negative values. Shifting either component before combining would not be justified. For j=0 multiply the sum of H_k by W(0)=2^234 directly. Skip the excluded query (0,0).

The bound exp(4)+exp(−4)<56 gives |c|, |d| < 2^240. Total absolute tick volume is at most 2^18 in every lane. Consequently |E_k| and |O_k| are strictly below 2^258. Scalar products use at most 498 bits. The same absolute volume bound covers all partial sums. The final addition and subtraction remain below 2^499. Thus the first and second contractions are narrow. All canonical weights are read directly from the original ROM via the symmetric indices i and 1912−i for opposite exponents. This relies on the original sorted 1,913-product support. It assumes no reciprocity of rounded numbers.

The base packer receives the unchanged mass and signed numerators. All grouping checks use the original physical rows and primitive directions. The global exact-zero test can be done once with two radix passes in scratch. A mask computed from projected sums is identical for all scalar multiples of a nonzero integer query because the equivalence relation on rows is identical. Apply projected masks only after releasing the weight cache and contraction scratch. A pending entry retains its address, direction and two signed coordinates. All other fields are independent of that mask. The hypotheses imply byte equality before the original extension and hence after it. All claims about the online reader refer to the identical input state consumed by that unchanged code.

## Exact projected masks

Mirror v1 charges a clear and final tests over four full 4,097-element arrays per exceptional direction. MirrorLive instead clears 4,097 byte-sized generation tags once when needed. The shared public schedule has 160 unoriented primitive directions, so distinct nonzero tags fit one byte. For each used direction build tables A[x+128]=2048+ax and B[y+128]=by with 512 additions or subtractions, walking to both sides of zero. All score indices A+B lie between 0 and 4096. The first visit for a tag overwrites all four signed sums and appends the index. Subsequent rows add their four values. Inspect only the initialized indices of this generation. No previous direction's sums can enter the result.

For r active scores, merging consumes 4(2048−r) additions and final checks consume at most 4r comparisons. Charge the two axis offsets, score addition, tag comparison and a live-list cursor allowance. One witness thus needs at most 16,906+r credits, or 18,954 at r=2048, apart from mask updates on pending cells. Include one charge for checking whether any projected masks are needed and 4,097 only if the table is used.

## Arithmetic invoice

Use n occupied second coordinates, A occupied positive magnitudes excluding zero, K magnitudes present at both signs, C chunks, M actual pair cache misses, Y transposition (0 or 1), e exceptional witness directions, p pending cells, and t the sum of live-score counts over those e directions. The first array requires 32 × 128 pair reads. Each positive magnitude is used 256 times, summed across the signed first ticks. A lookup uses two 30-byte fields and one 2-byte index. Cache the sum and difference for product magnitudes 1 through 576. Count every miss outside that range. The first-axis cache is independent of the second-axis cache.

Each line below is charged in paired.py or live.py. These are conservative numerical schedules for the compact representation.

| MirrorLive component | Credits |
|---|---:|
| Wire, validation and grouping | 36,199 |
| First axis | 618,785 + 297 C + 165 n |
| Second axis | 4,038 + 9,065 A + 165 K + 16 M |
| Query order | 2,720 + 4,896 Y |
| Output creation | 24,480 + p |
| Global mask | 37,384 |
| Projected masks | 1 + 16,906 e + t + 4,097 [e > 0] + p |
| Dispatch and conservative checks | 13,096 + 5 p |

The unchanged extension is extra on both sides. Summing the eight rows and comparing with the previous Quartz estimate gives

    MirrorLive = 736,703 + 297 C + 165 n + 9,065 A + 165 K + 16 M
                 + 4,896 Y + 16,906 e + t + 4,097 [e>0] + 7 p
    Quartz     = 1,104,504 + 14,144 n + 4,896 Y + 26,632 e + p.

The earlier formula follows by expanding the original price routine in quartz/builder.py and atlas/bench.py under the Quartz branch. For band populations c_i summing to 2,048, C = n + Σ floor((c_i−1)/128) ≤ n + 15. Also A + K ≤ n, M ≤ 256 A and t ≤ 2048 e. Therefore

    MirrorLive ≤ 741,158 + 13,623 n + 4,896 Y + 18,954 e + 4,097 [e>0] + 7 p.
    Quartz − MirrorLive ≥ 363,346 + 521 n + 7,678 e − 4,097 [e>0] − 6 p.

There is at least one band. When e=0, p=0. When e>0 the last three terms sum to at least 7,678−4,097−6·544 = 317. Thus the two schedules differ by **at least 363,867 setup credits** on every valid stream. This is a claim about these named prices. It covers neither physical performance nor all possible alternative schedules. Charging a complete standalone initialization to MirrorLive and zero to the old comparator leaves at least 272,834 credits. Any enclosing policy must add its own screening, storage and initialization costs.

## Compact storage and startup

A feasible scratch allocation uses 34,560 bytes for the 576 pairs of 30-byte values, 576 validity bytes, 4,096 index bytes, 516 band offsets, 7,710 first-axis weight bytes, 10,240 bytes for 32 vectors of five 64-byte accumulators, 2,720 pending metadata bytes, 128 occupied magnitudes and 4,096 temporary bytes. These add to 64,642 within 65,536. No physical copy of the packed row operands is stored. They are fixed fields viewed at multiplication. The earlier global mask can copy the 14,336 active raw bytes to scratch once and perform the two radix passes there. Release all global scratch except the mask before the contraction. The later projected-mask phase fits 40,970 sum bytes, 4,097 stamps, 4,096 live-list bytes, 1,028 axis-table bytes, 2,720 pending bytes, 160 saved masks and 4,096 temporary bytes. Release these before the unchanged extension, which already permits in-place contraction of the 15,872-byte summary. Public, raw and descriptor reservations stay unchanged. This is a compact implementation model. Python containers are a simulation.

The optional bounded public builder constructs the shared query plan, exact support, power table and extension constants. The finite check includes every public byte against the inherited canonical image. A close approximation alone would be insufficient for the floor assertion. The scratch model needs the image under construction, small schedule arrays and a few 704-bit temporaries. The image occupies the public reservation once. The Python reference independently constructs the original image to compare against it. Offline verification, host setup and physical copies do not belong to this logical startup count.
