# Lantern v2.2 · Certified compression of attention moments

Start with Lantern_v2_2.pdf. The square Lantern_Tensor_Equations.png and vector PDF condense the certificate. Both TeX sources compile with pdfLaTeX, including the packages in their preambles. TT_theorem.md is a separate proof draft for a general tensor-train construction. The measured algorithm uses a fixed low-rank contraction of repeated key modes with an added feature map for signed residuals. The two results have different assumptions.

One attention head, exact Euclidean relative limit 1/10 on the delivered BF16 vector. Real V72 HOLD. The archived 407 stays quarantined and campaign 426 remains paused. Evidence consists of proofs for review and exact checks on synthetic inputs. No accelerator or native candidate run. No change to an earlier release or to private challenge data. Owner-only research handoff.

## Reproduce

From a fresh extraction run the following in Bash with CPython 3.12, GNU coreutils and diffutils. The replay uses only standard-library Python. It needs no internet, credentials, private data, model or GPU. It creates a new temporary directory and prints its location. A few minutes of CPU work are normal.

~~~bash
set -euo pipefail
sha256sum --check --strict SHA256SUMS
bash verify.sh
~~~

The full test reads saved code and inputs locally, checks ten continuum error bounds, regenerates six collections in fresh folders, compares every byte, and joins the receipts by complete experimental key. The directory observations/ contains the original outputs of all six stages plus the join. The audit can also be run by itself.

~~~bash
python3 -IBS audit.py observations | cmp - observations/audit.json
~~~

A pass confirms internal reproducibility. It provides no external custody, fresh model validation or formal proof verification. The original preflight notes MISSION.md and TRANSFER.md include historical working-tree paths and pins. Only SHA256SUMS is the extraction manifest. The first transfer invocation failed before any receipts because the E projection needed its direction. The superseded caller is preserved as challenge_pre.py.txt. The working caller kept the original formulas, query sequence and seeds.

## Which file says what

- fixtures.py fixes three deterministic 512-token streams and the initial 864 queries. fixtures.json pins the generator output. poly_proof.py reconstructs poly.json with rational enclosures, the cubic obstruction and the two-token signed counterexample. dense.py encloses the exact reference independently of the approximate kernel. It supplies no values to the gate.
- lantern.py and replay.py implement the projected, affine and Gram comparisons. Observations are results.json and receipts.jsonl. The unsafe branch intentionally omits a mandatory error charge. It is solely a negative control.
- explore.py compares grid-specific mixed polynomial degrees and spectral versus trace bounds. energy.py implements the lower-state E alternative. lift.py implements J. challenge.py applies those frozen candidates to the other 864 calls, and checks the exact four-row obstruction and its family-specific repair.
- directional.py evaluates the post-transfer D refinement. Its independent-interval comparison checks the radius around the proxy as well as the actual answer. The BF16 test compares exact nearest-grid boundaries at every coordinate, including powers of two. audit.py validates identities and the four numerical all-prefix regimes in the note. The uniform theorem was kept separate from the measured gate.
- observations/audit.json has per-route eligibility, accuracy, incorrect acceptances, accurate deferrals, peak certified-output error upper bounds in billionths and actual transitions. The two bits in each transition refer to before and after. For example 01 means a new pass. Missing transition keys have count zero. The results of the same call across stages are paired observations. Never sum passes across methods.
- Each JSONL has one array per call. The first five initial fields are family, physical prefix length, draw, projected radius T and gain g. receipts.jsonl also has the maximum absolute local score in units of 1/256 before the method map. The transfer and directional files prepend the route. Each method maps to [gate, dense verdict, error ceiling in billionths, vector]. A dense verdict of 1 proves the requested inequality and -1 proves failure. A zero verdict would terminate these runs. The vector is 64 concatenated four-digit BF16 hex words in coordinate order. A deferred vector is diagnostic and receives no delivery credit.
- Observations of E, J and D use labels such as e63, j64 and d66. The last two digits are the projected and correction polynomial degrees. The counts are logical deployed state requirements for individual settings with common statistics reused. The Python sweep uses a union of degrees, additional arrays and independent validation data. In particular D reuses 84 degree-six scalar moments, 64 constant value sums and the count. Space does not include fixed tables or intermediate work. It is not a physical byte count.

## Study sequence and interpretation

The initial study was open. The Gram results motivated the grid and spectral trials, which led to E and J. The two transfer variants tested E and J on new seeds with four nonzero residual coordinates and no pure rows. The deliberately biased variant uses exactly the same queries as the plain variant with new token weights. D was designed after these inspection steps, and evaluated retrospectively. This makes all D results exploratory. The experiment has no real KV, no randomized population error claim and no secret test set.

The functional interface assumes integer wire values, the specified dimensions and scales, the correct state, basis, prefix, degree and query pairing, and verified bounds. A caller must validate these before use. Treat any unsupported input, numerical exception, nonpositive denominator, failed enclosure or bad pairing as a refusal or a request for a separately verified route. Do not issue a result from a negative control. Orthogonal rotations and the ambient BF16 cast are exact for the tested representations. Raw inputs in the test harness are for validation only.

The scalar budget depends on the algebraic representation. D64 needs 480,656 logical numbers against 1,063,511 for D66. It achieved 1,343 passes on the same 1,728 calls as D66's 1,370. None failed the oracle. A portfolio cannot claim 2,713 outputs. The 335 accurate D64 deferrals are the best target for a future study. Keep the 50 incorrect deferrals and the four-token obstruction as controls.
