"""Decode the pinned private Lantern fixtures. Parser derived from the earlier W141 ledger."""
import ast,base64,lzma,struct,hashlib
from pathlib import Path
import numpy as np
def pin(p,sha):
    if hashlib.sha256(p.read_bytes()).hexdigest()!=sha:raise RuntimeError(str(p))
    return p
def sets(archive,held):
    arch=[]
    with np.load(pin(archive,"d287b8319ebdb5e010f4c5ebdf930bf1cbc5d59314c544ad7958acd36b676647"),allow_pickle=False) as s:
        bf=lambda a:(a.astype('<u4')<<16).view('<f4')
        for i in range(18):
            arch.append((str(s[f'l{i}']),bf(s[f'k{i}']),bf(s[f'v{i}']),s[f'q{i}'].astype('<f4')))
    tree=ast.parse(pin(held,'325163b158856961d62cab0d0f1860569626ad348eda6899da43ee6c169bdd07').read_bytes())
    key=next(k for k in tree.body if isinstance(k,ast.Assign) and getattr(k.targets[0],'id','')=='EMBEDDED_UNSEEN_FIXTURES_B85')
    raw=lzma.decompress(base64.b85decode(ast.literal_eval(key.value).strip()))
    other=[]
    n=int.from_bytes(raw[:4],'little')
    off=4
    for _ in range(n):
        l=int.from_bytes(raw[off:off+2],'little'); off+=2
        name=raw[off:off+l].decode(); off+=l
        _,h,p,t=struct.unpack_from('<4i',raw,off);off+=16
        k,v=bf(np.frombuffer(raw,'<u2',2*t*64,off).reshape(2,t,64));off+=4*t*64
        q=np.frombuffer(raw,'<f4',h*64,off).reshape(h,64);off+=h*64*4
        other.append((name,k,v,q))
    if off!=len(raw) or len(other)!=4:raise RuntimeError
    return arch,other
def load(folder):
    return sets(folder/'inputs.npz',next(folder.glob('399*.py')))
