# Independent numerical referee

**Project Lantern, Desktop review of Astra v2.9, synthetic seven-bin attention only.** Codex Cloud, one CPU thread, standard-library Python. This review used the published model and shared data. The parent conversation already contained the headline totals and a policy excerpt. I wrote a separate arithmetic implementation, without importing or running any producer program. I pinned the referee and its controls first. Then I recomputed and closed all input-only grades before comparing them to the raw results or decisions CSV. This is an internal cross-check. The input design was already known, and the work is neither a blinded external study nor a formal machine proof.

## Findings

| Check | Result |
|---|---:|
| Reconstructed physical input hashes | 2,400 |
| Distinct oriented bank-query hashes | 2,400 |
| Nearest strict passes | 1,044 |
| Nearest exact 10% passes | 480 |
| Nearest strict failures, hence impossible in BF16 | 876 |
| Shifted-policy words matched | 153,600 / 153,600 |
| Words matched over all six policies, including tentative words | 921,600 / 921,600 |
| Raw polynomial enclosures confirmed | 9,600 / 9,600 |
| Extra correct deliveries relative to prior polynomial | 707 |
| Prior correct deliveries lost | 0 |
| Altered-record controls rejected | 9 / 9 |

The 480 equality cases were 240 cubic and 240 pencil cases. None of the 2,400 targets was zero. No coordinate was an exact rounding tie. These equality cases are **relative-error** equalities. The independently tested tie and zero controls live in `selfcheck.py`.

| Reader | Yes | No | Held |
|---|---:|---:|---:|
| Atlas | 299 | 0 | 2,101 |
| Previous polynomial | 817 | 0 | 1,583 |
| Low | 779 | 101 | 1,520 |
| Low shifted | 1,524 | 836 | 40 |
| Wide | 779 | 141 | 1,480 |
| Shifted v2.9 | 1,524 | 876 | 0 |

All six produced the same nearest words per question, even where the certificate was withheld. A held diagnostic is excluded from delivery counts. The 40 outstanding low-shifted cases all had infeasible targets. See `checks.json` for signs, precision frequencies and negative controls. The result only tests this panel. Hardware costs, universal coverage and new research claims remain separate.

## Proof method

The seven rows of `bank` contain the mass and 64 weighted integer coordinate totals in minimum BF16 units. The signed tick is `T` with $|T|\le 2^{149}$. The public call is `solve(bank,T,delivered=None)` in `referee.py`. Use `make_bank(physical_rows)` to accumulate slopes in their original order, also for negative ticks. Optional `delivered` is a list of 64 unsigned 16-bit finite BF16 words, which may differ from the nearest-even result.

For $x=|T|/2^{149}$ and precision $S=2^p$, use the forward recurrence $q_0=S$ and $q_i=\lfloor q_{i-1}x/i\rfloor$. Each stored term underestimates $Sx^i/i!$ by less than two ticks. The first loss is less than one. Each subsequent ratio is at most one half. At the first zero term $q_j$, the remaining exact tail is below four ticks by the geometric series. Consequently the lower partial sum and that sum plus $2(j-1)+4$ enclose $S e^x$. For negative ticks, take a directed reciprocal. Repeated outward integer products enclose all 13 powers, keeping the original slope order throughout the input-only calculation.

Use the lower weights to suggest an index via binary search over all finite positive BF16 magnitudes. For either neighbor with word sum $m$, prove the appropriate sign of $2N_r-mD$. A fast slack bound uses $|N_{jr}|\le 2^{133}D_j$. If needed, enclose the seven signed coefficients directly. Exact equality requires even parity. Signed zeros map to canonical positive zero. Independent coordinate minimization is sufficient because squared Euclidean loss separates.

For the selected word vector $Z$, expand each coordinate's residual by direct convolution, then sum

$$
P_Z(X) = \sum_{r=1}^{64}\big[N_r(X)^2-100(N_r(X)-Z_rD(X))^2\big].
$$

All coefficients are integers. Enclose the 13 signed terms independently. A positive sign or exact zero suffices for delivery. A strictly negative sign at a nearest vector proves infeasibility for every finite BF16 vector. For $T=0$ evaluate exactly at $X=1$. For $T\ne0$, Hermite–Lindemann implies $X=\exp(T/2^{149})$ is transcendental. Each nonzero integer polynomial then has a nonzero value. Any actual zero in a midpoint test or margin is an identically zero polynomial. The algorithm recognizes these through coincident zero endpoints. Doubling the precision eventually separates each nonzero case because $j$ at the stopping term grows at most linearly with $p$ and the monomial degrees are fixed. No absolute tolerance or maximum precision is required for this mathematical argument.

The primary reference needed at most 1,024 bits to prove nearest words and at most 2,048 bits for signs on this set. These are observed precisions of this evaluator. `audit.py` also reconstructs coefficient hashes in the producer's positive-tick orientation and checks every raw interval against a separate direct bound starting at 3,072 fractional bits. The shifted methods report $2^{1920}P_Z(X)$ in that orientation. The unshifted methods report $P_Z(X)$. All 9,600 inclusions resolved on the first pass. The two previous readers supply decisions and words, without those interval fields. Checks on their tentative vectors are separate.

## Reproduce

First verify Astra's v2.9 ZIP and manifest. The ZIP SHA-256 observed by Desktop is `3bafa5d6e4c130f0e8fb4f5c4ee072b726af4a9b46f459ec02caa8439d0368e9`. From this folder, set `base` to a fresh extraction containing `evidence/inputs.jsonl.xz`, `evidence/raw.jsonl.xz` and `Lantern_v2_9_Decisions.csv`. Keep output paths outside both source directories.

```bash
set -euo pipefail
umask 077
base=/path/to/v29
scratch=$(mktemp -d)
sha256sum --check --strict SHA256SUMS
python3 -IBS selfcheck.py | cmp - test01.txt
python3 -IBS grade.py "$base" "$scratch/new.jsonl.xz"
python3 -IBS audit.py "$base" "$scratch/new.jsonl.xz" | cmp - checks.json
```

On Debian 13, CPython 3.12.14 and 3.13.5 produced byte-identical compressed grades, controls and audit reports. XZ library versions may differ. The audit therefore pins the hash of the decompressed rows. No random seed is needed because this uses the 2,400 archived input records verbatim. The output order, keys and reference data are fixed. The controls test all adjacent BF16 values through magnitude one on both sides of every midpoint, a second rational power enclosure, exact zero, both sides of the tolerance threshold, sixteen malformed inputs and nine altered records.

The SHA-256 of `REFEREE.sha256` is `b793543512314af964c0c79f60555c56b41bd051b217c1df3419d5a2462bf6b1`. That file pins the original plan, arithmetic and controls. The hash of the uncompressed grade ledger is `b2fc662000c73c978248ce6ec3fb2e0d49426e8ab1b78a5d8e78390e8f32ff6c`.
