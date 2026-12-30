# Cost and width argument for the frozen Refill498 path

This is a mathematical argument about the submitted [reader](../refill/refill.py) and the corrected tariff on valid, properly initialized records. The frozen definition has digest 538b87864bfa744ce25587c4b2ad6409c50c9917f7d154f1e7a93c98d0f41ac6. Earlier variants, other schedules and arbitrary byte strings are outside this claim. The numerical contract is [here](../refill/SPEC.md). Logical storage is counted at fixed widths. The interpreter and the offline evidence collectors use their own working memory.

## 1. The exact largest suffix is 1,884 bytes

There are 257 implicit key positions. Charge one count byte each. For count \(n>0\), let \(b=8+\operatorname{bitlength}(n)\), and let the remaining length be

\[
 p(n)=\lceil b/2\rceil + 2\,{\bf1}_{n\ge255},\qquad p(0)=0.
\]

The four signed fields fit since \(128n<2^{b-1}\), including positive and negative endpoints. Every legal count satisfies \(12p(n)\le68+n\). One need only check the left ends of the constant pieces, namely \(0,1,4,16,64,255,256,1024\). [bounds.py](bounds.py) also checks every integer from 0 to 2,048. Equality holds precisely at 4 and 16. Hence

\[
 257+\sum p(n)\ \le\ 257 + \frac{257\cdot68+2048}{12}=1884.
\]

Use 85 positions of count 16 and 172 of count 4. This saturates the bound. [coverage.py](coverage.py) exhibits this geometry with an actual marked address for every signed query and every nonempty set of active lanes. The tail leaves 164 bytes free in four records. The reader fetches all four on a retry, irrespective of this unused space.

## 2. Magnitudes and signed division

Use \(B=2^{328}\), \(Q=B^2\) and \(t=|q|/512\le 1/32\). Each constant is \(\lfloor Q e^t\rfloor\). All 16 floors are checked independently using the exact rational sum through degree 96 and twice term 97 as a strict tail bound. The submitted directed degree-144 construction works at scale \(2^{704}\), where the scaled tail is below one. Its Horner values are below twice that scale by induction, since each step multiplies by at most \(1/32\), with outward rounding. Splitting at 352 bits leaves at most 353-bit multiplicands against the small query. The recomposed product is below \(2^{709}\). This allocation is separate from the inherited offline ROM generation.

Every weight stays in \([Q,Q e^8)\subset [2^{656},2^{668})\), because each step is at least \(Q\), each floor loses only nonnegative mass and there are 256 steps. The bound \(e<11/4\) follows by summing through degree three then bounding the remaining series by \(5/(4\cdot24)\). Write \(w=aB+b\) and step \(=cB+d\). Then \(a<2^{340}, c<2^{329}\) and both low limbs are below \(B\). The scaled step is exactly

\[
 ac+\left\lfloor\big(ad+bc+\lfloor bd/B\rfloor\big)/B\right\rfloor.
\]

The discarded remainder of \(bd/B\) is smaller than one and cannot carry into the outer integer quotient. Each limb product needs at most 669 magnitude bits. The cross sum is below \(2^{670}\). Both accumulated limbs are narrow. The sum of absolute per-key contributions before weighting is at most \(2048\cdot128=2^{18}\) for a lane and \(2^{11}\) for count. Thus the high and low sums are respectively below \(2^{358}\) and \(2^{346}\) in magnitude. Recombination gives mass \(2^{667}\le D<2^{679}\) and every signed sum satisfies \(|N|<2^{686}\), \(|N|\le128D\).

Define \(y=N2^{312}\), \(k=\lfloor y/D\rfloor\), \(r=y-kD\). Then

\[
 \left\lfloor\frac{2^{624}N}{D}\right\rfloor
 =k2^{312}+\left\lfloor\frac{2^{312}r}{D}\right\rfloor,\qquad 0\le r<D.
\]

This identity handles both signs. Shifts into the divisions give fewer than \(2^{998}\) and \(2^{991}\) in magnitude. As \(|k|\le 2^{319}\), its magnitude length is at most 320. The split mass limbs need at most 351 and 328 bits. Both products against k have at most 671 magnitude bits. The two signed recomposed terms have the same sign, so intermediate absolute values do not exceed \(|kD|<2^{998}\). Nothing forms the unsplit \(N2^{624}\) inside the reader.

## 3. Why the last gate stays within width

In least BF16 units a marked Q250 mean has magnitude below 16. Each exact Q250 weight before flooring exceeds \(2^{244}\). The expression for a normalized-mean difference, centered at the approximate mean, bounds the absolute coordinate change by \(2^{134-244}=2^{-110}\). Relative losses in the final step power are below \(512/Q\). Each of 256 steps contributes at most one relative unit from its increment and one from its product floor. All powers before scaling are at least one. The same mean-difference identity gives an absolute error below \(2^{134}512/Q=2^{-513}\) from the physical mean. The latter estimate suffices even without a covariance improvement.

Consequently, the final center \(C\) obeys \(|C|<17\cdot2^{498}\), including one unit of signed flooring. Radius two encloses the true scaled coordinate. At this magnitude the grid spacing is \(2^{498}\), so the rounded magnitude \(z\le17\cdot2^{498}\). All positive and negative gate factors have fewer than \(2^{509}\) in magnitude. For example,

\[
 \left|99|C|-100z\right|+198 \ \le\ 1700\cdot2^{498}+198 <2^{509}.
\]

