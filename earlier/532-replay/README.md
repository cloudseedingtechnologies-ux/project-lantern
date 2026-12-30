# Project Lantern • 532 safe cases

**Finite result.** All 532 original misses were recovered. The exact two-group formula withheld every one of 25,046 unsafe boxes. The most useful next experiment is to measure page uncertainty and active-summary uncertainty separately on the same frozen traces.

Read Lantern_532.pdf, then METHOD.md. The most compact review path is independent/held.csv, core/gram.py (prepare, expand, pair) and core/grid.py. The seven-field key is A, k1, j1, 2L1, k2, j2, 2L2. Every listed case is on the orthogonal half of the original ordered grid. The order and both signs matter.

## Replay from this directory

Use a fresh extraction. Inspect the scripts. No network, non-standard Python packages, GPU, model or outside data are needed.

    sha256sum --check --strict --quiet SHA256SUMS
    sh replay.sh quick
    sh replay.sh

Quick checks the row list, historical split, exact formula, graph reductions and vertex decisions. Full also runs the original evaluator, planar sweep, streaming screen, larger cases, controls and captures. Set PYTHON=python3.13 or PYTHON=python3.12 before sh to choose an interpreter. Full runs were compared under 3.13.5 and 3.12.16 on the same Debian 13 x86-64 environment. The printed temporary directory retains the replayed outputs. The logs have their ephemeral paths removed. The manifest verifies preserved bytes relative to this package, without establishing authorship.

## Interpreting a result

An input row in the main API is (L,U,x,a) with exact integer coordinates after common scaling. All page summaries must already be conservative, aligned to the actual response and complete. Use the planar code's (x,−a,L,U) convention when switching modules. The streaming gate takes midpoint coefficients from prepare. A valid PASS certifies the supplied mathematical box. A HOLD may indicate an unsafe box or an unresolved bound. It says nothing by itself about the correctness of one sampled response. Invalid input or a missing proof must never be promoted.

As a standalone example, from this directory run

    python3 -IBS - <<'PY'
    from pathlib import Path
    import sys
    sys.path.insert(0,str(Path('core').resolve()))
    from gram import pair,split,assess
    from exact import exact
    rows=[(1,1,(-1,0),10),(0,1,(-16,0),10),(0,1,(0,-16),10)]
    print('old',split(rows),'pair',pair(rows))
    print(assess(rows), exact(rows))
    PY

Expect old False and pair True. Both squared methods pass. Compare the signs of the squared and unsquared deficits. Their numerical margins and maximizing assignments need not agree.

## Evidence and recipe

- baseline/ holds unchanged input material from the previous total-error study. The old evaluator was also replayed directly. The previous saved result matched its checkpoint. heads/ contains its unchanged synthetic receiver and all 60 captured binary32 responses. Provenance and hashes are recorded in PLAN.md and SHA256SUMS.
- independent/ reconstructs the roster using two groups of 32 raw coordinates and signed supports. It imports no candidate method. Results are cross-checked per case. Other paths include a streaming bound and an angular sweep. Different implementations shared the mathematical problem, design discussion, machine and Python runtime. This is internal replication.
- results/many.csv is the full first suite. For n = 3, 4, 8, 12, 16 there are respectively 48, 48, 48, 24, 6 seeds per family. Families use distinct Walsh directions, dense signs, nearly opposing pairs and signs close to a common axis. Every individual coordinate magnitude on a page is k from 16,24,32,48,64. We use the 64 raw entries, so scalar allowances get the factor 8. Twice the mass ranges from 0 or 1 to 2. The active vector per mass is all minus ones with allowance 80. The seed plus n and family reconstruct each page set. lower_failure_bits encodes the upper endpoint choices that defeat the preceding positive integer A.
- The direct evaluator traversed 2,019,840 corners across 696 page sets. At each corner the norm deficit decreases strictly with active mass. The maximum of the least safe thresholds is the box threshold. Rows labeled edge use this first safe positive integer A. Room uses A + ceil(A/4). Outside uses A−1 when positive. The original harness stopped on seed 53240216 when it assumed A was always above 1. Corrected to keep the safe rows and omit only the nonexistent smaller positive integer. One omission, 2,087 rows total. No case discarded for difficulty. A separate check used an exact split scale divisible by three to validate all baseline decisions.
- results/stress.json is a later deliberate stress test. In each column of an n by 64 matrix half the entries are +1, half −1. All page allowances are zero. The fixed vector vanishes. Compare the ceiling of the largest corner norm with one unit below. Complement symmetry lets the direct reference fix one bit. The separate exact fallback visits every combination. Trial keys and worst corners are included. This set falsifies universal adequacy of four levels. It was designed after viewing the first suite.
- results/controls.json, boundary.json and center.json include 1,000 additional integer tests, invalid input cases and the active-summary study. An early internal helper incorrectly permitted a zero user-supplied split scale, which could let a bad synthetic row pass with that invalid argument. It was never used for reported cases. Both split and focus now reject nonpositive or noninteger scales. Eight regression checks confirm this. The archived preexisting numerical receiver is unmodified.
- plane/PLANAR.md and stream/STREAM.md give the separate proofs, detailed structured results and failures. In the planar example the original surrogate test is exact. On the deliberately perturbed full-rank instance only a one-sided certificate is claimed.
- The initial plan, additional controls and known limitations are in PLAN.md, METHOD.md and CLAIM.json. The reference uses Python integers. It is neither a production kernel nor a timing experiment. There is no claim of novelty or formal proof.

## Suggested receiving experiment

Pin query, head, exact output bytes, arithmetic contract, masks and all page summaries. Use a 2×2 comparison on held-out data, with original or refined active summary crossed with original or pair-aware page test. Keep every old proof. Test a cheap screening pass first, record why unresolved groups were refined, and use the capped exact walk offline as an oracle. Compare total time including proof failures, active rescans, additional metadata, saved promotions, all-head group success, p99 and task accuracy. A reference result for an individual head does not certify a served query. Leave live runs and campaign #426 untouched during this review.
