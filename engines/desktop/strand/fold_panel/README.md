# Fold challenge • independent signed scalar streams

Created independently on Codex Cloud. No Fold candidate code, proposal details or outcomes were inspected. Previous study descriptions supplied the wire contract and ideas about what to stress. All tests here are synthetic. The scored seed is chosen and recorded elsewhere after locking the candidate and this generator. Do not treat either related pairs or 32 addresses on one stream as independent statistical draws.

## Replay

Use an isolated process from this directory on CPython 3.12 or 3.13. There are no external dependencies.

    set -o pipefail
    sha256sum -c SHA256SUMS
    python3 -IBS selftest.py | cmp - pilot/check.json
    python3 -IBS verify.py | cmp - pilot/zero.json
    python3 -IBS pilot/refined_choice.py | cmp - pilot/choiceB.json
    python3 -IBS verify.py --seed SEED_HEX
    python3 -IBS verify.py --seed SEED_HEX --targets

The default seed is 32 zero bytes. The last two commands use the separately recorded hex seed. The compact receipt commits to the exact final line of the targets mode, including its newline. Use a fresh output location. The module generate.py exports cases(seed) for a 32-byte bytes object. It yields 64 tuples (name, family, raw, order). Each raw stream has exactly 2,048 little-endian signed <5h tuples, each field in [−128,128]. Each order is a seeded permutation of −16 through −1 and +1 through +16. Only the wire and current query are numerical inputs. Names, families, expected answers, future queries and seed stay outside the candidate.

A domain-separated SHAKE stream supplies four-byte modulo draws. These draws are reproducible and have small biases. Exact raw duplicates are forbidden. In the unlikely event of a shuffle collision we try up to 64 cyclic shifts of the sorted rows. Every stream contains more than one distinct row. A sorted nonconstant word has exactly one strict descent around the circle and hence no shorter cyclic period. The 64 attempts therefore suffice against at most 63 prior streams.

## Strata

| Indices | Family | What changes |
|---|---|---|
| 00–09 | random | High entropy, saturation and value dependence |
| 10–21 | skew | Uneven occupancy from one to 256 keys |
| 22–29 | permuted | Four identical multisets in independently permuted physical orders, including exact cancellation |
| 30–37 | rounding | Midpoint contact from both sides, exact ties and signed tiny coordinates |
| 38–63 | counts | Thirteen pairs with identical nonzero rows and opposite feasibility at one designated magnitude each |

At signed q set X = exp(q/512). In units of the least BF16 subnormal the true vector is Y = 2^126 Σ X^k v / Σ X^k. The acceptance test on the delivered BF16 vector Z is 100 ‖Y−Z‖² ≤ ‖Y‖². The zero target requires numerical zero. The independent reader uses nearest even and signed zero. A failure of the nearest vector proves all BF16 vectors fail because the squared distance separates by coordinate.

The rounding family uses counts divisible by four. In three lanes the baseline value tick is an odd quarter above 64, a BF16 midpoint after normalization by 128. Two receive polynomial perturbations of opposite sign, and one is exact. The fourth carries a tiny signed difference. The perturbation polynomials have the form P(X) = X^j ∏(X^h−1) with distinct cyclic progressions of strides. Signed coordinate permutations and key reflection are applied per stream. Exact ties and tiny nonzero differences require separate handling.

## Count-only reversals

Each pair covers all 257 keys. The numerator is a common scalar polynomial times a fixed signed integer ray u with maximum magnitude four. At the designated orientation the target is A u / D with A positive, where D is the weighted count. The relative error of returning u equals |1−D/A|. Placing D strictly around either 9A/10 or 11A/10 produces opposite verdicts. The first differing ordinary count moment has order 17 at magnitude one and order 6 or 7 on the other twelve pairs. This follows by the order of vanishing at X = 1, or by the direct integer checks. Only zero-value rows change. The best BF16 words are identical within each pair at the designated signed query.

Generation uses integer synthesis weights on a 640-bit scale. Each move replaces a set of zero-value rows by an equal-size set at other keys. Charge the entire negative part in advance. Starting with the desired bracketing gap less two guard margins, a move of positive size at most the current span can be included or omitted without leaving an uncovered interval. Add its size to the span. Once the span covers the largest adjacent key gap, use consecutive keys for the coarse placement and select the finer moves in reverse. This remains valid for every possible placement of the 36 randomized padding rows, checked by both endpoint inequalities in selftest.py.

For the tightest pair the 99 moves were selected offline from a restricted library of finite differences. Let F(c) be the greatest span attainable by this sufficient construction at a row budget c. Retain F(c−1) and compare F(c−p)+v for each move price p and its largest attainable size v ≤ F(c−p). Larger previous span can only help. The recurrence optimizes this library and rule only. The resulting moves are frozen in the generator. pilot/lift.py and pilot/refined_choice.py preserve the selection. An early trial wrongly assumed each signal coefficient fit a single active row. pilot/choice_a.err records that failure. The revised reserve includes every necessary extra row. Earlier development sources and receipts in pilot are historical, not active generators.

The guard proof bounds synthesized exponential errors by 128 scaled units each. For |qk/512| ≤ 4 the Taylor tail costs less than one unit and the downward Horner errors amplify by at most exp(4) < 64. selftest.py checks integer bounds on the signal and denominator errors, reserve spans and budget. Its construction rows give magnitude, first differing moment, initial support rows, price of the difference, number of moves, combined move and difference price, and remaining coarse rows.

## Independent validation

verify.py rereads the actual wire and shifts the exponent by +4 to avoid negative Taylor terms. At 896 fractional bits, Horner with outward rounding through degree 272 plus one unit encloses every weight. The omitted tail is bounded by twice the first omitted term at eight. The common exponent shift cancels. The exact per-key proportionality test detects constant lanes. Signed quotient intervals use 720 fractional bits in BF16 subnormal units. The nearest words, ties, threshold and pair comparisons are recomputed from these intervals independently of the constructors. The absolute relative-error distance from 10% on the designated pairs lies strictly between 2^−128 and 2^−110 at magnitude one, or between 2^−90 and 2^−48 on the other pairs. The verifier raises on ambiguity. This is offline certification work outside the receiver's resource budget.
