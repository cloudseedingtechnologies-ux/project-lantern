"""Exact key-average dictionary within the same 64-byte packet. No query data.
One fixed stream tag selects sparse key totals, repeated integer directions or
a signed table of sparse integer means. An unavailable table is explicit.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import factor as F
from factor import S,E,K,R,need,CAP
def chars(g,raw):
    seen={};labels=[]
    for (_,m),row in zip(g,raw,strict=True):
        if any(x%m for x in row):return None
        mean=tuple(x//m for x in row)
        if not any(mean):labels.append(0);continue
        sign=1 if next(x for x in mean if x)>0 else -1
        key=tuple(sign*x for x in mean)
        ix=seen.setdefault(key,len(seen))
        if ix>=255:return None
        labels.append(1+2*ix+int(sign<0))
    return list(seen),labels

def pack(vals,b):
    need(all(type(x) is int and 0<=x<1<<b for x in vals),'symbol')
    return sum(x<<(b*i) for i,x in enumerate(vals)).to_bytes((b*len(vals)+7)//8,'little')

def take(packet,pos,n,b):
    end=pos+(n*b+7)//8
    need(pos<end<=len(packet),'missing symbols')
    word=int.from_bytes(packet[pos:end],'little')
    need(word>>(n*b)==0,'nonzero pad')
    return [(word>>(b*i))% (1<<b) for i in range(n)],end

def encode(g,totals):
    result=chars(g,totals)
    if result is None:return None
    table,labels=result
    if not table:return None
    packet=bytearray([4,len(table)])
    for key in table:
        entries=[(j<<6)|F.zig(x) for j,x in enumerate(key) if x]
        packet.append(len(entries))
        packet+=pack(entries,12)
    packet+=pack(labels,(2*len(table)).bit_length())
    return bytes(packet)

def choose(st,keys,raw):
    first=F.best(st,keys,raw)
    second=encode(keys,raw)
    return first if second is None or len(first)<=len(second) else second

def decode(st,packet):
    need(type(packet)==bytes and 1<=len(packet)<=CAP,'packet cap')
    if packet[0]!=4:return F.decode(st,packet)
    _,g=S.keys(st);base=len(g)
    need(len(packet)>=3 and 1<=packet[1]<=base,'dictionary size')
    entries=packet[1];table=[];pos=2
    for i in range(entries):
        need(pos<len(packet) and 0<packet[pos]<=64,'lane count')
        values,pos=take(packet,pos+1,packet[pos],12)
        row=[0]*64
        previous=-1
        for v in values:
            j,x=divmod(v,64)
            need(previous<j and 1<=x<=32,'impossible mean')
            previous=j;row[j]=F.inv(x)
        table.append(row)
    ids,end=take(packet,pos,base,(2*entries).bit_length())
    need(end==len(packet),'unused symbols')
    raw=[]
    for ix,(_,m) in zip(ids,g,strict=True):
        need(ix<=2*entries,'invalid reference')
        v=([0]*64 if not ix else [x*(m if ix%2 else -m) for x in table[(ix-1)//2]])
        raw.append(v)
    need(encode(g,raw)==packet and [sum(col) for col in zip(*raw,strict=True)]==st.U,'dictionary binding')
    return [(k,m,tuple(v)) for (k,m),v in zip(g,raw,strict=True)]

def seal(rs,st):
    g,raw=F.exact(rs,st)
    frame=choose(st,g,raw)
    if len(frame)>CAP:return b'\0'
    need(decode(st,frame)==[(k,m,tuple(v)) for (k,m),v in zip(g,raw,strict=True)],'decode disagreement')
    return frame
def verify(rs,st,packet):
    need(seal(rs,st)==packet,'wrong packet for these inputs')
def answer(st,q,r,packet):
    if r['hex'] is not None:return 'prior',r['hex']
    data=decode(st,packet)
    if data is None:return 'HOLD',None
    box=K.box(data,q)
    status=E.grade(box,R.readhex(r['old_hex']),10)
    if status=='PASS':return 'retained',r['old_hex']
    if status=='MISS':
        proposal=E.exact_round(box)
        if proposal and E.grade(box,proposal,200)=='PASS' and E.grade(box,proposal,10)=='PASS':
            return 'replaced',R.payload(proposal)
    return 'HOLD',None
