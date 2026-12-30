# Extract the cancellation before approximating the sum

Lantern × Evidence Engine 2.4 • CPU research draft, 28 December 2026

## Scope

There are sixteen pages of 128 rows. A row contains an integer scalar key and four signed integer value ticks, each in $[-128,128]$. Query tick $q$ is integral, $1\le |q|\le16$. The returned vector $z$ has four actual BF16 words. For $X=\exp(q/512)$, define counts and signed sums $n_k,S_k$, then

$$D=\sum n_kX^k,\quad N=\sum S_kX^k,\quad y=N/(128D).$$

All results assume correctly constructed, bound summaries. Checksums and layout checks alone cannot prove that assumption. We recheck the frozen roots from the raw rows. The exploratory local version receives a weaker post-hoc check.

## Why a difference helps

The common subtraction $X^k-X^{k+1}=X^k(1-X)$ is well conditioned if the small factor is isolated first. This extends to high differences in any value column. In one column let $c_j$ be the coefficient at key $j-128$, $0\le j\le256$. Include all counts in the denominator column even where the signed values vanish. Put $P(u)=\sum c_j u^j$. If the total is zero, set $b_j=\sum_{i=0}^j c_i$ and drop the last, zero sum. Subtracting adjacent coefficients proves

$$P(u)=(1-u)\sum_{j=0}^{\deg P-1} b_j u^j.$$

Iterate on the quotient. A nonzero total stops division immediately. An identically zero input gets a separate flag and the exact interval [0,0]. The sealed exponent $p$ minimizes $\|b\|_1/31^p$ among the candidates reached, preferring the lower order on ties. Stop at 13 or before a quotient norm exceeds $2^{30}$. This rule affects cost and tightness alone. Indeed $|1-X|\le1/31$ by $e^t\le1/(1-t)$ for $0\le t\le1/32$ and reflection. At order p the exact contribution is

$$X^{-128}P(X)=(1-X)^p\sum_j b_j \exp((j-128)q/512).$$

Merge the original histograms componentwise using the v2.3 key shards. One 512-byte root replaces the former root. Slots 8 through 15 remain available as an exact key histogram for the X fallback. Factor and quantize only after merging. Two rounded roots cannot in general be merged by adding their stored moments. A change to a row may require rebuilding the global root.

## Bytes and directed error

For each nonzero quotient let $a=\lceil\log_2\|b\|_1\rceil$. With $k=j-128$, store

$$C_\ell=\left\lfloor 2^{38-a}\sum_j b_j(k/128)^\ell+1/2\right\rfloor,\qquad \ell=0,\ldots,18.$$

The input sum here uses exact integers before the single quantization. Each magnitude is at most $2^{38}$. Five columns of two one-byte fields and nineteen signed five-byte fields occupy $5(2+19\cdot5)=485$ bytes. The remaining 27 bytes are zero. A nonzero count column always has $p=0$. For degree $m=18$ (or $14$ for controls), use

$$V=2^{a-38}\sum_{\ell=0}^m C_\ell (q/4)^\ell/\ell!,\quad W=4^m m!.$$

In units of $2^{a-38}$, coefficient quantization costs at most $e^4/2<28$. For example, bound the tail starting at order 13 by its first term times $7/5$ to obtain $e^4<55$. For $r=|q|/4\le4$, the tail ratio after the first omitted term is at most $4/(m+2)$. A sufficient symmetric half-width, in the same units, is

$$E_m=28+\left\lceil 2^{38}c_m\,r^{m+1}/(m+1)!\right\rceil,\quad c_{18}=5/4,\quad c_{14}=4/3.$$

Evaluate the polynomial by scaled Horner with denominator W. Convert $V\pm 2^{a-38}E_m$ to the Q192 grid by outward integer division. For every extracted factor multiply by the interval for $1-X$ using the shared Q128 exponential table, rounding both endpoints outward after each product. Signs are fixed for nonzero q. Directed multiplication handles negative quotient intervals. A Q192 workspace and a Q128 table are distinct choices. This comparison fixes memory, operations and width limits. It permits internal rearrangement of precision.

For a width check, $W<2^{89}$. The scaled Horner numerators are bounded by $55\cdot2^{38} W$ using the corresponding shorter factorial sums at each step. Including error and shifting by at most 184 still fits a signed 512-bit slot. Q192 quotient endpoints have magnitude below $2^{230}$ and products before rounding with Q128 exponentials below $2^{365}$. Even allowing $2^{237}$ for a translated endpoint, the lifted gate terms use under 400 magnitude bits and their squared sums fit 1,024 bits. The query meter checks each executed integer result against the 1,023 magnitude-bit cap. A streaming implementation can reuse histogram space per column and keep only two coefficient vectors, a moment accumulator and the current power during sealing. A potential next prefix uses sums of at most $2^{30}$ in magnitude. Audits, Python objects, the recorded traces and table construction are separate from the logical resident state.

## The gate on delivered words

For a positive lower bound on D expand both sides and complete the square. Exactly

$$100\|y-z\|_2^2\le\|y\|_2^2\quad\Longleftrightarrow\quad
\|99N-12800Dz\|_2\le1280D\|z\|_2.$$

The left norm minus the right side is convex in $(N,D)$. Test both endpoints of D and maximize each squared coordinate separately over its two endpoints. This covers the 32 vertices. All BF16 words are lifted exactly using $2^{133}$. Equality passes. For $y=0$ the only acceptable delivery is zero. The word proposal uses the box center ratio and is tested after rounding. A successful proof does not imply nearestness. The separate difference audit established nearestness only for its 32 fresh high-order cases. A HOLD makes no infeasibility claim.

The 15th-order negative control uses signed coefficients of $(X-1)^{15}$ split into ticks of magnitude at most 128 at keys 0 through 15. Pad with zeros at key zero. At $q=1$, $0<y_1\le511^{-15}/(128\cdot2048)$, and $1.1 y_1<2^{-133}$. Neither zero nor any nonzero BF16 vector qualifies. A13 abstains in this separate control.

## Translation after the frozen experiment

For each nonempty quotient take $h=\lfloor(k_{\min}+k_{\max})/2\rfloor$ and $b=\lceil\log_2\max(1,\max |k-h|)\rceil$ on the support. Store a signed two-byte h and one-byte b. Replace k by $k-h$ in the moments, retaining the denominator 128. Multiply the Taylor tail term before ceiling by $2^{-19(7-b)}$, retaining the full 28-unit floor. Multiply the resulting interval by an outward interval for $\exp(qh/512)$ after restoring the difference factors. The table index satisfies $|qh|\le2048$. The translated layout is 500 bytes within the original padded slot. It spends more divisions for separate column tails. The repair is exploratory and needs an unseen panel and separate seal validation.

## Limits

This certificate is sufficient under the specified scalar grid and sealed representation. Nonzero coefficient totals can leave nearly cancelled sums unprotected. Translation helps concentrated supports. It cannot remove the BF16 spacing obstruction, a broad support, or the cost of deriving these summaries from a high-dimensional key space. No general flat-inference guarantee follows.
