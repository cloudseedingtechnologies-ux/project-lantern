from pathlib import Path
import csv,runpy,hashlib,json,sys,io,struct
from functools import lru_cache
R=Path(__file__).resolve().parent
P=R/'previous'
D=runpy.run_path(str(R/'challenges.py'))
A=runpy.run_path(str(P/'serve.py'))
C=A['C']; W=A['W']; need=A['need'];H=A['H']
quick=runpy.run_path(str(R/'rapid/rapid.py'))['get']
def put(name,b):
    p=R/'results'/name
    if '--record'in sys.argv:
        with p.open('xb')as f:f.write(b)
    need(p.read_bytes()==b,name)
def tab(name,rows):put(name,A['table'](rows))
def dump(name,obj):put(name,(json.dumps(obj,sort_keys=True,indent=2)+'\n').encode())
def read(name):return list(csv.DictReader((R/name).read_text().splitlines()))
@lru_cache(maxsize=6)
def source(p):
    gen,table=C['source'](D['source'](p))
    data=(P/'compact'/(p+'.bin') if p in D['OLD'] else R/'results'/(p+'.bin')).read_bytes()
    info=json.loads((R/'results/pins.json').read_bytes())[p]
    need(info['gen']==gen.hex(),'gen')
    pin=bytes.fromhex(info['pin'])
    C['bind'](data,gen,pin)
    return data,gen,pin,[v for g in table for v in g]
def loads(data,x):
    i=x//32;a=struct.unpack_from('<H',data,40+2*i)[0];b=struct.unpack_from('<H',data,42+2*i)[0]&32767 if i<95 else len(data)-232
    return 2+2*(i<95)+b-(a&32767)-3*(a>>15)
def main():
    pins={}
    for p in D['OLD']+D['NEW']:
        d,table=C['source'](D['source'](p))
        b,_=C['encode'](d,table)
        if p in D['OLD']:need(b==(P/'compact'/(p+'.bin')).read_bytes(),'old panel')
        else:put(p+'.bin',b)
        truth=[v for g in table for v in g];cnt=sum(x[0]=='YES'for x in truth)
        tot0=tot1=0
        for x,ref in enumerate(truth):
            orig,cost=C['get'](b,x);new=quick(b,x)
            need(new==orig==ref and W._read(W._slot(*new))==new,(p,x))
            tot0+=cost[-1];tot1+=loads(b,x)
        test=0
        for bad in [0,9,34,40,232,len(b)-1,-1,-2]:
            a=bytearray(b);g=bytearray(d);k=bytearray(H(b))
            if bad==-1:k[0]^=1
            elif bad==-2:g[-1]^=1
            else:a[bad]^=1
            try:C['bind'](bytes(a),bytes(g),bytes(k))
            except ValueError:test+=1
            else:raise ValueError('unchallenged')
        pins[p]=dict(gen=d.hex(),pin=H(b).hex(),wire=len(b),YES=cnt,excluded=3072-cnt,
                    prior_fields=tot0,rapid_fields=tot1,controls=test)
        print(p,len(b),cnt,tot0,tot1,flush=True)
    dump('pins.json',pins)
if __name__=='__main__':main()
