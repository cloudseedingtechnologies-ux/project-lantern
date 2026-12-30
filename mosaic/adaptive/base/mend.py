"""Mend. Exploratory one-site correction for a packet that reconstructs to Fold.
No use of the transformation log. A failure here means no specialist certificate.
"""
import sys,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import fold as f
def build(w):
    f.check(len(w)==20480 and not any(w[14336:]))
    fee=0;reads=20480;probes=0;m=f.Meter(600000)
    def finish(packet=b''):
        return packet,dict(setup=fee+m.cost,reads=reads,probes=probes,width=m.wide,mul=m.mul,
                packet=hashlib.sha256(packet).hexdigest(),wire=hashlib.sha256(w).hexdigest())
    # Coordinates are exact direct-index keys. Each axis entry gets a
    # multiplicity counter and the number of distinct occupied neighbors.
    axes=[{},{}];data=[]
    for j in range(2048):
        row=int.from_bytes(w[7*j:7*j+7],'little')
        r=tuple(((row>>(9*i))&511)-128 for i in range(6))
        f.check(row<1<<54 and max(r)<=128)
        data.append(r)
        for ax in range(2):
            g=axes[ax].setdefault(r[ax],{})
            q=r[1-ax]
            if m('Eq',int(q in g),0):m('Add',len(g),1)
            g[q]=m('Add',g.get(q,0),1)
    for ax,g in enumerate(axes):
        if not m('Eq',len(g),5):continue
        small=[k for k in g if m('Eq',len(g[k]),1)]
        short=[k for k in g if m('Eq',len(g[k]),255)]
        if len(small)!=1 or len(short)!=1:continue
        k=small[0];h=short[0]
        src=(k,next(iter(g[k])))[::1-2*ax]
        idx=[];lane=[0]*5
        for j,r in enumerate(data):
            if m('Eq',r[ax],k):
                idx.append(j)
                for t,v in enumerate((1,*r[2:])):lane[t]=m('Add',lane[t],v)
        reads+=20480
        for start in (-128,-127):
            miss=[i for i in range(start,start+256) if m('Eq',int(i in g[h]),0)]
            if not m('Eq',len(miss),1):continue
            dest=(h,miss[0])[::1-2*ax]
            tmp=bytearray(w)
            for j in idx:
                field=int.from_bytes(w[j*7:j*7+7],'little')
                field=(field&~((1<<18)-1))|((dest[1]+128)<<9)|(dest[0]+128)
                tmp[j*7:j*7+7]=field.to_bytes(7,'little')
            probes+=1
            u,meta=f.prepare(bytes(tmp));fee+=meta['setup']
            reads+=40960  # original copied and full new scratch wire consumed
            if u:
                # Nine signed 32-bit fields. Store no answer or direction label.
                footer=b''.join(x.to_bytes(4,'little',signed=True)for x in (*src,*dest,*lane))
                return finish(u+footer)
    return finish()
def ask(p,a,b,cap=24576):
    f.check(type(a)is type(b)is type(cap)is int and 1<=abs(a)+abs(b)<=16 and 0<=cap<=24576)
    if not p:return dict(y='HOLD',words='',risk=15,v=0,reads=0,width=0,mul=0,visits=0)
    m=f.Meter(cap);rom=f.ROM(m)
    try:
        z=f.sums(m,rom,p[:-36],a,b)
        x,y,u,v,*C=[int.from_bytes(p[i:i+4],'little',signed=True) for i in range(len(p)-36,len(p),4)]
        def weight(x,y):
            r=m('Add',m('Mult',a,x),m('Mult',b,y))
            return f.times(m,rom.lookup(m('RShift',r,8)+264),rom.lookup(m('BitAnd',r,255)))
        A,B=f.limbs(m,m('Sub',weight(x,y),weight(u,v)))
        for j,c in enumerate(C):
            l=m('Add',m('LShift',m('Mult',A,c),408),m('Mult',B,c))
            z[j]=m('Add',z[j],l)
        verdict,w,risk=f.gate(m,z)
    except f.Stop: verdict,w,risk='HOLD',(),15
    visits=(len(p)+511)//512
    return dict(y=verdict,words=' '.join('%04x'%i for i in w),risk=risk,v=m.cost,reads=visits*512+rom.read,
                width=m.wide,mul=m.mul,visits=visits)
