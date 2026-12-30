# Independent Quartz refinement review

Use `verify_extra(rows,q,base,tree,event)` in `audit.py` for a completed, selected native event. It returns True or raises ValueError. The caller handles pricing, allocation of the shared area, the first trace and unselected queries. In particular, code 1 occupies the same bytes as codes 33 and 34 together. The selector must allocate nonoverlapping space across both sizes.

The checker obtains Q234 floors from the earlier independent Quartz reviewer, forms all 2,048 axis products, floors each signed total once to Q344, and recomputes projected zero masks. It checks protected bits across all 544 cells. It independently verifies ordinary HOLD, the selected stored limbs, nested directed intervals, true containment, BF16 proposal and gate, exclusion flags, delivery or refusal, and ordered physical visits. Pricing and trace labels are outside the check.

- With ordinary shift s and extra width b the full quotient is floor(X / 2^(s−b)). Subtracting 2^b floor(X / 2^s) leaves an unsigned limb in [0, 2^b). This holds even for negative X. A masked channel can have a quotient of −1 while its exact interval is [0, 0].
- A numerator drop p below 32 would place every absolute Q344 numerator center below 2^70. Even including coarse rounding and the Quartz radius, every unmasked bound is below 2^135. Twice the BF16 quantum-scaled magnitude is then below 2^262 while the lower denominator exceeds 2^348. The first vote either succeeds or certifies impossibility for a nonzero target. All-masked targets pass immediately. Thus a selected unresolved entry has p ≥ 32.
- Both limb widths divide 8 and 400. No individual limb splits across slots. A five-limb slice fits in slot 31 or spans three 8-byte tails at width 4 and two at width 2. Including the original slot, at most four distinct visits occur.

## Synthetic checks

Standalone Linux CPython on CPU 2. No candidate or scored data used. The mock builds one physical cell and its selected slice with Decimal axis weights. It uses a signed thirteenth difference for the numerator and moves zero-valued rows to tune the denominator near the 10/11 subnormal boundary. Labels in results.json are target offsets in the denominator, with a small synthesis residual. A zero label does not assert an exact tie. The independent referee verifies feasibility.

All 2,976 code and original-slot pairs matched a flat byte map. The arithmetic checks accepted 304 completed events and rejected 324 mutations, including truncation toward zero, protected-bit changes, incorrect order and duplicate reads. At denominator offsets near −1e−16 and +1e−16 the 32-bit refinement resolved YES and IMPOSSIBLE respectively while the 16-bit refinement held. Near ±1e−19 both held. These constructed controls establish possibilities only.

Replay from the project root with the existing independent review dependencies listed in results.json.

```sh
export TMPDIR="$PWD/band_review"
taskset -c 2 python3 -IBS band_review/checks.py | cmp - band_review/results.json
(cd band_review && sha256sum -c SHA256SUMS)
```
