"""Post-draw engineering only. Preserve the Port32 packet exactly, including padding.
Each public ROM is a separate deployment option. Hot modes replace byte storage with
an index and a weight array of equal logical size, for descriptive Python timing.
"""
from pathlib import Path
import sys,struct,types
from functools import lru_cache
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'paired'))
import port,beam,finite,lens
from finite import TICKS,need
from device import raw_bins
from hashlib import sha256
def grouped(raw):
    need(len(raw)==20480,'length')
    tab=[[0,0,0,0,0]for _ in range(257)]
    for k,u,v,x,y in struct.iter_unpack('<5h',raw):
        if not(-128<=k<=128 and -128<=u<=128 and -128<=v<=128 and -128<=x<=128 and -128<=y<=128):
            raise ValueError('domain')
        a=tab[k] # negative k maps into 129..256
        a[0]+=1;a[1]+=u;a[2]+=v;a[3]+=x;a[4]+=y
    return [(k,tuple(tab[k]))for k in range(-128,129)if tab[k][0]]
def parts(g):
    z=(0,)*5
    a=dict(g)
    for k in sorted({abs(k)for k,x in g if k}):
        x=a.get(k,z);y=a.get(-k,z)
        yield k,tuple(i+j for i,j in zip(x,y)),tuple(i-j for i,j in zip(x,y))
def parity_rom(original):
    # distinct original products. Recover the two exact integer weights
    # before taking the sum and difference, including asymmetric floors.
    positive=[x for x in finite.CODES if x>0]
    need(len(positive)==956,'products')
    index={k:i for i,k in enumerate(positive)}
    w=struct.pack('<2048H',*(index[k*q]for k in range(1,129)for q in range(1,17)))
    buf=bytearray(w)
    for k in positive:
        a=finite.fetch(original,k);b=finite.fetch(original,-k)
        need(a>b>0 and a+b<1<<256,'word')
        buf.extend((a+b).to_bytes(32,'little'))
        buf.extend((a-b).to_bytes(32,'little'))
    need(len(buf)==65280,'position')
    return bytes(buf).ljust(69410,b'\0')+original[69410:]
def decode(original,pair):
    off=4096 if pair else 8194
    idx=struct.unpack('<%dH'%(off//2),original[:off])
    vals=tuple(int.from_bytes(original[i:i+32],'little')for i in range(off,65280 if pair else 69410,32))
    if pair:vals=tuple(zip(vals[::2],vals[1::2]))
    return idx,vals
def raw_pair(data,k,q):
    j=(k-1)*32+(q-1)*2
    i=4096+64*int.from_bytes(data[j:j+2],'little')
    return int.from_bytes(data[i:i+32],'little'),int.from_bytes(data[i+32:i+64],'little')
def verify(original,paired):
    ind,weights=decode(paired,True)
    need(not any(paired[65280:69410])and paired[69410:]==original[69410:],'padding')
    for k in range(1,129):
        for q in range(1,17):
            old=finite.fetch(original,k*q),finite.fetch(original,-k*q)
            a,b=weights[ind[(k-1)*16+q-1]]
            need((a,b)==raw_pair(paired,k,q)and a+b==old[0]*2 and a-b==old[1]*2,'inverse')
def wrap(values,mask):
    plain=[];hard=[];flags=0
    for i,q in enumerate(TICKS):
        mass,vec=values[q]if mask!=15 else (1,(0,0,0,0))
        h=max(map(abs,vec))
        if mass<=(h<<128)and(h<<126)<(mass<<4):
            flags+=1<<i;hard.append((q,mass,vec))
        else:plain.append((q,mass,vec))
    return flags,plain,hard
def direct(g,mask,idx,val):
    if mask==15:return wrap({},mask)
    items={}
    for q in TICKS:
        d=u=v=x=y=0
        for k,(t,a,b,c,e)in g:
            z=val[idx[k*q+2048]]
            d+=t*z;u+=a*z;v+=b*z;x+=c*z;y+=e*z
        items[q]=(d,(u,v,x,y))
    return wrap(items,mask)
def paired(g,mask,data,table=None,sparse=False):
    if mask==15:return wrap({},mask)
    items={}
    base=tuple(v<<251 for v in dict(g).get(0,(0,)*5))
    side=list(parts(g))
    if table:idx,values=table
    for q in range(1,17):
        d,a,b,c,e=base
        h,u,v,x,y=0,0,0,0,0
        for k,(de,ae,be,ce,ee),(do,ao,bo,co,eo)in side:
            if table:r,s=values[idx[(k-1)*16+q-1]]
            else:r,s=raw_pair(data,k,q)
            if not sparse:
                d+=r*de;a+=r*ae;b+=r*be;c+=r*ce;e+=r*ee
                h+=s*do;u+=s*ao;v+=s*bo;x+=s*co;y+=s*eo
            else:
                d+=r*de
                if ae:a+=r*ae
                if be:b+=r*be
                if ce:c+=r*ce
                if ee:e+=r*ee
                if do:h+=s*do
                if ao:u+=s*ao
                if bo:v+=s*bo
                if co:x+=s*co
                if eo:y+=s*eo
        items[q]=d+h,(a+u,b+v,c+x,e+y)
        items[-q]=d-h,(a-u,b-v,c-x,e-y)
    return wrap(items,mask)
def price(g,active):
    # Exact comparative model just for the weighted sums, omitting shared
    # screen and packet packing. Count parity preprocessing plus dispatch tests.
    keys=len(g);pairs=list(parts(g));n=len(pairs);nz=sum(bool(x)for k,u,v in pairs for x in u+v)
    raw=32*keys*25 if active else 0
    first=10*n+5+16*(10+12*n)
    std=first+16*30*n if active else 0
    # Sparse A counts nine predicates on every iteration. Sparse B counts
    # precomputed zero flags from one per-support classification.
    dynamic=first+16*(9*n+3*nz) if active else 0
    planned=first+9*n+16*3*nz if active else 0
    return dict(keys=keys,pairs=n,nonzero=nz,direct=raw,pair=std,sparse=dynamic,preclassified=planned,
                direct_rom=32*keys*34 if active else 0,pair_rom=16*n*66 if active else 0)
def adapted(fn,group=grouped):
    # Apply the exact locked packet writer to a different source of moments.
    # No module globals or source files are changed.
    return types.FunctionType(port.build.__code__,dict(port.build.__globals__,survey=fn,raw_bins=group))
def methods():
    table=lens.make()
    paired_table=parity_rom(table)
    verify(table,paired_table)
    idx,vals=decode(table,False)
    hot=decode(paired_table,True)
    return {
      'Frozen':(port.build,table),
      'Stream':(adapted(beam.survey),table),
      'DirectHot':(adapted(lambda g,_,m:direct(g,m,idx,vals)),table),
      'PairBytes':(adapted(lambda g,buf,m:paired(g,m,buf)),paired_table),
      'PairHot':(adapted(lambda g,buf,m:paired(g,m,buf,hot)),paired_table),
      'SparseHot':(adapted(lambda g,buf,m:paired(g,m,buf,hot,True)),paired_table),
    }
def same(a,b):
    need(a[0]==b[0],'marks')
    for s,t in zip(a[1:3],b[1:3],strict=True):
        for (q,d,v),(p,c,x)in zip(s,t,strict=True):
            need(p==q and c==2*d and tuple(x)==tuple(2*z for z in v),'doubled')
