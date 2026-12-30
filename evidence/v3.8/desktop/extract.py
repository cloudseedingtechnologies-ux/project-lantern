import zipfile,csv,sys,io,lzma,json,hashlib
from pathlib import Path
h=lambda b:hashlib.sha256(b).hexdigest()
def need(c):
    if not c:raise ValueError('Orbit source')
src=Path(sys.argv[1])
need(h(src.read_bytes())=='2d2febbb001355944573781ae0222165f7b9cdf0e3d3828ef7dc260a9766c359')
z=zipfile.ZipFile(src)
def get(n):
    x=z.read('Lantern-Desktop-Orbit-v1.0.0/'+n)
    return lzma.decompress(x) if n.endswith('.xz') else x
s=get('SHA256SUMS').decode().splitlines()
need(len(s)==302 and len(z.namelist())==303)
for t in s:
    a,n=t.split('  ',1)
    need(h(z.read('Lantern-Desktop-Orbit-v1.0.0/'+n))==a)
arr=[]
for n in ('ofresh','oext','oarc0','oarc1','oarc2'):
    def fetch(f):return get('records/'+n+'/'+f)
    def rows(f):return csv.DictReader(io.StringIO(fetch(f).decode()))
    w=fetch('wires.xz')
    table=list(rows('streams.csv'))
    it=iter(row for row in rows('decisions.csv.xz') if row['method']=='Switch')
    for j,row in enumerate(table):
        v=w[20480*j:20480*(j+1)]
        need(h(v)==row['raw'] and len(v)==20480)
        block=[]
        for i in range(int(row['queries'])):
            t=next(it)
            need(t['id']==row['id'] and int(t['ordinal'])==i+1)
            block.append([int(t['a']),int(t['b']),t['outcome'],t['delivered'],t['nearest']])
        arr.append([n,row['id'],row['raw'],v.hex(),block])
    need(next(it,None)==None)
out=json.dumps(arr,separators=(',',':')).encode()
f=Path(__file__).with_name('switch.xz')
if not f.exists():
    with f.open('xb') as w:w.write(lzma.compress(out))
need(lzma.decompress(f.read_bytes())==out)
print(len(arr),sum(len(a[-1])for a in arr),h(out))
