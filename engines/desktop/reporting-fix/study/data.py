"""Read authenticated data in memory. Never import, extract or run archived programs."""
from collections import namedtuple
import csv
import hashlib
import io
import json
from pathlib import Path
import struct
import zipfile

MODES = ("FP64","FP32","BF16")
OUTER = "6b13df177aa3444c7db0b6f6aa674562982a08ae9f4fabb64dd581ee2edd5a34"
V73 = "66f3a5f21b064d6cbe625d168780ca2d866acc7fc9ce5328732d0c122c235e90"
CUDA = "d88cb24daf2d13e2aa6cab8ef7607140c6e1ac888e408b53c4b60d680bd834f7"
EVIDENCE = "53ce52df0005f512dd751f6daea23175defe4dfe3baaa435c2ea50a9b7f2a917"
RESUME = "1ce6408ca17d787ced2d14df8c85470f4105c0e30d0034298294f500b9090616"
GRID = "1d9129571c160baef30e689b7ea9944ced40ca363664f4cc1650e2de78fdea0a"
RC1 = "bbfe4b110d8dafa657c6ab46c45e5fc9b75b53693a0380f530ba796f8fbde279"
RAW = "8180489322b4b53bf5d5e9bf06b88b9e4fc9c371c9ab6d0bc4e6b3339cd72a66"
SERIAL = "77d8b4442c439f97d55fdd8cd3cc1e377e8875ab8bd5727c98e4ad46e04354f8"
PROPOSALS = "86e40169a7fa154b7abc02d67b0ec88396279048282ca3a73e91874999e31a03"
CONTROLS = "f1a5631cadcfd206ded2c261873013a8bf90df51995d4cf759f9a7af621bbc95"
Call = namedtuple("Call","fmt fb z raw path nominal",defaults=(None,None,None))
Frame = namedtuple("Frame","i t width words calls label wire",defaults=(None,None))

def check(ok, msg):
    if not ok:
        raise ValueError(msg)

def sha(b):
    return hashlib.sha256(b).hexdigest()

def pin(b, expected):
    check(sha(b) == expected, "digest mismatch "+expected)
    return b

def member(parent, suffix, expected):
    with zipfile.ZipFile(io.BytesIO(parent)) as f:
        names = [n for n in f.namelist() if n == suffix or n.endswith("/"+suffix)]
        check(len(names) == 1, "ambiguous archive member "+suffix)
        return pin(f.read(names[0]),expected)

def sources(path):
    top = pin(Path(path).read_bytes(),OUTER)
    e = member(top,"inputs/Lantern-Desktop-rc2-Evidence.1.zip",EVIDENCE)
    r = member(e,"inputs/Lantern-rc2-resume.1.zip",RESUME)
    grid = member(r,"inputs/LanternInputs-20261227T193738Z-21105ae574e3ef96.zip",GRID)
    rc1 = member(r,"inputs/Lantern-Evidence-Auditor-v1.3.0-rc1.zip",RC1)
    frames = member(grid,"payload/inputs.dat","28d5fe342103d3d2841617ff0396c8736a5c300c6229b290c7df155b71b51167")
    wire = member(grid,"payload/wire.bin","68698f5f223a1edf8e3dd478d31456a55a338ed1c8b17fc1f55f23cac20cfbdd")
    idx = member(grid,"payload/fixtures.csv","73257108f5f9b2982a3610de533549f0c2cba72197508128d7622fe48060d6a0")
    return top,e,member(rc1,"evidence/raw.txt",RAW),frames,wire,idx

def hx(s,n):
    if isinstance(s,bytes):
        s = s.decode("ascii")
    data = bytes.fromhex(s)
    check(len(data) == n and len(s) == n*2, "word count")
    return data

