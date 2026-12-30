# Offline review of frozen D64 answers

The enclosure checker independently evaluated all 1,728 original D64 vectors, preserving the BF16 words. It found no disagreements in the original 1/10 decisions or one-billionth error ceilings. All 385 deferral identities matched the ordered CSV and the pinned receipt bytes.

| Batch | Accurate pass | Incorrect pass | Accurate deferral | Incorrect deferral |
|---|---:|---:|---:|---:|
| Initial | 725 | 0 | 124 | 15 |
| Plain | 298 | 0 | 104 | 30 |
| Two cells | 320 | 0 | 107 | 5 |
| Total | 1,343 | 0 | 335 | 50 |

Receipt 1283 in the paired plain batch gave the largest accurate deferred error, between 9.9239988833358% and 9.9239988833359%. Receipt 750 in the paired initial batch gave the smallest incorrect deferred error, between 10.1524160574265% and 10.1524160574266%.

This dense reader is for offline evaluation. It must be excluded from choosing the new certificate, parameters or routes at query time. The reader is a separate implementation in the same research session. It uses the known v2.2 input specification and frozen outputs, so it provides neither new data nor external custody.

## Reproduction

From this directory, select an extracted v2.2 portable folder and a fresh output path. Use CPython 3.12 with the standard library. The observations, fixture declarations, input commitments and CSV are pinned inside the checker. No project Python file is imported or executed.

~~~sh
set -eu
python3 -IBS check_frozen.py /path/to/v22 new-output
cmp verdicts.jsonl new-output/verdicts.jsonl
cmp summary.json new-output/summary.json
~~~

The optimized Python rerun with -O also produced byte-identical outputs. For each row the key consists of batch, family, prefix, direction, core radius and gain. The gate is the original D64 decision. The accurate field is the independent assessment. Each lower_ppq and upper_ppq pair encloses relative error in units of 10^-15. The d64_sha256 field binds 128 bytes in original coordinate order, most significant byte first per word. The line_sha256 field binds each complete line including the newline in observations/directional.jsonl. The summary contains the SHA-256 over all 1,728 concatenated vectors in order.

## Arithmetic

1. Reconstruct the initial and transfer RNG sequences, verifying the original two input digests. Orthogonality of the normalized Walsh map lets us compute the logits in the latent coordinates. Integer logit ticks are 8 times the core dot plus gain times the residual dot, in units of 1/256. The two-cell bias is represented by multiplying both initial token masses by 256.
2. Subtract the smallest score in each query. For x = 2^-232, positivity and the geometric series give 1+x <= exp(x) <= 1/(1-x). Squaring outward 224 times on a fixed-point grid with 512 fractional bits encloses exp(1/256). Outward multiplication then covers every integer power from 0 through 1,536. The program checks positive separation between successive intervals and width below 2^-160.
3. Accumulate lower and upper mass and signed coordinate sums separately. Enclose each true coordinate by interval division. The exact common scale is 2^133 times the product of the integer mass endpoints. This scale also exactly represents each finite BF16 output, including subnormals. No binary floating-point products enter the verifier.
4. Sum coordinate-square minima and maxima about both zero and the returned vector. Accept only if 100 times the squared error upper bound is at most the squared target lower bound. Reject only if 100 times the squared error lower bound strictly exceeds the squared target upper bound. An unresolved comparison stops the run. Exact cancellation within equal-logit groups proves the zero target when applicable, with only zero output allowed.
5. Integer square roots round relative error outwards. Every historical error interval is at most one unit of 10^-15 wide.

The 28 controls exercise coordinate 63, both signs at both exact 10% boundaries and their neighboring BF16 values, positive and negative zero, cancellation, the smallest subnormal, short signed residuals, permutations, and nonfinite inputs. Three orderings of the 132-token large-cancellation example with exact target 256/33 reject zero and accept 7.75.
