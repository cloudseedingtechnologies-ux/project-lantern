# Supplementary derivations for the initial ablations

The delivered-vector inequality in the note is used throughout. An approximation of the kernel alone does not imply a delivered-vector certificate.

## A common tilt identity

For strictly positive proxy weights q, write Q for their sum and let the proxy mean and covariance use probabilities q/Q. Suppose r = exp(s)/q is in [A,B] and let tau be its proxy-weighted mean. For any unit vector u, use scalar Cauchy–Schwarz on the centered tilt r and the centered real projection u·v. The resulting squared output error is bounded by

    lambda_max(Cov_q(v)) (B - tau) (tau - A) / tau².

The last factor is maximal at 2AB/(A+B), where it is (B-A)²/(4AB). A proved smaller upper bound on tau allows evaluating at the smaller of that bound and the maximizing point. The trace of the covariance upper bounds its maximum eigenvalue. Exact centered scatter computes the trace without floating-point cancellation. For a known q_max, comparing the covariance to the second moment around the uniform mean also bounds its largest eigenvalue by q_max Lambda / (Q n), where Lambda is defined on page 5. This proves the direction-based branch used in explore.py. Its t, s, b prefixes mean trace only, spectral only and the smaller valid charge. All retain the same vector. The grid branch searches every allowed integer pair A' in [-32T,32T] and B' in [-16,16] for t=A'/32 and delta=g B'/256. Positivity of the proxy is required over the grid.

## Projected and affine ablations

For p(t) in [L exp(t),U exp(t)], discarding delta with |delta| <= h requires r in [exp(-h)/U,exp(h)/L]. The unsafe branch uses h=0 even on nonzero residuals. It illustrates the cost of an omitted charge.

For w=1+h²/3, the affine proxy is p(t)(w+delta). The denominator is positive. The function exp(delta)/(w+delta) has its minimum at 1-w in the interval. The maximum is at one endpoint. Therefore A=exp(1-w)/U and B=max(exp(-h)/(w-h),exp(h)/(w+h))/L suffice.

For the optional Gram cap put u=delta+w-1. The function beta(u)=(exp(u)-1-u)/u², continued at zero by 1/2, is increasing by its integral representation as the integral of (1-t)exp(tu) on [0,1]. Expand exp(delta)=exp(1-w)(w+delta+beta(u)u²). Sum with exp(t) <= p(t)/L and p(t) <= U exp(T). This gives

    tau <= exp(1-w)/L [1 + beta(h+w-1) U exp(T) sum(u_i²)/Q].

The scalar sum needs only first and second residual moments. On the initial 864 calls the charged quartic projection passed 146, the affine quartic 351, the Gram refinement 353 and the affine fifth-degree Gram route 460. The uncharged control issued 588 apparent passes, including 183 errors. The e63 route preserved all 460 fifth-degree passes and added 86 while requiring 87,211 entries instead of 231,105.

## Comparator eligibility

The v21_ball comparator uses the v2.1 quadratic and the signed variance bound 9/5320 on the squared multiplier for scores in [-1,1]. It represents one prior certificate. It is eligible on 242 calls and passes 82. The full quartic on the tighter applicable range [-1,1] or [-2,2] passes 426 of 739 eligible calls. The fourth Taylor polynomial is positive on the tested range. Its ratio to the exponential has derivative -exp(-s)s^4/24, so the endpoints bound it. For negative s the degree-four Taylor remainder is negative and the polynomial exceeds exp(s). The Taylor gate passes 139 of 864. These comparators are reference sums computed directly with an oracle score range. They carry no streaming performance claim. The measured counts from v2.1 used other dimensions and data.

## Transfer and arithmetic

All local and expanded queries preserve the same exact error contract. The test code caches only common projections within an input direction. A standalone implementation can recompute them per call. Expanded repetitions of a positive integer multiplicity are algebraically equivalent to the two fixed score biases. For arbitrary buckets one must also bound any errors in center factors and their combinations. The code does not provide arbitrary data-dependent bucketing at constant cost.

The theoretical proof uses the ordinary unit-cost real model. Integer implementations in the harness have bounded test sizes and unbounded intermediates. For grid lookup d_j is an integer multiple of 1/64. The lift validates the actual downward rounding endpoints via rational exponentials. The common 128-bit packing base encodes a formal polynomial. Additions and scalar multiplications are exact whole-integer operations. Balanced digit decoding only occurs on bounded final coefficients. Do not treat each packed sum as one physical word.
