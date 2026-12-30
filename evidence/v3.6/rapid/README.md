# Rapid single-address reader

Run `python3 -IBS replay.py` here. The only serving entry is `rapid.py` with `get(blob, addr)` after the existing immutable CR35 generation and digest check. The other files are offline checks and development history. The reader has no extra persistent table, cache, state or raw input. It accepts the exact v3.5 byte layout and reports the same verdict plus a four-word tuple. Strict exclusions retain their diagnostic words and never earn delivery credit. Eligibility still comes from the independently checked numerical panel at inclusive 1/10.

The checked blob must be bound to the correct raw generation and method by a trusted party before lookup. The caller supplies an ordinal from 0 through 3,071. An untrusted raw input name cannot safely be substituted for an ordinal. The immutable validated producer and complete table checks matter. A single lookup neither authenticates an arbitrary replacement packet nor checks every residual for another query.

## Why the contraction works

A single little-endian integer holds the four packed lanes after their optional four-byte mask. Each coded lane has an 11-bit header per segment. The reader tests the signed query's offset against the segment interval and advances by the complete bit length with one shift. The unmapped case of all positive zeros takes just one bit. All four lanes consume exactly the encoded length, apart from zero padding shorter than one byte. Position and output bounds reject malformed local records.

For a target position t inside one segment, relative to its first value a, let d_j be the inverse zigzag code of the jth residual. For minimum-plus-offset the answer is the minimum plus the tth unsigned field. For linear interpolation, let b be the last endpoint and m the endpoint distance. The interpolator a + floor(((b−a)t + floor(m/2))/m) agrees with the input codec for positive and negative differences. It adds a single signed residual only at interior positions.

The first-difference predictor uses a + sum of d_j from j=1 through t. The second-difference predictor uses the first two endpoints a,b and the exact triangular contraction

    y_t = a + (b−a)t + Σ_{j=2..t} (t−j+1)d_j .

Subtracting consecutive contractions gives y_t−y_{t−1} = b−a + Σ_{j=2..t} d_j. A second subtraction returns d_t. The initial values at zero and one follow immediately, so induction establishes equivalence. A single mask clips the packed residual integer to the target prefix. Once its remaining high digits vanish, every remaining residual contributes zero. Width zero also contributes zero. This is the main saving for long flat segments. BF16 signs, including both zeros, remain distinct. The mask is consulted independently of those words.

## Logical space and traffic

The frozen minimum-bit encoder always has the single minimum-plus-offset segment available. One coded lane needs at most 1 + 26 + 32 × 15 = 507 bits, hence all four need at most 2,028 bits or 254 bytes. The optional mask is read separately. The code rejects larger spans before making a payload slice. This is a bound for the canonical producer. Arbitrary noncanonical CR35 encodings need not obey it.

Two 256-byte buffers suffice for the bulk input plus a shifted intermediate or for the conversion of a byte slice. Three 64-byte fields can hold the old residual integer, mask and clipped prefix or digit work. The largest residual prefix is 31 × 15 = 465 bits. An additional 32 scalar words of four bytes and eight output bytes put the working layout at 840 bytes, inside the existing 1,024-byte allowance. Cumulative products fit a signed 32-bit word since the weighted sum magnitude is at most 465 × 16,384 and the base plus slope costs at most 32 × 32,767. The buffers can be reused after the opening hash. This is logical fixed storage. The Python allocator, arbitrary-precision object headers and interpreter stack cost more in practice.

One query reads two directory bytes, another two unless this is the last stream, one mask byte if a mask exists, and the entire coded span. The four full passes over the historical panels required 1,048,512 logical input bytes versus 983,833 v3.5 field bytes. The new method fetched more bytes for 6,995 addresses. The peak fell from 206 to 170 bytes. This measures explicit input slices and includes repeated accesses, excluding output, opening, intermediate registers and physical cache behavior. Relative process times include the old reader's per-field meter, checks and extra counters. A speedup cannot be ascribed entirely to a single mathematical operation.

## Checks and branches kept

The deterministic checks compare all 12,288 ordinal calls to both the pinned v3.5 return and the stored signed coordinates, including 141 exclusions. They check the original load totals, 32 bad-address and binding controls, and 6,368 synthetic codec addresses covering all four predictor families and all 16 bit widths through the full 254-byte span. Each panel output digest uses big-endian address (2 bytes), YES flag (1 byte) and four BF16 words (8 bytes). Artificial verdict bits alternate on purpose. Their vectors exercise integer-code extremes and have no numerical claim. Two initial artificial generators exceeded the 15-bit lane range. The unsigned span offset of 256 and the descending alternating start of 16,384 were corrected to 0 and 16,416 respectively before recording any test score. The serving code stayed fixed.

`first.py` is byte-identical to the frozen direct reader. Two alternative development implementations remain as `alt.py` and `swar.py`. The first packed prototype mistakenly set high bits on negative zigzag digits. The retained exploratory packed version masks them by parity. It agreed on the old panels, but the extra algebra did not show a decisive median gain in a short check. Neither alternative was promoted. `initial.py` and `bench.py first.py alt.py swar.py` are optional exploratory scripts run from this directory. The release's separate timing study is authoritative for comparisons.
