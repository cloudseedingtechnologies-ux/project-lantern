# Oblique numerical review

## Decision bounds

Write \(M=\|N\|_2\) for the norm of the **unnormalized** signed numerator. For every legal query, the following are sufficient for the indicated numerical gate to return YES. A valid packet, the specified arithmetic helpers and completion of the relevant route are assumed.

| Route | Sufficient lower bound on \(M\) |
| --- | ---: |
| Plain, degree 22 | \(6.286\times10^{-9}\) |
| Dense quotient, degree 22 | \(6.286\times10^{-9}\lvert F\rvert+1.378\times10^{-32}\) |
| Split quotient, degree 22 | \(1.378\times10^{-32}\) |
| Direct, Q344 | \(1.378\times10^{-32}\) |

Here \(F\) is the exact scalar product of the extracted factors at this query. Small \(|F|\) lowers the required numerator norm in the dense route until BF16 precision limits the guarantee. Some \(|F|\) exceed one. There is no unconditional improvement from extracting a factor.

An exact projected zero is certified separately. For nonzero targets, let \(\eta\) be the optimal relative BF16 error. The split and direct routes also give YES when \(\eta\le 0.1-2.30\times10^{-7}\). They give IMPOSSIBLE when \(\eta\ge0.1+2.30\times10^{-7}\) and \(M\ge2^{-260}\). This last cutoff keeps the absolute rounding bound small relative to the signal. The test cases below include a feasible HOLD and an infeasible HOLD. These bounds establish conditional coverage and the soundness of completed decisions.

## Inputs and invariant

Let \(m=2048,\ L=2^{18},\ Q=2^{344}\), and take an integer query \((a,b)\) with \(1\le h=|a|+|b|\le16\). Each of the six row entries \((x,y,v_0,v_1,v_2,v_3)\) is an integer in \([-128,128]\). Set

\[
t=ax+by,\quad w=e^{t/512},\quad D=\sum w,\quad N=\sum wv,\quad y_*=N/(128D).
\]

Then \(|t|\le128h\), \(1/55<w<55\), \(D_{\min}=m/55<D<D_{\max}=55m\), and \(\lvert N_j\rvert\le128D\). A closest BF16 output can always be chosen in the unit cube, since clipping to its representable endpoints can only decrease the distance. Let \(U=2^{-133}\) be the least positive BF16 value, \(u=1/256\), and \(H=1/10\). Assume coordinatewise nearest rounding in the cube, with zero canonicalized, exact lifts in units \(U\), floor shifts of signed integers, and exact integer ceilings.

The gate takes a rectangle containing \((D,N)\). After dividing its integers by \(Q\), let its center be \((D_0,N_0)\), mass half-width \(A_0\le A\), nonnegative component half-widths \(r_j\), and \(\|r\|_2\le R\). The midpoint proposal \(z\) minimizes \(\|N_0-128D_0 z\|_2\) on the BF16 lattice in the cube. At each point \((d,n)\), the inclusive test is

\[
\|n-128dz\|_2\le H\|n\|_2
\iff
\|99n-100\cdot128dz\|_2\le10\cdot128d\|z\|_2.
\]

For fixed \(d\), each squared component on the right-hand test is largest at an endpoint of the corresponding numerator interval. The norm minus its linear bound is convex in \(d\), so both mass endpoints suffice. This proves equivalence with the wide rectangle test. Zero-width zero channels contribute zero. For a proven zero the special box uses unscaled mass endpoints 32 and 131072, which bracket \(D\), and four exact zeros.

## Interpolation and sealed moments

For degree \(d\in\{10,14,22\}\), let \(c_i\) be the integer coefficients of the tabulated polynomial \(p(t)=\sum c_i t^i\). Let \(E\) bound \(\lvert Qe^{t/512}-p(t)\rvert\) on the full integer range \([-128h,128h]\). For a mass or numerator column with signed coefficients \(g_k\), sealing forms

\[
s_{ij}=\sum_k g_k x_k^j y_k^{i-j},\qquad 0\le j\le i\le d.
\]

The two successive accumulations in the sealer are exact. For the recorded shift \(k_i\), the reconstruction error per statistic is at most \(b_i=\lfloor2^{k_i}/2\rfloor\), including negative half ties. The statistic magnitude is bounded by \(L_g128^i\) for \(L_g=m\) or \(L\) respectively. This bound is divisible by \(2^{k_i}\), so rounding cannot increase the maximum packed magnitude past its quotient. All signed field sizes are checked. The binomial expansion gives the total uncertainty from quantization,

