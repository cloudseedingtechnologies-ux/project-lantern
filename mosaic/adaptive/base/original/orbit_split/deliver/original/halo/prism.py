"""Prism. Uniform tails per batch, tighter proven amplitude screen, and
adaptive preparation by public query and physical support geometry only.
No approximation is picked by looking at an accuracy test.
"""
from collections import Counter
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import store as h
from store import need,Q,cost
def plan(rows,picks,c):
    # 66,049-bit bitmap for occupied sites, 2*257 axis bits and 2*33
    # active-query bits. Free the large site bitmap before numeric work.
    sx=set();sy=set();sites=set()
    for x,y,*_ in rows:
        sx.add(x);sy.add(y);sites.add((x,y))
    n=len(picks);p=len(sites);x=len(sx);y=len(sy)
    u=len({q[0]for _,q in picks});v=len({q[1]for _,q in picks})
    c.update(Add=4096+66049+514+2*n+66,Compare=3*2048+2*n)
    # Fixed decision rule with integer operation surrogates. Actual preparation
    # estimates below include the work of this choice and of the chosen route.
    pick=dict(Project=n*(24576+100*p),Gather=39000+46*n*p,
              X=9200+u*(26624+32*x)+72*n*y,Y=9200+v*(26624+32*y)+72*n*x)
    c.update(Add=8,Mult=13,Compare=3)
    return min(pick,key=pick.get),pick,(sx,sy),p
def prefixes(buf,k,c):
    factors=[h.coeff(buf,i)for i in range(13)]
    num=1<<k
    P=[0]*(2*num);P[0]=h.S;P[num]=factors[0]
    for i in range(k):
        for z in (0,num):
            for w in range(z,z+(1<<i)):
                P[w+(1<<i)]=P[w]*factors[i+1]>>480
    c.update(rom=13,Mult=2*num-2,RShift=2*num-2,wide=4*num-4)
    return P,factors
def gram(rows,buf,c,picks):
    sites=h.compress(rows,c)
    P,f=prefixes(buf,8,c)
    count=len(sites)*len(picks)
    mult=neg=0
    for idx,(a,b) in picks:
        d=x=y=z=w=0
        for i,j,n,s,t,u,v in sites:
            k=i*a+j*b
            if k<0:
                neg+=1;k+=2048;r=P[(k&255)+256]
            else:r=P[k&255]
            for l in range(8,12):
                if k&(1<<l):
                    r=r*f[l+1]>>480;mult+=1
            d+=n*r;x+=s*r;y+=t*r;z+=u*r;w+=v*r
        yield idx,(d,x,y,z,w)
    c.update(Add=6*count+2*neg,Mult=7*count+mult,BitAnd=5*count,Compare=5*count,
             LShift=4*count,RShift=mult,wide=2*mult)
def project(rows,buf,c,picks):
    for idx,q in picks:
        s,g,k=h.direct(rows,q,buf,c)
        yield idx,s
def slices(rows,buf,c,picks,axis,sets):
    # Stream one first-axis slab at a time. Only 32 sets of five accumulators
    # are ever live. Signed products are summed before *any* final shift.
    P,f=prefixes(buf,7,c)
    count=mult=neg=0
    def weight(t):
        nonlocal count,mult,neg
        count+=1
        if t<0:t+=2048;neg+=1;v=P[(t&127)+128]
        else:v=P[t&127]
        for j in range(7,12):
            if t&(1<<j):
                v=(v*f[j+1])>>480
                mult+=1
        return v
    inner=1-axis
    groups={}
    for r in rows:groups.setdefault(r[inner],[]).append(r)
    c.update(Add=4*2048+257)
    other=len(groups)
    levels={}
    for idx,q in picks:levels.setdefault(q[axis],[]).append((idx,q[inner]))
    for i,ads in levels.items():
        wx={k:weight(k*i) for k in sets[axis]}
        totals=[[0]*5 for _ in ads]
        need(len(totals)<=32,'concurrency')
        for key,points in groups.items():
            D=X=Y=Z=T=0
            for r in points:
                m=wx[r[axis]]
                D+=m;X+=r[2]*m;Y+=r[3]*m;Z+=r[4]*m;T+=r[5]*m
            need(max(abs(v).bit_length()for v in (D,X,Y,Z,T))<=504,'first slab')
            for acc,(_,j)in zip(totals,ads,strict=True):
                w=weight(j*key)
                acc[0]+=D*w;acc[1]+=X*w;acc[2]+=Y*w;acc[3]+=Z*w;acc[4]+=T*w
        for (idx,_),acc in zip(ads,totals,strict=True):
            need(max(abs(v).bit_length()for v in acc)<=984,'wide sum')
            yield idx,[v>>480 for v in acc]
        del totals,wx
    # Numeric upper charge includes every second-pass product and add as
    # wide, and scans of both occupancy maps at every active first tick.
    A=len(levels)*2048;B=other*len(picks);N=5*len(picks)
    c.update(Compare=514*len(levels)+6*count+33,Mult=count*2+mult+4*A+5*B,
             Add=5*A+5*B+2*neg,BitAnd=6*count,LShift=5*count,
             RShift=mult+N,wide=2*mult+10*B+N)
