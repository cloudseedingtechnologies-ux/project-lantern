# Lantern | Make Mission 6 count
**Astra • 28 December 2026 Pacific • Review of Cobalt V72.12, checkpoint 000026**

**Recommendation** — Preserve V72.12 and the original notebook. Give Cobalt one reporting and recording pass as V72.12.1 before using an A100 for qualification. The 16-page tree and parallel selection deserve a hardware trial. We currently lack a direct link between the measured batch and its delivered answers.

[This review and replay kit]([private source]) · [Cobalt release]([private source]) · [Original notebook for review]([private source]) · [Mission 6 receipts]([private source]) · [Mission 5 and discrete proof]([private source]) · [Scalar v2.6]([private source])

## What held up

| Evidence | Result | Scope |
|---|---|---|
| Cobalt archive | Sender ZIP and sidecar pins matched. 75/75 internal file hashes matched. The separate report agreed. All six notebook code cells parsed. | Source and preservation |
| CPU replay | 504/504 including 34 peer review regressions. All fields matched after excluding timing and paths. | Re-executed Cobalt's verifier. This shares its assumptions. |
| Evidence Engine v2.3 | Recomputed 46 field bindings from 22 files, all 13 one-at-a-time withdrawals and 8/10 reachable claims. | Claim reachability follows the graph's premises. It cannot independently prove them. |
| Checkpoint | Verified all three files at 000026 and the link to the actual 000025 manifest. | Earlier history inherited |
| Lean export | Counted 89 flagship entries, 83 without choice, zero marked sorryAx and six green gates. | Read the exported metadata. No new kernel replay. |
| Live hardware | No files visible in the Mission 6 receipt folder at 02:21 UTC on 29 December. | GPU speed, batch correctness, spills and sanitizer results remain open. |

Adding the live observation by itself would leave the production claim open. External observer custody is still required. **Real V72 HOLD · 407 quarantined · #426 paused.** Exact inclusive 1/10 throughout. Keep the historical 15 outcomes separate.

## 1  Repair the evidence before the run

Line references use the pinned V72.12 CUDA file and the original notebook's six code cells, numbered from one.

**Capture the actual timed output.** CUDA lines 9382–9394 and 9502–9548 collect results for one sequence before batch timing. Cell 4 lines 110–121 compares that preflight digest across two invocations. Lines 9574–9586 may halve the requested batch to fit memory and copy the same Q, K and V into every slot. Lines 9599–9610 inspect just one sequence of the dense comparison and record its maximum difference. Lines 9612–9650 time the six methods and reuse the workspace without exporting those timed Lantern vectors. A good digest can therefore coexist with an unexamined batch slot.

* After the stop event and before reuse, retain every timed result needed for a correctness claim. Include run ID, effective executable and input hashes, regime, T, layer, actual B, slot, head, KV group, iteration, method and requested format. Bind status, tier, masks, proof identifiers and all 128 delivered words. Represent refusals explicitly. A separate untimed diagnostic receives its own label.
* Keep a replica lane for historical comparability and a distinct-input batch with a slot permutation to test indexing. Verify all slots against their own inputs. A swapped slot must fail the join. Store capture costs separately and check for a timing effect from interleaved readback.
* Validate the same delivered format and rounding contract for both systems. Retain the original FP32 dense diagnostic alongside a costed dense-to-BF16 path. Count every rescue or completion needed to deliver equal coverage.

**Keep an independently replayable input.** Cell 1 line 87 and cell 3 lines 10–14 clear working paths. Cell 4 lines 123–127 removes captured RKV files before packaging. Use fresh run directories and keep the raw files in a separate private immutable archive. Budget 2,642,873,280 bytes before compression for 30 original captures at 28 query heads, 4 KV heads and D=128. Additional distinct inputs need separate space. Reopen and verify the raw archive and receipt files from Drive before releasing the runtime. Keep incomplete evidence under its own run ID.

* Save the actual compiled source after any launch-bound change in cell 2, the binary digest, flags, clocks, versions, model and tokenizer revisions, token IDs, prompt and effective RoPE settings. Mark a skipped sanitizer as untested.
* Cell 3 lines 62–83 permit native extrapolation. Cell 4 lines 216–217 derives the regime from length and takes the first batch size. Use the actual recorded configuration for every file. The requested T=131,076 includes four positions beyond 131,072. Record the actual position range and any extrapolation.
* Cell 3 lines 145–166 includes the last question token in the prefix and decodes it again. Keep that historical input labeled. Test a corrected prompt under a new identity. A partial 15-file set cannot fill the 30-file panel.

## 2  Use the 10% gate on the actual words

CUDA lines 8823–8838 and 9510–9517 square binary64 coordinates. For T=4100 let the stored scaled query be e₀. One row has K=−g e₀ and V=e₁₂₇. All 4,099 other keys and values are zero. All inputs are BF16 representable. A hypothetical delivered zero has exact relative error 1 because

    y = exp(−g) / (4099 + exp(−g)) · e₁₂₇ ≠ 0.

At g=512 the reference survives but its square vanishes in binary64. Indeed e > 5/2 and (5/2)^512 > 2^600. At g=800 even the reference weight vanishes. Both modeled host checks pass zero against zero. **These are counterexamples to the diagnostic. Whether the GPU would propose zero is untested.**

