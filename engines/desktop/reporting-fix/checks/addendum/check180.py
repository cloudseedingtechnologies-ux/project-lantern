#!/usr/bin/env python3
"""Separate offline audit. Usage: python3 -IBS check180.py ZIP REPLAY-HOST NEW_DIR
Read only data from the pinned ZIP. The executable must be the new CPU reporter.
No producer program, runtime or external Python library is needed.
"""
from collections import Counter
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
from zipfile import ZipFile
from zlib import crc32

FORMATS = ("FP64", "FP32", "BF16")
SOURCES = ("build1", "lantern45", "feature_e")
ROUTES = ("fast", "tier1a", "tier1b", "refused")
OUTER = "6b13df177aa3444c7db0b6f6aa674562982a08ae9f4fabb64dd581ee2edd5a34"
PARENT = "53ce52df0005f512dd751f6daea23175defe4dfe3baaa435c2ea50a9b7f2a917"
RESUME = "1ce6408ca17d787ced2d14df8c85470f4105c0e30d0034298294f500b9090616"
L45 = "799115f43d01e6288ac5fd783652150d9cfd91b829e1c7adaf9dffdf8b275968"
CONTAINER = "8eea433ccb50058707c926f0caf407773152554623e68b6525f7800ee5391a3b"
ADDENDUM = "925c0c6a08ce0a58955687a0d5917102bdd403eab20cbb3369b1548848f8c478"
SEPARATE = "768f74d7aa6057f2f32d0cc2722e607389a5a39c395020617083a19f27bb7dba"
FIXTURES = "272838bdaf50abf52adebeae0d73f3830b7e9b0949aff9f6acfbc4910dd93421"

def need(ok, message):
    if not ok:
        raise ValueError(message)

def sha(x):
    return sha256(x).hexdigest()

def get(buf, suffix, pin):
    with ZipFile(BytesIO(buf)) as z:
        n, = [n for n in z.namelist() if n.endswith("/"+suffix)]
        data = z.read(n)
    need(sha(data) == pin, suffix)
    return data

def framed(b):
    return struct.pack("<I", len(b)) + b

def good_crc(x):
    return crc32(x[:-4]) == int.from_bytes(x[-4:], "little")

