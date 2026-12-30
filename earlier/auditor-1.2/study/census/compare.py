"""Compare independent CSV counts with canonical checkpoints. Standard library only."""
from collections import Counter, defaultdict
from csv import DictReader
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import sys

families = "row cancellation words edge completion constant".split()
routes = ["active", "dense"]
fields = ("finite rejected_nonfinite exact_PASS exact_FAIL on_boundary zero_target "
          "bit_model_PASS bit_model_FAIL fp_match_inaccurate accurate_label_changed").split()
identity = ["family", "variant", "route", "start"]
strata = list(product(families, range(4), routes))
width = 1024
shards = 3072


def require(condition, context):
    if not condition:
        raise ValueError(context)


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def read(path):
    raw = path.read_bytes()
    obj = json.loads(raw)
    require(canonical(obj) + b"\n" == raw, path)
    return obj


def digest(obj):
    return sha256(canonical(obj)).hexdigest()


def check_counts(counts, key):
    finite = counts["finite"]
    require(all(type(v) is int and 0 <= v <= width for v in counts.values()), key)
    require(finite + counts["rejected_nonfinite"] == width, key)
    for prefix in ["exact", "bit_model"]:
        require(counts[prefix + "_PASS"] + counts[prefix + "_FAIL"] == finite, key)


def compare(csv_path, folder):
    design = read(folder / "design.json")
    for key, expected in dict(families=families, routes=routes, variants=4, shard_size=width,
                              words=65536, shards=shards, version="arithmetic-differential/1").items():
        require(design[key] == expected, ("design", key))
    experiment = digest(design)
    data = {}
    with csv_path.open(newline="", encoding="ascii") as stream:
        rows = DictReader(stream)
        require(rows.fieldnames == identity + fields, "CSV columns")
        for row in rows:
            key = row["family"], int(row["variant"]), row["route"], int(row["start"])
            require(None not in row and key not in data, key)
            data[key] = {field: int(row[field]) for field in fields}
            check_counts(data[key], key)
    names = [f"shard-{i:04d}.json" for i in range(shards)]
    require(sorted(p.name for p in folder.glob("shard-*.json")) == names, "shard names")
    totals, saved, hashes = defaultdict(Counter), defaultdict(Counter), {}
    for i, name in enumerate(names):
        entry = read(folder / name)
        rec = entry["record"]
        hashes[i] = digest(rec)
        require(entry["experiment"] == experiment and entry["digest"] == hashes[i], name)
        band, stratum = divmod(i, len(strata))
        start = int(format(band, "06b")[::-1], 2) * width
        key = (*strata[stratum], start)
        require(rec["shard"] == i and rec["stop"] == start + width and
                tuple(rec[col] for col in identity) == key, (name, key))
        got = data.pop(key)
        expected = {field: rec["counts"].get(field, 0) for field in fields}
        check_counts(expected, key)
        differences = {f: (got[f], expected[f]) for f in fields if got[f] != expected[f]}
        require(not differences, (name, key, "C++ vs saved", differences))
        totals[key[:3]].update(got)
        saved[key[:3]].update(expected)
    require(not data and len(totals) == len(strata) and totals == saved, "stratum totals")
    overall = {f: sum(c[f] for c in totals.values()) for f in fields}
    attempted = overall["finite"] + overall["rejected_nonfinite"]
    require(attempted == shards * width, attempted)
    return dict(experiment=experiment, shard_root=digest(hashes), attempted=attempted,
                shards_matched=len(names), strata_matched=len(totals),
                fields_per_shard=len(fields), counts=overall,
                csv_sha256=sha256(csv_path.read_bytes()).hexdigest(),
                by_stratum={f"{f}/{t}/{r}": totals[f,t,r] for f,t,r in strata})


if __name__ == "__main__":
    csv_path, folder = map(Path, sys.argv[1:])
    print(json.dumps(compare(csv_path, folder), sort_keys=True, indent=2))
