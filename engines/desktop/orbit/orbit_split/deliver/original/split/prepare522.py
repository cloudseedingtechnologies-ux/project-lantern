"""Split at 522 bits. Post-score extension, preserving Carry v1. Only high addresses repurpose the jam bytes. All arithmetic is
query-blind at stream sealing in the sense that no future choice of query,
test label, trial accuracy or acceptance vote is available or used.
"""
from pathlib import Path
from collections import Counter
from functools import lru_cache
from math import factorial
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'halo'))
import store as h
import prism
from store import Q,b,need,cost
S=1<<672;MASK=(1<<336)-1

def split_product(x,u,v):
    # floor(x*(u*2^336+v)/2^672), dropping low bits only after carries.
    a=x>>336;b=x&MASK
    return a*u+((a*v+b*u+((b*v)>>336))>>336)
def times(x,k):
    return (((x>>336)*k)<<336)+(x&MASK)*k
def multiplier():
    # Exact positive Taylor sum and its first omitted term times two.
    a=d=1
    for j in range(1,77):
        d*=512*j
        a=a*(512*j)+1
    lo=(a<<672)//d
    hi=(((a*512*77+2)<<672)//(d*512*77))
    need(lo==hi,'ambiguous increment')
    return lo
@lru_cache(1)
def make():
    old=h.make()
    rho=multiplier()
    need(rho>>192==h.coeff(old,1) and split_product(rho,rho>>336,rho&MASK)>>192==h.coeff(old,2),'derived floors')
    data=old[:68850]+rho.to_bytes(85,'little')+old[68850:68911]+old[68850+183:68850+13*61]+bytes(43)
    need(len(data)==69649,'ROM')
    return data
class Prefix:
    """View of Q480 powers in the new ROM. Only two powers are derived."""
    def __init__(self,rom,rho):
        self.rom=rom
        self.small=(None,(rho>>192).to_bytes(61,'little'),(split_product(rho,rho>>336,rho&MASK)>>192).to_bytes(61,'little'))
    def __getitem__(self,k):
        i,rem=divmod(k.start-68850,61)
        need(0<=i<=12 and rem==0 and k.stop==k.start+61,'increment')
        if i in (1,2):return self.small[i]
        start=68935+61*(i-2 if i else 0)
        return self.rom[start:start+61]
def fraction(x,t,f,c):
    """Signed floor by two shifts. Each partial numerator has at most 1023 bits."""
    sh=f+126
    z=min(320,sh)
    # One Euclidean division to produce quotient, another limb product
    # to recover the remainder and a second shifted division. Charge as two
    # divisions even if only the upper part is significant.
    a=x<<z
    high=a//t
    r=a-times(t,high)
    low=r<<(sh-z)
    need(max(a.bit_length(),low.bit_length())<=1023 and high.bit_length()<511 and 0<=r<t,'division')
    c.update(Add=3,Sub=3,Mult=2,FloorDiv=2,LShift=4,RShift=1,BitAnd=1,min=1,wide=16)
    return (high<<(sh-z))+low//t
def powers(rows,q,rho,c):
    # The multipliers run consecutively from the minimum projection.
    # 4097 buckets, 12 bytes each, addressed directly by projection.
    a,bq=q
    T={}
    for x,y,i,j,k,l in rows:
        z=T.setdefault(a*x+bq*y,[0,0,0,0,0])
        z[0]+=1;z[1]+=i;z[2]+=j;z[3]+=k;z[4]+=l
    low=min(T);high=max(T)
    u=rho>>336;v=rho&MASK
    pair=[0]*5
    w=S
    for t in range(low,high+1):
        if t!=low:w=split_product(w,u,v)
        if t in T:
            for j,k in enumerate(T[t]):
                if k:pair[j]+=times(w,k)
    width=high-low;n=5*len(T)
    c.update(Mult=4096,Add=7*2048,Compare=4097+2*2048+width+1,min=2048,max=2048)
    c.update(RShift=1+3*width,BitAnd=1+width,Mult=4*width,Add=3*width,wide=2+11*width)
    # Upper charge for all five dot products, including zero operands.
    c.update(Compare=n,Mult=2*n,Add=2*n,LShift=n,RShift=n,BitAnd=n,wide=7*n)
    need(pair[0]>=S and pair[0].bit_length()<=695 and max(abs(v).bit_length()for v in pair[1:])<=702,'high mass')
    return pair,width,len(T)
def low_plan(rows,picks,buf,c,rho):
    view=Prefix(buf,rho)
    c.update(RShift=6,BitAnd=2,Mult=4,Add=3,wide=15)
    choice,pred,sets,sites=prism.plan(rows,picks,c)
    if choice=='Project':gen=prism.project(rows,view,c,picks);passes=1+len(picks)
    elif choice=='Gather':gen=prism.gram(rows,view,c,picks);passes=6
    else:
        axis=int(choice=='Y')
        passes=3+len({q[axis]for _,q in picks})
        gen=prism.slices(rows,view,c,picks,axis,sets)
    return gen,choice,{'X':1,'Y':2}.get(choice,0),passes,pred
def affine_keys(rows,picks,c):
    if len(picks)<2:return None
    x,y=rows[0][0:2]
    axis=None
    for i,j,*_ in rows:
        u,v=i-x,j-y
        c.update(Sub=2,Compare=2)
        if axis is None:
            if u or v:axis=(u,v)
        else:
            c.update(Mult=2,Compare=1)
            if axis[0]*v!=axis[1]*u:return None
    a,b=axis or (0,0)
    c.update(Mult=len(picks)*2,Add=len(picks),Compare=len(picks)**2)
    return [q[0]*a+q[1]*b for _,q in picks]
def extend(rows,buf,base,reuse=True):
    need(buf==make() and len(base)==15872,'wire')
    c=Counter()
    # Follow the earlier in-place contraction. Count even the overwritten
    # jam work in the estimate so comparisons do not assume a second pass
    # magically costs less. The ten bytes are fully repurposed when flagged.
    out,n=h.pack_base(base,'Fold',c,-1,4)
    hdr=cost(c)
    width=min(64,128//max(1,(n+18)//19));F=min(522,8*width+12);slots=128//width
    need(4<=width<=64 and n<=slots*19,'capacity')
    c.update(Compare=3,Add=2,max=1,min=2,FloorDiv=3,Mult=1)
    picks=[]
    for page in range(12):
        pos=512*page
        out[pos+506]=65 if F==522 and n else width
        out[pos+507:pos+509]=len(picks).to_bytes(2,'little')
        j=0
        for col in range(min(46,544-46*page)):
            at=pos+11*col+10
            if out[at]==255:
                index=page*46+col
                out[at]=16+j
                picks.append((len(picks),Q[index]))
                j+=1
    c.update(Compare=544,Add=3*n,Sub=n,rom=n)
    need(len(picks)==n,'selected')
    mode=passes=0;route='Empty';stats={};spans=[]
    if n:
        rho=int.from_bytes(buf[68850:68935],'little')
        c.update(rom=1)
        if n<=57:
            # Projections shifted by a constant give exactly the same
            # normalized recurrence at every physical row. Store just the
            # projected slope and the ordinal of an earlier encoded entry.
            keys=affine_keys(rows,picks,c) if reuse else None
            def staged():
                memo={}
                for j,q in picks:
                    if keys is not None and keys[j] in memo:
                        yield j,memo[keys[j]]
                    else:
                        s,w,k=powers(rows,q,rho,c)
                        spans.append((w,k))
                        if keys is not None:memo[keys[j]]=j
                        yield j,s
            it=staged();route='Step';mode=3
        else:
            it,route,mode,passes,stats=low_plan(rows,picks,buf,c,rho)
        for page in range(12):out[512*page+509]=mode
        seen=0
        for index,s in it:
            first=512*(12+index//slots)+4*width*(index%slots)
            q=picks[index][1];i=h.atlas['QUERY_INDEX'][q]
            start=512*(i//46)+11*(i%46)
            need(first+4*width<=15872,'bounds')
            if type(s)is int:
                need(0<=s<index,'prior')
                k=h.atlas['QUERY_INDEX'][picks[s][1]]
                x=512*(k//46)+11*(k%46)
                y=512*(12+s//slots)+4*width*(s%slots)
                out[start:start+10]=out[x:x+10]
                out[first:first+4*width]=out[y:y+4*width]
                seen+=1
                continue
            need(s[0]>0,'mass')
            residual=0
            for j,w in enumerate(s[1:]):
                if mode==3:mu=fraction(w,s[0],F,c)
                else:
                    t=w<<(126+F);mu=t//s[0]
                    c.update(LShift=1,FloorDiv=1,wide=int(t.bit_length()>511))
                hi=mu>>20
                need(abs(mu)<33<<F and -(1<<(8*width-1))<=hi<1<<(8*width-1),'width')
                residual|=(mu&1048575)<<(20*j)
                k=first+width*j
                out[k:k+width]=hi.to_bytes(width,'little',signed=True)
                c.update(RShift=1,BitAnd=1)
            out[start:start+10]=residual.to_bytes(10,'little')
            seen+=1
        need(seen==n,'completeness')
        # Query lookup and packing are free addresses. Charge the inverse
        # two-byte lookup used to find the first record, as in the reader.
        extra=n-len(spans) if mode==3 else 0
        c.update(rom=n+extra)
        if mode==3:passes=len(spans)+int(reuse and n>1)
    else:extra=0
    return bytes(out),dict(reused=extra,route=route,formula=mode,tails=n,bits=F if n else 0,width=width,
             extra_estimate=cost(c),header_estimate=hdr,extra_units=dict(c),extra_raw_bytes=14336*passes,
             extra_rom_bytes=4*n+2*extra+85*int(n>0)+61*(c['rom']-2*n-extra-int(n>0)),predict=stats,
             steps=sum(x[0]for x in spans),buckets=sum(x[1]for x in spans))
def build(rows,buf):
    base,m=b.build(rows,b.make())
    out,p=extend(rows,buf,base)
    return out,dict(**p,original=m,estimate=m['credits']+p['extra_estimate'])
