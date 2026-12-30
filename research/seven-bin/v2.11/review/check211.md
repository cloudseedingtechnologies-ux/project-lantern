# Static audit of reader211.py

Reviewed reader SHA-256 `a4918d7dbea59f7b81d3ffb1e01955fc1f36657cf0b4fcb1a54c5a095ec65a8d` against the frozen split review, wide reader, shared policy and cofactor. No trial inputs or scores used. Assumptions are a validated bank and the authentic 8,096-byte Wide ROM. The direct branch does not authenticate its own ROM. Zero and magnitudes above 2^60 inherit Wide with the nearest-word gate.

## Two scales, one table

Use t=|T|/2^149. For the two split regions in order, (K,G,b,p) is (22,2448,280,2472) or (27,2366,224,2394), with t ≤ 2^-115 or 2^-89. The Wide coefficient at degree i is floor(2^(2240−35i)/i!). Its shifted deficit at scale 2^p is below 2^(p−2240+35i). Degrees 0, 1 and 2 are exact. The total downward error of the local argument x is bounded by

    0 ≤ 2^p exp(t) − x
      < 1/(1−t) + 2^(p−2240)(2^35 t)^3/(1−2^35 t) + 2·2^p t^(K+1)/(K+1)! < 2.

The middle numerator is at most 2^-8 in both branches. The terms cover Horner floors, coefficient truncation and Taylor tail. This justifies p.local with upper increment two. No factorial division is implicit in x.

Separately W uses J=K!·2^G and r=jt for j=0…6. The deficit at scale J is below 1/(1−r)+2·2^G r^(K+1)/(K+1). This is below 9/8 since r < 2^-112 or 2^-86. The high part at scale J/2^b loses less than 1+9/(8·2^b). Hence the inherited 2^296 gate covers both scales. The larger high slack is at least the high denominator, and the next boundary past any flip changes the signed slack by at least twice that denominator. This preserves the one-step argument and the strict sign of every chosen nonidentity boundary on a certified path.

For the frozen cofactor test write X=exp(t), D for mass and C for the selected signed midpoint polynomial. Its guard proves |C(X)|/D(X) < 2^-32 since the true scaled mass dominates the high denominator. The checked identity h f=C(aD+b′C) with |b′| < 2^32 |a| therefore gives sign(f)=sign(C)·sign(a/h). If the rank flips, the sign remains that of this same boundary.

## Packing and tangent

Let B=2^512, Z the corrected word vector in subnormal units, δ the selected signed steps and V=Z+Bδ. For a bin numerator N, |N·Z| ≤ 2^432 and |N·δ| ≤ 2^299. Centered low-field extraction therefore returns both even for negative totals. In V·V the low field is ||Z||² ≤ 2^272. After shifting once, centered extraction returns w=2Z·δ with |w| ≤ 2^140, and Kδ=||δ||² ≤ 64. The packed norm is below 2^1031. No field overlaps.

Adjacent BF16 spacings are powers of two, so an odd adjacent sum means spacing one. The selected midpoint is Zᵢ+δᵢ/2, since a flip reverses the direction. A strict selected edge thus proves Y differs from P=Z+δ/2. Exact ties alone cannot supply this strictness.

With M(Y)=||Y||²−100||Y−Z||², the equality guard is 4M(P)=4||Z||²+2w−99Kδ=0. On contact,

    2M(Y) = (4Z−198δ)·Y + 100w − 198||Y−P||².

The linear part times D(X) has exactly the seven partial coefficients. Nonpositive coefficients and either one strictly negative coefficient or a strict edge imply M(Y)<0 because X,D(X)>0. This is a valid NO only with the nearest proof, as implemented.

## Magnitude widths and costs

Plug J/(1−6t) into the weight majorant and multiply by 6|T| before the shift. Integer upper bounds are in magnitude bits.

| K | W | Raw product | High | Denominator | Numerator | Adjacent product | Slack |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 22 | 2,518 | 2,555 | 2,238 | 2,398 | 2,531 | 2,532 | 2,533 |
| 27 | 2,460 | 2,522 | 2,236 | 2,396 | 2,529 | 2,530 | 2,531 |

Direct Horner products fit 2,507 bits. The low correction fits 577. The C² and CD coefficients fit 592 and 456 respectively. Cofactor cross checks fit 1,651. The inherited translation bound is below 2^2541 and directed states below 2^2542. With k=(p−160)/2 in {1156,1117}, the split cross sum is below 2^2542+2^(2k)+2^k < 2^2543. All fit 2,559 magnitude bits.

| Worst case under the split review conventions | Products | Adds/subtracts |
|---|---:|---:|
| Split base, including square, without the extra divmod | 4,247 | 4,251 |
| Direct Horner | 27 | 27 |
| Rank changes | 0 | 64 |
| Cofactor with shared square | 118 | 65 |
| Packing and eight centered extractions | 0 | 80 |
| Contact guard and seven partials | 22 | 15 |
| **Total** | **4,414** | **4,502** |

Cofactor products are 49+26+4+39 and additions 36+13+2+13+1. Dots start at their first term. Shifts, masks, comparisons, address calculations and internal rounding logic have the same treatment as in v2.10. Both paths use exactly 64 BF16 divmods. The 20-add slack depends on this accounting convention. The split review's 50-slot allocation has 24 spare 320-byte slots at contraction. Eight extra full slots suffice for seven packed projections and the packed norm. After contraction the 13-term CD and C² arrays each fit four slots with signed 80-byte cells. No extra coefficient table is needed. These are sequential logical bounds, without a native timing or memory claim.
