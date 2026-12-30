"""Fixed-alphabet Halo v1. Numeric centers only, with no answer or verdict on wire.
Scratch and setup are logical estimates. One reference path and one batched path.
"""
from collections import Counter
from functools import lru_cache
from pathlib import Path
import sys,math
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path[:0]=[str(ROOT/d) for d in ('quartz','direction')]
import builder as b
from builder import need,atlas
from cache import compress
M=atlas['_METER'];Q=atlas['ALL'];S=1<<480
def cost(c):return sum(M.PRICE[k]*v for k,v in c.items())
def floor480(t):
    need((2*4**201<<560)<math.factorial(201),'series')
    n=d=1
    for j in range(200,0,-1):
        d*=j*512
        n=d+abs(t)*n
    lo=(n<<560)//d
    hi=lo+2
    if t<0:lo,hi=(1<<1120)//hi,-(-(1<<1120)//lo)
    need(lo>>80==hi>>80,'floor')
    return lo>>80
@lru_cache(1)
def make():
    front=b.make()
    need(not any(front[68850:]),'ROM reserve')
    v=front[:68850]+b''.join(floor480(t).to_bytes(61,'little') for t in (-2048,*(1<<i for i in range(12))))+bytes(6)
    need(len(v)==69649,'ROM')
    return v
def coeff(buf,i):
    j=68850+61*i
    return int.from_bytes(buf[j:j+61],'little')
