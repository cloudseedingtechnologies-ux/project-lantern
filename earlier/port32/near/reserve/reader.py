"""Only use residual bytes on marked addresses in a verified S packet."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'trim_s'))
import slim
from slim import trim,lens,mirror,port,TICKS,need,meter,CODE
KINDS=('Extra338','Reserve')
Q=1<<560
MASK=(1<<280)-1
def lim(x):
    if x.bit_length()>1023:raise ArithmeticError('wide')
    return x
def mul(x,y):
    if max(x.bit_length(),y.bit_length())>511:raise ArithmeticError('multiplier')
    return lim(x*y)
def split_small(x,n):
    # Also used for the offline shared table. n can be negative.
    return lim((mul(x>>280,n)<<280)+mul(x&MASK,n))
def step(x,y):
    # Exact floor of the product divided by 2^560 without assembling a 1,132-bit intermediate.
    a=x>>280;b=x&MASK;c=y>>280;d=y&MASK
    middle=mul(a,d)+mul(b,c)+(mul(b,d)>>280)
    return lim(mul(a,c)+(lim(middle)>>280))
def constant(j):
    # Both directions at Q608. 2*(1/32)^129 < 2^-608 bounds the remainder.
    U=1<<608
    a=b=U
    for k in range(128,0,-1):
        a,b=U+split_small(a,j)//(512*k),U-(-split_small(b,j)//(512*k))
    x=(a-1)>>48
    need(x==(b+1)>>48 and Q<=x<2*Q,'constant')
    return x
def table(pair):
    need(not any(pair[65280:69410])and len(pair)==69649,'public layout')
    return pair[:65280]+b''.join(constant(j).to_bytes(71,'little')for j in range(1,17))+pair[66416:]
def high(groups,rom,q):
    r=65280+71*(abs(q)-1)
    stepq=int.from_bytes(rom[r:r+71],'little')
    need(Q<=stepq<2*Q,'step')
    values=groups if q>0 else groups[::-1]
    w=Q;prev=values[0][0];sums=[0]*5
    for k,row in values:
        for _ in range(abs(k-prev)):w=step(w,stepq)
        prev=k
        need(Q<=w<1<<572,'weight')
        for j,n in enumerate(row):
            if n:sums[j]=lim(sums[j]+split_small(w,n))
    need(Q<=sums[0]<1<<583,'mass')
    return sums[0],tuple(sums[1:])
def details(v,kind):
    n,w,mx=v[0]&63,v[1],v[2]
    mask=mx&15;d=mx>>4
    if not n or w<14 or w+d!=42:return
    flags=int.from_bytes(v[3:7],'little')
    qs=tuple(q for i,q in enumerate(TICKS)if flags>>i&1)
    if kind=='Extra338'and any(abs(q)>2 for q in qs):return
    active=tuple(j for j in range(4)if (mask>>j)&1==0)
    a=len(active);b=n*a;u=(32-n)*a
    need(a and len(qs)==n,'mark set')
    if v[0]&128:
        z=(u+7)//8;skip=int.from_bytes(v[7:7+z],'little').bit_count()
        start=7+2*z+((u-skip)*17+7)//8
    else:start=7+((18*a+7)//8)*(32-n)
    sizes=v[start:start+b] if d else (w,)*b
    p=start+(b if d else 0)
    end=p+sum(sizes)+d*b
    r=min(1 if kind=='Extra338' else 10,(512-end)//b)
    if r<=0:return
    return qs,active,sizes,p,d,end,r
def build(raw,rom,kind):
    need(kind in KINDS,'kind')
    s=slim.build(raw,rom)
    info=details(s[:512],kind)
    if not info:return s
    qs,active,sizes,p,d,end,r=info
    fields=bytearray()
    binary=kind=='Reserve'
    z=8*r-2 if binary else 8
    g=mirror.grouped(raw)
    coef=int.from_bytes(rom[69410:69471],'little')
    for i,q in enumerate(qs):
        mass,v=high(g,rom,q)if binary else lens.extra(g,coef,q)
        for j,k in enumerate(active):
            size=sizes[i*len(active)+j]+d
            old=int.from_bytes(s[p:p+size],'little',signed=True)
            p+=size
            numerator=lim(v[k]<<(126+330+z))
            floor=lim(numerator//mass)
            diff=lim(floor-(old<<z))
            fields.extend(diff.to_bytes(r,'little',signed=binary))
    need(p==end and end+len(fields)<=512 and not any(s[end:]),'slack')
    return (bytes([s[0]|64])+s[1:end]+fields).ljust(15872,b'\0')
def read(tree,rom,q,kind,cap=24576):
    need(len(tree)==15872 and kind in KINDS,'kind')
    if not tree[0]&64:return slim.read(tree,rom,q,cap,True)
    v=bytearray(tree[:512]);v[0]^=64
    prior=slim.read(trim.View(v),rom,q,cap,True)
    if prior['outcome']!='HOLD' or prior['denied']:return prior
    info=details(v,kind)
    need(info,'extension')
    qs,active,_,_,_,end,r=info
    if q not in qs:return prior
    src=prior['trace'][-1]
    need(src['fraction']==330 and src['radius']==2,'base')
    m=meter.Meter(cap,rom)
    m.cost=prior['credits'];m.t=prior['units'].copy()
    op=m.op;fun=m.fn;exec(CODE,fun.__dict__)
    traces=prior['trace'].copy();calls=prior['attempts'];why=prior['negative']
    def finish(out,reason,words=()):
        return dict(outcome=out,status='YES'if words else'HOLD',reason=reason,words=tuple(words),
            trace=traces,negative=why,units=m.t,credits=m.cost,denied=m.denied,attempts=calls,
            visits=[1],opens=[],table_bytes=0,tie=prior.get('tie'))
    try:
        binary=kind=='Reserve'
        z=op('Sub',op('Mult',8,r),2) if binary else 8
        f=op('Add',330,z)
        mask=src['mask'];vals=[0]*4
        i=qs.index(q)
        for j,k in enumerate(active):
            p=end+r*(i*len(active)+j)
            n=int.from_bytes(v[p:p+r],'little',signed=binary)
            vals[k]=op('Add',op('LShift',src['centers'][k],z),n)
        vals=tuple(vals);calls+=1
        words,ok,terms=fun.positive(vals,f,2,mask)
        traces.append(dict(action=kind,centers=vals,radius=2,fraction=f,mask=mask,words=words,ok=ok,cost=m.cost))
        if ok:return finish('YES',kind,words)
        no=fun.negative(terms,f,2)
        why=dict(rule='least words or distance',impossible=no,cost=m.cost)
        traces[-1]['negative']=why
        return finish('IMPOSSIBLE',kind) if no else finish('HOLD','uncertain')
    except meter.Halt:return finish('HOLD','budget')
