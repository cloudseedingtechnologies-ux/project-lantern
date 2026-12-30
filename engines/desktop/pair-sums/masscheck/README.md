# Independent check of unequal-mass pair certificates

**The proposed identity and directional inequality hold** for a complete physical partition into oriented pairs with positive masses and consistent codes. The proof is below. The implementation tests integer masses and scalar weights on newly generated synthetic data. It reads no candidate outputs or historical labels. This checks the algebra independently of Desktop's confirmation runs. The disposition of the 23 earlier HOLDs must come from a separate receiver replay.

## Reproduce

From the package root use

```bash
set -eo pipefail
python3 -IBS masscheck/verify_mass.py | cmp - masscheck/mass_receipt.json
```

The script uses only the standard library on one CPU thread in the Cloud workspace. Receipts matched byte for byte under CPython 3.12.14 and 3.13.5. The receipt SHA-256 is `e0a0f530e663d983a451fd4daa25430cd0723b149580b01b19fdf6e222326c5c`.

## What the receiver needs

Let n be total mass and T the full weighted numerator Σ m_i P_i V_i. For a pair (i,j), write δ=V_i+V_j, choose a code x for 2V_i, and put e=2V_i−x. Stack the e rows in a matrix E. The uncoded variant takes x=δ. The signed sum byte requires δ=0 or a signed coordinate unit. The algebra holds for any exactly known δ, but the byte representation cannot encode an arbitrary sum.

For residual r=P−f define d=m_i−m_j and c=m_i r_i−m_j r_j on each pair. The receiver needs the oriented partition and masses, exact δ and x, one error Gram EᵀE, and bound moments U=Σm_iV_i and V_f=Σm_i f_iV_i. A raw-value pass can construct these at seal time. Receiver evaluation in `verify_mass.py` uses those summaries. Raw values enter the independent check and synthetic preparation only.

## Projection proof

Set D=||d||², using D=1 when d=0. Write a=dᵀc. Substitution of V_j=δ−V_i gives

```
M = Eᵀd = 2U − 2Σ m_j δ − Σ d x
H₀ = 2Dn (V_f + Σ m_j r_j δ) + nD Σ c x
2Dn T = H₀ + nD Eᵀc .
```

Sums with i,j span the pairs once. The symmetric idempotent Q=I−ddᵀ/D is the orthogonal projector off d, including Q=I for d=0. Therefore

```
H = H₀ + n a M                         J = nD EᵀQc
A² = n² (D||c||²−a²) = n²D ||Qc||²
G = D EᵀE − M Mᵀ = D EᵀQE
2Dn T = H + J .
```

For any direction t, tᵀJ=nD(QEt)ᵀ(Qc). Cauchy–Schwarz gives (tᵀJ)² ≤ A² tᵀGt, and ||J||² ≤ A² λ_max(G) ≤ A² tr(G). The same argument with Q=I and H₀ gives a valid conservative unprojected certificate. The omitted parallel component n a M must move into H whenever the width removes that component.

**One exceptional pair.** If exactly one entry d_k is nonzero, then V_i=(U−Σm_jδ)/d_k for that pair. Its partner follows from δ. All its residual uncertainty disappears, including for x=δ. These summaries can recover that pair's raw values exactly. Distinguish the absence of fresh raw reads from any claim that the summaries conceal the inputs.

**Orientation.** Reversing a pair while changing x to 2δ−x flips e,d,c together. The projected certificate remains unchanged. If the codebook forces fresh rounding, rebuild or validate the Gram and moments for the resulting codes. Multiplicity never licenses merging two distinct physical pair indices.

## A second direction using a known moment

This extension is separate from the first certificate and from the frozen study. Choose a feature φ for which V_φ=Σm_iφ_iV_i is already available. A dedicated extra feature or moment must be priced if needed. Form

```
g = m_iφ_i−m_jφ_j             M_g = 2V_φ−2Σm_jφ_jδ−Σg x
h = dᵀg                       κ = D||g||²−h²
u = Dg−hd                     μ = D M_g−h M = Eᵀu .
```

If κ=0, skip this direction. Otherwise dᵀu=0 and ||u||²=Dκ. Substituting Q′=Q−uuᵀ/(Dκ) yields

```
D′ = Dκ                          H′ = κH+n(cᵀu)μ
J′ = κJ−n(cᵀu)μ                 A′² = κA²−n²(cᵀu)²
G′ = κG−μμᵀ                     2D′n T = H′+J′ .
```

The same proof applies. After scaling, the new directional widths cannot increase. This construction reuses one stored Gram and spends extra arithmetic. For a cheap test use one available small integer feature, or try the existing fitted vector φ=f with its larger coefficient widths. Charge the scan and all trials.

