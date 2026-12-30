# The multi-site panel

The generator is a separate implementation with no input from the candidate reader. Use `cases(seedhex)` for 48 primary streams and `extra(seedhex)` for eight separate stresses. Each yields the stream name, family, 20,480-byte physical wire and sixteen distinct integer query pairs. Pass only the wire into preparation. A query receives its own signed address. Labels, families, seed, movement logs and the other addresses are unavailable to the reader.

## What is fresh

A single 32-byte seed defines the whole panel via SHAKE-256 with fixed domain and index. The draw randomizes site placement, row decomposition, signs, permutations, queries and selected coefficients. It deliberately reuses known hard polynomial shapes. The six edge pairs share layout and draw randomness within a pair. The orders, addresses and related streams are dependent. Treat this as a mechanism challenge, without extrapolating a population success rate.

Each stream has 2,048 physical rows of six signed integer ticks. Initially four short-axis locations have the same 256 long-axis site totals. Each site has two rows and the split is randomized. Move both rows of 2, 4, 8 or 16 sites, touching each affected long-axis coordinate only once on the primary panel. All destination short coordinates are outside the original four. Shuffle physical row order after producing the wire. Flip both coordinate signs independently and exchange the axes on a schedule. The challenge is retrospective in design, with the new seed held back for evaluation.

| IDs | Family | What this tests |
|---|---|---|
| ms00–11 | spread | Independent signed totals, mixed displacements, and merged destination sites in one third of streams. |
| ms12–23 | tiny | Independently shifted H, X, L and W columns. Moving only along the short axis preserves scores for a selected long-axis unit query. All four nearest magnitudes can be zero despite a nonzero target. |
| ms24–35 | edge | Six paired contrasts. A small polynomial perturbation changes one column. Check identical nearest words with opposite verdicts directly from the physical inputs. |
| ms36–47 | tie | Adjacent even and odd sites move together to a common new site. For a short-only query every projected class has the same mean in each lane, exactly at a signed BF16 midpoint. |
| ms48–55 | stress | Outside the shared-strip assumptions. Alternate between widely dispersed short coordinates and a separate signed profile on every strip. Report these apart from primary coverage. |

In each family let j be the zero-based stream ordinal. The moved count is 2 shifted left by j modulo 4, replacing j with floor(j/2) on edge pairs. The stress group has further changes. The designated edge and tiny address is the image of (1,0) under the draw's reflection and axis swap. Both long-axis unit signs are in the query set. Tie always includes the eight reflected short-axis queries of magnitudes 1, 3, 11 and 15, and can also sample other short-only addresses.

## Why the edge and tie controls work

`shoal.json` is a coefficient fixture. H, X, W and L came from the original Desktop Breakwater generator in `breakwater_blind/deliver/generate.py`. Shoal is the first four-column strip from its four(10, Draw(bytes(32),2)) call. The source SHA-256 is cadb259cc0a5a8034d938f54b017b7b9b274b2a6df929afc7d6e6e94212d7769. The present strips all start with the same profile. On odd edge members we subtract H shifted by 105, 112, 119 or 128 from column three before permutation. Each of the four shifts fits the two-row range. At the selected address the short-axis weights equal one, so relocating the two-row sites along that axis preserves all weighted sums. The score comparison in the physical reference determines the verdict. No verdict is supplied by the coefficient fixture.

In tie, the two adjacent site totals in each lane have mean 128.5 or 129.5 in magnitude. Both new and remaining short-axis groups contain whole adjacent pairs. Dividing by 256 for the two rows and value scale gives a BF16 midpoint in the binade beginning at one half. The sign and permutation are lane-specific. This is a rounding boundary, distinct from the relative-error boundary.

## Optional stand-alone reference

Run `python3 -IBS fresh.py SEEDHEX NEWDIRECTORY` alongside `referee.py` and `shoal.json`. This independently rebuilds physical rows, addresses and reference values and writes primary then stress in one concatenated wire file. Split every 20,480 bytes. Use the family field when comparing ledgers. The shared referee first groups equal projected scores and uses directed integer exponential bounds. It handles rational midpoint identities algebraically. The exact criterion is 100 times squared residual at most squared target. A strict exclusion relies on coordinatewise nearestness.

A named development run with the all-zero seed identified a reporting edge case. The inherited reference requires a gap display interval no wider than one decimal tick. A nonzero target with all-zero nearest magnitudes has exactly 100% error, so enclosing this exact decimal point from both sides can never pass that display rule. The stand-alone path proves the nearest magnitudes zero, checks a positive lower bound on the target norm and confirms strict exclusion before reporting the gap as exactly 9/10. An exploratory development variant changed one column and avoided this difficult case. It was discarded. The evaluation keeps all four cancelling columns. No development count enters the fresh score.
