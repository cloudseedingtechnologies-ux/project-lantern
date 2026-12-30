"""Analytic post-score stress input. One to five zero-valued off-line keys."""
from pathlib import Path
from hashlib import sha256
HERE=Path(__file__).resolve().parent
def generate():
    for side in ('lower','upper'):
        raw=(HERE.parent/'bank_boundary'/(side+'.bin')).read_bytes()
        if len(raw)!=20480 or any(raw[14336:]):raise ValueError('raw')
        flat=[]
        for k in range(2048):
            z=int.from_bytes(raw[7*k:7*k+7],'little')
            x,_,*v=tuple(((z>>(9*i))&511)-128 for i in range(6))
            flat.append((x,0,*v))
        empty=[k for k,row in enumerate(flat) if not any(row[2:])]
        if empty[0]!=268 or len(empty)<5:raise ValueError('layout')
        for m in range(1,6):
            rows=flat.copy()
            for i in empty[:m]:rows[i]=(rows[i][0],1,0,0,0,0)
            yield side+str(m),side,tuple(rows)
