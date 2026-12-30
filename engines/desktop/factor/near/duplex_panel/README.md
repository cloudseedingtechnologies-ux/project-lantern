# Duplex panel

**Open after the reader freeze.** This is an internal test of the bounded four-coordinate attention problem. It uses new physical designs and the earlier finite-difference step sequence from the private Lantern scalar work. No previous complete row or scored stream is an input. It was designed without the new reader. Cases were hand constructed for difficult behavior. Frequencies here imply no real-data prevalence.

The standalone pair generate.py and data.json defines cases(seed_bytes). Supply the one precommitted 32-byte seed. Each case supplies an ASCII name, family, 20,480 raw bytes and four distinct legal queries. The designer used only a separate all-zero development pilot. Numeric design and calibration are separate from generation. The draw changes signs, positions, key orientations, presentation orders and parts of the template choice. Most template pairs remain closely related. In particular all nine reflection pairs are fixed before random presentation. Retain all 48 streams and 192 calls.

| Streams | Request geometry before reflection |
|---|---|
| 00 to 17 | Three pairs per far tick j in 3, 4, 5. All of +1, +2, +j and -1 have small, nonzero four-lane targets on one stream. The two members disagree at +2. |
| 18 to 35 | Nine pairs occupying 242, 248 or 256 consecutive keys. All of -2, -1, +1 and +2 have small targets. Each input is feasible at one sign of two and infeasible at the other. Its mate reverses both answers. |
| 36 to 47 | Supports of 2, 5, 7, 15, 21, 45, 62, 63, 64, 127, 190 and 257. Three exact-zero streams, three ties, three difference controls and three ordinary streams. |

Queries and within-pair order are shuffled. The direction of reflection is shared within a pair, so inspect both signed queries. Tick amplitudes include ±128. All rows use the same integer layout and the same 10% inclusive test as the other bounded scalar experiments.

## Construction

Let the first n factors in generate.py define Pn(X) as the product of X^f−1. Use X = exp(q/512). For each triple template a combination of shifts of P17 at an interior and two outer positions supplies an initial signal. At each following order the designer solves a two-frequency real interpolation at ticks two and j using pairs of translated products, then quantizes coefficients and chooses the smaller predicted residual. Later high-order differences adjust the threshold at tick two while their effect at j remains bounded on the selected data. Each template has 256 occupied keys of multiplicity eight. Four signed columns before permutation are c+u, c−u, c+v and c−v. Here u and v are shifts of P33 and P34. The signs can be switched and permuted without changing accuracy. The 28 retained pairs use leading amplitudes no larger than 919 ticks per key. Each perturbation uses at most 84 more. This fits 8 × 128.

For the second construction the mass is symmetric in each support and the leading coefficient column is antisymmetric. Calibration at +2 therefore also calibrates -2. Use an even-order P40 correction added in one case and subtracted in the other. Its sign is the same at +2 and -2. This separates the two margins oppositely. Each output has four signed copies of that column. An independent check establishes the actual signs. Scalar interpolation or a decimal approximation alone cannot establish any vote.

The exploratory files separate the finite search from the release. design.py, three.py and sym.py concern preliminary variants. The direct simultaneous symmetric fit could greatly exceed legal storage in the input rows. For example, sym.log records one construction requiring over 100,000 rows. deepen.py, deepmix.py, mirrors.py and oppose.py record precision refinement. The mirror search retained no 257-key solution. Failed paths remain in the logs. pack.py reconstructs the book exactly from mix.json and oppose.json. New random choices cannot alter the fixed book.

## Physical evidence

Write Y for the exact mean in minimum BF16 quanta, obtained by multiplying the signed weighted tick sums by 2^126 and dividing by the positive weight mass. The nearest rounded vector Z is unique in these tests. The margin is M = ||Y||² − 100 ||Y−Z||². Nonnegative M gives an admissible vector and negative M excludes all BF16 vectors by nearestness. The scalar panel remains separate from the seven-bin work.

witness.py uses an integer Taylor sum through degree 156 with denominator 512^156 × 156!. Twice the next absolute term bounds the remainder because each later ratio is at most 4/158. It applies the physical ratio bounds directly to the rows, uses outward endpoints in Q320 and records margins in Q240. On the 36 stressed streams, this checks 144 small-target votes. The 54 particularly close requests have 27 possible and 27 impossible outcomes. The additional 48 ordinary calls require the main study referee. Separate exact integer checks reconstruct the earlier marked record from the physical rows.

all.py examines all 56 triple columns and all nine reflection pairs before the draw. For the triple signals at tick two, all four nominal nearest quanta are one before sign changes. If C, U and V denote the normalized central and perturbation signals, then

    M = 4(200C − 100 − 99C²) − 198(U² + V²).

The endpoint with largest shift magnitude bounds the whole perturbation contribution because each translation contributes only a positive exponential factor. Checking the coordinate floors separately for every shift is still necessary. The initial exploratory.py failed by assuming that *all* perturbed lanes shared the central unperturbed floor. In fact the perturbed floors may differ from the center. The corrected test checks matched fields between the two members for each identical perturbation. It keeps both signs. This change affects only the offline checker.

**Information loss in a limited record.** The reflection pairs agree byte-for-byte within each pair on the full historical Port32 packet, including other addresses. The all.py test compares both lane signs and all 62 admissible template and offset combinations. Reflecting keys permutes the query addresses. Four marks and four active lanes leave W=15 bytes per marked coordinate, or 114 fractional bits. All 16 marked integers need the full 15 bytes. The other 28 addresses have no shortened ordinary fields. The total is 7 + 28 × 9 + 16 × 15 = 499 bytes. Thirteen unused bytes cannot give all 16 fields another byte. The prior Trim32 and Trim32S gains are zero and Reserve requires a higher starting width. For these layouts and common ROMs an observer with only the packet and query cannot decide any of the 36 reflection contacts conclusively and correctly on both members. Requiring different summary records or an additional data source changes this conclusion. Triple pairs agree at the decisive address, with no general whole-packet claim.

## Replay

Use one available CPU and Python 3.12 with the standard library. I ran these controls in Codex Cloud on Debian 13, CPU 1 at niceness 19. Keep the pilot separate from the scored draw.

    python3 -IBS check.py

To check the scored raw physical rows after the draw, replace PATH with the directory containing streams.json and streams.xz. The second command emits the detailed receipt on stdout. Write any new receipts outside this sealed panel.

    python3 -IBS check.py PATH
    python3 -IBS witness.py PATH

Synthetic checks only. No native throughput, unrestricted inference or external validation is claimed. V72 remains on HOLD, archived 407 remains quarantined and #426 remains paused.
