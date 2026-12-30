# Prospective three-bit refinement

A direct signed Reserve residual budgets two bits for overflow and sign. Replacing the residual with an index of a width-three interval allows a smaller guaranteed uncertainty at the same byte count. This changes the decoder. The sealed Reserve reader and its claims remain unchanged.

Take a field with \(1\le r\le10\) additional bytes. Write \(B=2^{8r}\), \(f=331+8r\), \(X=\lfloor2^{330}\widehat Y_{480}\rfloor\), and \(T=2^f\widehat Y_{560}\). The [two mean estimates](README.md) differ by less than \(1/6\) of an F330 unit. Store and decode

\[
 C=\left\lfloor\frac{\lfloor2T\rfloor-4BX+B+1}{6}\right\rfloor,
 \qquad H=2BX-B/2+1+3C.
\]

Since \(-1/6<2^{330}\widehat Y_{560}-X<7/6\), the numerator defining \(C\) lies between \(B/3\) and \(17B/3+1\). The latter is below \(6B\) since \(B\ge256\). Thus \(0\le C<B\). Writing the numerator as \(6C+j\) with \(0\le j\le5\) gives \(2(T-H)=j-3+\{2T\}\), so \(-1.5\le T-H<1.5\). The physical mean differs from T by strictly less than half a scaled unit at the largest allowed \(f=411\). Radius 2 is valid throughout. The largest shift argument needs at most \(462+126+412=1000\) magnitude bits. The largest center has magnitude below \(2^{416}\).

For fixed r this refines the box scale by three bits compared with \(328+8r\). Its integer center need not be the floor of the physical mean. The resulting box should be used only as a separate last retry. Existing successful deliveries remain untouched under that rule. The encoder adds division by a small constant and the decoder adds an affine transform. No performance or budget equivalence is claimed.

[lattice.py](lattice.py) tested 1,750 endpoint and bin checks with both signs and all ten widths. The [main controls](lattice.json) and [additional pairs](lattice_optional.json) covered 200 active fields in 88 available boxes. Every physical interval was contained, with all proposed words and votes identical to those of the corresponding Reserve extensions. Each observation records the stream, query, r, f, mask, indices, proposed words and verdict. There was no gain in decisions on these examples. The checks use direct rational means offline and do not constitute a complete serialized implementation or an independent fresh challenge.
