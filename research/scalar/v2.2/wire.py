"""Create or verify the exact 224 stored streams, ordered by group/builds.csv."""
from pathlib import Path
import sys,csv,lzma,json,hashlib,struct
B=Path(__file__).resolve().parent
sys.path.insert(0,str(B))
import draw,check_storage,group
def generate():
    with (B/'group/builds.csv').open() as f:rows=iter(list(csv.DictReader(f)))
    for source,tag,path in [(draw.streams,'primary','draw.json'),(check_storage.stress_generator(),'stress','stress_draw.json'),(group.confirm,'confirm','group_draw.json')]:
        for name,_,m,values,_ in source(json.loads((B/path).read_text())['seed']):
            r=next(rows)
            b=b''.join(struct.pack('<5h',*t)for t in values)
            if (r['panel'],r['name'],r['raw'],int(r['m']))!=(tag,name,hashlib.sha256(b).hexdigest(),m) or len(b)!=20480:raise ValueError('row join')
            yield b
    if next(rows,None) is not None:raise ValueError('extra rows')
if __name__=='__main__':
    raw=b''.join(generate())
    if len(raw)!=4587520:raise ValueError('224 streams')
    if len(sys.argv)==2:
        with lzma.open(sys.argv[1],'xb',preset=4)as f:f.write(raw)
    if raw!=lzma.decompress((B/'inputs.bin.xz').read_bytes()):raise ValueError('physical drift')
    print('224 exact streams',hashlib.sha256(raw).hexdigest())
