"""Input contract for EE34. A separately trusted top directory lives in the budget."""
from pathlib import Path
from collections import Counter,OrderedDict
import sys,hashlib,struct,csv,json,os
R=Path(__file__).resolve().parent
P=R.parent/'paired'
sys.path[:0]=[str(P),str(R),str(R.parent/'firefly')]
from cache32 import Q,need,H
import word60 as W,lanecode as L
import service as S
D,LIMIT=S.D,S.LIMIT
def prepare(style):
    raw=bytearray();body=bytearray();top=bytearray();p=0;truth={}
    for r in csv.DictReader((P/'calls.csv').read_text().splitlines()):
        truth[r['name'],int(r['q'])]=r['result'],tuple(int(v,16) for v in r['words'].split())
    frames=(P/'frames.bin').read_bytes()
    for r in csv.DictReader((P/'costs.csv').read_text().splitlines()):
        uid=bytes.fromhex(r['raw']);pk=bytes.fromhex(r['packet'])
        rows=[truth[r['name'],q] for q in Q]
        x,h,d=L.frame(uid,pk,'DuetLocal',rows,style)
        tag=H(b'EE34-SCALAR'+b'DuetLocal'+uid+pk)
        need(L.parse(tag,x,h)==rows and len(x)<=284 and len(x)+32==int(r[style]),'producer')
        if style=='any':
            n=len(x)+32
            need(frames[p:p+n+2]==struct.pack('<H',n)+x+h,'frame')
            p+=n+2
        body+=x;top+=struct.pack('>H32s32s',len(body),tag,h)
        for row in rows:raw+=W._slot(*row).to_bytes(8,'little')
    need((style!='any' or p==len(frames)) and len(top)==6336 and len(raw)==8*3072,'size')
    return bytes(top),bytes(body),bytes(raw)
class Frames:
    def __init__(self,top,body,policy,cap):
        self.c=Counter()
        self.top,self.body,self.policy,self.cells=top,body,policy,cap
        self.map=OrderedDict()
        self.cost=self.used=self.old=self.bits=self.n=0
        need(cap>=S.chunks(284),'capacity')
    def page(self,j,last):
        if self.n%64==0:self.old,self.bits=self.bits,0
        self.n+=1
        reuse=((self.old|self.bits)>>j)&1;self.bits|=1<<j
        end,tag,d=struct.unpack_from('>H32s32s',self.top,66*j)
        start=struct.unpack_from('>H',self.top,66*(j-1))[0] if j else 0
        if j in self.map:
            x=self.map[j];self.map.move_to_end(j)
            self.c['page_hits']+=1
        else:
            x=self.body[start:end]
            self.c['page_reads']+=1;self.c['page_bytes']+=len(x)
            self.cost+=3+(len(x)+63)//64
        rows=L.parse(tag,x,d)
        if j not in self.map and (self.policy=='always' or reuse):
            n=S.chunks(len(x))
            while self.used+n>self.cells:
                _,z=self.map.popitem(last=False);self.used-=S.chunks(len(z));self.c['evicted']+=1
            self.used+=n;self.map[j]=x;self.c['written']+=len(x)
            self.c['peak_cells']=max(self.used,self.c['peak_cells'])
        return b''.join(W._slot(*r).to_bytes(8,'little') for r in rows),None

