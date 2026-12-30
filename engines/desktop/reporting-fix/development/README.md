# Preserved development evidence

The released numerical source is `src/lantern_accuracy.cpp`, SHA-256 `705df9e4df374437b674b10c592170b87aa3f47386a13454b49b05e40a8f127b`. Every earlier draft below was withheld from release as a current implementation. Its observation and reverse comparison are retained here for reproducibility. Do not apply the historical deltas to the current checkout. Each diff describes the separate change from the released source to one discarded draft. Their source and output hashes are in `EXPERIMENT_LOG.jsonl`.

| Draft | Observation | New regression |
|---|---|---|
| 01 | Constant group means at exact equality could reach HOLD above 96 distinct groups | `checks/arithmetic/many_scores.cpp` and `checks/host/events.cpp` |
| 02 | A tiny skew from a far signed tail could still reach HOLD | `checks/arithmetic/many_scores.cpp` |
| 04 | Nonconstant exact equalities with 133 and 260 groups reached HOLD | `checks/arithmetic/polynomial.cpp` and `lattice.cpp` |

The changes resolve those cases without changing any historical vote. A focused check against direct convolution agreed on six exact identities and 18 perturbed nonidentities. Six out-of-cap inputs correctly declined the shortcut. An unresolved enclosure remains HOLD.

The first draft of a mock test used a template parameter that collided with a token-count field. It did not compile until the type name was corrected. The synthetic generator also caught two fixture construction errors before its seal, recorded under `checks/release/README.md`. These were test development issues, separate from reporting outcomes.

The review summary in `checks/arithmetic/README.md` covers the earlier draft identified there. All its tests and the later polynomial tests ran again against the released source. The two environment files record these complete prepackaging runs. Python 3.12.14 at -O2 and Python 3.13.5 at -O0 with C++ library assertions produced identical sets of 43 result files. A packaging step added the single combined patch and verifies its four additional files without changing the CPU implementation or any numerical results. The external verification receipt covers the final sealed package.
