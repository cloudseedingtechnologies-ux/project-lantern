"""Synthetic tests, with no archive access."""
import math
import struct
import unittest
from fractions import Fraction as F

from check_budget import DEVICES, check_device, directed, evaluate, nearest_bf16, norm_guard


def synthetic():
    # 64 equal components give exact Euclidean norms 8 and 1/128 for z and h-z.
    delta = 2.0**-10
    out = norm_guard([math.nextafter(delta, math.inf)] * 64, 1)
    return dict(engine="V72.3-Audit", machine=DEVICES["cth"], file="synthetic", layer=0,
                head=0, fmt="BF16", gpu_certified=False, gpu_tier=1,
                gpu_poisoned=False, gpu_all_v_zero=False,
                cpu_b5_attempted=True, cpu_b5_certified=True, delivered=True,
                cpu_kulisch_attempted=False, cpu_kulisch_ran=False, cpu_kulisch_certified=False,
                final_status="TIER2_CPU_B5_CERT",
                gpu_budget=dict(E_total_hi=0.125, h_norm_lo=1),
                cpu_b5_budget=dict(b_weight_hi=2.0**-46, b_arith_hi=2.0**-45,
                                   b_output_hi=out, all_v_zero=False),
                nominal_f64_hex=[struct.pack(">d", 1 + delta).hex()] * 64,
                delivered_f64_hex=["3ff0000000000000"] * 64)


class BudgetChecks(unittest.TestCase):
    def test_even_midpoints_sign_and_carry(self):
        for s in (-1, 1):
            for num, rounded in ((257, 256), (259, 260), (511, 512)):
                self.assertEqual(nearest_bf16(s * num / 256), s * rounded / 256)

    def test_double_rounding_would_change_result(self):
        x = math.nextafter(257 / 256, math.inf)
        f32, = struct.unpack(">f", struct.pack(">f", x))
        self.assertEqual(nearest_bf16(x), 129 / 128)
        self.assertEqual(nearest_bf16(f32), 1)

    def test_normal_domain(self):
        for x in (0., float("nan"), math.inf, 2.0**-127):
            with self.assertRaises(ValueError):
                nearest_bf16(x)

    def test_known_norm(self):
        d = evaluate(synthetic())
        self.assertLessEqual(d["cpu_zlo"], 8)
        self.assertGreater(d["cpu_zlo"], 7.99)
        self.assertGreaterEqual(d["output_charge"], 1 / 128)
        self.assertEqual(d["conversion_norm_over_delivered_norm"], 2.0**-10)

    def test_one_bit_substitution(self):
        a = synthetic()
        a["delivered_f64_hex"][5] = "3ff0000000000001"
        with self.assertRaisesRegex(ValueError, "BF16 rounding"):
            evaluate(a)

    def test_undercharge_and_one_ulp_overcharge(self):
        for replacement, message in ((0.007, "exact output charge"), (None, "recomputed output charge")):
            a = synthetic()
            b = a["cpu_b5_budget"]
            b["b_output_hi"] = replacement or math.nextafter(b["b_output_hi"], math.inf)
            with self.assertRaisesRegex(ValueError, message):
                evaluate(a)

    def test_gpu_gate_pass_inconsistent_with_decline(self):
        a = synthetic()
        a["gpu_budget"]["E_total_hi"] = 1 / 16
        with self.assertRaisesRegex(ValueError, "GPU decline"):
            evaluate(a)

    def test_real_sum_passes_but_guarded_sum_fails(self):
        a = synthetic()
        b = a["cpu_b5_budget"]
        b["b_weight_hi"] = directed(F(8, 11) - F(b["b_output_hi"]) - F(b["b_arith_hi"]), -1)
        with self.assertRaisesRegex(ValueError, "outward threshold"):
            evaluate(a)

    def test_wrong_decision_or_count(self):
        a = synthetic()
        with self.assertRaisesRegex(ValueError, "duplicate fallback"):
            check_device([a] * 626, a["machine"])
        with self.assertRaisesRegex(ValueError, "fallback count"):
            check_device([dict(a, gpu_certified=True)] * 626, a["machine"])
        with self.assertRaisesRegex(ValueError, "CPU flags"):
            evaluate(dict(a, final_status="REFUSED"))

    def test_a_smaller_weight_charge_can_still_pass(self):
        # Illustrates why the checker cannot certify the provenance of upstream bounds.
        a = synthetic()
        a["cpu_b5_budget"]["b_weight_hi"] /= 2
        self.assertLess(evaluate(a)["cpu_lhs_over_zlo"], 1)


if __name__ == "__main__":
    unittest.main()
