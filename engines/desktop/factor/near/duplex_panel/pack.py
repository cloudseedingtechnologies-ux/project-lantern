"""Save deterministic integer controls from the separate design files."""
import json,sys,hashlib
from pathlib import Path
H=Path(__file__).resolve().parent
def dump():
    raw=json.loads((H/'mix.json').read_bytes())
    pools=[[p[-1]for p in raw if p[0]==j] for j in (3,4,5)]
    opposite=json.loads((H/'oppose.json').read_bytes())
    return (json.dumps(dict(three=pools,opposite=opposite),sort_keys=True,separators=(',',':'))+'\n').encode()
if __name__=='__main__':
    b=dump()
    if sys.argv[1:]==['--write']:
        with (H/'data.json').open('xb')as f:f.write(b)
    if b!=(H/'data.json').read_bytes():raise ValueError('data')
    print(hashlib.sha256(b).hexdigest())
