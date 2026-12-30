# Desktop Orbit v1.0.0 · companion ledger audit

This two-coordinate experiment is separate from the scalar EE v3.5 draw. None of its rows enter the recovery count.

[Private Desktop handoff]([private source]). To repeat the check, place local copies of the four artifacts in a scratch directory as `orbit.zip`, `orbit.sha` (ZIP sidecar), `orbit.pdf`, and `orbit.json` (verification receipt). Run from this directory.

```sh
python3 -IBS check.py /path/to/scratch | diff -u receipt.json -
```

The program checks the four pinned byte hashes, manifest coverage, all 161 raw wire slices and 62,651 distinct raw-input/query pairs. It matches Switch to its chosen reader, counts numerical and signed-zero differences against Desktop’s nearest words, reconciles online and preparation credits and checks process-time summaries against saved observations. An empty Orbit packet on a capacity HOLD is encoded as a dash in the query ledger and the empty-byte digest in the stream ledger.

On 32 fresh streams, Switch and Split delivered the same 992 answers by identity and excluded the same 32. Switch resolved 74 numerical rounding differences and 48 sign-only differences. Including setup favors Switch here. Query-only credits favor Split, as do total credits on the historical panel. On the extension, Orbit alone held 80 queries. Switch routed 96 to Split and held none.

The sign follow-up matched the 66 remaining historical sign differences to saved corrections. Its extra credit count is copied from Desktop’s control receipt. The truth labels, nearest words, operation charges per row and timing samples come from Desktop. This is a consistency check of archived measurements and model arithmetic. Independent arithmetic proofs and new timings are outside its scope.
