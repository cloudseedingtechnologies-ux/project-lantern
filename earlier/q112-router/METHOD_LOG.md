# Laboratory record • 27 December 2026

## Scope and selection

Carbon’s Wave 142 source bundle 412 was the test object. The earlier experiment directly exercised a Q112 helper and left public reachability open. The present tests start at packet sealing and routing, with no change to the original engine for the observation. The reference concerns attention over the exact stored input numbers. Inputs use representable BF16 entries transported as FP32. They are synthetic. This was a search for a constructive example, with no random sampling of model traffic.

Initial exploratory work included a constant-vector fast-path control, keys with exactly cancelling terms, sparse and nearly cancelling values, uniform logits, paired sign tests and variations of exponent and layout. The first exploratory invocation preceded build completion and was retried. A constant value by itself did not force the fallback. This negative result led to the pair of inputs with different key coordinates but identical mathematical logits. An independent C++ path also explored a small number of hot rows versus larger hot tails. Exploratory trials informed the final cases and are not included as observations in the matrix. Individual scratch trials are not a separate replay dataset.

The 20-request primary matrix was fixed after exploration. All four main builds use the same serialized requests. The O0 comparison repeats eight, not a random sample. The direct default-API experiment uses three heads and a different layout and its own receiver. Three more unique-maximum inputs were selected later to separate length, ties and denominator mass. Diagnostic traces were collected after the baseline. Only adjacent runs of identical exponential interval endpoints are stored, since their weights under the same denominator are identical. These checks establish the existence and mechanism of a wrong delivery. They cannot estimate deployment rates or certify untested code paths.

## Execution record

Linux x86-64, little-endian. CPU-only tests in private scratch, GCC 14.2.0, C++23, floating-point contraction disabled. The original O3 captures target Haswell. The secondary O0 build uses the compiler default CPU target. The separate direct-API builds use the same default target at O0 and O3. See observed/*.json for the capture build commands and hashes. They describe compilation from the pinned sources. No upstream prebuilt executable or live inference service was used. A fresh replay omits the Haswell option. Different compiler releases or floating-point modes may change individual bytes. Preserve any differing replies for numerical review.

The Python receiver uses exact integer and rational comparisons, and signed binary64 hex values where useful. The default public policy is the control. The experimental variants are alternatives against that single baseline. Trace writes are confined to a build in a temporary directory. No historical inputs were modified. The four-entry checker independently decodes the reply and reconstructs the exact request. It uses a second, shorter exponential bound. An independent software path on the same host does not establish reproduction by a separate laboratory.

## Interpretation

A pass of the replay script means the recorded evidence was reproduced. The untouched engine still failed on selected inputs. A single wrong delivery refutes a universal claim for this implementation. Neither the guard nor the widened design is released or qualified here. The former can withhold correct sibling heads under the outer job policy. The latter needs independent review across the whole arithmetic chain, including conversions and other approximation budgets. The numerical finding does not change earlier geometric results in isolation.

## Fresh replay result

Python 3.13.5 ran the full build and replay on a fresh copy. It exited 0 with all byte comparisons successful. The original, widened, guard and division-only builds each repeated all 20 jobs. The O0 build repeated eight. Extra jobs, self-tests, the width comparison and the instrumented trace also matched. The exact command was `python3.13 -IBS replay.py full`. See observed/full-replay-313.log. Its initial 140-entry manifest describes the experiment before adding the report, second checkpoint, standalone response checker and release records. That complete earlier inventory is preserved as observed/baseline.sha256. Every listed file remains byte-identical in the final kit. The release-level SHA256SUMS covers the final inventory.

The supplementary check_pair.py regression set matched all twelve expected checker outcomes under both Python 3.12.16 and Python 3.13.5. The standalone checker’s 10-digit approximate midpoint is for display. Only exact fractions determine its verdict.
