"""Bind a single compact packet to an ordered stream. No query argument."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from weights import *
from factors import signs,split,MAX_E,check
from collections import defaultdict
from functools import lru_cache
import reader
from sources import clock
HEADER=80
METHODS=('Moment','Factor','Sparse','Blend','Steps','Ladder')
ENDPOINTS={'Steps':(10,14,22),'Ladder':(10,14,22)}
def is_factor(t):return t in ('Factor','Blend','Ladder')
def policy(t):return t in ('Sparse','Blend','Steps','Ladder')
def nz(grouped):return {p:tuple(row[1:]) for p,row in grouped.items()if any(row[1:])}
def l1(h):return tuple(sum(abs(w[i])for w in h.values())for i in range(4))
def put_signed(v,n):
    need(-(1<<(n-1))<=v<(1<<(n-1)),'field width')
    return v&((1<<n)-1)
def from_signed(x,n):return (x^(1<<(n-1)))-(1<<(n-1))
def pack_list(items,full):
    out=bytearray()
    for (x,y),vals in sorted(items.items()):
        a=(x+128)+(y+128)*512
        if full:
            n,*vals=vals
            a+=n<<18
            k=30
        else:k=18
        for u in vals:
            a|=put_signed(u,20)<<k
            k+=20
        out.extend(enc(a,14 if full else 13,False))
    return bytes(out)
def read_list(buf,n,full):
    step=14 if full else 13
    for i in range(0,n*step,step):
        z=dec(buf[i:i+step],False)
        x,y=(z&511)-128,((z>>9)&511)-128
        v=[(z>>18)&4095]if full else []
        z>>=30 if full else 18
        for _ in range(4):
            v.append(from_signed(z&1048575,20))
            z>>=20
        yield x,y,v
def form(items,p):
    # Separable, integer contraction. One x stripe at a time suffices in packed memory.
    offsets=SPEC[p]
    total=[0]*276
    part=defaultdict(lambda:[0]*23)
    for (x,y),v in items:
        if v:
            row=part[y]
            for i in range(23):
                row[i]+=v
                v*=x
    for y,row in part.items():
        for i,s in enumerate(row):
            if s:
                for r in range(i,23):
                    total[(r*(r+1)//2)+i]+=s
                    s*=y
    out=[]
    for r,(w,k) in enumerate(offsets):
        lo=r*(r+1)//2
        for v in total[lo:lo+r+1]:
            # Round half upward, including at negative half ticks.
            u=(v+(1<<k)//2)>>k
            out.append(put_signed(u,w))
    return out
def moments(items):
    return tuple(form(((k,v[j])for k,v in items.items()),NUM)for j in range(4))
def lengths(d,ncols):
    return HEADER+((sum((r+1)*(SPEC[DEN][r][0]+ncols*SPEC[NUM][r][0])for r in range(d+1))+7)//8)
def body(mass,values):
    out=bytearray()
    acc=0;bits=0;pos=0
    for i in range(23):
        for _ in range(i+1):
            for v,p in zip([mass]+list(values),[DEN]+[NUM]*len(values),strict=True):
                acc|=v[pos]<<bits;bits+=SPEC[p][i][0]
                while bits>=8:
                    out.append(acc&255)
                    bits-=8;acc>>=8
            pos+=1
    if bits:out.append(acc)
    need(len(out)+HEADER==lengths(22,len(values)),'moments')
    return bytes(out)
def unpack(buf,d,ncols):
    at=0
    for r in range(d+1):
        layout=[SPEC[DEN][r]]+[SPEC[NUM][r]]*ncols
        for i in range(r+1):
            row=[]
            for w,p in layout:
                x=dec(buf[at//8:at//8+9],False)
                u=(x>>(at%8))&((1<<w)-1)
                row.append((from_signed(u,w),p))
                at+=w
            yield row
    need(len(buf)==(at+7)//8,'moment size')
def emit(mode,flags,dirs,mag,n,fields):
    need(0<=mode<=3 and len(dirs)<=MAX_E,'mode')
    pos=bytes([mode,len(dirs)])+enc(n,2,False)+enc(flags,20,False)
    pos+=b''.join(enc(x,3,False)for x in mag)
    pos+=b''.join(enc(x,1)+enc(y,1)for x,y in dirs)
    blob=pos.ljust(HEADER,b'\0')+fields
    need(len(blob)<=15*512,'record count')
    return blob.ljust(31*512,b'\0')
def header(slot):
    mode,m=slot[:2]
    n=dec(slot[2:4],False)
    flags=dec(slot[4:24],False)
    mag=tuple(dec(slot[i:i+3],False)for i in range(24,36,3))
    dirs=tuple((dec(slot[i:i+1]),dec(slot[i+1:i+2]))for i in range(36,36+2*m,2))
    return mode,n,flags,mag,dirs
def build(raw,t):
    need(t in METHODS,'method')
    bins,_=reader.table(raw)
    P=nz(bins)
    direct=policy(t) and len(bins)<=128
    flags,candidates,r,checks=signs(P,is_factor(t) and not direct)
    info=dict(keys=len(bins),active=len(P),degree=r,scans=checks,zeros=flags.bit_count(),
              quotient=len(P),divisions=0,dropped=0,mode=0,length=HEADER)
    if not P:return emit(0,flags,[],(0,)*4,0,b''),info
    if direct:
        info.update(mode=1,length=HEADER+len(bins)*14)
        return emit(1,flags,[],l1(P),len(bins),pack_list(bins,True)),info
    mass=form(((k,row[0])for k,row in bins.items()),DEN)
    del bins
    h,K,trials=split(P,candidates)if candidates else (P,[],0)
    info.update(quotient=len(h),divisions=len(K),dropped=trials)
    if policy(t)and len(h)<=128:
        listing=pack_list(h,False)
        info.update(mode=2,length=lengths(22,0)+len(listing))
        return emit(2,flags,K,l1(h),len(h),listing+body(mass,())),info
    info.update(mode=3,length=lengths(22,4))
    return emit(3,flags,K,l1(h),len(h),body(mass,moments(h))),info