\[
B_g=\sum_{i=0}^d |c_i|\, h^i b_i.
\]

The radius for mass is \(A=(mE+B_D)/Q\). For each active numerator column it is \((E\sum_k |g_k|+B_N)/Q\). Inactive columns are identically zero. One can use the sharper actual vector of these radii or its uniform norm bound \(R_H=2(LE+B_N)/Q\). This applies equally to an allowed quotient. The denominator always uses the original row counts.

[The checker](review.py) encloses \(e^{1/512}\) by summing the positive series through term 48 and adding twice term 49 as an upper tail. Inverting the bracket handles the negative step. Outward integer recurrence at precision 448 encloses all 4,097 exponentials. Both ends establish the same Q344 floor at every tick, agreeing with the source's degree-160 Horner evaluation. Lagrange cardinal polynomials from exact synthetic division independently reproduce the integer coefficients from the tabulated knots. The checker reconstructs the 48,425 used bytes of the 69,649-byte ROM, verifies the binomial and ray lookups and checks 104,496 degree-specific logit values. The 48 numerical rows in [results.json](results.json) round tabulated upper bounds upward.

| Degree | Maximum \(A\) | Maximum \(R_H\) | Sufficient plain \(M\) |
| --- | ---: | ---: | ---: |
| 10 | \(4.0639321\times10^{-1}\) | \(1.0403622\times10^2\) | \(1.5748033\times10^3\) |
| 14 | \(1.6985555\times10^{-4}\) | \(4.2791030\times10^{-2}\) | \(5.3264991\times10^{-1}\) |
| 22 | \(3.8793807\times10^{-6}\) | \(5.0500011\times10^{-10}\) | \(6.2858206\times10^{-9}\) |

Degree 22 at \(h=16\) has \(E/Q\le9.5019162\times10^{-16}\), \(B_D/Q\le3.8793788\times10^{-6}\), and \(B_N/Q\le3.4130223\times10^{-12}\). The uniform sufficient norm decreases at smaller query norms. At \(h=1,8,12\), the sufficient plain norms are \(1.8273601\times10^{-20}\), \(7.4299380\times10^{-14}\), and \(1.0411150\times10^{-11}\), respectively.

## Why the norm bounds suffice

Each numerical route for nonzero targets has unscaled mass half-width below 1. Thus \(d>0\). Define

\[
\alpha=A/D_{\min},\quad \gamma=A/(D_{\min}-A),\quad
v=\max(u,\gamma),\quad c=v+(1+v)\gamma,\quad b_0=128(D_{\max}+2A)U.
\]

The clipped box has \(|N_{0,j}|\le128(D_0+A_0)\). This persists after intersections because the smallest mass upper endpoint also supplies a numerator cap. The direct-route center is already in the cube after normalization, as all center weights are positive. Hence for \(p_j=N_{0,j}/(128D_0)\), \(\lvert p_j\rvert\le1+\gamma\). Inside the cube, rounding has relative error at most \(u\) on normal inputs and absolute error at most \(U/2\) on subnormal inputs. Outside the cube the distance to the endpoint is at most \(\gamma |p_j|\). With \(X=\|N_0\|_2\), this gives

\[
\|N_0-128D_0z\|_2\le vX+128D_0U,\qquad
128D_0\|z\|_2\le(1+v)X+128D_0U.
\]

Every box point satisfies \(\|n-128dz\|_2\le R+cX+b_0\) and \(\|n\|_2\ge X-R\). Substituting \(X\ge M-R\) and \(c<H\), a sufficient condition is

\[
\boxed{ M\ \ge\ \left(1+\frac{1+H}{H-c}\right) R + \frac{b_0}{H-c}.}
\]

At degree 22 the multiplier is at most 12.447167 and the additive term at most \(1.377903\times10^{-32}\). The mass uncertainty is included even for a perfectly known numerator. Previous intersections can only reduce the allowed widths. At earlier stages a completed YES is sound independently of this sufficient test.

## Exact cancellations and common factors

For a signed channel, aggregate projected coefficients \(g_t\) by integer tick. Its value is a Laurent polynomial \(\sum_t g_t Z^t\) at \(Z=e^{1/512}\). Since \(Z^{512}=e\) is transcendental, this vanishes exactly when every coefficient vanishes. Thus joint cancellation in all four projected channels is necessary and sufficient for an exact zero. The code packs projected coefficients with spacing 20 bits. Each coefficient has magnitude at most \(2^{18}\), so reducing a vanishing packed sum modulo \(2^{20}\) forces the low coefficient to be zero. Repeating proves all four vanish, including with negative digits.

