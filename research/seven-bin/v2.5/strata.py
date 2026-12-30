"""Exploratory compressed branch. Once per row, accumulate into only one of five
strata of h=sum(b)/2. Any integer anchor synthesizes by shifting these bins."""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from bank import *
def account(seed,L,out,F=14):
    # To check a synthesized seal, replay the equivalent integer sum after the bit shifts.
    nmax=max(CASES[seed])
    U=[0]*64;T=[0]*64;blocks=[];start=4096;m=lost=0
    def close():
        G=gram(m,U,T);B=square(square(G))
        H=sum(map(normsq,B))
        cap=up(up(up(H)))
        K=dn(Q(bu*m,bm*cap),10**6) if cap else 100000000
        mean=dn(Q(cu,256*cm*cm),10**6)
        loss=-(-tu*(1<<40)//(tm*A))
        upper=lim(Q(K,10**6),Q(mean,10**6),Q(loss,1<<40))
        blocks.append(dict(lo=start,hi=last,H=H,K_micro=K,center_micro=mean,loss40=loss,
          upper_ppb=upper,pass10=upper!=None and upper<=10**8,endpoint_mass=m,weak=weak))
    for i,(k,v) in enumerate(rows(seed,nmax),1):
        h=sum(k[1:])//2
        p=60-k[0]
        sh=L*h+2*abs(L)
        w=0 if p>F else 1<<(F-p+sh)
        if i>start and (100*(m+w)>106*first or i in (8192,16384,32768)):
            close();start=i
        if w:
            hv=pack(v)*w
            for j,t in enumerate(v):
                T[j]+=t*hv;U[j]+=w*t
            m+=w
        else:lost+=(1<<max(0,F+24-p))<<sh
        if i<4096:continue
        last=i
        u=normsq(U)
        if i==start:first=m
        if i==start or u*bm<bu*m:bu=u;bm=m;weak=i
        if i==start or u*cm*cm<cu*m*m:cu=u;cm=m
        if i==start or lost*tm>tu*m:tu=lost;tm=m
    close()
    faults=[v for v in blocks if not v['pass10']]
    o=dict(seed=seed,L=L,F=F,blocks=blocks)
    print(seed,L,len(blocks),min(v['K_micro'] for v in blocks),len(faults),max(v['upper_ppb'] or 1000000000 for v in blocks),flush=True)
    with Path(out).open('x') as f:json.dump(o,f,sort_keys=True,separators=(',',':'));f.write('\n')
if __name__=='__main__':account(int(sys.argv[1]),int(sys.argv[2]),sys.argv[3])
