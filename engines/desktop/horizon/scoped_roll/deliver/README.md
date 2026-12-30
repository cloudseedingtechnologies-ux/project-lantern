# Scoped Roll 1.0.0

This is an input generator and a structural test. Keep its contents sealed from reader designers until all readers, referees, traffic rules, sources and prospective draw rules are committed. No candidate, pricing run or attention evaluator was used to design or test these inputs. The public self-test seed is for interoperability only. Always report all drawn records. Do not redraw when a method fails.

## Replay

Use ordinary CPython with its standard library. The public fixture has been checked in the Cloud on CPython 3.12.14 and 3.13.5. From this directory run

```sh
sha256sum -c SHA256SUMS
python3 -IBS selftest.py
```

Call `generate.cases(seed_bytes)` with the assigned nonempty byte string. The sealed panel should use its own domain-separated 32-byte draw. Each yielded item consists of a unique name, a family name, an ordered list of 2,048 integer six-tuples and an ordered list of 12 distinct signed request pairs. Only the raw wire and legal request are reader inputs. Families, order in the challenge, generation seed, marked directions and the other member of a matched pair are outside the algorithm's information set.

The public digest hashes all names and families in order, each ASCII string terminated by one zero byte, followed for each wire by the raw 32-byte SHA-256 of its full physical input and signed query bytes in a,b order. Pack x,y,v0,v1,v2,v3 as biased nine-bit fields starting at the low end, store each row in seven little-endian bytes and pad the entire stream with zeros to 20,480 bytes. The structural test round-trips these fields, checks identity and support, compares integer score rows in each pair and divides the actual integer perturbation polynomial by the prescribed factors. No numerical verdicts enter this digest.

## Pair construction and interpretation

The 32 wires form 16 matched pairs, giving 384 addresses. For each pair the first direction q is a signed permutation of (g,1). Its negative and the signed multiples through min(4, floor(16/(g+1))) are included. Other requests are controls. The two members have identical multisets of projected scores and signed values along q. They differ in physical site splitting and order. Compare each marked direction separately within each pair. A different verdict can reflect a valid reservation or capacity switch. A different signed nearest answer on an identical projection needs examination. This is designed stress coverage, so the 384 requests are correlated.

The plan below gives exact projected support P and physical site counts J at the marked direction. Each boundary label refers only to the integer reservation formula. It predicts neither which numerical stages actually run nor their total price.

| Family | g | P | J low / high | Intent |
|---|---:|---:|---:|---|
| mask_edge | 15 | 221 | 304 / 305 | 7J + 88P equals 21576 on the left |
| old_mask | 15 | 238 | 260 / 261 | Former 83P mask, two active ties |
| reserve_68 | 15 | 286 | 304 / 305 | 7J + 68P equals 21576 on the left |
| old_63 | 15 | 308 | 309 / 310 | Dense ties inside the former two-stage band |
| reserve_49 | 15 | 402 | 404 / 405 | 7J + 49P equals 22526 on the left |
| reserve_38 | 15 | 496 | 504 / 505 | 7J + 38P equals 22376 on the left |
| near_ties | 7 | 512 | 515 / 516 | Three exact ties and one displaced tie |
| full_cost | 15 | 559 | 559 / 560 | Four occupied lanes at every projected score |
| old_33 | 15 | 559 | 561 / 562 | Former 33P crossing with four tiny lanes |
| reserve_19 | 7 | 895 | 903 / 904 | 7J + 19P equals 23326 on the left |
| max_single | 7 | 897 | 897 / 898 | Four tiny lanes at the last near-diagonal crossing |
| capacity | 4 | 1023 | 1024 / 1025 | Physical capacity and signed underflow |
| empty_scores | 7 | 1024 | 1200 / 2048 | Exact projected zeros despite physical activity |
| three_roots | 3 | 915 | 938 / 940 | Three sign changes on one ray |
| both_signs | 3 | 947 | 1000 / 1001 | Distinct positive and negative roots in the ray parameter |
| sparse_roots | 3 | 1000 | 1018 / 1024 | Two active lanes and two positive-ray changes |

A SHAKE-256 stream with the pair index and seed selects signed axes, transposition, score translations, fillers, key collisions, lane signs and permutations, row order and controls. Independent pairs use separate streams. Every key and value tick lies in [-128,128]. Equal scores receive integer value sums before any weight is introduced. For all exact ties the projected ticks per count are odd multiples of 1/4 in magnitude between 64 and 128. These are precisely half steps in this BF16 binade after division by 128. The sparse tie control also has two zero lanes. At split sites the lane sums fail physical proportionality, even when they are proportional after projection.

## Integer design notes

For a signed multiple k of q, write T = exp(k/512). The small lane or displacement is a signed translated polynomial T^r times a product of (1 - T^d), followed by the listed extra factors. Its denominator contains at least one copy of T^r. Each stored step list was built greedily from the constant polynomial 1. At each step minimize the coefficient absolute sum after multiplication by (1 - T^d) times (1000 + 5d), breaking ties by smaller d in 1 through the profile index. Orders and extra factors were picked using integer support, coefficient sizes and row counts. These choices involved no observed candidate results.

An initial attempt at a uniform 220-bit upper bound on the base product using the elementary geometric estimate failed for the fourth multiple of three_roots. The weaker uniform bound used here passes integer checks. For m equal to the largest marked absolute multiplier in each family, the structural test verifies

```
product(512 - m*d) > 2^215 product(m*d).
```

This gives an absolute base product below 2^-215 because |1 - exp(t)| <= |t|/(1 - |t|) when |t| < 1. Each extra factor has absolute value below 32 since the exponent has magnitude below 2, and there are at most three extras. After dividing by 128 and the weight sum, each displacement is below 2^-207 in magnitude. This is a design bound along the marked ray only.

The three_roots polynomial supplements its odd-order base with (2 - T^180)(2 - T^123)(2 - T^91). On k = 1,2,3,4 the extra sign alternates at all three transitions. The both_signs factors are (2 - T^208)(2T^179 - 1). The sparse_roots factors are (2 - T^190)(2 - T^133). The bounds 0.693 < ln(2) < 0.694 separate the integer multiples from every contact. Apply the base sign and the lane sign as well. The near_ties displacement is nonzero on either side of zero. For the two all-tiny families the marked vectors are nonzero with norm below 2^-206. A zero answer fails the relative test and any nonzero BF16 vector has norm at least 2^-133. In the mixed families the separate 96-tick lane keeps the target well away from zero. Underflow sign and delivered accuracy must be graded separately.

These algebraic properties are intended controls. No claims about empirical answer counts, price, denials or hardware follow from this package. Use independent physical references and the original exact 10% criterion on every request.
