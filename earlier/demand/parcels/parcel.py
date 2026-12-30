"""Two distinct exact group formats. No query input at setup. Standard library only.
Three is an archival interchange representation. Four is a live Branch packet.
"""
from pathlib import Path
from bisect import bisect_right
from dataclasses import dataclass
import sys,struct
H=Path(__file__).resolve().parent
K=H.parent/'demand6'
sys.path[:0]=[str(K),str(K/'kit')]
import branch
SIZE=15872
BLOCK=512
THREE=3*BLOCK
FOUR=4*BLOCK
def need(test,reason):
    if not test:raise ValueError(reason)
class Put:
    def __init__(self):
        self.bytes=bytearray();self.n=0;self.v=0
    def field(self,w,x):
        need(0<w<=100 and 0<=x<1<<w,'fixed width')
        self.v=(self.v<<w)+x;self.n+=w
        while self.n>=8:
            self.n-=8;self.bytes.append(self.v>>self.n);self.v&=(1<<self.n)-1
    def finish(self,n):
        bits=8*len(self.bytes)+self.n
        need(bits<=8*n,'size')
        if self.n:self.bytes.append(self.v<<(8-self.n))
        return bits,bytes(self.bytes).ljust(n,b'\0')
class Get:
    def __init__(self,data):self.b=data;self.pos=0
    def peek(self,n,extend=False):
        t=self.pos&7;a=self.pos>>3;nbytes=(t+n+7)>>3
        z=self.b[a:a+nbytes]
        if len(z)<nbytes:
            need(extend,'short field');z=z.ljust(nbytes,b'\0')
        return (int.from_bytes(z,'big')>>(8*nbytes-t-n))&((1<<n)-1)
    def field(self,n):
        y=self.peek(n);self.pos+=n;return y
def prefix():
    # Tags 00 and 01 are one full byte each. All other words are symbol ranks.
    end=2<<92
    offsets=[]
    for n in range(1,71):
        l=41+5*n//6
        need(end%(1<<(100-l))==0,'canonical alignment')
        offsets.append(end)
        end+=((256*n+1)**4)<<(100-l)
    need(end<=1<<100,'Kraft')
    return tuple(offsets+[end])
OFF=prefix()
def check(g):
    need(len(g)==257 and sum(row[0]for row in g)==2048,'group length')
    for n,*v in g:
        need(len(v)==4 and type(n)is int and 0<=n<=2048 and
             all(type(x)is int and abs(x)<=128*n for x in v),'group values')
def put_three(g):
    check(g);w=Put()
    for n,*v in g:
        if n==0:w.field(8,0)
        elif n>=71:
            w.field(8,1);w.field(12,n)
            for z in v:w.field(20,z&1048575)
        else:
            r=0
            for z in v:r=r*(256*n+1)+z+128*n
            l=41+5*n//6
            w.field(l,(OFF[n-1]>>(100-l))+r)
    return w.finish(THREE)
def three(raw):return put_three(branch.relay._group(raw))
def unthree(packet):
    need(type(packet)is bytes and len(packet)==THREE,'three-record input')
    d=Get(packet);g=[]
    for _ in range(257):
        u=d.peek(100,True)
        if u<OFF[0]:
            if d.field(8)==0:g.append([0]*5)
            else:
                n=d.field(12);need(71<=n<=2048,'escape count')
                g.append([n]+[(d.field(20)^524288)-524288 for j in range(4)])
        else:
            n=bisect_right(OFF,u)
            need(1<=n<=70,'unused rank')
            l=41+5*n//6
            x=d.field(l)-(OFF[n-1]>>(100-l))
            v=[]
            for _ in range(4):
                x,r=divmod(x,256*n+1)
                v.append(r-128*n)
            need(x==0,'rank overflow')
            g.append([n]+v[::-1])
    check(g)
    need(put_three(g)==(d.pos,packet),'canonical padding')
    return g
