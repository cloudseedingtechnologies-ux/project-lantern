"""Fixed 16 by 257 scalar grid. One public, reproducible image and streaming loader."""
import sys,struct
from pathlib import Path
D=Path(__file__).resolve().parents[1]/'demand6'
sys.path[:0]=[str(D),str(D/'kit')]
import branch,compact
STEP=1328
ROW=160
PAIRS=STEP+16*ROW
SIZE=PAIRS+956*64
INIT=16616
UNIT=1<<250
def need(x,t):
    if not x:raise ValueError(t)
def grid():
    # Fixed shape, no input or numerical weights. First split with smallest q.
    a=[0]*2049
    for q in range(1,17):
        for k in range(1,129):
            t=q*k
            if not a[t]:a[t]=q
    rank=[0]*2049
    out=bytearray()
    i=0
    for t in range(1,2049):
        q=a[t]
        if q:
            rank[t]=i
            i+=1
            u=(t//q//2)*q
            out.extend(struct.pack('<HHH',t,u,t-u))
    directory=bytearray()
    for q in range(1,17):
        for first in (1,65):
            w=0
            for j in range(64):w|=rank[(first+j)*q]<<(10*j)
            directory.extend(w.to_bytes(80,'little'))
    need(i==956 and len(directory)==2560,'grid')
    return out,directory
def build():
    graph,directory=grid()
    public=bytearray(compact.step_bytes())
    public.extend(directory)
    a=int.from_bytes(public[:83],'little')>>382
    b=(1<<548)//(a+1)
    live=[None]*1025
    for t,u,v in struct.iter_unpack('<HHH',graph):
        if t==1:x,y=a,b
        else:
            h,l=live[u]
            m,n=live[v]
            x=(h*m)>>274
            y=(l*n)>>274
        if t<=1024:live[t]=x,y
        public.extend((x>>24).to_bytes(32,'little'))
        public.extend((y>>24).to_bytes(32,'little'))
    need(len(public)==SIZE==65072,'public')
    return bytes(public)
def receive(archived=None):
    data=build()
    if archived is not None:need(type(archived)is bytes and archived==data,'public binding')
    return data
def load(data,q,keys,charge=None):
    # keys are occupied magnitudes 1..128. A 512-bit pair is one 64-byte public item.
    if charge is None:
        place=abs(q)-1
        neg=q<0
    else:
        place=charge.op('abs',q)-1
        neg=charge.op('Lt',q,0)
        charge.fetch(83)
    inc=int.from_bytes(data[83*place:83*(place+1)],'little')
    first=STEP+ROW*place
    lanes=[]
    for j in (first,first+80):
        if charge is not None:charge.fetch(80)
        lanes.append(int.from_bytes(data[j:j+80],'little'))
    weights=[None]*257
    weights[128]=UNIT
    for i in keys:
        if charge is not None:charge.fetch(64)
        p=i-1
        start=PAIRS+64*((lanes[p>>6]>>(10*(p&63)))&1023)
        weights[128+i]=int.from_bytes(data[start:start+32],'little')
        weights[128-i]=int.from_bytes(data[start+32:start+64],'little')
    if neg:weights.reverse()
    return inc,neg,weights
