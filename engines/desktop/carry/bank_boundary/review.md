# One bank record, two different BF16 feasibility answers

At q = (1,0) the two legal synthetic inputs below give the **same addressed 64-byte aggregate** in the unmodified [exception bank](../rays/bank.py). The best BF16 output is feasible for one input and impossible for the other under the inclusive 10% relative two-norm criterion. Both actual reads return **HOLD**. Neither incurs a denied operation, a budget miss, a missing bank entry or an enclosure failure.

| Input | Minimum relative error minus 0.1, approximately | Feasible | Actual outcome |
| --- | ---: | --- | --- |
| [lower.bin](lower.bin) | −1.3813468044211589 × 10^−34 | Yes | HOLD |
| [upper.bin](upper.bin) | +9.2392288298543762 × 10^−34 | No | HOLD |

For both inputs the reader selects mode 3, primitive ray 16, entry 0 at byte offset 7,680, and visits records 1 and 16. The complete execution events agree. Each has one bank attempt, 659 credits used out of 24,576, no denied operation, and reason `box`. The trial is four BF16 words equal to 1. The implementation correctly declines to certify either answer. Both independent truth bounds are contained in its returned enclosure.

The two sealed images have an identical prefix of 7,808 bytes, including the whole core and the first two 64-byte bank entries. There are 128 differing bytes elsewhere, beginning at zero-based offset 7,808. In particular the remainder of the visited 512-byte block can differ. **A procedure limited to the addressed aggregate and common routing information cannot be both sound and decisive on this pair.** The experiment allows a stronger reader to use additional entries, the original rows or a different representation. It establishes a limit for the specified information and no correctness failure of HOLD.

## Construction

[make_pair.py](make_pair.py) adapts the scalar [boundary fixture](../codec_review/boundary.py). Put z = exp(1/512). For the 264 payload rows, split the coefficients of 4 z^−55 (z−1)^13 into integer ticks in [−128,128] at y = 0, with all four lanes equal. Each projected numerator at (1,0) is therefore

    N = 4 z^−55 (z−1)^13.

Let D be the sum of the 2,048 exponential weights and D* = 11 N 2^126 / 10. To bracket D*, use equal-cardinality mass exchanges of the form

    z^a (z^h−1) product from j=1 to p−1 of (z^j−1).

Positive coefficients add rows and negative coefficients remove them at the indicated x ticks. The coarse construction uses 85 exchanges through degree 13. Translate them six ticks right, clipping the right edge at 128. The remaining 19 mass rows are divided between adjacent x values. Greedy selection from the largest mass increments down gives a starting set of nonnegative counts. No general guarantee about shifted greedy coverage is required. The script checks this specific residual and every intermediate count directly.

The next exchange has (p,h,a) = (14,28,−49). It places the lower input just below D*. Applying (15,1,−59) places the upper input just above D*. Thus the exact mass difference is

    D_upper − D_lower = z^−59 (z−1) product from j=1 to 14 of (z^j−1).

In units of 2^−83 the two signed offsets from D* are approximately −0.000002488765591262506 and +0.000016646272122211674. Both exact masses have the same scaled integer floor, 19818644685220387778784563370.

To obtain a genuine two-dimensional fallback case, give common mass rows at fixed x opposite small payloads at separated positive and negative y ticks. They cancel exactly after projection to x. The only 41 remaining rows in each input have zero payloads and y = 128. The inputs have identical first 2,007 rows, sets of 1,757 keys, and signed sums at all 1,636 active sites. As the differing mass rows share y and the exchange vanishes to order 15 at z = 1, all bivariate count moments of total degree through 14 agree. The first y moments of the signed payloads are (202126, 288152, 403344, −202126), while the x moments through 12 vanish. The only candidate primitive normal is (1,0). Its numerator is nonzero, so it enters the bank. The actual sealer confirms these conditions.

## Independent feasibility certificates