All signed multiples of a primitive ray induce the same partition. The 544 queries reduce to 160 canonical rays. Exact projected zero implies every homogeneous moment \(\sum_k g_k(ax_k+by_k)^r\) vanishes. A single nonzero homogeneous polynomial suffices to discard nonroots. At degree \(r\) there are at most \(r\) projective roots, including the direction at infinity. Surviving rays still require the full four-column aggregation. A nonzero constant rules out cancellation, while absence of any witness through degree 22 requires scanning every ray. The expanded search for primitive directions with components bounded by 64 includes all 160. With no witness the implementation scans only the 160, which suffices for zero flags. Other factor directions can remain undiscovered.

For a primitive step \((u_i,v_i)\), summing along each integer line of fixed \(u_i y-v_i x\) and requiring zero final sum gives exact division by \(1-X^{u_i}Y^{v_i}\). Consecutive output coefficients are prefix sums along that line, including gaps. Their consecutive differences recover the input. Canonical orientation makes the lexicographic order consistent with the step. Each accepted division limits the quotient to 2,048 keys and each column's coefficient \(\ell_1\) norm to \(L\). A failed division leaves the polynomial unchanged.

For any nonzero channel, maximum and minimum exponents in each axis add when multiplying Laurent polynomials. This follows by viewing the other variable's Laurent ring as an integral domain. Every binomial has exponent zero at one endpoint in each axis, so the quotient stays within the original bounding rectangle. In particular \(\sum_i |u_i|\le256,\ \sum_i |v_i|\le256\). For the extracted list of at most 18 factors set

\[
s_i=(au_i+bv_i)/512,\qquad F=\prod_i(1-e^{s_i}),\qquad N=F\,N_H.
\]

Then \(|s_i|\le2\) and \(\sum_i|s_i|\le8\). A zero \(s_i\) forces an already flagged zero. The quotient moment bound applies to \(N_H\).

## Outward products

The split exponential uses \(t=64k+j\), \(0\le j<64\). With \(f=e^{k/8},g=e^{j/512}\), put \(p=\lfloor\lfloor Qf\rfloor\lfloor Qg\rfloor/Q\rfloor\). Then \(0\le Qfg-p<1+f+g<58\). The center \(p+29\) and radius 29 are sound. The largest certified ceiling for the loss on the complete grid was 50. In the split quotient path the vector radius is at most \(2L\cdot29/Q\) before multiplication. In the direct path this is already its final bound and \(A=m\cdot29/Q\).

Both endpoints of a factor interval differ from the true factor by at most \(58/Q\). Let \(G_j=\exp(\sum_{i\le j}\max(0,s_i))\). The first \(j\) factors have true product \(F_j\) satisfying \(\lvert F_j\rvert\le G_j\le e^8<3025\). With \(\varepsilon_j\) the worst endpoint error for the first \(j\) factors, define \(z_j=Q\varepsilon_j/G_j\). Multiplying prior endpoints by the next factor endpoints and adding at most \(1/Q\) for outward rounding gives

\[
z_0=0,\qquad z_j\le (1+58/Q)z_{j-1}+59.
\]

The bound at step 18 is below 1063. Thus \(\varepsilon_j<1063\cdot3025/Q<2^{-322}\) at every stage. For every quotient box endpoint \(h_j\), \(|h_j|<55L+105<2^{24}\), using the true quotient bound plus twice the largest component radius. Replacing each uncertain factor-product endpoint by \(F\) moves a product by at most \(2^{24}\varepsilon_j\). The final directed shift adds at most \(1/Q\). Hence

\[
R\le |F| R_H + 2(2^{24}\varepsilon_j+1/Q).
\]

Clipping to the physical cap preserves truth and can only decrease each width. In the split case even the whole right side is below \(2^{-296}\), using \(|F|\le3025\). Substitution gives the stated dense and split guarantees, including the additive floor. When \(F\ne0\), an equivalent sufficient dense test is \(\|N_H\|_2\ge6.286\times10^{-9}+1.378\times10^{-32}/|F|\).

## BF16 feasibility and strict exclusion

For \(M>0\), let \(\eta=\min_z\|N-128Dz\|_2/M\). If \(M\le64DU\), every target coordinate is at most \(U/2\) in magnitude, so zero is nearest and \(\eta=1\). This explains why small extracted factors cannot alone guarantee YES.

At the center set \(p_j=|N_{0,j}-128D_0z_j|\) and \(P=\|p\|_2\). The proposed word is nearest there, so \(p_j\) is at most the corresponding midpoint error of any BF16 candidate in the unit cube. Comparing with a true optimum, and then rescaling from the true target for the reverse inequality, gives

