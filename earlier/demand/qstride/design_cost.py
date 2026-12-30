"""Conservative separate arithmetic estimate for offline structural wiring selection."""
from pathlib import Path
from collections import Counter,defaultdict
import hashlib,json,sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import common

def design():
    c=Counter()
    n=common.SLOTS
    pairs=defaultdict(list)
    for m in range(1,17):
        for t in range(2,257):
            pairs[m*t].append(m-1)
            c.update(Mult=1)
    h=[0]*16
    slots={}
    maximum=0
    for i in range(1,n+1):
        chosen=None
        value=None
        w=[1<<(255-x)for x in h]
        c.update(Sub=16,LShift=16)
        for k,row in pairs.items():
            z=sum(w[j] for j in row)
            c['Add']+=len(row)
            maximum=max(maximum,z.bit_length())
            if value is not None:c['Compare']+=1
            if value is None or z>value:
                chosen=k
                value=z
        slots[chosen]=i
        for j in pairs.pop(chosen):
            h[j]+=1
            c['Add']+=1
    layout=bytearray(common.DIR)
    first=set()
    for m in range(1,17):
        for t in range(2,257):
            code=slots.get(m*t)
            c.update(Mult=1,Compare=1)
            if code is None:continue
            c.update(Compare=1)
            if code not in first:
                first.add(code)
                code=-code
                c.update(USub=1)
            b=((m-1)*256+t-1)*4
            layout[b:b+4]=code.to_bytes(4,'little',signed=True)
    common.need(bytes(layout)==(HERE/'slots.bin').read_bytes(),'layout')
    common.need(maximum<512,'weight range')
    price=sum(v*common.gate.PRICE[k] for k,v in c.items())
    return dict(credits=price,unit_counts=c,maximum=maximum,layout=hashlib.sha256(layout).hexdigest())


if __name__=='__main__':
    print(json.dumps(design(),sort_keys=True,indent=2))
