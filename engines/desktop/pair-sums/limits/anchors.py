"""Optional exact key reconstruction using identifiable keys in existing D64 slots.
Choose only from canonical state. The small record must be bound at trusted preparation.
"""
from pathlib import Path
import sys,math
sys.path.insert(0,str(Path(__file__).resolve().parent))
import keysum as K
from endpoints import R,need
import endpoints as E

def encode(z):
    need(type(z)==int and 0<=z<=3**64,'record range')
    out=bytearray()
    while z>=128:out.append(128|(z%128));z>>=7
    return bytes(out)+bytes([z])
def number(packet):
    need(type(packet) is bytes and 0<len(packet)<=15,'record length')
    x=sum((y%128)<<(7*i) for i,y in enumerate(packet))
    need(encode(x)==packet,'noncanonical or truncated record')
    return x

def fixed(st):
    """One physical-key group per nonzero signed sparse axis, or skip."""
    keys=list(dict.fromkeys(st.keys))
    sites={}
    for g,(_,sparse) in enumerate(keys):
        for j,t in sparse:
            tag=j+(61 if t>0 else 122)
            value=abs(t)*(2 if abs(t)==4 else 1)
            sites.setdefault(tag,[]).append((g,value))
    chosen={}
    for slot,groups in sorted(sites.items()):
        if len(groups)!=1:continue
        g,coeff=groups[0]
        if g not in chosen:chosen[g]=(84+slot,coeff)
    return chosen

def prepare(st):
    groups={}
    ids=[groups.setdefault(key,len(groups)) for key in st.keys]
    weights=[0]*len(groups)
    for i,m in zip(ids,st.m,strict=True):weights[i]+=m
    keys=list(zip(groups,weights,strict=True))
    known=fixed(st)
    anchors={}
    for g,(tag,k) in known.items():
        mass,*words=R.unpack(st.blobs[tag],65)
        need(mass==k*keys[g][1] and all(x%k==0 for x in words),'axis witness')
        anchors[g]=[x//k for x in words]
        need(all(abs(v)<=16*keys[g][1] for v in anchors[g]),'range')
    masses=[m for _,m in keys]
    open_weight=sum(m for j,m in enumerate(masses) if j not in anchors)
    estimates=[[[0]*64 for _ in range(2)] for _ in keys]
    def fill(row,vals,other=None):
        h,l=estimates[ids[row]]
        for j,(x,y) in enumerate(vals):
            h[j]+=st.m[row]*((other[j]-x) if other is not None else x)
            l[j]+=st.m[row]*((other[j]-y) if other is not None else y)
    if st.side.paired:
        for (i,j),bins,z in zip(st.pairs,E.bins(st),st.side.deltas,strict=True):
            fill(i,bins)
            fill(j,bins,K.symbol(z))
    else:
        for i,bins in enumerate(E.bins(st)):fill(i,bins)
    plans=[]
    for j,u in enumerate(st.U):
        col=[]
        for i in range(2):
            a=tuple(anchors[g][j] if g in anchors else x[i][j] for g,x in enumerate(estimates))
            if sum(a)==u and all(abs(y)<=16*m for y,m in zip(a,masses,strict=True)) and a not in col:col.append(a)
        rest=u-sum(x[j] for x in anchors.values())
        if not open_weight or all((m*rest)%open_weight==0 for g,m in enumerate(masses) if g not in anchors):
            flat=tuple(anchors[g][j] if g in anchors else m*rest//open_weight for g,m in enumerate(masses))
            if sum(flat)==u and flat not in col:col.append(flat)
        plans.append(col)
    return ids,keys,plans,known

def seal(rs,st):
    ids,keys,plans,known=prepare(st)
    truth=[[0]*64 for _ in keys]
    for i,(a,b,v,m) in enumerate(sorted(rs,key=lambda t:(t[2],t[0],t[1],t[3]))):
        need(st.keys[i]==R.key_el((a,b)) and st.m[i]==m,'state')
        for j,t in enumerate(v):truth[ids[i]][j]+=m*t
    val=0;scale=1
    for values,candidates in zip(zip(*truth),plans,strict=True):
        if values not in candidates:return b'\x00'
        val+=scale*candidates.index(values)
        scale*=len(candidates)
    return encode(val+1)

def decode(st,packet):
    rank=number(packet)-1
    if rank<0:return None
    _,keys,options,_=prepare(st)
    cols=[]
    for col in options:
        need(col,'no valid reconstruction')
        rank,d=divmod(rank,len(col))
        cols.append(col[d])
    need(rank==0,'no remaining digits')
    return [(a,m,x) for (a,m),x in zip(keys,zip(*cols),strict=True)]

def verify(rs,st,packet):
    need(seal(rs,st)==packet,'unbound declaration')

def answer(st,question,previous,packet):
    if previous['hex'] is not None:return 'prior',previous['hex']
    data=decode(st,packet)
    if data is None:return 'ineligible',None
    intervals=K.box(data,question)
    orig=E.grade(intervals,R.readhex(previous['old_hex']),10)
    if orig=='PASS':return 'retained',previous['old_hex']
    if orig=='MISS':
        z=E.exact_round(intervals)
        if z is not None and E.grade(intervals,z,200)=='PASS' and E.grade(intervals,z,10)=='PASS':
            return 'replaced',R.payload(z)
    return 'undecided',None
