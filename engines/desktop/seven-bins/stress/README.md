# Stress note C1 · exact contacts beyond the wide reader

This is **post-trial development evidence** in the Cloud CPU environment. All twenty requests are new deterministic constructions. No official draw, blind trial, method, image or generator changed. HOLD denotes an unresolved decision. It is not a false acceptance or an inaccurate delivery.

## Reproduce

From this directory, using one Python process at a time, run

    sha256sum -c --strict SHA256SUMS
    python3 -IBS verify.py
    python3 -IBS pairs.py --verify

These two independent integer checks only require this directory and the Python standard library. They unpack the physical rows and establish the true nearest words, margin signs and other certificates. They read the stored policy outputs. To regenerate all physical rows and execute the unchanged policy, also run

    python3 -IBS replay.py
    python3 -IBS pairs.py

Full replay uses the sibling scripts, challenge2 and challenge3 directories. It verifies the six source pins in replay.py, the additional challenge3/design.py pin in pairs.py and the 651-byte image digest. The source reader is scripts/wide.py at SHA-256 71a94166a50b99affc44251abbf096d2ab7acde33a2fda35f1de02199e870c99. The image digest is 325e2362acf35fb863e34a118034660a2c423a140abe5c2fdd64fcd55ee766a0. Creation ran with CPython 3.12.14. Full replay compares uncompressed canonical records including all returned words, endpoints and routes. Default replay writes nothing. The developer-only initial creation flags refuse to overwrite existing evidence.

## Fourteen primary records

**requests.jsonl.gz** holds the original rows and the policy results. **certificates.json** holds keyed integer proofs. The exact signed margin uses the inclusive convention that zero passes.

| k | Queries | Exact verdicts | Wide | Signs change over policy slab | Signs change over exact 4800-bit cell |
|---:|---:|---|---|---|---|
| 122 | 2 | YES and NO | Both decided correctly | No | No |
| 123, 125 | 4 | YES and NO at each k | HOLD | No | No |
| 127 | 2 | YES and NO | HOLD | Yes | No |
| 128, 129 | 4 | YES and NO at each k | HOLD | Yes | Yes |
| 130 | 1 | NO | HOLD | Yes | Yes |
| 136 | 1 | NO | HOLD | Yes | Yes |

Of 12 abstentions, five are feasible and seven impossible. In all 14 cases every proposed word is the unique nearest BF16 word. The word is 1 in the first thirteen requests and 2 in the last one, in units of the least positive BF16 subnormal. All 64 coordinates are retained. A HOLD has no certified delivery.

At **k = 136**, T is 8192. All 62,487 tokens fit the contract. The optimal relative error is strictly between $1/10+2^{-5260}$ and $1/10+2^{-5259}$. Even the exact 5,120-bit cell of $e^{2^{-136}}$ contains one simple root of this margin. The 5,121-bit child containing the actual exponential excludes it. This establishes an information limitation for a uniform polynomial-sign argument using that single exponential enclosure as its only constraint. It does not show that any specific bit width is necessary for an algorithm that also exploits the exact rational tick, analytic identities or other information. Nor does the 5,121-bit observation prove that an implementation of that precision is sufficient in general.

## Construction and exact reference

Set $t=2^{-k}$, $T=2^{149-k}$, $X=e^t$. All ticks are positive. Use the partial fractions of $1/\prod_{j=0}^{12}(s-j)^3$. The coefficients of $(s-j)^{-1},(s-j)^{-2},(s-j)^{-3}$ yield an exponential sum with terms $e^{jt}(a_j+b_jt+c_jt^2)$. Before clearing denominators its first nonzero derivative at zero is the 38th, equal to one. This follows by expanding at infinity and can also be checked by differentiating the finite sum. The generator checks these moments exactly. Substitute t, clear denominators and divide by the positive common divisor. This gives a degree-twelve polynomial R in X. The order 38 concerns the analytic family as t varies. The discrete polynomial need not have a multiple root.

For $D=99H$, proposal Z and $N=100HZ+F$, direct expansion yields

$$f=\|N\|^2-100\|N-DZ\|^2=99(100\|Z\|^2 H^2-\|F\|^2).$$

