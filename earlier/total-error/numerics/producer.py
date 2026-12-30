"""Synthetic consumer capture. No operations on live benchmark files.
The final cast and deliberate error in every seventh row are part of the experiment."""
from pathlib import Path
import math,struct,sys
from receiver import fixture,n
def fp(x):return struct.unpack('<f',struct.pack('<f',x))[0]
def generate(k):
    s,v,t,u=fixture(k)
    w=[fp(math.exp((x-max(t))/64)) for x in t]
    d=0.;acc=[0.]*64
    for row,m in zip(u,w):
        d=fp(d+m)
        acc=[fp(x+fp((y/64)*m)) for x,y in zip(acc,row)]
    return struct.pack('<64f',*[fp(fp(x/d)+(0.25 if k%7==0 else 0)) for x in acc])
if __name__=='__main__':
    with Path(sys.argv[1]).open('xb') as f:
        for k in range(n):f.write(generate(k))
