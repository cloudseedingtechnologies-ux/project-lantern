# Mission 6 readiness | Offline review r1

Start with Lantern_M6_Plan.md. Verify the outside SHA-256 supplied by Astra, extract into a new private folder, and review the sources. From the outer extracted root with CPython 3.12 on Linux run

    sha256sum --strict -c SHA256SUMS
    cd payload
    python3 -IBS replay.py

Add --cpu504 to replay Cobalt's original CPU suites as well. It requires several minutes. The verifier compares the normalized result after removing three path fields and elapsed time. The text log preserves the recorded elapsed time. The quick route verifies the archived CPU receipt's bytes and does not regenerate it. Neither route runs CUDA, installs packages, launches the notebook, accesses Drive or invokes Lean. The notebook in inputs is an unmodified record of the pre-review version, for static inspection only. It includes automatic cleanup and runtime release.

## Contents

* audit.py recalculates Mission 5 estimates, synthetic host-model controls, graph bindings and reachability, parent link, code cell parsing, positive tick list and formal receipt counts. The two tail controls assume ordinary binary64 underflow and host exp. A platform-specific last-bit change may change the JSON hex string. Inspect any discrepancy separately.
* scalar_compare.py imports the pinned original generator, seal and Cobalt checker from the supplied inputs. It checks the D panel identities and independently evaluates the weighted inequality and moment cells. See FORMAT.md.
* compare_fast.py reads only JSON and uses exact rationals and modular ranks. See TICK_BRIDGE.md and inputs/a25/ticks/TICKS.md. The included full positive ledger uses base-10 integers beyond binary64 precision. Keep arbitrary precision when reading it. The union pin is over ascending 19-byte big-endian positive integers.
* cpu_replay.py runs the original Python tests in a fresh temporary directory, redirecting paths. It reads the CUDA sources as text. The Cobalt archive and checksum are unchanged. The selected earlier files are bound by their parent manifests. Only the required subsets of a25 and a26 are packaged. Their full manifests serve as indexes. The replay checks every included subset file against the corresponding manifest. The originals remain in Drive.
* Host source line observations and run recommendations require human review. Graph sensitivity here is the least positive route closure on Cobalt's named observations. It is not a reimplementation of all evidence fault rules. The math, historical reader, CPU tests and GPU evidence carry different assumptions.

## Parent pins

    7a123193f27a36b421488872051d13c72f4ab5f02b85d7bfc71b14944259078f  Cobalt V72.12 ZIP
    37c41a29b0ac588c868c594e75d8e772491bb5d7bc5629b66db221725501cb01  Cobalt sidecar
    2da2a679db58e273eb61b001d8bce217d24c37dcfe0c2d60dd0fafc64f190e01  Original notebook
    959df98441af3342315e6837b093056bb29c165f3876e15c678d37227f5acb21  Lantern_A100_v25.zip
    b0ae56fd9f035d16823a54ae1d87d501041a64992112bb21f374b878d422fd8a  Lantern_v26.zip
    b3cb5c3748c266aed115daa7d8b9f870a475ad1c344ae5067eddfdae85550f7e  a25 sources/swarm.zip
    18db0a425d006fd9edb5305a7b14df4eeb9d53f34de2b12df4787ed05388ecf9  Prior V72.11 CUDA (from swarm)

This is a review of existing work and a proposed next experiment. No new hardware measurement or external observer attestation is included.
