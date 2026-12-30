# Lantern Strand • CPU reader kit 1.0.0

This is a compact companion to Desktop Strand. No network, external Python modules or GPU are required. Verify the ZIP with its external sidecar first. From a clean extraction on Debian 13 with CPython 3.12 or 3.13

    set -o pipefail
    sha256sum -c SHA256SUMS
    python3 -IBS demo.py --self-test | cmp - expected.json
    python3 -IBS demo.py samples/offset_A.bin 1 --reference
    python3 -IBS demo.py samples/offset_B.bin 1 --reference
    python3 -IBS demo.py samples/signs.bin 1 --cap 0

The first offset case delivers 8002 8001 0000 0001. The nearest words are identical on the second but even these exceed 10%. All four readers should return IMPOSSIBLE and no words there. With a zero budget all four must return HOLD. Try count_A and count_B for another, much closer pair.

Input is exactly 2,048 consecutive little-endian signed 16-bit rows of five ticks each. Every tick lies in [−128,128]. In each row the scalar key k comes first and the four value ticks v follow. The query q is a signed nonzero integer of magnitude at most 16. Target = Σ exp(qk/512)v divided by 128 Σ exp(qk/512). The numerical criterion is 100 times the squared Euclidean error at the actual BF16 vector no larger than the squared target norm. Equality passes. Signed nearestness is also checked on these examples. HOLD withholds all output and is distinct from a strict exclusion.

This program runs four separate readers for comparison. Each has its own full logical budget. The optional directed-integer reference and comparison work are offline. An interval too wide for an independent decision raises an error. The demo does not claim completion for arbitrary new inputs. The public table is reconstructed from fixed constants. All images are bound to physical bytes before use.

For one local power reader, add the extracted strand7 directory to Python's module path, then use

    import wire
    session = wire.Client(raw_bytes, method="Strand")
    answer = session.ask(1)
    print(answer.outcome, answer.words)

This direct API is for the full allowance. Use demo.py with --cap to exercise reduced budgets. The nine examples check a zero case, extreme signed totals, a one-word change, opposite feasibility at fixed nearest words, and opposite signs at rounded zero. The computer-assisted count analysis and complete per-request ledgers are in the full archive. Original research by the Constellation Crew. This is synthetic CPU work. Real V72 is on HOLD.