def historical(raw,dat,wire,idx):
    length = 33920
    check(dat[:4]==struct.pack("<I",618) and len(dat)==4+618*length,"grid size")
    table = list(csv.DictReader(io.StringIO(idx.decode("ascii"))))
    check(len(table)==618,"index size")
    src = io.BytesIO(raw)
    offset = 0
    for i,meta in enumerate(table):
        tag,num,expanded,words = src.readline().split()
        stored = hx(words,length)
        check((tag,int(num))==(b"I",i) and stored==dat[4+i*length:4+(i+1)*length],"stored")
        query = hx(expanded,256)
        check(query==struct.pack("<64I",*(w<<16 for w in struct.unpack_from("<64H",stored))),"query")
        packed = bytearray()
        for t in range(8):
            tag,num,pos,n,s = src.readline().split()
            check((tag,int(num),int(pos))==(b"P",i,t),"packet position")
            payload = hx(s,int(n)) if s!=b"-" else b""
            check(len(payload)==int(n),"missing packet")
            packed += struct.pack("<I",len(payload))+payload
        check(packed==wire[offset:offset+len(packed)],"packet bytes")
        check(meta==dict(index=str(i),stored_sha256=sha(stored),query_sha256=sha(query),
                         wire_offset=str(offset),wire_bytes=str(len(packed)),wire_sha256=sha(packed)),"index")
        offset+=len(packed)
        calls = []
        for j in range(6):
            line = src.readline()
            a = line.split()
            fmt,fb = divmod(j,2)
            fb = 1-fb
            check(len(a)==21 and a[0]==b"R" and tuple(map(int,a[1:4]))==(i,fmt,fb),"record order")
            returned,path = map(int,a[4:6])
            check(path in range(4) and returned==int(path!=3) and
                  tuple(map(int,a[6:10]))==tuple(int(k==path) for k in range(4)),"original route")
            if returned:
                nominal,z = [hx(d,512) for d in a[19:21]]
            else:
                check(a[19:]==[b"-",b"-"],"words after refusal")
                nominal=z=None
            calls.append(Call(fmt,fb,z,sha(line),path,nominal))
        for tag in (b"W",b"U",b"U",b"U"):
            p = src.readline().split()
            check(p[0]==tag and int(p[1])==i,"capture boundary")
        yield Frame(i,132,2,stored,calls,None,sha(packed))
    check(not src.read() and offset==len(wire),"trailing capture")

def proposals(e,frames):
    lines=member(e,"recheck/regenerated/proposal-1093.jsonl",PROPOSALS).splitlines()
    for frame,line in zip(frames,lines,strict=True):
        r=json.loads(line)
        axis=r["axis"]
        check(r["index"]==frame.i and r["stored"]==sha(frame.words) and 0<=axis<64,"witness identity")
        calls=[]
        for fmt,mode in enumerate(MODES):
            c=r["modes"][mode]
            check(c["deliver"] is (c["z"] is not None),"witness flag")
            z=bytes(axis*8)+hx(c["z"],8)+bytes((63-axis)*8) if c["deliver"] else None
            for fb in (1,0):
                calls.append(Call(fmt,fb,z))
        yield frame._replace(calls=calls,label="counterfactual")

def controls(path):
    for i,line in enumerate(pin(Path(path).read_bytes(),CONTROLS).splitlines()):
        r=json.loads(line)
        t=len(r["k"])//1024
        stored=hx(r["q"],512)+hx(r["k"],t*512)+hx(r["v"],t*512)
        z=hx(r["z"],512) if r["z"] is not None else None
        yield Frame(i,t,8,stored,[Call(MODES.index(r["mode"]),r["fallback"],z)],r["name"])

def pack(frames):
    """No mathematical grade, legacy outcome, expected label or case name is serialized."""
    b=bytearray(b"LRH1"+struct.pack("<I",len(frames)))
    for i,f in enumerate(frames):
        check(f.i==i and len(f.words)==(2*f.t+1)*64*f.width,"frame width")
        b+=struct.pack("<4I",i,f.t,f.width,len(f.calls))+f.words
        for c in f.calls:
            b+=bytes((c.fmt,c.fb,c.z is not None,c.raw is not None))
            if c.raw is not None:
                b+=hx(c.raw,32)
            if c.z is not None:
                check(len(c.z)==512,"final words")
                b+=c.z
    return bytes(b)
