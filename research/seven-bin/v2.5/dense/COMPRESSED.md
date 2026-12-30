# Delivered vector review

Place compressed25.py next to dense25.py in the dense directory. From the package root use an absent output directory.

```sh
python3 -IBS dense/compressed25.py frozen/requests.jsonl result/delivered.jsonl check_output
cmp check_output/compressed_summary.json dense/compressed_summary.json
cmp check_output/compressed_verdicts.jsonl dense/compressed_verdicts.jsonl
```

The checker matches every key over the entire ledger. It computes a reference BF16 wire from scalar row contributions, excluding j below 48 at n = 1024 and below 46 at n ≥ 4096. The common row weight factor is 2^(j+Lh−42). The early stage multiplies by one plus the floor of 2^17 times the exact rational degree-18 Taylor polynomial at R·k/64. The mature stage multiplies by 3200000 + 38309 (R·k). The omitted overall scale factors cancel in the quotient. Every output component is rounded directly with an integer nearest-even BF16 check.

The dense truth includes all rows. The 512-bit exponential enclosures, signed arithmetic, exact inequality and independent reconstruction of the historical proposal follow READER.md. Each actual error is checked against both the exact one-tenth limit and the corresponding reported upper bound, with no tolerance increment. The final receipt groups changed output words by prefix and seed. These are pointwise observations. They do not prove correctness of every stream state, every allowed query or the algorithm's claimed execution time.
