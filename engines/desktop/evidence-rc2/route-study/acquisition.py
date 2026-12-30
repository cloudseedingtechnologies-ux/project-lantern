"""Lantern rc2 acquisition sidecar v1. Offline interoperability rehearsal only.

python3 -IBS acquisition.py /path/to/Lantern-rc2-resume.1 NEW_DIRECTORY
No imported evaluator, producer code, candidate, or self-issued provenance credit.
"""
from collections import Counter
from dataclasses import dataclass, replace
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile
import csv
import json
import os
import struct
import sys
import zlib

ROUTES = ("WIRE", "PUBLIC_STORE")
SETTINGS = tuple((fmt, fb) for fmt in ("FP64", "FP32", "BF16") for fb in (True, False))
WIDTH = {"FP64": 8, "FP32": 4, "BF16": 2}
SUITE = "411-A1-64x132-4-128-1-1/10"
H = lambda b: sha256(b).hexdigest()
PACK = lambda n: struct.pack("<I", n)
PINS = {
    "pinned-intake/SHA256SUMS": "1d61fd94fb3fc402eda0211d86bd8b33b6cbc605b0a734dfea727867e300c7d7",
    "inputs/Lantern-Evidence-Auditor-v1.3.0-rc1.zip": "bbfe4b110d8dafa657c6ab46c45e5fc9b75b53693a0380f530ba796f8fbde279",
    "inputs/LanternInputs-20261227T193738Z-21105ae574e3ef96.zip": "1d9129571c160baef30e689b7ea9944ced40ca363664f4cc1650e2de78fdea0a",
    "raw-evidence/raw-results.jsonl": "825dd6f74f15dd2efeb09f78e2e4ab42e82c5664c2ad23a91e7ad01f173e471b",
    "original-scores/results.jsonl": "62bce52bbd839be201373f638669c7b785dc5df1d363b72f7ffabff48098dd4d",
}
STREAM = "28d5fe342103d3d2841617ff0396c8736a5c300c6229b290c7df155b71b51167"
RAW = "8180489322b4b53bf5d5e9bf06b88b9e4fc9c371c9ab6d0bc4e6b3339cd72a66"
RECEIVER = "237425693992cf62c2f406dcdbd5ed9274adc679cab1b99ec31da0e85c2e1b47"
REPLAY = "synthetic-archive-replay"
BUNDLE = {"name": "synthetic-control", **{
    k: H(b"sample-" + k.encode()) for k in ("source", "adapter", "build", "policy")}}
SCOPE = "lantern/rc2/acquisition/1/"
PASS, FAIL, HOLD = "PASS", "FAIL", "HOLD"


def require(x, reason):
    if not x:
        raise ValueError(reason)