def jam(v,d,c):
    # Cost a conservative schedule including two divisions, a multiply to
    # recover the remainder and a worst-case bit correction without OR.
    a=min(abs(v)<<130,d<<137)
    s=max(0,(a//d).bit_length()-12)
    w=d<<s;u=a//w
    if u*w!=a:u+=1-(u&1)
    c.update(abs=1,LShift=5,min=1,FloorDiv=2,bit_length=1,Sub=2,max=1,
             Mult=1,Compare=2,BitAnd=1,Add=3)
    need(u<=4095 and s<=126,'mantissa')
    return ((int(v<0)<<19)+(s<<11)+u)
def pack_base(base,mode,c,low=-2,high=5):
    # Copy only for Python inspection. Each destination ends before the
    # next source, so one may compact the 31-record array in place.
    out=bytearray(15872)
    count=0
    for i in range(544):
        start=512*(i//18)+28*(i%18);dst=512*(i//46)+11*(i%46)
        need(dst+11<=start+28,'overlap')
        m,N,p,t,mask=atlas['_decode'](base[start:start+28],0)
        t+=310
        d=(((m<<1)+1)<<t)-1
        raw=0
        c.update(Add=3,LShift=2,Sub=2,Compare=3,BitAnd=4)
        for j,u in enumerate(N):
            if mask&(1<<j):continue
            num=(((u<<1)+1)<<p)-1
            c.update(LShift=2,Add=1,Sub=1)
            raw|=jam(num,d,c)<<(20*j)
        out[dst:dst+10]=raw.to_bytes(10,'little')
        if mask!=15 and low<=p-t+125<=high:
            out[dst+10]=255 if mode!='Lite'else 0
            count+=1;c.update(Add=1)
        else:out[dst+10]=mask
    return out,count
def params(n):
    if n<=57:return 16,42,326,3
    if n<=76:return 73,32,248,4
    if n<=95:return 149,25,192,5
    return 244,4,24,32
def factor_prefix(buf,c):
    # Tables for both starting signs, then the low 8 bits in fixed order.
    table=[0]*512;table[0]=S;table[256]=coeff(buf,0)
    for i in range(8):
        f=coeff(buf,i+1)
        for offset in (0,256):
            for start in range(offset,offset+(1<<i)):
                table[start+(1<<i)]=table[start]*f>>480
    c.update(rom=9,Mult=510,RShift=510,wide=1020)
    return table
def direct(rows,q,buf,c):
    # 4097 bins of 12 bytes and 4096 bytes of touched 16-bit indices.
    # Count is the presence bit.
    a,bq=q;totals=[0]*5;bins={}
    for x,y,v,w,e,z in rows:
        k=a*x+bq*y
        g=bins.setdefault(k,[0,0,0,0,0])
        g[0]+=1;g[1]+=v;g[2]+=w;g[3]+=e;g[4]+=z
    c.update(Mult=4096,Add=7*2048,Compare=2048)
    mul=minus=0
    for t,vs in bins.items():
        if t<0:
            u=t+2048;h=coeff(buf,0);minus+=1
        else:u=t;h=S
        for k in range(12):
            if u&(1<<k):
                h=h*coeff(buf,k+1)>>480;mul+=1
        for j,v in enumerate(vs):totals[j]+=v*h
    n=len(bins)
    c.update(rom=mul+minus,Compare=13*n,BitAnd=12*n,LShift=12*n,Mult=mul+5*n,
             Add=5*n+minus,RShift=mul,wide=2*mul)
    return totals,n,mul
def fold(points,q,buf,table,c):
    a,bq=q;d=v=w=e=z=0
    neg=steps=0
    for x,y,count,i,j,k,l in points:
        u=a*x+bq*y
        if u<0:
            u+=2048;h=table[256+(u&255)];neg+=1
        else:h=table[u&255]
        for t in range(8,12):
            if u&(1<<t):
                h=h*coeff(buf,t+1)>>480
                steps+=1
        d+=h*count;v+=h*i;w+=h*j;e+=h*k;z+=h*l
    n=len(points)
    c.update(Add=6*n+2*neg,Mult=7*n+steps,BitAnd=5*n,Compare=5*n,rom=steps,
             LShift=4*n,RShift=steps,wide=2*steps)
    return (d,v,w,e,z),n,steps
def extend(rows,buf,base,mode='Fold'):
    need(buf==make()and len(base)==15872 and mode in('Lite','Fold','Direct'),'construction')
    c=Counter()
    out,n=pack_base(base,mode,c);basecost=cost(c)
    entries=ops=bins=reads=0;sites=None
    tag,width,frac,slot=params(n)
    if n and mode!='Lite':
        # Read selected qs by one plan scan using the ROM second coordinate.
        # Markers are in the packet. No list of the selected queries persists.
        c.update(Compare=544+4,rom=544,Sub=544)
        if mode=='Fold':
            points=compress(rows,c);sites=len(points)
            pre=factor_prefix(buf,c);reads=5
        else:reads=n
        for i,(a,bq)in enumerate(Q):
            loc=512*(i//46)+11*(i%46)+10
            if out[loc]!=255:continue
            need(bq==buf[2178+2*i]-16,'plan')
            j=i if n>95 else entries
            out[loc]=tag if n>95 else tag+j
            c.update(Compare=1,Add=2)
            if mode=='Fold':s,g,p=fold(points,(a,bq),buf,pre,c)
            else:s,g,p=direct(rows,(a,bq),buf,c)
            bins+=g;ops+=p
            d=s[0];start=512*(12+j//slot)+4*width*(j%slot)
            need(d>0 and d.bit_length()<=497 and start+4*width<=15872 and max(abs(x).bit_length()for x in s[1:])<=504,'limits')
            for j,x in enumerate(s[1:]):
                num=x<<(126+frac);v=num//d
                need(num.bit_length()<=956 and abs(v)<1<<(frac+7),'payload width')
                c.update(LShift=1,FloorDiv=1,wide=int(num.bit_length()>511))
                pos=start+width*j
                out[pos:pos+width]=v.to_bytes(width,'little',signed=True)
            entries+=1
        need(entries==n,'holes')
    info=dict(mode=mode,flagged=n,tails=entries,bits=frac if entries else 0,sites=sites,
              buckets=bins,full_products=ops+510*int(bool(sites)),header_estimate=basecost,
              extra_estimate=cost(c),extra_rom_bytes=61*(c['rom']-544*int(bool(entries)))+1088*int(bool(entries)),
              extra_raw_bytes=reads*14336,extra_units=dict(c))
    return bytes(out),info
def build(rows,buf,mode='Fold'):
    base,orig=b.build(rows,b.make())
    data,other=extend(rows,buf,base,mode)
    return data,dict(**other,estimate=orig['credits']+other['extra_estimate'],original=orig)
