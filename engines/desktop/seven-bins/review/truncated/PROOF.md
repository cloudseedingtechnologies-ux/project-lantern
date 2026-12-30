# Two exact offline compositions with low bits stored verbatim

The input is the same algebraic bank as in the [composition audit](../codec/README.md). The original engineering sources are unchanged. Both variants use **16,445 bytes**, including all 256 status values and every count from 0 through 65,536. This is byte-optimal for that envelope. No corresponding optimality is asserted for reachable streams alone.

## Why removing low bits works

Let $M=2^{144}$, $U=2^{133}$. For each mass $D_j$ and signed numerator $a_{j,i}$ write

$$
 D_j=M q_j+d_j,\qquad a_{j,i}+UD_j=2^{278}h_{j,i}+b_{j,i}.
$$

These are Euclidean divisions. Since $|a_{j,i}|\le UD_j$ and $2^{278}=2UM$, $0\le h_{j,i}\le q_j$ and $\sum q_j\le n$ for count $n$. In particular, $q_j$ can be **65,536** when all mass lies in one bin. A fixed 16-bit cap per quotient would lose this case. Every residue is retained directly.

Stable-sort each bin by high digits. Record the 64 successive nonnegative differences from zero, followed by the gap to $q_j$. The resulting 455 parts have sum at most $n$. Store the seven Lehmer ranks in base $64!$. The decoder checks increasing original indices within ties and validates reconstructed masses and signed values. This last step excludes invalid low parts even when all high parts are legal.

For $k$ parts with total at most $m$, let $s_i$ be cumulative sums. Distinct increasing positions $s_i+i-1$ have colex rank $\sum_{i=1}^k\binom{s_i+i-1}{i}$ in $[0,\binom{m+k}{k})$. At each inverse step the greatest admissible position $a$ has $\binom ai\le r<\binom{a+1}i$ for current residual $r$. Subtraction puts the next residual below $\binom a{i-1}$ by Pascal’s identity. Zero residual leaves all smaller partial sums zero. A previous position immediately adjacent to the next gives its binomial by one ratio. Otherwise a floating log-gamma estimate starts the search. The acceptance test always uses exact integer products, or exact bisection when needed.

## Wire layout

All byte ranges are half-open, fields little endian and read low bits first. These two experimental formats share a marker at bit 3,935 of their first 492 bytes. Use an external format identifier and digest, as the original composition frame has the same length. A status-only alteration, for example, can be a different fully valid record.

| Byte interval | Contents |
|---|---|
| [0,492) | Count, status, rank metadata and ranks, with variant marker at the top |
| [492,751) | Seven concatenated base-$64!$ permutation digits in bin order |
| [751,877) | Seven 18-byte mass residues |
| [877,16445) | 448 offset residues, 278 bits each, in original bin and coordinate order |

The numerator section consists of groups of eight residues per 278-byte chunk. Grouping avoids building an integer as large as the whole frame. Require all unused high bits of rank fields to be zero.

### Single rank, marker 0

Keep the earlier count header. The low bit selects an 8-bit status followed by either 16 direct count bits for $0\le n\le64512$, or 10 bits encoding $n-64513$ for $64513\le n\le65536$. The two rank lengths are bounded by 3,906 and 3,916 bits. Thus $25+3906=3931$ and $19+3916=3935$ both fit. This variant uses at most 131,559 meaningful bits before the marker.

### Split ranks, marker 1

The low byte is the status. The count follows. Prefixes below are printed **in wire order**, followed by a little-endian payload. For the first five ranges the payload is the range maximum minus the count. The last range stores the count directly.

| Count | Prefix | Payload bits | Total count bits |
|---|---|---:|---:|
| 65,409–65,536 | 1 | 7 | 8 |
| 65,281–65,408 | 01 | 7 | 9 |
| 65,025–65,280 | 001 | 8 | 11 |
| 64,513–65,024 | 0001 | 9 | 13 |
| 63,489–64,512 | 00001 | 10 | 15 |
| 0–63,488 | 00000 | 16 | 21 |

Let $t=s_{227}$. When $28672\le t<36864$ store a zero bit and the 13-bit difference from 28,672. Otherwise store a one bit and $t$ in 17 bits. Disallow the long form in the central interval.

Given $t$, rank the first 226 parts under cap $t$ and recover part 227 by subtraction. Rank the last 228 parts under cap $n-t$. Put the first rank immediately after the header, then the second. The requisite widths are

$$
 w_1=\left\lceil\log_2\binom{t+226}{226}\right\rceil,\qquad
 w_2=\left\lceil\log_2\binom{n-t+228}{228}\right\rceil .
$$

The finite bound uses all $0\le t\le n$ at the six maximum counts. For fixed $t$, increasing the count within its class increases only the cap for the second block. Thus all smaller counts are covered. The [audit](check.py) updates the two binomials by exact ratios, checks every count header separately, and obtains at most 3,935 combined bits, before the marker. It constructs raw-reachable examples at each class maximum by placing $t$ full positive rows in bin zero and $n-t$ rows in bin three with the first 32 coordinates negative and the rest positive. These simultaneously maximize both ranks at the specified split.

## Arithmetic scope

The split ranks each need at most 2,187 bits. In an explicit binomial recurrence choose the smaller complementary index $k$ and form $x\leftarrow x(a-k+i)/i$ for $i=1,\ldots,k$. The partial values do not exceed the final binomial and all factors are below $2^{17}$. For legal unranking, a proposed position is below the current upper position, so the same bound applies to its binomial. Exact comparisons and neighbor updates fit the rank bound plus 17 bits. The permutation and eight-offset chunks use at most 2,072 and 2,224 bits. Header fragments, including byte offsets, fit below the same 2,224-bit limit. In particular an empty split block never causes a full 492-byte integer read. A signed 2,560-bit lane is sufficient for these explicitly scheduled integer operations.

The Python implementation uses standard-library arbitrary-precision integers and `math.comb`. Its internal temporaries are implementation dependent. The audit also substitutes the bounded recurrence on selected endpoint cases. There is no claim about processor registers, total simultaneous scratch or constant-time decoding. Both encodings are offline, and the single-rank variant exceeds 2,560 bits.
