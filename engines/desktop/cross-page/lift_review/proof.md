# Conditional recovery of two crossed lines

Use a vector Laurent polynomial P and projection πᵣ(Xᵖ)=T^(r·p). Assume

    P = G Z + R,    G = 1 or 1−Xᵍ,
    supp Z ⊂ {p : v·p=α} ∪ {p : u·p=β}.

Take three projections u,v,w with D=det(u,v), L=det(w,v), M=det(u,w) all nonzero. Require πᵣG≠0 on all three. Assume R projects identically to zero on every selected direction. For the moment-root discovery argument additionally assume R has lower nonzero homogeneous order than GZ, within the search cutoff. These are conditional statements about a candidate model.

## Discovery

Use the first nonzero homogeneous term of P(exp(tq)), taking a nonzero scalar channel at that order. Under the lower-order assumption this term comes from R, so all selected directions are roots. A root only tests one order. It need not annihilate R or P. With m distinct projective directions hidden by R, its first nonzero degree is at least m.

If πₛP=0 for a primitive exact-zero ray s, choose the primitive integer tangent g with a fixed sign. Along each line s·p=constant, prefix sums of the coefficients terminate at zero. This constructs the factor 1−Xᵍ. A longer step requires separate residue-class checks. On direction r divide by 1−T^(r·g), keeping the sign. Reversing g replaces the quotient by −Xᵍ times itself, shifting both underlying line offsets.

## Identification

Set F=πᵤP/πᵤG, H=πᵥP/πᵥG and J=π_w P/π_w G by exact finite division. Require F,H nonzero, with all vector coefficients of each in a single rational color span, and those spans independent. Then F(1)=H(1)=Z(1,1)=0 by independence.

In coordinates (k,ℓ)=(u·p,v·p), extend unsupported positions by zero. At fixed offsets the combined polynomial has the following coefficients.

    Z[k,ℓ] = [ℓ=α] F[k] + [k=β] H[ℓ].

Away from the intersection this follows from the support condition. At the intersection the right side counts the total sum plus the intersection coefficient. The total sum is zero. Thus even an ambiguous physical split at the intersection gives a unique combined carrier. If the intersection is off lattice both terms must separately vanish by independence.

Since Dw=Lu+Mv, the mixed exponents on the two lines are (Lk+Mα)/D and (Lβ+Mℓ)/D. Choose an exact integer functional φ killing H's color but preserving F's, and ψ doing the reverse. A nonzero two-channel minor supplies both. Within either color the exponents are distinct. Therefore

    Mα = min {D t : t in supp(φJ)} − min {L k : k in supp F},
    Lβ = min {D t : t in supp(ψJ)} − min {M ℓ : ℓ in supp H}.

Take minima after signed multiplication. Maxima give the same offsets. Both offsets are unique in this model, with the orientation of G fixed. In particular a pure two-line GZ alone cannot produce both u and v as leading roots. In q=λu+μv coordinates, the lowest nonzero scalar homogeneous term is cλʳ+dμʳ, multiplied by −q·g if G is present. Here r is the smaller of the two orders of F(exp t) and H(exp t). At least one of c,d is nonzero and the factor is nonzero on both axes.

## Exact admission checks

Check exact divisions, centering, both extrema, every mixed coefficient and every lattice point. For each pair (k,α) and (β,ℓ) use

    p = (v₂k−u₂ℓ, u₁ℓ−v₁k)/D.

Both numerators must be divisible by D. Check key bounds and shifted supports, then form R=P−GZ and check its complete projected coefficients on every required direction. Re-expansion of the final factored packet must recover P, with all original storage and volume limits. Subtraction by itself proves no projection hypothesis. Exact integer arithmetic avoids floating-point conditioning, but division can increase support and total absolute coefficient mass. A unit-step quotient of 1−Tⁿ already has n terms.

## Synthetic checks

The standalone script uses four integer channels. Each polynomial fits one legal row per occupied key plus zero padding.

* The 38-key example uses u=(1,1), v=(1,−1), w=(1,2), g=(1,3). It recovers (−5,9) with nonorthogonal colors and mixed exponent collisions. Reversing g gives (−7,13) and the same multiplied carrier. Using the common zero ray (3,−1) as the mixed view loses both offsets.
* Parallel colors admit offsets (1,3) and (3,1) with identical three projections and a lower-order invisible residual for either decomposition. Another example perturbs only the mixed interior. Both extrema still agree.
* For u=(1,0), v=(1,2), w=(3,4), one color consists of two fourth differences with step (2,−1), starting at (1,0) and (3,−2). Its u and w spectra coincide at T(1+T²)(1−T²)⁴. The other color is a vertical fourth difference. A lower-order residual uses steps (0,1),(2,−1),(4,−3). All three spectra agree with offsets (0,0), yet every inferred point (k,−k/2) in the first line has odd k. The lattice guard rejects it.

Run from the project root on Linux. Checked on CPU 2 with CPython 3.12.14, without importing any project code.

```sh
umask 077
export TMPDIR="$PWD/lift_review"
taskset -c 2 python3 -IBS lift_review/check.py > "$TMPDIR/replay.json"
cmp lift_review/results.json "$TMPDIR/replay.json"
```
