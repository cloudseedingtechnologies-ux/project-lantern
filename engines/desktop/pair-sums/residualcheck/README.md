# Independent controls for the compact and pair-sum receivers

These standard-library checks use fresh integer fixtures, with no access to the study cohorts, extension seeds or producer programs. The harness imports the Desktop code under test from ../scripts and ../proof. It independently rebuilds the quantizer bins, exact Gram entries, spectral-cap tests, raw contractions, BF16 reference lattice and inequality checks. Fixed constants and the score grid are shared mathematical inputs. No GPU, network, model or timing claim is involved.

## Replay

From this directory in a shell with pipefail, compare standard output byte for byte.

~~~bash
set -o pipefail
python3 -IBS check.py | cmp - receipt.json
~~~

The check ran on one CPU thread in OpenAI Codex Cloud with CPython 3.12.14 and 3.13.5. The receipts matched. Seed 38061439 drives the row draws. The stress set deliberately emphasizes near-threshold and invalid candidates, so pass rates are not performance estimates.

## Results

| Test | Observed result |
|---|---|
| 65,280 finite BF16 words | All numeric decodes match. Canonical wire zero is 0000. The packet reader rejects 8000. |
| 195,834 signed midpoint and adjacent cases | All nearest-even decisions match. Negative underflow canonicalizes to positive zero. |
| 1,537 grid score ticks | The floor of each independently summed degree-30 Taylor polynomial agrees. The table is strictly increasing. |
| 19,008 quantized coordinates | Four integer widths and five dyadic widths agree with independent codebooks and 128-bit lane decoding. |
| 116 spectral bounds and 24 cross-group bounds | Exact semidefinite elimination and direct inter-group products agree. |
| 420 compressed contractions | All centered estimates and norm bounds match direct physical-row checks. Coupling improved the separate norm sum 108 times. |
| 5,663 candidate comparisons | All definite decisions match. Scalar guards give 2,066 PASS, 1,504 MISS, 2,093 HOLD. Directional guards give 2,359 PASS, 1,965 MISS, 1,339 HOLD. |
| 504 separate SumIndex comparisons | 58 PASS, 50 MISS and 396 HOLD. All definite verdicts match. |
| 2,352 tighter-quality gate evaluations | 713 sufficient proofs and no unsound acceptance over seven thresholds from 1/10 to 1/200. |
| 21 exact receiver decisions | All three paths retain both 10% boundary vectors, repair bad flat-score vectors and correctly handle score-wise cancellation. |
| Input identity | All three paths agree after reversal of the same multiset with duplicate keys. Altering the final coordinate changes both the seal and query identity. |

A HOLD makes no claim. Of the 754 extra decisions made by directional checks, 692 use the first direction and 62 need the additional moment. The 420 forced compact routes delivered 392 accurate vectors with 28 refusals. This is a check of the low-level compact routine, separate from the full receivers and from the 21 exact tests.

## Reconstruction and bounds

All sums below include the multiplicity of each physical record. Write $d=1$ for Small or $d=2$ for Half, $r=P-f$, $a=\sum m_i r_i$, $U=\sum m_iV_i$, $n=\sum m_i$. The decoded integers $H_i$ approximate $dV_i$. The stored contraction reconstructs

$$
\widehat N=d(n\sum m_i f_iV_i+aU)+\sum m_i(nr_i-a)H_i.
$$

The omitted vector equals $\sum m_i(nr_i-a)R_i$, where $R_i=dV_i-H_i$. The ordinary bound uses $\rho=n\sum m_i r_i^2-a^2$ and $G=n\sum m_iR_iR_i^\top-(\sum m_iR_i)(\sum m_iR_i)^\top$. Its squared projection on $u$ is at most $\rho u^\top G u$ by weighted Cauchy-Schwarz, including zero-rank cases.

For pairs with the same multiplicity on each endpoint, the sum symbol gives $\delta=V_i+V_j$ exactly. Set $H_j=d\delta-H_i$. Then $R_j=-R_i$. In each multiplicity group use a matrix $A_g$ whose rows are first-endpoint errors. The omitted vector is $\sum_g A_g^\top c_g$ with $c_{ij}=nm_i(r_i-r_j)$. Set $\rho_g=\|c_g\|^2$ and $L_g\ge\lambda_{\max}(A_g^\top A_g)$. The cross-product square is bounded by

$$
\rho_g\rho_h\min\{L_gL_h,\ \|A_gA_h^\top\|_F^2\}.
$$

The Gram trace identity computes the second term without rereading value rows. The test instead evaluates all cross-row inner products directly. A directional guard must use the same decoded units as the scalar norm and scale both the nominal mass and Taylor uncertainty by $d$.

The separate SumIndex representation drops value codes and retains only the pair sum symbol. Its doubled estimate is

$$
2n\sum m_i f_iV_i+n\sum_{(i,j)}m_i(r_i+r_j)(V_i+V_j).
$$

The omitted vector is $n\sum_{(i,j)}m_i(r_i-r_j)(V_i-V_j)$. Cauchy-Schwarz directly gives the difference Gram and difference energy used by the receiver. No uncanceled sum error remains.

For candidate words $Z$ in units of $S^{-1}=2^{-133}$, the raw test compares $100\|SN-16DZ\|^2$ with $S^2\|N\|^2$ using $N=\sum m_iP_iV_i$ and $D=\sum m_iP_i$. Each true scaled weight lies within 3,206,557 units of $P_i$. Use the componentwise allowance $3{,}206{,}557\sum m_i|V_{ij}|$ on $N_j$ and $3{,}206{,}557n$ on $D$, propagated outwards through both sides. Exact score-wise zeros and constant scores are evaluated directly. The independent comparison was decisive on every stress candidate. The proof depends on fresh construction from validated rows, multiplicities, a common pair map and an intact table.

The optional tighter gate for a replacement uses
$\|(p^2-1)y-p^2 z\|\le p\|z\|$, equivalent to $p^2\|y-z\|^2\le\|y\|^2$ by expansion for $p>1$. The direct check replaces 100 by $p^2$ in the denominator-cleared criterion. For each $p$ in 10, 11, 16, 25, 50, 100 and 200, the harness tests 336 candidates from estimated or exact polynomial contractions and their negations. It confirms every sufficient decision. Retained originals still have the 1/10 gate. The exact route and failed-shortcut controls also check SumIndex delta sweep counts.

## Regression witnesses

**Missing uncertainty.** Two rows have scalar values 1 and 15 in coordinate zero, scores −2 and +2, and a constant proxy. The returned proxy is 1/2. Both one-bit decoders give 8 on that coordinate. The pair sum is 16, so ordinary coding applies despite the presence of a pair map. The relative error is $7(e^4-1)/(1+15e^4)>45\%$. A deliberately zeroed uncertainty term falsely certifies the proxy. Every supported width has a similar negative control. The current ordinary guards withhold all nine bad vectors.

**Equality and cancellation.** With target 10/16, the exact 10% endpoints 9/16 and 11/16 pass. The interval-only check holds them, while the constant-score shortcut proves both. Another fixture has four nonzero signed pair sums and two multiplicities. The weighted sums vanish at each distinct score. An exact zero target admits only zero, so a final-coordinate change of $2^{-133}$ must fail. A single tick changed on one endpoint disables the shortcut. Moving a whole pair by one tick also defeats cancellation, even though the global sum is zero. Both deliberately changed targets fail the zero-return test.

**Source scope.** The packet reader uses one canonical representation for zero. If a future contract requires both signed zeros, preserve the raw sign separately. The stress tests do not establish a byte-level signed-zero round trip or external packet integrity.

