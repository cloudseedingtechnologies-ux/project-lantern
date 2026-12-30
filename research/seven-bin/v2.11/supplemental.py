"""Detached integer checks for rounding, equality and extreme values. No reader tuning."""
import sys,random,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from probe import *
from oracle211 import reader
def roundcheck(t,d,n,w):
    # Count algebraically exact neighboring ties. The oracle checks strict inequalities separately.
    hits=0
    for a,word in zip(n,w):
        k=word if word<32768 else 32768-word
        for l in (-1,1):
            if abs(k+l)>0x3f80:continue
            boundary=p.unit(k)+p.unit(k+l)
            c=[(boundary*u-2*v)*l for u,v in zip(d,a)]
            if (not t and sum(c)==0)or not any(c):
                require(k%2==0,'parity')
                hits+=1
    return hits
def weightcheck(t):
    f=math.factorial(66);A=1<<149
    for j,val in enumerate(test(t)):
        x=j*t
        den=f*A**66
        s=sum((f//math.factorial(i))*x**i*A**(66-i) for i in range(67))
        J=math.factorial(52)<<5616
        require(val*den<=J*s and (s+2*x**66)*J*8<(8*val+9)*den,'bounds')
def cases():
    # All vectors are repeated across the entire output. Include range extrema.
    for t in [0,1,-1,31,33,-2**34,2**38,2**38+1,-2**60,2**60+1,2**149]:
        for b in (0,1,2,127,128,255,256,0x3f7f):
            yield t,[(0,3,[b]*64,32768),(0,3,[b+1]*64,32768)]
        for a in (1,0x8001):
            for k in (8,9,10,11,12):yield t,[(0,1,[a]*64,10),(0,1,[0]*64,k)]
        for m in (0,1,6):
            yield t,[(0,m,[0x3f80,0xbf80]*32,65536)]
            yield t,[(0,m,[0x3f80]*64,32768),(0,6-m,[0xbf80]*64,32768)]
        for c in (9,11):yield t,[(0,3,[10]*64,1),(0,3,[0]*64,c-1)]
    # Direct point masses on each side of the exact relative threshold.
    for t in (1,1<<38,-(1<<38),-1):
        for m in (9,11):
            for h in (-1,0,1):
                yield t,[(0,2,[10]*64,1),(0,2,[0]*64,m-2),(0,2,[0]*64,1),(-144,2,[1 if h==0 else 0 if h<0 else 2]*64,int(bool(h)))] if h else [(0,2,[10]*64,1),(0,2,[0]*64,m-1)]
def one(t,r):
    bank,d,n=data(r,t)
    a=audit(bank,t,rom)
    w,v=unpack(a[2]),a[0]
    wr,yr,g,pre,f=reader.check(t,r,w)
    require(w==wr and a[1] and v==('YES' if yr else 'NO'),'control')
    return v
def tally():
    from collections import Counter
    cnt=Counter()
    with lzma.open(base/'evidence/second.jsonl.xz','rt')as f:
        for row in f:
            k,b,fa,la,t,r,i,j,z,v,u=json.loads(row)
            bank,d,n=data(r,t)
            w=unpack(u[2])
            cnt['exact_tie_words']+=roundcheck(t,d,n,w)
            poly0=poly(d,n,w)
            cnt['exact_equalities']+=int(not any(poly0)if t else sum(poly0)==0)
            if 0<abs(t)<=1<<38:inputs.add(abs(t))
    return cnt
if __name__=='__main__':
    rom=roms()['wide'];inputs={1,2**38-1,2**38}
    from collections import Counter
    with lzma.open(base/'evidence/input.jsonl.xz','rt')as f:
        inputs.update(abs(json.loads(x)[4])for x in f if 0<abs(json.loads(x)[4])<=2**38)
    m=tally()
    for t in sorted(inputs):weightcheck(t)
    counts=Counter(one(t,r)for t,r in cases())
    print(json.dumps(dict(confirmation=m,weight_enclosures=len(inputs)*13,controls=counts),sort_keys=True))
