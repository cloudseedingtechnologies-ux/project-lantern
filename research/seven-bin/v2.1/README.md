# Lantern v2.1 · How flat can Lantern be?

Read the 12-page note first. The separate square sheet collects the main expressions. The source for each compiles in two passes with pdfLaTeX and the packages listed in its preamble. The symbol g on the sheet measures distance to the 10% limit after best possible output rounding.

The positive and negative results use different explicit assumptions. Exact real operations are counted. State sizes in these proofs are scalar counts. No elapsed-time, production hardware, end-to-end model or physical bandwidth result is claimed. The 10% target refers to the vector returned by one head on the stored input. Proofs are drafts. Real V72 stays on HOLD.

## Reproduce the finite evidence

Extract the ZIP in a fresh private directory. With Bash, GNU coreutils and CPython 3.12, run the following from the extracted directory.

~~~bash
set -euo pipefail
sha256sum --check --strict SHA256SUMS
for name in bound stream alternation schedule
do
    python3 -IBS "check_$name.py" | cmp - "$name.json"
done
~~~

The calculations are CPU-only and need no network, model, accelerator or extra Python packages. The JSON files contain the saved outputs. The root check scripts are the current versions.

- **bound** brackets all four extrema of the dyadic quadratic by rational Taylor inequalities. It also checks the signed sufficient condition, one-page variance refusal, the low/high pair obstruction and the first-moment counterexample.
- **stream** tests the finite grid and the seeded prefix workload. BF16 casts use exact integer rounding with ties to even, and stop on inputs outside the implemented range. Every issued vector is checked by an independent dense inequality calculation with rational bounds. That second calculation shares the input generator with the decision procedure. For each signed stream the reader updates degree 0 through degree 10 key moments at each append, then evaluates at the next query. An explicit quadratic sum is checked against the maintained moments. The grid is a collection of complete triples. Counts refer to decisions on queries, not independent statistical samples. Overlap counts two passing methods, potentially using different delivered vectors.
- **alternation** verifies seven families with 134 dyadic samples. The factored sign test and direct five-coordinate interval check agree. The largest case needs 2,369 fractional bits in a key, illustrating the variable precision assumption. The keys and queries in this obstruction are not fixed BF16. The values and delivered vectors are BF16 with gradual underflow.
- **schedule** checks 199,136 missing-count and block-end conditions across nine configurations. It tests counts and geometric array-size bounds. It does not establish the probability hypothesis, implement the full hierarchy, or measure runtime.

The development subdirectory keeps the initial, weaker quadratic and the quadratic-only ablation. These are historical calculations. The design parameters were selected during this investigation. The synthetic cases are open checks, with no held-out data. The large grid uses three logit values and the prefix test uses just 17 possible keys. Exact per-key lookup is also possible here. Neither test is an estimate of model traffic.

## Decision and next comparison

The comparison-model lower bound uses Theorem 1.2 of Lotz and Natarajan, as stated in the accessible [theorem preview](https://paperity.org/p/379213091/khovanskiis-bezout-type-theorem-for-pfaffian-functions-a-self-contained-proof-and). The formal reference is on page 10. For a trace with k variables and s exponentials, both O(T+1), the bound for fixed polynomial degree and chain degree one grows at most as 2^{O(s²)} times a constant to the k times (O(k+s+1))^s. The qualitative argument on page 12 also rules out a uniform time bound in that model. The literature comparisons in the note are selective as of 2026-12-27. No assertion of novelty, publication or unrestricted machine lower bound follows.

For an experiment on an authorized trace, freeze the original delivered format and per-head target. Compare untouched v2, quadratic-only and an explicitly costed extension at identical prefix/query identities. Report score span, shift cost, state bytes, update cost, certificate cost, rate and expense of all deferred calls, including final refusals. Verify every candidate with independent high-precision checks and keep the measured results separate from these constructed cases. Baseline 407 remains quarantined. Campaign 426 remains paused.
