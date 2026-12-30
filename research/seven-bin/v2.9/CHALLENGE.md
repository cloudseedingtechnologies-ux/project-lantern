# Lantern v2.9 independent synthetic challenge

## Freeze and replay

Keep these two files separate from the policy until its source is locked.
Use one fresh 32-byte seed drawn after both freezes. Retain the seed, both
file hashes, every input and every result, including abstentions and failures.
A duplicate or generator error invalidates the run. Do not substitute another
seed after inspecting results.

In Python 3.12 pass the original bytes to `challenge.validate(seed)` for
input checks and iterate `challenge.cases(seed)` for replay. Each tuple gives
a family, a serial number, a signed tick and compressed input rows. Only the
tick and parsed bank belong in the online computation. The generator uses
only the standard library, no fixture files and no outcome feedback.

Each serial number has its own SHA-256 counter stream. The key concatenates
the literal domain and zero byte in Stream, the seed, and the unsigned
four-byte big-endian serial number. Each digest appends the eight-byte
big-endian block index starting at zero to this key before hashing.
Uniform integer draws use rejection of the incomplete last interval.
The query pivot is defined by the code's 224 truncated terms of the atanh
series on a 288-bit fixed grid. It approximates the tick at log(p/q)/r.
No inference depends on a claim of correct rounding for this helper.

## Sampling plan

| Serial numbers | Family | Requests | Purpose |
|---|---|---:|---|
| 0000–1199 | cubic | 1,200 | Rational contacts and residual linear factors |
| 1200–1919 | pencil | 720 | Quadratic irrational contacts with large shears |
| 1920–2159 | cancellation | 240 | Simultaneous near-zero and half-step components |
| 2160–2399 | control | 240 | Broad BF16 and small words at ordinary and extreme ticks |

This is a deliberately concentrated challenge. Frequencies describe this
schedule only. Cases share algebraic constructions. The design used the
previous version's public-to-this-workspace input and contact definitions.
Independence means separate generator authorship, no use of score labels,
and a seed unknown during design. There was no external or human review.

## Geometry

Write X for the oriented exponential. In the first two groups the mass
polynomial is 99H. On a randomly signed and permuted support of size m in
{4,8,16,32,64}, take three mutually orthogonal Walsh columns z,v,w with
entries of magnitude one. The numerator in minimum subnormal units is

    N = 100H z + 10(F z + G v + J w).

The symbolic margin for candidate z is
9900 m (H² − F² − G² − J²), up to a positive common grid factor.
This identity describes the construction. The generator never evaluates
the candidate or a certificate. The intended difficulty is that the moving
vector can be close to the sphere even when changing individual monomial
weights independently moves it away from that sphere.

**Cubic forms.** Set U = qX − p. Two signed cubics c,d both contain U^k,
where k ranges from 1 to 3. A perturbation W is a signed multiple of U^6,
of U^5 times a separate linear factor, or zero. Two large positive cubics
a,b keep the mass coefficients positive. Put L = a² + b² + W, R = c² + d².
Use H = L + R, F = L − R, G = 2(ac + bd), J = 2(ad − bc).
Expanding gives H² − F² − G² − J² = 4 R W. The nonzero constructions
have at least the scheduled order 2k + 5 or 2k + 6 at the pivot. Additional
coincident factors are possible. The schedule combines X = 1, small
rational roots, and reduced ratios drawn with initial denominators from
4096 to 16383. Tick perturbations are signed before taking absolute value.

**Matrix pencil.** Cube the matrix with rows (qX,p) and (1,X). Apply a
large right shear of determinant one and an integer left shear of
determinant one. For the resulting rows (a,b),(c,d), take L = a² + b²
and R = c² + d². Use H,F,G as above and J = 2h(ad − bc), for h cycling
through 0,1,2. The residual is exactly 4(1 − h²)(qX² − p)^6.
The shear grows the individual coefficients while keeping the determinant
fixed. The ratio p/q is never a rational square here. The seeded query
lies near half the logarithm of p/q. Each of these two contact groups
includes exact identities and perturbations in both directions.

**Cancellation.** A common positive denominator proportional to (p+qX)^6
is paired with several independently chosen powers of qX − p, of orders
3 through 6, at different scales. Baselines in minimum-subnormal units
cycle through 0, 1/2, 1 and 3/2 before sign changes. Larger tick offsets
also occur. Controls include zero, both endpoints and their inward neighbors.

## Exact row realization and checks

For each oriented bin, decompose the absolute integer numerator of each
coordinate into bytes. Each occupied byte plane costs one token shared by
all coordinates. An eight-bit digit times a power of two is represented
exactly by a BF16 word at the specified scale. Deduct one mass unit per
plane and fill the residual with nonnegative base-256 digits using shifted
zero-valued rows. The common base exponent is sampled from the legal
interval. Reflection reverses slope order and negates the query together.

The emitted inputs use all seven physical slopes. Validation checks the
integer domains, word magnitudes, capacity, dimension and distinct SHA-256
digests of compact ASCII JSON containing the tick and sorted rows. In a
development-only check, the SHA-256 digests of the ASCII strings
`blind-dev-matrix-A` and `blind-dev-matrix-B` served as two separate seeds.
Both complete input validations passed on Python 3.12.16. An additional
in-memory check on B decoded word magnitudes and reconstructed every integer
mass and numerator coefficient in the first three groups. It also checked
unique serials and unique row keys within each request for all groups.
The maximum token total on B was 48,820. Neither development run used
a policy, label file, nearest-word solver or feasibility test.
