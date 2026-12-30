"""Print deterministic packet pins. Compare stdout with PINS.json."""

from collections import Counter
from hashlib import sha256
import json

import beam_ref
from controls import (ROM, LABELS, carry, difference, endpoint, four_marks,
                      lens_witness, old_witness, pack, random_rows, raw)


def cases():
    yield "endpoint", endpoint()
    yield "carry", carry()
    yield "signed_zero", difference(17)
    yield "four_marks", four_marks()
    yield "all_masked", [(2, 1, 3, 5, 7), (2, -1, -3, -5, -7)] * 1024
    yield "seeded", random_rows()
    for case in [0, 1]:
        yield f"fixed_pair_{case}", old_witness(case)
        yield f"lens_pair_{case}", lens_witness(case)


def pins():
    beam_ref.verify_rom(ROM)
    checks = {"rom_sha256": sha256(ROM).hexdigest(), "cases": {}}
    for name, rows in cases():
        source = raw(rows)
        pin = {"raw_sha256": sha256(source).hexdigest()}
        for label in LABELS:
            packet = pack(rows, label)
            boxes = beam_ref.layout(source, packet, ROM, label)
            results = {q: beam_ref.vote(*box) for q, box in boxes.items()}
            words, status = results[1]
            pin[label] = {
                "packet_sha256": sha256(packet).hexdigest(),
                "q1_status": status,
                "q1_words": [f"{w:04x}" for w in words],
                "verdicts": dict(Counter(result[1] for result in results.values())),
            }
        checks["cases"][name] = pin
    return checks


if __name__ == "__main__":
    print(json.dumps(pins(), sort_keys=True, indent=2))