def verify_three(raw,packet):
    g=unthree(packet)
    need(g==branch.relay._group(raw),'group mismatch')
    return g

# Four-byte prefix. Byte 0 selects exact dense mode (A1..A4) and page count.
# Byte 1 carries two masks. Bytes 2,3 count ordinary targets and encode target 128.
def dense(g,mask,prop,plans):
    p=Put()
    tags=[]
    for group in plans:
        tags.append(sum(1 for t,a,b in group if t<128)|(128 if group and group[-1][0]==128 else 0))
        for t,a,b in group:
            if t!=128:p.field(7,t)
    for n,*v in g:
        w=n.bit_length()
        p.field(4,w)
        if not w:continue
        p.field(w,n)
        u=w+8
        for x in v:p.field(u,x&((1<<u)-1))
    bits,payload=p.finish(FOUR-4)
    pages=(bits+32+4095)//4096
    wire=bytes([160+pages,mask+16*prop,*tags])+payload
    return 32+bits,wire.ljust(SIZE,b'\0')
def assemble(raw):
    g=branch.relay._group(raw)
    rows=branch._used(g)
    mask,prop=branch._masks(rows);plans=branch._schedule(rows)
    b,p=dense(g,mask,prop,plans)
    l=6+3*sum(map(len,plans))+(101*len(rows)+7)//8
    # The first byte overlaps the low count byte of a sparse header.
    # Use only the dedicated dense image for this experiment.
    return p,dict(bits=b,prior_bytes=l,keys=len(rows),calls=sum(map(len,plans)),mask=mask,prop=prop)
def parse(data,op):
    """On prebound packets only. Field and slot extraction are structural.
    The left parent is the six-bit high field of each seven-bit target.
    Right parent subtraction, two high flags, nonzero tags and widths are paid.
    """
    dec=Get(data)
    dec.pos=32
    plans=[]
    for h in data[2:4]:
        cur=[]
        for _ in range(h&127):
            t=dec.field(7)
            a=t>>1
            b=op('Sub',t,a)
            cur.append((t,a,b))
        if op('NotEq',h&128,0):cur.append((128,64,64))
        plans.append(cur)
    rows=[]
    for k in range(257):
        w=dec.field(4)
        if op('NotEq',w,0):
            n=dec.field(w)
            u=op('Add',w,8)
            sign=1<<(u-1)
            rows.append((k,(n,*[(dec.field(u)^sign)-sign for _ in range(4)])))
    return rows,plans,dec.pos
def primitive(kind,a,b):
    if kind=='NotEq':return a!=b
    if kind=='Add':return a+b
    if kind=='Sub':return a-b
    raise ValueError(kind)
def evaluate(packet,q,op,api):
    # api exposes the *same* trusted scalar functions or their exact charged copies.
    first=packet[:512]
    mask=first[1]&15;prop=first[1]>>4
    if api['_allzero'](mask):return (0,0,0,0),102,mask,'mask',1
    pages=first[0]&7
    rows,plans,_=parse(first+packet[512:512*pages],op)
    inc,neg=api['_address'](q)
    d,n=api['_low'](inc,neg,True,plans,rows)
    if api['_mark'](d,n):
        return api['_precise'](api['_high'](inc,neg,rows)),498,mask,'marked',pages
    x,v=api['_refine'](d,n,inc,neg,rows,mask,prop)
    return x,102,mask,'refined'if v else'ordinary',pages
@dataclass(frozen=True,init=False)
class Four:
    packet:bytes
    def __init__(self,raw,archived_packet=None):
        wire,info=assemble(raw)
        if archived_packet is not None:
            need(type(archived_packet)is bytes and wire==archived_packet,'stored image disagrees with original')
        object.__setattr__(self,'packet',wire)
    def ask(self,q):
        need(type(q)is int and 1<=abs(q)<=16,'signed query')
        return branch._evaluate(*evaluate(self.packet,q,primitive,vars(branch))[:3])
