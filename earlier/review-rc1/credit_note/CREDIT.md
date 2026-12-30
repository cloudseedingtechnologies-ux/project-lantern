# Compatible Credit • independent mathematical check

Scope is the signed quadratic formula in CLI’s v1.4 summary. The local v1.4 package, actual signed trees and 15 unresolved large inputs were outside this check. No production accuracy follows.

## What holds

For m unfixed signs, fold fixed signs into C and f, and set

    Q = C + 2 Σ fᵢ σᵢ + 2 Σ_{i<j} gᵢⱼ σᵢ σⱼ .

Each edge contributes once to each endpoint. At k positive signs, let Rᵢ be the sum of the m−1 incident couplings. For 0 < k < m,

    Pᵢ =  2 fᵢ − Rᵢ + 2 sum of the largest k−1 incident couplings
    Nᵢ = −2 fᵢ + Rᵢ − 2 sum of the smallest k incident couplings.

These are individual upper bounds conditional on sign. Maximizing their sum over choices of the k positive indices gives CLI’s C + Σ Nᵢ + TopSumₖ(Pᵢ−Nᵢ). The maximizing rows can disagree, leaving slack. Compute k=0 and k=m by literal substitution. At m=0 return C.

A common interaction γ and common field λ can be extracted before bounding. At fixed k and r=2k−m, removing them subtracts 2λ+γ(r−1) from each positive contribution and −2λ−γ(r+1) from each negative one. The total removed is γ(r²−m)+2λr regardless of the selected k indices. Adding that term back at the same k leaves this precise count upper unchanged. Test CLI’s separate median method with its own residual bound and search allocation. At γ=0 maximize the linear term directly.

## Four signs expose a representation effect

Q = −(σ₁+σ₂+σ₃+σ₄)² has maximum zero. Replace just the fourth sign by its negative. The sign box still has the same maximum.

| Count from 0 to 4 | 0 | 1 | 2 | 3 | 4 |
|---|---:|---:|---:|---:|---:|
| Original upper | −16 | −4 | 0 | −4 | −16 |
| Switched upper | −4 | 0 | +4 | 0 | −4 |
| Switched exact maximum | −4 | 0 | −4 | 0 | −4 |

A testable choice is to add a fixed +1 vertex with edge weights fᵢ, form a maximum absolute-weight spanning forest of nonzero edges using stable IDs for ties, and choose sign coordinates making all tree edges negative. Start the component containing the fixed vertex there, then begin each other component at its lowest ID. Absolute weights and tree choices survive a sign flip. The two resulting orientations differ at most by a global sign on each unanchored component, which has no field. Thus the transformed coefficients coincide under sign switches at fixed IDs. Map any mask back through the recorded switch before checking the original physical objective. A relabeling without stable IDs may change ties.

Run from this folder with a standard Python 3 interpreter.

```bash
python3 -IBS credit_probe.py | cmp - probe.json
```

The probe exhausts ternary coefficients through three signs and adds eight seeded integer examples for each size from four through seven. Across 792 generated inputs, all 7,867 sign representations and 37,617 count bounds passed their checks against 221,181 assignment evaluations. There are repeated equivalent problems. Raw maxima of the upper bounds varied across sign representations for 218 generated inputs. Oriented maxima varied for zero. Compared to the input orientation the proposed rule tightened 984 bounds, loosened 1,190 and left 5,693 unchanged. It demonstrates reproducibility under sign switches. It does not establish a coverage improvement.

## v1.5 test plan

1. Freeze policy, controller thresholds, visit definition and resource limits before receiving new labels. Split by mathematical family and keep equivalent sign switches together. Include zero fields, disconnected graphs, ties, perturbed symmetry and unknown groups. Retain the four known holds as regressions. Report per-family worst outcomes as well as totals.
2. Compare raw, fixed orientation and a paid best-of alternative. A second orientation costs work. Track one shared 256-node counter across signed, count and median trials. Report per-node count scans and sorting work, all frontier transitions and group discovery, proof checks, peak live records including scratch, memory and elapsed time separately. Retain a tighter bound only for exactly the same residual problem, scope and scale. Preserve the original sign guard, full cross terms and complete grouping charge.
3. For each of the 15 scattered inputs independently reconstruct the ungrouped objective from the physical data. Verify the allowance guard. With homogeneous vector x=(1,σ), use symmetric A with zero diagonal, A₀ᵢ=fᵢ and Aᵢⱼ=gᵢⱼ. A candidate rational diagonal d with diag(d)−A positive semidefinite gives Q ≤ C+Σd because every xᵢ² is 1. Check a supplied rational factorization exactly, including zero pivots. In parallel evaluate original-coordinate masks to obtain a lower bound L. A positive L witnesses an unsafe decision. A verified upper U ≤ 0 proves safety assuming the guard passed. Equality L=U establishes the exact maximum. Otherwise keep the bracket and mark any unresolved decision HOLD. Split difficult cases on signs and require complete branch coverage for a global upper bound. Count this reference work separately from the candidate budget.

The 15 large cases remain open until the underlying inputs and reference certificates arrive. A bound on this normalized objective supplies no evidence about delivered model vectors.
