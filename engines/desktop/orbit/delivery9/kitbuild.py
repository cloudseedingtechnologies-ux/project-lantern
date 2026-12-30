"""Prepare small kit fixtures from verified originals. No random selection."""
from pathlib import Path
import sys,csv,lzma,json
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'orbit_prior'/'deliver')]
import cohort
from probe import examine
def dump(p,b):
    if not isinstance(b,bytes):b=(json.dumps(b,sort_keys=True,indent=2)+'\n').encode()
    with p.open('xb')as f:f.write(b)
    if p.read_bytes()!=b:raise ValueError(p.name)
def main(root,dst):
    qs={'orb08':(-5,7),'orb14':(7,9),'orb24':(-11,-5),'orb25':(-11,-5),'orb30':(-11,4),'orb31':(-11,4)}
    data={}
    for name in ('ofresh','oext'):
        p=root/name
        with (p/'streams.csv').open() as f,lzma.open(p/'wires.xz','rb')as w:
            for row in csv.DictReader(f):
                i=row['id'];raw=w.read(20480)
                if i in qs or i in ('ext01','ext02'):data[i]=raw
        if name=='oext':
            with lzma.open(p/'decisions.csv.xz','rt')as f:
                for z in csv.DictReader(f):
                    if z['id']in data and z['method']=='Orbit'and z['stopped']:
                        qs.setdefault(z['id'],(int(z['a']),int(z['b'])))
    for _,n,raw,_ in cohort.wires('quest'):
        if n=='c04_hinge':data[n]=raw;qs[n]=(9,-2)
    calls=[]
    for n,raw in sorted(data.items()):
        a,b=qs[n]
        dump(dst/(n+'.bin'),raw)
        for m in (('Frozen','Sign')if n=='c04_hinge'else('Frozen',)):
            c=examine(raw,a,b,m)
            print(n,a,b,c['binding']['route'],c['decision'],c['delivered'],c['credits'],c['signed_exact'])
            pin=n+('-Sign'if m=='Sign'else '')+'.json'
            dump(dst/pin,c['binding'])
            calls.append([n,a,b,m,pin])
    dump(dst/'cases.json',calls)
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
