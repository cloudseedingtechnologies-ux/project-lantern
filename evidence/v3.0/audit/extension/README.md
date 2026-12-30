# Why every query needs a 60-bit independent field

For each fixed q in {−16,…,−1,1,…,16}, at least 32,000⁴ − 20⁴ > 2⁵⁹ different strict YES results occur on legal scalar inputs. A fixed-width field for q alone therefore needs at least 60 bits if it must preserve the nearest BF16 words on all these inputs. The width may depend on q. If the 32 fields occupy disjoint, preassigned bits, **240 bytes** is a lower bound for their combined payload. The parent codec reaches this bound.

Each decoder may know its own q, the layout, and the common key list. It gets no other input-dependent information. Different addresses can use different streams in the proof. Each fixed field must be wide enough for its own worst case. This argument gives no 240-byte lower bound on joint compression, shared dictionaries, input-dependent field layouts, schemes free to choose other accurate words, or policies allowed to abstain on these streams. It excludes integrity and policy metadata.

## Query model

An input has 2,048 rows. Each row holds one integer key k and four independent integer value ticks v, all in [−128,128]. The physical weight is exp(qk/512). Put x = exp(−|q|/512). For positive q take s = 128−k. For negative q take s = k+128. Then s lies in [0,256] and the common factor exp(|q|/4) cancels. If nₛ counts rows and Vₛ sums one lane's ticks at s, that coordinate is

    Y = Σ Vₛ xˢ / (128 D),     D = Σ nₛ xˢ.

The output Z is the four nearest BF16 words, ties to even. Accuracy requires 100‖Y−Z‖² ≤ ‖Y‖². The construction stays strictly inside the rounding cells and accuracy limit.

## Finite polynomial witnesses

For each magnitude, ladder.json gives a sequence of pairs of four-element multisets A and B in [0,46]. A pair means G(X) = Σ_{a∈A} Xᵃ − Σ_{b∈B} Xᵇ with multiplicity. The search used small positive differences between sums of four powers. Only the verified inequalities matter. With F the last G in that sequence, start at P₀ = 1, then take FʰG in listed order for h = 0,…,4. Stop once the certified upper bound is below 2⁻¹²¹. The polynomials have degree at most 230.

For W = 2³²⁰ let rₛ be the floor of W times the Taylor polynomial of degree 210 for exp(−u), u = |q|s/512. On 0 ≤ u ≤ 8 the absolute remainder is at most 8²¹¹/211!, as all derivatives have magnitude at most one. The checker tests 2W·8²¹¹ < 211!, so |rₛ−Wxˢ| < 2 including the floor. For Pⱼ = Σ cⱼₛXˢ this gives

    Lⱼ = Σ cⱼₛrₛ − 2Σ |cⱼₛ|,     Uⱼ = Σ cⱼₛrₛ + 2Σ |cⱼₛ|.

Take L₀ = U₀ = W exactly. Integer comparisons verify 0 < Lⱼ ≤ WPⱼ(x) ≤ Uⱼ < Lⱼ₋₁ and U_last < W·2⁻¹²¹. There are 56 to 62 nonconstant steps per magnitude. Define integer bounds and capacities

    Aⱼ = floor((Uⱼ₋₁ + Lⱼ)/(2Lⱼ)),      j ≥ 1
    R_{q,s} = Σ_{j≥1} Aⱼ |cⱼₛ|
    bₛ = ceil(max_{q=1,…,16} R_{q,s} / 128).

The checker gives Σ bₛ = 1,263. Place bₛ rows at each s and add the remaining 785 rows at s = 0. The counts by s are identical for all queries. Switching signs reflects the physical keys. In particular 785 ≤ D ≤ 2,048.

## Controlling the cumulative residual

For any nonzero signed BF16 aim y of magnitude at most 1/4, choose a₀ nearest to 128Dy. Then |a₀| ≤ 32·2,048 + 1/2 < 128·785. The residual e₀ = 128Dy−a₀ has magnitude at most 1/2. Choose aⱼ nearest to eⱼ₋₁/Pⱼ(x) and set eⱼ = eⱼ₋₁ − aⱼPⱼ(x). Induction on the **entire** residual gives

    |aⱼ| ≤ floor(Pⱼ₋₁(x)/(2Pⱼ(x)) + 1/2) ≤ Aⱼ,
    |eⱼ| = |128Dy − Σ_{i=0}^j aᵢPᵢ(x)| ≤ Pⱼ(x)/2.

This is an existence proof with exact real choices. Each step corrects the previous residual. The approximations used to certify the polynomial bounds add no per-step error to this construction.

The combined coefficient Vₛ = Σ aⱼcⱼₛ fits |Vₛ| ≤ 128nₛ by the reserve inequalities, including the separate constant allocation. Distribute its signed magnitude in chunks up to 128 across the nₛ rows. All four lanes choose their ticks independently on the very same rows. Each resulting coordinate satisfies

    |Y−y| ≤ P_last(x)/(256D) < 2⁻¹²¹/(256·785) < 2⁻¹³⁶.

The least BF16 step is 2⁻¹³³. Hence each desired word is uniquely nearest. Optional signed-zero checks aim at ±2⁻¹³⁵ instead, preserving the chosen sign. These zeros do not enter the count.

There are 2·0x3e80 = 32,000 signed nonzero BF16 words through magnitude 1/4. Exclude tuples with all four magnitude codes at most 10. For every retained tuple the error norm is below 2⁻¹³⁵ and the true norm is at least (11−1/8)·2⁻¹³³. The strict 10% test follows. The number retained is

    32,000⁴ − 20⁴ = 1,048,575,999,999,840,000 > 2⁵⁹.

## Replay

From this directory under Bash, run

    set -o pipefail && python3 -IBS check.py | cmp - certificate.json

The checker uses only Python standard libraries. It verifies the finite bounds, capacity counts, and 128 physical examples. The function physical(q, words) returns 20,480 bytes in little-endian signed 16-bit groups of five, first key then four ticks. The examples choose digits approximately and recheck the resulting signed polynomial directly. In detail, with t = 2¹³⁵y and d = Σ nₛrₛ, the coefficients Cₛ = 2¹³⁵Vₛ − 128nₛt give the sufficient check

    2(|Σ Cₛrₛ| + 2Σ |Cₛ|) < 128(d − 4,096).

This bounds |Y−y| < 2⁻¹³⁶ since WD ≥ d − 4,096. The general count follows from the exact construction. The examples illustrate the encoding and include extra zero controls outside the strictly positive-count argument.
