"""Deterministic tests for the Beam32, Round32 and Shelf32 references."""

from fractions import Fraction as Q
from itertools import product
import os
import sys
import unittest

import beam_ref as ref
from controls import (BASE_ROM, LABELS, QUERIES, ROM, big, carry, difference,
                      endpoint, four_marks, lens_witness, mutate, old_witness,
                      ordinary, pack, random_rows, raw, room)

COMPACT = LABELS[:2]


class PacketTests(unittest.TestCase):
    def test_rom_and_geometry(self):
        self.assertTrue(ref.verify_rom(ROM))
        for bad in (BASE_ROM, mutate(ROM, 0), mutate(ROM, 69470), mutate(ROM, -1)):
            with self.assertRaises(ValueError):
                ref.verify_rom(bad)
        for a in range(5):
            for n in range(33 if a else 1):
                j, w = ref._geometry(a, n)
                self.assertEqual((j, w), (a + 1, room(a, n)))
                self.assertLessEqual(7 + (32 - n) * j + a * n * w, 512)
                if n:
                    self.assertTrue(3 <= w <= 42)
                    if n <= 2:
                        self.assertEqual(w, 42)

    def test_large_squared_operand_equivalence(self):
        unit = 1 << 330
        threshold = 10 * unit // 11
        for delta in (-5, 0, 5):
            c = (threshold + delta, 0, 0, 0)
            self.assertGreater(((unit - c[0])**2).bit_length(), 511)
            self.assertEqual(ref.vote(c, 330, 2, 14), ref._lens.vote(c, 330, 2, 14))
        for sample in [lens_witness(0), lens_witness(1), old_witness(0), old_witness(1)]:
            from fixture import pack as pack_lens
            boxes = ref._lens.layout(raw(sample), pack_lens(sample), ROM)
            for box in boxes.values():
                self.assertEqual(ref.vote(*box), ref._lens.vote(*box))

    def test_all_high_shifts_and_rounding_thresholds(self):
        # Synthetic normalized values in scale-16 units, at 1/256 increments.
        for h in range(2, 132):
            s = 1 << h
            for largest in (64 * s, Q(255 * s, 2) - Q(1, 256),
                            Q(255 * s, 2), 128 * s - Q(1, 256)):
                if largest > 2**137:
                    continue
                scaled = (Q(largest), -Q(s, 2), -Q(s, 2) + Q(1, 256), Q(1, 256))
                nums = tuple(int(z * 256) for z in scaled)
                for rounded in (False, True):
                    block = ordinary([z / 16 for z in scaled], rounded)
                    box = ref._ordinary(block, tuple(range(4)), 0, 1 << 138, nums, 1, rounded)
                    c, frac, r, mask = box
                    self.assertEqual((frac, mask), (4, 0))
                    self.assertTrue(all(abs(x - y) < r for x, y in zip(c, scaled)))
                    self.assertEqual(block[0], h + (rounded and largest >= Q(255 * s, 2)))
                    self.assertLessEqual(max(map(abs, c)), 2**137 if rounded else 129 << 130)
                    self.assertEqual(ref.vote(*box)[1], "YES")
                    nearest = [ref._scalar._nearest(a, 4)[1] for a in c]
                    for sides in product((-r, r), repeat=4):
                        corner = [a + b for a, b in zip(c, sides)]
                        err = sum((x - y) ** 2 for x, y in zip(corner, nearest))
                        self.assertLessEqual(250**2 * err, 23**2 * sum(x*x for x in corner))

    def test_signed_magnitude_zero_and_canonical_output(self):
        rows = difference(17)
        for label in COMPACT:
            buf = pack(rows, label)
            flags = int.from_bytes(buf[3:7], "little")
            pos = 7 + 2 * (15 - (flags & ((1 << 15) - 1)).bit_count())
            self.assertEqual(buf[pos:pos + 2], bytes([0, 128]))
            box = ref.layout(raw(rows), buf, ROM, label)[-1]
            self.assertEqual(box, ((0, 0, 0, 0), 4, 2, 14))
            self.assertEqual(ref.vote(*box), ((0, 0, 0, 0), "IMPOSSIBLE"))
            bad = bytearray(buf)
            bad[pos + 1] = 0
            with self.assertRaises(ValueError):
                ref.layout(raw(rows), bad, ROM, label)

    def test_endpoint_and_carry(self):
        examples = [
            (endpoint(), [(0x3F81, 0x3C00), (0x3F80, 0x3C80), (0x3F80, 0x3C00)],
             [bytes([131, 64, 192, 0, 128]), bytes([131, 64, 192, 1, 129])]),
            (carry(), [(0x3F7F, 0x3EFE), (0x3F80, 0x3F00), (0x3F7F, 0x3EFC)],
             [bytes([130, 127, 255, 63, 191]), bytes([131, 64, 192, 32, 160])])]
        for rows, proposals, expected in examples:
            for i, label in enumerate(LABELS):
                buf = pack(rows, label)
                boxes = ref.layout(raw(rows), buf, ROM, label)
                self.assertEqual(tuple(boxes), QUERIES)
                if i < 2:
                    self.assertEqual(buf[7:12], expected[i])
                a, b = proposals[i]
                for box in boxes.values():
                    self.assertEqual(ref.vote(*box), ((a, a | 0x8000, b, b | 0x8000), "YES"))
                    c, frac, radius, _ = box
                    exact = [sum(col) << (115 + frac) for col in list(zip(*rows))[1:]]
                    self.assertTrue(all(abs(x - y) <= radius for x, y in zip(c, exact)))

    def test_compact_low_width_synthetic(self):
        # Artificial moments exercise the low branch at its first and last counts.
        for n in (7, 32):
            marks = set(QUERIES[:n])
            width = room(4, n)
            w_vals = (Q(5, 2), Q(-1, 2), Q(1, 4), Q(-7, 8))
            mass = 1 << 260
            nums = tuple(int((mass >> 126) * x) for x in w_vals)
            low = {q: (mass, nums if q in marks else (0, 0, 0, 0)) for q in QUERIES}
            data = bytes([n, width, 0]) + ((1 << n) - 1).to_bytes(4, "little")
            data += bytes((32 - n) * 5) + big(w_vals, width) * n
            data = data.ljust(15872, b"\0")
            for rounded in (False, True):
                boxes = ref._beam(data, tuple(range(4)), 0, {}, 0, low, marks, rounded)
                for q in marks:
                    self.assertEqual(boxes[q][1], 8 * width - 5)

    def test_four_physical_marks(self):
        rows = four_marks()
        for label in LABELS:
            buf = pack(rows, label)
            boxes = ref.layout(raw(rows), buf, ROM, label)
            if label in COMPACT:
                self.assertEqual(buf[:3], bytes([4, 22, 0]))
                self.assertEqual([q for q in boxes if boxes[q][1] == 170], [-9, -8, 8, 9])
            else:
                self.assertEqual([q for q in boxes if boxes[q][1] == 330], [-9, -8, 8, 9])
            self.assertEqual(ref.vote(*boxes[1])[1], "IMPOSSIBLE")

    def test_masked_and_random_streams(self):
        for rows, mask in [([(2, 1, 3, 5, 7), (2, -1, -3, -5, -7)] * 1024, 15),
                           (random_rows(), 1), ([(3, 0, 16, 0, -32)] * 2048, 5)]:
            for label in LABELS:
                buf = pack(rows, label)
                boxes = ref.layout(raw(rows), buf, ROM, label)
                if label in COMPACT:
                    self.assertEqual(buf[:3], bytes([0, 0, mask]))
                for box in boxes.values():
                    self.assertEqual(box[3], mask)
                    self.assertEqual(ref.vote(*box)[1], "YES")
                    for i in range(4):
                        if mask & (1 << i):
                            self.assertEqual(box[0][i], 0)
                            self.assertEqual(ref.vote(*box)[0][i], 0)

    def test_both_earlier_pairs(self):
        for generate in (old_witness, lens_witness):
            for label in LABELS:
                bufs = []
                for case in (0, 1):
                    rows = generate(case)
                    buf = pack(rows, label)
                    bufs.append(buf)
                    boxes = ref.layout(raw(rows), buf, ROM, label)
                    self.assertEqual(boxes[1][1:3], (330, 2))
                    self.assertEqual(ref.vote(*boxes[1])[1], "YES" if case else "IMPOSSIBLE")
                    self.assertTrue(all(ref.vote(*box)[1] == "YES"
                                        for q, box in boxes.items() if q != 1))
                self.assertNotEqual(*bufs)

    def test_all_record_boundaries_and_mutations(self):
        rows = old_witness(0)
        source = raw(rows)
        for label in LABELS:
            buf = pack(rows, label)
            if label in COMPACT:
                offsets = [0, 1, 2, 3, 4, 5, 6, 7, 8, 66, 67, 150, 151, 511, 512, -1]
            else:
                offsets = [0, 1, 2, 44, 169, 170, 340, 509, 510, 511, 512,
                           10 * 512 + 339, 10 * 512 + 340, 11 * 512, -1]
                offsets.extend(512 * page + 511 for page in range(11))
            for i in offsets:
                with self.subTest(label=label, byte=i), self.assertRaises(ValueError):
                    ref.layout(source, mutate(buf, i), ROM, label)
            for bad, packet in [(source[:-1], buf), (b"\x7f\xff" + source[2:], buf),
                                (source, buf[:512])]:
                with self.assertRaises(ValueError):
                    ref.layout(bad, packet, ROM, label)
            with self.assertRaises(ValueError):
                ref.layout(source, buf, BASE_ROM, label)
        with self.assertRaises(ValueError):
            ref.layout(source, buf, ROM, "other")


if __name__ == "__main__":
    print("Python", sys.version.split()[0], "platform", sys.platform,
          "affinity", sorted(os.sched_getaffinity(0)), "nice", os.nice(0), flush=True)
    unittest.main(verbosity=2)
