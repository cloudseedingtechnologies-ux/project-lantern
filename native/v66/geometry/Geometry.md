# Lantern V66 | Choosing the return direction

**Decision.** Try the nominal vector, then the closed-form endpoint candidate, then a two-direction search when a reopen costs enough. Recheck every proposal against the actual uncertainty and the actual returned vector.

## A two-endpoint formula

Let y(s)=(M+s c)/(D₀+s), with |s|≤h<D₀. Assume y₊=y(h) and y₋=y(−h) are nonzero. They determine a line segment, since intermediate outputs are convex combinations of the endpoints with coefficients proportional to the endpoint masses times the affine interpolation weights. For error target 0≤t<1 and a=1−t²,

    ‖y−z‖ ≤ t ‖y‖    iff    ‖a y−z‖ ≤ t ‖z‖.

The right-hand condition is convex in y. It therefore suffices to test both endpoints. For a common z the triangle inequality requires t≥‖y₊−y₋‖/(‖y₊‖+‖y₋‖). Equality holds at

    t* = ‖y₊−y₋‖ / (‖y₊‖+‖y₋‖)
    z* = (‖y₋‖ y₊ + ‖y₊‖ y₋) / (‖y₊‖+‖y₋‖).

The endpoint errors are exactly t* times their respective norms. If t*=1 the segment hits zero and has no admissible t<1. Collinear y±=(1±r)m give V65's (1−r²)m. For more uncertainty z* is just a candidate.

## A one-variable convex search when the closed form falls short

Extend the model to D=D₀+s+e and N=M+s c+f, |e|≤E_D, ‖f‖≤E, D₀>h+E_D. Each corner i=(±h,±E_D) gives a center numerator Nᵢ=M+s c, mass Dᵢ and radius Eᵢ=E. Convexity in (s,e) and maximization over the full f-ball yield the exact test for this uncertainty set

    ‖a Nᵢ−Dᵢ z‖+a Eᵢ ≤ t Dᵢ ‖z‖     at every corner,   z≠0.

Reject if any ‖Nᵢ‖≤Eᵢ. For fixed 0<t<1 parameterize z=a R q with unit direction q and R>0. Keep R≥maxᵢ Eᵢ/(t Dᵢ) before squaring. Otherwise the sign of a negative right-hand side is lost. Rearrangement gives

    q·Nᵢ ≥ gᵢ(R) = [a Dᵢ R + (‖Nᵢ‖²−Eᵢ²)/(Dᵢ R)]/2 + t Eᵢ.

Every gᵢ is positive and convex. Relaxing ‖q‖=1 to ‖q‖≤1 is exact, since normalization can only increase the positive inner products. At fixed R minimize ‖q‖² under the linear constraints. Its optimal value is convex in R by joint convexity and partial minimization. The acceptable threshold is one. A necessary upper bound is R≤minᵢ(‖Nᵢ‖−Eᵢ)/((1−t)Dᵢ), from the triangle inequality.

There are only two different numerator directions u,v. For each, keep the larger gᵢ(R)/‖Nᵢ‖, called x and y. Let k=u·v. The least-norm candidate is x u if kx≥y, or y v if ky≥x. Otherwise it is [(x−ky)u+(y−kx)v]/(1−k²) for |k|<1. Opposite directions cannot both have a positive lower bound. Degenerate numerical cases can abstain. Only three inner products of M and c are needed before the scalar search.

**Exact decisions.** The float search is advisory. For a rounded proposal define A=‖a Nᵢ−Dᵢ z‖², B=(a Eᵢ)² and H=t²Dᵢ²‖z‖²−A−B. Acceptance needs H≥0 and H²≥4AB at every corner. Both tests use rational arithmetic. For a failure witness take nonnegative multipliers λᵢ. Any feasible q requires

    ‖Σ λᵢ Nᵢ‖ ≥ √[ a(Σ λᵢ Dᵢ) (Σ λᵢ(‖Nᵢ‖²−Eᵢ²)/Dᵢ) ] + t Σ λᵢ Eᵢ.

This follows by combining the q inequalities and using AM–GM for the R and 1/R terms. A strict violation proves infeasibility for this enclosure. The checker also rejects t<Eᵢ/‖Nᵢ‖ from a single corner ball. An inconclusive numerical search yields '?' and requires refinement. Infeasibility here applies to the whole uncertainty set, not necessarily to a particular true output inside it.

## Evidence and limits

- At D₀=1, M=(1,13/250), c=(1,13/40), h=2/5, E=3/1000, E_D=1/1000 and t=3/20, z=(1,0) passes. No positive rescaling of M passes even the angular test at one corner center. The verified optimum lies strictly above 8679/65536 and at most 10849/81920 (about 0.132431 to 0.132434).
- Over a 378-case rational grid the rounded endpoint candidate passes 283, convex search adds 13, and 82 are proven infeasible. Four accepts are impossible by any positive scalar multiple of the nominal vector.
- The archive stress uses 36 V65 head snapshots, four page choices and three uncertainty levels. Quantize nominal normalized M, chosen page mass and page conditional value mean c to a binary grid with spacing 2⁻³⁰. Set h to 25%, 50% or 75% of that page mass, E to 1% of the rounded nominal norm, E_D=0.002 and t=0.15. This explicitly synthetic model gives 395/432 nominal passes, 403/432 endpoint passes and 29 infeasibility proofs. One rescue is impossible by rescaling. These test constraints are exact for the constructed rational uncertainty sets. They are not measured cache errors or throughput.
- Run `OPENBLAS_NUM_THREADS=1 python3 -B test_geometry.py path/to/inputs.npz` using V65's inputs.npz. Omit the argument for the rational grid alone. Tested under normal and optimized Python with identical stdout. This compact research implementation assumes finite, well-scaled inputs. Recheck z after casting to the deployment dtype. No claim of literature priority.
