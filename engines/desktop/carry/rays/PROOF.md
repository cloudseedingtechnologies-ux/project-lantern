# Projected exceptions under an exact relative gate

This is a mathematical argument for the stated synthetic model and trusted, verified records. It is not formal program verification. See ../proof_review/proof.md for the basic rectangle gate, ../stride_proof/REVIEW.md for the signed-factor bounds, ../rays_review for independent numerical replay, and margins.py for rational inequalities.

## 1. When a direction deserves attention

Each row contributes a key $p=(x,y)$, a vector $v$ and a count of one. Each component is an integer between −128 and 128. Let $V_p$ be the signed sum at a key. For $q=(a,b)$ write $t=q\cdot p$ and let $N=\sum_p V_p\exp(t/512)$ and $D=\sum_{\rm rows}\exp(t/512)$. The output is $y=N/(128D)$. Use four actual BF16 words $z$. The rule is $100\|y-z\|^2\le\|y\|^2$.

For each channel define the homogeneous moments
\[
 H_{d,j}(a,b)=\sum_p V_{p,j}(ax+by)^d.
\]
Find the first degree through 22 with a nonzero polynomial and use the first such channel. If none exists the extension keeps the base path. If a direction has higher vanishing order than this first degree, the chosen polynomial must be zero there. The converse can fail for another channel. This is a safe search filter. A nonzero homogeneous polynomial of degree $d$ has at most $d$ projective roots. Set $a=1$ for finite slopes. If the missing vertical line is a root, the univariate degree drops by at least one.

The method works on the 160 primitive integer directions of 1-norm at most 16 up to simultaneous sign. A direction with primitive norm $h$ contributes $2\lfloor16/h\rfloor$ signed requests. Exact-zero directions are detected separately by projected integer aggregation. In fact, a projected numerator at any nonzero multiple is zero exactly when all its grouped coefficients vanish, by transcendence of $\exp(1/512)$. The receiver only needs the forward implication to return zero. The other implication licenses a finite nonzero witness before strict exclusion.

The new storage is enabled for the dense mode 3 in Subspace. The normal root occupies at most 15 records. Its eight spare header bytes encode a count and at most seven primitive direction identifiers. Summary records 16 through 31 are available. When $1\le d\le7$, RayBank has room for **all** affected directions and both signs of each multiple because the seven highest multiplicities sum to 126. Their 64-byte entries use at most 8,064 bytes of the free 8,192. When $d>7$ only a prioritized subset is protected. This reasoning does not classify any direction outside the protected set.

## 2. Two ways to retain the missing information

For a selected primitive direction $u$, let $S_j=\sum_{u\cdot p=j}V_p$. For every legal integer multiple $q=mu$ the numerator is exactly $\sum_j S_j\exp(mj/512)$. Project stores one representative point per nonzero $S_j$. A representative just has to project to $j$. The original counts are kept in a separate common mass approximation.

Relift attempts a more useful geometry. Let $j_0$ be the least active exponent, $g=\gcd_j(j-j_0)>0$. Find lattice vectors $p_0,d$ with $u\cdot p_0=j_0$ and $u\cdot d=g$, keeping all points $p_0+(j-j_0)d/g$ inside the legal box. A sufficient endpoint test follows from linear interpolation. This puts the same polynomial on a line, where products of signed differences can become visible again. No new approximation has entered. The reconstructed polynomial is valid **only** on that direction and its multiples. The checker expands the stored factors, projects again and compares every signed integer coefficient with physical rows. It checks all mass fields separately.

Slots 16 to 25 hold at most seven short projected summaries, each limited to eight physical slots. Slots 26 to 31 hold the 2,610-byte degree-22 mass summary. Reading slot 1 and at most 8+6 additional slots respects the physical limit. Crossing a virtual 512-byte boundary does not excuse a physical read. Failed gates and dispatch comparisons also count.

RayBank uses a different tradeoff. At construction it aggregates the counts and four signed channels at every projected position of a selected direction and evaluates the sums for every legal multiple. It stores five directed aggregate fields per query, no answer words and no decisions. On a hit it fetches one addressed record in addition to slot 1. The rest of this note proves a margin for this path. Its preprocessing costs must be reported separately.

## 3. Accuracy of a 64-byte entry