The other factors \(10z,\ 10\max(0,||C|-z|-2),\ |C|+2\) obey the same bound. Summing four squares gives less than \(2^{1020}\), including partial sums. The coefficient multiplications are narrow under the tariff as well. For example the length of \(10z\) is at most 506, and adding the length of 10 yields at most 510. All ordinary and earlier marked gates have strictly smaller general width bounds. The ordinary radius is at most \(2^{128}\), and the center magnitude is below \(2^{137}\). Earlier marked fractions are at most 330, with center magnitude below \(18\cdot2^{330}\) by the earlier Q250 and Q480 enclosure bounds in the [Port32 audit](../port_audit/README.md).

The mark restriction is essential to this argument. Shifting a general large mean to 498 fractional bits and passing it to this gate can exceed its arithmetic limits. The submitted code dispatches from a properly sealed marked summary. A correctly generated ordinary address cannot reach the extension because the inherited ordinary proof already settles that address at full budget. A budget refusal returns immediately.

## 4. Charged arithmetic

The base price is one except for multiplication (2), floor division (8), ROM fetch (4) and integer square root (64, unused). The wide surcharge is **two** if any input has more than 511 magnitude bits, or for multiplication if the sum of the operand lengths exceeds 511. A shift from a small operand to a wide result can itself cost one. Its downstream wide use is charged. Only binary extrema occur here. Control, indexing, packing and structural sign decoding follow the parent convention. The reader additionally pays per-key tests for occupancy and escape and arithmetic for the field width.

The [gate](../../halo/arithmetic.py) has a positive common part with a multiply, four shifts, four bit tests and one comparison. The comparison may be wide, giving 13. Per active lane it has at most two absolute values, one length, four subtractions, one maximum, one right and five left shifts, five multiplications, seven additions, one bit test and four comparisons. This is 36 base units. Only the two squares and the two sums require possible wide charges there, giving at most 44 per lane. The positive test thus costs at most \(13+4\cdot44=189\). The negative common part costs at most five including its comparison. Per lane the two subtractions, absolute value, maximum, three multiplies, three additions and comparison cost 14 plus up to eight for width. Both tests together cost at most \(189+5+4\cdot22=282\).

| Block | Upper debit | Reason |
|---|---:|---|
| Guarded marked preparation | 25 | 5 for scale, 3 for the tie setup, 8 for four lanes, 9 for three offset scales |
| Guarded votes | 846 | At most three gates |
| Count decoding | 1,028 | 257 times two comparisons and at most two width operations |
| Query and ROM | 6 | Absolute value, sign comparison, one fetch |
| Split increment | 6 | Two wide operations |
| Advance power | 9,472 | 256 times four multiplies, three additions, three shifts and one mask, all charged wide |
| Weighted sums | 7,710 | At most 257 occupied keys, five fields, two limbs, three narrow units |
| Merge sums | 20 | Five narrow shifts and up to five wide additions |
| Split mass | 6 | Two wide operations |
| Ratio | 180 | Four lanes, each with four shifts, two divisions, two products, two additions, one subtraction and at most nine wide charges |
| Final vote | 282 | Both tests |
| **Total** | **19,581** | **4,995 below the limit** |

In the ratio, the final shift of k is narrow because k has at most 320 bits. Its addition is narrow because for a marked ratio \(|k|<2^{191}\) and the residual quotient has at most 312 bits. The ordinary path costs at most 21 preliminary units and one gate, for 303 total. The extension has no retry of its own. The reader uses at most four positive gate attempts with associated strict checks, five records including the root and zero raw pages. Even treating both tests as separate calls gives at most eight. One complete cold read transfers 2,560 record bytes plus 83 bytes from the public table. Routine queries require only the first 512 bytes. This is a cap argument, without any guarantee that all possible inputs have a conclusive result.

## 5. Working storage

A sufficient logical scratch plan is given in [bounds.py](bounds.py). During construction the grouped rows use 6,168 bytes at six 32-bit fields per key, the even/odd workspace 5,632 at eleven fields per pair and the survey 10,240 for five 64-byte quantities per address. There are at most 128 live marked fields at 64 bytes each. Allow 96 temporaries at 128 bytes each plus 8,192 each for assembly and control. Total 58,904. Grouped sums can use a dense table in key order. Pair data use the parity identity with 256-bit constants. The paired numerators need at most 275 bits. Q480 products and shifted marked numerators remain below 974 bits by the parent argument. The unused ordinary codes, bitmaps, payload and growth arrays all fit the assembly allowance. Write summaries into the separately reserved packet buffer.

The query can use 2,560 bytes for fetched records, 5,140 for expanded counts and values, 160 temporaries at 128 bytes each, four trace slots at 1,024 bytes each and 8,192 for control. This is 40,468 bytes. In particular the ten limb sums, five merged sums, active centers and gate terms, local products, four steps of trace metadata, counters and mask storage are bounded lists. These two phases are sequential. The common logical allocation is therefore unchanged at \(69,649+15,872+20,480+65,536+128=171,665\) bytes. The constants at offsets 65,280 through 66,607 occupy previous ROM padding.

This is a feasible packed workspace plan. The Python interpreter creates objects, caches and temporary copies. The offline ROM constructor also calls the earlier direct generator, which uses wider intermediates. The [bounded alternative](../price_audit/bounded_rom.py) reproduces those earlier constants before parity packing if the same width requirement is imposed offline. Neither heap usage nor throughput is inferred from these bounds. No benchmark of a deployed device is claimed.
