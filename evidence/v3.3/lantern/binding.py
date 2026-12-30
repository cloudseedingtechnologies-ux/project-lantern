"""Post-draw control. A decisions frame alone cannot attest service history."""
from pathlib import Path
from collections import defaultdict
import csv,json,hashlib,sys,struct
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R))
from inspect32 import parse,require
def h(x):return hashlib.sha256(x).digest()
def bind(raw,order,frame):
    return h(b'EE33 Strand decisions v1\0'+raw+bytes([len(order)])+bytes(t+16 for t in order)+h(frame))
def check(raw,req,b,w,pin):
    require(bind(raw,req,b)==pin)
    out=parse(b,raw.hex(),w)
    require(set(req)==set(out))
def test():
    meta=json.loads((R/'fresh/metadata.json').read_bytes())
    sequences={r['raw']:r['order']for r in meta}
    f=(R/'strand.bin').read_bytes()
    byimage=defaultdict(set);simple=defaultdict(dict);pins=0;different=0
    for row in csv.DictReader((R/'snapshots.csv').read_text().splitlines()):
        u=row['raw'];s=sequences[u];raw=bytes.fromhex(u)
        mode=row['order'];n=int(row['horizon']);w=int(row['width'])
        req={'draw':s,'hot':s[:4]*8,'bursts':[q for i in range(0,16,4)for q in s[i:i+4]*2],'sorted':sorted(s)}[mode][:n]
        i=int(row['offset'])+2;b=f[i:i+int(row['length'])]
        require(h(b).hex()==row['sha256'])
        p=bind(raw,req,b)
        check(raw,req,b,w,p)
        byimage[b].add((tuple(req),p));pins+=1
        if n==32 and mode in ('draw','sorted'):simple[raw][mode]=(b,req,p)
    risk=0
    for b,t in byimage.items():
        if len(t)>1:
            require(len({p for _,p in t})==len(t))
            risk+=1
    for modes in simple.values():
        a,b=(modes[k]for k in ('draw','sorted'))
        require(a[0]==b[0]and a[1]!=b[1] and a[2]!=b[2])
        different+=1
    require(pins==2304 and different==96)
    print(json.dumps(dict(snapshots=pins,distinct_images=len(byimage),distinct_image_traces=sum(map(len,byimage.values())),
         images_with_multiple_traces=risk,same_image_different_order_full=different,
         different_trace_pins_full=different,additional_bytes_per_expected_pin=32),indent=2))
if __name__=='__main__':test()
