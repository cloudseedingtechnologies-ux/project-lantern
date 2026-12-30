# Sixty bits for one decision

**Claim.** In the fixed scalar model below, 60 bits suffice per query for the verdict and four signed nearest BF16 words, including an option to abstain. At q = +1 or −1, a self-contained fixed-width answer field that must preserve all the strict YES answers with their nearest words needs at least 60 bits. The necessity proof uses legal input streams.

The lower bound permits no input-dependent information outside the answer field. A decoder with a shared input-dependent dictionary, access to neighboring slots or the original stream is a different model. Multiplying the lower bound by 32 would require an additional argument about joint information. The proof gives no lower bound for a system allowed to deliver any accurate vector or to abstain on an arbitrary subset.

## Contract and upper bound

Each of the 2,048 rows contains a key k and four signed value ticks in the inclusive integer range [−128,128]. The scalar query is a nonzero integer of magnitude at most 16. Weights are exp(qk/512). The exact vector Y is the weighted mean of the value ticks divided by 128. Each nearest BF16 word uses ties to even. Exact zero has positive sign. A rounded negative underflow has negative sign. The inclusive criterion is 100‖Y−Z‖² ≤ ‖Y‖² on the actual decoded vector Z. If the nearest vector fails, every finite BF16 answer fails by coordinatewise minimality.

Each coordinate has magnitude at most one. Its BF16 magnitude code therefore fits in 0x0000 through 0x3f80. Use bit 14 for the sign and bits 0 through 13 for the magnitude. Four such lanes use 60 bits.

Why does the decision fit too? Work in units of the least positive BF16 value 2^−133. Let m be the largest decoded magnitude of Z.

* When 11 ≤ m ≤ 255, each nearest-coordinate error is at most 1/2. The subnormal grid, first normal binade and transition from 255 to 256 all have unit spacing. Thus ‖Y−Z‖ ≤ 1 while ‖Y‖ ≥ m − 1/2 ≥ 10.5, a strict pass.
* When m ≥ 256, the upper adjacent spacing at a positive normal magnitude z is at most z/128. The lower spacing can be smaller at a binade boundary. This covers the jump at 256, where the upper spacing doubles. Smaller magnitudes use the previous unit bound. Every coordinate error is at most m/256, so ‖Y−Z‖ ≤ m/128 while ‖Y‖ ≥ 127m/128. This also passes strictly.

Consequently an IMPOSSIBLE record needs only the magnitudes 0 through 10 and their signs, or 5 bits per coordinate. Use unused first-lane value 0x3fff followed by four such sign-magnitude fields and 25 zero bits. HOLD uses 0x3ffe and 45 zero bits. Every YES slot uses the ordinary four lanes. Slots are concatenated little-endian, even slot first, so 32 queries use 240 payload bytes. Reading one slot touches eight consecutive bytes of the payload. Metadata, validation, sealing, operating memory and physical load granularity are additional costs. The decoder checks layout only. A valid-looking bit change or slot permutation can change a verdict, so the outer verifier must bind the exact input, query order, schema, policy and payload.

## Lower bound on physically attainable outputs

Fix q=1, put x=exp(1/512), and shift keys to s=k+128. The common weight cancels. Define

    P₀(X) = 1
    Pⱼ(X) = ∏_{i=1}^j (X^i − 1),     j = 1,...,20
    Lⱼ = ceil(256/j)
    cₛ = ceil(Σ_{j=1}^{20} Lⱼ |[Xˢ]Pⱼ| / 128).

The largest degree is 210. These are legal keys s−128. Direct integer expansion in lower.py gives Σ cₛ = 396. Allocate exactly cₛ rows to each s, plus 1,652 additional rows at s=0. Write nₛ for the counts and D=Σ nₛ xˢ. Then

    2048 ≤ D ≤ 1652 + 396·512/302,

using exp(u) ≤ 1/(1−u) for u in [0,1). Use this same key list for every lane and every target.

Take any signed nonzero BF16 target y of magnitude at most 1/2. For the optional signed-zero controls use ±2^−135 as the aim point. Approximate 128Dy first by its nearest integer a₀. The upper bound on D shows |a₀| ≤ 64D + 1/2 ≤ 1652·128. At each step choose the nearest integer aⱼ to the previous residual divided by Pⱼ(x), then subtract aⱼ Pⱼ(x). The previous residual was bounded by Pⱼ₋₁(x)/2. As xʲ−1 > j/512 we have |aⱼ| ≤ Lⱼ. The new residual is bounded by Pⱼ(x)/2, completing induction.

Every coefficient at s in Σ aⱼPⱼ fits within 128nₛ. It can be split into nₛ legal ticks by distributing up to 128 per row with the chosen sign. Four independent choices fit these same rows because each lane has its own tick. The resulting mean differs from its aim by at most

    P₂₀(x)/(256D) ≤ 20! / (492²⁰ · 2¹⁹) < 2^−136.

Here xʲ−1 ≤ j/(512−j) ≤ j/492. The last strict inequality is the integer test 20! · 2¹¹⁷ < 492²⁰. Hence the result rounds unambiguously to the desired word, including the requested zero sign. Reflecting all physical keys gives the corresponding q=−1 construction.

There are 2·0x3f00=32,256 nonzero signed words through 1/2. Keep four nonzero lanes and discard every tuple in which all four magnitudes are below 11 least units. The upper-bound argument ensures that every remaining tuple gives a strict YES. Therefore a single query can realize at least

    32,256⁴ − 20⁴ = 1,082,535,236,962,455,296 > 2⁵⁹

distinct required answers. A 59-bit fixed field cannot distinguish them. The argument even permits the decoder to know the common key list and the YES verdict.

### Finite check

Run from this directory with CPython 3.12.

    python3 -IBS lower.py | cmp - lower.json

The program constructs every one of 32,258 signed lane choices including zeros. It approximates xˢ on a 256-bit grid with a degree-64 positive Taylor sum. For s≤210 the scaled remainder is below 2·2²⁵⁶/65! < 1. The floor and floor+2 therefore enclose the exact scaled value. Digit search uses one endpoint. Acceptance checks the coefficient budget and both sides of the final error inequality by interval arithmetic regardless of whether any digit was the ideal nearest integer. physical(words) produces the raw 20,480 bytes of an explicit legal stream. Four examples appear in lower.json. The four-lane count is proved by independent lane assembly, without enumerating all tuples.

## Why equality still needs a control

In this physical domain a nearest vector can satisfy the threshold with exact equality only at the zero target, conditional on the Hermite–Lindemann theorem used in Desktop Factor. To see this, write D and the signed tick numerator N as polynomials in X=exp(q/512) after the same key shift. For q nonzero, X is transcendental. If 100‖N−128DZ‖²−‖N‖² vanishes there, every rational coefficient vanishes. At twice the highest occupied exponent, with top tick sum V and count d, this gives 10‖V−128dZ‖ = ‖V‖. If V=0 then Z=0, forcing Y=0. Otherwise ‖Z‖ ≥ 0.9/(128·2048), contradicting the necessary equality condition ‖Z‖ ≤ 20·2^−133 from the small-word proof. This observation is separate from the codec and its lower bound. Keep the inclusive gate for arbitrary proposals and exact zero. A constant target 10/16 and proposal 11/16 give a legal nonnearest equality.
