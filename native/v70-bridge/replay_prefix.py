#!/usr/bin/env python3
"""Inspect trusted local V68 builds. Counts buffered pread operations, never times media."""
import argparse
import ctypes as c
from hashlib import sha256
from pathlib import Path
import tempfile
import json
import numpy as np

def check(cond, detail):
    if not cond:
        raise RuntimeError(detail)

def run(a, visitor=None):
    def pinned(path, expected):
        check(sha256(path.read_bytes()).hexdigest() == expected, 'hash mismatch ' + str(path))
    pinned(a.inputs.parent / 'lantern_v68.cpp','765dce59c5962cd7d8f2f0f0f6df8896f06435a2ece3582b7329cd33359c9b6d')
    pinned(a.inputs.parent / 'lantern_v68.hpp','171eb31ffacf1316aa666f90a81ef74d5da0b512242da57e336e4fa818880be2')
    pinned(a.inputs,'d287b8319ebdb5e010f4c5ebdf930bf1cbc5d59314c544ad7958acd36b676647')
    pinned(a.inputs.parent/'fast66.cpp','e7c4ab7bb5c91d4e4b7eda519cc9b148f2bb0a56c0989ea5ae97d41e0cc00555')
    p, u, i = c.c_void_p, c.c_uint, c.c_int
    enc, rd = c.CDLL(str(a.palette.resolve())), c.CDLL(str(a.v68.resolve()))
    enc.pack3.argtypes = [p,p,u]
    rd.seal_frame68.argtypes = [p,u,u,p,i,p,u]
    rd.stream68.argtypes = [i,c.c_long,u,u,p,p,u,p,u,u,i,p,p]
    for fn in [enc.pack3,rd.seal_frame68,rd.stream68]:
        fn.restype = i
    rows = []
    with np.load(a.inputs,allow_pickle=False) as data:
        for idx in range(18):
            suffix = str(idx)
            label = str(data['l'+suffix])
            k,v = [np.ascontiguousarray(data[t+suffix], dtype='<u2') for t in ('k','v')]
            q = np.ascontiguousarray(np.rint(data['q'+suffix].astype(float)*(1<<40)),dtype='<i8')
            h = len(q)
            check(k.shape==v.shape and k.shape[1:]==(64,) and 516<=len(k)<=576 and q.shape==(h,64) and h in (1,3),label)
            hk,hv = [np.vstack((t[:4],t[516:])) for t in (k,v)]
            key = c.create_string_buffer(80000)
            n = enc.pack3(k[4:516].ctypes.data,key,len(key))
            check(0<n<=len(key),'pack')
            size = 24*4096
            frame = c.create_string_buffer(size)
            check(rd.seal_frame68(key,n,2,v[4:516].ctypes.data,5,frame,size)==size,'seal')
            b = frame.raw
            stripe = b[:12*4096] + b''.join(b[j*4096:(j+1)*4096] for d in range(3)
                      for page in (3,2,1,0) for j in (12+page*3+d,))
            with tempfile.TemporaryFile() as f:
                check(f.write(stripe)==size,'write')
                f.flush()
                if visitor is not None:
                    visitor(idx,label,q,hk,hv,rd,f.fileno(),stripe)
                    continue
                for tau in (5,10,15):
                    controls = None
                    for pf in range(4,13):
                        out = np.full((h,64),-1,dtype='<i8')
                        report = np.zeros(9,dtype='<u4')
                        rc = rd.stream68(f.fileno(),0,size,pf,hk.ctypes.data,hv.ctypes.data,len(hk),
                                        q.ctypes.data,h,tau,1,out.ctypes.data,report.ctypes.data)
                        check(rc==0,(label,tau,pf,rc))
                        r = list(map(int,report))
                        ref = (out.tobytes(), r[:7])
                        if controls is None:
                            controls = ref
                        check(ref==controls,(label,tau,pf,'changed output or plan'))
                        check(r[7]==12+max([pf]+[4*d-j for j,d in enumerate(r[:4])]),'prefix mismatch')
                        rows.append(dict(frame=idx,label=label,heads=h,tau_pct=tau,pf=pf,depths=r[:4],
                                         round=r[4],moved=r[5],logical=r[6],blocks=r[7],calls=r[8],
                                         q45_sha256=sha256(out.tobytes()).hexdigest()))
    if visitor is None: check(len(rows)==486,'case count')
    return rows

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for k in ('v68','palette','inputs'):
        parser.add_argument('--'+k,required=True,type=Path)
    print(json.dumps(run(parser.parse_args()),sort_keys=True,indent=1))
