"""Every-prefix seal for the causal route. Unrounded trace-of-eighth-power cap.
At the end of each block A=m*scatter, A^4 symmetric, tr(A^8)=||A^4||_F^2.
An offline block verifies what a present-only online test would do."""
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from bank import *
def scan(seed,L,out):
    nmax=max(CASES[seed]);b=Bank(L,24)
    U=[0]*64;blocks=[];start=4096
    def close():
        m=b.mass
        G=gram(m,U,b.T);B=square(square(G))
        H=sum(map(normsq,B))
        # Unrounded spectral proxy. Exact inequality K^16 m_arg^8 H <= u_arg^8 m_end^8.
        cap=up(up(up(H)))
        K=dn(Q(bu*m,bm*cap),10**6) if cap else 100000000
        mean=dn(Q(cu,256*cm*cm),10**6)
        # online tail ceiling in 2^-40 units
        loss=-(-tu*(1<<40)//(tm*A))
        upper=lim(Q(K,10**6),Q(mean,10**6),Q(loss,1<<40))
        blocks.append(dict(lo=start,hi=last,H=H,K_micro=K,center_micro=mean,loss40=loss,
          upper_ppb=upper,pass10=upper!=None and upper<=10**8,endpoint_mass=m,weak=weak))
    for i,(k,v) in enumerate(rows(seed,nmax),1):
        p=60+2*abs(L)-k[0]-L*(sum(k[1:])//2)
        w=0 if p>24 else 1<<(24-p)
        if i>start and (100*(b.mass+w)>106*first or i in (8192,16384,32768)):
            close();start=i
        if w:
            hv=pack(v)*w
            for j,t in enumerate(v):
                b.T[j]+=t*hv;U[j]+=w*t
            b.mass+=w
        else:b.lost+=1<<max(0,48-p)
        if i<4096:continue
        last=i;m=b.mass
        u=normsq(U)
        if i==start:first=m
        if i==start or u*bm<bu*m:bu=u;bm=m;weak=i
        if i==start or u*cm*cm<cu*m*m:cu=u;cm=m
        if i==start or b.lost*tm>tu*m:tu=b.lost;tm=m
    close()
    faults=[v for v in blocks if not v['pass10']]
    o=dict(seed=seed,L=L,F=24,blocks=blocks)
    print(seed,L,len(blocks),min(v['K_micro'] for v in blocks),len(faults),sum(v['hi']+1-v['lo'] for v in faults),max([v['hi'] for v in faults],default=0),flush=True)
    with Path(out).open('x') as f:json.dump(o,f,sort_keys=True,separators=(',',':'));f.write('\n')
if __name__=='__main__':scan(int(sys.argv[1]),int(sys.argv[2]),sys.argv[3])