def canon(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def commitment(domain, obj):
    return H(domain.encode("ascii") + b"\n" + canon(obj) + b"\n")


def frozen(tag, obj):
    return commitment("lantern/rc2/" + tag, obj)


def unhex(s, width):
    require(type(s) is str and len(s) == 2 * width, "word width")
    raw = bytes.fromhex(s)
    require(raw.hex() == s, "canonical hex")
    return raw


def widen_bf16(data):
    return b"".join(b"\0\0" + data[j:j+2] for j in range(0, len(data), 2))


def widen_final(raw, fmt):
    require(len(raw) == WIDTH[fmt] * 64, "64 final words")
    if fmt == "FP64":
        return raw
    if fmt == "BF16":
        raw = widen_bf16(raw)
    # Every finite binary32 word widens exactly. This retains both zero signs.
    return struct.pack("<64d", *struct.unpack("<64f", raw))


def extra(block, pos, count):
    result = {}
    for j in range(count):
        index, delta = struct.unpack_from("<HB", block, pos + 3*j)
        require(index < 8192 and index not in result and 0 < delta < 16, "exception table")
        result[index] = delta
    return result


def native(parts):
    """Decode the pinned archived rc1-native packet family, including value planes."""
    hot, header, keys, *planes = parts
    require(len(hot) == 1024 and len(header) == 832, "header length")
    require(zlib.crc32(header[:828]) == int.from_bytes(header[828:], "little"), "header CRC")
    for j, part in enumerate(parts[2:]):
        require(zlib.crc32(part) == struct.unpack_from("<I", header, 2+4*j)[0], "payload CRC")
    if len(keys) != 16384:
        require(len(keys) == 12352 and keys[0] < 255 and keys[1] <= 20, "compressed keys")
        delta = extra(keys, 2, keys[1])
        words = []
        for j, b in enumerate(keys[64:8256]):
            low = (keys[8256+j//2] >> (4*(j % 2))) & 15
            e = keys[0] - 16*delta.get(j, 0) - low
            require(0 <= e < 255, "key exponent")
            words.append(((b & 128) << 8) | (e << 7) | (b & 127))
        keys = struct.pack("<8192H", *words)
    count = header[1]
    require(header[0] < 255 and (count <= 8 or count == 255), "compressed values")
    require(list(map(len, planes)) == [4096, 2048, 2048, 4096, 4096 if count == 255 else 0],
            "value plane widths")
    payload = b"".join(planes)
    codes = [0] * 8192
    for offset, byte in enumerate(payload):
        if byte:
            pos = 8*(offset % 1024)
            bit = 1 << (15 - offset//1024)
            while byte:
                m = byte.bit_length()
                codes[pos + 8 - m] |= bit
                byte ^= 1 << (m-1)
    if count != 255:
        for j, v in extra(header, 786, count).items():
            codes[j] |= v
    for j, word in enumerate(codes):
        gap = ((word >> 12) & 7) | ((word >> 8) & 8) | ((word & 15) << 4)
        e = header[0] - gap
        require(0 <= e < 255, "value exponent")
        codes[j] = (word & 32768) | (e << 7) | ((word >> 4) & 127)
    return hot[:512] + keys + hot[512:] + struct.pack("<8192H", *codes)


def physical(i, stored, query, parts, codec):
    require(type(i) is int and 0 <= i < 618 and len(stored) == 33920, "fixture")
    require(query == widen_bf16(stored[:128]), "query words")
    require(len(parts) == 8 and all(type(p) is bytes and len(p) <= 65536 for p in parts),
            "eight packets")
    if codec == "rc1-native":
        payload = native(parts)
    else:
        require(codec in ("kv8", "row8"), "codec")
        payload = b"".join(parts)
        require(len(payload) == 33792, "raw KV width")
        if codec == "row8":
            payload = b"".join(payload[j:j+128] for start in (0, 128)
                                for j in range(start, len(payload), 256))
    require(payload == stored[128:], "KV words")
    return dict(index=i, stored=H(stored), query=H(query), codec=codec,
                packets=[[j, len(p), H(p)] for j, p in enumerate(parts)],
                wire=H(b"".join(PACK(len(p)) + p for p in parts)))


def transformed(stored, codec):
    body = stored[128:]
    if codec == "row8":
        body = b"".join(body[j:j+128] + body[16896+j:16896+j+128]
                        for j in range(0, 16896, 128))
    return tuple(body[p:p+4224] for p in range(0, 33792, 4224))


def request(frame, setting):
    fmt, fb = setting
    return dict(v=2, suite=SUITE, **frame, format=fmt, fallback=fb, candidate=BUNDLE)


@dataclass(frozen=True)
class Reading:
    fmt: str
    fallback: bool
    answer: dict
    row_hash: str


def archived_answer(i, frame, setting, line, score, replay):
    """Only logged values. The re-encoded final is verified against every widened bit."""
    fmt, fb = setting
    fields = line.decode("ascii").split()
    require(len(fields) == 21 and fields[:4] == ["R", str(i), str(list(WIDTH).index(fmt)), str(int(fb))],
            "raw row")
    require(fields[4] in ("0", "1"), "returned flag")
    delivered = fields[4] == "1"
    key = [i, frame["stored"], fmt, fb]
    require(canon(key) == canon(replay["key"]) == canon([score[k] for k in
            ("index", "stored", "format", "fallback")]), "indexed setting")
    require(score["raw"] == H(line) == replay["capture_row_sha256"], "archived raw hash")
    require(frame["query"] == replay["query_sha256"] and frame["wire"] == replay["wire_sha256"],
            "query or frame binding")
    require(delivered is replay["delivered"] and (score["outcome"] != "R") == delivered,
            "delivery mismatch")
    require(fields[17] == replay["bound_f64le"], "charges")
    unhex(fields[17], 48)
    budget = {name: fields[17][16*j:16*(j+1)] for j, name in enumerate(
        ("repr", "weight", "progress", "arith", "output", "pre"))}
    nominal = replay["nominal_f64le"]
    final = replay["exact_requested_reencoding"]
    if delivered:
        require(nominal == fields[19] and replay["observed_final_f64le"] == fields[20], "64 nominal/final")
        unhex(nominal, 512)
        require(widen_final(unhex(final, 64*WIDTH[fmt]), fmt) == unhex(fields[20], 512),
                "lossless requested word re-encoding")
    else:
        require(fields[19:] == ["-", "-"] and nominal is final is replay["observed_final_f64le"] is None,
                "refusal carries no output")
    # round, weights and progressive remain absent from the simulated sidecar.
    answer = dict(status="RETURNED" if delivered else "REFUSED", route=score["route"],
                  nominal=nominal, final=final, round=None, budget=budget, weights=None, progressive=None)
    return Reading(fmt, fb, answer, H(line))


@dataclass(frozen=True)
class Context:
    acquisition: str
    origin: str
    reference_wire: str
    frame: dict

    def header(self):
        return dict(v=1, acquisition=self.acquisition, origin=self.origin,
                    reference_wire=self.reference_wire, physical=self.frame, candidate=BUNDLE)


def associate(context, reading):
    """Existing frozen k/body remain unchanged. New outer keys bind acquisition and origin."""
    f = reading.fmt
    fb = reading.fallback
    a = reading.answer
    require(f in WIDTH and type(fb) is bool, "typed setting")
    if a["status"] == "REFUSED":
        require(a["route"] == "refused" and a["nominal"] is a["final"] is a["round"] is None,
                "refusal payload")
    else:
        require(a["status"] == "RETURNED" and a["route"] in ("fast", "tier1b") and
                (a["route"] != "tier1b" or fb), "engine path")
        unhex(a["nominal"], 512)
        unhex(a["final"], WIDTH[f]*64)
    unhex(reading.row_hash, 32)
    k = frozen("request", request(context.frame, (f, fb)))
    body = frozen("answer", dict(k=k, answer=a))
    slot = commitment(SCOPE + "slot", dict(acquisition=context.acquisition, k=k))
    fields = dict(slot=slot, body=body, origin=context.origin, raw_row_sha256=reading.row_hash)
    return dict(format=f, fallback=fb, k=k, engine_path=a["route"], **fields,
                observation=commitment(SCOPE + "observed", fields))


def mock_proof(i, readings):
    """One synthetic byte object. Each route still needs its own six-call association."""
    return canon(dict(kind="synthetic-control", index=i, raw=[r.row_hash for r in readings])) + b"\n"


def anchor(context, readings, proof):
    members = [associate(context, reading) for reading in readings]
    require([(m["format"], m["fallback"]) for m in members] == list(SETTINGS), "six settings")
    obj = dict(header=context.header(), members=members, proof_sha256=H(proof))
    return canon(obj) + b"\n", commitment(SCOPE + "association", obj)


def state(*values):
    return FAIL if FAIL in values else HOLD if HOLD in values else PASS


def check(expected_route, expected_index, context, readings, proof, sidecar, pin):
    """Verify synthetic associations against a separately supplied test lock.

    A real adapter would independently establish observation anchors and check native proof
    semantics. This function never issues native credit. Missing observations stay absent.
    """
    faults = []
    gaps = []
    if (expected_route not in ROUTES or expected_route != context.acquisition or
            type(context.frame["index"]) is not int or expected_index != context.frame["index"]):
        faults.append("scope")
    if context.origin != REPLAY:
        faults.append("origin")
    by_setting = {}
    for obs in readings:
        try:
            item = associate(context, obs)
        except ValueError:
            faults.append("malformed observation")
            continue
        s = obs.fmt, obs.fallback
        if s in by_setting:
            faults.append("duplicate observation")
        by_setting[s] = item
    if len(by_setting) != 6:
        gaps.append("missing observation")
    if sidecar is None or pin is None:
        gaps.append("missing independent association")
    else:
        try:
            lock = json.loads(sidecar)
            require(canon(lock)+b"\n" == sidecar and commitment(SCOPE+"association", lock) == pin,
                    "association bytes")
            require(set(lock) == {"header", "proof_sha256", "members"}, "association schema")
            scope = lock["header"]
            require(canon(scope) == canon(context.header()), "acquisition, origin or frame")
            require(len(lock["members"]) == 6, "coverage")
            for setting, claimed in zip(SETTINGS, lock["members"], strict=True):
                require(canon([claimed["format"], claimed["fallback"]]) == canon(list(setting)),
                        "setting coverage")
                if setting in by_setting and canon(claimed) != canon(by_setting[setting]):
                    faults.append("observation binding")
            if proof is not None and (not proof or lock["proof_sha256"] != H(proof)):
                faults.append("proof bytes")
        except (ValueError, KeyError, TypeError):
            faults.append("invalid association")
    if proof is None:
        gaps.append("missing proof")
    return dict(state=state(FAIL if faults else PASS, HOLD if gaps else PASS),
                gaps=gaps, faults=faults, seen=len(by_setting), native_credit=HOLD)


def coverage(observed, expected_route):
    """Rows supplied in arbitrary order. Count indices and proof associations separately."""
    seen = set()
    rows = bound = 0
    verdict = PASS
    for route, i, summary in observed:
        if route != expected_route or type(i) is not int or not 0 <= i < 618 or i in seen:
            verdict = FAIL
            continue
        seen.add(i)
        verdict = state(verdict, summary["state"])
        rows += summary["seen"]
        bound += summary["state"] == PASS
    if len(seen) != 618 or rows != 3708:
        verdict = state(verdict, HOLD)
    return dict(association_only=verdict, indices_seen=len(seen), calls_seen=rows,
                six_call_fixture_associations=bound, actual_native_proofs_validated=0,
                actual_candidate_observations=0, candidate_qualification=HOLD)


def fixtures(old):
    blobs = {}
    for name, digest in PINS.items():
        b = (old / name).read_bytes()
        require(H(b) == digest, "pin " + name)
        blobs[name] = b
    intake = {}
    for line in blobs["pinned-intake/SHA256SUMS"].decode("ascii").splitlines():
        h, name = line.split("  ", 1)
        b = (old / "pinned-intake" / name).read_bytes()
        require(H(b) == h, "frozen file " + name)
        intake[name] = b
    require(H(intake["receiver.cjs"]) == RECEIVER, "frozen receiver")
    frames = list(map(json.loads, intake["FRAME-IDENTITIES.jsonl"].splitlines()))
    requests = list(csv.DictReader(intake["REQUESTS.csv"].decode("ascii").splitlines()))
    records = list(map(json.loads, blobs["raw-evidence/raw-results.jsonl"].splitlines()))
    baseline = [json.loads(l)["archived407"] for l in blobs["original-scores/results.jsonl"].splitlines()]
    require(len(frames) == 618 and len(records) == len(requests) == len(baseline) == 3708, "schedule")
    sample = json.loads(intake["examples.json"])
    require(sample["bundle"] == BUNDLE, "sample identity")
    with ZipFile(BytesIO(next(b for k, b in blobs.items() if k.startswith("inputs/LanternInputs")))) as z:
        stream = z.read("payload/inputs.dat")
    require(H(stream) == STREAM and len(stream) == 4 + 618*33920 and stream[:4] == PACK(618),
            "original input stream")
    with ZipFile(BytesIO(next(b for k, b in blobs.items() if k.endswith("rc1.zip")))) as z:
        name = "Lantern-Evidence-Auditor-v1.3.0-rc1/evidence/raw.txt"
        with z.open(name) as f:
            digest = sha256()
            while chunk := f.read(1 << 20):
                digest.update(chunk)
            require(digest.hexdigest() == RAW, "raw capture")
        with z.open(name) as f:
            for i, reference in enumerate(frames):
                raw = [next(f) for _ in range(19)]
                stored = stream[4+i*33920:4+(i+1)*33920]
                tag, idx, q, kv = raw[0].decode("ascii").split()
                require([tag, idx] == ["I", str(i)] and stored == unhex(kv, 33920), "stored input")
                query = unhex(q, 256)
                parts = []
                for j, line in enumerate(raw[1:9]):
                    t, ix, part, n, data = line.decode("ascii").split()
                    require([t, ix, part] == ["P", str(i), str(j)], "packet order")
                    parts.append(unhex("" if data == "-" else data, int(n)))
                native_frame = physical(i, stored, query, parts, "rc1-native")
                require(canon(reference) == canon(dict(
                    index=i, packets=native_frame["packets"], stored_sha256=H(stored),
                    query_sha256=H(query), wire_sha256=native_frame["wire"])), "packet and frame pins")
                readings = []
                for j, (fmt, fb) in enumerate(SETTINGS):
                    offset = 6*i + j
                    require(requests[offset] == dict(index=str(i), stored_sha256=H(stored),
                            format=fmt, fallback=str(int(fb)), query_sha256=H(query),
                            reference_wire_sha256=native_frame["wire"]), "schedule row")
                    readings.append(archived_answer(i, native_frame, (fmt, fb), raw[9+j],
                                                  baseline[offset], records[offset]))
                if i == 28:
                    # Cross-language check against the original JS synthetic example.
                    frame = physical(i, stored, query, transformed(stored, "kv8"), "kv8")
                    for r in sample["observations"]:
                        key = frozen("request", request(frame, ("FP64", r["req"]["fallback"])))
                        require((key, frozen("answer", dict(k=key, answer=r["answer"]))) ==
                                (r["k"], r["body"]), "cross-language frozen example")
                yield i, native_frame, stored, query, tuple(parts), tuple(readings)
            require(not f.read(1), "raw end")


def exercise(examples, groups):
    tests = {}

    def test(name, got, expected):
        require(name not in tests and got == expected, name + " expected " + str(expected) + " got " + str(got))
        tests[name] = expected

    def rejects(name, operation, reason):
        try:
            operation()
        except ValueError as e:
            test(name, str(e), reason)
        else:
            raise ValueError("accepted " + name)

    def flip(b, pos):
        return b[:pos] + bytes([b[pos] ^ 0x80]) + b[pos+1:]

    for route in ROUTES:
        i = 0
        ctx, rows, proof, sidecar, pin, stored, query, parts = examples[route, i]
        other = ROUTES[1-ROUTES.index(route)]
        opposite = examples[other, i]

        def trial(name, expected=FAIL, c=ctx, r=rows, p=proof, side=sidecar, lock=pin):
            result = check(route, i, c, r, p, side, lock)
            require(result["native_credit"] == HOLD, "synthetic credit")
            test(route + " " + name, result["state"], expected)

        def changed(j, **kw):
            return (*rows[:j], replace(rows[j], answer={**rows[j].answer, **kw}), *rows[j+1:])

        trial("arbitrary call ordering", PASS, r=rows[::-1])
        trial("crossed acquisition label", c=opposite[0])
        trial("crossed proof association", side=opposite[3], lock=opposite[4])
        trial("crossed proof receipt with original pin", side=opposite[3])
        trial("identical replay presented as original", c=replace(ctx, origin="original-observation"))
        trial("missing independent pin", HOLD, lock=None)
        trial("missing association", HOLD, side=None)
        trial("missing proof", HOLD, p=None)
        trial("altered proof", p=proof+b" ")
        trial("missing request", HOLD, r=rows[1:])
        trial("duplicate request with missing proof", r=(rows[0], *rows[:-1]), p=None)
        trial("duplicate fallback replacing other switch",
              r=(rows[0], replace(rows[1], fallback=True), *rows[2:]))
        trial("numeric in place of boolean", r=(replace(rows[0], fallback=1), *rows[1:]))
        trial("equal returns with permuted raw observations",
              r=(replace(rows[0], row_hash=rows[1].row_hash), *rows[1:]))
        trial("changed path, fallback ON", r=changed(0, route="tier1b"))
        trial("fallback-only path while OFF", r=changed(1, route="tier1b"))
        trial("acquisition in engine field", r=changed(0, route=route))
        trial("truncated nominal", r=changed(0, nominal=rows[0].answer["nominal"][:-16]))
        trial("numeric last coordinate, no proof", p=None,
              r=changed(0, final=rows[0].answer["final"][:-16] + "000000000000f03f"))
        trial("unlogged shrink", r=changed(0, round=dict(kind="exact", factor="1/2", pre=None)))
        trial("budget changed", r=changed(0, budget=dict(rows[0].answer["budget"], output="000000000000f03f")))
        for j in (0, 2, 4):
            for field in ("nominal", "final"):
                width = 8 if field == "nominal" else WIDTH[rows[j].fmt]
                b = bytes.fromhex(rows[j].answer[field])
                require(b[-width:] == bytes(width), "origin zero")
                new = flip(b, len(b)-1)
                if field == "final":
                    require(widen_final(new, rows[j].fmt)[-8:] == b"\0"*7 + b"\x80", "negative zero")
                trial("signed zero " + rows[j].fmt + " " + field, r=changed(j, **{field: new.hex()}))
        # Demonstrate detection of internally consistent resealing under a retained test pin.
        revised = changed(0, route="tier1b")
        revised_side, _ = anchor(ctx, revised, proof)
        trial("new self-consistent receipt under old pin", r=revised, side=revised_side)
        trial("unanchored self-consistent receipt", HOLD, r=revised, side=revised_side, lock=None)
        trial("noncanonical receipt", side=sidecar+b"\n")
        obj = json.loads(sidecar)
        obj["members"].pop()
        trial("incomplete association even with matching digest", side=canon(obj)+b"\n",
              lock=commitment(SCOPE + "association", obj))
        # The same raw proof may apply to both routes only via their separate locks.
        require(opposite[2] == proof and opposite[4] != pin, "explicit dual-route coverage")
        trial("identical proof raw bytes, independent applicability", PASS, p=opposite[2])
        eighth, later = examples[route, 8], examples[route, 24]
        require(eighth[5] == later[5] and eighth[6] == later[6] and eighth[7] == later[7], "same tensor")
        test(route + " wrong index with byte-identical tensors",
             check(route, 8, eighth[0], later[1], *eighth[2:5])["state"], FAIL)
        test(route + " refuse with invented delivery", check(route, 8, eighth[0], (eighth[1][0],
             replace(eighth[1][1], answer=dict(eighth[1][1].answer, final="00"*512)), *eighth[1][2:]),
             *eighth[2:5])["state"], FAIL)
        many = groups[route]
        for label, records, verdict in (
            ("complete reverse order", many[::-1], PASS),
            ("one missing fixture", many[:-1], HOLD),
            ("duplicate replacing missing fixture", [*many[:-1], many[0]], FAIL),
            ("cross-route fixture", [*many[:-1], groups[other][-1]], FAIL),
        ):
            test(route + " " + label, coverage(records, route)["association_only"], verdict)

    # All historical inputs/returns are positive zeros where exactly zero.
    # A synthetic negative sign is valid when the expected words also contain it.
    ctx, rows, proof, sidecar, pin, stored, q, parts = examples[ROUTES[0], 0]
    require(q[252:] == bytes(4) and stored[-2:] == bytes(2), "zero controls")
    qminus = flip(q, 255)
    rejects("changed query zero sign", lambda: physical(0, stored, qminus, parts, "rc1-native"),
            "query words")
    rejects("native packet swap", lambda: physical(0, stored, q, (*parts[:4], parts[5], parts[4],
            *parts[6:]), "rc1-native"), "payload CRC")
    rejects("native packet bit", lambda: physical(0, stored, q, (*parts[:-1], flip(parts[-1], 9)),
            "rc1-native"), "payload CRC")
    rejects("missing packet", lambda: physical(0, stored, q, parts[:-1], "rc1-native"), "eight packets")
    for codec in ("kv8", "row8"):
        packets = transformed(stored, codec)
        minus = flip(flip(stored, 127), len(stored)-1)
        test(codec + " exact signed query and value",
             physical(0, minus, qminus, transformed(minus, codec), codec)["stored"], H(minus))
        rejects(codec + " stored sign flip", lambda: physical(0, stored, q, transformed(minus, codec),
                codec), "KV words")
        # Same concatenated tensor, different boundaries. A raw KV hash would miss this.
        reframe = (packets[0][:-2], packets[0][-2:]+packets[1], *packets[2:])
        original = replace(ctx, frame=physical(0, stored, q, packets, codec))
        moved = replace(ctx, frame=physical(0, stored, q, reframe, codec))
        require(original.frame["stored"] == moved.frame["stored"] and
                original.frame["wire"] != moved.frame["wire"], "reframe")
        test(codec + " changed boundaries, same words", check(ROUTES[0], 0, moved, rows, proof,
             *anchor(original, rows, proof))["state"], FAIL)
    return tests


def save(p, b):
    with p.open("xb") as f:
        f.write(b)
        f.flush()
        os.fsync(f.fileno())
    require(p.read_bytes() == b, "readback")


def main(old, out):
    os.umask(0o077)
    out.mkdir(mode=0o700)
    labels = (*ROUTES, "PUBLIC_STORE_TRANSFORMED")
    seen = {k: [] for k in labels}
    digests = {k: sha256() for k in labels}
    words = Counter()
    paths = Counter()
    examples = {}
    records = []
    plain, scoped, alternate = set(), set(), set()
    tensors, settings = set(), set()
    for i, frame, stored, q, parts, rows in fixtures(old):
        tensors.add(frame["stored"])
        words["negative_zero_inputs"] += sum(w == 32768 for (w,) in struct.iter_unpack("<H", stored))
        for r in rows:
            settings.add((frame["stored"], r.fmt, r.fallback))
            paths[r.answer["route"] + ("/ON" if r.fallback else "/OFF")] += 1
            if r.answer["status"] == "RETURNED":
                words["delivered"] += 1
                y = bytes.fromhex(r.answer["nominal"])
                z = widen_final(bytes.fromhex(r.answer["final"]), r.fmt)
                words["negative_zero_outputs"] += sum(w == 1 << 63 for (w,) in struct.iter_unpack("<Q", y+z))
                words["nominal_final_differ"] += y != z
            else:
                words["refused"] += 1
        proof = mock_proof(i, rows)
        codec = "kv8" if i % 2 == 0 else "row8"
        alt = physical(i, stored, q, transformed(stored, codec), codec)
        require(alt["stored"] == frame["stored"] and alt["wire"] != frame["wire"], "alternate framing")
        pairs = {}
        for label in labels:
            route = ROUTES[1] if label == labels[2] else label
            ctx = Context(route, REPLAY, frame["wire"], alt if label == labels[2] else frame)
            sidecar, pin = anchor(ctx, rows, proof)
            result = check(route, i, ctx, rows[::-1], proof, sidecar, pin)
            require(result["state"] == PASS and result["native_credit"] == HOLD, "simulated sidecar")
            seen[label].append((route, i, result))
            digests[label].update(bytes.fromhex(pin))
            payload = json.loads(sidecar)
            pairs[label] = payload["members"]
            if i == 28:
                records.append(dict(simulation=label, association=payload, test_pin=pin,
                                    synthetic_proof_ascii=proof.decode("ascii")))
            if i in (0, 8, 24) and label in ROUTES:
                examples[route, i] = (ctx, rows, proof, sidecar, pin, stored, q, parts)
        for left, right, change in zip(*pairs.values(), strict=True):
            require(left["k"] == right["k"] and left["body"] == right["body"], "inner equality")
            require(left["observation"] != right["observation"], "distinct observation")
            require(left["k"] != change["k"] and left["raw_row_sha256"] == change["raw_row_sha256"],
                    "transformed acquisition")
            plain.add(left["k"])
            scoped.update([left["slot"], right["slot"]])
            alternate.add(change["slot"])
    require((len(plain), len(scoped), len(alternate), len(tensors), len(settings)) ==
            (3708, 7416, 3708, 570, 3420) and scoped.isdisjoint(alternate), "identity counts")
    require(words == Counter(delivered=2700, refused=1008, nominal_final_differ=96), "word counts")
    tests = exercise(examples, seen)
    statistics = {k: dict(**coverage(v, v[0][0]), sequence_sha256=digests[k].hexdigest())
                  for k, v in seen.items()}
    report = {
        "scope": "Archived 407 data in synthetic envelopes only. No candidate observations or native credit.",
        "receiver_sha256": RECEIVER, "input_stream_sha256": STREAM, "raw_sha256": RAW,
        "reference_input_files": PINS,
        "per_route": dict(indices=618, settings_per_index=6, route_identities=3708,
                          distinct_tensors=len(tensors), distinct_settings=len(settings),
                          queries=618, native_packets=4944, words_per_vector=64, words=words,
                          archived_engine_paths=paths),
        "same_bytes_two_acquisitions": dict(identical_frozen_k_and_body_pairs=len(plain),
                                            distinct_scoped_slots=len(scoped), ambiguous_scoped_slots=0),
        "alternative_public_store_simulation": dict(kv8=309, row8=309, distinct_slots=len(alternate),
                                                   additional_observations=0),
        "simulations": statistics, "controls": tests, "control_count": len(tests),
        "frozen_example_pairs_checked": 2, "external_observer_custody": "UNRESOLVED",
        "candidate_qualification": HOLD, "numerical_adjudication": "OUT_OF_SCOPE",
    }
    save(out / "scope-report.json", (json.dumps(report, sort_keys=True, indent=2)+"\n").encode("ascii"))
    save(out / "example-28.jsonl", b"".join(canon(r)+b"\n" for r in records))
    print(f'{len(tests)} controls passed. {len(plain)} inner key pairs. {len(scoped)} scoped slots.')
    print("Associations only. Native candidate evidence HOLD.")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))

