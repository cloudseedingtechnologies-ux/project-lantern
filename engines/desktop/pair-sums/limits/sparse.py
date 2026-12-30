"""Optional exact sparse aggregate fallback. At most 64 bytes per stream.
A 0 byte disables the method. Every packet must be derived or rechecked from the
actual sealed rows. The record is independent of the future query and its result.
"""
from pathlib import Path
import sys,math
sys.path.insert(0,str(Path(__file__).resolve().parent))
from anchors import E,K,need,R
CAP=64

def put(v):
    need(type(v)==int and 0<=v<=65536,'unsigned integer')
    a=bytearray()
    while v>=128:
        a.append(128|(v&127));v>>=7
    return bytes(a)+bytes([v])
def get(buf,i):
    first=i;v=0
    for b in (0,7,14):
        need(i<len(buf),'unfinished integer')
        t=buf[i];i+=1
        v|=(t&127)<<b
        if t<128:
            need(put(v)==buf[first:i],'ambiguous integer')
            return v,i
    raise ValueError('wide integer')
def keys(st):
    index={}
    labels=[index.setdefault(k,len(index)) for k in st.keys]
    m=[0]*len(index)
    for a,b in zip(labels,st.m,strict=True):m[a]+=b
    return labels,list(zip(index,m,strict=True))
def midpoint(v,d):
    q,r=divmod(v,d)
    return q+int(2*r>d or (2*r==d and q%2))
def baseline(st,g,tag):
    need(tag in (1,2),'unrecognized packet')
    if tag==1:return [[0]*64 for _ in g]
    return [[midpoint(m*u,st.n) for u in st.U] for k,m in g]

def encode(st,g,exact,tag,limit=CAP):
    words=bytearray([tag]);last=-1
    for gi,((_,m),v) in enumerate(zip(g,exact,strict=True)):
        for j,y in enumerate(v):
            z=y-(midpoint(m*st.U[j],st.n) if tag==2 else 0)
            if z:
                now=64*gi+j
                words+=put(now-last)+put(2*abs(z)-(z<0))
                last=now
                if len(words)>limit:return None
    return bytes(words)
def seal(rows,st,measure=False):
    labels,g=keys(st)
    totals=[[0]*64 for _ in g]
    for i,(x,b,v,m) in enumerate(sorted(rows,key=lambda r:(r[2],r[0],r[1],r[3]))):
        need(R.key_el((x,b))==st.keys[i] and m==st.m[i],'input tie order')
        z=totals[labels[i]]
        for j,t in enumerate(v):z[j]+=m*t
    candidates=[encode(st,g,totals,t,math.inf if measure else CAP) for t in (1,2)]
    valid=[b for b in candidates if b is not None]
    if not valid:return b'\0'
    payload=min(valid,key=lambda b:(len(b),b))
    if len(payload)<=CAP:
        need(decode(st,payload)==[(k,m,tuple(a)) for (k,m),a in zip(g,totals,strict=True)],'closed check')
    return payload
def decode(st,payload):
    need(type(payload) is bytes and 1<=len(payload)<=CAP,'packet length')
    if payload==b'\0':return None
    _,g=keys(st)
    raw=baseline(st,g,payload[0])
    i=1;key=-1
    while i<len(payload):
        delta,i=get(payload,i);z,i=get(payload,i)
        need(delta>0 and z>0 and key+delta<64*len(g),'record index')
        key+=delta
        raw[key//64][key%64]+=(z//2 if z%2==0 else -(z+1)//2)
    need(all(max(map(abs,v))<=16*m for (_,m),v in zip(g,raw,strict=True)),'range')
    need([sum(col) for col in zip(*raw,strict=True)]==st.U,'mass sum')
    need(encode(st,g,raw,payload[0])==payload,'packet encoding')
    return [(key,m,tuple(v)) for (key,m),v in zip(g,raw,strict=True)]
def verify(rows,st,packet):
    need(seal(rows,st)==packet,'not a verified table')
def answer(st,q,prior,packet):
    if prior['hex'] is not None:return 'prior',prior['hex']
    data=decode(st,packet)
    if data is None:return 'HOLD',None
    box=K.box(data,q)
    old=E.grade(box,R.readhex(prior['old_hex']),10)
    if old=='PASS':return 'retained',prior['old_hex']
    if old=='MISS':
        z=E.exact_round(box)
        if z is not None and E.grade(box,z,200)=='PASS' and E.grade(box,z,10)=='PASS':
            return 'replaced',R.payload(z)
    return 'HOLD',None
