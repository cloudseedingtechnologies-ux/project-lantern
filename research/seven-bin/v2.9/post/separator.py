"""Post-study matched-scale discrimination test. No change to any frozen policy."""
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from challenge import mul,power,add,scale
from raw_trial import *
from second import reader
from parent.ref import full
from score import interval
def encode(den,cols):
    r=[]
    for j,d in enumerate(den):
        for i,a in enumerate(cols):
            v=abs(a[j])
            for off in range(0,v.bit_length(),8):
                b=(v>>off)&255
                if not b:continue
                shift=max(0,off+b.bit_length()-133)
                x=(b<<off)>>shift
                s=max(0,x.bit_length()-8)
                w=(s<<7)+(x>>s)
                guard(w<=0x3f80 and policy.unit(w)<<shift==b<<off,'byte plane')
                row=[0]*64;row[i]=w+32768*int(a[j]<0)
                r.append((shift-144,j,row,1));d-=1<<shift
        guard(d>=0,'mass')
        for pos in range(0,144,8):
            if (d>>pos)&255:r.append((pos-144,j,[0]*64,(d>>pos)&255))
        if d>>144:r.append((0,j,[0]*64,d>>144))
    return r
def create(k,s):
    # P=39600*s*(X-1)^11*(2^k*2*(X-1)-(1+X)).
    u=[-1,1];a=1<<k
    w=scale(s,mul(power(u,5),[-2*a-1,2*a-1]))
    v=power(u,3);g=scale(1<<72,power([1,1],3))
    h=add(mul(g,g),mul(v,v),w)
    f=add(h,scale(-2,mul(v,v)));j=scale(2,mul(g,v))
    r=encode(scale(99,h),[add(scale(100,h),scale(10,f)),scale(10,j)])
    return policy.A>>k,r,scale(39600,mul(w,power(u,6)))
def run():
    rom=engines()[-1];rows=[]
    for k in range(134,143):
        for s in (-1,1):
            t,r,ref=create(k,s)
            bank,d,n=data(r,t)
            w,v,sign,nr,l,h,p=policy.decide(bank,t,rom)
            guard(list(p)==ref and w==(1,)+(0,)*63,'identity')
            y,f,a,pr,poly=reader.check(t,r,w)
            yy,ff,pp=full.solve(r,t)
            guard(y==yy==w and f==ff==a==(s<0) and p==poly,'readers')
            scaled=tuple(v<<1920 for v in p)
            x=policy.weights(t,rom)[1]
            l1,h1=policy.local(scaled,x,t,0)
            guard((l1,h1)==interval(scaled,x,1936,1<<34,0),'unshifted')
            guard((l,h)==interval(p,x,1936,1<<34,160),'shifted')
            def vote(l,h):return 'POS' if l>0 else 'NEG' if h<0 else 'OPEN'
            guard(all(m=='OPEN' or (m=='POS')==f for m in (sign,vote(l1,h1))),'safety')
            rows.append(dict(k=k,s=s,feasible=f,words=len(r),tokens=sum(a[3]for a in r),key=sha(panel.canonical(t,r)),
                shifted=sign,unshifted=vote(l1,h1),verdict=v,shifted_bits=max(abs(l),abs(h)).bit_length(),reader_bits=pr))
    return rows
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
