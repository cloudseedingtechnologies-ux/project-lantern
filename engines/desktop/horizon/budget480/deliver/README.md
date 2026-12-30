# Planar reader bounds and a translated rounding test

**Scope.** Independent component study for Lantern Desktop. This uses synthetic aggregates, eight generated physical wires and the Orbit numerical tariff. The decision tolerance is exact inclusive 10% in relative Euclidean norm. A budget denial returns no words. The component study cannot certify a complete reader or a real model.

[Arithmetic and capacity](BOUNDS.md) · [Signed contacts](CONTACT.md)

| Question | Result under the stated compact model |
|---|---|
| Does one Q480 stage fit on 558 sites? | Yes. At most 17,599 credits with leading zeros skipped, or 19,827 when every numerator coefficient is tested. |
| Can a packet hold more sites? | Yes. Count-specific widths fit 818 sites in the first layout and 954 in the second. |
| Can the arithmetic use them all? | Every projection through 790 sites fits with direct scoring. Precomputed coordinate products raise the envelope to 910 for the second layout, with just one credit of margin. |
| Do higher precision and two agreeing calculations prove nearestness? | No. The translated controls below produce all four right/wrong pairs for a numerical word and separately for signed zeros. Every proposed vector remains strictly below 1/256 relative error. |

### Reproduce from this directory

The full package contains the pinned siblings `orbit9/powers.py` and `demand6/charge_gate.py`. Run these commands from this directory with the package layout intact. The physical generator and exact sign witness in contact.py also work via runpy in isolation.

~~~sh
set -euo pipefail
sha256sum --quiet -c SHA256SUMS
python3 -IBS verify.py   | cmp - trial01.json
python3 -IBS extended.py | cmp - trial02.json
python3 -IBS contact.py  | cmp - trial03.json
~~~

CPython 3.12.14 and 3.13.5 with optimization on 3.13 produced identical JSON on the shared Codex Cloud CPU, single logical processor 3 at low priority. No random seed, network or nonstandard Python packages are required. The numerical meter and existing public startup come from the two pinned siblings. The interval reference, metered ratio and gates and the count layouts were written independently for these checks.

### What each comparison covers

- **trial01.json** includes whole-grid downward-weight checks, 18 layout round trips, 54 malformed length or tag rejections and 468 gate probes per center precision. The 18 synthetic aggregate cases are reused for three precisions and two zero policies. Per precision, 33 of the 36 method calls complete, three deny, and 66 shortened caps suppress the answers. The strict and positive tests near a boundary include synthetic centers without any required physical realization.
- **trial02.json** compares three ways to project the same input on 26 aggregate controls. There were 68 completed calls, 10 denials and 136 extra shortened-cap probes. The positive tests reproduce the physical words. A separate sign and interval calculation confirms exclusion when warranted. Startup, coverage, sizes and widths are reported separately.
- **trial03.json** evaluates unmetered word formulas on eight different 2,048-row wires at the same query, representing two different mathematical targets. The wires were constructed specifically to expose approximation effects. They give no estimate of frequency. These checks use a proof by exact prefix sums and a second check by a directed high-precision Taylor interval.

All records of synthetic score sums used by the first two checks have positive counts totaling 2,048 and each signed sum is at most 128 times its count in magnitude. Integer quotient and remainder allocation realizes every such aggregate by bounded rows. The two studies start from trusted grouped counts. They omit sealing, raw transport and any extra policy work except where explicitly reserved. The packet and scratch figures are packed logical designs. Python container sizes and wall-clock speed are separate engineering questions.

