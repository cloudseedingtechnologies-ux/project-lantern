"""Post hoc, paired proof option. This module has no access to producer
prefixes or reference answers. Input is the sealed Desktop bank and a query."""
from fractions import Fraction
from math import gcd
from collections import defaultdict
def need(t,s):
    if not t:raise ValueError(s)
def available(st):
    return (st.side.paired and len(st.pairs)*2==len(st.keys)
            and len(st.side.deltas)==len(st.pairs) and
            all(st.m[i]==st.m[j] for i,j in st.pairs))
def select(vectors,rows,stats):
    # Each pivot represents the normalized row of a left-inverse. The source
    # vectors here are the restrictions of moment columns to active pairs.
    n=len(rows);used=[];basis={}
    for slot,x in vectors:
        stats['blocks_considered']+=1
        tmp=[Fraction(x.get(i,0)) for i in rows]
        co=[Fraction(0)]*n;co[len(used)]=Fraction(1)
        for j in range(n):
            a=tmp[j]
            if not a:continue
            if j in basis:
                y,z=basis[j]
                tmp=[b-a*c for b,c in zip(tmp,y)]
                co=[b-a*c for b,c in zip(co,z)]
            else:
                basis[j]=([v/a for v in tmp],[v/a for v in co]);used.append(slot)
                break
        if len(used)==n:break
    if len(used)!=n:return None
    for j in range(n-1,-1,-1):
        co=basis[j][1]
        for k in range(j):
            x,z=basis[k]
            if x[j]:
                basis[k]=x,[t-x[j]*u for t,u in zip(z,co)]
    return used,[basis[j][1] for j in range(n)]
def plan(L,st):
    need(available(st),'paired geometry')
    if st.columns is None:L.standard_columns(st)
    # A key-only preparation. Size of groups is the number of still free
    # differential rows that contain a given signed minor feature.
    positions={i:(k,1) for k,(i,j) in enumerate(st.pairs)}
    positions.update({j:(k,-1) for k,(i,j) in enumerate(st.pairs)})
    columns=[];groups=defaultdict(list);supp=defaultdict(set)
    work=dict(features=len(st.columns),physical_nonzeros=0,difference_nonzeros=0,blocks_considered=0)
    for slot,col in enumerate(st.columns):
        u=defaultdict(int)
        for i,v in col:
            k,s=positions[i];u[k]+=s*v
        x={k:v for k,v in u.items() if v};columns.append(x)
        work['physical_nonzeros']+=len(col);work['difference_nonzeros']+=len(x)
        if not x:continue
        group=-1 if slot<84 else (slot-84)%183
        groups[group].append((slot,x));supp[group].update(x)
    major=L.powers(6);minor=L.powers(4)
    def order(e):
        k=e[0]
        return sum(major[k] if k<84 else minor[(k-84)//183]),k
    for v in groups.values():v.sort(key=order)
    left=set(range(len(st.pairs)));blocks=[]
    while left:
        candidates=[(len(ss&left),g<61,g) for g,ss in supp.items()
                    if 0<len(ss&left)<=len(groups[g])]
        for n,_,g in sorted(candidates):
            rows=sorted(left & supp[g])
            info=select(groups[g],rows,work)
            if info is None:continue
            slots,inverse=info
            blocks.append((rows,slots,inverse))
            left.difference_update(rows)
            break
        else:break
    work.update(rank_covered=sum(len(x[1]) for x in blocks),remaining=len(left),
                blocks=[len(a) for a,b,c in blocks])
    return columns,blocks,work
def propose(st,x,info):
    columns,blocks,work=info
    if work['remaining']:return None,'incomplete basis'
    a=[x.R[i]-x.R[j] for i,j in st.pairs]
    support=[];co=[];unit=1<<35
    # Later columns can affect earlier rows. Solve in reverse. Each block
    # rounds its own rational coefficients after subtracting later terms.
    for rr,ss,inv in reversed(blocks):
        v=[round(sum(inv[i][j]*a[r] for i,r in enumerate(rr))/unit) for j in range(len(ss))]
        for slot,t in zip(ss,v,strict=True):
            if not t:continue
            support.append(slot);co.append(t)
            for k,y in columns[slot].items():a[k]-=unit*t*y
    return [support,co],'complete'
def bounds(t,q):
    a,b=t
    return max(0,a-q,q-b)**2,max((a-q)**2,(b-q)**2)
def distance(box,z,w):
    v=[bounds(ab,h*w) for ab,h in zip(box,z,strict=True)]
    return sum(q[0] for q in v),sum(q[1] for q in v)
def proof(L,st,x,packet):
    need(available(st),'paired block identity')
    ids,co=packet
    need(type(ids)==type(co)==list and len(ids)==len(co)<=len(st.pairs)<=256 and
         all(type(i)==int and 0<=i<6489 for i in ids) and len(set(ids))==len(ids)
         and all(type(t)==int and t for t in co),'sparse integers')
    peak=max((abs(t).bit_length() for t in co),default=0)
    # The original lane check and up to 62 signed magnitude bits are mandatory.
    if peak>62:return dict(status='wide coefficient',bits=peak)
    if st.columns is None:L.standard_columns(st)
    residual,H=st.residual(x,ids,co)
    H=list(H)
    eps=st.n*L.E
    for (i,j),v in zip(st.pairs,st.side.deltas,strict=True):
        need(0<=v<=128,'signed unit')
        if v:H[(v-1)%64]+=st.m[j]*residual[j]*(1 if v<=64 else -1)
        eps+=st.m[i]*abs(residual[i]-residual[j])
    # H now includes the known contribution of every pair sum.
    B=16*eps
    d0=x.D-st.n*L.E;d1=x.D+st.n*L.E
    need(d0>0,'positive denominator')
    width=16*d0*d1
    box=[];answer=[]
    for b in H:
        lo=min((b-B)*d for d in (d0,d1));hi=max((b+B)*d for d in (d0,d1))
        z=L.cast(lo,width)
        if L.cast(hi,width)!=z:return dict(status='rounding overlap',bits=peak,charge=B)
        answer.append(z);box.append((lo*L.S,hi*L.S))
    norm=distance(box,[0]*64,width)
    old=distance(box,x.Z,width)
    proposed=distance(box,answer,width)
    if 100*old[0]<=norm[1] or 40000*proposed[1]>norm[0]:
        return dict(status='decision unresolved',bits=peak,charge=B)
    return dict(status='proved',bits=peak,charge=B,hex=L.payload(answer))
