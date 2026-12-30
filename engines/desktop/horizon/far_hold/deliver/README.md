# Far Hold v1

Private synthetic planar test data and an independent numerical reference. Commit this package and the candidates before drawing a study seed. No candidate output, candidate implementation, model, study seed or scored run was used here. All 24 streams form one designed stress test. Related streams and queries preclude independent-sample estimates.

## Reproduction

Check SHA256SUMS against the separately retained digest. These isolated examples use the public ascending-byte pilot. Select an authorized CPU.

~~~sh
umask 077
set -C
sha256sum -c SHA256SUMS
pilot=000102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f
taskset -c 3 nice -n 19 python3 -IBS verify.py --seed "$pilot" > pilot-reference.json
taskset -c 3 nice -n 19 python3 -IBS wire.py --seed "$pilot" > pilot-wire.json
taskset -c 3 nice -n 19 python3 -IBS controls.py > local-pilot.json
cmp pilot.json local-pilot.json
sha256sum pilot-reference.json pilot-wire.json
~~~

Compare the last two hashes with stdout_sha256 and wire_stdout_sha256 in pilot.json. For a study run replace seed and destination names for verify.py and wire.py. Each accepts exactly 64 hexadecimal digits and writes one compact JSON document ending with LF to stdout. Preserve the complete original draw and any failed checks. Never redraw on a failure.

The function cases(seed_bytes) in generate.py takes 32 bytes and yields 24 tuples of (name,family,rows,queries). Each stream has 2,048 ordered row tuples (x,y,v0,v1,v2,v3) of integer ticks in [−128,128]. Each schedule contains 64 distinct ordered integer pairs (a,b) with 1 ≤ |a|+|b| ≤ 16. A pair-specific SHAKE256 stream chooses embeddings where specified, signed axis transformations common to queries and sites, lane permutations, row shuffles and query draws without replacement. Paired variants share the query order. The primary constructed direction is in the first quartile, its opposite in the last. Other marked queries have random positions.

* verify.py emits format far-hold-v1, lowercase seed, generate_sha256 of the source actually loaded and rows in generator order. Each record has name, family, raw, j, a, b, words, zero, ties and verdict. Here raw is SHA-256 of the concatenated little-endian signed <6h tuples and j counts distinct planar sites. The function reference(rows,query) returns the four numerical fields only. The four unsigned BF16 patterns are included even on an impossibility finding for independent checking. Integer masks use bit i for lane i. An exact zero gives +0. Strictly negative underflow gives 32768 with no zero bit.
* Optional wire.py emits SHA-256 of the canonical 20,480-byte wire, raw and ordered query SHA-256 for each stream. Encode the six ticks as tick+128 at bit offsets 0,9,18,27,36,45 in a little-endian seven-byte word with two zero high bits. Append 6,144 zero bytes after 2,048 rows. Check the decoded rows against the originals. The query digest uses concatenated signed <2b pairs.

## Independent reference

Shift each h = ax+by by 2,048. The common exponential multiplier cancels. Form counts c and four signed sums v for each shifted score t. With T = exp(1/512), D = Σ c T^t > 0 and A = 2^126 Σ v T^t, the physical target in units of 2^−133 is X = A/D. This includes division by 128.

T is transcendental since T^512 = e is transcendental. Therefore a rational lane occurs precisely when v_i/c is constant over occupied t. Exact cross-multiplication covers these lanes, including every exact midpoint and zero. For the others, sum the rational Taylor series for T through term m. The positive remainder is below 2/(512^(m+1) (m+1)!). Choose m so this is below 2^−p. The floor of the scaled sum and that floor plus two give inclusive endpoints. Repeated integer squaring and multiplication with outward rounding enclose every power T^t. Positive and negative coefficients use opposite endpoint orders. Try p = 640,1280,2560,5120, stopping on complete certification.

For a magnitude x in minimum units the spacing is 2^d, d = max(0,bitlength(floor(x))−8). Round x/2^d to nearest integer, ties to even, then add 128d to get the magnitude bits, naturally carrying at a binade edge. Set the sign of each strictly negative value. Nonconstant lanes require agreement of both signed endpoint words. A componentwise nearest vector z minimizes sum of squared errors over all BF16 vectors.

Compare 100 Σ(A−zD)^2 with Σ A² using integer intervals. Equality passes. A strictly larger left side proves IMPOSSIBLE for every BF16 vector. Proving the reverse weak inequality yields POSSIBLE. For ambiguity, direct convolution tests whether the difference is identically zero as an integer polynomial. An unresolved final interval aborts the document. These offline costs do not measure online work, hardware or model performance.

## Designed contrasts

The bands 1–257, 258–381, 382–558, 559–2,048 each receive six streams. Directions below precede the signed axis transform.

