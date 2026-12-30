"""Check that completed earlier writes on each interrupted v1.1 run survive verbatim."""
import json,lzma,hashlib,sys
from pathlib import Path
def check(d,a,b):
    t={}
    for k in ('streams.jsonl','calls.jsonl.xz'):
        read=lzma.open if k.endswith('xz')else open
        with read(d/a/k,'rb')as old,read(d/b/k,'rb')as new:
            raw=old.read()
            if not raw or not raw.endswith(b'\n')or new.read(len(raw))!=raw:raise ValueError((a,b,k))
            t[k]=[len(raw),raw.count(b'\n'),hashlib.sha256(raw).hexdigest()]
    return t
if __name__=='__main__':
    print(json.dumps({k:check(Path(sys.argv[1]),k,k+'b')for k in ('mtreserve','mtradial')},sort_keys=True))
