"""Optional exact per-key totals. Mixed radix uses 1..13 bytes including the disabled sentinel.
The committed choices must be computed and checked at preparation from authoritative rows.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import endpoints as E
from endpoints import R,need
from mass import symbol

def predict(st):
    """Candidates per coordinate over the grouped keys. No V table, query or output."""
    idmap={}
    groups=[]
    physical=[]
    for key in st.keys:
        j=idmap.setdefault(key,len(idmap))
        if j==len(groups):groups.append([key,0,[0]*64,[0]*64])
        physical.append(j)
    for i,g in enumerate(physical):groups[g][1]+=st.m[i]
    def add(i,values,other=None):
        _,_,lo,hi=groups[physical[i]]
        w=st.m[i]
        for j,(x,y) in enumerate(values):
            if other is not None:x,y=other[j]-x,other[j]-y
            lo[j]+=w*x;hi[j]+=w*y
    if st.side.paired:
        for (i,j),lowhigh,t in zip(st.pairs,E.bins(st),st.side.deltas,strict=True):
            add(i,lowhigh)
            add(j,lowhigh,symbol(t))
    else:
        for i,lowhigh in enumerate(E.bins(st)):add(i,lowhigh)
    masses=tuple(p[1] for p in groups)
    candidates=[]
    for j,total in enumerate(st.U):
        col=[]
        for k in (2,3):
            guess=tuple(row[k][j] for row in groups)
            if (sum(guess)==total and all(abs(q)<=16*m for q,m in zip(guess,masses,strict=True))
                   and guess not in col):col.append(guess)
        if all((m*total)%st.n==0 for m in masses):
            flat=tuple(m*total//st.n for m in masses)
            if flat not in col:col.append(flat)
        candidates.append(col)
    return physical,[(v[0],v[1]) for v in groups],candidates

def seal(rs,st):
    ids,groups,codes=predict(st)
    true=[[0]*64 for _ in groups]
    order=sorted(rs,key=lambda t:(t[2],t[0],t[1],t[3]))
    for i,(a,b,v,m) in enumerate(order):
        need(st.m[i]==m and st.keys[i]==R.key_el((a,b)),'order')
        for j,x in enumerate(v):true[ids[i]][j]+=m*x
    value=0;scale=1
    for exact,choices in zip(zip(*true),codes,strict=True):
        if exact not in choices:return b'\x00'
        value+=scale*choices.index(exact);scale*=len(choices)
    # Reserve integer zero for an explicit refusal. Canonical fixed width
    # on a given eligible summary, including provision for the largest index.
    packet=(value+1).to_bytes((scale.bit_length()+7)//8,'little')
    recovered=decode(st,packet)
    need([list(x[2]) for x in recovered]==true and len(packet)<=13,'round trip')
    return packet

def decode(st,packet):
    if packet==b'\x00':return None
    _,keys,codes=predict(st)
    rank=int.from_bytes(packet,'little')-1
    need(rank>=0,'reserved code')
    scale=1;cols=[]
    for choices in codes:
        need(choices,'empty class')
        rank,digit=divmod(rank,len(choices))
        cols.append(choices[digit]);scale*=len(choices)
    need(rank==0 and (scale.bit_length()+7)//8==len(packet),'bad radix length or value')
    return [(key,m,x) for (key,m),x in zip(keys,zip(*cols),strict=True)]

def box(data,question):
    key,u,v=question
    # The denominator uses the total mass at each key. The numerator already
    # contains the mass, including when the per-key mean is fractional.
    by_score={}
    for (a,b),m,raw in data:
        t=8*R.dot(a,u)+key[-1]*sum(x*v[j] for j,x in b)
        total=by_score.setdefault(t,[0]*65)
        total[0]+=m
        for i,x in enumerate(raw):total[i+1]+=x
    out=[[0,0] for _ in range(65)]
    for t,vals in by_score.items():
        l,h=E.exponential(t)
        for col,x in zip(out,vals,strict=True):
            col[0]+=min(l*x,h*x)
            col[1]+=max(l*x,h*x)
    need(out[0][0]>0,'positive denominator')
    return tuple(map(tuple,out))

def fallback(st,question,previous,packet):
    if previous['hex'] is not None:return 'prior',previous['hex']
    sums=decode(st,packet)
    if sums is None:return 'unsupported',None
    interval=box(sums,question)
    state=E.grade(interval,R.readhex(previous['old_hex']),10)
    if state=='PASS':return 'retained',previous['old_hex']
    if state=='MISS':
        z=E.exact_round(interval)
        if z is not None and E.grade(interval,z,200)=='PASS' and E.grade(interval,z,10)=='PASS':
            return 'replaced',R.payload(z)
    return 'undecided',None
