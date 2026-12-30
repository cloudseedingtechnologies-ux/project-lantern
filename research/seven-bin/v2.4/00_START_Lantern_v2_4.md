# Lantern v2.4 • Research checkpoint for project lead

**Decision — Real V72 HOLD.** Archived 407 stays quarantined. #426 stays paused. This is a separate offline research version. No sharing changes, native builds, GPU work, production changes or challenge scoring.

[Private pass folder](private-source-omitted) · [Research note](private-source-omitted) · [Equation sheet](private-source-omitted) · [Previous v2.3](private-source-omitted)

## What has changed

The new affine proof works for a whole region of queries and every prefix from 1,024 to 65,536 on one deterministic 64D synthetic stream. The maximum relative error bound is 7.965496% after BF16 output rounding. The threshold stays exactly 1/10. The proof uses a joint bound on the movement of the mean and the normalization error. A positive rank-one update to unnormalized scatter lets 80 blocks cover 64,513 prefixes. It is retrospective. A live system must use data available at that step.

The all-query certificate and the 120 sampled method outputs are separate results. For the latter the dense reader obtained upper errors of 2.415% for affine and 0.544% for quadratic. The affine law only needs 65 × 65 integer moment lanes per anchor. The 101,400-byte figure is a logical payload for this bounded stream. Sealing, arithmetic scratch, retaining a fallback and maintaining additional anchors all have separate costs.

On the earlier D64 data, keep 1,678 valid answers and replace exactly 50. Use Lantern_v2_4_Repairs.csv to inspect each pair. The old 50 errors remain on record. The new selective payload hash is a4c81da7cdc854e619d3c54dd9b8f424443cc697a4334c083b4ac04cd3fdea27. Only the entirely new moment branches avoid a distinct-key table when their summaries are already available.

## Independent follow-ups

**Cobalt / Neon** · [V72.4.1 source evidence](private-source-omitted). Start with Cobalt/COBALT_REVIEW.md and centroid_check.py. Test the scaled page [1, −2⁻⁵⁵, −1, 2⁻⁴⁹, then 124 zeros] in one coordinate. The true offset is 2⁻⁶². Sum raw inputs minus 128 times the stored centroid in one exact accumulator. Supply the 44 matching RKV inputs or reproducible private locations, independent endpoint receipts, real pre-round values, all 64 final words, path events, per-head budgets and page masks. Preserve checkpoint 000013. Compare fully charged dense and candidate routes on held-out sequences.

**Carbon** · [439–443 archive](private-source-omitted). Start with Carbon/SOURCE_NOTES.md and Carbon/evidence/carry.json. Check the predicted 25% false acceptance from the q_lsb = −1074 carry. Normalize when the significand reaches 2⁵³, check ordered containment before forming a radius and either enclose count conversion or cap supported counts. Keep original and corrected versions distinct. Independently contest the 2,000 nominal certificates in Carbon/PROOF.md and 382 boundary impossibility witnesses.

**Desktop** · [Fix.1](private-source-omitted). The repeated handoff counts once. Source-independent Python regrading reproduced the 864 historical misses with matching ordered digest. Review how to bind actual output words to fallback states in V72.4.1. Regrade real input hashes only when raw bytes are available. Static findings and the new instrumented reruns cannot reconstruct missing original records.

**Independent math review** · Try to invalidate the 401 joint slabs, test the absolute center floor and score-domain guard, and check the 80 block inequalities. The next experiment should freeze a small set of anchors on disjoint data before measuring real query coverage. Report refusals, cold starts, update work, exact arithmetic costs and fallback reads. A failed sufficient screen alone never proves that a good answer is impossible.

The research ZIP includes replay instructions in README.md and all data needed for the included offline checks. Original evidence stays under its own version. No crewmate left behind. ❤️
