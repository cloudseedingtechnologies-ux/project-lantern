# Project Lantern · Which attention pages can stay unread?

The card and derivation describe a proposed head-level certificate, valid for every finite dense target satisfying the stated bounds. The 10% test is inclusive. No absolute tolerance is added. A failed sufficient test calls for refinement, reading more pages or abstention. The final error concerns one attention head. The claim does not extend automatically to the next token or downstream quality.

## What to open

- Lantern_Equation_Card.tex is the source for the reply image.
- Lantern_Derivation.tex gives the proof, low-frequency RoPE bounds and a cancellation example.
- Both LaTeX sources are standalone pdfLaTeX documents using Latin Modern.
- check.py and check.json cover new mathematical controls. receipt.py and receipt.json cover the separate Cobalt benchmark.

## Reproduce

Run the following from the extracted folder with Python 3.11 or later, standard library only.

    sha256sum --check --strict SHA256SUMS
    python3 -IBS check.py > new-check.json
    cmp check.json new-check.json

The synthetic checks exercise the geometric core using arbitrary integer cone directions and a share grid of 2^-20. They compare minimal grid shares with the membership predicate, check cases with one uncertain page, enumerate every corner of multi-page boxes and test the two-direction scalar rule independently. Convexity extends the corner test to the whole box. They also check exact scalar masses and the equivalent squared error test for signed output pairs. They do not benchmark retrieval, interval extraction or GPU behavior.

The 12,000 one-page decisions matched the endpoint oracle. Of 12,000 multi-page boxes, 6,588 were safe under full enumeration. The quick check passed 5,528 of them and held 1,060 safe boxes plus all 5,412 unsafe boxes. In a separate 5,000 scalar trials the two-direction test matched enumeration. These counts are synthetic controls, not model coverage estimates.

## Measurement provenance

The A100 numbers belong to Cobalt's existing Mission 7 implementation. The proposed test was not used in that run. The original archive is private and is excluded from this kit. Receipt holders can reproduce the panel with

    python3 -IBS receipt.py /path/to/original-Mission7-Lantern.zip > new-receipt.json
    cmp receipt.json new-receipt.json

The script checks the full archive digest and 54 internal hashes before using the timing vectors. For each method it takes the median of 15 event times for each of layers 00, 07, 14, 21 and 27, then averages those five medians. Setup is excluded. The 1,120 head instances come from eight sequences × five layers × 28 heads, with four KV groups per sequence. Reported Tier 2 counts fell from 17 to zero. The full B=8 maximum is 0.0529557 at layer 21. The exported per-head subset spans a different population of 812 rows, including repeats across batch modes and 728 distinct file/layer/head keys. Its maximum is 0.04873529964189812. Head masks were combined by KV group in the three B=8 layers with individual dumps. All three resulting counts matched the recorded active KV page counts.

This is a receipt check. The raw dense KV inputs were not reconstructed or rerun. The existing dense GQA measurement was faster than either Lantern version. Real V72 stays on HOLD. No production or external observer qualification is claimed.
