"""Lossless predictor for marked Band records plus a high-resolution amplitude.
The sealer never consults a verdict, tries a BF16 answer or uses a reference.
"""
import sys
from pathlib import Path
from collections import Counter
HERE=Path(__file__).resolve().parent
HOME=HERE.parent
sys.path.insert(0,str(HOME/'ridge'))
import sparse as old
from cache import Batch
from axis_gate import fit
from moment_gate import fit as moment_fit
from wedge_gate import fit as wedge_fit
from sparse import atlas,M,Q,need,r,l,loc
# Prior sender uses a fixed permutation of five little-endian limbs.
def places(code,n):
    index=code-(1 if n==4 else 33)
    for k in range(5):
        page,off=loc((index*5+k)*n)
        need(off+n<=512,'unaligned')
        yield 512*(page-1)+off
def decode_first(blob,off):
    rec=bytearray(blob[off:off+28]);code=rec[26]>>1
    rec[26]&=1
    m,vs,p,t,mask=atlas['_decode'](rec,0)
    return code,m,vs,p,t+310,mask
def oldest(blob,off,n):
    code,m,vs,p,t,mask=decode_first(blob,off)
    low=tuple(int.from_bytes(blob[j:j+n],'little')for j in places(code,n))
    mass,*vals=[(a<<(8*n))+b for a,b in zip((m,)+vs,low,strict=True)]
    return mass,tuple(vals),p,t,mask
