# Trim32S. Independent specification for retrospective challenge repair

Under the same contract as Trim32, recover space in the ordinary addresses. Preserve the Trim32 word option. This is a separate unapproved research reader. It has no information about subsequent requests when built. All data come from raw rows, the same public ROMs and geometry. No offline decisions.

Port32 and Trim32 define the mask, flags, base width W, scale F, active lane count a, mark count n, growth cap G=min(15,H-W), ordinary byte stride and M=n*a marked fields of minimum prefix length b. Use the same Q250 (W≤13, H=13) and Q480 (W≥14, H=42) rule. Keep the identical field prefixes and the signed floors in increasing address and active lane order. L0 is the original mark payload start, d0 is the exact Trim32 byte gain.

## Wire

For U=(32-n)*a ordinary fields in the same order, take the original Port32 18-bit codes. Let v=(code & 131071). Store two ceil(U/8)-byte little-endian bitmaps, first the positions with v=1, then sign bits for every field. Pack remaining v values, 17 bits each, in order with consecutive little-endian fields into ceil(17*(U-popcount(map1))/8) bytes. Bits not assigned must be zero. The compressed block starts at byte offset 7. L1=7+compressed block length. Compute

    d1 = max(0, min(G, floor((512-L1-M-sum b)/M)))

when M>0 and zero otherwise. Choose S mode only when d1>d0. Otherwise store the original Trim32 packet exactly, without an S flag. In S mode set bit 7 of the first byte of the header, low 6 bits remain n and bit 6 stays zero. Store d1 in place of d0 in the high nibble of the mask byte. Marked section remains Trim32 including the b table and each b+d1 signed little-endian integer from unrounded sums. Ordinary, marked, zero fill all fit the same 512-byte record. From the lengths alone recover d0 and the previous payloads by prefix truncation and ordinary expansion. Never accept a noncanonical encoding.

## Queries

Ordinary numeric kernel identical. For marks use either of two schedules.

1. Sequential. Run F, F+8d0 and F+8d1 in increasing order, removing duplicates, stop at the first conclusive verdict. Trace and charge all attempted stages. A disabled extension reverts to the original prefix just as in Trim32.
2. Guarded. On any mark with d>0 and no half-integer among the original F centers (in least BF16 units), run only the highest available precision. Execute the exact original sequence otherwise. On d=0 the original path is unchanged. Require the same actual words for every successful lower-resolution delivery. Numerically charge the test of the original F values for an exact half-integer using all active lanes. Signed zeros canonical. No advance rounding decision or tie bit stored.

The half-integer test acts only on centers. Marked centers have magnitude less than 17 in least BF16 units. All finer centers lie in [X/2^F, (X+1)/2^F). Without a base half-integer, nearest even is the same throughout that half-open cell because all midpoints are multiples of 2^-F. The finer intervals are contained in each earlier interval. For a fixed projected vector the positive corner test stays true on a subset. The componentwise distance lower bounds used on a negative call do not decrease, while the coordinate magnitude upper bounds do not increase. Therefore the strongest-only verdict is safe on this branch at a full budget. Exact ties take the sequential path. Early debits, including a failed wide surcharge, use the same cap and denial rules. No guarantee at a smaller budget is implied for the guarded schedule.
