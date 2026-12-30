"""Dyadic reconstruction using the exact centroids of a 33-symbol partition."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from hybrid import *

def index(x,b):
    h=32>>b
    return (x+16-(x>=h))//h

def level2(i,b):
    h=32>>b;m=1<<(b-1)
    return -32+(2*i+1)*h-1+(i>=m)+(i>m)

@functools.lru_cache(None)
def decode_group(b):
    k={1:8,2:4,3:4,4:2,5:2}[b]
    d=k*b
    T=tuple(pack([level2((i>>(b*j))% (1<<b),b) for j in range(k)]) for i in range(1<<d))
    return T,k,d,(1<<d)-1

class Half(Small):
    widths=(1,2,3,4,5)
    units=2
    @staticmethod
    def encode(v,b):
        ids=[index(x,b) for x in v]
        return (sum(c<<(j*b) for j,c in enumerate(ids)).to_bytes(8*b,'little'),
                [level2(c,b) for c in ids])
    @staticmethod
    def expand(data):
        tab,k,d,mask=decode_group(len(data)//8)
        x=int.from_bytes(data,'little')
        v=0
        for i in range(64//k-1,-1,-1):
            v=(v<<(128*k))+tab[(x>>(d*i))&mask]
        return v
def check():
    for b in Half.widths:
        tab={j:[] for j in range(1<<b)}
        for v in range(-16,17):tab[index(v,b)].append(v)
        for j,a in tab.items():need(2*sum(a)==len(a)*level2(j,b),'wrong center')
        for x in range(-16,17):
            v=[x]*64;z,w=Half.encode(v,b);need(Half.expand(z)==pack(w),'lookup')
        print(b,'numerator of squared error / 132',sum((2*x-level2(index(x,b),b))**2 for x in range(-16,17)))
if __name__=='__main__':
    check()
    pilot(Path(sys.argv[1]),Path(sys.argv[2]),((2,3,4,5),(2,3,4,5)),int(sys.argv[3]),side_class=Half)
