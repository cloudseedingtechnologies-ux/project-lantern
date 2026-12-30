# Independent path-cost checker

This is a standard-library Python checker for a mathematical subproblem. It uses a sparse minimum-cost flow network. Its inputs are mass and price vectors. It does not load the reader, weighted-median implementation, or any holdout.

## Interface

- `cost(s, A, B)` returns the exact minimum.
- `certificate(s, A, B)` returns `(value, h, z)`. The n−1 signed entries of h use the problem's sign convention. The two implicit boundary flows are zero. The n entries of z are integer site potentials.
- `verify(s, A, B, proof)` checks the supplied witness in linear time without solving the optimization again.

Use signed integer masses s, n nonnegative integer site prices A and n−1 nonnegative integer edge prices B. Empty vectors are accepted together as an empty sum. Malformed vectors raise `ValueError` in the solver and return `False` in the verifier.

## Independent optimality check

Write gᵢ = sᵢ − hᵢ₋₁ + hᵢ. For any potentials satisfying |zᵢ| ≤ Aᵢ and |zᵢ₊₁−zᵢ| ≤ Bᵢ,

    Σ sᵢ zᵢ = Σ gᵢ zᵢ + Σ hᵢ(zᵢ₊₁−zᵢ)
             ≤ Σ Aᵢ |gᵢ| + Σ Bᵢ |hᵢ|.

The checker evaluates both sides with integers, rejects infeasible potentials, and requires equality with the returned value. Consequently any accepted witness attains a valid lower bound. This check runs inside every solve as well.

## Constructing the witness

Add a vertex with supply −Σsᵢ, connect each site to it at price Aᵢ, and retain the original path at prices Bᵢ. Net flow toward the extra vertex is gᵢ. Net forward path flow is −hᵢ. At n = 257 there are 258 vertices and 513 undirected edges.

Start with zero flows and potentials p. Send excess along a shortest residual path to a deficit. An unused edge u → v at price c has reduced length c − pᵤ + pᵥ. On an occupied edge the flow direction satisfies pᵤ−pᵥ = c. Both residual directions then have zero reduced length because cancellation refunds the price. Limit each augmentation to the source excess, destination demand, and any cancellable flow encountered, so it never reverses an occupied edge in one step.

For destination distance d, add max(0, d − distance(u)) to each potential. The shortest-path inequalities preserve feasibility, and both ends of each occupied edge receive the same update. The chosen path becomes tight, maintaining equality on every occupied edge after augmentation. Every augmentation decreases positive excess by a positive integer. There is a path whenever a deficit remains. At termination subtract the extra vertex's potential from all site potentials. Storage is linear in n. Runtime depends on the number of augmentations, with no claim of a strongly polynomial bound.

## Greedy counterexample

Take s = (1,−1,1,−1), A = (4,4,4,4) and B = (4,1,4). Matching the closest opposite sites first costs 1. Crossing the entire path for the remaining endpoints costs 9, so that rule pays 8 locally and spends 9 total. The alternative h = (−1,0,−1) costs 8. The feasible witness z = (4,0,0,−4) establishes the matching lower bound.

## Local replay

From this directory on the tested Linux host, run sequentially.

```bash
umask 077
export TMPDIR="$PWD"
taskset -c 1 python3 -IBS controls.py
taskset -c 1 python3 -IBS -O controls.py
```

Each run passed 22,315 checks. In 17,181 small cases, the solver agreed with both explicit flow enumeration and potential enumeration. Flow enumeration is bounded by total supply after adding the extra vertex. Nonnegative prices allow cycle removal, and every remaining path carries part of the total supply. Other controls cover malformed witnesses, large integers, 5,000 seeded stress cases and 32 synthetic 257-site cases with reversal and sign checks.

The standard and optimized runs took 4.59 and 4.45 wall seconds respectively on CPU 1. Standard median solve time across the 32 original cases was 25.99 CPU milliseconds, including graph construction and internal verification. Median verification of an existing witness took 0.131 milliseconds. Receipts include input-generation time, source hashes and an ordered digest of the 32 costs. A workspace interruption preceded these runs. The solver hash survived and both final receipts were generated from this directory after recovery.