def first(v):return max(range(4),key=lambda i:abs(v[i]))
def direction(Y,C,width=0):
    i=first(Y)
    C.update(abs=4,Compare=4)
    w=Y[i]
    need(w!=0,'screen')
    # Recover a bounded integer direction. A false fit merely fails the
    # stronger center check, keeping the old bytes.
    for h in range(1,128):
        d=tuple(((h*z<<1)+w)//(w<<1)for z in Y)
        C.update(Mult=4,LShift=8,Add=4,FloorDiv=4)
        s=first(d);C.update(abs=4,Compare=4)
        if d[s]<0:
            d=tuple(-v for v in d);C.update(USub=4)
        diff=tuple(wi-(Y[s]*di//d[s])for wi,di in zip(Y,d,strict=True))
        C.update(Mult=4,FloorDiv=4,Sub=4,Compare=8)
        if all(-2<=v<=1 for v in diff):return d,s,diff,h,False
        if width:
            C.update(Compare=8)
            if all(-width<=v<width for v in diff):return d,s,diff,h,True
    return None
def unit_fit(d,s,T,V,F,C):
    # A single fixed-width division and all independent corners. We form
    # ratios in units of 2^-133. Both D endpoints must be positive.
    Tlo,Thi=T-(1<<22),T+(1<<22)
    need(Tlo>0,'mass')
    L=126+F;A=(V[s]<<L)//(T*d[s])
    C.update(Compare=1,Sub=1,Add=2,LShift=1,FloorDiv=1,Mult=1,wide=1)
    for u,y in zip(d,V,strict=True):
        low,high=(y-(1<<29))<<L,(y+(1<<29))<<L
        center=A*u
        C.update(Sub=1,Add=1,LShift=2,Mult=1,wide=2)
        for z in (Tlo,Thi):
            C.update(Compare=2,Sub=1,Add=1,Mult=2,wide=4)
            if (center-128)*z>low or high>(center+128)*z:return None
    return A
def advance(rows,buf,blob,policy='Every',cache=True,orth=True):
    need(policy in ('Every','Short'),'policy')
    out=bytearray(blob)
    C=Counter();tally=Counter();modes=Counter();nraw=0;probes=0;batch=None
    # The old bytes are conceptually in place. Nothing below requires two
    # complete stores. The host original serves only as comparison evidence.
    for i,q in enumerate(atlas['ALL']):
        off=r.address(i)
        code=blob[off+26]>>1
        C.update(Compare=2)
        if not 1<=code<=96:continue
        tally['eligible']+=1
        if policy=='Short':
            C.update(abs=2,Add=1,Compare=1)
            if abs(q[0])+abs(q[1])>2:continue
        n=4 if code<33 else 2
        F,bits=(192,176) if n==4 else (172,128)
        m,Y,p,t,mask=oldest(blob,off,n)
        C.update(Compare=1,LShift=5,Add=6)
        tally['tried']+=1
        a=direction(Y,C,(1<<23 if n==2 else 1<<15)if orth=='wedge'else 0)
        if a is None:
            tally['iterations']+=127
            tally['no_direction']+=1
            continue
        d,s,delta,h,wider=a
        tally['iterations']+=h
        probes+=1
        if cache:
            if batch is None:
                batch=Batch(rows,buf,C);nraw=5
            T,V=batch.compute(q)
        else:
            data,bins=r.exact(rows,q,buf,C)
            nraw+=1
            (T,*V),_=r.inspect_record(data)
        companion=None;bucket=0
        if wider:
            bucket=16
            F,bits=(136,136)if n==4 else(106,64)
            A=wedge_fit(d,T,V,F,C)
            if A is None:
                tally['box_failed']+=1
                continue
        else:
            A=unit_fit(d,s,T,V,F,C)
        if A is None and orth in ('moments','wedge'):
            F,bits=(164,136)if n==4 else(132,88)
            v=moment_fit(d,T,V,F,C)
            if v is not None:
                A,companion=v;bucket=15
        elif A is None and orth:
            v=fit(d,T,V,F,C)
            if v is not None:A,bucket=v
        if A is None:
            tally['box_failed']+=1
            continue
        gap=p-t+125
        need(-2<=gap<=5,'screened tag')
        if wider:
            dot=sum(y*z for y,z in zip(Y,d,strict=True))
            predict=(dot<<(F+gap+1))//(m*sum(z*z for z in d))
            C.update(Add=8,Mult=8)
        else:predict=(Y[s]<<(F+gap+1))//(m*d[s])
        C.update(Sub=2,Add=3,Compare=4,LShift=1,FloorDiv=1,Mult=1)
        if not -(1<<(bits-1))<=A-predict<1<<(bits-1):
            tally['lift_failed']+=1
            continue
        enc=(A&((1<<bits)-1)).to_bytes(bits//8,'little')
        if companion is not None:enc+=companion.to_bytes(5,'little')
        C.update(BitAnd=1,Add=1)
        out[off+5:off+9]=bytes(v&255 for v in d)
        if wider:
            b=3 if n==2 else 2
            old_bytes=Y[s].to_bytes(5+n,'little',signed=True)+b''.join(
               h.to_bytes(b,'little',signed=True)for i,h in enumerate(delta)if i!=s)
            out[off+9:off+9+len(old_bytes)]=old_bytes
            offset=16-len(old_bytes)
        else:
            out[off+9]=sum(((z+1)%4)<<(2*j)for j,z in enumerate(delta))
            out[off+10:off+15+n]=Y[s].to_bytes(5+n,'little',signed=True)
            offset=10-n
        need(len(enc)==offset+4*n,'stored width')
        out[off+25-offset:off+25]=enc[:offset]
        out[off+25:off+27]=((code<<9)|(506+gap-8*bucket)).to_bytes(2,'little')
        for j,w in enumerate(list(places(code,n))[1:]):
            out[w:w+n]=enc[offset+n*j:offset+n*(j+1)]
        C.update(Compare=4,Sub=1,LShift=1)
        tally['saved']+=1
        if bucket:tally['wedge'if wider else'moments'if bucket==15 else'orthogonal']+=1
        tally['minus_two']+=int(-2 in delta)
        modes[F]+=1
    need(len(out)==15872,'store')
    return bytes(out),dict(policy=policy,extra_estimate=r.price(C),extra_units=dict(C),
         extra_raw_bytes=14336*nraw,extra_rom_bytes=44*C['rom'],
         checks=probes,tally=dict(tally),precision=dict(modes),cache=cache,orth=orth,
         sites=len(batch.points)if batch else 0,hits=batch.hit if batch else 0,
         misses=batch.miss if batch else 0)
