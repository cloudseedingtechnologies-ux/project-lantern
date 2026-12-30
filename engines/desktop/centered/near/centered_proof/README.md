# A larger certified region for the seven-bin centered reader

For \(T/2^{149}\), the new table contains **59,711 signed ticks including zero**. Every integer tick from −4,176 through +4,176 is present. This is a sufficient uniform result conditional on the frozen parent reader's model and transfer lemmas. It preserves the inclusive error threshold of \(1/10\). No reader source, execution path, bank storage, division or query-time instruction changes.

| Proof stage | Positive | Signed including zero | First omitted positive |
|---|---:|---:|---:|
| Desktop Sign Comparison | 1,452 | 2,905 | 113 |
| Astra integer shears | 1,520 | 3,041 | 127 |
| Integer minors, version 1 | 27,645 | 55,291 | 3,823 |
| Bounded quotient check through odd part 4,095 | 28,973 | 57,947 | 4,097 |
| Same method through \(6a<2^{16}\) | 29,855 | 59,711 | 4,177 |

These are nested sets. Relative to Astra the gain is **28,335 positive** or **56,670 signed** ticks. The positive-tick SHA-256 is fdb3067c081e90cdafc37298b04ac5ca8a82c68f4866aa69e6079a3567faf0d5 over increasing unsigned 19-byte big-endian integers. The smallest and largest positive queries are represented by \(T=1\) and \(T=2^{85}\), with gaps in between.

See [PROOF.md](PROOF.md) for the proof, exact examples at 127 and 3,823, and the dependencies that transfer the inequalities to decisions for every legal bank. All new results are finite certificates plus a mathematical argument. They do not establish a success rate on arbitrary queries, a cross-page result, hardware behavior, or a failure at the boundary.

## Checking the result

The four files required for the portable verification are the three gzip witness streams listed below and result_v2/intervals.json. Use audit.py with direct.py beside it. The optional --parents check also requires the archived reader and two Astra result files in the original relative locations. It validates their byte pins, the centered order table and nesting. Neither checker imports the reader or any search code.

From this folder on Linux with CPU 2 available, use

    umask 077
    taskset -c 2 nice -n 18 python3 -IBS audit.py result_v1 result_v2 --parents

For a standalone copy, omit --parents. All 15 generated files matched byte-for-byte on the clean replay recorded in replay.json. The original run used Linux x86-64, CPython 3.12.14, the standard library, CPU affinity {2}, niceness 18, and no GPU. Other platforms can run the Python commands without taskset or nice.

The work is separated into three disjoint gzip streams of JSON arrays.

| File | Rows | Contents |
|---|---:|---|
| result_v1/rows.jsonl.gz | 27,645 | First search, odd \(a\le4,095\) |
| result_v2/extra.jsonl.gz | 1,328 | Previous misses rescued by bounded quotient checks |
| result_v2/newstride.jsonl.gz | 882 | Successful rows for larger odd parts, tested through 10,921 |

Each row is \([a,k,p_6,w_6,p_{12},w_{12}]\). It certifies \(T=a\,2^{149-k}\) and its reflection. A witness \(w\) is an empty list, a single auxiliary index, four integers for two congruences, or those same four integers followed by 0 for the bounded quotient check. The two multiplicities and both proofs are explicit, so verification needs no search schedule.

For a compact list, result_v2/intervals.json gives \([a,k_{\min}]\) with every integer \(k_{\min}\le k\le149\) present. A family absent from the file has no certified positive tick. This representation is verified against the full streams. It does not assert that the sufficient criterion is monotone.

## Verification evidence

* audit.json records the independent, search-free pass over every positive certificate. It checks bounds for 597,100 standard rows using the worst area and common divisor for each family, along with 75,565 auxiliary rows. There are 55,366 integer congruence checks. The 1,623 quotient certificates entail 1,680,103 rectangle points before exclusions and 1,074,994 nonzero candidates retained after coordinate bounds, counting both signs. Every one was excluded by the additional standard row. Three in-memory mutations, an omitted auxiliary at 127, a changed relation coefficient at 191 and a missing quotient marker at 3,823, were rejected.
* direct.py separately builds **all** integer matrix entries for 25 selected positive ticks, including degree transitions, 127, 3,823, 4,176, and \(2^{85}\). It checks 50 standard ranks modulo 1,000,000,007, 600 raw rows and 10,350 exact anchored minors. The general proof supplies full rank throughout the table. The full matrices for two examples and the digest list for all sampled ticks are in direct_records/.
* The rejection controls concern invalid proof records. This work did not run new physical banks. The uniform result uses an analytic bound over all admissible integer coefficient vectors, together with the parent reader's verified hypotheses.
* The v1 search took about 35 seconds, v2 about 19 seconds, direct matrix checks about 7.5 seconds and the full streaming audit about 54 seconds on the above local CPU. These are single-run elapsed times including polynomial preprocessing and unsuccessful search attempts. They do not measure deployed inference speed.

## Reproduction and provenance

Run the generators to fresh output paths. The frozen originals stay in place. A deterministic local comparison against the three saved directories can be run with

    taskset -c 2 nice -n 18 python3 -IBS replay.py

Or generate individually with fresh directory names

    python3 -IBS extension.py fresh_v1
    python3 -IBS quotient.py fresh_v1 fresh_v2
    python3 -IBS direct.py fresh_v1 fresh_v2 fresh_direct
    python3 -IBS audit.py fresh_v1 fresh_v2 --parents

The generation and audit scripts use no network, external libraries, or private data files except for the separately selected --parents check. gzip byte encodings can differ across runtimes, so the portable check uses the decoded certificates and positive-tick digest. replay.py performs a stricter byte comparison within this runtime and removes only its own temporary duplicates.

## What did not work and what remains open

* An initial endpoint-only divisibility pilot found 8,257 positive ticks with first omission 693. A separate exact primitive interpolation experiment also resolved 127, but it required controlling a weighted integration residual. Neither pilot is needed by the final proof.
* At 3,823, directly computing the full anchor-zero minor gcd raised the common divisor of the congruence coefficients by the same factor. The effective modulus did not improve. Keeping the few possible quotient values and excluding them with the existing \(G_0\) row succeeded.
* The final search uses one selected multiplicity per stage and stops on the first unsuccessful \(k\) in each odd family. The files result_v1/failures.json and result_v2/*_failures.json record first misses. In v1, box and continued_fraction denote an unsuccessful two-relation search. In v2, screen and cap refer to search limits. transfer means the common standard-row bound is too large for that choice of proof. They do not imply numerical failure.
* The first final omission, **4,177**, needs a rectangle of 10,881 points for the chosen pair, above the 8,192 search cap. This work makes no impossibility or optimality claim there. A follow-up could inspect this case separately or improve the quotient test without changing any reader operation.
* Original inputs remain untouched. CORE.sha256 identifies the files needed for the documented proof and replay. EXPERIMENTS.sha256 covers the exploratory material separately. The initial scratch calculations and unsuccessful alternatives are kept apart from the proof files by their names. bounds.py and bounds.log have an identified log-base error in a preliminary heuristic, fixed in bounds2.py and bounds2.log. None of these floating-point estimates enters the search witnesses or verification.
