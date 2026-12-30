"""Prepare direct integer sums in one grouped-key pass and a bounded weight cache.
Estimates cover numerical operations. Packed decoding, addressing and movement
are separate. CPython objects simulate the schedule and do not fit the layout.
"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'ridge'))
from sparse import r,need
def compress(rows,C):
    need(len(rows)==2048,'size')
    # Two 4096-byte permutation buffers and 514 histogram bytes.
    order=range(2048)
    for axis in (1,0):
        cnt=[0]*257
        for k in order:cnt[rows[k][axis]+128]+=1
        first=0
        for k,n in enumerate(cnt):
            cnt[k]=first;first+=n
        out=[0]*2048
        for k in order:
            x=rows[k][axis]+128
            out[cnt[x]]=k;cnt[x]+=1
        C.update(Add=2048*4+257)
        order=out
    groups=[];before=None
    for k in order:
        x,y,*v=rows[k]
        if (x,y)!=before:
            groups.append([x,y,0,0,0,0,0])
            before=x,y
        group=groups[-1]
        for i,w in enumerate((1,*v),2):group[i]+=w
    C.update(Compare=2*2048,Add=5*2048)
    # x/y: 9 bits each, 12-bit count, four 20-bit signed sums.
    # A 16-byte row suffices. No projected collision is discarded.
    return groups
class Batch:
    def __init__(self,rows,buf,C):
        self.buf=buf;self.C=C
        self.points=compress(rows,C)
        self.table=[None]*512
        self.hit=self.miss=0
    def compute(self,q):
        a,b=q;T=[0]*5
        for x,y,*v in self.points:
            t=a*x+b*y
            slot=t&511
            pair=self.table[slot]
            if pair is None or pair[0]!=t:
                w=r.high(t,self.buf,self.C)
                self.table[slot]=(t,w)
                self.miss+=1
            else:
                w=pair[1];self.hit+=1
            for k,s in enumerate(v):T[k]+=s*w
        n=len(self.points)
        self.C.update(Mult=7*n,Add=6*n,BitAnd=n,Compare=n)
        return T[0],T[1:]
