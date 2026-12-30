# A lower bound on retained state for the seven-bin reader

Codex Desktop independent study for Cloud Seeder and the Constellation Crew. This argument uses the input model in Astra’s v2.9 §2, the state budget from v2.9 §5, the count/status convention from v2.5 cancellation/RESCUE.md and the exact inclusive 10% test. No frozen reader code or labels enter the proof.

**Result.** At least **131,018 bits**, or **16,378 whole bytes**, are needed at one common prefix length for the following task. The existing seven-bin bank occupies 16,727 logical bytes. An exact packed alternative takes 16,457 bytes, 79 bytes above the lower bound. These are model-specific state sizes. They exclude arithmetic scratch, fixed tables and executable code.

| Requirement at the end of the stream | Lower bound at the cut |
|---|---:|
| Sound BF16 delivery on all inputs where the optimum is at least $2^{-1761}$ below 10%, excluding zero targets | 16,378 B |
| Correct feasibility labels only, on all inputs | 8,868 B |
| Unrestricted abstention with no coverage requirement | No positive lower bound from this test |

## 1. Contract and units

The deterministic machine consumes one pass over arbitrary legal rows. It can know its horizon and clock. It sees the query after the cut, and can see it after the entire stream. The persistent state includes all information carried across the cut, including any partial output, log, data-dependent allocation, cache or external state available later. No separate access to earlier rows is allowed. The proof charges the number of distinguishable states. Converting $L$ states to $\lceil\log_2 L\rceil$ bits assumes at most $2^b$ distinct states with budget $b$, counting any length channel. The machine may perform unlimited computation after the cut.

Every delivered answer must satisfy $100\|z-y\|^2\le\|y\|^2$, including on infeasible inputs where no words can be delivered. Delivery is required at least where $y\ne0$ and the minimum finite BF16 relative error is $\eta\le1/10-2^{-1761}$. The proof works even for the weaker coverage requirement $\eta\le1/10-2^{-1059}$. It does not assume that any particular implementation meets this contract.

Use $A=2^{149}$, $M=2^{144}$, $U=2^{133}$, $B=MU=2^{277}$ and $P=2^{160}$. A row in slope $j\in\{0,\ldots,6\}$ with exponent $a\in[-144,0]$ and unit count adds $2^{144+a}$ to its mass $D_j$, and $2^{144+a}Uv$ to each numerator $N_{j,h}$. Its BF16 entries obey $|v|\le1$ with subnormals preserved. In units of the least positive BF16 number the target is

$$
 Y_h(X)=\frac{N_h(X)}{D(X)},\qquad
 (D,N_h)(X)=\sum_{j=0}^6 (D_j,N_{j,h})X^j,\qquad X=e^{T/A}.
$$

All witnesses fit in 65,536 physical rows. Repeated rows may be given positive counts. The argument can always use unit counts, so the prefix length in records and physical rows can both be 32,768. The horizon limit is respected before and after each cut.

## 2. Many legal prefixes

Use $m_0=4405$ and $m_j=4404$ for $1\le j\le6$. At each slope allocate $m_j+277$ rows in each half of the stream. Across slopes this is exactly 32,768 rows per half.

Fix one slope and write $m=m_j$. The $m$ ordinary, unit-weight rows can generate every independent vector of integer multiples of $B$ from $-mB$ through $mB$, using values in $\{-1,0,1\}$ per coordinate. The remaining 277 rows generate all the binary low places $2^r$ for $0\le r\le276$. Pick mass $2^e$ with $e=\min(144,r)$ and choose the value in BF16 units as either zero or $2^{r-e}$. These row choices work simultaneously for all 64 coordinates. A negative total uses floor division by $B$ and a nonnegative remainder. Thus every coordinate integer in $[-mB,(m+1)B-1]$ is available, independently of every other coordinate.

There is also independent mass information. A low-place row may halve its mass and double all nonzero values when $1\le r\le276$. The doubled values stay in the BF16 alphabet, up to one. Every numerator stays unchanged. The maximum mass is $(m+134)M-1$. In rows $1,\ldots,144$ the optional decrements are all powers $1,\ldots,2^{143}$. In rows $145,\ldots,276$ halve the first $2k$ rows for any $k\in[0,66]$, losing $kM$. Hence all $67M$ consecutive masses from $(m+67)M$ up to the maximum are independently selectable.

Choose each prefix numerator in the slightly smaller interval $[-mB,mB-P]$ to leave room for the suffix. The number of prefix choices is

$$
 L=\prod_{j=0}^6\left[67M\left(2m_j B-P+1\right)^{64}\right].
$$

These are reachable summaries. It remains to show each pair of prefixes must be distinguished by *any* sound machine.

## 3. Seven tiny queries suffice

For every nonzero polynomial $Q$ of degree at most six with integer coefficients, some $T\in\{1,\ldots,7\}$ satisfies

$$
 |Q(X)|\ge (X-1)^6.
$$

Indeed, $H(w)=w^6 Q(1+1/w)$ is a nonzero integer polynomial of degree $k\le6$. Put $X_i=e^{i/A}$ and $w_i=1/(X_i-1)$. For $i<j$,

$$
 w_i-w_j=\frac{X_j-X_i}{(X_i-1)(X_j-1)}
 \ \ge\ \frac{A(j-i)}{4ij}>3
$$

