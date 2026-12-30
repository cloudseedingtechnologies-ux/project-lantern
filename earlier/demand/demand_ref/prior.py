"""Optional static comparison with seven archived Factor development streams."""
from pathlib import Path
import json,sys,struct,lzma
sys.path.insert(0,str(Path(__file__).resolve().parent))
from test_ref import sha256, wire
from ref import assess,need
root=Path(sys.argv[1])
samples=root/'portable'/'samples'
idx={}
for r in json.loads((samples/'truth.json').read_text()):
    k=(r['scope'], r['name'])
    if k in idx:continue
    raw=(samples/(r['name']+'.bin')).read_bytes()
    need(sha256(raw).hexdigest()==r['raw'],'raw')
    b,l,size=wire(list(struct.iter_unpack('<5h',raw)))
    view=assess(raw,b,l)
    rec=root/'records'
    streams=json.loads((rec/('ad'+r['scope'])/'streams.json').read_text())
    ix=[i for i,s in enumerate(streams)if s['raw']==r['raw']and s['name']==r['name']]
    need(len(ix)==1,'identity')
    with lzma.open(rec/('w'+r['scope'])/'packets.xz','rb')as f:
        f.seek(ix[0]*15872)
        p=f.read(15872)
    need(sha256(p).hexdigest()==r['readers']['zero']['packet'],'packet')
    for q,(centers,F,mask) in view.items():
        u=(abs(q)-1)*512+256*(q>0)
        need(p[u:u+2]==bytes((mask,int(F==498))),'flags')
        need(p[u+2:u+254]==b''.join(x.to_bytes(63,'little',signed=True)for x in centers),k,q)
    idx[k]=dict(scope=k[0],name=k[1],raw=r['raw'],q=len(view),original_zero=r['readers']['zero']['packet'])
print(json.dumps(dict(status='PASS',cases=list(idx.values())),indent=2,sort_keys=True))