Temporarily multiply $D,N$ by $Q=2^{344}$, leaving the output unchanged. Put $M=\|N\|_2$. For each exponent the split-table central weight has absolute error at most 29 in these units, by the floor argument in ../proof_review/proof.md and independent verification of all 4,097 grid points. Thus mass and per-coordinate errors are at most $e_D=59392$ and $e_N=7602176$. Projecting before summation cannot increase these bounds.

$D>2048Q/55=:D_{\min}$ and $D<2048\cdot55Q$. The central mass is below $2^{361}$ and each signed central numerator magnitude below $2^{368}$. Round the central mass down to a multiple of $2^{261}$. Store its unsigned 100-bit quotient. With $p$ the maximum of zero and the largest numerator magnitude bit length minus 99, store each signed central numerator rounded down in units of $2^p$. The quotient fits a signed 100-bit field and $p\le269$ fits nine bits. This takes 509 of 512 bits. The box radii are $2^{261}+e_D$ and $2^p+e_N$. Numerator clipping to $\pm128D_{\rm hi}$ preserves truth.

Let $T=2^{126}N/D$, the output in units of the minimum positive subnormal. Set $\alpha=2^{-87}$ and $\beta=2^{-95}$. The full mass width divided by $D$ is below $\alpha$. For
$M\ge M_0=D/2^{128}$, the Euclidean norm of the four full numerator widths divided by $M$ is below $\beta$. Indeed
\[
 2^p\le 1+2^{-98}(M+e_N),\qquad
 {4(2^p+e_N)\over M}\le 4\left({1+e_N\over M_0}+2^{-98}\left(1+{e_N\over M_0}\right)\right)<\beta .
\]
For $0<M<M_0$, the same bound holds in absolute units $\beta M_0$. Every possible component is then below the half-subnormal threshold used by the small-value test, since $1+\beta<2(1-\alpha)$. An all-zero vector is a nearest output and misses by 100%. The nonzero flag is essential.

## 4. Sufficient separation on selected records

Assume $M\ge M_0$. Write $m=\|T\|\ge 1/4$, $\eta$ for optimum BF16 relative error and $\rho=(\alpha+\beta)/(1-\alpha)$. Every normalized point of this box is within $\rho m$ of $T$, including the normalized midpoint $\widehat T$. The proposal is a nearest vector to $\widehat T$ among BF16 words in the cube. For any normalized box point $T'$ its distance to this proposal is at most $(\eta+3\rho)m$, while $\|T'\|\ge(1-\rho)m$. The exact rectangle gate therefore accepts if $\eta\le 1/10-(3+1/10)\rho$.

For exclusion use $d=D_l+D_h$, $t=D_h-D_l$, $\delta=t/d\le\alpha$ and $A_i=2^{126}(N_{l,i}+N_{h,i})$. Write $p_i=|A_i-dz_i|$ for the nearest proposal in subnormal units. For any admissible vector $z'$, $|A_i-dz'_i|\ge p_i$ and $d|z'_i|\le |A_i|+|A_i-dz'_i|$. Consequently the quantity used in strict() divided by 10 and by $d$,
\[
 L_i={\max\{0,p_i-2^{126}(N_{h,i}-N_{l,i})-\lceil\delta(p_i+|A_i|)\rceil\}\over d},
\]
is a valid coordinatewise lower bound on $|2^{127}N_i-2Dz'_i|/d$. Let $V_i=2^{127}\max(|N_{l,i}|,|N_{h,i}|)/d$. Thus $10\|L\|>\|V\|$ suffices to exclude every vector. A candidate outside the cube can only improve by clipping to the representable endpoints.

To show when the test fires, $\|p\|/d$ lies between $(\eta-\rho)m$ and $\|\widehat T\|\le(1+\rho)m$. Subtracting the width and variation penalties and at most $2/d$ for the four ceilings gives
\[
 \|L\|/m\ge\eta-\rho-\beta/(2-2\alpha)-2\alpha(1+\rho)-8/D_{\min},
 \qquad \|V\|/m\le(1+\beta)/(1-\alpha)=1+\rho .
\]
The strict margin this requires is below $2^{-85}$, as is the acceptance margin. Hence **every selected record with $|\eta-1/10|\ge2^{-85}$ is decisive** under the stated assumptions and full budget. The threshold stays exactly $1/10$. This conditional statement neither covers unselected directions nor rules out tighter boundary holds. Run python3 -IBS rays/margins.py for the exact rational comparisons.