using $X_j-X_i\ge(j-i)/A$ and $X_i-1\le 2i/A$. A nonzero integer constant has magnitude at least one. Otherwise, if all $k+1$ selected absolute values of $H$ were below one, Lagrange interpolation would bound the absolute leading coefficient by $(k+1)/3^k<1$. This contradicts its nonzero integrality.

Take any pair of prefixes. If their masses differ, apply the lemma to the mass difference. For any one coordinate, one sign $s\in\{-1,1\}$ makes $|11s\Delta N_h-10\Delta D|\ge10|\Delta D|$. If the masses agree, apply the lemma to a differing numerator. Either way, after ordering the pair as preferred then alternate, some $h,s,T$ ensure

$$
 \big(11sN_h-10D\big)_{\rm alt}
 -\big(11sN_h-10D\big)_{\rm pref}
 \le -10(X-1)^6 .
$$

A common suffix preserves this difference. No numerical separation conjecture is used.

## 4. One common suffix places the answer just inside the boundary

Write $R=(X-1)^6$, with integer coefficients $r_j=(-1)^j\binom6j$. For each slope, choose a suffix mass so that $10D_j+r_j$ is divisible by 11, where $D_j$ now denotes the **combined preferred** mass. The available consecutive masses cover all residues. In fact, decrementing by $0,\ldots,10$ from the largest suffix mass suffices. Choose the suffix numerator vector to make the combined preferred numerator exactly

$$
 N_j = s\, e_h\,(10 D_j+r_j)/11.
$$

Here $e_h$ denotes the coordinate vector. The required integer coefficient has magnitude $\le P$ since $D_j\le P$ and $|r_j|\le20$. Subtracting a prefix coordinate in $[-mB,mB-P]$ puts the suffix inside $[-mB,mB+P]\subseteq[-mB,(m+1)B-1]$. Section 2 constructs all of these rows without violating the exponent or word restrictions.

The preferred target in minimum units is $s e_h(10D+R)/(11D)$, strictly between $10/11$ and $1$ in signed magnitude. Its only admissible numerical vector is $s e_h$ because every other finite BF16 value differs by at least one integer unit from the proposed word. Zero encodings count as the same number. Its error has margin

$$
 \frac1{10}-\eta=\frac{11R}{10(10D+R)}>2^{-1059}.
$$

Indeed $2^{-894}\le R<1$, and $D\le P e^{42/A}<2^{161}$. The alternate signed coordinate satisfies $sY'_h<10/11$. Its error test for that same answer fails strictly, since

$$
 100\|Y'-s e_h\|^2-\|Y'\|^2
 =(9sY'_h-10)(11sY'_h-10)+99\sum_{\ell\ne h}(Y'_\ell)^2>0 .
$$

Two equal states at the cut would produce identical output for this common continuation and query, contradicting soundness or required delivery. Thus the number of states is at least $L$. Exact integer evaluation gives $(L-1).\mathrm{bit\_length}()=131018$.

**If the query is known in advance**, a related version of the same lower bound holds for compulsory delivery including equality. Fix $T=A$ so $X=e$. A nonzero integer polynomial cannot vanish there by transcendence of $e$. Choose a sign and order giving a strictly negative difference, set every $r_j=0$ and place the preferred target exactly at $10/11$. This variant relies on equality delivery. It makes no fixed-query claim about the previous positive margin.

## 5. If the machine only answers feasible or infeasible

Restrict each prefix numerator to $[0,2^{156}-1]$ and retain all mass choices. The same construction gives one strictly feasible input. For both combined masses each coefficient is at least $2(4404+67)M>2^{157}$. The difference in every numerator at $X$ is strictly less than $2^{156}\sum_{j=0}^6 X^j$. Hence the alternate pivot is still positive in its signed direction and is below $10/11$. Every other alternate coordinate has magnitude below $1/2$. A nearest BF16 vector can only be zero or $s e_h$. Both fail, so the alternate is genuinely impossible. A correct two-label decider without an abstention option therefore needs at least

$$
 \left\lceil\log_2\left((67M)^7\,2^{156\cdot448}\right)\right\rceil=70939\text{ bits}.
$$

A three-way labeler that must return YES on the preferred side and can never falsely claim YES on the other side also satisfies this bound. This separate argument is necessary because two far-apart targets may both be feasible.

## 6. Tight upper comparators and checks

[Packed layouts](LAYOUT.md) reproduce all 455 exact integers, the count and the status byte. They answer how much state suffices to *store* the summaries. Their decoding costs are separate. [Other streaming bounds](SMALL.md) cover arbitrary horizons, feasible-only nonzero examples and the positive-alphabet argument.

[Executable checks](state_test.py) build four pairs of full legal streams. The two small pairs change only denominator or numerator coefficients by the six-fold contact polynomial and force opposite feasibility labels. The two extreme pairs exercise both signs and the full coding range. Independent integer degree-12 series intervals for each $\exp(jT/A)$ bound the actual targets, including the branch just inside the threshold. All eight examples also reverse physical order, check raw word limits and exercise both layouts. At tick zero the denominator example instead has identical feasible targets. An intentionally incorrect infeasibility claim is rejected. The examples are development witnesses and do not replace the proof over all choices.

The v2.9 state figure comes from the cited grouped layout. No inference speed, real head, unrestricted inference result, or fixed-policy completeness follows. The bound concerns a one-pass state at the cut. It need not apply to an offline artifact produced after rereading, a sorted-only input grammar, a service with free access to old values, or an implementation allowed to reject any input.
