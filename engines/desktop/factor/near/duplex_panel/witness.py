"""Independent offline physical and packet checks of signed contacts. Integer arithmetic only."""
from hashlib import sha256
from pathlib import Path
from functools import lru_cache
from math import factorial
from collections import Counter
import json,sys,struct,lzma,runpy
H=Path(__file__).resolve().parent
def need(v,s):
    if not v:raise ArithmeticError(s)
def digest(b):return sha256(b).hexdigest()
def streams(p):
    if p is None:
        yield from runpy.run_path(str(H/'generate.py'))['cases'](bytes(32))
    else:
        with lzma.open(p/'streams.xz','rb')as f:
            for x in json.loads((p/'streams.json').read_bytes()):
                raw=f.read(20480)
                need(x['raw']==digest(raw),'raw digest')
                yield x['name'],x['family'],raw,tuple(x['queries'])
            need(not f.read(1),'suffix')
N=156;D=512**N*factorial(N)
@lru_cache(None)
def enclose(t):
    need(abs(t)<=2048,'argument')
    if t==0:return D,D
    a=b=1
    for j in range(N,0,-1):
        b*=512*j
        a=a*t+b
    rem=1+2*abs(t)**(N+1)//(512*(N+1))
    need(a>rem and b==D,'positive')
    return a-rem,a+rem
@lru_cache(None)
def floor(t,f):
    lo,hi=enclose(t)
    need((lo<<f)//D==(hi<<f)//D,'weight')
    return (lo<<f)//D
def bins(raw):
    a={}
    for k,*v in struct.iter_unpack('<5h',raw):
        need(all(abs(t)<=128 for t in [k,*v]),'domain')
        x=a.setdefault(k,[0]*5)
        for i,z in enumerate([1,*v]):x[i]+=z
    return sorted(a.items())
def check(g,q):
    lo=[0]*5;hi=[0]*5
    for k,row in g:
        a,b=enclose(q*k)
        for i,v in enumerate(row):
            lo[i]+=min(a*v,b*v)
            hi[i]+=max(a*v,b*v)
    need(lo[0]>0,'positive denominator')
    f=320;Q=1<<f;words=[];L=U=0;cells=[]
    for j in range(1,5):
        a=min((lo[j]<<(126+f))//d for d in (lo[0],hi[0]))
        b=max(-((-hi[j]<<(126+f))//d)for d in (lo[0],hi[0]))
        z=(a+Q//2)//Q
        need(Q//4<abs(a)<=16*Q and abs(b)<16*Q and abs(a-b)<=2,'small')
        need(2*max(abs(a-z*Q),abs(b-z*Q))<Q,'nearest')
        words.append(z if z>=0 else 32768-z)
        m=z*Q
        L+=min(200*m*a,200*m*b)-100*m*m-99*max(a*a,b*b)
        U+=max(200*m*a,200*m*b)-100*m*m-99*min(a*a,b*b)
        need((a>>(f-114))==(b>>(f-114)),'cell')
        cells.append(a>>(f-114))
    L>>=400;U=-((-U)>>400)
    need(L>0 or U<0,'sign')
    return dict(q=q,nearest=words,margin_Q240=[L,U],decision='YES'if L>0 else'IMPOSSIBLE',cell=cells)
def packet(g,qs):
    need(g[-1][0]-g[0][0]+1==len(g),'support')
    active=[];mask=0;plain=bytearray()
    for i,q in enumerate((*range(-16,0),*range(1,17))):
        accum=[0]*5
        for k,row in g:
            w=floor(k*q,250)
            for j,x in enumerate(row):accum[j]+=w*x
        mass,*values=accum
        peak=max(map(abs,values))<<128
        if mass<=peak<64*mass:
            mask|=1<<i
            active.append(q)
        else:
            bits=0
            for j,x in enumerate(values):
                u=abs(x)<<129
                e=max((u//mass).bit_length()-10,0)
                m,r=divmod(u,mass<<e)
                d=m|int(bool(r))
                need(1<d<1024 and e<128,'ordinary')
                bits|=(d+(e<<10)+((x<0)<<17))<<(18*j)
            plain.extend(bits.to_bytes(9,'little'))
    need(len(active)==4 and set(active)==set(qs),'positions')
    p=bytearray([4,15,0])+mask.to_bytes(4,'little')+plain
    lows={}
    for q in active:
        inc=1<<480
        for _ in range(abs(q)):inc=inc*floor(1,480)>>480
        w=1<<480;accum=[0]*5
        for k,row in (g if q>0 else g[::-1]):
            for i,v in enumerate(row):accum[i]+=v*w
            w=w*inc>>480
        cells=[(x<<240)//accum[0]for x in accum[1:]]
        need(all((1<<111)<abs(t)<1<<119 for t in cells),'width')
        for t in cells:p.extend(t.to_bytes(15,'little',signed=True))
        lows[q]=cells
    need(len(p)==499,'used')
    return bytes(p).ljust(15872,b'\0'),lows
def run(p):
    results=[];keys=set();counts=Counter();paired=Counter()
    for i,(name,label,raw,qs)in enumerate(streams(p)):
        need(name==f'duplex{i:02d}'and len(raw)==20480 and len(set(qs))==4 and all(1<=abs(q)<=16 for q in qs),'input')
        g=bins(raw)
        keys.add(digest(raw))
        z=dict(name=name,family=label,raw=digest(raw),queries=qs,keys=len(g))
        if i<36:
            out,cells=packet(g,qs)
            z['packet']=digest(out)
            z['targets']=obs={q:check(g,q)for q in qs}
            need(all(obs[q]['cell']==cells[q]for q in qs),'physical vs fields')
            contacts=[q for q in qs if abs(q)==2]
            for q,o in obs.items():
                counts['small']+=1
                counts[o['decision']]+=1
                if q in contacts:
                    need(all((e&32767)==1 for e in o['nearest']) and max(map(abs,o['margin_Q240']))<(1<<134),'contact')
                    counts['close']+=1;counts['close_'+o['decision']]+=1
            if label=='reflection':need(obs[2]['decision']!=obs[-2]['decision'],'opposite sign')
            if i%2:
                y=results[-1]
                need(y['queries']==qs and y['family']==label,'pair')
                for q in contacts:
                    a=y['targets'][q];b=obs[q]
                    need(a['decision']!=b['decision'] and a['nearest']==b['nearest'] and a['cell']==b['cell'],'pair contact')
                z['identical']=last==out
                paired[label]+=z['identical']
            last=out
        results.append(z)
    need(len(results)==len(keys)==48,'coverage')
    return dict(status='PASS',raw='pilot zero' if p is None else 'external',measure=counts,equal_packets=paired,rows=results)
if __name__=='__main__':print(json.dumps(run(Path(sys.argv[1])if sys.argv[1:]else None),sort_keys=True,indent=2))
