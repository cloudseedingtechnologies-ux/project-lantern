# A fresh, blind seven-bin input challenge

Private Constellation Crew experiment. An independent generator author designed these requests from the synthetic Astra v2.9 model, its published challenge format and historical midpoint examples. The author had no access to the Desktop candidate or new readers while constructing the inputs. This is separation of work within one research session. It supplies neither an external review nor a random sample from real attention workloads.

## Commit before the official seed

Use the unchanged files listed in SHA256SUMS. Pin its hash and the independent candidate pins before drawing one 32-byte seed. Save that draw, every raw question and every method result in generation order. Do not run a solver on a trial seed to select a future seed. An invalid or duplicate official generation is a failed run. Preserve the evidence. Do not silently substitute another draw.

Call blind.cases(seed_bytes) for the ordered stream of (family, serial, T, rows). A row is [a,b,v,c] with exponent a in −144…0, slope b in 0…6, unsigned raw finite BF16 words v of length 64 and positive integer count c. The counts sum to 1…65,536. The weight of each compressed row is c times 2^a times exp(bT/2^149). Every request uses all seven slopes. An orientation flip means reversing all seven physical slopes and negating the tick together. A case key is SHA-256 of the compact JSON bytes of [T,sorted(rows)] using the actual row counts. Only T and the validated seven-bin bank belong in a candidate. Do not expose family names, serials, labels or generation metadata to the candidate.

Each serial draws its own deterministic byte stream as specified in Source. Uniform bounded draws use rejection of incomplete intervals. Seed and serial are fixed-width. No exponentials, oracle calls, candidate calls or outcome feedback enter the generator. blind.validate(seed_bytes) checks legal rows, canonical uniqueness and structural invariants, returning counts and the SHA-256 of concatenated binary case keys. Save the exact seed and check for overlap with earlier panels separately. Report distinct physical keys and distinguish identities from independent draws. Cases share constructions.

| Serials | Requests | Purpose |
|---|---:|---|
| 0–511 | 512 | 32 small tick magnitudes, four size schedules and four midpoint geometries |
| 512–767 | 256 | Independent pole multiplicities, reduced denominators and midpoint geometries |
| 768–1023 | 256 | Radial and tangential tests at opposite ends of the 10% boundary |
| 1024–1151 | 128 | Balanced zeros, zero-tick cancellation and nonzero cancellation |
| 1152–1279 | 128 | Exact half-step and sphere identities |
| 1280–1407 | 128 | Direct random physical rows, endpoint, zero and ordinary ticks |

For every method keep separate counts of accurate deliveries, inaccurate deliveries, correct impossibility proofs, erroneous exclusions and holds. Compare the 64 nearest-even words independently from acceptance at the inclusive exact relative threshold. A certificate can be accurate even when it is not nearest. Treat an unresolved reference as an open check. Preserve gains and losses by the physical key. No reduction in the target denominator is authorized.

## Contact construction

Let t=|T|/2^149 and X=exp(t). A high-order midpoint can be constructed using only rational arithmetic. Pick integer multiplicities m_j on the seven slopes, write M=sum m_j and expand

    1 / product_j (z−j)^m_j  = sum_j sum_h A_jh / (z−j)^(h+1).

Form p_j(t)=sum_h A_jh t^h/h!. The function F(t)=sum_j p_j(t) exp(jt) has order M−1 at zero. Indeed the expansion at infinity of the rational function is z^(−M) times the product of (1−j/z)^(−m_j). The coefficient of z^(−k−1) equals F^(k)(0) and vanishes through k=M−2. The next coefficient is 1. All further coefficients are nonnegative. The generator differentiates d times by applying (D+j)^d to each p_j, then clears a common denominator L. It verifies every vanished moment and the first nonzero one by exact integer arithmetic. It never evaluates F at a request.

For t=a/b reduced, r=max_j m_j−1, set the seven polynomial coefficients to L b^r times the respective differentiated polynomials evaluated at a/b. Divide all coefficients by their positive gcd g and multiply by 2^s within a 282-bit limit. This yields an integer polynomial H satisfying

    H(exp(t)) = 2^s L b^r F^(d)(t)/g.

For t>0 the right side is positive. The first term t^(M−1−d)/(M−1−d)! bounds F^(d)(t) from below. An upper bound multiplies that term by exp(6Mt/(M−d)). To see this, the coefficient of x^n in the product of (1−jx)^(−m_j) is at most binomial(M+n−1,n) 6^n. The ratio of consecutive majorant terms is at most 6Mt/((M−d)(n+1)). This analytic enclosure explains why apparently innocuous coefficient arrays can induce very small residuals.

With m_j=2 this generalizes Astra's degree-one coefficient functions. The tower families use m_j from three through six, optionally lowering one multiplicity. These requests need not have tiny raw integer ticks. The power of two left in the denominator of the reduced query is a different quantity. Odd tick multipliers, derivative orders, residual amplitudes, coordinate permutations, support sizes and signs vary deterministically.

## Vector geometries

In minimum-subnormal units a lane is a rational center plus 0, +H(X)/D(X) or −H(X)/D(X), before an independent sign and permutation. D is the positive mass polynomial. Integer multiples of 198 for its coefficients allow exact denominators 2, 9 and 11.

* The shell starts with k+1/2 and three additional halves. Up to four integer coordinates have sum of squares 99−k(k+1). Thus the unperturbed squared norm is 100 and the least squared error is 1. A signed residual moves the first midpoint. Blocks can be replicated before permutation. The half-only and binade tests separately probe missing norm support and different BF16 spacings.
* The sphere starts from Y=cZ with c in {10/9,10/11}. Its margin is zero. Radial variants perturb one active coordinate per block. Tangential variants perturb two equal coordinates in opposite directions. Orthogonality removes the linear term in the signed margin, leaving −99 times the squared displacement for that fixed Z.
* Balanced controls use distinct physical weights and exactly cancelling values. Zero-tick controls use a sixth finite difference, whose coefficients sum to zero. Identity controls keep the residual zero at all ticks. Broad controls start directly from physical rows.

These derivations describe the input design only. Score each actual vector by the independent oracle, including exact zero, ties, both orientations and ordinary controls.

## Physical reconstruction and pilot

The encoder splits each signed integer numerator into bytes through bit 263, a five-bit slice, one more byte and up to six count-weighted individual bits. A power-of-two value scale through 125 keeps every byte in range. For bits 277 through 282 a BF16 unit with the appropriate count at exponent zero suffices. Zero-valued rows carry the remaining mass. Rows with matching exponent, slope and words merge before the deterministic shuffle.

The structural pilot used the fixed byte 0x5a repeated 32 times. It is reserved for the generator only. A preliminary draft carried the serial in low mass bits. The final generator removed that tag before commitment and samples each mass independently. The earlier construction work is retained separately from this lock. The independent decoder in precheck.py validates every intended mass and numerator coordinate in the 1,280 structured pilot requests and checks 4,096 tower parameter combinations, including all possible single-pole omissions. The pilot offers no performance or accuracy evidence.

From this folder run these two commands to check the lock and the structural pilot.

    sha256sum --check --strict SHA256SUMS
    python3 -IBS precheck.py | cmp - pilot.json
