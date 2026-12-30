# Streaming outside the fixed seven-bin cap

These are separate proofs using equal logits. Each row contains a freely chosen $d$-vector, the target is the row mean and the error test is inclusive 10% in Euclidean norm. The [main note](README.md) defines which channels count as retained state. The present examples allow a known final horizon $n$, a free clock, and a query known at the start. For $n\le65536$ they embed directly in v2.9 with $T=0$, $a_i=0$, slope zero, unit counts and zero-padded dimensions up to 64. Larger $n$ belongs to a distinct model with the count cap lifted.

## 1. Cancellation, with and without a promise

Astra’s exact anchor example is correct. With $|j_i|\le60$, a lane storing $\sum_i2^{j_i+60}$ as an unsigned integer needs $121+\lfloor\log_2 n\rfloor$ bits at its worst input. This calculation alone does not constrain a different encoding. The following bounds apply to arbitrary deterministic one-pass encodings.

Let $m=\lfloor n/2\rfloor$ and take row entries in $\{-1,0,1\}$. At the common cut after $m$ rows, every signed sum $J\in[-m,m]^d\cap\mathbb Z^d$ is attainable. Coordinates can use different schedules in the same rows. The suffix of sum $-J$, padded with zeros, leaves sum zero from $J$ and a nonzero sum from any $K\ne J$. If zero targets must receive an answer and all answers must be sound, a zero answer there distinguishes the prefixes. This gives $(2m+1)^d$ states, strengthening the $(m+1)^d$ count from binary prefixes.

**A caveat.** At $n=2^{134}$, a lone 1 among zeros produces half the least positive BF16 subnormal, so mandatory accurate BF16 delivery for every stream is impossible. Underflow can invalidate an argument based on obligations on infeasible targets. Also, a feasibility bit alone need not distinguish a feasible zero from a feasible nonzero.

For $2\le n\le2^{130}$, the same signed state bound holds even if accuracy and delivery are required **only for feasible nonzero targets**. Every nonzero coordinate in this construction has magnitude at least eight minimum units. The nearest BF16 coordinate has relative error at most $1/16$ in the subnormal range and $1/256$ in the normal range. Thus every nonzero witness is feasible.

For a pair $J,K$ orient one differing coordinate so that $J_i<K_i$. Use the same suffix sum on both sides.

* If $J_i>-m$, use $-J+e_i$.
* Otherwise if $K_i<m$, use $-K-e_i$.
* At the opposite extrema use $-J$ with suffix coordinate $i$ replaced by zero.

All suffix coordinates fit in $[-m,m]$. Both resulting pivots are nonzero. Write $L=\|K-J\|\ge1$. In the first two cases one final sum has norm 1 and the other has norm at most $1+L$. In the last case $L\ge2m$, one has norm $m$ and the other at most $m+L$. In every case the sum of the norms is at most $3L$, so 10% balls do not intersect. Division by $n$ preserves separation. At $d=64,n=65536$ the state lower bound is **1,025 bits**.

## 2. Unbounded lengths and nonnegative BF16 values

For fixed $d\ge2$, even when the machine has no obligations on zero or infeasible targets, at least $(\lfloor n/(80d)\rfloor+1)^d$ states are required. This is a $d\log_2 n-O_d(1)$ bit lower bound. All inputs use **only six BF16 values**. This proof uses exact threshold behavior. It does not establish uniform positive slack as $n$ grows.

Work in minimum subnormal units. Use the alphabet $0,1,2,3,4,5$ independently per coordinate. Let $m=\lfloor n/(80d)\rfloor$. If $m=0$ the claim is trivial. Prefixes of $m$ rows with values 0 or 4 generate independent totals $J_i\in\{0,4,\ldots,4m\}$. For any distinct pair permute axes and order the pair so $K_1-J_1=\delta=\max_i|K_i-J_i|\ge4$. Put $t=\delta/n\le1/(20d)$, $b_i=(J_i+K_i)/(2n)$ for $i\ge3$ and $Q=\sum_{i\ge3}b_i^2\le1/(400d)$.

For $z_k=(k,3,0,\ldots,0)$, $k=4,5$, define $F_k(y)=100\|y-z_k\|^2-\|y\|^2$. Direct substitution gives $F_4(c)=F_5(c)=0$ at

$$
 c=(9/2,\alpha,b_3,\ldots,b_d),\qquad
 \alpha=\frac{600+\sqrt{1719-198^2 Q}}{198}\in(3,3.25).
