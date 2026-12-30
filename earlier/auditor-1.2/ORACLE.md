# Independent numerical oracle for the two-lane example

`tests/oracle12.py` computes the registered synthetic vector result without calling an auditor, a producer, a proof generator or a floating-point conversion. The check shares the specified arithmetic and input bytes with the receiver. It can detect implementation disagreement. It cannot establish that a physical device delivered those bytes or that the registration is authentic. It does not evaluate W142 or V72.

Run the standalone controls from the release root with either available interpreter.

```sh
python3.12 -IBS tests/oracle12.py
python3.13 -IBS tests/oracle12.py
```

Each command writes one JSON array to standard output. A nonzero exit signals a mismatch. The 56 deterministic controls include one census of all 65,536 binary16 words, signed zeros, non-finite values, tie rounding, valid full displacements, edge debits, exact tolerance boundaries and reference contradictions.

## Interface

- `expected_output(binary, route, delta=0)` reconstructs 128 delivered bytes.
- `analyze(binary, out, route, reference=None, delta=0)` returns exact `Fraction` quantities for error², actual-input error², target norm², return norm², signed deficit, and ten independent squared edge norms with the corresponding upward grid bounds. It includes the numerical and floating-point verdicts, first maximizing coordinate of the target and return, and a separate reference-consistency verdict and reason.
- `tests()` returns the same JSON-serializable records as the standalone command. A caller serializing `analyze` can preserve exact rationals with `json.dumps(result, default=str, sort_keys=True)`.

Use `bytes` objects with 512 input bytes and 128 return bytes. Route is `active` or `dense`. Delta is a signed integer displacement in Q8 units at zero-based row 2, coordinate 1. Valid displacements can span ±65,535 if the displaced value stays in [−32,768, 32,767]. The oracle checks the range for each call. The receiver separately checks roster membership, domain coverage and the allowed proof kinds. Supplying a displaced dense input here is an arithmetic test only.

Malformed binary layout, non-finite returns and invalid displacements raise `ValueError`. An absent optional interval yields NOT APPLICABLE. A supplied observer interval is an ordered list of two reduced nonnegative rational strings of at most 100 characters each. Invalid syntax, inverted endpoints and exclusion of the actual error yield FAIL. The test compares squared endpoints by integer cross products, without rounding or proof input. The reference applies to the actual input even when an alternate completion is evaluated. Acceptance is inclusive at both endpoints.

## Derivation

Let a, b and c be the first three signed Q8 integers at a coordinate. The fourth is masked. The target is (4a+2b+c)/1792. Write R for nearest-even integer rounding by quotient, remainder and parity. Let

```
D = 2^30 × 3 × 5 × 7 × 1279
G = floor(2^24 / 1279) = 13117
r = 1279 G − 2^24 = −573
u = R(a/4)                          v = R(b/4)
p = R(u G / 64)                     q = R(255 v G / 2^17)
m = R((p + 2 q)/4)
```

Every stage and finite binary16 value is an integer multiple of 1/D. The independently expanded signed differences below eliminate the need to reproduce the receiver's array of intermediate centers. Here h denotes the decoded delivered coordinate.

| Edge | Active signed difference |
|---|---|
| Omitted mass | (4a+2b−6c)/(42×256) |
| Score | 4(a−b)/(30×256) |
| Decoded value | (16u+4v−4a−b)/(5×256) |
| Exponential | 4(u−v)/(5×1279×64) |
| Normalization | (1024u+255v)r/(1279×2³⁰) |
| Hot accumulation | (64p−uG)/2²⁰ |
| Cold accumulation | (2¹⁷q−255vG)/2³⁰ |
| Reduction order | (4m−p−2q)/2¹⁴ |
| Fallback arithmetic | 0 |
| Final rounding | h−m/2¹² |

For the dense route, put k = 256(4a+2b+c) and f = R(k/7). Only two edges can be nonzero. The fallback difference is (7f−k)/(7×2¹⁶). The final difference is h−f/2¹⁶. On either route, when the submitted bytes disagree with the prescribed result, the final difference also includes that disagreement. A separate bit comparison records it.

Check the telescoping sum at every coordinate. For squared edge sum S in 1/D² units and B = D/2²⁴, the smallest upward grid numerator is zero for S=0 and otherwise 1+floor(isqrt(S−1)/B). Squared terms and generated ceilings support different checks. A genuinely tighter proposed upper bound is compared against the exact squared term.

For target y and output h the signed deficit is computed as 49(99‖y‖²−200⟨y,h⟩+100‖h‖²), then verified against 49(100‖y−h‖²−‖y‖²). The decision compares the two squared norms directly. The factor 49 restores the unnormalized mass-squared scale.

The binary16 codec uses integer units of 2⁻²⁴. A subnormal has magnitude equal to its fraction bits. A finite normal with stored exponent e and fraction f has magnitude (1024+f)2^(e−1). For encoding, keep the nearest 11 significant bits, carrying a rounded 2048 into the next exponent. The producer's final integer grid defines positive zero. Either zero sign is numerically zero, while a received negative zero differs at the bit level.

## A reproducible decimal disagreement

Take a=b=0 and set the first three c integers to 6, 30, 108. Return (1,4,17)/256 in those coordinates and zero elsewhere. All other inputs are zero. The three deficit contributions in units of 1/65,536 are 64, −500 and 436. Their sum is exactly zero, so the relative-error test passes at equality. In the v1.1 point calculation the normalized deficit at precision 70 is positive and tiny. At precision 96 its sign reverses. More point precision alone cannot certify the equality.

```python
from decimal import Decimal as D, localcontext
for precision in (70, 96, 256):
    with localcontext() as ctx:
        ctx.prec = precision
        y = [D(n)/1792 for n in (6, 30, 108)]
        h = [D(n)/256 for n in (1, 4, 17)]
        print(precision, 100*sum((a-b)**2 for a,b in zip(y,h)) - sum(a*a for a in y))
```

The observed results are +3×10⁻⁷², −5×10⁻⁹⁸ and +4×10⁻²⁵⁸. This is a disagreement with the diagnostic decimal comparison only. The submitted active path also differs from the prescribed bit model. The numerical equality and the bit model have separate meanings.

## Scope of development checks

In Codex Cloud, CPython 3.12.14 and 3.13.5 produced identical standalone control records. A separate scratch comparison checked 63,488 finite decodes against CPython's half codec, 186,360 signed encode probes at adjacent endpoints and central grid points, and 16,384 coordinates against direct rational stage differences including full signed inputs. Those scratch checks are outside the 56 packaged controls. Both interpreters were on one host. No production inference, traffic measurement or resource qualification follows.
