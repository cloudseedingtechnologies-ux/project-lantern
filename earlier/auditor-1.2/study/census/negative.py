"""Deliberately exchange two counts without changing any stratum total."""
import csv
from pathlib import Path
import runpy
import sys
import tempfile

compare = runpy.run_path("compare.py")["compare"]
with open("counts.csv", newline="", encoding="ascii") as stream:
    rows = list(csv.reader(stream))
a, b = [row for row in rows if row[:3] == ["row", "0", "dense"] and row[3] in ("2048", "3072")]
if (a[-1], b[-1]) != ("0", "2"):
    raise ValueError("unexpected input")
a[-1], b[-1] = b[-1], a[-1]
with tempfile.NamedTemporaryFile(mode="w", dir=".", newline="", encoding="ascii") as trial:
    csv.writer(trial, lineterminator="\n").writerows(rows)
    trial.flush()
    try:
        compare(Path(trial.name), Path(sys.argv[1]))
    except ValueError as e:
        if e.args[0] != ("shard-0769.json", ("row", 0, "dense", 2048),
                         "C++ vs saved", {"accurate_label_changed": (2, 0)}):
            raise
        print("Correctly rejected swapped counts", e)
    else:
        raise AssertionError("accepted swapped counts")