\[
 (1-\alpha)\eta M - R-\alpha M \le P \le \eta M+R+\alpha(1+\eta)M.
\]

Since \(128D_0\|z\|_2\le P+\|N_0\|_2\), every box residual is bounded by \((1+\gamma)P+R+\gamma(M+R)\). Using \(\alpha(1+\gamma)=\gamma\), a sufficient YES condition is

\[
\eta+2(1+\eta)\gamma+2(1+H+\gamma)R/M\le H.
\]

For strict rejection the code uses \(\lambda=A_0/D_0\le\gamma\). In physical units the component lower bound is

\[
L_j=\big(p_j-r_j-\lambda(p_j+|N_{0,j}|)-\delta_j\big)_+,
\qquad 0\le\delta_j\le f_0=1/(2^{127}Q).
\]

The last term accounts for the ceiling. For any BF16 candidate \(z'\) in the cube, scale its center residual by \(D/D_0\) and subtract at most \(r_j+\lambda|N_{0,j}|\) to bound its true component error from below. This proves \(L_j\le|N_j-128D z'_j|\). The upper norm uses \(V_j=|N_{0,j}|+r_j\). The test \(10\|L\|_2>\|V\|_2\) therefore excludes every candidate in the cube. This also excludes an outside solution because clipping would yield a solution inside. The strict comparison preserves the inclusive boundary.

For a condition ensuring it fires, \(\|V\|_2\le M+2R\), and

\[
\|L\|_2\ge(1-\gamma)P-R-\gamma(M+R)-2f_0
  \ge [\eta-2\alpha(1+\eta)]M-2R-2f_0.
\]

Here \(\gamma+(1-\gamma)\alpha=2\alpha\). A sufficient IMPOSSIBLE condition is

\[
\eta-H> 2(1+\eta)\alpha+2(1+H)R/M+2f_0/M.
\]

At degree 22, \(\gamma\le1.0418260\times10^{-7}\). For split and direct, \(M\ge2^{-260}\) gives \(R/M<2^{-36}\). The stated margins follow by exact substitution. The positive result needs no explicit cutoff, since \(\eta\le H<1\) implies a nonzero nearest word and hence \(M\ge128D_{\min}U/(1+H)>2^{-260}\). The strict negative claim retains its cutoff. No claim of guaranteed delivery is made throughout the margin gap.

## Integer sizes

These are upper bounds in magnitude bits, excluding any sign. Products can be wider than either input.

| Quantity | Bits |
| --- | ---: |
| Sealing moment / final extra multiplication | 173 / 180 |
| First homogeneous sieve polynomial evaluated at a candidate | 327 |
| Query power / binomial times first power | 89 / 90 |
| Scaled polynomial coefficient | 345 |
| Mass and numerator partial sums, including their radii | 361 / 368 |
| Raw split exponential product | 694 |
| Factor-product endpoint / raw factor multiplication | 356 / 703 |
| Raw quotient times factor / shifted result before clipping | 724 / 380 |
| Numerator after clipping | 368 |
| Rectangle component / four-square sum | 502 / 1006 |
| Strict loss input / product before ceiling | 497 / 858 |
| Strict difference / four-square sum | 500 / 1001 |

The sealer may execute one unused multiplication after degree 22. Its bound is \(L128^{23}\). The sieve uses \(L(128\cdot128)^{22}\) since the sum of absolute coordinate values of each primitive candidate is at most 128. Partial binomial products are bounded by \(17^{22}\). A whole moment accumulator has absolute bound \(L_g\sum_i |c_i|(128h)^i+B_g\) in Q units. This handles all partial sums by absolute values. Largest mass and numerator signed fields have 37 and 63 bits, respectively, so the nine-byte read suffices at any bit offset. Dense and mass-only packets including the header use 7,532 and 876 bytes. A split listing adds at most 1,664 bytes to the latter.

For products use absolute bounds \(8Q\) per single factor endpoint, \(3026Q\) for an accumulated factor endpoint and \(2^{24}Q\) for a quotient endpoint. The last product is therefore below \(3026\cdot2^{24}Q^2\) even **before** clipping. For either gate the mass endpoints are below \(2^{17}Q\), the numerator endpoints below \(2^{24}Q\), and lifts at most \(2^{133}\). For example the rectangle component is bounded by \(100\cdot2^{133}\cdot2^{17}Q+99\cdot2^{126}\cdot2^{24}Q\). The checker evaluates each bound before the squares and sums. The largest visible multiplication input is at most 502 bits, below the 511-bit limit. Helper internals, meter prices and runtime memory are outside this width analysis.