$$

Choose suffix totals at coordinates 1 and 2 as nearest integers to $nc_i-(J_i+K_i)/2$. Use zero on the other coordinates. These totals lie between zero and $5(n-m)$ since $n\ge160$ and $m\le n/160$. Therefore the same suffix rows realize them for both prefixes.

The actual mean is $c+e$ in each case. Rounding perturbs the first two coordinates by at most $1/(2n)\le t/8$. Thus $e_1$ is negative for $J$ and positive for $K$, $|e_1|\ge3t/8$, $|e_1|,|e_2|\le5t/8$, and $|e_i|\le t/2$ elsewhere. Expansion gives

$$
\begin{aligned}
 F_4(c+e)&=91e_1+R,\qquad F_5(c+e)=-109e_1+R,\\
 R&=\sqrt{1719-198^2 Q}\ e_2+198\sum_{i\ge3} b_i e_i+99\|e\|^2,\\
 |R|/t&\le42\cdot5/8+99/20+99\cdot25/(64\cdot20)<91\cdot3/8 .
\end{aligned}
$$

It follows that $z_4$ passes for $J$ and fails for $K$, and $z_5$ passes for $K$ and fails for $J$. Every output with first word $\le4$ has error at least that of $z_4$, and every one with first word $\ge5$ has error at least that of $z_5$. Indeed the first mean lies in $(4,5)$ and coordinates $2,\ldots,d$ have nearest words $3,0,\ldots,0$. No BF16 number lies in $(4,5)$ in these units. The two nonzero means are both feasible with disjoint sets of acceptable BF16 outputs. A feasibility-only decider may say YES to both.

## 3. Positive normal values, with slack

Astra v2.5’s one-coordinate alphabet $\{21/32,1\}$ also rules out fixed state with no cancellation or underflow. A nearest BF16 always has error at most $1/256$. The original bound $W>(361/2662)n$ on maximum layer width is sound. The BF16 alphabet and the initial growth of the potential strengthen it.

For each reachable state at layer $t$, let $\ell_s,u_s$ be the extreme counts of ones reaching it. Put $F_t(j)=\max_{\ell_s\le j}u_s$ for $j\ge0$, extending by $t$ for $j\ge t$. Determinism implies $F_{t+1}(j)\ge F_t(j)$, and $F_{t+1}(j)\ge1+F_t(j-1)$ for $j\ge1$, by appending either symbol to each matched pair. Use the potential $\Delta_t=\sum_{j\ge0}(t-F_t(j))$. A term can increase by at most 1 and cannot increase on a plateau following its predecessor. There are at most $W$ possible increasing terms, counting jumps and $j=0$, and at most $t+1$ active terms. Thus if $W\le n$,

$$
 \Delta_n\le\sum_{t=0}^{n-1}\min(W,t+1)=W(2n+1-W)/2 .
$$

If $W>n$ the desired lower bound already holds. At the final layer a shared answer requires $9 y(u_s)\le10z\le11 y(\ell_s)$ for $y(j)=(21n+11j)/(32n)$. Any other output coordinates only worsen the error. In the active region $11y(j)/10<231/256$ the largest allowed first word is $k_j/256$ with

$$
 k_j=\left\lfloor\frac{924n+484j}{5n}\right\rfloor,\qquad
 F_n(j)\le\min\left(n,\left\lfloor n\frac{5k_j-756}{396}\right\rfloor\right).
$$

For $k_j\ge231$ this inequality simply says $F_n(j)\le n$. The left Riemann sum of the decreasing normalized deficit bounds its integral below the sum, giving

$$
 \Delta_n\ge c n^2,\quad
 c=\frac{(1152-5\cdot184)+5\sum_{k=185}^{230}(1152-5k)}{484\cdot396}
 =\frac{26567}{191664}.
$$

Consequently $W\ge (1-\sqrt{1-2c})n-O(1)\approx0.14983809 n-O(1)$. At $n=65536$, exact discrete summation gives $\Delta_n\ge595369496$, hence at least **9,821 states**. The bound includes the terminal input-dependent output choice as a state. Counting ones attains the same order in bits.

[Executable checks](small_streams.py) cover 76,750 signed pairs, 15,004 exhaustive nonnegative pairs plus 512 larger examples, 4,528 two-state transitions, the underflow control, staircase sums and anchor widths. These counts describe deterministic tests. None imply a throughput or model result.
