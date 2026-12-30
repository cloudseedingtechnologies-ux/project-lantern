# ROM-only policy replay

From the extracted kit run

    python3 -IBS checks/images.py > /path/to/fresh-images.json
    cmp /path/to/fresh-images.json checks/images.json

Every compiled policy supplies its raw ROM bytes to a separate interpreter. The interpreter receives neither the program object nor the name or budget. It recognizes the leading byte, reads the 128-byte header, checks padding and length, decodes big-endian records and executes from those bytes only. Offline image validation may scan the image. The comparison then calls the original bracket method and checks exact equality of all three grid integers, route and slot count. Neither reader consumes saved proposals or verdict files.

- Modes 0–2 specify zero, one or two lookup slots. Mode 0 covers plain and segmented single policies. Mode 1 places 256 anchor records after the header. Mode 2 first reads a 1,024-byte index, followed by records through the largest addressed entry. The remaining 24-byte signed words hold local and segmented coefficients.
- Modes 3–5 encode the digit widths, charged radius and 320 factor words. A mixed-radix decomposition selects one word per digit. Tight reuses mode 5 with its revised radius.

All 29 policy and budget pairs were tested on every original and transfer query, preserving repeated ticks. Extra controls probe signed one-tick neighborhoods of selected interval boundaries for 8, 10, 20, 25 and 30 address bits. Each JSON image row gives study, budget, arm, byte count, maximum slots observed and ROM SHA-256. The joint digest covers the ordered query ticks and decoded results.

This confirms reproducibility from the stored layout on the tested inputs. It does not establish coefficient accuracy, timing, measured memory consumption, image authenticity or universal equivalence. Structural preflight and digest calculations belong to this offline audit.
