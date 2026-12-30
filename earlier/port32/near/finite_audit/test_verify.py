"""Deterministic synthetic verification. Run with python3 -B test_verify.py."""

import math
import os
import random
import struct
import sys
import unittest
from decimal import Decimal, localcontext
from fractions import Fraction as Q

import verify

QUERIES = (*range(-16, 0), *range(1, 17))
PRODUCTS = sorted({i * j for i in QUERIES for j in range(-128, 129)})
with localcontext() as context:
    context.prec = 160
    EXP = {t: (Decimal(t) / 512).exp() for t in PRODUCTS}
    WEIGHT = {t: int(v * (1 << 250)) for t, v in EXP.items()}
INDEX = {v: i for i, v in enumerate(PRODUCTS)}
ROM = (b"".join(struct.pack("<H", INDEX.get(t, 0xFFFF))
                for t in range(-2048, 2049)) +
       b"".join(v.to_bytes(32, "little") for v in WEIGHT.values())).ljust(69649, b"\0")


def raw(rows):
    return b"".join(struct.pack("<5h", *row) for row in rows)


def packet(rows, w):
    """Test fixture. Sum directly by row, encode via scaled comparisons."""
    frac = {4: 19, 16: 102}[w]
    cap = {4: 1 << 23, 16: 1 << 119}[w]
    keys, *columns = zip(*rows, strict=True)
    zero = [all(sum(x for key, x in zip(keys, col) if key == k) == 0
                for k in set(keys)) for col in columns]
    out = bytearray()
    for q in QUERIES:
        weights = [WEIGHT[q * k] for k in keys]
        mass = sum(weights)
        for col, known_zero in zip(columns, zero):
            if known_zero:
                out.extend((255 << (8 * (w - 1))).to_bytes(w, "little"))
                continue
            value = sum(x * wt for x, wt in zip(col, weights))
            top = abs(value) * 2 ** (126 + frac)
            h = 0
            while top >= cap * mass * 2 ** h:
                h += 1
            u, tail = divmod(top, mass * 2 ** h)
            if tail and not u % 2:
                u += 1
            code = u + cap * (value < 0) + 2 * cap * h
            out.extend(code.to_bytes(w, "little"))
    return bytes(out).ljust(15872, b"\0")


def difference(power, amplitude=1, raised=0):
    """One unmasked column with numerator amplitude * (exp(q/512)-1)**power."""
    data = []
    for j in range(power + 1):
        total = amplitude * math.comb(power, j)
        sign = (-1) ** (power - j)
        while total:
            v = min(total, 128)
            data.append((j, sign * v, 0, 0, 0))
            total -= v
    return data + [(62, 0, 0, 0, 0)] * (2048 - len(data) - raised) + [
        (63, 0, 0, 0, 0)] * raised


def mutate(data, index):
    changed = bytearray(data)
    changed[index] ^= 1
    return changed


def random_rows():
    rng = random.Random(18357)
    rows = []
    for i in range(1024):
        k = rng.randrange(-128, 129)
        v = rng.randrange(-128, 129)
        for s in [-1, 1]:
            rows.append((k, s * v, *[rng.randrange(-128, 129) for _ in range(3)]))
    return rows


def bf_value(b):
    # Direct value in least BF16 units, independent of the search routine.
    field = b & 32767
    exp = field >> 7
    val = field if exp < 2 else ((field % 128) + 128) * 2 ** (exp - 1)
    return -val if b & 32768 else val


