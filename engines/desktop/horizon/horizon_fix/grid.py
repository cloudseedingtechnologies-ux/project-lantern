"""Check all low and medium products against independent rational Taylor enclosures."""
from pathlib import Path
import sys,json,hashlib
sys.path.insert(0,str(Path(__file__).resolve().parent))
import spectrum,scatter,hybrid
from spectrum import Meter,need
from weights import series
def main():
    bank=spectrum.public()
    lo0,hi0=series(0)
    meta=hybrid.startup()
    out={}
    for f,p,scale,bound,price,length in (
        (105,243,486,56,19,4128),(348,496,486,56,24,8127),(532,672,672,220,54,10965)):
        level=p if f==105 else scale
        need((bound<<(f+132))<(1<<level)-bound,'radius')
        m=Meter(10000000)
        class Cached(spectrum.Reader):
            def begin(self):
                if not hasattr(self,'seen'):super().begin()
        reader=Cached(bank,m);reader.start(f)
        worst=peak=-1;where=None
        h=hashlib.sha256()
        for i in range(129):
            s=(i-32)*64 if i<65 else i-65
            l,r=series(s)
            if f==105:k=reader.near(i)
            elif f==348:k=reader.medium(i)
            else:
                a,b=reader.large(i)
                k=(a<<(424 if i<65 else 248))+b
            need((s==0 and k==1<<p) or ((l<<p)//hi0==k and ((r<<p)-1)//lo0==k),'factor')
        for s in range(-2048,2049):
            before=m.credits
            z,active=scatter.sums(m.op,[(s,(1,-1,1,-1,1))],reader,f,[0]*4)
            w=z[0]
            need(z==[w,-w,w,-w,w]and all(active)and w>0,'sums')
            lo,hi=series(s)
            if s==0:
                need(w==1<<scale,'zero')
                delta=0
            else:
                need(w*hi0<=lo<<scale,'direction')
                delta=((1<<scale)*hi-w*lo0+(hi<<(scale-level))-1)//(hi<<(scale-level))
            need(0<=delta<=bound,('loss',s))
            if delta>worst:worst=delta;where=s
            fee=m.credits-before-4-(20 if f==532 else 0)
            peak=max(peak,fee)
            need(fee<=price,'meter')
            h.update(w.to_bytes(85,'little'))
        need(reader.size==length and reader.count=={105:65,348:129,532:133}[f],'bytes')
        out[f]=dict(scores=4097,rom=length,loads=reader.count,scaled_loss=worst,scale=level,
                    arg=where,price=peak,width=m.width,mult=m.mul_width,digest=h.hexdigest())
    m=Meter(100000)
    reader=spectrum.Reader(bank,m)
    for i in range(-16,17):
        row=reader.axis(i)
        need(all(scatter.axis(row,j)==i*j for j in range(-128,129)),'axis')
    need(reader.size==16962 and reader.count==231,'axis layout')
    print(json.dumps(dict(axis=8481,levels=out,start=meta),sort_keys=True,indent=2))
if __name__=='__main__':main()
