# Independent proof replay of the frozen pair-sum arm

This second implementation imports the shared synthetic fixture generator (latent.blocks) and the scalar cap constructor (spectral.spectral_cap). It reads the pinned polynomial coefficients as data. It does not import the Desktop bank, receiver, proposal search, decision routines or dense oracle. The implementation reconstructs all stream summaries, selected integer evidence and BF16 outputs before comparing each decision with the corresponding frozen record.

## Replay

From the package root with a fresh source tree containing v22/poly.json, use a shell with pipefail.

~~~bash
set -o pipefail
python3 -IBS crosscheck/recheck.py "$SOURCE_TREE" | cmp - crosscheck/receipt.json
~~~

The optional second and third positional arguments select the directory of primary records and the extension seed file. Defaults are package-relative. Parameter --rows writes a new gzip JSONL report and refuses an existing file. Use --verbose for stream progress on standard error. The digest in the receipt refers to decompressed JSON lines. No archived executable, floating proposal, third-party package, GPU or network is required. The record hashes identify a single frozen experimental run. Another run with intentionally different search choices requires separate validation.

## Independent calculations

1. For each physical input sequence, sort complete (value, key, mass) records. Recompute the equal-mass antipodal partition by enumerating all candidate edges, stopping a distance calculation after the first cost above one. Apply the same tie order and fallback rules. Keep duplicate keys as separate physical rows. Derive every Gram, side byte, stored scalar and the 6,489 packed moments. Check the stream seal against the recorded component hashes. Verify each distinct active upper cap by exact symmetric elimination on $L I-G$.
2. Recompute the score ticks and proxy directly for each physical row. The axis lift uses a degree-38 rational expansion and a geometric bound on omitted terms. Evaluate each degree-30 score weight with an integer factorial common denominator. Recompute the D64 vector and later every replacement by bisection on the finite BF16 grid, with exact ties to even and canonical positive zero. Check the input tag before reading each supplied proof.
3. Start from zero fitted terms. For every nonempty prefix, independently contract its chosen moments after decoding each column. Require exact agreement with direct row products, enforce all lane bounds and reject support outside the original D64 dictionary. The code separately derives the residual energy, ordinary or pair-sum center, radius, directional test, rational resolvent refinements and strict separating directions. For these frozen inputs all routes are bounded. Any unexpected equal-score shortcut stops this verifier.
4. Only a proved strict miss at 10% can invoke a corrected answer. Compute both possible proposal centers in the registered order and stop at the first separately proved 1/200 result. Recheck 1/10 for every accepted replacement. Verify all decision fields, including old and new 64-word payloads, rungs, counts and binding. Check equality of the answers, support, proof, state and error endpoints under the two physical orders. Count each logical query once for cohort totals.
5. A separate direct calculation uses the real physical values and no projection. For every integer tick $t\in[-768,768]$, set

$$
A_t=\left\lfloor 2^{168}\sum_{j=0}^{72}(t/256)^j/j!\right\rfloor .
$$

Every subsequent magnitude ratio from degree 73 is at most $3/74$. Including the floor, the scaled error is at most $1+\lceil 2^{168}3^{73}\,74/(71\cdot73!)\rceil=2$. Let $N=\sum_i m_i A_{t_i}V_i$ and $D=\sum_i m_i A_{t_i}$. Enlarge each $N_j$ by $\pm2\sum_i m_i|V_{ij}|$ and $D$ by $\pm2n$. For delivered integers $Z=2^{133}z$ test

$$
p^2\|2^{133}N-16DZ\|^2\le 2^{266}\|N\|^2,
\quad p\in\{10,200\}.
$$

Use upper bounds on the left and lower bounds on the right for PASS. Use the opposite endpoints and strict inequality for MISS. The report's ppq units are $10^{-15}$ in relative error. Each interval must have width at most one such unit. This independent dense calculation validates completed decisions only. Its value reads and memory are referee work, outside the proposed runtime path.

## Findings

The Cloud CPU runs on CPython 3.12.14 and 3.13.5 produced byte-identical receipts and decompressed row reports. The 3.12 run used one process, about 45.4 CPU seconds and a 75,204 KiB process peak on this host. Those measurements describe this independent audit only.

