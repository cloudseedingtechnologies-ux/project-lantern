# Independent audit of the three-limb variant

Reviewed `limbs.py` SHA-256 `7be20767e0cce592d4613bcf6ae2edbed7fd72b5dc516b848b9ec41f113b0e19`. Static analysis only, plus synthetic arithmetic checks. No panel data or scores. Assumes the validated seven-bin bank, 64 coordinates and trusted Wide ROM. The new branch covers 0 < |T| ≤ 2^38. Other ticks inherit the last decision of reader211.

## Integer recurrence and error

Set R=2^1950, J=52!·2^5616, X=exp(|T|/2^149). A triple represents x+Ry+R²z. Multiplication by a=j|T| passes the overflow from low to middle to high before the 149-bit shift. The two lower outputs concatenate disjoint bit ranges. Each coefficient added at the top contains a common factor 2^1716, so at full scale every insertion is a multiple of 2^5616. Before zero-based step i there are at least max(0,5616−149i) trailing zeros. This gives 3,977 at i=11 and 2,040 at i=24, justifying the omitted middle and low multiplies.

Without floors the recurrence gives the degree-52 Taylor polynomial at scale J. With r=j|T|/2^149 < 2^-107 for j=0…12,

    0 ≤ J X^j − Wⱼ < 1/(1−r) + 2·2^5616 r^53 / 53 < 9/8.

The bounds sum downward rounding errors and twice the first omitted term. The constant W₀=J is exact.

## Nearest words and sign

H=W shifted right 3,620, and 2^1260 H+L=W shifted right 2,360. Each has downward error below 9/8 at its own scale, and L₀=0. For either adjacent sum b, Σ|2Nⱼ−bDⱼ| ≤ (4+1/128)2^293. Hence 2^296 covers either slack error. The larger high slack is at least the denominator, itself ≥2^2221. An identity tie retains the even rank. Otherwise the refined signed slack at a close edge is the signed high gap times 2^1260 plus the six low products. Within the error gate it forces HOLD. Beyond it, an opposite sign moves one rank. The following boundary is at least twice the denominator away from the first, so another correction is impossible. Negative ticks reverse the bins.

The full margin uses every limb. Since Σ|fⱼ| < 2^601, the error in Q=Σ fⱼWⱼ relative to J f(X) is below 2^602. Arithmetic right shift normalizes signed carries and leaves a,b in [0,R), with Q=a+Rb+R²c. The tests are exactly Q ≥ 2^602 and Q < −2^602. The negative test is conservative at equality. A zero polynomial has exact zero margin. Delivery and rejection both require the nearest proof.

## Packing, width and work

For B=2^608, pair adjacent slopes as N₂ᵢ+B N₂ᵢ₊₁. The packed Gram coefficient at pair degree j contains contributions at ordinary degrees 2j, 2j+1 and 2j+2. Extract two centered fields and add the remaining signed carry to the next coefficient. Each ordinary Gram coefficient, including partial sums, is bounded by 64·(2^293)²=2^592 using the per-coordinate 1-norm. Projections fit 433 magnitude bits. Both are safely inside half a field. The unpacked formula gives −99||N||²+200D N·Z−100D²||Z||² with coefficient 1-norm at most 399·2^592 < 2^601.

Full W uses 5,842 bits across three limbs. Its top has 1,942 bits. Even a limb times 12·2^38 plus carry fits 1,993 bits. The high numerator, adjacent product and slack fit 2,515, 2,516 and 2,517 bits respectively. The refined slack fits 1,557 bits. Packed Gram accumulation stays below 2^1813. Each margin accumulator is bounded by 2^601 R before carries, and fits 2,552 magnitude bits after carries.

| Deep branch, all coordinates active and flipping | Products | Adds/subtracts |
|---|---:|---:|
| Coefficient chain and 12 weights | 1,492 | 1,428 |
| Denominator | 7 | 6 |
| 64 rows at 37 and 42 each | 2,368 | 2,688 |
| Unpack and carry | 0 | 36 |
| Margin coefficients | 83 | 56 |
| Three signed accumulators and normalization | 39 | 41 |
| **Meter bound** | **3,989** | **4,255** |

Each nonconstant weight uses 1+52+40+27 products and 52+40+27 adds. Charging the diagnostic height sum raises the additions to 4,267. Under the inherited counting rules the maxima across mutually exclusive branches remain **4,414 products, 4,502 adds, 64 divmods, 2,555 magnitude bits**.

A logical scratch schedule uses 75 × 320 + 512 = **24,512 bytes**. Pack the 52 positive factorial coefficients without their common shift, using 29 bytes each in five slots. Restore the shift on read. Reserve 21 slots for seven triples, 14 for H and L, seven for Gram, four for projections, one for norm and one for the denominator. Including the table this leaves 22 slots for the current coordinate and temporaries. Stream columns from the bank. Reuse H and L storage for f and stream weights 7…12 individually. No new ROM table is needed. These figures assume a packed implementation with reuse, independent of Python object storage.
