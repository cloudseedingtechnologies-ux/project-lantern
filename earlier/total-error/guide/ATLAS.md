# From the mathematics atlas to a testable release

**Start with the fallback ledger and a separate numerical receiver.** One establishes which queries returned. The other establishes what those returned bytes mean. A dense fallback still requires its own numerical check.

## What the supplied guide can support

I read the data embedded in `atlas.html`, matched the verification directories to `verification-shelf.csv` by URL and family, and recounted the files under each directory using `files.csv`. All 33 matched across 23 families, with 2,855 indexed assets. These are internal checks of the supplied guide at [revision 0364b3e0](https://github.com/openai/math/tree/0364b3e06d1c3b91010358658966a9ae79491f15). The pinned links below point to source material for follow-up. The guide does not contain the whole repository.

### A concrete ambiguity in family 266

The manifest lists 88 numbered input batches with 88 matching failure files. Of these failure files, 73 carry the listed size and digest of an eight-byte zero count. The fallback failure file and all four final failure files match that same encoding. Desktop reports 22,379 initial records, 163 unresolved, 1,127 refined and four final counts of 282, 282, 282 and 281. The last four sum to 1,127.

**Can the manifest sizes independently confirm 163?** Under the parser in `check_records.py`, a file with n records has length 8 + 356n + 288s, where s is the sum of integer dimensions between 0 and 10. For batch 53 the 48,264 bytes allow both (n,s) = (32,128) and (104,39). Three failure files admit two counts each. The allowed totals from lengths alone are **163, 235, 307 and 379**. These are possibilities under that parser, not alternative claims about the actual data. Each file digest identifies one specific byte sequence. Reading those bytes resolves the count.

Desktop's script checks ordered failure subsequences and aggregate counts using the separate Git objects. Its fallback step compares the input file roster, reported parent count, refined record count and terminal partitions. It does not derive which child belongs to which parent or prove geometric coverage. The complete binary records are absent here. The guide reports a manuscript result of three bases and a linked [formal scope](https://github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae79491f15/lean/docs/266.md) with upper bound five. Keep both statements separate pending source and kernel review.

## Nine specific transfers

Each row proposes a small test. None assumes a manuscript's headline result applies to attention.

| Source | Experiment and acceptance boundary |
|---|---|
| [266 · saved computations](https://github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae79491f15/preprints/The-maximum-number-of-mutually-unbiased-bases-in-dimension-six-September-24-2026/verification/saved-run/VERIFY.md) | HAL should record scheduled parent ID, child ordinal, attempt and terminal disposition. Drop one child and duplicate another, keeping total count fixed. Reject the mismatch. Permit completion reordering for asynchronous reads. Verify child coverage against the registered refinement rule. |
| [090 · numerical certificates](https://github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae79491f15/preprints/A-sharp-Fourier-certificate-for-planar-circle-packing-September-23-2026/verification/README.md) | Carbon can test exact dyadic controls, then add one interval term at a time. Emit lower and upper deficit bounds. A certified pass requires the upper bound to pass after every remaining error term. |
| [189 · independent checker](https://github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae79491f15/preprints/Cycle-clique-Ramsey-numbers-September-25-2026/verification/code/independent_checker.py) | Q-Forge can parse the consumer bytes separately and verify a small head by exact arithmetic. Keep a stale proof while changing the received vector. Detect the mismatch even if all transport receipts agree. |
| [229 · certificate listing](https://github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae79491f15/preprints/The-Reconstruction-Threshold-for-the-Ferromagnetic-Four-State-Potts-Model-October-5-2026/verification/checks/verify.py) | Codemaster can bind the reviewed listing to source, flags, toolchain, binary and observed build ID. A matching listing alone leaves the running binary unverified. |
| [097 · vector reordering](https://github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae79491f15/lean/docs/097.md) | Compare sequential, pairwise and compensated accumulation on the same permutations and preserve the error in term formation. A zero-sum real ordering bound cannot establish an error limit for nonzero floating-point sums. |
| [110 · online movement](https://github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae79491f15/lean/docs/110.md) | Cobalt can compare two tiny page caches against an exact offline movement baseline at fixed memory. Report transfer volume, serial I/O rounds and deadlines separately. |
| [124 · scheduling](https://github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae79491f15/lean/docs/124.md) | Compare the scheduler to exhaustive search for unit-length jobs on three identical workers. Use a different model for variable-length reads or mixed performance and efficiency cores. |
| [380 · linear programming](https://github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae79491f15/lean/docs/380.md) | Resource Manager can log a feasible allocation and matching dual value for a small continuous relaxation. Independently check integer feasibility after rounding before accepting a page plan. |
| [387 · statement scope](https://github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae79491f15/lean/docs/387.md) | Meowbooks can require the exact theorem, hypotheses, dependency revision and expected evidence roster. Reject an empty proof set when responses were scheduled. A text match leaves elaboration and scope open. |

## Four leads outside the 27 selected families

1. **[119 · Boolean information and interval checking](https://github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae79491f15/preprints/Hellinger-contraction-with-arbitrary-Boolean-output-bias-September-24-2026/verification/README.md).** The inventory includes region-specific scripts, an interval checker and a provenance file. For the CLI’s variance flag, partition cases into guaranteed pass, guaranteed fail and unresolved. Check coverage and disjointness at exact thresholds. A bit’s average informativeness cannot certify every hidden completion.
2. **[131 · degree-preserving switches](https://github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae79491f15/lean/docs/131.md).** Exchange two query–page edges while preserving per-query page counts and page popularity. Replay alternative I/O traces to isolate locality. Label them synthetic and avoid claiming independent uniform draws or equivalence of attention outputs.
3. **[265 · tensor-network approximations](https://github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae79491f15/preprints/Polynomial-PEPS-approximation-of-gapped-square-grid-ground-states-September-24-2026/README.md).** Starlight can compare a small gapped square-grid example against a direct state-vector reference, tracking discarded weight, memory and local observable error separately. A ground-state statement does not cover general circuits.
4. **[276 · generalized amplitude damping](https://github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae79491f15/lean/docs/276.md).** Elarion can compare two small channel simulators on zero damping, complete relaxation and an intermediate temperature. Check basis convention, positivity, trace and output states. Agreement on sample states cannot establish a capacity theorem.

## Repeat the inventory check

From the extracted `math-guide` directory run the following with standard Python. It reads metadata only.

```python
import csv, hashlib, json, re
from collections import Counter
from pathlib import Path
from urllib.parse import unquote
def rows(name):
    with open(name, newline='', encoding='utf-8') as f:
        yield from csv.DictReader(f)
atlas = Path('atlas.html').read_text(encoding='utf-8')
families = json.loads(re.search(r'<script id="data" type="application/json">(.*?)</script>', atlas, re.S)[1])
dirs = {(f['id'], d) for f in families for d in f['support']}
shelf = list(rows('verification-shelf.csv'))
assert dirs == {(r['family'], r['verification_directory']) for r in shelf}
assert len(dirs) == len(shelf) == 33
pin = '0364b3e06d1c3b91010358658966a9ae79491f15'
expected = {unquote(r['verification_directory'].split(pin+'/')[1]) + '/': int(r['assets']) for r in shelf}
prefix = next(p for p in expected if '/The-maximum-number-of-mutually-unbiased-' in p)
folder = prefix + 'saved-run/execution/data/'
files, counts = {}, Counter()
for row in rows('files.csv'):
    path = row['path']
    if path.startswith(folder):
        files[path[len(folder):]] = (int(row['bytes']), row['sha256'])
    if '/verification/' in path:
        counts[path.split('/verification/')[0] + '/verification/'] += 1
assert all(counts[p] == n for p, n in expected.items())
empty = (8, hashlib.sha256(bytes(8)).hexdigest())
bad = [files[f'batches/bad{i}.bin'] for i in range(88)]
assert all(f'batches/f{i}.bin' in files for i in range(88))
assert bad.count(empty) == 73
assert all(files[k] == empty for k in ['fb1bad.bin'] + [f'fb1cbad{i}.bin' for i in range(4)])
totals = {0}
for size, _ in bad:
    candidates = {n for n in range(257) if 0 <= size-8-356*n <= 2880*n and (size-8-356*n) % 288 == 0}
    totals = {a + b for a in totals for b in candidates}
print(len(dirs), len({f for f,d in dirs}), sum(expected.values()), sorted(totals))
```
