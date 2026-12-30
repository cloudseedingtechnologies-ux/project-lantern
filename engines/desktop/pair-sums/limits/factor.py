"""Compressed optional exact key totals for repeated integer directions.
No fitted approximation is accepted in place of a reconstructed total.
"""
import sys,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import sparse as S
from sparse import R,K,E,need,CAP,put,get
def zig(x):
    return 2*abs(x)-(x<0)
def inv(v):
    return -(v+1)//2 if v%2 else v//2
def exact(rs,st):
    labels,g=S.keys(st)
    raw=[[0]*64 for _ in g]
    for i,(a,b,v,m) in enumerate(sorted(rs,key=lambda x:(x[2],x[0],x[1],x[3]))):
        need(R.key_el((a,b))==st.keys[i] and m==st.m[i],'wrong data')
        target=raw[labels[i]]
        for j,t in enumerate(v):target[j]+=m*t
    return g,raw
def table(values):
    groups={};rows=[]
    for i,row in enumerate(values):
        scale=math.gcd(*row)
        if scale==0:continue
        if next(x for x in row if x)<0:scale=-scale
        d=tuple(a//scale for a in row)
        groups.setdefault(d,[]).append((i,scale))
    return groups
def vector(pairs):
    buf=bytearray(put(len(pairs)));last=-1
    for i,x in pairs:
        buf+=put(i-last)+put(zig(x));last=i
    return buf
def read_packet(buf,start,maxlen):
    n,start=get(buf,start)
    need(1<=n<=maxlen,'count')
    out=[];ix=-1
    for _ in range(n):
        d,start=get(buf,start);x,start=get(buf,start)
        need(d>0 and ix+d<maxlen and x!=0,'index')
        ix+=d;out.append((ix,inv(x)))
    return out,start
def compact(values):
    by_direction=table(values)
    out=bytearray([3]);out+=put(len(by_direction))
    for direction,entries in by_direction.items():
        out+=vector([(j,v) for j,v in enumerate(direction) if v])
        out+=vector(entries)
    return bytes(out)
def best(st,g,values):
    return min([compact(values)]+[S.encode(st,g,values,t,math.inf) for t in (1,2)],key=lambda b:(len(b),b))
def seal(rs,st):
    g,values=exact(rs,st)
    payload=best(st,g,values)
    if len(payload)>CAP:return b'\0'
    expected=[(k,m,tuple(v)) for (k,m),v in zip(g,values,strict=True)]
    need(decode(st,payload)==expected,'wrong key totals')
    return payload
def verify(rs,st,packet):
    need(seal(rs,st)==packet,'packet not bound to preparation')
def decode(st,packet):
    need(type(packet) is bytes and 1<=len(packet)<=CAP,'packet width')
    if packet[0]!=3:return S.decode(st,packet)
    _,g=S.keys(st)
    values=[[0]*64 for _ in g]
    used=set()
    n,at=get(packet,1)
    need(n<=len(g),'dictionary length')
    for _ in range(n):
        v,at=read_packet(packet,at,64)
        ids,at=read_packet(packet,at,len(g))
        for i,a in ids:
            need(i not in used,'two directions at one key')
            used.add(i)
            for j,b in v:
                need(abs(a*b)<=16*g[i][1],'outside value range')
                values[i][j]=a*b
    need(at==len(packet) and compact(values)==packet,'trailing or noncanonical')
    need([sum(col) for col in zip(*values,strict=True)]==st.U,'wrong total')
    return [(k,m,tuple(row)) for (k,m),row in zip(g,values,strict=True)]
def deliver(st,question,old,packet):
    if old['hex'] is not None:return 'prior',old['hex']
    data=decode(st,packet)
    if data is None:return 'HOLD',None
    intervals=K.box(data,question)
    verdict=E.grade(intervals,R.readhex(old['old_hex']),10)
    if verdict=='PASS':return 'retained',old['old_hex']
    if verdict=='MISS':
        proposal=E.exact_round(intervals)
        if proposal and E.grade(intervals,proposal,200)=='PASS' and E.grade(intervals,proposal,10)=='PASS':
            return 'replaced',R.payload(proposal)
    return 'HOLD',None
