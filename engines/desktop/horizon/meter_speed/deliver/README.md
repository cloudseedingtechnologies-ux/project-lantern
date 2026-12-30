# Sprint host evaluator

This is an untrusted, standard-library CPython execution path for the existing synthetic Shore and Ripple policies. The policy, packets, pricing rule and evidence format stay fixed. The result measures implementation overhead on a host CPU. It makes no independent accuracy, hardware speed, memory-footprint or model claim.

Load `sprint.py` from this directory in an isolated process under the original source tree. It finds the ancestor containing `horizon13/turbo.py`. The namespaces `sprint.Shore` and `sprint.Ripple` expose `make(raw, H)`, `ask(plan, a, b, cap=24576, rapid=False)`, `receipt`, `response`, `receive` and `verify`. As in turbo, full-cap requests take the optimized path for either value of `rapid`. All lower caps dispatch to the original ordered evaluator. Internal `core(seal, a, b, cap, rapid)` assumes a valid locally prepared compact seal. Use the scalar reader and an independently sourced wire and binding to validate externally supplied results.

## Reproduce

Run from the project root. These are Linux examples for the Cloud CPU used in the checks. Both interpreters were available there. The source inventory and the receipt hashes in `panels.json` refer to the existing checkout. The checks verify them before use.

```bash
umask 077
export OMP_NUM_THREADS=1 CUDA_VISIBLE_DEVICES=-1
(cd meter_speed/deliver && sha256sum --check --quiet SHA256SUMS)
sha256sum --check --quiet meter_speed/deliver/INPUTS.sha256
nice -n 18 taskset -c 2 python3.12 -IBS meter_speed/deliver/verify_sprint.py
nice -n 18 taskset -c 2 python3.13 -IBS meter_speed/deliver/verify_sprint.py
nice -n 18 taskset -c 2 python3.12 -IBS meter_speed/deliver/bench.py main 0
```

For paired timing use a quiet block. Choose a fresh output location. Five rounds place each method once at each position for every stream. Any positive multiple of five is accepted.

```bash
out=$(mktemp -d)
nice -n 18 taskset -c 2 python3.12 -IBS meter_speed/deliver/bench.py main 5 > "$out/main.jsonl"
nice -n 18 taskset -c 2 python3.12 -IBS meter_speed/deliver/bench.py summarize "$out/main.jsonl" > "$out/summary.json"
```

The script initializes public images separately, records initialization CPU and wall times as pairs, warms first and last streams, then alternates stream order. It collects garbage before each method and times one actual preparation and each full charged query. It includes dense Horner routes, sign attempts, screening and actual plans. Import, evidence loading, digest validation, explicit garbage collection and reporting are outside clocks. Per-call timers have overhead. No answer or method is selected by timing. The summary checks rotation, vector lengths, positive times and complete repeated call digests. It reports median paired round CPU ratios (baseline divided by candidate), separate setup/query costs, wall totals and per-stream losses by median CPU. Above one means the candidate used less CPU. Image initialization is separate from warm whole-batch totals.

The paired methods are turbo and Sprint for both Shore and Ripple, plus the historical MirrorLive preparer and original Split reader. The first four must match packet, binding and pinned full call traces. MirrorLive must match its setup, the Split packet and public image, query address, words, verdict, credits, attempts, visits and total read bytes. Historical Split lacks full trace digests. Its remaining fields are checked for repeatability across rounds. The stream route in timing rows is the original Shore stratification across all methods.

## Exact debit rationale

* Private function copies bind replacement callables without changing the original reader modules. Public factor bytes come from the pinned banks. Per-call caches start empty. The final partial ROM blocks cost their actual byte lengths. No answer, decoded wire, factor lookup result or query history is reused across invocations.
* The stable two-pass screen validates every packed field and preserves site order. The compact finish charges seven units per site plus each nonzero increment and five units per executed fixed-lane comparison. All multipliers are narrow. The sign search retains the candidate source, order, writes and failures. Bulk loops run only when the remaining budget covers a complete block or a proved bound. Otherwise they use ordered operations. Facet's separate meter preserves the maximum multiplier update before a potentially refused debit.
* For the sign interval pass, let B be the coefficient limit width (256, 128 or 64) and n the current length (at most 1024, 2048 or 4097, respectively). Consecutive accepted prefix sums differ by less than 2^B. With |tick| ≤ 16 the Q96 Horner magnitude is at most n × (2^(B+96)+1) × (exp(1/32)+2^-95)^(n-1). The three bounds are below 2^409, 2^328 and 2^357. The factor has at most 97 bits. These steps remain narrow and record actual input and intermediate widths. The initial weight product and all bank charges use ordered operations.
* For F105 the positive weight has at most 492 bits and every signed coefficient at most 19. The sum of absolute coefficients per lane is at most 2^18. The monotone denominator bounds its prefixes and all individual weights. Each signed product and running sum contributes its actual peak, including cancellation. The zero comparisons stop at the first hit only in the dense class.
* For grouped medium and high paths, residue factors have at most 489 or 409 bits per limb. All inner products and sums stay narrow. Each block's positive high denominator sum bounds all inner multipliers, including the low residue limbs. The corresponding outer denominator product dominates inner result widths. The outer loops count individual wide multiplications, additions and shifts from operand widths and record exact intermediate peaks. Signed right shifts round down and cannot increase absolute bit length.
* Full-cap compact stages rely on the original reserve. Ripple's distinct-block pass counts one shift and one comparison per projection plus one increment per occupied block. Its maximum 65 is dominated by the following charged schedule arithmetic. Per-call Python object storage, including temporary weighted rows, is outside the logical tariff.

## Verification and limitations

`evidence.json` contains the two local CPU checks and the five-method smoke outcomes. Each run compares 12 plans, 36 requests, 108 exact/short/zero cap responses, selected receiver operations, 18 interrupted or completed sign searches and synthetic kernel controls directly with the ordered programs. The kernel inputs include cancellation, signed extreme projections, partial blocks, sparse lane skipping and width termination. They are distinct from the six physical wires sampled from main and controls. Equal result objects and canonical digests test implementation equivalence on these inputs only. The scalar programs are the source of truth for these comparisons. They share numerical logic with Sprint.

The failed first smoke and a discarded decoder experiment are recorded in `development.md`. Final paired clocks and broader independent ledger checks belong to the integrating run. This package contains no final performance estimate.