def decode(tokens, pages, q, p):
    """Decoder limited to the layouts actually observed in this pinned addendum."""
    hot = tokens - 128 * pages
    need(4 <= hot <= 131 and 1 <= pages <= 511 and len(p) in (8,9), "dimensions")
    need(len(q) == 256 and not any(q[::4]+q[1::4]) and len(p[0]) == 256*hot, "query/hot")
    qb = b"".join(q[i+2:i+4] for i in range(0,256,4))
    h, k = p[1:3]
    need(len(h) == 832 and good_crc(h) and tuple(map(crc32,p[2:8])) == struct.unpack_from("<6I",h,2),
         "cold checksums")
    if len(p)==9:
        need(len(p[8]) == 174 and good_crc(p[8]), "trailer")
    if len(k) != 16384:
        need(k == bytes(12352), "unknown packed key layout")
        k = bytes(16384)
    v = b"".join(p[3:8])
    if h[1] == 255:
        need(len(v) == 16384, "dense values")
        # Sixteen MSB-first planes. The exponent delta spans bits 14..11 and 3..0.
        words = []
        for i in range(8192):
            w = 0
            for j in range(16):
                w = (w<<1) | ((v[1024*j + i//8] >> (7-i%8)) & 1)
            exp = h[0] - (((w&15)<<4) | ((w>>11)&15))
            need(0 <= exp < 255, "exponent")
            words.append((w & 0x8000) | (exp<<7) | ((w>>4)&127))
        v = struct.pack("<8192H", *words)
    else:
        need(h[:2] == bytes(2) and v == bytes(12288), "unknown sparse value layout")
        v = bytes(16384)
    # Four sink rows, copies of the same archived cold page, any final hot rows.
    def combine(hot_bytes, cold_bytes):
        return hot_bytes[:512] + cold_bytes * pages + hot_bytes[512:]
    stored = qb + combine(p[0][:128*hot],k) + combine(p[0][128*hot:],v)
    wire = framed(q) + framed(p[0]) + b"".join(map(framed,p[1:8]))*pages + b"".join(map(framed,p[8:]))
    need(len(stored) == 128*(1+2*tokens), "decoded shape")
    return tokens, pages, stored, sha(wire), sha(stored)

def parse(suite, blob):
    fixtures, answers = {}, {}
    for line in blob.splitlines(keepends=True):
        t = line[:-1].decode("ascii").split(" ")
        if t[0] == "I":
            name = (suite, t[1])
            packets = []
            need(name not in fixtures and t[4] == "4", "fixture name or sinks")
            fixtures[name] = (int(t[2]),int(t[3]),bytes.fromhex(t[5]),packets)
        elif t[0] == "P":
            b = bytes.fromhex(t[3])
            need(len(packets)==int(t[1]) and len(b)==int(t[2]), "packet")
            packets.append(b)
        elif t[0] == "R":
            fmt, fb, ok, route = map(int,t[1:5])
            need(len(t)==12 and fmt in range(3) and fb in (0,1) and route in range(4) and
                 ok == int(route<3) and list(map(int,t[5:9]))==[int(i==route) for i in range(4)], "route")
            key = (*name,FORMATS[fmt],fb)
            z = bytes.fromhex(t[11]) if ok else None
            need(key not in answers and (len(z)==512 if ok else t[10:]==["-","-"]), "response")
            answers[key]=(z, ROUTES[route], sha(line))
        else:
            need(t[0]=="W", "transcript tag")
    return fixtures, answers

def recover(l45, addendum):
    frames, calls = {}, {tag:{} for tag in SOURCES}
    with ZipFile(BytesIO(l45)) as z:
        for suite, original in (("defaults","original"), ("router","original_router")):
            paths = ("inputs/cross/"+original,"inputs/cross/guard_"+suite,"results/O0/"+suite,"results/O3/"+suite)
            blobs = [z.read("payload/"+p+".txt") for p in paths]
            need(blobs[2]==blobs[3], "O0/O3 transcript")
            inputs = [[l for l in b.splitlines() if l.startswith((b"I ",b"P "))] for b in blobs]
            need(all(x==inputs[0] for x in inputs), "physical stream disagreement")
            fs, orig = parse(suite,blobs[0])
            _, newer = parse(suite,blobs[3])
            frames.update((k,decode(*v)) for k,v in fs.items())
            calls["build1"].update(orig)
            calls["lantern45"].update(newer)
    for line in addendum.splitlines(keepends=True):
        r = json.loads(line)
        key = (r["suite"], r["case"], r["mode"], int(r["fallback"]))
        need(r["input_wire_sha256"]==frames[key[:2]][3], "Cobalt input association")
        for src,prefix in (("build1","build1_407"),("feature_e","feature_e")):
            raw,route = r[prefix+"_delivered_vec64_hex"],r[prefix+"_route"]
            need(route in ROUTES and (raw is None)==(route=="refused"), "record route")
            v = bytes.fromhex(raw) if raw is not None else None
            if v is not None:
                need(len(v)==512 and v==struct.pack("<64d",*r[prefix+"_delivered_vec64"]), "vector words")
            need(r[prefix+"_output_f64le_sha256"]==(None if v is None else sha(v)), "vector digest")
            if src == "build1":
                need(calls[src][key][:2]==(v,route), "Build 1 record disagreement")
            else:
                need(key not in calls[src],"duplicate addendum key")
                calls[src][key]=(v,route,sha(line))
    keys = [(s,c,m,f) for s,c in sorted(frames) for m in FORMATS for f in (1,0)]
    need(len(keys)==180 and all(set(t)==set(keys) for t in calls.values()), "scope")
    return frames, calls, keys

def grade(exe, out, source, frames, calls, keys):
    stream = BytesIO()
    stream.write(b"LRH1"+struct.pack("<I",len(frames)))
    for i,k in enumerate(sorted(frames)):
        t,_,b,_,_ = frames[k]
        stream.write(struct.pack("<4I",i,t,2,6)+b)
        for key in keys[i*6:i*6+6]:
            z,_,line = calls[key]
            stream.write(bytes((FORMATS.index(key[2]),key[3],z is not None,1))+bytes.fromhex(line)+(z or b""))
    path = out/(source+".json")
    rc = subprocess.run([exe,"/dev/stdin",path], input=stream.getvalue(), stdout=subprocess.PIPE, check=False)
    need(rc.returncode in (0,1,3), "incomplete host run")
    report = json.loads(path.read_bytes())
    need(report["summary"]["exit"]==rc.returncode and json.loads(rc.stdout)==report["summary"],"host status")
    result = {}
    for j,(key,row) in enumerate(zip(keys,report["rows"],strict=True)):
        z,route,raw = calls[key]
        t,pg,_,wire,stored = frames[key[:2]]
        fields = dict(index=j//6, mode=key[2], fallback=key[3], tokens=t, stored_sha256=stored,
                      raw_sha256=raw, delivered=z is not None, z_sha256=sha(z) if z is not None else None,
                      z64le=z.hex() if z is not None else None)
        need(all(row[f]==v for f,v in fields.items()),"report identity or word mismatch")
        result[(source,*key)] = dict(source=source,suite=key[0],case=key[1],format=key[2],fallback=key[3],
                tokens=t, pages=pg, expanded_wire_sha256=wire, stored_bf16_sha256=stored, raw_sha256=raw,
                source_route=route, widened_sha256=fields["z_sha256"],status=row["status"])
    return result,dict(input_sha256=sha(stream.getvalue()),report_sha256=sha(path.read_bytes()),
                       status=dict(Counter(r["status"] for r in result.values())),host_exit=rc.returncode)

def run(archive, exe, out):
    outer = archive.read_bytes()
    need(sha(outer)==OUTER,"outer pin")
    e = get(outer,"inputs/Lantern-Desktop-rc2-Evidence.1.zip",PARENT)
    resume = get(e,"inputs/Lantern-rc2-resume.1.zip",RESUME)
    l45 = get(resume,"inputs/Lantern45-20261227T184944Z-b1110bd7db404b17.zip",L45)
    container = get(e,"inputs/Lantern_V72_2_Build5_Unified_CPU_GPU_2026-12-27.zip",CONTAINER)
    data = get(container,"000008/artifacts/comparison_180_build1_vs_feature_e.jsonl",ADDENDUM)
    frames,calls,keys = recover(l45,data)
    out.mkdir(mode=0o700)
    votes,summaries = {},{}
    for src in SOURCES:
        rows,summaries[src] = grade(exe.resolve(strict=True),out,src,frames,calls[src],keys)
        votes.update(rows)
    # Only now read any prior grades or reconstructed fixture commitments.
    expected = get(outer,"expected/history/separate180.jsonl",SEPARATE)
    fixtures = get(e,"addendum/expected/fixtures.jsonl",FIXTURES)
    seen = set()
    for f in map(json.loads,fixtures.splitlines()):
        k = (f["suite"],f["case"])
        n,p,_,w,h = frames[k]
        need(k not in seen and (n,p,w,h)==(f["tokens"],f["pages"],f["expanded_wire_with_query_sha256"],
                                            f["stored_bf16_sha256"]), "input digest")
        seen.add(k)
    need(seen==set(frames),"missing fixture")
    seen = set()
    for row in map(json.loads,expected.splitlines()):
        key = tuple(row[k] for k in ("source","suite","case","format","fallback"))
        v = votes[key]
        need(key not in seen and all(v[k]==row[k] for k in ("status","expanded_wire_sha256","widened_sha256")),
             "grade or evidence disagreement "+str(key))
        seen.add(key)
    need(seen==set(votes) and len(seen)==540,"unmatched evidence")
    table = b"".join((json.dumps(v,sort_keys=True,separators=(",",":"))+"\n").encode() for v in votes.values())
    summary = dict(physical_inputs=len(frames),repeated_page_inputs=sum(f[1]>1 for f in frames.values()),
                   keys=len(keys),votes=len(votes),source_results=summaries,producer_executions=0,
                   mismatches=0,outer_sha256=OUTER,prior_sha256=SEPARATE,votes_sha256=sha(table),
                   scope="Separate 180 settings. Conditional on repeated pages and claimed Feature E input pairing.")
    for tag in ("build1","lantern45"):
        pairs = [(votes[(tag,*k)],votes[("feature_e",*k)]) for k in keys]
        summary[tag+"_to_feature_e"] = dict(Counter(a["status"]+"->"+b["status"] for a,b in pairs))
        summary[tag+"_accurate_to_refusal"] = [[a[k] for k in ("suite","case","format","fallback")]
                        for a,b in pairs if a["status"]=="PASS" and b["status"]=="REFUSAL"]
    with (out/"votes.jsonl").open("xb") as f:
        f.write(table)
    with (out/"summary.json").open("x",encoding="ascii") as f:
        f.write(json.dumps(summary,sort_keys=True,indent=2)+"\n")
    print(json.dumps(summary,sort_keys=True))

if __name__ == "__main__":
    os.umask(0o077)
    if len(sys.argv)!=4:
        raise SystemExit("usage: python3 -IBS check180.py ZIP REPLAY-HOST NEW_DIR")
    run(*map(Path,sys.argv[1:]))

