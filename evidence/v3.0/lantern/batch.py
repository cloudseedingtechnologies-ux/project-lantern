"""Secondary study. One non-seekable frame, one digest of ordered IDs, one digest of body + header."""
import json,zlib,struct,runpy
from hashlib import sha256
from pathlib import Path
P=runpy.run_path(str(Path(__file__).with_name('panel.py')))
w=P['wire'];need=P['need']
def packet(method,records,raw,compress):
    data=zlib.compress(raw,9) if compress else raw
    key=sha256(b''.join(bytes.fromhex(uid)for uid,_ in records)).digest()
    header=struct.pack('<4sBBH32s',b'EE3B',method,compress,len(records),key)
    return header+data+sha256(header+data).digest()
def unpack(pkt,records):
    magic,method,compress,n,key=struct.unpack('<4sBBH32s',pkt[:40])
    need((magic,n,key)==(b'EE3B',len(records),sha256(b''.join(bytes.fromhex(uid)for uid,_ in records)).digest()),'identity')
    need(sha256(pkt[:-32]).digest()==pkt[-32:],'frame')
    b=pkt[40:-32]
    if compress:b=zlib.decompress(b)
    for u,rows in records:
        if method==0:got=w['unbase'](b[:264]); b=b[264:]
        elif method==1:got=w['W']['unpack'](b[:240]);b=b[240:]
        elif method==2:
            size=b[0];need(size<=240,'size')
            got=(w['unpred'] if size<240 else w['W']['unpack'])(b[1:1+size]);b=b[1+size:]
        else:raise ValueError('unsupported')
        need(got==rows,'record')
    need(not b,'unused')
def run():
    frames={'archived':[],'fresh':[]}
    for name,_,_,u,b,r in P['join']():frames[name].append((u,r))
    ret={}
    for name,records in frames.items():
        data=[bytearray()for _ in range(3)]
        for u,r in records:
            data[0]+=w['dense'](r);data[1]+=w['W']['pack'](r)
            p=w['encode'](r,u)[40:-32];data[2]+=bytes([len(p)])+p
        res={}
        for method,label in enumerate(['dense','fixed60','adaptive']):
            for compress in (0,1):
                p=packet(method,records,data[method],compress)
                unpack(p,records)
                res[label+('_zlib9' if compress else '')]=len(p)
        ret[name]=res
    return ret
if __name__=='__main__':print(json.dumps(run(),indent=2,sort_keys=True))
