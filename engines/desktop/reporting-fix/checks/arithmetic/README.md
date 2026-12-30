# Independent CPU arithmetic review • 2026-12-28 UTC

Codex Cloud, GCC 14.2.0, GMP 6.3.0, C++17, one CPU worker. Tested the newly authored arithmetic source with SHA-256 84c2db0a4fe2c63c3a8145334dce5023ec06386188a7a8b522c87e0d2c06726a. All inputs are synthetic. No candidate or GPU execution.

- All 18 large-group boundary checks matched, with 12 passes and six failures. Earlier drafts held exact equality above 96 score groups and some signed perturbations at very large gaps. Both regressions are resolved in this revision. For constant values the true coordinate is 10. In the perturbed cases the total tail weight lies strictly between 0 and 131 × 2⁻⁶⁵⁵³⁶. The coordinate therefore lies strictly on the indicated side of 10 and within 0.01 of it. At 9 and 11 the permissible sides are opposite.
- All 480 signed 64-coordinate trials matched independent rational bounds, including all reported upper bounds. Each of 120 heads supplied two perturbations at each edge of the 10% band. The six power-of-two scales span −1040 to 800. The independent computation encloses each exponential by inverting a positive Taylor sum with a bounded tail, then divides the signed numerator intervals by the positive denominator interval before computing squared lengths. Seed 0x129ef743.
- All 65,536 BF16 patterns, 16,809,728 FP32 widenings including both signs of every subnormal, 638,297 format checks and 552 exponential enclosures passed. Seed 0xc07a5e.

The revised score-group acceptance test uses convexity of F(y)=100‖z−y‖²−‖y‖². Its Hessian is 198I. The revised tail check factors out the strictly positive second-group weight r when the first group lies on the threshold. The two terms of F/r use the same integer scale 2^(3p), with sign-aware outward multiplication by r. Both tests are sufficient decisions. Other unresolved intervals may still require HOLD. A source review of the revised reporting counters found that invalid traces are now excluded from event counts. This review covers arithmetic and host reporting, with no inference about earlier unknown native routes.

## Repeat in a fresh private directory

From the directory containing these tests, set SRC to the folder containing lantern_accuracy.cpp and lantern_report.hpp. Set OUT to a fresh path.

```sh
set -eu
umask 077
mkdir "$OUT"
opts='-std=c++17 -O2 -fno-fast-math -ffp-contract=off -Wall -Wextra -Werror -pedantic'
g++ $opts -I"$SRC" -c "$SRC/lantern_accuracy.cpp" -o "$OUT/accuracy.o"
for t in many_scores multiaxis
do
  g++ $opts -I"$SRC" "$t.cpp" "$OUT/accuracy.o" -lgmpxx -lgmp -o "$OUT/$t"
  "$OUT/$t" > "$OUT/$t.log"
  cmp "$t.log" "$OUT/$t.log"
done
g++ $opts -I"$SRC" integer_review.cpp -lgmpxx -lgmp -o "$OUT/integer_review"
"$OUT/integer_review" > "$OUT/integer_review.log"
cmp integer_review.log "$OUT/integer_review.log"
```

The last test includes the newly authored arithmetic source directly to inspect its private numeric routines.
