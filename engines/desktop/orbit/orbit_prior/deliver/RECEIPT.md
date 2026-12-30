# Local verification receipt

The historical intake was built in a new private directory on Codex Cloud Linux. The source, archived experiments and checkpoints were read only. All calculations used synthetic CPU data with a single process at a time, nice 19 and affinity to logical CPU 3. No network or GPU access was needed. The test used the fixed archived queries, with no fresh random seed.

Before intake, 18 entries of the earlier project checkpoint 000035 passed their local checks. The Carry ZIP agreed with its local receipt, checksum and the saved Drive comparison record. A fresh read of the 1,049 archive members agreed with the earlier extraction and its complete manifest. The offline source validation in source.py can be repeated without that local extraction. The recorded Drive evidence was historical. This audit made no new Drive access.

Each check completed with CPython 3.12.14 in isolated mode and again with CPython 3.13.5 in isolated, optimized mode. The corresponding JSON outputs were identical byte for byte. The numerical routines, packet reader and loader use exception-based checks that remain active under Python optimization.

| Output | SHA-256 |
|---|---|
| verified.json | 0859999f3448d4a69c955c53c450d8af91e07f0461389289a2449cb46f5b6bf4 |
| source.json | 8c8cbccc89826ce42da2c54ac65c4abcc643b831be98808e24b7725ec7173c0f |
| controls.json | 31dc05a47dfc8a426d0404dea9406660f6b14a60a8f78962b4cedd7530154afb |

The ordered stream profile digest is 83bf4bdee5994070d07d9b54e16088e6622c1b18cce4c53dc69720e779482372. The controls include nine positive checks and 28 expected refusals. The two full-source replays verified the same original 61,499 Split event bodies, prices and archive membership. Independent physical replay found no change in any signed nearest word or feasibility label.

## Development notes

An early directory preview assumed every directory with a matching prefix contained build receipts. One was a summary only. A second preview assumed every prior identifier was already text. The beginning of the blind ancestry had a null value. The final intake uses explicit ancestry paths. The first loader check stopped because the dev folder's source key is controls. It now verifies that mapping. A draft midpoint expectation confused the target tick scale with the BF16 spacing. The manual expectation was corrected before running the controls. These issues affected development of the receiver only. The original datasets stayed unchanged.

See README.md for the replay commands and METHOD.md for the proof, public surface and limits. This release records an offline historical consistency check. The active status of real V72 remains HOLD, 407 quarantined and #426 paused.