## Synthetic regression cases

In the examples \(X,Y\) are formal variables for key coordinates. Place coefficients in the first channel, splitting a coefficient into signed chunks of magnitude 128 and a possible remainder on that key. Fill unused rows with all-zero values at the origin unless specified otherwise.

**Dense cancellation.** Take \((1-X)^{10}\sum_{j=-64}^{64}Y^j\) and query \((1,15)\). This uses 1,806 coefficient rows and 242 padding rows. The checker bounds \(M\) between \(1.80026126066\times10^{-25}\) and \(1.80026126067\times10^{-25}\), with \(\eta\) about \(0.00180916\). The plain degree-22 rectangle contains zero and the nonzero truth, so no fixed vector can certify it. Ten exact factors leave 129 quotient keys, still on the dense route, and \(|F|\le8.1572212\times10^{-28}\). The dense sufficient bound holds. Factor and Blend certify YES at degree 22 and Ladder at degree 10.

**Residual ambiguity.** Take \(X^{-127}(1-X)\prod_{i=1}^{22}(1-X^i)\). Its 166 nonzero coefficients fit one row each. Vanishing order 23 at \(X=1\) makes every stored moment through degree 22 zero. The sieve scans all 160 rays. Successive divisions by \(1-X\) give coefficient \(\ell_1\) norms 248, 628, 2,790, 12,900, 61,090 and 294,588, counting the input first. The fifth trial exceeds \(L\), leaving four extracted factors.

| Query | Optimal BF16 error | Ladder |
| --- | ---: | --- |
| \((0,16)\) | Exact zero | YES with zero output |
| \((1,15)\) | 1 | HOLD |
| \((3,13)\) | Approximately 0.00168721 | HOLD |
| \((16,0)\) | Approximately 0.00085267 | YES at degree 22 |

**Denominator ambiguity.** Take \(4(1-X)^{13}\), query \((1,15)\), and 264 coefficient rows. Add one all-zero value at each \((x,0)\) for \(x=-65,\ldots,64\). The final 1,654 zero-valued rows go to \((-62,0),(-61,0),(-60,0)\) in the following quantities.

| Counts | Optimal relative error, approximate | Blend and Ladder |
| --- | ---: | --- |
| 0, 1121, 533 | 0.100001612862 | IMPOSSIBLE |
| 475, 170, 1009 | 0.100000000691 | HOLD |
| 476, 168, 1010 | 0.099999999059 | HOLD |
| 0, 1118, 536 | 0.099999102774 | YES |

All four cases have the same signed numerator and a one-key quotient after 13 factors. The nearest first-channel word is \(-U\). In both HOLD cases, fixing the true numerator and using the final mass endpoints yields opposite feasibility decisions. The checker verifies the flip by bounding \(9|N_0^{\rm true}|\,2^{126}-10d\) for each mass endpoint \(d\), where \(N_0^{\rm true}\) denotes the first signed coordinate. Even exact knowledge of that numerator leaves these particular mass intervals ambiguous. The example concerns the supplied boxes and does not assert indistinguishability of the complete packets.

## Reproduction and scope

Run from the project root on the reviewed Linux environment with Python 3.12.14, CPU 3 and the standard library.

~~~bash
umask 077
cd oblique_proof
taskset -c 3 python3 -IBS review.py > replay.json
taskset -c 3 python3 -IBS -c 'from pathlib import Path as P
if P("results.json").read_bytes() != P("replay.json").read_bytes():
    raise SystemExit("replay mismatch")
print("identical")'
~~~

The exact checker extracts only named arithmetic bodies and constants from existing source files. It supplies a local grouped-row reader, BF16 rounding and lift functions, integer ceiling and unmetered lookups. It reconstructs the numerical branch order without importing project entry points. The output records reviewed file hashes and runtime metadata. Version or CPU changes affect byte equality. The 17 synthetic cases cover 68 policy runs and 69 nonzero rectangle decisions, with direct checks at all 32 corners each. The local BF16 implementation is checked on 32,512 signed adjacent ties and three artificial boundary boxes. The script uses a separate Q448 projected-tick enclosure to bound the true optimum and check delivered words or exclusions.

The evidence is a mathematical argument with exact integer and rational cross-checks. The replay does not execute the instrumented candidate, audit helper internals, validate runtime tariffs or establish an empirical coverage rate. No challenge inputs, generators, scores, network services, accelerators or external packages were used.
