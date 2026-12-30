"""Lens32 integer, format and synthetic numerical cross-checks."""

from decimal import Decimal, localcontext
from fractions import Fraction
import os
import sys
import unittest

import lens_ref as ref
from fixture import (BASE_ROM, INC, ROM, QUERIES, big, difference, geometry,
                     mutate, old_witness, pack, random_rows, raw, row_weights)
from lens_edge import FACTORS, certify, witness


def four_marks():
    p = [1]
    for j in FACTORS[:30]:
        p = [x - y for x, y in zip([0] * j + p, p + [0] * j)]
    sums = [0] * 256
    sums[42:42 + len(p)] = p
    rows = []
    for k, coeff in enumerate(sums, -128):
        a, r = divmod(coeff, 8)
        for i in range(8):
            v = a + (i < r)
            rows.append((k, v, -v, v, -v))
    return rows


class LensAudit(unittest.TestCase):
    def test_rom_and_mutations(self):
        self.assertTrue(ref.verify_rom(ROM))
        self.assertEqual(ref._increment(), INC)
        for i in (3, 8193, 8194, 69409, 69410, 69470, 69471, -1):
            with self.subTest(byte=i), self.assertRaises(ValueError):
                ref.verify_rom(mutate(ROM, i))
        for bad in [BASE_ROM, ROM[:-1], ROM + b"\0"]:
            with self.assertRaises(ValueError):
                ref.verify_rom(bad)

    def test_all_geometries(self):
        for a in range(5):
            for n in range(33 if a else 1):
                stride, width = ref._geometry(a, n)
                self.assertEqual((stride, width), geometry(a, n))
                self.assertLessEqual(35 + (32 - n) * stride + n * a * width, 512)
                if n:
                    self.assertLessEqual(3, width)
                    self.assertLessEqual(width, 42)
                    F = min(330, 8 * width - (5 if width <= 13 else 6))
                    eps = (Fraction(2) ** (F - 110) if width <= 13 else
                           Fraction(8448, 1 << (346 - F)))
                    self.assertLessEqual(eps, Fraction(33, 256))
                    A = 2 * (3 + eps)
                    margin = Fraction(11, 10) * A / (Fraction(10, 11) * 2**F - A)
                    self.assertLess(margin, Fraction(1385, 10**8))

    def test_field_endpoints(self):
        # Synthetic sums target the signed endpoints and high-branch overshoot.
        for w in range(3, 43):
            F = min(330, 8 * w - (5 if w <= 13 else 6))
            base = 1 << 370
            top = 16 * base + (-1 if w <= 13 else 1)
            nums = (-top, top, -1, 0)
            buf = big([Fraction(v, base) for v in nums[:3]], w)
            centers, frac, r, mask = ref._marked(
                buf, w, base << 126, nums, (0, 1, 2), 8, 1)
            self.assertEqual((frac, r, mask), (F, 2, 8))
            self.assertEqual(centers, (-(16 << F) - (w >= 14),
                                       (16 << F) - (w <= 13), -1, 0))
            self.assertTrue(all(-(1 << (8 * w - 1)) <= v < (1 << (8 * w - 1))
                                for v in centers))

    def test_all_step_lengths_decimal(self):
        # Covers every |q| and every occupied-key gap from 0 through 256.
        keys = tuple(range(-128, 129))
        with localcontext() as ctx:
            ctx.prec = 220
            for q in range(1, 17):
                table = row_weights(keys, q, True)
                self.assertEqual(table[::-1], row_weights(keys, -q, True))
                self.assertEqual(table[0], 2**480)
                for r in range(1, 257):
                    exp = (Decimal(q * r) / 512).exp()
                    loss = exp * (1 << 480) - table[r]
                    self.assertGreater(loss, 0)
                    self.assertLess(loss, 8448 * exp)
                    self.assertLessEqual(table[r].bit_length(), 492)

    def test_extreme_products_and_internal_gaps(self):
        # Many copies at one endpoint stress 503-bit mass and 510-bit signed sum.
        for sign in (1, -1):
            rows = [(-128 * sign, 1, 0, 0, 0)] + [(128 * sign, 128, -128, 1, 0)] * 2047
            groups = ref._scalar._group(raw(rows))
            q = sign * 16
            mass, nums = ref._high_moments(q, groups, INC)
            self.assertEqual(mass.bit_length(), 503)
            self.assertEqual(nums[0].bit_length(), 510)
            self.assertEqual((nums[0] << 456).bit_length(), 966)
            keys, *cols = zip(*rows)
            weights = row_weights(keys, q, True)
            self.assertEqual(sum(weights), mass)
            self.assertEqual(nums, tuple(sum(w * x for w, x in zip(weights, col))
                                         for col in cols))
        with self.assertRaises(ArithmeticError):
            ref._mul(1 << 511, 1)
        with self.assertRaises(ArithmeticError):
            ref._limited(1 << 1023)

    def test_masks_and_packing(self):
        base = difference(13, 4, 252)
        for mask in range(16):
            lanes = [i for i in range(4) if not mask & (1 << i)]
            data = [(key, *[0 if mask & (1 << i) else (-1)**i * v
                            for i in range(4)]) for key, v, *_ in base]
            buf = pack(data)
            checked = ref.layout(raw(data), buf, ROM)
            self.assertEqual(tuple(checked), QUERIES)
            self.assertEqual(buf[2], mask)
            self.assertEqual(buf[0], 2 if lanes else 0)
            for box in checked.values():
                self.assertEqual(box[3], mask)
                self.assertTrue(all(box[0][i] == 0 for i in range(4) if i not in lanes))
            if not lanes:
                self.assertTrue(all(ref.vote(*box) == ((0, 0, 0, 0), "YES")
                                    for box in checked.values()))
                self.assertFalse(any(buf[35:]))
            if len(lanes) % 2:
                # The upper four bits of each odd-lane ordinary record are unused.
                changed = bytearray(buf)
                changed[34 + geometry(len(lanes), 2)[0]] |= 128
                with self.assertRaises(ValueError):
                    ref.layout(raw(data), changed, ROM)

    def test_raw_and_packet_rejections(self):
        rows = old_witness(0)
        data, buf = raw(rows), pack(rows)
        for i in (0, 1, 2, 3, 18, 19, 34, 35, 37, 124, 125, 208, 209, 511, 512, -1):
            with self.subTest(byte=i), self.assertRaises(ValueError):
                ref.layout(data, mutate(buf, i), ROM)
        with self.assertRaises(ValueError):
            ref.layout(data, buf[:512], ROM)
        with self.assertRaises(ValueError):
            ref.layout(data[:-1], buf, ROM)
        with self.assertRaises(ValueError):
            ref.layout(b"\x81\x00" + data[2:], buf, ROM)
        with self.assertRaises(ValueError):
            ref.layout(data, buf, BASE_ROM)

    def test_full_q250_branch_and_random_data(self):
        rows = four_marks()
        buf = pack(rows)
        self.assertEqual(buf[:3], bytes([4, 12, 0]))
        boxes = ref.layout(raw(rows), buf, ROM)
        self.assertEqual([q for q, box in boxes.items() if box[1] == 91], [-9, -8, 8, 9])
        data = random_rows()
        buf = pack(data)
        self.assertEqual(buf[:3], bytes([0, 0, 1]))
        self.assertTrue(all(ref.vote(*box)[1] == "YES"
                            for box in ref.layout(raw(data), buf, ROM).values()))

    def test_previous_pair_resolves(self):
        packets = []
        for case, expected in enumerate(("IMPOSSIBLE", "YES")):
            rows = old_witness(case)
            buf = pack(rows)
            self.assertEqual(buf[:3], bytes([2, 42, 14]))
            boxes = ref.layout(raw(rows), buf, ROM)
            self.assertEqual(boxes[1][1:3], (330, 2))
            self.assertEqual(ref.vote(*boxes[1])[1], expected)
            self.assertTrue(all(ref.vote(*box)[1] == "YES" for q, box in boxes.items()
                                if q != 1))
            packets.append(buf)
        self.assertNotEqual(*packets)

    def test_new_identical_packets(self):
        packets = []
        for case, expected in enumerate(("IMPOSSIBLE", "YES")):
            rows = witness(case)
            buf = pack(rows)
            self.assertEqual(buf[:3], bytes([2, 22, 0]))
            boxes = ref.layout(raw(rows), buf, ROM)
            self.assertEqual(ref.vote(*boxes[1]), ((1, 0, 0, 0), "HOLD"))
            self.assertTrue(all(ref.vote(*box)[1] == "YES" for q, box in boxes.items()
                                if q != 1))
            c, _, slack = certify(rows, case)
            self.assertGreater(slack, 0)
            self.assertEqual(ref.vote(c, 200, 2, 0)[1], expected)
            packets.append(buf)
        self.assertEqual(*packets)


if __name__ == "__main__":
    print("Python", sys.version.split()[0], "platform", sys.platform,
          "affinity", sorted(os.sched_getaffinity(0)), "nice", os.nice(0), flush=True)
    unittest.main(verbosity=2)
