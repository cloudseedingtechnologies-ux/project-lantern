"""Separate host backend. Group arithmetic debits only where a full successful
reserve applies. Arbitrary sub-caps run exactly the original ordered reference.
Caller must use a prepared reader or validate its packet against a trusted wire.
"""
from types import FunctionType,SimpleNamespace
from struct import Struct
from pathlib import Path
import sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
import reader12 as x
from arc import reach,ck
sc=reach.scatter
price=reach.spec.power.T['PRICE']
def clone(f,**replacements):
    return FunctionType(f.__code__,dict(f.__globals__,**replacements),f.__name__,f.__defaults__,f.__closure__)
def charge(m,**counts):
    payment=sum(price[k]*n for k,n in counts.items())
    x.need(m.credits+payment<=m.cap,'bulk ceiling')
    m.units.update(counts)
    m.credits+=payment

axis=Struct('<257h').unpack
def project(op,p,n,a,b,rom):
    if n<=14:return sc.project(op,p,n,a,b,rom)
    op('Gt',n,14)
    A=axis(rom.axis(a));B=axis(rom.axis(b))
    # First-appearance order, even on an exact numerator cancellation.
    seen={}
    bit=8*(32+6*(p[7]>>3))
    get=int.from_bytes
    for t in range(12):
        count=get(p[8+2*t:10+2*t],'little')
        if not count:continue
        size=54+5*t
        k=1<<t
        sign=k<<8
        mask=(sign<<1)-1
        i=18+t;j=i+t+9;l=j+t+9;o=l+t+9
        for _ in range(count):
            end=bit+size
            reg=get(p[bit>>3:(end+7)>>3],'little')>>(bit&7)
            bit=end
            v=A[(reg+128)&511]+B[((reg>>9)+128)&511]
            c=k|((reg>>18)&(k-1))
            v1=(((reg>>i)&mask)^sign)-sign
            v2=(((reg>>j)&mask)^sign)-sign
            v3=(((reg>>l)&mask)^sign)-sign
            v4=(((reg>>o)&mask)^sign)-sign
            h=seen.get(v)
            if h is None:seen[v]=[c,v1,v2,v3,v4]
            else:
                h[0]+=c;h[1]+=v1;h[2]+=v2;h[3]+=v3;h[4]+=v4
    # Every processed bin will include a weight much larger than every
    # projection intermediate (at most 19 bits). No multiplication here.
    charge(op.__self__,Add=n+5*(n-len(seen)),Compare=n)
    return list(seen.items())

def sums(op,groups,rom,f,policy):
    m=op.__self__
    rom.start(f)
    high=f==532
    medium=f==348
    weights=rom.large if high else (rom.medium if medium else rom.near)
    get=rom.entries.get
    hit=[True,False,False,False,False];codes=[0,*policy]
    t=[0]*5;u=[0]*5
    slots=tests=peak=mult=extra=0
    # Only adds, multiplies, zero checks and shifts in the original loops.
    for s,co in groups:
        h=(s>>6)+32;i=(s&63)+65
        if high:
            a,b=weights(h);c,d=weights(i)
            z=a*c;w=z>>336
            cross=c*b
            lo=(z&sc.BIGMASK)+((a*d)>>248)+(cross>>424)
            peak=max(peak,z.bit_length(),cross.bit_length())
            mult=max(mult,c.bit_length(),b.bit_length())
            extra+=(c.bit_length()+b.bit_length()>511)+(cross.bit_length()>511)
        else:
            a=get(h)
            if a is None:a=rom.entries[h]=weights(h)
            b=get(i)
            if b is None:b=rom.entries[i]=weights(i)
            if medium:
                wide=a*b
                peak=max(peak,wide.bit_length())
                mult=max(mult,a.bit_length(),b.bit_length())
                w=wide>>506
            else:
                w=a*b
                mult=max(mult,w.bit_length())
        for j,v in enumerate(co):
            code=codes[j]
            if code==2:continue
            if code==1 or not hit[j]:
                tests+=1
                if v==0:continue
                hit[j]=True
            slots+=1
            product=w*v
            t[j]+=product
            if high:u[j]+=lo*v
            elif not medium:
                peak=max(peak,product.bit_length(),t[j].bit_length())
    n=len(groups)
    if high:
        charge(m,Mult=3*n+2*slots,Add=2*n+2*slots,Compare=tests,RShift=4*n,BitAnd=2*n,wide=3*n+extra)
        t=[op('Add',op('LShift',v,336),v2) for v,v2 in zip(t,u)]
    else:
        charge(m,Mult=n+slots,Add=slots,Compare=tests,RShift=n*(1+medium),BitAnd=n,wide=2*n*medium)
    m.width=max(m.width,peak);m.mul_width=max(m.mul_width,mult)
    x.need(m.width<=1023 and m.mul_width<=511,'terminal widths')
    return t,hit[1:]

# Do not modify any loaded module. The rest of the code is the original evaluator.
run=clone(sc.run,project=project,sums=sums)
lift=clone(reach.ask,scatter=SimpleNamespace(run=run))
staged=clone(x.arc.staged,reach=SimpleNamespace(ask=lift))
full=clone(x.arc.compact_call,staged=staged)
def compact_call(s,a,b,cap=ck.CAP):
    if cap!=ck.CAP:return x.arc.compact_call(s,a,b,cap)
    return full(s,a,b,cap)
ask=clone(x.ask,arc=SimpleNamespace(compact_call=compact_call))
response=clone(x.response,ask=ask)
