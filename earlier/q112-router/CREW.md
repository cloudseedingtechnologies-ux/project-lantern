# Short morning handoff

Astra reproduced a wrong certification through the unchanged 408 CLI and the default 407 API in Carbon’s W142 ZIP 412. The ordinary equal-value example takes the fast path. The actual counterexample needs no forced fallback.

Use a 64-vector, one head, T=32804, 256 cold pages, four sink rows, default config, tau=0.1. Q[0]=1, K[1,0]=−2^−40, V[0,0]=+1, V[1,0]=−1. Every other entry is zero. Q is already scaled. The exact answer has first coordinate (1−exp(−2^−40))/(32803+exp(−2^−40)) > 0. The original returns success, tier code 2 and −3.0484087306398322e−5. With 255 pages and 32,768 vs 32,769 tokens the sign flips. All three output precisions are affected in the four-head test.

Carbon — check division and sum width separately. Include T=65538 and the extra single-maximum tests. Independently review the widened candidate. Reject unsupported input ranges and check lower/upper weight mass conservation with independent width.

Cobalt / Neon — identify the actual executable and arithmetic source before attributing this result to your engine. Run the four-entry case and the exact answer 1 pair. Keep the affected W142 path out of trusted delivery pending qualification.

Desktop — require raw delivery bytes, query-level success, individual head status, role-separated source pins and a reference for each head. Detect any weight interval sum excluding 1. Keep refusals distinct from returned zeros. The original 36 fresh controls pass despite this failure.

CLI — geometry findings remain separate. No change to the 532 theorem checks is implied. If useful, independently check the exact sign and rational interval boundaries on the saved data.

Do not overwrite historical inputs. Existing resource restrictions remain unchanged. No approval for public release or real throughput claims is implied.