| Pair | Spatial support | Intervention |
|---|---|---|
| 00–01 | 4, 4 | A common key translation preserves every normalized result. Two exact signed midpoints and two projected zeros coincide at (1,−3). |
| 02–03 | 256, 257 | Signed vertices from eight planar edges. Perpendicular queries cancel by pairing vertices along an edge. Move one physical row by a y tick to break eight such contacts. |
| 04–05 | 256, 256 | A matched pair at (3,2) straddles the scalar boundary 10/11 with signed coordinates. |
| 06–07 | 258, 258 | Keep 4(T−1)^13 at (1,0). Redistribute zero-valued mass between occupied sites so only the denominator changes. Nearest words agree while feasibility flips. |
| 08–09 | 340, 340 | A longer signed pair at (1,3) with nonuniform multiplicities. |
| 10–11 | 380, 380 | The product ∏ (T^k−1)^(9−k) for k from 1 through 8 perturbs a positive midpoint. A negative exact midpoint and two opposite signed underflows coexist at (1,0). |
| 12–13 | 382, 484 | Use 180 then 231 transposed off-diagonal pairs of a 22-by-22 array and all diagonal sites. Antisymmetry forces sixteen signed diagonal cancellations. |
| 14–15 | 512, 512 | Couple opposite scalar boundaries at (3,4). |
| 16–17 | 558, 558 | A one-row relocation changes projected support at (7,9) from 341 to 342 while preserving spatial support. |
| 18–19 | 559, 559 | The analogous 45-factor product ∏ (T^k−1)^(10−k), k from 1 through 9, changes two signed underflows beside a stable nonzero coordinate. |
| 20–21 | 1,536, 1,536 | A 1,024-bucket projection at (5,3) couples two opposite signed subnormal midpoints, a gate crossing and a signed zero switch. |
| 22–23 | 2,048, 2,048 | A fully distinct projected stream at (11,5) couples scalar boundaries at high cancellation order. |

### Contact recipes and negatives

The five fit pairs use B_n(T) = ∏_(j≤n) (T^step_j−1) for explicit step lists S and L. During design a heuristic chose the next step d using squared coefficient norm minus lag-d autocorrelation, penalized by a mild power of d. A high-precision Decimal estimate fitted each residual by shifted signed multiples of successively smaller products, rejecting combinations outside tick capacity. All choices are fixed integers. Generation and certification use no floating point, search or candidate outputs.

For width w use r,s = divmod(2048,w), multiplicity r+1 for the first s buckets and r elsewhere. Choose sites with original score i−floor(w/2). A term (n,h,k) denotes k T^h B_n(T). Expand into integer coefficients and split each bucket's lane totals into balanced floor and ceiling ticks. Below A, B and E denote products scaled by 2^126 and divided by Σ c_i T^i. A and B use their fit terms. E uses the terminal unit product from FITS. The origin shift cancels. The side σ is −1 then +1.

* Widths 256 and 340 use (A+σE,−A−σE,E,0), with A near 10/11.
* Widths 512 and 2048 use (A+σE,−B+σE,−E,0), with A near 10/11 and B near 10/9.
* Width 1024 uses (A+σE,−A−σE,B+8σE,σE). The intended contact has A = 7/2 and B = (600−√1075.5)/99, the smaller root of 100[1/2+(B−6)^2] = 24.5+B². An early draft copied three coefficient entries incorrectly and missed this paired crossing. The pilot caught the failure before study lock. The current source carries corrected terms and a regression for words and verdicts.

At all five marked directions the negative side is impossible and the positive side feasible. The verifier has no access to these expected labels. The independent product check in controls.py forms direct Taylor bounds for exp(h/512) on [0,8] at p = 704. Through degree M−1, the tail is below 2·8^M/M! for M ≥ 16. It evaluates the factors without coefficient expansion, certifies strict rounding cells and signs, and brackets −99 Σ X² + 200 Σ X z − 100 Σ z². The two integers k per width in pilot.json contact_upper_decades prove each nonzero absolute residual below 10^−k in squared minimum units.

## Validation and continuation

One disposable validation seed uses bytes 00 through 1f in order. The package checks digest stability, physical support and order, malformed inputs and wires, midpoint sides and ties on both signs through one, the inclusive equality rule and a deliberate inequality, all 4,097 shifted weight enclosures and the paired contrasts. The optional independent Padé comparison requires the previously reviewed plane_truth/oracle.py with its own pinned backend. The ordinary replay uses only Python's standard library.

~~~sh
taskset -c 3 nice -n 19 python3 -IBS controls.py --oracle ../../plane_truth/oracle.py
taskset -c 3 nice -n 19 /usr/bin/python3.13 -IBS -O controls.py
~~~

Both commands gave identical stdout on a shared Linux x86_64 Cloud processor, CPU 3 at nice 19, CPython 3.12.14 and 3.13.5 respectively. The independent Padé oracle agreed on all four words and verdicts for 1,536 ordered disposable pilot requests. The source digest check precedes loading that optional implementation. Keep pilot evidence separate from any official trial. Retain the locked source digests, study seed, ordered physical identifiers, references and every failed comparison.
