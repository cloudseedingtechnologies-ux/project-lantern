# Strand 1.0.0 | Retrospective check of recorded answers

Both EE3 integer readers confirmed the 1,536 archived Strand decisions and all 5,904 delivered BF16 words, including 161 negative zeros. The readers found 1,476 YES and 60 IMPOSSIBLE at the exact inclusive 1/10 limit. Every exclusion was in the offset family. The archived nearest vectors also matched all 6,144 diagnostic words, including 240 words for which no vector was delivered. The adaptive reader used 224 fractional bits on 1,512 calls and 480 on the other 24, all in the tiny family. The other reader checked every cell face and decision at 960 bits.

From the extracted kit root, use CPython 3.12.

    python3 -IBS strand/check.py | cmp - strand/result.json

The parent ZIP SHA-256 is a8a65a50f6218c44c8cc340d0570718f1503cdba703e80bd17e9c2da3a4ecdfb. We verified that digest, took raw.xz and streams.json directly from records/snew, and kept records/s7final/receipt.json with its ledger.csv losslessly wrapped in XZ. The checker pins these files and checks the decompressed ledger against the original receipt digest. It joins only the Strand method on the full raw identity and query, checking name, family, scope and original position. It imports no Strand program. See the reference notes for the independent interval constructions.

## Cache replay on the adjudicated records

| Block width | Full bytes with roots | Lazy payload bytes written | Fill payload bytes written | Peak bytes in one stored state |
|---:|---:|---:|---:|---:|
| 1 | 20,544 | 12,288 | 12,288 | 428 |
| 2 | 15,187 | 15,379 | 9,235 | 368 |
| 4 | 11,178 | 19,733 | 6,378 | 302 |
| 8 | 9,522 | 29,087 | 5,298 | 276 |
| 16 | 9,416 | 53,054 | 5,480 | 274 |
| 32 | 10,274 | 116,189 | 6,482 | 271 |

Every width was checked under both lazy insertion and full-block prefetch. We reopened the complete cache after each original query, then revisited every query in reverse order. All 18,432 prefix comparisons and all 18,432 reverse hits passed. Full storage totals include each of the 48 directories, headers, masks and 32-byte expected roots once per policy. Final payloads matched across policies. Write counts measure only the block payload produced on insertion, excluding directory updates, image replacement and hashing. They do not measure hardware traffic.

The test uses the stock cache's slot zero with a domain-separated replay identity derived from the Strand archive digest and physical stream digest. The slot is a codec parameter for this offline projection. All entries come from independently adjudicated records. Neither candidate execution nor integration, tariffs, proof payloads or live latency were tested here.
