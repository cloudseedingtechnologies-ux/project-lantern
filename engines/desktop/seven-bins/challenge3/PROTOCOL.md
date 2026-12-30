# Lantern seven-bin blind challenge C

## Freeze and replay

This is a synthetic CPU challenge for the inclusive ten-percent BF16 problem. Design used the model contract and analytic construction alone. The designer did not inspect methods, scores, previous official draws or the current scoring thresholds. No oracle or candidate was executed.

Verify SHA256SUMS and pin its digest. Freeze the methods, references, budget and handling of failures before inspecting this design or drawing one fresh 32-byte seed. Keep that seed and every outcome, including errors and abstentions. If generation fails, preserve the failure. No redraws. Give solvers the physical inputs only. Keep provenance, family, serial and construction parameters outside the decision path. Judge both the proposed words and the verdict, including alternate nearest-even ties and proof availability. Summarize results per family and overall. The families are deliberately concentrated, with related cases. This panel cannot establish general rates, throughput or universal success.

**blind.py** is self-contained and requires Python 3.10 or newer with the standard library. The function cases(seed_bytes) yields 768 tuples (family, serial, T, rows), starting at serial 0. The function key(T, rows) hashes compact ASCII JSON [T,sorted(rows)] with SHA-256. The function validate(seed_bytes) checks the domain and uniqueness, and reports the digest of concatenated raw key digests. Per-serial SHA-256 counter streams use the specified domain prefix and rejection sampling. Run python3 -IBS precheck.py to check derivations and reproduce the structural pilot in pilot.json. The pilot uses 32 repetitions of byte 0x96. It is excluded from scoring. The helper design.py reconstructs the templates and coefficients by rational elimination. Only precheck.py uses it. The structural pilot independently unpacks the physical words and reproduces the ordered request digest.

## Exact physical model

Let $t=|T|/2^{149}$ and $X=e^t$. Each [a,s,words,c] record contributes $c2^{144+a}$ to its bin mass D, and the same weight times the 64 signed word values to N, in units of the least positive BF16 subnormal. Use bin s for nonnegative T and bin $6-s$ otherwise. Coefficients indexed by bins give polynomials of degree at most six. Their ratio is the target vector. Candidate Z has margin

$$M_Z=\|N\|^2-100\|N-DZ\|^2.$$

The encoder splits each coefficient into shared dyadic planes with exact BF16 digits. It fills remaining nonnegative mass with zero rows, merges equal physical triples and shuffles. It checks exact reconstruction. The model uses all seven bins, exponents from −144 to 0, magnitudes at most 1, positive counts and at most 65,536 tokens. Lower mass chunks cost at most $7·18·255$ tokens. High mass costs at most $2^{15}$, including high data planes. At most $7·37$ lower data planes complete the count.

## Templates

For coefficients $c_{ij}$ define a centered exponential function

$$F(t)=\sum_{j=-3}^{3}\sum_{i=0}^d c_{ij}t^i e^{jt}.$$

Impose even or odd parity through reflection. Set successive derivatives at zero exactly to zero by rational elimination. For a dyadic $t=a/b$ the polynomial coefficients at index $j+3$ are $\sum_i c_{ij} a^i b^{d-i}$. At the query this polynomial evaluates to $e^{3t} b^d F(t)$. The generator can divide all coefficients by a common positive integer for the tangent constructions. The templates in blind.py have the following orders at zero, checked independently using all seven signed indices.

| Template | A | B | U | V | Q | P |
|---|---:|---:|---:|---:|---:|---:|
| Order | 10 | 10 | 12 | 13 | 19 | 20 |

For U, V, Q and P the leading Taylor coefficient is positive and at least $1/20!$. The sum of absolute Taylor coefficients is at most $21·2^{25}e^3<2^{34}$. At the small positive ticks used with these templates, $t<2^{-112}$, so higher terms cannot reverse the leading sign. Contact order refers to the centered analytic construction as t varies. It is not a claim of root multiplicity for the discrete input polynomial at the selected query.