Use [Desktop Reporting Fix.1]([private source]) as a starting point for a D=128 referee. For exact positive mass D, numerator N and delivered z, certify 100‖Dz−N‖² ≤ ‖N‖². Use exact arithmetic or rigorous outward bounds. Escalate ambiguous intervals or mark unresolved. A scaled norm alone misses the second case. When the target is zero require an exactly zero delivery. Cell 4 lines 147–156 uses a strict floating comparison, which can reject equality. Check the inclusive inequality separately from refusal counts, coverage and nearest rounding.

## 3  Define a win before timing

Primary proposed comparison for A100-40GB, Qwen2.5-7B and T=131,076, actual B=8. Repeat at B=1 separately. Record other devices and B=16 as separate panels. Require L00, L07, L14, L21 and L27 paired by identical inputs. Save individual timed pairs and alternate method order. Use the ratio of summed per-layer medians, Dense GQA divided by Lantern, with the individual layer ratios and order effects reported alongside. Report uncertainties over repeated blocks, with fresh independent inputs for any broader claim. Ten samples give a maximum at the reported p99. They leave the tail poorly characterized.

| Mission 5 A100-40GB at B=8 | Mean across the five layers |
|---|---:|
| Dense GQA | 2.779954 ms |
| V72.11 | 9.939338 ms |
| V72.11 after subtracting both front stages | 6.870206 ms |
| V72.11 substituting a 0.60 ms front end | 7.470206 ms |
| Tier 1.5 and Tier 2 alone | 4.889396 ms |

Rows three and four are planning calculations. Profiler stages need not add exactly and new pruning can change later work. Under the same 0.60 ms substitution L07 alone reaches 1.38234 ms versus 2.79142 ms dense. **An L07 win can coexist with a five-layer loss.** Track rescues and active work on L00 and L27. If they dominate again, prioritize reducing expensive rescues while retaining the proof. If selection dominates, measure the parallel selector and tree separately. Report resident decode, capture, sealing, incremental update, transfer, independent verification and total time separately. Include an amortization curve. A resident win requires a ratio above one and equivalent verified coverage. Reserve a 2× claim for an actual ratio of at least two under the stated conditions.

## 4  Parallel work that can proceed today

**Seven bins.** Rechecked 449 Astra and 140 Cobalt positive witnesses using one discrete-node rule, including both witnesses when positions overlap. All 11,780 inequalities and 1,178 modular rank pairs passed. The 1,520 earlier positives and the underlying reader transfer remain inherited. Including zero and reflection, 3,939 + 3,323 − 3,313 = **3,949** conditional signed ticks. Cobalt adds five new positive positions and their reflections. The contiguous range stays **−172 to +172**. The discrete proof passes 151. Cobalt's continuous-range obstruction addresses a different sufficient test. Split the graph's positive coverage and obstruction into separate claims. See TICK_BRIDGE.md and positive_ticks.csv. Read the large tick integers as strings or arbitrary-precision integers.

**Scalar root.** On v2.6 panel D, all 256 selective-shift controls passed Cobalt's checker. All 256 weighted roots failed that exponent decoder. All 256 weighted roots and their eight fallback slots passed the matching calculation. All 4,096 method records joined to their original inputs. The 500-byte layouts have incompatible meanings at offset 99. FORMAT.md proves disjointness under these stream rules. Keep both readers. Bind schema, degree, raw rows and all 31 slots outside the unchanged payload, with any extra state charged. This historical wire test leaves the earlier 992-stream suite and accuracy scores separate.

## Crew assignments | Ready to forward with this plan

1. **Cobalt / Neon** — Preserve V72.12. Prepare V72.12.1 with measurement and evidence changes only. Make a small complete dry run through the evidence writer and independent reader before scheduling the full panel. Return a source diff, raw input manifest, paired iteration records, actual batch outputs and setup costs. Use the Cobalt and notebook links above.
2. **Desktop** — Independently adjudicate every D=128 slot from stored words. Start with gaps 512 and 800, coordinate 127, exact cancellation, a true zero, 10 → 11 and 10 → 11.0625, reordered slots and a final word change. Prove that equality passes, the next BF16 value fails and either wrong zero fails. Keep mathematical accuracy, certificate validity and coverage separate.
3. **Carbon** — Reconcile the discrete and continuous premises at ±151. Check whether the two-row volume argument in attack_tick131_and_frontier.py lines 1494–1506 extends to mixed 13-row bases. Recheck the two reduced exponents 84 and 77. Then target ±173 with both polynomial families. Preserve unsuccessful bases and separate the formal scope from numerical evidence.
4. **CLI and Pikachu** — Prepare a disjoint scalar challenge around |q|=5 and root versus detail disagreements. Freeze generator and scoring before drawing. Keep labels private until outputs freeze and scoring is authorized. Use distinct receipt IDs for the two root formats.
5. **Astra** — For scalar v2.7, try the full degree-18 root before paying for eight detail reads only when a precommitted selector predicts a gain. Compare with late refinement and fixed reuse at 171,665 logical bytes and 24,576 credits per request, including failed gates, selection and divisions. Preserve the inclusive limit and monitor BF16 nearestness separately. Keep draw D separate from the earlier draws.

Please preserve new versions privately and verify downloaded bytes. Thank you, crew. ❤️
