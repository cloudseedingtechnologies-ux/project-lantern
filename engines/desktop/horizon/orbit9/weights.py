"""Offline whole-grid check of the actual integer ROM and both numerical paths."""
from pathlib import Path
import sys,hashlib,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
import reader as r
import powers,kernel
from powers import Meter, Lookup, need
def series(s):
    # Shift makes the argument nonnegative, then divide by exp(4).
    # 2x the next term dominates the remaining positive tail.
    n=d=1
    for j in range(240,0,-1):
        d*=j*512
        n=d+n*(s+2048)
    a=n*241*512
    return a,a+2*(s+2048)**241
def study():
    rom,init=powers.build()
    lo0,hi0=series(0)
    left=Lookup(rom,None)
    for i in range(129):
        s=64*(i-32) if i<65 else i-65
        lo,hi=series(s)
        high=(lo<<672)//hi0
        if s==0:high=1<<672
        else:need(high==(hi<<672)//lo0,'floor resolution')
        a,b=left.large(i)
        need((a<<(424 if i<65 else 248))+b==high and left.small(i)==high>>424,'constant check')
    # Never materialize two stages at once in the reader. Offline checking has no scratch bound.
    out={}
    for high,bits,scale,cap,limit in ((False,248,108,111,20),(True,672,532,220,54)):
        peak=0;worst=-1;place=None;maxbits=maxmul=0
        m=Meter(1<<30)
        digest=hashlib.sha256()
        class Stable(Lookup):
            def begin(self):
                if not hasattr(self,'seen'):super().begin()
        p=Stable(rom,m)
        for s in range(-2048,2049):
            before=m.credits;initial=m.units['rom']
            nums,flags=kernel.sums(m.op,[(s,(1,1,-1,1,-1))],p,high)
            price=m.credits-before-4*(m.units['rom']-initial)
            # A one-bin call also pays the five high-limb recombinations once for that call.
            if high:price-=20
            peak=max(peak,price)
            need(price<=limit+4 and all(flags),'cost')
            z=nums[0]
            need(nums==[z,z,-z,z,-z],'dots')
            lo,hi=series(s)
            if not s:lo=hi=hi0; den=hi0
            else:den=lo0
            need(0<z and (s==0 and z==(1<<bits) or z*hi0<=(lo<<bits)),'direction')
            delta=(1<<bits)-z*den//hi
            need(0<=delta<=cap,('loss',s))
            if delta>worst:worst,place=delta,s
            digest.update(z.to_bytes((bits+13)//8,'little'))
        need(((1<<(132+scale))*cap) < ((1<<bits)-cap),'bound')
        need(p.count==(133 if high else 65)and p.size==(10965 if high else 4128),'ROM schedule')
        out[str(bits)]=dict(grid=4097,weight_sha=digest.hexdigest(),max_scaled_loss=worst,score=place,
                            max_numeric_debit=peak,cache_loads=p.count,bytes=p.size,mul=m.mul_width,width=m.width)
    return dict(init=init,levels=out)
if __name__=='__main__':print(json.dumps(study(),sort_keys=True,indent=2))
