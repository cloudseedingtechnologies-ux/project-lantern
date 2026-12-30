# Independent scalar guard review

**Finding.** The sheet's sufficient inequalities hold with consistent row identities and outward endpoints. At least three improvements follow from the same recorded state. One uses the shared sum and difference spectral budget. Two use the extra moment $\|GB\|^2$ to tighten the upper or strict lower decision. A separate sealing improvement reduces conservative spectral caps. See [the main derivation](METHOD.md) and [the spectral derivation](SPECTRAL.md).

## Replay

From this directory, use one CPU process and the Python standard library.

```sh
set -o pipefail
python3 -IBS check_guards.py | cmp - guard_receipt.json
python3 -IBS check_spectral.py | cmp - spectral_receipt.json
```

Both commands produced byte-identical results with CPython 3.12.14 and 3.13.5 on the Codex Cloud Linux CPU workspace. The controls use independently written synthetic data. They execute no producer programs, read no production values, and do not establish any GPU, model or throughput result.

## What changed

Each of the following examples has eight equally weighted rows and 64 coordinates, with unspecified coordinates zero. Set every score to zero so that $P_i=C$ exactly. The fit is $f=P-r$, which is allowed by the theorem's unrestricted integer base. Each proposed output is BF16. These examples test the geometry, with no assertion about how often an existing fitter produces the same residual.

| Example | Original unsplit | Original paired | New decision | Exact squared relative error |
|---|---|---|---|---:|
| Resolvent | HOLD | HOLD | PASS | 181/32768 |
| Second rejection direction | HOLD | HOLD | MISS | 689/32768 |
| Split spectral budget | HOLD | HOLD | PASS | 9/65536 |

The verifier computes every Gram and residual from the rows. It separately computes the exact attention target as a rational mean. The final code includes two exact 10% boundary passes and both valid and invalid outputs at target zero. A first boundary fixture accidentally used a mean four times too large and failed the expected boundary comparison. The initial test source was retained locally. The corrected fixture's exact squared relative error equals 1/100.

The 1,000 seeded small random controls check bounds against directly evaluated perturbed vectors. In 786 the resolvent upper bound was strictly smaller. A deliberately chosen threshold just above the conservative first-direction cutoff gave 451 strict decisions. The latter is a stress exercise and provides no estimate of natural strict-miss frequency. Separately, exact Schur complements confirmed that 360 of 360 synthetic spectral caps were valid, 274 were strictly smaller than the original cap, and 341 equaled the least valid integer cap. The seeds and per-test scope are in the JSON receipts.

## Essential negative control

Set $V=(12,-4,12,-4)$ in a single coordinate with four equal scores zero. Take $r=(C/4,-C/4,C/4,-C/4)$, again using $f=P-r$. The delivered value $z=1/8$ differs from the true $y=1/4$ by 50%. With correct pairing both methods hold this example. Now compute the Gram on pairs $(0,1),(2,3)$ but the residual difference energy on pairs $(0,2),(1,3)$. The first map makes the centered sum channel vanish, the second makes the difference residual vanish. Combining the two incompatible observations falsely certifies the bad answer even though all scalar energies are nonnegative.

The receiver must bind the two calculations to the same pair partition, multiplicities and ordered key positions. This synthetic error is a regression test. It does not imply that a reported record failed that binding. The portable implementation's split is stated for distinct key entries with equal masses inside each pair. Repeated keys require per-row indices or a verified equivalent multiplicity map.

## Interfaces

`joint_guard.py` provides `split_twice`, `split_decision`, `upper_sq` and `strict_miss`. The variable `b2` means the squared norm of $B$. The integer `c` in the last two calls equals $K A$. For the upper test require a nonnegative lower margin before squaring. Negative or malformed entries are never evidence of acceptance.

`spectral.py` provides `spectral_cap(G)` for a full symmetric integer Gram. For an existing exact eighth power, use `min(trace_G, eighth_cap(A))`. The default is two refinement trials. Both routines require a valid positive semidefinite input by construction.

Retain historical controls and a separate role for each corrected BF16 vector. Arithmetic verification and the statistics on the 1,728 and 288 development cohorts are different claims.