Each target component in units of the minimum BF16 subnormal 2^−133 is r = N 2^126 / D. Both proofs check 1/2 < r < 1. Thus the unique closest BF16 vector has all four words equal to 1. Its relative two-norm error is 1/r − 1. The sign of the excess over 0.1 is exactly the sign of

    10 D − 11 N 2^126.

[prove.py](prove.py) decodes the physical binaries directly, with no reader or generator imports. It rechecks the projected polynomial, nonzero sites, shared signed array and the exchange. For each method it bounds all four unscaled numerators and D by exact integers, charging absolute errors over physical rows without cancellation. [proof.json](proof.json) records the exact integer endpoints in order D_low, D_high, N_low, N_high at the indicated binary scale, and the directed bounds on the signed expression above. Decimal output is for reading only.

**Taylor.** For |t| ≤ 1/4 sum terms 0 through 80 with each term floored in units of 2^−320. The omitted tail is at most 2 · 4^−81 / 81!, smaller than one unit. This gives absolute error under 82 units per weight.

**Diagonal Padé.** Independently use n = 28 and

    P(t) = sum from j=0 to n of binom(n,j) (2n−j)! t^j / (2n)!.

Repeated integration by parts of the polynomial u^n (1−u)^n gives the exact identity

    exp(t) P(−t) − P(t)
      = (−1)^n t^(2n+1) / (2n)! times
        integral from 0 to 1 of exp((1−u)t) u^n (1−u)^n du.

For |t| ≤ 1/4 the coefficient bounds give P(−t) ≥ 1 − sum from j=1 to infinity of 4^−j = 2/3. The exponential in the integral is at most 4/3, and the polynomial integrates to n!²/(2n+1)!. Therefore the absolute error of P(t)/P(−t) is bounded by

    2 n!² / (4^(2n+1) (2n)! (2n+1)!) < 2^−400.

After integer flooring at scale 2^400 the total error per weight is less than two units. The resulting narrower intervals lie inside the Taylor intervals. Both methods independently prove the two strict signs.

## Reproduction and provenance

The local Linux worker used CPython 3.12.14, one thread pinned to CPU 1, with the standard library and the local bank implementation only. All fixtures are synthetic. No scored inputs, network, accelerator or installs were used. [check_bank.py](check_bank.py) imports `from rays import bank`, verifies the source and ROM digests, reconstructs the raw fixtures in memory, executes the actual builder and reader, and checks the full event, byte identities and enclosure containment. From this directory run

```sh
umask 077
set -o pipefail
taskset -c 1 python3 -IBS prove.py | cmp - proof.json
taskset -c 1 python3 -IBS check_bank.py | cmp - bank.json
```

The optional command `taskset -c 1 python3 -IBS make_pair.py` reproduces the two physical binaries in this directory. Each file uses 2,048 little-endian seven-byte rows with six nine-bit fields biased by 128 and zero padding to 20,480 bytes. [bank.json](bank.json) includes input, sealed-tree, source, ROM and aggregate hashes as well as the aggregate bytes and decoded fields.

| Reference | SHA-256 |
| --- | --- |
| [Original scalar fixture](../codec_review/boundary.py) | `0b78f41fbea5e36a292428f6341703b03cb67c151849d0480097d810dcb38b19` |
| [Bank](../rays/bank.py) | `fa617d7433483abf1e7fa76be28784d79a3da4dd8f8cfffab98780325d1e7b35` |
| [Extension](../rays/extension.py) | `69594fb7453f4f8fdc413aab0f6845dbb6fd7f76e2656e254c5649dd6be006c3` |
| [Kernel](../rays/kernel.py) | `02d1cf6370db880b10f86d0787f2a703607ab33e012ca14f3a2f360519e942c4` |
| Addressed 64-byte aggregate | `d4945615dec650192a28b13a204b2ad655a1356ce342d8518e050384e099cb89` |
