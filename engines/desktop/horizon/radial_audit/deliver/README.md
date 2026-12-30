# Meridian radial checks

This directory contains a separate Python-standard-library audit of the synthetic 2,048-row model. Read PROOF.md for the integer reference and the sign argument. All checks run on a CPU. The calculator reads physical rows and uses unrestricted exact arithmetic. The candidate still faces its original limits. No candidate modifications are required.

## Start from the package root

Supply the graded Horizon correction directories in the order direction, contact controls and main. The names below refer to the research workspace and can be replaced with package paths. The scripts write JSON on standard output. Compare against the corresponding file in this directory.

```sh
python3 -IBS radial_audit/deliver/audit.py work/fangles work/fcontrols work/fmain
python3 -IBS radial_audit/deliver/controls.py work/fcontrols
python3 -IBS radial_audit/deliver/stress.py work/fcontrols
```

The audit hashes each graded receipt's three members before loading its wires. The package manifest supplies the outer source and receipt bindings. The runtime needs meridian11, horizon_fix and their normal dependencies. Neither the numerical referee nor the diagnostic generators use a network connection. Python 3.12.14 and 3.13.5 produced identical JSON in the Debian 13 Codex Cloud workspace.

## Reconstruction from existing streams

This is an **extra sweep of every allowed signed radius** on directions selected by the certificates. Its denominator differs from the original query lists. Some addresses can overlap those lists.

| Input | Compact streams | Relations | Lane and radius checks | Wire and query checks | Direct | Nearest deliveries | Strict exclusions |
|---|---:|---:|---:|---:|---:|---:|---:|
| Direction | 42 | 112 | 636 | 302 | 104 | 296 | 6 |
| Contact development | 12 | 24 | 252 | 168 | 128 | 168 | 0 |
| Main | 20 | 69 | 1,112 | 352 | 136 | 343 | 9 |
| Total | 74 | 205 | 2,000 | 822 | 368 | 807 | 15 |

Four other main streams exceed compact capacity and have no such records. Of the 205 checked relations, 60 are exact identities and 12 contain one transition. The rest have a uniform nonzero quotient sign on the tested radius grid. All 85 proportional copies were independently checked, including 53 with the opposite sign. The sweep found no incorrect word or false exclusion. A successful sweep of emitted proofs leaves open the possibility that an important direction was omitted.

## Synthetic controls

The 19 additional inputs in controls.py produce 97 relations including 32 with two changes. The radius sweep has 2,656 lane checks and 688 wire/query checks. All 688 deliveries match the nearest vector. Separately, 66 exact-price probes and 132 short-cap probes test reader behavior. These are counts of invocations and can revisit a key.

* Positive, negative and mixed pairs have changes at radii of magnitudes 3 and 6. A boundary case has changes at +16 and −16. Transposition exercises vertical rays.
* The three-change quotient has cuts at 3, 6 and 11. The two-cut policy appropriately omits it. A separate wide polynomial exercises the prefix storage guard. Neither omission forced a wrong delivery in these probes.
* A four-root product places all 16 claims in the packet. With 1,024 doubled sites its size reaches the 7,680-byte limit exactly. A companion input uses nonzero BF16 midpoints. A fixed-ratio case exercises division by a site count of three.
* Two transpositions of an order-77 development control give four nearest results. Six altered mathematical terms and eight incorrect receiver bindings are independently rejected.

## A genuine search-budget limit

stress.py constructs three finite-difference lanes with nonzero centered sites on x = y and a fourth, difficult lane of order 77. Each finite difference is formed as a product of integer factors 1 − T^i. For the midpoint inputs each of the three leading orders is 30. The two 733-site wires differ only by the common translation (+3,+3). For any fixed query this multiplies all weights by the same positive constant and leaves the entire exact target unchanged.

| Input | Query | Nearest difficult word | Returned word | Online credits | Uncertainty |
|---|---|---|---|---:|---:|
| tie374 | (1, 2) | 3f00 | 3f01 | 17,348 | 8 |
| tie365 | (−1, −2) | 3f01 | 3f00 | 17,345 | 8 |
| sign | (1, 5) | 8000 | 0000 | 19,943 | 8 |

The two midpoint distances are in [2^−495, 2^−494) from 257/512. The underflow magnitude is in [2^−493, 2^−492). The absolute_dyadic_exponents pair is the pair of base-two exponents of those endpoints. Divide relative_error_upper_1e12 by 10^12 to obtain a strict upper bound on the norm-relative error.

**All 12 physical calls remain accurate.** The highest verified upper bound is below 0.390%. All six difficult-last calls report uncertainty in lane 3. Of those, two produce a different numerical value, one differs in zero sign and three happen to be nearest. Moving the difficult lane first gives six nearest answers without uncertainty. The preparation budget is exhausted in both orders. The negative result concerns coordinate sensitivity and proof completeness. It does not constitute a false accuracy certificate.

## Public functions

Add radial_audit/deliver to the Python search path from a fresh interpreter and import audit.

* `audit.recompute(raw,j,u,v)` reconstructs an arbitrary physical lane on a primitive canonical ray. The returned dictionary includes total, odd, exp, signed_order, cuts and signs. The signs dictionary maps each signed radius to the sign of the centered residual. The cuts tuple lists changes of the factored quotient, first moving out on the positive half-ray and then on the negative half-ray. All change counts are supported. A zero signed order denotes a projected identity.
* `audit.verify_claims(raw,claims)` checks distinct tuples `(j,odd,exp,u,v,signed_order,*cuts)` with optional trailing zeros. It returns a reference dictionary per successful claim and raises ArithmeticError on disagreement or an undecided sign. It assumes zero or BF16-midpoint origins.
* `stress.cases(path)` yields the six development streams as triples of name, immutable raw bytes and query pairs. The path supplies the original contact controls. Input wire pins are embedded in stress.py.

The numerical code intentionally refuses an unresolved enclosure. A new problem with much smaller separations could require a more precise independent check.
