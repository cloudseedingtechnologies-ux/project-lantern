# Mosaic 1.1 • Fresh irregular challenge

Call `irregular.cases(seedhex)` with the single 32-byte study seed as 64 hexadecimal digits. It yields 72 ordered streams, each carrying 2,048 physical rows and 16 distinct legal signed integer queries. The four value columns are integer ticks at scale 1/128. The padded wire is 20,480 bytes. Each query has absolute-coordinate sum between 1 and 16 inclusive.

No decision or offline target calculation enters the generator. The parent Breakwater code in `base/original/gen.py` supplies deterministic draws, physical splits, packing and selected wide profiles. Its required SHA-256 is `cadb259cc0a5a8034d938f54b017b7b9b274b2a6df929afc7d6e6e94212d7769`. All new draws use the independent domain prefix `Lantern/Mosaic/1.1/irregular/` and branch-specific labels. Only physical bytes enter preparation. Only individual query addresses enter serving. The family, stream ID, draw seed, edit map and future addresses are reserved for the experiment.

| Stream IDs | Family | Perturbation and query mix |
|---|---|---|
| ir00–07 | scattered | Random sources and destinations. Four signed axial addresses and twelve random others. |
| ir08–15 | fanin | Several removed sites share each new destination. Eight signed short-axis projections repeat source scores. |
| ir16–23 | slanted | Non-axial motion along one line. Eight signed multiples of its normal preserve every score. Eight other addresses are drawn without replacement. |
| ir24–31 | clustered | Two source strips in a 32-site longitudinal window feed a compact grid. Eight local directions plus eight random others. |
| ir32–39 | zero | Adjacent opposite site totals move in pairs to one new strip per pair. Eight signed short-axis projections have exact zero target. |
| ir40–63 | shoal and shelf | Three batches each containing four of each kind from new Breakwater draws. Motions perpendicular to a selected diagonal query preserve its projected histogram exactly. |
| ir64–71 | control | Four irregular 32 by 32 grids and four scattered sets at 1,024 distinct keys. These exercise the other-reader path. |

The first four families each move 2, 3, 5, 6, 9, 11, 14 and 16 whole sites. The zero family moves 2 through 16 in even increments. Each narrow setup first constructs four copies of the same 256-site profile, independently splits each site's four signed sums into two physical rows, and randomizes orientation, signs of the axes and row order. At most one site per longitudinal index moves. A moved site carries both rows, so a shared destination retains every count and value contribution. In the zero family, both the removed pair and the added pair contribute zero total in projection, even when the full keys differ.

Each wide batch uses the original 16 signed addresses per parent. The protected diagonal is the first address having both magnitudes one. For its coordinates (a,b), each selected physical site moves by h(b,−a) with h nonzero, preserving that exact dot product. Both rows travel together. Each destination opens a new short coordinate. The three schedules respectively use dispersed positions across four strips (3, 6, 10, 15 moves), a randomly located 32-site window (2, 7, 11, 16), and concentrated removals from one strip (4, 5, 9, 13). The near-boundary Shoal geometry is intentionally inherited. Other queries can have very different score coincidences.

## Interpretation and development check

This is a mechanism test with deliberately correlated queries and inherited hard shapes. Report the whole panel and the eight families separately. Do not extrapolate a population-wide speedup or use theoretical collision labels to influence online choices. Out-of-pattern controls, strict exclusions and unresolved answers all belong in the cost comparison.

Running `python3 -IBS irregular.py` uses only the all-zero development seed. Concatenating each resulting wire followed by its query coordinates shifted by 16 and packed one byte each yields SHA-256 `70a19045729a0afd9afaaf8f1aa00120b02b38e5f3e7d27bd981bdbba3b581f8`. On that development input the frozen Mosaic v1 dispatch selected 40 MSC1 packets, 24 MSW1 packets and eight Compass fallbacks. These counts are diagnostic. They do not define acceptance for a scored seed.