def extend(rows,buf,base,policy='Auto'):
    need(buf==h.make()and len(base)==15872 and policy in('Auto','Direct','Axis'),'arguments')
    c=Counter()
    out,n=h.pack_base(base,'Fold',c,-1,4)
    header=cost(c)
    rate=max(1,(n+18)//19)
    width=min(42,128//rate);frac=min(326,8*width-8);slots=128//width
    c.update(Add=1,Sub=1,Mult=1,FloorDiv=3,min=2,max=1)
    entries=0;picks=[]
    for page in range(12):
        start=page*512
        out[start+506]=width
        out[start+507:start+509]=entries.to_bytes(2,'little')
        a=0
        for col in range(min(46,544-46*page)):
            loc=start+11*col+10
            if out[loc]==255:
                idx=page*46+col
                out[loc]=16+a
                picks.append((entries,Q[idx]))
                entries+=1;a+=1
    # Triples (j,a,b) require at most 3 bytes each in a 21-bit field.
    need(entries==n and n<=19*slots,'tail slots')
    c.update(Compare=544,Add=3*n,rom=n,Sub=n)
    route='Empty';mode=0;predict={};sites=None;passes=0
    if n:
        chosen,predict,sets,sites=plan(rows,picks,c)
        passes+=1
        permitted={'Auto':('Project','Gather','X','Y'),'Direct':('Project','Gather'),'Axis':('X','Y')}[policy]
        route=min(permitted,key=predict.get)
        if policy!='Auto':c.update(Compare=1)
        else:need(route==chosen,'selection')
        if route=='Project':
            gen=project(rows,buf,c,picks);passes+=n
        elif route=='Gather':
            gen=gram(rows,buf,c,picks);passes+=5
        else:
            mode=1 if route=='X'else 2
            gen=slices(rows,buf,c,picks,mode-1,sets)
            passes+=2+len({q[mode-1]for _,q in picks})
        for page in range(12):out[page*512+509]=mode
        count=0
        for idx,s in gen:
            start=512*(12+idx//slots)+4*width*(idx%slots)
            need(start+4*width<=15872 and s[0]>0 and s[0].bit_length()<=497,'address')
            for j,v in enumerate(s[1:]):
                num=v<<(126+frac);mu=num//s[0]
                need(num.bit_length()<=956 and abs(mu)<33<<frac,'field')
                c.update(LShift=1,FloorDiv=1,wide=int(num.bit_length()>511))
                off=start+width*j
                out[off:off+width]=mu.to_bytes(width,'little',signed=True)
            count+=1
        need(count==n,'filled')
    return bytes(out),dict(route=route,formula=mode,predict=predict,policy=policy,sites=sites,tails=n,width=width,
              bits=frac if n else 0,header_estimate=header,extra_estimate=cost(c),
              extra_rom_bytes=61*(c['rom']-n)+2*n,extra_raw_bytes=14336*passes,extra_units=dict(c))
def build(rows,buf,policy='Auto'):
    base,orig=h.b.build(rows,h.b.make())
    data,m=extend(rows,buf,base,policy)
    return data,dict(**m,estimate=orig['credits']+m['extra_estimate'],original=orig)
