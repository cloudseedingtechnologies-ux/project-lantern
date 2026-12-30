# Exact synthetic sign controls

From this folder run the following with Python 3.10+ and the standard library.

```sh
umask 077
python3 -IBS verify.py ../contact > replay.json
cmp review.json replay.json
python3 -IBS verify.py ../contact --inputs > polynomial-inputs.json
```

The positional argument names the folder containing `algebra.py` and `integrated.py`. Only those two source files are loaded, after both SHA-256 checks pass. No prior grades, reader images or external data are used. The Linux run used CPython 3.12.14 with affinity restricted to one CPU. Other Python versions can change the environment field. The script prints JSON on success and exits with an error on mismatch. Each input and policy digest uses UTF-8 JSON with sorted keys, compact separators and no trailing newline. Keep large integers exact when reading the JSON.

## Independent checks

For each node m, expand the partial fractions of 1 / (W(x)(x−m+6)), where W has roots −6 through 6 of multiplicity h. Each pole of order v contributes its coefficient times t^(v−1)/(v−1)! to the corresponding exponential's polynomial. Combining these vectors at the chosen rational t and clearing denominators produces primitive integer inputs. Synthetic division separately verifies all normalized matrix rows and their GCDs.

The 48 paired inputs target a transformed polynomial proportional to z^j(1−z) at all leading indices j from 0 to 11. Six threshold inputs replace the second coefficient with −N for N one below, equal to or one above (13h+1)2^k at t = 2^(−k). The 24 individual node inputs cover both signs. Every recovered row is checked including its scale.

A separate degree-84 Taylor enclosure determines the sign of the original uncentered sum directly. For 0 ≤ x ≤ 12t < 1/2, the absolute remainder is at most 2x^85/85! since exp(x) < 2. All comparisons use integers or exact fractions.

## Recorded results and limits

All 78 lifts returned mixed. The refinement certified 62 positive and 12 negative signs with zero disagreements. Four threshold inputs stayed open despite positive oracle signs. A further 954 standalone row controls cover rational comparisons, boundaries, zero and width rejection. The reported peak measures the lift guard alone.

These constructed polynomials need not be realizable banks. The controls do not verify routing, BF16 rounding, the full reader, grade coverage, performance or universal correctness.
