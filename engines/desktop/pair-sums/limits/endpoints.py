"""Optional 1- or 9-byte record for already-coded streams. This is a
full-information fallback on streams where it succeeds. No query labels.
"""
from pathlib import Path
import sys,math
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import lantern as R
from functools import lru_cache
S=1<<133
Q=1<<256
def need(cond,msg):
    if not cond:raise ValueError(msg)
@lru_cache(None)
def extremes(bits):
    need(bits in (3,4),'centroid domain')
    levels=[]
    for index in range(1<<bits):
        vals=sorted((a for a in range(-16,17) if R.index(a,bits)==index),key=abs)
        need(vals and len(set(map(abs,vals)))==len(vals),'ambiguous code extremum')
        levels.append((vals[0],vals[-1]))
    return levels
def coded_indices(st):
    return [i for i,_ in st.pairs] if st.side.paired else list(range(len(st.m)))
def bins(st):
    h=st.side
    need(type(h) in (R.Half,R.Projection) and h.bits in (3,4),'unsupported encoding')
    table=extremes(h.bits)
    for b in h.codes:
        need(len(b)==8*h.bits,'wrong width')
        word=int.from_bytes(b,'little')
        yield tuple(table[(word>>(j*h.bits))%len(table)] for j in range(64))
def seal(rows,st):
    """Derive alongside the base state at preparation. Use the same orientation."""
    canon=sorted(rows,key=lambda t:(t[2],t[0],t[1],t[3]))
    flags=[3]*64
    for i,rank in zip(coded_indices(st),bins(st),strict=True):
        v=canon[i][2]
        for j,(l,h) in enumerate(rank):
            flags[j]&=(1 if l==v[j] else 0)|(2 if h==v[j] else 0)
    if not all(flags):return b'\x00'
    packet=b'\x01'+sum(int(bit==2)<<j for j,bit in enumerate(flags)).to_bytes(8,'little')
    need(decode(packet,st)==[list(t[2]) for t in canon],'roundtrip')
    return packet
def decode(packet,st):
    if packet==b'\x00':return None
    need(len(packet)==9 and packet[0]==1,'bad endpoint flags')
    sides=int.from_bytes(packet[1:],'little')
    rows=[None]*len(st.m)
    for i,rank in zip(coded_indices(st),bins(st),strict=True):
        rows[i]=[x[(sides>>j)&1] for j,x in enumerate(rank)]
    if st.side.paired:
        from mass import symbol
        for (i,j),t in zip(st.pairs,st.side.deltas,strict=True):
            rows[j]=[a-b for a,b in zip(symbol(t),rows[i],strict=True)]
    need(all(len(v)==64 and max(map(abs,v))<=16 for v in rows),'bad decoded row')
    return rows
def verify_tag(rows,st,packet):
    # An authoritative stream seal must bind the extra packet at preparation.
    need(seal(rows,st)==packet,'false endpoint declaration')

@lru_cache(None)
def exponential(t):
    """Direct signed Taylor-96 with absolute tail <= 2 times next term."""
    need(type(t) is int and -768<=t<=768,'tick')
    den=top=term=1
    for k in range(1,97):
        term*=t
        top=top*256*k+term
        den*=256*k
    main=top*256*97;den*=256*97
    tail=2*abs(term*t)
    lo=Q*(main-tail)//den
    hi=-(-(Q*(main+tail))//den)
    need(0<lo<=hi and hi-lo<=2,'exponential bounds')
    return lo,hi
def attention(st,qs,vs):
    _,u,d=qs
    g=qs[0][-1]
    h={}
    for ((a,b),m,row) in zip(st.keys,st.m,vs,strict=True):
        t=8*sum(y*z for y,z in zip(a,u,strict=True))+g*sum(z*d[j] for j,z in b)
        q=h.setdefault(t,[0]*65)
        q[0]+=m
        for j,v in enumerate(row):q[1+j]+=m*v
    lo=[0]*65;hi=[0]*65
    for t,vec in h.items():
        a,b=exponential(t)
        for j,v in enumerate(vec):
            lo[j]+=min(a*v,b*v);hi[j]+=max(a*v,b*v)
    need(lo[0]>0,'strictly positive mass')
    return tuple(zip(lo,hi,strict=True))
def magsq(x,y):
    need(x<=y,'interval')
    return 0 if x<=0<=y else min(x*x,y*y),max(x*x,y*y)
def grade(box,z,p):
    low,high=box[0]
    e=f=v=w=0
    for (a,b),t in zip(box[1:],z,strict=True):
        l,h=magsq(a*S,b*S);v+=l;w+=h
        r,s=16*low*t,16*high*t
        l,h=magsq(a*S-max(r,s),b*S-min(r,s));e+=l;f+=h
    return 'PASS' if p*p*f<=v else 'MISS' if p*p*e>w else 'HOLD'
def exact_round(box):
    low,high=box[0]
    ans=[]
    for a,b in box[1:]:
        l=R.cast(a,16*(low if a<0 else high))
        h=R.cast(b,16*(high if b<0 else low))
        if l!=h:return None
        ans.append(l)
    return tuple(ans)
def fallback(st,question,previous,packet):
    if previous['hex'] is not None:return 'prior',previous['hex']
    vs=decode(packet,st)
    if vs is None:return 'no_exact_rows',None
    q=attention(st,question,vs)
    old=R.readhex(previous['old_hex'])
    state=grade(q,old,10)
    if state=='PASS':return 'retained',previous['old_hex']
    if state=='MISS':
        proposed=exact_round(q)
        if proposed and grade(q,proposed,200)=='PASS' and grade(q,proposed,10)=='PASS':
            return 'replaced',R.payload(proposed)
    return 'undecided',None
