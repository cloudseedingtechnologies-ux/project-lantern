# Why the two 500-byte encodings cannot agree on any legal stream

This observation applies to the scalar **weighted** root in the sealed v2.6 study, and the tight **exponent** root checked by the Cobalt V72.12 package. It is independent of any score or dataset.

Suppose a single root were valid in both representations for the same 2,048 physical rows. It would have the same stored anchor h for the mass column. The mass coefficients n_k are nonnegative integers with sum 2,048, so no cancellation can be factored out of this column. Its stored mass scale is exactly 2,048. Let t be the largest |k−h| with n_k positive.

Cobalt requires the byte at offset 99 to be the unique b in 0 through 7 with b = ceil(log2(max(1,t))). The weighted reader requires the same byte to be the smallest integer R ≥ 1 satisfying

    Σ n_k |k−h|^19 ≤ 2048 R^19.

If b = 0, the byte cannot equal R. For 1 ≤ b ≤ 7 the integer support implies t ≥ 2^(b−1)+1. At least one copy of a key realizes t. Hence

    Σ n_k |k−h|^19 ≥ t^19 ≥ (2^(b−1)+1)^19 > 2048 b^19.

The last strict inequality holds for all seven b. To see this, 2^(b−1)+1 ≥ 3b/2 for b = 1,2 and each subsequent increment of the left side is at least 2. Also 3^19 = 1,162,261,467 > 2^30 = 2,048 × 2^19. Thus R > b, a contradiction. The same argument uses any legal common anchor with exponent ≤ 7. It depends on the row count and moment order. Do not export this as a general statement about other layouts.

The scalar checker mismatch is therefore structural. The byte itself is insufficient to infer the mode by a range check, since a legal small R can still be in 1 through 7. Keep the mode and tree degree explicit. Bind raw rows and the entire immutable tree. Cobalt checks the root and the eight signed fallback shards. Astra's full seal also regenerates the other 22 slots. The new weighted calculation in scalar_compare.py cross-checks the root and eight shards and leaves full-seal validation to the original routine.

## Reproduce the finite check

After inspecting the three pinned Python modules and verifying both parent archives, use their extracted roots as arguments.

    python3 -IBS scalar_compare.py /path/to/lantern_v26 /path/to/V72_12 | cmp - scalar_check.json

The sample is historical D only. It covers 256 streams, 1,024 requests and 4,096 method records. The test uses the original generator and full seal, Cobalt's prefix policy and shard checker, and separate weighted inequalities and rounding-cell checks. It does not rescore the BF16 results or replicate the reported 992-stream test.
