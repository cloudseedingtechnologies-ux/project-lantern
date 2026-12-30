"""Synthetic controls for adaptive.py. Run with python3 -B test_adaptive.py."""

from fractions import Fraction as Q
import os
import sys
import unittest

import adaptive
from test_verify import QUERIES, WEIGHT, ROM, difference, mutate, random_rows, raw


def room(n):
    if n == 0:
        return 0
    return max(w for w in range(1, 15) if 35 + (32 - n) * 10 + 4 * n * w <= 512)


def compact(values):
    word = 0
    for lane, value in enumerate(values):
        f = abs(value) * 16
        h = 0
        while f >= 4096:
            f /= 2
            h += 1
        m = int(f)
        if f != m and m % 2 == 0:
            m += 1
        field = (int(value < 0) << 19) + (h << 12) + m
        word += field << (20 * lane)
    return word.to_bytes(10, "little")


def full(values, w):
    scale = min(2**102, 2**(8 * w - 5))
    return b"".join((v * scale // 1).to_bytes(w, "little", signed=True)
                    for v in values)


def pack(rows):
    keys, *cols = zip(*rows)
    mask = sum(2**i for i, col in enumerate(cols)
               if all(sum(x for k, x in zip(keys, col) if k == t) == 0 for t in set(keys)))
    ordinary, marks, tags = [], [], []
    for q in QUERIES:
        weights = [WEIGHT[q * k] for k in keys]
        mass = sum(weights)
        values = [Q(2**126 * sum(x * wt for x, wt in zip(col, weights)), mass)
                  for col in cols]
        if Q(1, 4) <= max(map(abs, values)) < 16:
            tags.append(32 + len(marks))
            marks.append(values)
        else:
            tags.append(len(ordinary))
            ordinary.append(compact(values))
    n = len(marks)
    w = room(n)
    payload = (bytes([n, w, mask, *tags]) + b"".join(ordinary) +
               b"".join(full(v, w) for v in marks))
    return payload.ljust(15872, b"\0")


class AdaptiveAudit(unittest.TestCase):
    def test_budget_all_counts(self):
        for n in range(33):
            w = adaptive._width(n)
            self.assertEqual(w, room(n))
            self.assertLessEqual(35 + (32 - n) * 10 + 4 * n * w, 512)
            if n:
                self.assertGreaterEqual(w, 3)
                F = min(102, 8 * w - 5)
                eps = Q(2) ** (F - 110)
                a = 2 * (3 + eps)
                self.assertLess(Q(11, 10) * a / (Q(10, 11) * 2**F - a),
                                Q(1385, 10**8))

    def test_classification_exact_endpoints(self):
        base = 1 << 160
        mass = base << 126
        for m, marked in [(base // 4 - 1, False), (base // 4, True),
                          (16 * base - 1, True), (16 * base, False)]:
            for sign in (-1, 1):
                for lane in range(4):
                    nums = [0] * 4
                    nums[lane] = m * sign
                    self.assertEqual(adaptive._is_marked(mass, nums), marked)

    def test_ordinary_small_and_high(self):
        # Synthetic rational values at the layout stage, in least BF16 units.
        base = 1 << 160
        mass = base << 126
        for largest in [0, 1, base // 4 - 1, *[base << i for i in range(4, 134)]]:
            nums = (-largest, largest // 2, -(largest // 3), largest // 7)
            values = [Q(x, base) for x in nums]
            box = adaptive._ordinary(compact(values), mass, nums, 0, 1)
            c, F, r, _ = box
            self.assertEqual(F, 4)
            if largest < base // 4:
                self.assertLessEqual(max(map(abs, c)) + r, 5)
                self.assertEqual(adaptive.vote(*box)[1], "IMPOSSIBLE")
            else:
                self.assertGreaterEqual(max(map(abs, c)), 128 * r)
                self.assertEqual(adaptive.vote(*box)[1], "YES")
            for center, value in zip(c, values):
                self.assertLess(abs(16 * value - center), r)

    def test_signed_floors_all_widths(self):
        base = 1 << 160
        mass = base << 126
        nums = (1 - 16 * base, 16 * base - 1, -1, 0)
        values = [Q(x, base) for x in nums]
        for w in sorted(set(room(n) for n in range(1, 33))):
            buf = full(values, w)
            box = adaptive._marked(buf, w, mass, nums, 8, 1)
            F = min(102, 8 * w - 5)
            self.assertEqual(box, ((-(16 << F), (16 << F) - 1, -1, 0), F, 2, 8))
            self.assertEqual(adaptive.vote(*box)[1], "YES")
            with self.assertRaises(ValueError):
                adaptive._marked(mutate(buf, -1), w, mass, nums, 8, 1)

    def test_layout_on_physical_streams(self):
        examples = [
            ([(0, 0, 0, 0, 0)] * 2048, [], "YES"),
            (random_rows(), [], "YES"),
            (difference(13), [-1], "IMPOSSIBLE"),
            (difference(13, 4, 252), [-1, 1], "YES"),
            (difference(13, 4, 253), [-1, 1], "IMPOSSIBLE"),
            (difference(17), [-5, 5], "IMPOSSIBLE")]
        for rows, marks, expected in examples:
            buf = pack(rows)
            boxes = adaptive.layout(raw(rows), buf, ROM)
            self.assertEqual(tuple(boxes), QUERIES)
            self.assertEqual([q for q in QUERIES if boxes[q][1] > 4], marks)
            self.assertEqual(adaptive.vote(*boxes[1])[1], expected)
            for q, box in boxes.items():
                if q not in marks:
                    self.assertNotEqual(adaptive.vote(*box)[1], "HOLD")

    def test_all_packet_regions(self):
        rows = difference(13, 4, 252)
        buf = pack(rows)
        self.assertEqual(buf[:3], bytes([2, 14, 14]))
        data = raw(rows)
        for offset in [0, 1, 2, 3, 18, 19, 34, 35, 37, 44, 334, 335, 349,
                       446, 447, 511, 512, -1]:
            with self.subTest(byte=offset), self.assertRaises(ValueError):
                adaptive.layout(data, mutate(buf, offset), ROM)
        with self.assertRaises(ValueError):
            adaptive.layout(data, buf[:512], ROM)
        with self.assertRaises(ValueError):
            adaptive.layout(data, buf, mutate(ROM, 0))


if __name__ == "__main__":
    print("Python", sys.version.split()[0], "platform", sys.platform,
          "affinity", sorted(os.sched_getaffinity(0)), "nice", os.nice(0), flush=True)
    unittest.main(verbosity=2)