class ScalarAudit(unittest.TestCase):
    def test_rom_all_decimal_floors_and_corruptions(self):
        self.assertEqual(len(WEIGHT), 1913)
        self.assertIs(verify.verify_rom(ROM), True)
        for i in [0, 2, 8193, 8194, 8194 + 32 * INDEX[0], 69409, 69410, -1]:
            with self.subTest(byte=i), self.assertRaises(ValueError):
                verify.verify_rom(mutate(ROM, i))
        with self.assertRaises(ValueError):
            verify.verify_rom(ROM[:-1])

    def test_all_bf16_midpoints(self):
        F = 19
        for b in range(0x7F7F):
            mid = (bf_value(b) + bf_value(b + 1)) << (F - 1)
            for offset, code in [(-1, b), (0, b + (b % 2)), (1, b + 1)]:
                for sign in (1, -1):
                    result = verify._nearest(sign * (mid + offset), F)
                    expected = code | (0x8000 if sign < 0 and code else 0)
                    self.assertEqual(result, (expected, bf_value(expected) << F))

    def test_zero_and_extremes(self):
        for w, frac, top_h in [(4, 19, 130), (16, 102, 117)]:
            for rows, mask, proposal in [
                ([(128, 128, -128, 1, 0)] * 2048, 8, (0x3F80, 0xBF80, 0x3C00, 0)),
                ([(-128, 1, 2, 3, -4), (-128, -1, -2, -3, 4)] * 1024,
                    15, (0, 0, 0, 0))]:
                checked = verify.layout(raw(rows), packet(rows, w), ROM, w)
                self.assertEqual(tuple(checked), QUERIES)
                for box in checked.values():
                    self.assertEqual(box[1:], (frac, 2 if mask == 15 else 2 << top_h, mask))
                    self.assertEqual(verify.vote(*box), (proposal, "YES"))

    def test_raw_packet_and_mask_rejections(self):
        data = [(128, 1, 0, -128, 100)] * 2048
        rows = raw(data)
        for w in [4, 16]:
            buf = packet(data, w)
            for index in [0, w - 2, w - 1, w, 2 * w - 1, 128 * w - 1, 128 * w, -1]:
                with self.subTest(byte=index), self.assertRaises(ValueError):
                    verify.layout(rows, mutate(buf, index), ROM, w)
            for bad in [rows[:-1], mutate(rows, 0), b"\x7f\xff" + rows[2:]]:
                with self.assertRaises(ValueError):
                    verify.layout(bad, buf, ROM, w)
            with self.assertRaises(ValueError):
                verify.layout(rows, buf[:-1], ROM, w)
            with self.assertRaises(ValueError):
                verify.layout(rows, buf, mutate(ROM, 0), w)
            with self.assertRaises(ValueError):
                verify.layout(rows, buf, ROM, 8)
        with self.assertRaises(ValueError):
            verify.vote((0, 1, 0, 0), 19, 2, 2)

    def test_votes_and_thresholds(self):
        for F in [19, 102]:
            unit = 1 << F
            self.assertEqual(verify.vote((0, 0, 0, 0), F, 2, 0)[1], "IMPOSSIBLE")
            self.assertEqual(verify.vote((unit // 2 - 2, 0, 0, 0), F, 2, 14)[1],
                             "IMPOSSIBLE")
            t = 10 * unit // 11
            for delta, outcome in [(-4, "IMPOSSIBLE"), (0, "HOLD"), (4, "YES")]:
                for sign in (1, -1):
                    box = (sign * (t + delta), 0, 0, 0)
                    word = 1 if sign > 0 else 0x8001
                    self.assertEqual(verify.vote(box, F, 2, 14),
                                     ((word, 0, 0, 0), outcome))
            # Joint test of all corners against completed-square form.
            rng = random.Random(5190)
            for _ in range(500):
                c = tuple(rng.randrange(-6 * unit, 6 * unit) for _ in range(4))
                r = rng.randrange(1, unit // 4)
                words, verdict = verify.vote(c, F, r, 0)
                k = tuple(bf_value(b) * unit for b in words)
                upper = sum((abs(99 * a - 100 * b) + 99 * r) ** 2
                            for a, b in zip(c, k))
                self.assertEqual(verdict == "YES", upper <= 100 * sum(b * b for b in k))

    def test_true_boxes_decimal_and_boundary_cases(self):
        examples = [
            (random_rows(), None, None),
            (difference(17), "IMPOSSIBLE", "IMPOSSIBLE"),
            (difference(13, 4, 252), "HOLD", "YES"),
            (difference(13, 4, 253), "HOLD", "IMPOSSIBLE")]
        with localcontext() as context:
            context.prec = 160
            for data, narrow, wide in examples:
                keys, *cols = zip(*data)
                oracle = {}
                for q in QUERIES:
                    a = [EXP[q * k] for k in keys]
                    oracle[q] = tuple(sum(x * wt for x, wt in zip(col, a)) *
                                      (1 << 126) / sum(a) for col in cols)
                for w, expected in [(4, narrow), (16, wide)]:
                    boxes = verify.layout(raw(data), packet(data, w), ROM, w)
                    for q, box in boxes.items():
                        c, F, r, mask = box
                        self.assertEqual(mask, 1 if narrow is None else 14)
                        for i, x in enumerate(oracle[q]):
                            self.assertLessEqual(abs(x * (1 << F) - c[i]),
                                                 0 if mask & (1 << i) else r)
                        words, status = verify.vote(*box)
                        if q == 1 and expected:
                            self.assertEqual(status, expected)
                        if status == "YES":
                            err = sum((x - bf_value(b)) ** 2
                                      for x, b in zip(oracle[q], words))
                            self.assertLessEqual(100 * err, sum(x * x for x in oracle[q]))
                        if q == 1 and expected:
                            x = oracle[1][0]
                            self.assertTrue(0 < x < 1)
                            if wide == "YES":
                                self.assertGreater(11 * x, 10)
                            else:
                                self.assertLess(11 * x, 10)

    def test_margin_constants(self):
        for F, p, limit in [(19, 23, Q(1385, 10**8)), (102, 119, Q(1434, 10**33))]:
            eps = Q(2) ** (F - 110)
            allowance = 2 * (3 + eps)
            bounds = [Q(10, 11) * 2**F - allowance, 2**(p - 1) - eps]
            for lower in bounds:
                self.assertGreater(lower, 0)
                self.assertLess(Q(11, 10) * allowance / lower, limit)


if __name__ == "__main__":
    print("Python", sys.version.split()[0], "platform", sys.platform,
          "affinity", sorted(os.sched_getaffinity(0)), "nice", os.nice(0), flush=True)
    unittest.main(verbosity=2)