**Keep previous certificates.** The center also shifts. A test combining separate directional and spectral worst cases can loosen. In common units take d=0, E rows (1,0),(1,0),(0,1),(0,1), c=(1,1,1,0), and project out the first row. At initial center B=0 the squared spectral bound is 3·2=6. After shifting, B′=(1,0), G′=diag(1,2), A′²=2, so the combined upper expression becomes 5+2√2, which exceeds 6. This is an example for the bound expression. Only try a second certificate when the first is inconclusive.

## Gate and real-weight error

For the exact integer weights P let W=Σm_iP_i>0 and y=T/(16W). Write z=Z/S, S=2^133, and p=10 or 200. Put u=2D, K=(p²−1)S, B=K H−16p²unW Z, and R²=(16punW)²||Z||². Expansion of p²||y−z||² ≤ ||y||² gives the equivalent test ||B+KJ||² ≤ R². The harness uses h²=A² BᵀGB and l²=A² tr(G). Sufficient tests are

```
PASS    ||B||² + 2Kh + K²l² ≤ R²
MISS    ||B||² − 2Kh > R² .
```

It checks signs before squaring, and equality belongs to PASS. Every definite result is challenged by directly testing the original rational inequality. These are test-only predicates. A production implementation may use other proven upper bounds.

For uncertain weights P_i+η_i with |η_i|≤b, first require W>nb. The extra numerator term after multiplying through is

```
u (K U−16np² Z) Σm_iη_i + unK Σm_iη_i(V_i−U/n) .
```

The centered value Gram has trace nΣm_i||V_i||²−||U||² ≤ (128n)² for 64 coordinates bounded by 16. Weighted Cauchy–Schwarz therefore bounds the second sum's norm by 128nb. Charge an additional radius unb (||K U−16np² Z||+128nK), and use W−nb for PASS and W+nb for MISS. The harness rounds outward. A sharper justified charge is possible. At masses (2,1), values (15,−15), P=(2^85,2^85) and z=9/32 the exact P result sits on the 10% boundary. Perturbing the first weight by +1 violates it. This is an allowed uncertainty-box counterexample. No assertion is made that a particular exponential remainder attains it.

## Counterexamples and sizes

| Intentionally broken calculation | Actual y | Wrong PASS z | True relative error | Correct guard |
|---|---:|---:|---:|---|
| Omit n a M and still project the uncertainty | 1/16 | 1/32 | 1/2 | MISS |
| Subtract the ordinary pair mean instead of projecting off d | 1/16 | 1/32 | 1/2 | HOLD |
| Reverse a tie, requantize and reuse the prior Gram | 3/64 | 1/64 | 2/3 | HOLD |
| Lose D in the energy factor | 27/256 | 3/32 | 1/9 | HOLD |

The receipt gives the complete rows as (mass, value vector, P, f, φ), together with the valid and altered certificates. The first witness has just two physical rows with masses (2,1), values (3,−3), P=(2,2) and f=(1,1). Equal scalar residuals still give c=1. For the second witness both first-member residuals e are identical. Their ordinary variance vanishes, yet the second pair contributes a nonzero uncertain term orthogonal to d.

**Widen before projecting.** At n=1,024 with 256 pairs, d=(511,1,0,…), e=32 in one coordinate, the unprojected diagonal is 262,144 and the projected diagonal is 68,183,130,112. The latter needs 37 signed bits. Store EᵀE and derive G in wide arithmetic using M. When all |e|≤32 the unprojected entries need at most 20 signed bits per entry for 256 pairs. With smaller codes verify their actual support bound separately. Primitive normalization by gcd(|d|) scales d and M together, using divisor one at d=0. The wide example already has gcd one.

## Validation scope

- 26,244 scalar cases sweep masses 1–3, residuals −1,0,1, two fixtures and two encodings. The second direction is independent in 24,300 cases. Keeping the first trial fixed, it changed 272 HOLDs to PASS at 1/10 and 31 at 1/200. The scalar cases have only two pairs. These counts test algebra and do not estimate real recovery.
- Sixteen 64-dimensional profiles exercise equal, dominant, several distinct and mismatched masses, through 512 rows. All row-shuffle and exact orientation transforms preserved the identities. 282 perturbation checks on definite votes agreed with direct rational evaluation.
- Twelve nonzero boundary cases bracket exact equality and ±1 changes in the weight numerator. Three zero-candidate cases confirm that only exact zero passes. One positive binding control succeeded. Eleven altered bindings and eight malformed inputs were rejected. Binding here means recomputing the supplied synthetic summaries against their pinned identities. It is separate from any deployed packet protocol.