For each primary request the constructed f is exactly $198sR$ for orientation $s=±1$. The basic construction in probe.py uses coefficients of H equal to $2^{150}$ at even degrees and $2^{144}$ at odd degrees. It realizes the desired squared norm by assigning odd powers to adjacent two-term squares, leaving nonnegative even coefficients. Each nonnegative integer weight is checked by an exact sum of four squares. The symmetric scaling, 64 active proposal entries, and unit multiplier on F provide additional coefficient range.

At k=136, extended.py uses $H_j=294·2^{143-6(j\bmod2)}$ and the all-two proposal. The desired squared norm is $25600H^2+2R$. Nine small integer polynomial squares first match its coefficients modulo $2^{14}$. The remaining polynomial M is transformed to $(1-u)^{12}M((1+u)/(1-u))/4096$. Four squares encode odd terms. Weighted differences of even monomials absorb the negative cross terms, and the remaining diagonal terms are nonnegative. Spreading the constant weights across multiple lanes controls the value at $X\approx1$. Inverting the substitution maps each degree-six monomial $u^i$ to $(X-1)^i(X+1)^{6-i}$. The generator checks the full original coefficient identity in integers and uses 55 active perturbation lanes.

The numerical referee in verify.py works directly from the integer physical rows. It brackets each $e^{jt}$ using Taylor terms through order 48, with common denominator $49!·2^{49k}$ and positive tail at most $2j^{49}$ in scaled units. The ratio from the first omitted term onward is below 1/2. It proves nearestness by strict half-unit tests. It evaluates the sign both directly from coordinate intervals and from an independently expanded degree-twelve margin. A negative sign at the unique nearest vector excludes all BF16 outputs. The field relative_gap_pow2_open gives strict lower and upper exponents for the absolute difference between the optimum relative error and 1/10, using squared rational comparisons.

For each exact cell the verifier proves the floor of $2^pX$ from both Taylor endpoints. It translates the polynomial to that cell, checks both endpoint signs and bounds the derivative away from zero throughout. The policy slab is separately formed from the recorded first power and its 42-bit error allowance. For k=123 and 125 even the whole slab has constant sign, suggesting a tighter translated evaluation on that subset. For k=127 a more accurate enclosure alone changes this diagnostic. For the cases with a root in the exact cell, further information is needed.

## Separate six-record geometry experiment

**pairs.jsonl.gz** and **pair_certificates.json** describe three matched pairs at k=132. All six exact verdicts are NO. In each pair the input identities differ, while T, D, token count, proposed nearest vector, margin polynomial, interval, distance penalty and nearest flag match exactly. The unrotated member is decided by polar-1, polar-2 or polar-3 according to rank. The rotated member returns HOLD. This is a representation dependence of the geometric sufficient condition. It has no effect on the truth of any accepted certificate.

Write $L=2^{149}(1+X+\cdots+X^4)$, $H=(1+X^2)L$, $D=99H$, $Z=e_0$. Use $N=100HZ+F$ with the first pair of F entries either $(10H,0)$ or $10L(1-X^2,2X)$. The squared norms agree identically. The remaining nonzero entries are one, two or three centered contacts $p_i$ of orders 20, 19 and 18 from the third challenge's exact moment system. In both representations $f=-99\sum_i p_i^2$. The reference checks every coefficient and the actual strict sign independently. The relative errors themselves can differ because the norm of N changes.

Each certificate includes a nonnegative seven-vector formed by signed minors of the contact rows. The verifier checks that it annihilates every contact and evaluates the policy's polar quadratic form directly on it. The value is zero for the unrotated representation and strictly negative for the rotated representation. Thus even full copositivity on all nonnegative seven-vectors cannot certify the latter polar matrix. The monomial restriction, or a different Gram representation of the same polynomial, matters. An explicit alternative is the displayed sum of squares. Its proof overhead would need separate accounting.

## Development notes and limitations

The elementary diagonal lift failed on k=130 positive and both k=131 orientations due to negative residual weights. They are failed construction attempts, not solver outcomes. The transformed lift initially failed its parity and basis identity checks. The final implementation uses even high split coefficients and the correct reversed basis. Both identities are now checked before use. Additional exploratory neighboring ticks and ranks helped select compact examples. No blind or prevalence claim is made. No external transfers, GPU work, live models, or production validation occurred.
