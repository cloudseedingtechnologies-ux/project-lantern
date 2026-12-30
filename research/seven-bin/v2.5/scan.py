"""Time blocks via weighted scatter monotonicity, offline proof for the entire query neighborhood."""
from pathlib import Path
import sys,json,math
sys.path.insert(0,str(Path(__file__).resolve().parent))
from bank import *
def scan(seed,L,F,out):
    nmax=max(CASES[seed]);b=Bank(L,F)
    blocks=[]
    U=[0]*64
    start=1024
    def close():
        m=b.mass
        g=gram(m,U,b.T);cp=caps(g);cap=min(cp)
        K=dn(Q(bu*m,bm*cap),10**6) if cap else 100000000
        mean=dn(Q(cu,256*cm*cm),10**6)
        upper=lim(Q(K,10**6),Q(mean,10**6),Q(tu,tm*A))
        blocks.append(dict(lo=start,hi=last,cap=cap,K_micro=K,center_micro=mean,tail=tu,tm=tm,
           upper_ppb=upper,pass10=upper!=None and upper<=10**8,endpoint_mass=m,weak=weak))
    for i,(k,v) in enumerate(rows(seed,nmax),1):
        p=60+2*abs(L)-k[0]-L*(sum(k[1:])//2)
        w=0 if p>F else 1<<(F-p)
        if i>start and (100*(b.mass+w)>108*first or i in (4096,8192,16384,32768)):
            close();start=i
        if w:
            hv=pack(v)*w
            for j,t in enumerate(v):
                b.T[j]+=t*hv;U[j]+=w*t
            b.mass+=w
        else:b.lost+=1<<max(0,F+24-p)
        if i<1024:continue
        last=i;m=b.mass
        u=normsq(U)
        if i==start:first=m
        if i==start or u*bm<bu*m:bu=u;bm=m;weak=i
        if i==start or u*cm*cm<cu*m*m:cu=u;cm=m
        if i==start or b.lost*tm>tu*m:tu=b.lost;tm=m
    close()
    faults=[v for v in blocks if not v['pass10']]
    o=dict(seed=seed,L=L,F=F,blocks=blocks)
    print(seed,L,len(blocks),min(v['K_micro'] for v in blocks),len(faults),sum(v['hi']+1-v['lo'] for v in faults),max([v['hi'] for v in faults],default=0),flush=True)
    with Path(out).open('x') as f:json.dump(o,f,sort_keys=True,separators=(',',':'));f.write('\n')
if __name__=='__main__':scan(int(sys.argv[1]),int(sys.argv[2]),int(sys.argv[3]),sys.argv[4])
