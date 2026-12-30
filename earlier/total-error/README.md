# Lantern · Complete error review

Private, offline, synthetic review for Cloud Seeder. The dispatch note is CREW.md. Read Lantern_Total_Error.pdf first. Existing files remain unchanged. Campaign #426 stayed paused.

## Replay on Debian

From the extracted Lantern_Total_Error directory, inspect the Python and shell sources. Use GNU coreutils and CPython 3.12 or 3.13 with assertions enabled. Only standard-library modules are needed. Use one of these commands.

    sh replay.sh
    PYTHON=python3.13 sh replay.sh guide

The first command runs the new numerical and protocol controls plus the earlier captured-vector replay. The second also checks the supplied Desktop ZIP, extracts it afresh, runs strict hashes, reruns its two reviewed scripts (audit_index.py and lantern_probe.py), and rechecks the shelf from the metadata. A successful replay includes reproduction of counterexamples. Scratch results remain in the printed private temporary directory. Allow 150 MB of free working space. No model downloads, GPU, NVMe workloads or research environment changes. The frozen return bytes are authoritative for the synthetic receipt. A libm difference when regenerating the producer on another host merits inspection even if the stored receipt checks out.

## Read the results by evidence type

| Area | Files | Meaning |
|---|---|---|
| Exact math | numerics/BUDGET.md, grid.py and witness.py | General proof with explicit hypotheses, full 59,049-case integer comparison and floating boundary controls |
| V72 | gate/GATE.md, check_gate.py | Real-algebra derivation and stronger bound. Includes a 65,610-case exhaustive small uncertainty test and a counterexample for downstream decisions |
| Numeric replay | numerics/receiver.py, returns.f32le, receipt.json, producer.py and compare.py | Sixty synthetic 64D heads with eight active tokens of ten, integer exponential enclosures and an independent decimal cross-check |
| Audit v1.1 | numerics/protocol.py and protocol.json | Eleven evidence cases plus seven fallback cases. Demonstrates independent gates and their failure modes on toy fixtures |
| Cobalt | performance/Cobalt.txt, REVIEW.md, display.json and reconcile.py in performance/ | Original user-supplied transcript and calculations on its displayed rates, plus a source check against V71. No V72 binary, Lean or NVMe replay |
| Continuity | continuity/ | Prior 56-case synthetic evidence preserved as supplied. See its README.md |
| Mathematical atlas | guide/ATLAS.md, shelf.py and shelf.txt | The nine requested families, four additional leads and checks possible without the original repository data |
| Desktop | original/ and logs/ | Exact ZIP and sidecar, strict verifier and logs. build/PIN in the original is 0364b3e06d1c3b91010358658966a9ae79491f15 |
| Snapshot | .astralis/lantern-total-error/000001/ | Separate checkpoint and handoff for this review. The earlier branches have independent histories |

The optional two-argument performance source check needs the earlier Lantern Audit 1.0.0 package. See performance/REVIEW.md. Its static inputs were checked during this review. The optional check is separate from sh replay.sh. The original inputs of this addition were the Desktop guide under the authorized private researcher folder, the Cobalt transcript and the attached previous Lantern review (hashes in the kit). The V72 ZIP link in the transcript is a local path. The original Desktop source ZIP has separately supplied SHA-256 e9d432286e57165dc40d4e5862275a72893f1ed407241bf7d6d99c4b6da58cb4 and 20,834,651 bytes. The sidecar hash in check_source.py is a recorded readback. The in-kit manifest checks completeness of named transfers against recorded hashes. Trust in the origin and in capture boundaries requires separately held information.

## Interpretation of assurance

- The method in numerics/receiver.py recomputes a finite numerical statement from exact synthetic inputs, a fixed active set, delivered bytes and an explicitly bounded function. Clients can reproduce the proof by recomputation. It is a reference implementation with a fixed schema. It is not a general proof assistant, a substitute for independent input custody or a production parser.
- The test data are intentionally structured and sometimes adversarial. The decimal comparison shares the fixture generator and uses independent arithmetic. The two Python versions share a host. The signed-page grid assumes continuous balls and two independently bounded omitted masses. No sample rate or timing claim follows.
- The new signed-page test improved the designed grid but added zero decisions in the separate 60-head test. Preserve both results. A measured improvement would require a change to a physical read decision across a group and a lower total time at the same numerical contract.
- The fixed revision was identified by the supplied archive. I checked the inventory and navigation within that snapshot and used the public project landing and scope pages for corroboration. The full 3.27 GB Git tree, family 266 raw records, upstream numerical exclusions and Lean kernels were not rerun here.

## Primary references

- [OpenAI Math catalogue and scope](https://github.com/openai/math). [Family 266](https://github.com/openai/math/blob/main/lean/docs/266.md) identifies a five-basis formal bound versus the three-basis manuscript claim. [Family 097](https://github.com/openai/math/blob/main/lean/docs/097.md) makes the zero-sum hypothesis explicit. The supplied atlas contains revision-specific links.
- [Cohen and Fausti, Hyperbolic contractivity and the Hilbert metric on probability measures](https://arxiv.org/abs/2309.02413). The factor in BUDGET.md uses the probability convention TV = half the L1 difference.
- [Luo et al., Certify with Cheap Keys, Attend with Exact Ones](https://arxiv.org/abs/2612.23910). Penumbra’s key summaries address retained mass. A relative vector guarantee and task-level needle retrieval require additional arguments.

Every new result is local to this report. The independent work did not run a live device benchmark or change existing research. No third-party delivery or changes to permissions were made.