| Distinct queries | Retained originals | Strict misses with replacement | Nonempty supports | Peak selected terms |
|---|---:|---:|---:|---:|
| Main, 1,728 | 1,678 | 50 | 204 | 241 |
| Sensitivity, 288 | 255 | 33 | 90 | 204 |
| Prospective, 864 | 828 | 36 | 141 | 204 |
| Total, 2,880 | 2,761 | 119 | 435 | 241 |

All 56 stream summaries and 4,032 route records agree byte for byte. The 1,152 repeated order pairs agree on inputs, witnesses, output words and proof results after canonicalization. The physical records contain 188 replacement deliveries and 666 nonempty integer proofs. Each nonempty witness has a single nonzero prefix. Exactly 56 distinct active cap checks were needed after reusing identical Gram/cap pairs. All of these pass exact positive semidefinite tests. The 2,880 distinct original decisions consist of 2,463 radius passes, 39 directional passes, 259 rational resolvent passes, 116 radius misses and three directional misses.

The highest independent upper relative error among retained originals is 9.9791686450344%. The smallest independent lower bound on an original miss is 10.0383461776586%. The highest independent upper bound among replacements is 0.2028463630565%. All 119 corrected answers are rounded moment means on this set.

The mutation tests deliberately change packet fields after hash validation, remove the support, repeat a feature, exceed coefficient width and zero a whole fitted correction. They also change the last output word by one bit. A separate degraded BF16 vector passes at 10% while failing both the 1/200 direct criterion and the stronger certificate. No original record was modified.

## Extra consequence of the existing proof margin

Run the following check after the primary replay. It uses only the proof margins of the same frozen corrected answers. It does not use the direct dense errors, propose new vectors or change the experiment's registered target.

~~~bash
python3 -IBS crosscheck/slack.py | cmp - crosscheck/slack.json
~~~

Let $p=200$, $A_p=(p^2-1)y-p^2 z$, $S=2^{133}$ and $R=16pnu(D+\sum_i m_i e_i)\|Z\|$, where $u$ is the representation multiplier 1 or 2, $Z=Sz$, $D=\sum_i m_i P_i$ and $|e_i|\le E$. The integer pass test leaves a margin $M\ge0$ after outward rounding of every charge. Specifically,

$$
16nu(D+\sum_i m_i e_i)S\|A_p\| \le R-M .
$$

The row report stores $m=\lfloor 10^{15} M/\lfloor R_0\rfloor\rfloor$ with $R_0=16pnuD\|Z\|$. Every replacement has nonzero $Z$. A conservative lower bound on each polynomial weight is $T=\lfloor 2^{85}/27\rfloor-E$, since $e^3<27$. Thus $\lfloor R_0\rfloor\ge16pT$, $R_0<\lfloor R_0\rfloor+1$ and $R/R_0\le 1+E/T$. Use the following lower bound on the true unused fraction,

$$
s=\frac m{10^{15}}\frac{16pT}{16pT+1}\frac T{T+E}\le \frac M R.
$$

It follows that $\|A_p\|\le (1-s)p\|z\|$. For $q\ge p$, set $\lambda=(q^2-1)/(p^2-1)$. Then $A_q=\lambda A_p+(\lambda-1)z$. Triangle inequality implies $\|A_q\|\le q\|z\|$ whenever

$$
q\le B=1+\frac{p^2-1}{1+(1-s)p}.
$$

Expanding both squares gives the equivalent relative guarantee $\|y-z\|\le\|y\|/q$. For real vectors this conversion is sharp using only the displayed margin. Equality holds for $z$ of unit norm and $y=(p^2+(1-s)p)z/(p^2-1)$. No claim is made that equality is attained on the actual data.

The smallest conservative margin exceeds 39.86139%. The resulting common upper bound is **0.3022840954564%**, which in particular certifies **1/330** without new selected terms. The limiting case is the plain paired 512-row cohort, draw 3, radius 1, gain 16. This is a post hoc consequence of the stronger proof, distinct from the tighter 0.2028463630565% direct arithmetic result.

## Scope

The shared input generator remains a dependency. This check independently reconstructs all subsequent arithmetic and identities and validates the spectral upper bounds. It does not attest to how the proposals were originally selected, their wall time, their resource use, the relevance of the synthetic family to real models or the historical status of V72. It cannot certify a new delivery with stale inputs. Real V72 remains on HOLD.

