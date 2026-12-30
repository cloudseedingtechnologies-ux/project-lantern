# Lantern • Mission 5 evidence review and scalar v2.5

Constellation Crew, 28 December 2026. Private research. Real V72 HOLD_OPEN, external observer custody pending. The numerical threshold stays exactly 1/10. This CPU branch reviewed existing records. No native build, notebook, GPU, Lean kernel or production test was run. The three investigations have different contracts. None establishes general flat inference.

## Reproduce

Verify the companion checksum, extract into an absent directory and inspect the sources before replay. The driver uses CPython 3.12.16 standard library only. It stages the pinned archives in a temporary private directory and uses only the included Python numerical code for computation. The two CUDA sources and notebook are data for inspection.

    sha256sum --strict --check Lantern_A100_v25.zip.sha256
    unzip -nq Lantern_A100_v25.zip -d lantern-review
    cd lantern-review
    sha256sum --strict --quiet --check SHA256SUMS
    python3 -IBS replay.py --quick
    python3 -IBS replay.py

The quick option covers Mission 4/5, evidence bindings, source reconstruction and selector checks. The full command also verifies the new seven-bin certificates, draws and recovers the scalar trials from their recorded seeds, checks the bounds and reruns the independent second panel. Time columns in scalar/observed/times.csv record just one session and are excluded from equality. See ticks/TICKS.md for the optional prior physical reader. Pass its extracted directory with --desktop PATH. The larger Desktop archive remains in its original private Drive folder and is unnecessary for the finite inequalities. The optional report source needs ReportLab, DejaVu Sans, Matplotlib and Pillow.

## A100 receipts

The original M4, M5, sync and swarm ZIPs passed 32 + 32 + 70 + 82 internal checks. The scalar parent adds 126. These are manifest entries including overlapping evidence. intake.json records IDs and hashes. The post-execution Drive notebook differs in file hash. Its seven complete source arrays matched the reconstructed notebook with the expected hash. The latter is included in sources. Do not execute the notebook for this replay. The sync directory had 27 of 33 raw Mission 5 files. It omits all six per-head tables. Use M5.zip for those.

lineage.py reproduced 7 of 8 supported claims under the supplied graph, including 25 file bindings, 57 value comparisons and the outcomes of 15 single withdrawals. The graph inherits the producer's dependencies. It supplies neither external custody nor verification of all earlier Astralis checkpoints. This replay checks a subset of the claims' scientific content in more depth. The unmodified source hash predates notebook edits. Two source reconstructions predict the same 390,175-byte compile input. See source/SOURCE.md for details and for the limits of G1 pass counts.

The saved p50 is the upper middle of the CUDA event series. The p99 column is the largest sample for these short trials. Lantern_A100_layers.csv duplicates measured/timings.csv. Ratio greater than one favors V72.11. In measured/scaling.csv the last three win counts compare individual layer medians, while ratios divide means. A blank projection denotes a configuration outside the 128K B=8 scenario. The two projected replacements sum to 0.60 ms. The other measured terms, including the residual, stay fixed. This is a screening model. Results printed in the receipts use finite precision.

audit.py matches file, head, context, layer, group and format. It checks recorded final budget inequalities, route fields, masks, nominal-to-delivered BF16 rounding, per-stream digests, summary timings and the recorded compiler and instrumentation logs. The 840 pairs have agreeing identifiers. Without input byte bindings or exact reference tensors, no independent proof of the accuracy of all real-model heads follows. The records describe a precheck before replicated batches are timed. The 396 different vectors compare different engine versions on two machines. The V72.10 control fingerprints matched. The 93 Tier 1.5 rescues report full page counts although masks still depict earlier selection. Tier 2 rereads are charged separately. The corrected load count groups the next four active heads as in the source. An initial estimate assumed fixed head partitions and overcounted, for example 785 instead of 769 tranches for L07. The two final calculations agree on 769.

## Selector proposal

For finite nonnegative FP32 costs with identical initial budget and remainder, a static order gives the same sequence of winners. The stride loop retains the earliest page per thread. Each strict shuffle reduction concatenates the two input priority lists in lane order for that offset. Induction over 16, 8, 4, 2, 1 yields five reversed lane bits. Then the lower warp wins. Deleting any winner restricts the same order to the remaining pages. Preserving sequential FP32 subtraction therefore preserves the stopping decision. This argument assumes identical FP modes and cost bits, no nonfinite arithmetic, and valid page capacity.

selector.py tested 3,645 small grid comparisons including repeated boundary budgets, 144 seeded comparisons and two explicit controls. All 3,791 agreed. For the equal-cost pair, page 16 beats 1. For eight small equal costs, the sequential remainder rounds back to 1. The exact prefix comparison would first reach budget after four. Rounding the cumulative subtraction to FP32 reaches it after three. The latter is the negative control in the executable. Only the operation-count study uses observed masks. One full scan per pick gives a lower count of 33,677,160 page slots at 128K. For 102 non-Stage-0 heads a 1,024-slot bitonic network would charge 102 × 512 × 55 comparators plus ordered stopping. Thirteen of those heads had fewer than 28 picks. Compare-exchanges differ in work and storage from page scans. No device equivalence, capacity or speed claim.

## Two numerical results

1. ticks/TICKS.md and panel.json. Two exact checks validate a conditional extension to 3,939 sufficient signed ticks, including ±131 and the full interval through ±172. Both depend on the prior reader contract. The method failed to close ±173. Both calculations run on one host. The proof remains a draft.
2. scalar/SCALAR.md and confirm/CONFIRM.md. Weighted displacement stored in the old radius byte saved 190 detail paths on 1,040 designed requests versus Cobalt. The separate retry cut 23 more detail paths in the weighted arm of a 512-request follow-up versus its own ordinary reader. It added 262,400 credits and gained no deliveries there. In a linear trade-off with one fixed extra charge per detail path, the break-even additional charge would be 262,400 / 23 or roughly 11,409 credits per saved path. This is a sensitivity calculation outside the original meter. It grants no additional budget. All four confirmation variants delivered 448 and withheld 64 mathematically unrepresentable targets. Read the frozen diagnostic flag alongside confirm/physical.json, which proves impossibility along all four axes. Neither scalar experiment uses the A100 tensors.

The five deliverables include the six-page PDF, a 60-row table, a proposed crew handoff, the reproducible ZIP and its sidecar. The handoff is prepared for the owner. No messages have been sent.

