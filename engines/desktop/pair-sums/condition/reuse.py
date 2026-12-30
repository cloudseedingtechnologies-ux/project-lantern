"""Optional lossless coding conditioned on existing coordinate bins.
Only valid alongside trusted preparation from the original rows. Use verify()
on received packets. Checking width, syntax and totals alone cannot bind values.
"""
from pathlib import Path
from math import comb
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'limits'))
import dictionary as D
from dictionary import S, E, K, R, need, CAP
from mass import symbol

def width(total):
    return ((total-1).bit_length()+7)//8

def rank(sites):
    """Rank increasing positions among subsets of a fixed size, starting at 0."""
    return sum(comb(i, j) for j, i in enumerate(sites, 1))

def unrank(n, k, value):
    need(0 <= k <= n and 0 <= value < comb(n,k), 'subset')
    out=set()
    for j in range(k,0,-1):
        lo,hi=j-1,n
        while hi-lo>1:
            mid=(lo+hi)//2
            if comb(mid,j)<=value: lo=mid
            else: hi=mid
        out.add(lo)
        value-=comb(lo,j)
        n=lo
    need(value==0, 'rank')
    return out

def layout(st):
    """Group by code in first-occurrence order. Within a code rows are value-sorted."""
    b=st.side.bits
    need(b in (3,4), 'coordinate width')
    groups={}
    for row,code in zip(E.coded_indices(st), st.side.codes, strict=True):
        need(len(code)==8*b, 'row width')
        groups.setdefault(code,[]).append(row)
    out=[]
    for code,rows in groups.items():
        word=int.from_bytes(code,'little')
        bins=tuple((word>>(b*j)) & ((1<<b)-1) for j in range(64))
        out.append((bins,sorted(rows)))
    return out

def runs(groups, cuts):
    """Number gaps only within same-code lists, which are known on both sides."""
    out=[]
    gap=0
    for code,idx in groups:
        run=[idx[0]]
        for row in idx[1:]:
            if gap in cuts:
                out.append((code,run))
                run=[]
            run.append(row)
            gap+=1
        out.append((code,run))
    return out

def shape(st, groups, cuts):
    entries=runs(groups,cuts)
    b=st.side.bits
    h=32>>b
    n=sum(codes.count(16//h) for codes,_ in entries)
    return entries,h,n,64*len(entries)-n

def conditional(rs, st):
    """Return required byte count and frame if it fits. No query or label."""
    values=[tuple(t[2]) for t in sorted(rs,key=lambda t:(t[2],t[0],t[1],t[3]))]
    groups=layout(st)
    cuts=[p for p,change in enumerate(
        values[i]!=values[j] for _,ids in groups for i,j in zip(ids,ids[1:])) if change]
    gaps=sum(len(ids)-1 for _,ids in groups)
    entries,h,n,m=shape(st,groups,set(cuts))
    visible=[]
    positive=[]
    central=0
    for codes,idx in entries:
        for code,x in zip(codes,values[idx[0]],strict=True):
            need(R.index(x,st.side.bits)==code, 'coordinate bin')
            if code==16//h:
                if x: positive.append(central)
                central+=1
            if x: visible.append((x-1 if x>0 else x)%h)
    k=len(positive)
    need(len(visible)==m+k, 'occupancy')
    breaks=width(comb(gaps,len(cuts)))
    span=width(comb(n,k)*h**(m+k))
    length=1+(len(S.put(len(cuts)))+breaks if cuts else 0)+len(S.put(k))+span
    if length>CAP: return length,None
    prefix=(b'\x06'+S.put(len(cuts))+rank(cuts).to_bytes(breaks,'little')
            if cuts else b'\x05')
    x=rank(positive)
    for digit in reversed(visible): x=x*h+digit
    packet=prefix+S.put(k)+x.to_bytes(span,'little')
    need(len(packet)==length and unpack(st,packet)==values, 'round trip')
    return length,packet

def unpack(st, packet):
    need(type(packet) is bytes and 2<=len(packet)<=CAP and packet[0] in (5,6), 'tag')
    groups=layout(st)
    pos=1
    cuts=set()
    if packet[0]==6:
        gaps=sum(len(ids)-1 for _,ids in groups)
        q,pos=S.get(packet,pos)
        need(0<q<=gaps,'break count')
        end=pos+width(comb(gaps,q))
        need(end<len(packet), 'truncated break mask')
        cuts=unrank(gaps,q,int.from_bytes(packet[pos:end],'little'))
        pos=end
    entries,h,n,m=shape(st,groups,cuts)
    k,pos=S.get(packet,pos)
    need(k<=n and m+k<=(len(packet)-pos)*8, 'budget')
    span=comb(n,k)*h**(m+k)
    x=int.from_bytes(packet[pos:],'little')
    need(width(span)==len(packet)-pos and x<span, 'unused codes or extra bytes')
    mask,digits=divmod(x,h**(m+k))
    positive=unrank(n,k,mask)
    values=[None]*len(st.m)
    previous={}
    central=0
    for codes,idx in entries:
        vector=[]
        for c in codes:
            if c==16//h:
                filled=central in positive
                central+=1
                if not filled:
                    vector.append(0)
                    continue
            digits,digit=divmod(digits,h)
            vector.append(c*h-16+int(c>=16//h)+digit)
        v=tuple(vector)
        need(codes not in previous or v>previous[codes], 'unordered or repeated run')
        previous[codes]=v
        for i in idx: values[i]=v
    if st.side.paired:
        for (i,j),delta in zip(st.pairs,st.side.deltas,strict=True):
            values[j]=tuple(s-x for s,x in zip(symbol(delta),values[i],strict=True))
    need(values==sorted(values) and all(max(map(abs,v))<=16 for v in values), 'row order or range')
    return values

def decode(st,packet):
    need(type(packet) is bytes and 1<=len(packet)<=CAP, 'budget')
    if packet[0]<=4: return D.decode(st,packet)
    values=unpack(st,packet)
    ids,g=S.keys(st)
    raw=[[0]*64 for _ in g]
    for v,m,j in zip(values,st.m,ids,strict=True):
        for a,y in enumerate(v): raw[j][a]+=m*y
    need([sum(k) for k in zip(*raw,strict=True)]==st.U, 'wrong total')
    return [(key,m,tuple(row)) for (key,m),row in zip(g,raw,strict=True)]

def costs(rs,st):
    g,t=D.F.exact(rs,st)
    return dict(dictionary=len(D.choose(st,g,t)),conditional=conditional(rs,st)[0])

def seal(rs,st):
    g,t=D.F.exact(rs,st)
    old=D.choose(st,g,t)
    size,new=conditional(rs,st)
    if min(size,len(old))>CAP: return b'\0'
    packet=old if len(old)<=size else new
    expected=[(key,m,tuple(v)) for (key,m),v in zip(g,t,strict=True)]
    need(decode(st,packet)==expected, 'exact key totals')
    return packet

def verify(rs,st,packet):
    need(type(packet) is bytes and packet==seal(rs,st), 'declaration differs from preparation')

def answer(st,q,r,packet):
    if r['hex'] is not None: return 'prior',r['hex']
    data=decode(st,packet)
    if data is None: return 'HOLD',None
    box=K.box(data,q)
    verdict=E.grade(box,R.readhex(r['old_hex']),10)
    if verdict=='PASS': return 'retained',r['old_hex']
    if verdict=='MISS':
        z=E.exact_round(box)
        if z and E.grade(box,z,200)=='PASS' and E.grade(box,z,10)=='PASS':
            return 'replaced',R.payload(z)
    return 'HOLD',None
