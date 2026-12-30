# Pressure tests after the twelve lost exclusions

The archive comparison is retrospective. It found twelve cases that the centered implementation excluded and the fixed lift held. A single square identity recovered eleven. The remaining rotated rank-two case suggested selecting zero-valued coordinates that cannot be explained by rounding all the separate bins to zero. The sparse check and then a packed split were designed using that information. The packed version no longer has a seven-coordinate cap.

Before executing the new comparison, keep both the source rank-two example and its existing transformations. For each $m=2,\ldots,62$ use one copy of the second contact and $m-1$ copies of the first. Use the same masses, first coordinate and elementary rotation. Compare the unmodified construction with an exact mixing for $m\ge3$.

For the mix, replace the four coordinates $(u,p,p,0)$ by
$(u/2-p,-u/2,-u/2,-u/2-p)$, where $u$ is the rotation coordinate and $p$ the first contact. Their squared sums coincide as polynomials. This requires another free slot, so stop matched mixing at 61. Both inputs should preserve the squared error for the same proposal. Challenge sign invariance and check the full margin polynomial and true nearest words. Include deterministic permutations, sign changes, row shuffles and negative ticks. Keep any failed physical encodings. Check exact signs with the independent offline verifier. Report every lost result. Add a harmless bin-crossing control whose proposal passes, a boundary control, identity corruption and missing-nearest tests.

The base reader, single-height alternative, signed-square alternative, seven-coordinate cap and unrestricted packed split will all be compared. No claim of blindness or independence from the original six twins. A program is informative if it shows where a candidate fails. A candidate derived after this experiment would need its own separate record.
