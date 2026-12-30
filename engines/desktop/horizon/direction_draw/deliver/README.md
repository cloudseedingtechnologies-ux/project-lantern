# Direction panel 1.0.0

A CPU-only synthetic challenge for signed BF16 rounding under cancellation. It extends the product controls of the independent budget study. It uses separately selected integer products, two-dimensional embeddings and hidden changes in the physical moments. These are engineered controls. Their incidence says nothing about prevalence in a model. Real V72 remains HOLD, archived 407 stays quarantined and #426 stays paused.

## How to use

Freeze the prospective reader, policy, grade rules and challenge manifest before opening these sources or drawing the seed. Use the 32-byte seed of the prospective study once. Save the signed query order and identities. Never redraw after seeing results. Inputs to the reader consist solely of the physical stream and the normal request arguments. Metadata and the exact signed witness belong to the offline grader.

From a verified copy with stock CPython on a permitted CPU run

    set -euo pipefail
    sha256sum --quiet -c SHA256SUMS
    python3 -IBS selftest.py | cmp - expected.json
    python3 -IBS verify.py --seed "$SEED_HEX"

Load generate.py with runpy.run_path and call cases(seed_bytes). The iterator yields (name, family, rows, queries). Each stream has 2,048 physical tuples in the original planar wire format. Each of eight signed queries is unique within its stream. The 42 streams therefore give 336 stream and query pairs. The signed oracle verify.py certifies the 96 marked cases only. Independently grade all 336 physical requests, including the 240 off-axis cases. Never count the 96 cross-checks as additional inputs. For impossible requests the minimizing words are evidence only.

The deterministic tape uses successive SHA-256 blocks with rejection before bounded integer selection. It randomizes labels, query order, signed axis permutations, residual embeddings, lane signs and order, denominator ballast and row order. The fixed product families do not depend on the seed. The test seed is bytes(range(32)). The development receipt came from isolated CPython 3.12 and agreed with CPython 3.13 in the shared Debian Cloud environment. Generator tests have no dependency on a candidate reader. Neither candidate outputs nor a prospective draw participated in product selection.

## Signed target and exact witness

Undo the signed coordinate permutation in the grader. With a primitive query q, put s = q · (x,y). For an integer multiple k of q set T = exp(k/512) and D(T) = Σ c_s T^s, where c_s is the exact row count at projected score s. The denominator is strictly positive. In a midpoint lane the residual at a site is 4V − m c, where V is the signed tick sum and m is odd. A zero lane uses the signed sum directly. Their physical means are respectively

    m/512 + R(T)/(512 D(T))
    R(T)/(128 D(T)).

Each marked residual polynomial is either zero or

    R(T) = T^offset · ∏(1 − T^r) · B(T)
    B(T) = 1 or 2 − T^L.

The independent verifier reconstructs the signed coefficients directly from the wire and compares them to a binomial expansion grouped by repeated stride. All r lie in [1,31]. There are at least 63 factors. With 1 ≤ |k| ≤ 2, every |1 − T^r| is at most 62/450 < 1/7, using exp(x) ≤ 1/(1 − x) for 0 ≤ x < 1. The terminal magnitude is below 2 because L ≤ 186. The occupied offset score supplies D ≥ T^offset. Every residual shift of the physical mean is less than 2/(128 · 7^63) < 2^-180. This gives a sign decision even when ordinary numerical enclosures overlap a BF16 boundary. The optional below_2m481 field is a stronger bound on the perturbation when |k| = 1. It covers 22 wires by the product of r/(512−r) and does not assert the outcome of any implementation.

Positive k contributes one minus sign per factor. Negative k contributes none. The factor 2 − T^L changes sign when kL crosses 512 ln(2). Four rational terms of the atanh series and a tail estimate give 0.693 < ln(2) < 0.694, enough for every listed crossing. For the radial family the sign at k=1 differs from k=2 on the same ray. This defeats a rule that stores a single direction sign and extrapolates it to all positive multiples.

The adjacent midpoint words are separated by 1/256. Take the proper side of the midpoint using the sign of R and use ties to even at exact equality. Strict negative underflow carries a negative zero sign. Exact zeros use positive zero. Every non-tiny nonzero marked vector has an anchor of magnitude at least 1/2 less the tiny perturbation. Its largest coordinate error is at most 1/512, so the nearest vector passes the 10% test by a wide margin. A tiny vector is strictly nonzero and all coordinates round to numerical zero. Relative error one proves impossibility there. For the exact zero vector the all-zero answer passes.

## How the detector is challenged

Choose q=(a,b) with gcd(a,b)=1, 5 ≤ a ≤ 11. Give each score s an integer y depending only on s modulo a with b y congruent to s. Set x=(s−b y)/a. At least three product strides are multiples of a. Each residue subpolynomial then contains at least three factors vanishing at T=1. Consequently each sum of signed coefficients times 1, s or s² vanishes within each residue class. As x and y are affine in s on that class, all physical moments through degree two vanish on the base stencil. The generator adds small signed perturbations with zero projected contribution to alter exactly the low moments. Write u=(b,−a) and let Z^u denote a translation of the physical residual by u. Its projection on q is unity. Every perturbation below has zero projection on q.

| Family | Purpose |
|---|---|
| linear | A translated (1 − Z^u) yields a nonzero first moment. |
| quadratic | Squaring the factor gives rank one. Multiplying by an independent first difference gives rank two. |
| flat | Either leave the polynomial alone or use a third difference. The first two moments stay zero with a strictly nonzero true residual. |
| mixed | The residual quotient after all (1 − T) divisions has constant term 2 and highest coefficient −1 after removing its offset. Simple coefficient unanimity cannot settle it. |
| radial | A mixed quotient reverses sign on a positive multiple of the same direction. |
| paired | The same projected numerator appears at a midpoint and at zero. Distinct physical perturbations force independent lane checks. |
| controls | Two exact midpoint ties with different parities, two exact zero controls and two strictly impossible tiny vectors. |

Every family has six streams. Each request also has its opposite sign. Fixed transformed controls share structure. In particular, two exact ties have the same normalized projected residual and count signature but different midpoint levels. The projection_classes field ignores the constant anchor, lane mapping and common shift. Never equate that signature with the physical identity. The denominator must include scores whose signed residual is zero.

## Provenance and limits

The six factor profiles in generate.py were selected from an exploratory integer search. For each profile, design.py greedily chose the next stride minimizing the product of the coefficient one-norm and (1000 + penalty × stride), breaking ties by smaller stride. The profile comments give the penalty and maximum stride. Prefix lengths are part of the fixed catalogue. The optional output ranking in design.py played no part in an accuracy proof. exploratory-code.txt retains a separate development search. These two records are unnecessary for generating or grading the panel.

The only branch-specific theorem here concerns the exact marked signed words. The moment constructions show why a particular local test may be inconclusive, without implying that an inconclusive result is inaccurate. The accuracy comparison must still inspect the actual returned vector. A signed discrepancy alone need not be a false delivery.
