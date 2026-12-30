"""Reproducible structure-only pilot. Does not run a decision method."""
from pathlib import Path
from runpy import run_path
import json
import hashlib
import sys

def precheck():
    src=Path(__file__).resolve().with_name('blind.py')
    mod=run_path(str(src))
    seed=b'\x3c'*32
    result=mod['validate'](seed)
    # Second pass checks the canonical sorted row hash under a different word decoder.
    h=hashlib.sha256()
    compact=0
    for family,index,t,rows in mod['cases'](seed):
        payload=[t, sorted(rows,key=lambda x:(x[0],x[1],x[2],x[3]))]
        blob=json.dumps(payload,separators=(',',':')).encode()
        h.update(hashlib.sha256(blob).digest())
        compact+=len(blob)
        d=[0]*7
        n=[[0]*64 for _ in d]
        for e,s,w,c in rows:
            j=s if t>=0 else 6-s
            a=(1<<(e+144))*c
            d[j]+=a
            for k,x in enumerate(w):
                v=x & 0x7fff
                unit=v if v<256 else (128+(v%128))*2**(v//128-1)
                n[j][k]+=(-a if x>>15 else a)*unit
        if (d,n)!=mod['bank'](t,rows):
            raise ValueError('independent unpack')
        if family=='zero' and any(any(r) for r in n):
            raise ValueError('pair cancellation')
        if family=='remnant' and sum(sum(abs(y) for y in r) for r in n)!=4:
            raise ValueError('single residual')
        if family in ('zero','remnant','ties') and sum(v[3] for v in rows)!=65536:
            raise ValueError('stream length')
    if h.hexdigest()!=result['ordered_keys_sha256']:
        raise ValueError('key replay')
    result.update(seed_hex=seed.hex(),kind='pilot-structure-only',python=sys.version.split()[0],
                  generator_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),total_key_bytes=compact)
    return result

if __name__=='__main__':
    print(json.dumps(precheck(),indent=2,sort_keys=True))
