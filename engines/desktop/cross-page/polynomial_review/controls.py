"""Public synthetic fixtures, corruption tests and differential checks.

Only this test driver imports the study implementation to create candidate
records and query traces. The verifier itself imports no study code.
"""
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
from random import Random
from runpy import run_path
from statistics import median
from struct import Struct
import sys
import time

HERE = Path(__file__).resolve().parent
HOME = HERE.parent
REF = run_path(str(HERE / "verify.py"))
VERIFY = REF["verify"]
TAGS = REF["TAGS"]
OTHER = run_path(str(HOME / "pairing_review" / "dual.py"))["cost"]
sys.path.insert(0, str(HOME / "study"))
import device
import pairing
import truth

ROW = Struct("<5h")
counts = Counter()


def need(label, ok, info=None):
    if not ok:
        raise RuntimeError((label, info))
    counts[label] += 1


def reject(label, *args):
    try:
        VERIFY(*args)
    except ValueError:
        counts[label] += 1
        return
    raise RuntimeError(("unexpected acceptance", label, args[1]))


def change(source, pos):
    return source[:pos] + bytes([source[pos] ^ 1]) + source[pos+1:]


def exact_store(n, u, cancel):
    # n occupied keys and u keys with nonzero vectors. The three stencils
    # each have zero total and zero first moment on consecutive integer keys.
    vals = []
    if cancel:
        while u-len(vals) > 5:
            vals.extend((1,-2,1))
        vals.extend({0:(), 3:(1,-2,1), 4:(1,-1,-1,1), 5:(1,1,-4,1,1)}[u-len(vals)])
    else:
        vals = [8 if i % 2 == 0 else -7 for i in range(u)]
    rows = []
    for i in range(n):
        key = i-(n//2)
        if i < u:
            x = vals[i]
            rows.append(ROW.pack(key, x, -3*x, 2*x if cancel else abs(x), 0))
        else:
            for sign in (-1,1):
                rows.append(ROW.pack(key, 12*sign, 7*sign, -128*sign, 0))
    return b"".join(rows + [ROW.pack(0,0,0,0,0)]*(2048-len(rows)))


def fixtures():
    for n,u,strong,mode in ((1,0,False,0), (257,0,False,0), (1,1,False,1), (8,8,False,1),
                            (9,4,False,3), (9,5,False,2), (13,13,False,2), (14,14,False,2),
                            (14,3,True,1), (35,35,True,1), (36,33,True,3), (36,34,True,2),
                            (36,36,True,2), (257,33,True,3), (257,4,False,3), (257,5,False,2)):
        yield f"n{n}_u{u}_cancel{int(strong)}", exact_store(n,u,strong), mode
    yield "negative_limit", ROW.pack(-128,-128,128,-128,128)*2048, 1
    yield "positive_limit", ROW.pack(128,128,-128,128,-128)*2048, 1
    rng = Random(39214)
    for i in range(12):
        raw = b"".join(ROW.pack(j%257-128, *(rng.randrange(-128,129) for _ in range(4)))
                       for j in range(2048))
        yield f"dense_{i}", raw, 2


def paths():
    rng = Random(7391)
    def compare(s,a,b):
        expected = OTHER(s,a,b)
        dual = REF["_transport"](s,a,b)
        primary,route = pairing.path(s,a,b,True)
        need("path_match_n"+("257" if len(s)==257 else "small"),
             expected == dual == primary == pairing.value(s,a,b,route), (s,a,b))
    for _ in range(3000):
        n = rng.randrange(1,30)
        s = [rng.randrange(-30,31) for _ in range(n)]
        a = [rng.randrange(20) for _ in s]
        b = [rng.randrange(10) for _ in s[1:]]
        compare(s,a,b)
    for d in (9,13):
        _,a,b,_ = REF["_poly"](d)
        for _ in range(6):
            compare([rng.randrange(-32768,32769) for _ in a],a,b)


def malformed(raw, tree, table):
    for bad in (raw[:-1], bytearray(raw), ROW.pack(-129,0,0,0,0)+raw[10:],
                raw[:-10]+ROW.pack(0,128,128,128,129)):
        reject("malformed_raw", bad, "Mix", tree, table)
    for bad in ("MixX","U",None,1):
        reject("malformed_tag", raw, bad, tree, table)
    for bad in (tree[:-1], tree+b"\0", bytearray(tree)):
        reject("malformed_tree", raw, "Mix", bad, table)
    for bad in (table[:-1], table+b"\0", bytearray(table)):
        reject("malformed_table", raw, "Mix", tree, bad)


def test_rom(raw, tag, tree, buf):
    d = 13 if tag.startswith("Mix") else (0 if tag=="Tab32" else int(tag[1:]))
    used = len(REF["_poly"](d)[0]) if d else 5676
    end = 30000 if tag.startswith("Mix") else 69649
    offsets = {0, 44, 5675, 5676, used-1, used, end-1}
    if d:
        offsets.update((5677,6189,6190,6701,6702,6746,used-44))
    for pos in sorted(offsets):
        reject("ROM_corruption", raw, tag, tree, change(buf,pos))
    if tag.startswith("Mix"):
        for pos in (30000,69648):
            need("excluded_ROM_region", VERIFY(raw,tag,tree,change(buf,pos)))


def tree_checks(raw, tag, tree, buf):
    offsets = {0,1,2,16,17,20,21,36,37,77,215,366,489,509,510,511,2048,15871}
    if tag.startswith("Mix"):
        for pos in (512,1024,1536,2047):
            need("excluded_tree_region", VERIFY(raw,tag,change(tree,pos),buf))
    else:
        offsets.update((512,516,1024,4096,4109,8191,8192))
        if tag == "Tab32":
            offsets.update((234,235,249,250,255,256,8190))
    for pos in sorted(offsets):
        reject("record_corruption", raw,tag,change(tree,pos),buf)
    changed = ROW.pack(*((0,0,0,0,1) if raw[:10] != ROW.pack(0,0,0,0,1) else (0,0,0,0,2))) + raw[10:]
    reject("altered_valid_raw", changed,tag,tree,buf)


def tiny():
    from math import comb
    # First column is a translated order-13 exponential difference.
    rows = []
    for i in range(14):
        c = comb(13,i)
        for start in range(0,c,128):
            rows.append(ROW.pack(i-6, (-1)**(13-i)*min(128,c-start),0,0,0))
    return b"".join(rows+[ROW.pack(0,0,0,0,0)]*(2048-len(rows)))


def query_checks(raw, tag, tables, tree, label):
    for q in (-16,-1,1,16):
        ref = truth.reference(raw,q)
        event = device.read(tag,tables,q,7,tree)
        if event["words"]:
            need("valid_delivery", ref.check(event["words"])[0] == "PASS", (tag,q,label))
        if event["outcome"] == "IMPOSSIBLE":
            need("valid_impossible", ref.feasibility == "IMPOSSIBLE", (tag,q,label))
        if label == "tiny" and abs(q)==1:
            need("tiny_impossible", ref.feasibility == "IMPOSSIBLE")
        for attempt in event["trace"]:
            (dl,dh), *bounds = attempt["box"]
            lo,hi = zip(*bounds)
            need("trace_containment", ref.contains(dl,dh,lo,hi,attempt["scale"]), (tag,q,label))


def sources():
    files = ["polynomial_review/verify.py","polynomial_review/controls.py","referee/truth.py",
             "pairing_review/dual.py"] + ["study/"+f+".py" for f in (
             "arc_math","curved","projection","pairing","mix","mix_numeric","rom","device","fast","codec")]
    return {f:sha256((HOME/f).read_bytes()).hexdigest() for f in files}


def run():
    cpu,wall = time.process_time(),time.monotonic()
    source = sources()
    t = time.process_time()
    tables = device.tables(TAGS,None)
    table_setup = time.process_time()-t
    t = time.process_time()
    for tag,buf in tables.items():
        mixed = tag.startswith("Mix")
        degree = 13 if mixed else 0 if tag=="Tab32" else int(tag[1:])
        REF["_table"](degree,mixed,buf)
    verifier_setup = time.process_time()-t
    paths()
    panel = list(fixtures()) + [("tiny", tiny(), 1)]
    timings = []
    ordered = sha256()
    modes = Counter()
    for label,raw,expected_mode in panel:
        trees = {tag:device.build(tag,raw,7,tables[tag]) for tag in TAGS}
        start = time.process_time()
        for tag in TAGS:
            need("full_record", VERIFY(raw,tag,trees[tag],tables[tag]), (label,tag))
        if label.startswith("dense_"):
            timings.append(time.process_time()-start)
        modes[expected_mode] += 1
        for tag,tree in trees.items():
            ordered.update(tree)
            buf = tables[tag]
            if tag.startswith("Mix"):
                need("mode_"+str(expected_mode), tree[511] == expected_mode, (label,tag))
            if label == "dense_0":
                test_rom(raw,tag,tree,buf)
                if tag == "Mix":
                    malformed(raw,tree,buf)
                reversed_raw = b"".join(raw[i:i+10] for i in reversed(range(0,len(raw),10)))
                need("row_permutation", VERIFY(reversed_raw,tag,tree,buf))
            if not label.startswith("dense_") or label == "dense_0":
                tree_checks(raw,tag,tree,buf)
            if label in ("n257_u0_cancel0","n9_u4_cancel0","n35_u35_cancel1","n36_u33_cancel1",
                         "dense_0","tiny"):
                query_checks(raw,tag,tables,tree,label)
    need("stable_inputs", source == sources())
    checks = {
        "result":"PASS", "rows_per_store":2048, "synthetic_stores":len(panel),
        "mode_counts":dict(modes), "methods":TAGS, "checks":dict(counts), "total":sum(counts.values()),
        "ordered_trees_sha256":ordered.hexdigest(), "source_sha256":source,
        "rom_summary":{d:dict(used=len(REF["_poly"](d)[0]), min_lower_numerator=REF["_poly"](d)[3],
                              denominator=1<<344, max_site=max(REF["_poly"](d)[1]),
                              max_edge=max(REF["_poly"](d)[2])) for d in (9,13)},
        "timing": {"study_table_setup_cpu_seconds":round(table_setup,6),
                   "checker_table_setup_cpu_seconds":round(verifier_setup,6),
                   "warm_dense_stores":len(timings),
                   "warm_all_tags_median_cpu_ms_per_store":round(1000*median(timings),4),
                   "total_cpu_seconds":round(time.process_time()-cpu,6),
                   "total_wall_seconds":round(time.monotonic()-wall,6)},
        "runtime":{"python":sys.version, "linux":os.uname().release, "machine":os.uname().machine,
                   "affinity":sorted(os.sched_getaffinity(0)), "isolated":sys.flags.isolated,
                   "optimize":sys.flags.optimize, "no_site":sys.flags.no_site}
    }
    print(json.dumps(checks,indent=2,sort_keys=True))


if __name__ == "__main__":
    run()