## Tangency at a rounding boundary

Suppose a fixed vector Y and a nearest word vector Z satisfy exact ten-percent equality. Write $N=DY+F$. Then

$$M_Z=2D(100Z-99Y)^\top F-99\|F\|^2.$$

Four coordinates of Y equal $k+1/2$ for $0\le k\le4$. Other coordinates are small integers d with $\sum d_i^2=100-(2k+1)^2$. This gives four half-unit errors, total squared error one and squared norm 100. A tied lane moves by $2s p$, where $s=±1$ and p is a small positive template at the query. Relative to its selected side, the contribution to the linear projection is $(101+2k)p$ for the upper word or $(99-2k)p$ for the lower word. The ordinary integer lanes are assigned compensations with exactly that weighted sum. A variant leaves a controlled positive projection p. Independent signs and coordinate permutations preserve the identity.

The tangent and mixed groups use a vanishing projection. A single template permits a perfect square, while two distinct contacts test cancellation without requiring one common scalar. The nudge group leaves a first-order term. The short group changes the templates and samples ticks including 1, 15, 16 and 17.

## Coordinated mass and numerator contacts

A second construction uses either four ties with one perturbed, or the exact scalar equality $Y=10z/9$ or $10z/11$. A perturbation of signed magnitude p from template P on one lane yields

$$M_Z=L D p-99(p^2+\sum_i q_i^2),$$

with L positive and q on lanes whose baseline is zero. The challenge is to make the *linear and quadratic* terms agree through many Taylor orders. The mass coefficients themselves participate in this cancellation.

Let $U_i(t)$ be the centered even mass series with coefficients D0 or D1 in the generator and $W_i=(x_i,y_i,z_i)$ the corresponding triple. Use the exact relations

$$E_i(t)=U_i(t)P(t)-15525[x_i A(t)^2+2y_i A(t)B(t)+z_i B(t)^2].$$

Matching the first four even coefficients of the quadratic form divided by P determines the four reflected mass values. Matching one or two additional moments then determines the triples. The first nonzero orders of $E_0,E_1$ are 32 and 30 respectively. Both leading coefficients are positive. The pilot recomputes these relations by two routes, solving the moment system and directly expanding the centered functions.

For an integer scale h, denominator d and $\delta\in\{-1,0,1\}$, use mass $99d(hU_0+\delta U_1)$ and quadratic weights $15525 L d(hW_0+\delta W_1)$. After inserting the respective factors of $b^2e^{3t}$ and $be^{3t}$ for P and A,B, the first and last terms $L D p-99\sum q_i^2$ combine to $99 L d b^2 e^{6t}(hE_0+\delta E_1)$. The term $-99p^2$ remains fully chargeable. The independent reference must decide the actual query.

To realize integer weights $(x,y,z)$, put $y=r z+s$ with $0\le s<z$. The weighted quadratic form equals

$$[x-r^2(z-s)-(r+1)^2s] A^2+(z-s)(rA+B)^2+s((r+1)A+B)^2.$$

The three weights are nonnegative by direct checks. Repeated integer square roots decompose each into squares, producing physical value lanes. The full seven-by-seven coefficient identity is checked before packaging each request.

## Panel

| Family | Requests | Focus |
|---|---:|---|
| tangent | 80 | Exact first-order cancellation |
| mixed | 80 | Two independent contacts at tied lanes |
| nudge | 80 | Controlled first-order deviation |
| osculating | 288 | Simultaneous mass and quadratic contacts |
| short | 96 | Smallest and nearby ticks |
| rollover | 72 | Normal BF16 exponent changes, including exact ties |
| integer | 24 | Ordinary representable values |
| residue | 24 | Small positive residuals of varying support before sign flips |
| equality | 24 | Exact scalar equalities embedded across coordinates |

The construction identities are design checks. No candidate acceptance, impossibility or word-selection scores are derived by the pilot. The official trial requires an independent numerical reference.
