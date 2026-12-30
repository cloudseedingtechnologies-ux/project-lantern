"""Optional independent wire-identity and query-sequence receipts."""
from pathlib import Path
from runpy import run_path
from hashlib import sha256
from struct import pack
import argparse

verify=run_path(str(Path(__file__).resolve().with_name("verify.py")))


def encode(rows):
    verify["validate"](rows)
    wire=bytearray()
    for row in rows:
        word=sum(((t+128)<<(9*j)) for j,t in enumerate(row))
        wire.extend(word.to_bytes(7,"little"))
    return bytes(wire)+bytes(20480-len(wire))


def decode(wire):
    if type(wire) is not bytes or len(wire)!=20480 or any(wire[14336:]):
        raise ValueError("incorrect wire length, type or padding")
    rows=[]
    for off in range(0,14336,7):
        word=int.from_bytes(wire[off:off+7],"little")
        row=[]
        for _ in range(6):
            word,field=divmod(word,512)
            if field>256:raise ValueError("invalid 9-bit field")
            row.append(field-128)
        if word:raise ValueError("nonzero spare bits")
        rows.append(tuple(row))
    return tuple(rows)


def identity(name,rows,queries):
    wire=encode(rows)
    if decode(wire)!=rows:raise ValueError("wire mismatch")
    if type(queries) is not tuple or len(queries)!=64 or len(set(queries))!=64:
        raise ValueError("invalid query schedule")
    for q in queries:
        if (type(q) is not tuple or len(q)!=2 or any(type(v) is not int for v in q)
            or not 0<abs(q[0])+abs(q[1])<=16):
            raise ValueError("invalid query")
    return dict(name=name,wire=sha256(wire).hexdigest(),
                raw=sha256(b"".join(pack("<6h",*r) for r in rows)).hexdigest(),
                queries=sha256(b"".join(pack("<2b",*q) for q in queries)).hexdigest())


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--seed",type=verify["parse"],required=True)
    seed=parser.parse_args().seed
    g,digest=verify["load_generator"]()
    entries=[identity(n,r,q) for n,_,r,q in g["cases"](seed)]
    print(verify["serial"](dict(format="far-wire-v1",seed=seed.hex(),generate_sha256=digest,entries=entries)))
