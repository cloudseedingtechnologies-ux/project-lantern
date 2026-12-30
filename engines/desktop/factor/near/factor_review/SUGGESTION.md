# Separate mathematical suggestion for a later comparison

This bound assumes the same F498 active coordinates, inclusive Euclidean 10% limit, radius two, at most four lanes, integral nearest levels, correct sealing and \(U=2^{498}\). The candidate and all score tables retain 1073. No alternate implementation or measured gain is claimed.

A sufficient single threshold for both decisions is **881U**. Write \(x_i=|X_i|\), \(e_i=10(x_i-z_i)\), \(z_i=m_iU\), \(d_i=|e_i|/10\) and \(A=\|e\|^2-\|x\|^2\). Then \(\|e\|\le10U\) and \(\|e\|_1\le20U\).

For \(A>881U\), \(\|x\|\le10U\). The original strict lower score \(L=\sum_i(100\max(0,d_i-2)^2-(x_i+2)^2)\) satisfies
\[
 A-L\le400\sum_i d_i+4\sum_i x_i+16\le880U+16<881U.
\]
Thus \(L>0\).

For \(b=-A\ge881U\), \(\|x\|\le\sqrt{100U^2+b}\). The original maximum corner score is
\[
 A+\sum_i(4|10e_i-x_i|+396)
 \le-b+800U+8\sqrt{100U^2+b}+1584.
\]
This upper bound decreases with b since the derivative is \(-1+4/\sqrt{100U^2+b}<0\). At \(b=881U\) the square root is less than \(10U+45\). Hence the score is below \(-U+1944<0\). The original nearest words pass. Either shortcut would agree with the exact original decision. The remaining region would still require paid verification.
