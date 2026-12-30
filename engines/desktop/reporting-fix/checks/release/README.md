# Independent synthetic reporting controls

Generate in an absent directory from this folder.

```sh
umask 077
python3 -IBS controls.py NEW_DIRECTORY
```

The generator reads no candidate or historical data. It uses Python's standard library, no random seed, and CPU only. In Codex Cloud, CPython 3.12.14 and 3.13.5 produced identical files and an attempted reuse of the output directory failed. The 12,763,194-byte controls.jsonl SHA-256 is `f1a5631cadcfd206ded2c261873013a8bf90df51995d4cf759f9a7af621bbc95`.

Each JSON line has a unique name, requested output mode, fallback flag (0 or 1) and hexadecimal little-endian binary64 arrays q[64], k[T,64], v[T,64] and z[64]. Divide the k string length by 1,024 to recover T. A null z means refusal. Inputs are finite FP64 unless the test deliberately supplies nonfinite data. All outputs are synthetic proposals. Only the final words must fit the requested mode. The mathematical target uses stored values and exact scale one.

The 233 required labels are 104 PASS, 102 FAIL, 18 INVALID and 9 REFUSAL. The four optional_hold rows target a score separation of ±2⁻²¹⁴⁸ or a common product 2²⁰⁴⁶. They have two PASS and two FAIL mathematical labels. Record any unresolved HOLD separately. Never count it as an accurate delivery. Grade only after computing results from the input and proposed output bytes.

- Equal logits allow clearing the common denominator T. Check 100‖Tz−ΣV‖² ≤ ‖ΣV‖² using exact fractions. The same formula applies when every logit group has the same vector mean. Tests include signed 64-coordinate equality at extreme scales, adjacent format steps, an extra last-coordinate bit and all permutations of a three-term cancellation across hot and cold rows.
- For seven tokens with unequal scores separated by half-integers, bracket exp(1/2) by a degree-24 positive sum and twice the first omitted term for its tail. Raise both endpoints to nonnegative integer powers after a common shift, then enclose each weighted mean and both squared norms with rational bounds. The inside and outside controls are strictly separated.
- A positive or negative unit-valued term at gap 2,048 behind a zero-valued winner gives 0 < |y| < 2⁻²⁰⁴⁸. Every proposed zero or minimum step fails. At the 9 and 11 boundaries, monotonicity determines which side of 10 the weighted average lies on even when the score gap is extremely small or large.
- Nonfinite inputs, nonfinite outputs and words incompatible with the requested format require INVALID. Refusals are separate from returned zeros in both fallback states.

Development checks caught a vector slice length error, then a sign comparison that had narrowed a tiny fraction to floating point. Both were corrected before sealing the generator. The optional precision rows retain the second regression.
