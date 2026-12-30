"""Synthetic direct row-wise controls for the compact and shelf encodings."""

from fractions import Fraction
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lens_audit"))
from fixture import (BASE_ROM, ROM, QUERIES, big, difference, mutate, old_witness,
                     random_rows, raw, values_for)
from lens_edge import witness as lens_witness
from test_lens import four_marks

LABELS = ("Beam32", "Round32", "Shelf32")


def room(a, n):
    if not n:
        return 0
    return max(w for w in range(1, 43) if 7 + (32 - n) * (a + 1) + n * a * w <= 512)


def ordinary(vals, rounded):
    # Direct rational computation uses no preliminary floor of the magnitude.
    z = [abs(x) * 16 for x in vals]
    peak = max(z, default=0)
    h = 0
    while peak >= 128 * (2**h):
        h += 1
    while True:
        offset = Fraction(1, 2) if rounded and h else 0
        m = [int(v / (2**h) + offset) for v in z]
        if all(v < 128 for v in m):
            break
        h += 1
    return bytes([h] + [v + 128 * (x < 0) for x, v in zip(vals, m)])


def pack(rows, label):
    keys, *cols = zip(*rows)
    mask = sum(1 << i for i, col in enumerate(cols) if all(
        sum(v for v, k in zip(col, keys) if k == key) == 0 for key in set(keys)))
    active = tuple(i for i in range(4) if not (mask & (1 << i)))
    low = {q: values_for(keys, cols, q, False) for q in QUERIES}
    marks = [q for q in QUERIES if Fraction(1, 4) <= max(map(abs, low[q])) < 16]
    if label == "Shelf32":
        slots = []
        for q in QUERIES:
            marked = q in marks
            frac = 330 if marked else 102
            vals = values_for(keys, cols, q, True) if marked else low[q]
            body = b"".join((x * 2**frac // 1).to_bytes(42, "little", signed=True)
                            for x in vals)
            slots.append(bytes([mask, int(marked)]) + body)
        packet = b"".join(b"".join(slots[i:i + 3]).ljust(512, b"\0")
                          for i in range(0, 32, 3))
    else:
        w = room(len(active), len(marks))
        flags = sum(2**QUERIES.index(q) for q in marks)
        packet = bytes([len(marks), w, mask]) + flags.to_bytes(4, "little")
        for q in QUERIES:
            if q not in marks:
                packet += ordinary([low[q][i] for i in active], label == "Round32")
        for q in marks:
            vals = values_for(keys, cols, q, True) if w >= 14 else low[q]
            packet += big([vals[i] for i in active], w)
    return packet.ljust(15872, b"\0")


def endpoint():
    return [(0, 128, -128, 1, -1)] * 2048


def carry():
    return [(0, 127, -127, 63, -63), (0, 128, -128, 63, -63)] * 1024
