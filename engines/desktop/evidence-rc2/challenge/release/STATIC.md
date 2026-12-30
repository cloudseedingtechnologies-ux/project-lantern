# Which order did the archived build choose?

**The surviving image selects the post-division result for each relevant token.** Given the archived capture binding, all 144 calls in `source-only/pairs.csv` have Q112 center sum (2^112 − 66)/2^112. The 72 opposite-sign calls become decidable with this extra evidence. The source-only countermodel in `SOURCE.md` still applies when the image is unavailable or the build differs. This diagnostic does not change delivery verdicts.

## Evidence and replay

`SOURCE.sha256` was sealed first, SHA-256 `b8d7e96c8b924c49bec6452ddbbba582c5608797ba9a148b7b93a8bd3f23ad1f`. The second check used the surviving compiler image only as bytes. The original entry is `evidence/capture.json` inside the rc1 ZIP. Its executable digest matches the isolated data file, 260,448 bytes, SHA-256 `eb34bd71ec5be95c64962766d6c1c8f154f012fce29e2ed98c087e6bd4156975`. The capture records GCC 14.2.0, C++23, -O3, -ffp-contract=off, -fno-fast-math, x86-64. The data file is a separate private evidence item. Never invoke it or compile archived 407.

Run inside this challenge directory, defining OLD as the extracted Lantern-rc2-resume.1 directory, DATA as the non-executable `probe-407-archived.elf.data` file and DEST as a fresh directory. Standard-library Python 3.12.14 and 3.13.5 each produced byte-identical results in Cloud.

```sh
umask 077
mkdir "$DEST"
sha256sum -c --strict SOURCE.sha256
python3 -IBS mass.py "$OLD" "$DEST/source-only"
python3 -IBS check_static.py "$OLD" "$DATA" "$DEST/static"
diff -r source-only "$DEST/source-only"
diff -r static "$DEST/static"
```

Without the isolated data file, only the source check is reproducible locally. Keep the second check pending for that environment. The report records full function digests, 18 branch and call checks and a small integer arithmetic model. These checks make the reviewed interpretation reproducible for this pinned build. They are not a general decoder, dynamic trace, proof of compiler correctness or independent attestation that the recorded capture process ran this image.

## Reviewed data flow

Addresses are hexadecimal virtual offsets in this exact ELF. The executable text section has identical file offsets. To inspect visually, GNU objdump 2.44 was used as a static reader.

```sh
objdump -d -M intel --no-show-raw-insn "$DATA" | grep -E 'call[[:space:]]+(31800|21080) '
objdump -d -M intel --no-show-raw-insn --start-address=0x21080 --stop-address=0x23789 "$DATA"
```

1. The two router paths in main call 31800 at 1978 and 205c. The router calls 21080 at 36133. The separate basis caller 1e8a is recorded only to distinguish it. No equal-order assumption about the probes enters the result.
2. D denotes 2^112. The maximum branch 21433 → 21e70 sets both exponent ends to D. The huge path 214f2 sets [0,1]. For an exactly scaled gap of 2^128−1, the branch 214ec → 22a05 encounters no sticky bits. The limit encoded at 22adf and 23368 is 113 times the Q112 upper constant for ln(2) minus one. The gap exceeds it. The path through 23354, 23767, 232b8 and 2325f also sets [0,1]. No ceiling wraps on the selected 144 calls. Endpoint sums are D and D+131.
3. At 21632 the lower divider takes a zero shortcut for nonmaxima. The maximum receives floor(D²/(D+131)) = D−131 with remainder 17,161. The initial loop counter is 111.
4. The upper numerator equals its denominator on the maximum. The equality arm 2170e → 232c1 sets the upper pair to D and its half to D/2 before jumping to 21798. On all other tokens the numerator is 1 and denominator D. The 112-step loop 21730–2176f produces quotient 1, remainder 0. At 21771 the two remainder halves are ORed. The intervening MOVs preserve flags, SETNE at 2177d and MOVZX at 21780 yield the nonzero-remainder bit. ADD/ADC at 21783 and 21786 therefore add zero for these tokens. Inexact controls confirm that an upper increment would be required for a remainder confined to either half.
5. The half-sums and shared parity term at 21798–217ac produce D−66 on the maximum and zero elsewhere. The back edge 2267b → 21632 repeats the same path selection for each token. No evaluation-order hypothesis about source code alone would fix these choices.

## Controls and development record

An initial byte transcription for the low half-shift at 216bb used prefix 49 and failed immediately. Reinspection showed 4d for the high-register operand. Only the checker's transcription changed. The first draft remains in the private scratch directory. The second pass matched all image and rc1 pins.

Nine in-memory one-bit perturbations at reviewed positions were independently rejected by the local byte checks. The original and all stored data bytes remain untouched. To repeat this isolated test after the full image check, run

```sh
python3 -IBS - "$DATA" <<'PY'
from pathlib import Path
from runpy import run_path
import sys
static_check = run_path("check_static.py")["instruction_check"]
b = Path(sys.argv[1]).read_bytes()
static_check(b)
for p in (0x1978, 0x205c, 0x36133, 0x1e8a, 0x2170e, 0x2177d, 0x232d9, 0x21798, 0x2267b):
    variant = bytearray(b)
    variant[p] ^= 1
    try:
        static_check(variant)
    except ValueError:
        continue
    raise RuntimeError(hex(p))
print("9/9 changed locations rejected")
PY
```
